---
title: Contributing
description: Choose the right DUMB repository and branch, reproduce a problem, run the relevant checks, and submit a focused code or documentation change.
icon: lucide/git-pull-request
---

# Contributing

You can help with code, documentation, reproducible bug reports, or testing a proposed fix. Start with the repository that owns the behavior.

## Choose how to help

- **Report a problem:** use the steps below to describe what happened and share relevant, redacted logs.
- **Improve a guide:** report a confusing instruction or submit a documentation correction.
- **Help another user:** join the [community discussion](https://discord.gg/8dqKUBtbp5).
- **Support the DUMB maintainer:** use [GitHub Sponsors](https://github.com/sponsors/I-am-PUID-0). Integrated applications have their own maintainer links in the service guides.

## Vote on a feature

On an existing DUMB or dashboard feature request, add a thumbs-up reaction to the opening post. Remove the reaction to withdraw your vote. Comments, replies and other reactions do not count. The [Community Requests view](https://github.com/users/I-am-PUID-0/projects/7/views/7) shows the latest synced totals, not a delivery schedule.

## Report a problem

Include the DUMB image/version, relevant application version, what you expected, what happened, and the smallest steps that reproduce it. For UI issues, include the browser and a screenshot if useful.

Use logs exported through DUMB where possible. Review logs, configuration, screenshots, and URLs for credentials and personal information before attaching them. Do not upload a whole configuration directory or database to a public issue.

```mermaid
flowchart TD
    A["Find the repository that owns the problem"] --> B["Write the smallest reproduction"]
    B --> C["Add versions and redacted evidence"]
    C --> D["Report the issue or propose a focused fix"]
    D --> E["Check the result and describe remaining limits"]
```

- [Backend issues](https://github.com/I-am-PUID-0/DUMB/issues)
- [Dashboard issues](https://github.com/I-am-PUID-0/dmbdb/issues)
- [Documentation issues](https://github.com/I-am-PUID-0/DUMB_docs/issues)
- [Community discussion](https://discord.gg/8dqKUBtbp5)

<details class="geek-details" markdown="1">
<summary>Geek contribution guide: repositories, branches, development and validation</summary>

## Choose a repository and branch

| Change | Repository | Normal pull request target |
|---|---|---|
| Backend API, service installation, process lifecycle, container image | [DUMB](https://github.com/I-am-PUID-0/DUMB) | `dev` |
| Dashboard, onboarding UI, embedded proxy, browser behavior | [dmbdb](https://github.com/I-am-PUID-0/dmbdb) | `dev` |
| This documentation site | [DUMB_docs](https://github.com/I-am-PUID-0/DUMB_docs) | `master` |

DUMB's release branch is `master`; dmbdb's release branch is `main`. Normal fixes and features go to `dev`. Release work and approved hotfixes may target the release branch.

A change can span repositories. An API change may need a dashboard capability check and a docs update; a dashboard workflow change may need revised user instructions.

## Coordinate before coding

For people and coding agents: search the [shared DUMB project](https://github.com/users/I-am-PUID-0/projects/7)
and open PRs across DUMB, dmbdb and DUMB_docs. Reuse the issue that describes
the work, or open one in the repository that owns the problem. Post **one
comment** there, starting with `Claim:`, before editing. For example:

```text
Claim: distinguish intentionally skipped setup choices from unresolved inputs
Component: setup review, optional service selection
Repositories: DUMB, dmbdb, DUMB_docs
Acceptance: turning off an optional service no longer blocks a saved run
Dependencies: confirm the backend status contract before changing the UI
```

Name the specific area, not an entire repository. Coordinate any overlaps on
the issue. Link companion PRs as they open, and post `Release claim` on its
own to withdraw your claim. Anyone can declare scope; only invited accounts'
claims are recognised automatically. Otherwise wait for the maintainer to
confirm the claim. Check the **Coordination** and **Review queue** views in
the shared project. Assignment tracks maintainer responsibility, not who is
coding. Contributors need no project write access.

The maintainer controls risk, acceptance, approvals and merges. A claim is
not permission to change a sensitive design.

Discuss service lifecycle, startup, updates and configuration before coding.
Get explicit maintainer agreement before changing authentication, credentials,
backups, migrations, destructive operations or privileged workflows. Use private
reporting for suspected vulnerabilities. Keep credentials and personal data
out of issues, logs and examples.

## Develop and validate

Use the selected repository's devcontainer and checked-in instructions. For the backend, fork the repo, create a feature branch from `dev`, and run focused tests while iterating.

For a backend handoff, check the hooks and run the full verification gate:

```bash
make check-hooks
make verify
```

`make format` applies formatting; `make verify` checks metadata, the lockfile, formatting, lint, syntax, tests, and security. Run it in a disposable development environment rather than against a live media library.

For the dashboard, use Node 24 and the pinned pnpm 10 release. After a frozen lockfile install, follow the [dashboard setup instructions](https://github.com/I-am-PUID-0/dmbdb/blob/dev/CONTRIBUTING.md#required-checks) and run `pnpm hooks:check` and `pnpm verify`, including both browser suites.

For docs, use the [repository README](https://github.com/I-am-PUID-0/DUMB_docs#readme) for the current build and validation commands. Run the tooling tests, build both channels, audit SEO for each and check reader paths. Document a dev-only feature as such; a merged PR does not mean a release shipped.

### Service installer and updater regressions

DUMB includes a disposable previous-version-to-latest matrix. It gives each selected case fresh configuration, data, logs, mounts, and databases rather than downgrading an operator's installation.

From a Docker-capable development host:

```bash
make regression-image
make regression-service-updates REGRESSION_JOBS=2
```

Two workers are the default because source builds can be resource-intensive. To focus a run, pass `REGRESSION_ARGS="--case <case-id>"`; use `--include-pending` while qualifying a pending entry. `--use-gh-auth-token` uses the current GitHub CLI token without printing it.

The matrix is `scripts/service_update_regression_matrix.json`. Qualified entries run by default. Pending entries still need prior versions, dependency fixtures, or disposable credentials. Reports go to ignored `.regression-reports/`; the separate verified install cache is retained for reuse checks.

## Handoff to the maintainer

Open a draft for early coordination. Focused tests are useful while iterating;
do not bypass installed hooks. Before requesting review, run the full gate on
the clean revision you intend to submit. If blocked, keep the PR in draft and
explain the environment, checks that passed, failure and help needed. Refresh
the evidence after each push or rebase. A pending approval is not a test result.

Start the PR description with **six consecutive plain-text lines** in this
order, even when using a CLI. Replace the examples, including the issue number;
do not include a heading, blank line, Markdown fence, HTML or backticks in the
header. Normal Unicode text and plain URLs are welcome. Avoid square brackets,
backslashes, pipes, dollar signs, asterisks, tildes and invisible control
characters. Use underscores only inside words or keys. Add links with custom
text, code samples and other free-form details **after** Blockers.

```text
Refs I-am-PUID-0/DUMB#123
Scope: Display the new setup state without changing other states
Companions: None because the API already returns this state
Tested SHA: FULL_COMMIT_SHA
Checks: unittest discover: pass; build_docs.py: pass; audit_seo.py site: pass; audit_seo.py site/dev: pass; audit_reader_paths.py: pass
Blockers: None
```

The header above uses **documentation** keys. For the backend, replace
the Checks line with `Checks: make verify: pass`. For the dashboard,
use `Checks: pnpm verify: pass`. Replace each sample result with the real one.

Use a local `Refs #123` or a full ecosystem reference as shown. State the
affected behavior and boundaries, companion PR links or why none are needed,
and the full tested commit from `git rev-parse HEAD`. Use the exact check keys
above once each with `pass`, `fail`, `skipped`, `blocked` or `pending`. Separate
entries with semicolons. Drafts can instead use `Checks: focused: pass`. List
gaps in Blockers or write `None`. Include actual commands, counts, environment
and separate hosted evidence below. Leave completion trailers to maintainers.

The **Contribution evidence (advisory)** Actions summary flags missing details
and highlights sensitive changes for manual review. The workflow normally loads the reviewer
from the base branch. Review workflow changes themselves before relying on
their output. This summary cannot prove a local test ran or authorize a
merge. Maintainers independently check issues, changed files and CI. Fork
checks may require approval before they start.

## Submit a pull request

Describe the concrete problem, the resulting behavior, and how you tested it. Link related issues, include screenshots for UI changes, and update user docs when behavior changes. Keep unrelated cleanup separate.

Use Conventional Commit titles, for example:

- `fix(proxy): preserve embedded service WebSocket routing`
- `feat(api): expose symlink comparison results`
- `docs: clarify first-run provider setup`

Distinguish automated checks from any manual or operational testing that remains. For dependency updates, inspect the changed versions and the affected runtime path as well as the build result.

For a larger feature, discuss the proposed behavior in an issue or the community before building it.

### Dependabot updates to this site

The **Dependabot maintenance** workflow can merge at most one eligible
Dependabot PR per run into the `master` branch of `DUMB_docs`. Only stable Python package
patches are candidates. GitHub Actions updates, larger version changes and
ambiguous dependency changes need manual review. Checks must cover the current
revision and target branch; a rebase requires fresh checks.

Maintainers can preview decisions without merging. Add the `manual merge`
label to hold a PR for human review. Automatic merging requires the repository
variable `DEPENDABOT_MERGE_ENABLED` to be `true`; removing it disables automatic
merges. Accepted changes follow the normal documentation release process.

</details>
