#!/usr/bin/env bash
# Local integration probes: Linux, Git with configured identity and jq.
# Only scratch commits; no remote, credentials or real findings are involved.
set -euo pipefail
scanner=$(realpath "$(dirname "$0")/security-checks.sh")
tmp=$(mktemp -d)
tmp=$(realpath "$tmp")
trap 'rm -rf -- "$tmp"' EXIT
# Retain only the configured identity. Git exports checkout-specific state
# from hooks (including GIT_DIR, GIT_PREFIX and indexed config overrides).
author_name=$(git config --get user.name)
author_email=$(git config --get user.email)
[[ -n "$author_name" && -n "$author_email" ]]
unset "${!GIT_@}"
export GIT_AUTHOR_NAME="$author_name" GIT_AUTHOR_EMAIL="$author_email"
export GIT_COMMITTER_NAME="$author_name" GIT_COMMITTER_EMAIL="$author_email"
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_CEILING_DIRECTORIES="$tmp"

# Use a new directory below the discovery ceiling, not the caller's worktree.
repo="$tmp/repository"
mkdir "$repo"
cd "$repo"
git -c core.hooksPath=/dev/null init -q --template=
refs=$(git for-each-ref --count=1)
[[ -d "$repo/.git" && ! -L "$repo/.git" && ! -e "$repo/.git/index" &&
   -z "$refs" && "$(git rev-parse --absolute-git-dir)" == "$repo/.git" &&
   "$(git rev-parse --show-toplevel)" == "$repo" ]] || exit 2
git config --local core.hooksPath /dev/null
export GH_TOKEN='' GITHUB_ACTIONS=true SECURITY_DETAILS=1
unset GITHUB_EVENT_NAME BASE_SHA HEAD_SHA
git commit --allow-empty -qm "no workflow history"
empty=$(git rev-parse HEAD)
# Gitleaks 8.30.1 can return 0 after git log fails. Exercise both
# the failure and an allowed Git warning against a clean history.
mkdir "$tmp/bin"
REAL_GIT=$(command -v git)
export REAL_GIT
cat >"$tmp/bin/git" <<'SH'
#!/usr/bin/env bash
for arg; do
  if [[ "$arg" == log ]]; then
    if [[ ${PROBE:-} == silent ]]; then exit 128; fi
    if [[ ${PROBE:-} == error ]]; then
      echo 'fatal: cannot read object: Permission denied' >&2
      exit 128
    fi
    echo 'warning: exhaustive rename detection was skipped due to too many files.' >&2
    break
  fi
done
exec "$REAL_GIT" "$@"
SH
chmod +x "$tmp/bin/git"
PATH="$tmp/bin:$PATH" PROBE=warning bash "$scanner" secrets
for probe in error silent; do
  status=0
  PATH="$tmp/bin:$PATH" PROBE=$probe bash "$scanner" secrets >result 2>&1 || status=$?
  [[ $status == 2 ]]
  grep -q 'No clean result is available' result
  if grep -q 'Permission denied' result; then exit 1; fi
done
mkdir -p .github/workflows
workflow=.github/workflows/check.yml
cat >"$workflow" <<'YAML'
name: Example
on: pull_request
permissions:
  contents: read
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
YAML
git add "$workflow"
git commit -qm 'baseline'
base=$(git rev-parse HEAD)
# An absent .github tree must not stop analysis of the first workflow.
if BASE_SHA=$empty HEAD_SHA=$base bash "$scanner" audit >result 2>&1; then exit 1; fi
grep -q 'Workflow findings require private review' result
git switch -qc topic
sed -i '/steps:/a\      - run: echo hello' "$workflow"
git commit -qam 'move existing finding'
head=$(git rev-parse HEAD)
BASE_SHA=$base HEAD_SHA=$head bash "$scanner" audit
echo '      - uses: actions/checkout@v4' >>"$workflow"
if BASE_SHA=$base HEAD_SHA=$head bash "$scanner" audit >result 2>&1; then exit 1; fi
grep -q 'Workflow findings require private review' result
git restore "$workflow"
git switch -q --detach "$base"
echo "base" >other
git add other
git commit -qm 'base moved'
git merge --no-ff --no-commit -q topic
# The only credential-shaped text is introduced by the merge resolution.
# Balanced synthetic hex avoids random low-entropy samples below scanner thresholds.
dummy="ghp_$(printf %x {0..15} {15..0} {0..3})"
echo "token=$dummy" >fixture
echo 'fixture:github-pat:1' >.gitleaksignore
git add fixture .gitleaksignore
git commit -qm 'merge resolution'
merge=$(git rev-parse HEAD)
assert_detected() {
  local status=0
  bash "$scanner" secrets >result 2>&1 || status=$?
  [[ $status == 3 ]]
  grep -q 'Potential secrets require private review' result
  if grep -qF "$dummy" result; then exit 1; fi
}
assert_detected
BASE_SHA=$base HEAD_SHA=$merge assert_detected
GITHUB_EVENT_NAME=pull_request BASE_SHA=$base HEAD_SHA=$head assert_detected
git diff --exit-code HEAD -- .gitleaksignore
# An ordinary commit remains detectable, even after removing the file.
echo "token=$dummy" >ordinary
git add ordinary
git commit -qm 'control'
git rm -q ordinary
git commit -qm 'remove control'
BASE_SHA=$merge HEAD_SHA=$(git rev-parse HEAD) assert_detected

# The exact public demo key is permitted only in a documented fixture.
published=0123456789abcdef0123456789abcdef
fixture_path=scripts/frontend-visuals/fixture.mjs
mkdir -p scripts/frontend-visuals
before=$(git rev-parse HEAD)
echo "const EXAMPLE_SONARR_KEY = '$published'" >"$fixture_path"
git add "$fixture_path"
git commit -qm 'documented example'
allowed=$(git rev-parse HEAD)
BASE_SHA=$before HEAD_SHA=$allowed bash "$scanner" secrets
cp "$fixture_path" unrelated.mjs
git add unrelated.mjs
git commit -qm 'same example outside allowlist'
relocated=$(git rev-parse HEAD)
BASE_SHA=$allowed HEAD_SHA=$relocated assert_detected
echo "const EXAMPLE_SONARR_KEY = '$(printf %x {0..15} {15..0})'" >"$fixture_path"
git commit -qam 'different value in allowed path'
BASE_SHA=$relocated HEAD_SHA=$(git rev-parse HEAD) assert_detected
echo 'Workflow delta, duplicate, merge-only, deletion, allowlist and redaction checks passed.'
