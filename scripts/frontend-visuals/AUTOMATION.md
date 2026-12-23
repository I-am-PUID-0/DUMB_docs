# Automatic frontend media refreshes

The [refresh workflow](../../.github/workflows/refresh-frontend-media.yml) checks
application sources every fifteen minutes, after authored documentation,
navigation, media tooling or channel changes on `master`, and through
**Actions → Refresh frontend documentation
media → Run workflow**. Choose `release`, `dev`, or both. Use **force** to recapture
unchanged commits after a visual review identifies an improvement.

The fifteen-minute schedule is a change check, not an unconditional rebuild.
Discovery checks out only authored Markdown, metadata and capture source, not
the repository's historical screenshots/videos; full commit ancestry remains
available for the prose-source checks.
Matching accepted source pins, prose and capture fingerprints skip capture.
For changed inputs that have not yet been accepted, a small branch-scoped Actions
cache receipt limits identical scheduled attempts to one per six hours. This
prevents a broken fixture or pending proposal from rebuilding on every poll.
Changed sources, prose or capture tooling get a new identity. Pushes, repository
dispatches and manual runs bypass the six-hour cooldown;
**force** still requests recapture of already accepted sources.

Automatic captures additionally wait until the selected app commits are at least
fifteen minutes old, reducing rebuilds in the middle of an active push burst.
This minimum commit-age check cannot predict later pushes: if an app changes
during recording, exact-source acceptance still refuses that obsolete attempt.
Manual runs and **force** bypass the settling check for an explicitly qualified
batch. A settling deferral records no capture attempt and is checked again at
the next poll; inability to verify commit dates also defers automatic capture.

The receipt records only that an attempt was scheduled, not successful media.
Cancellation or early provisioning failure may therefore hold the next scheduled
retry; use **Run workflow** when an immediate retry is needed. Cache eviction or
unavailability may permit an extra attempt. No build output or capture package
is restored by this gate, and all source, integrity and acceptance checks remain
unchanged. Separate six-hour documentation validation/publication jobs retain
their reconciliation behavior.

GitHub schedules are best effort; `docs-source-update` repository dispatch can
also start a check. The workflow opens one generated PR and accepts it
automatically after its source, exact-tree, documentation and security checks.
Release Please then creates a documentation release and the existing publication
workflow handles Pages, the mirror and the deduplicated announcement.

## Source selection

| Channel | Backend | Frontend |
| --- | --- | --- |
| Release | The latest published stable backend release | The latest published stable frontend release |
| Development | The current immutable commit of DUMB's `dev` branch | The current immutable commit of the frontend's `dev` branch |

Every selection records full commit hashes and package versions. A moved tag,
version mismatch or downgrade stops that channel. Channels resolve independently:
a stable error does not suppress a valid development update. Development target
versions and exact source pins advance with its accepted captures.

Application identities and prose applicability are separate. `prose_snapshots`
records immutable authored content hashes and required backend/frontend sources.
Only explicitly reviewed `release_eligible: true` snapshots can supply stable
guides, after both source ancestry checks and the immutable docs hash check.
Sampled development snapshots are never release proof. When no newer compatible
guide snapshot exists, stable keeps the previous guide snapshot and reports its
reviewed version separately from the application version. Authored Markdown and
navigation are fingerprinted separately from generated media, channel state and
release bookkeeping, so accepting a metadata update cannot create an endless
refresh loop.

The committed `frontend-media.json` catalog points to accepted packages and their
exact capture plans. Ordinary documentation builds validate those committed
sources offline. They do not chase a moving upstream branch while rebuilding an
immutable documentation release.

## Capture and acceptance

The capture catalog lists the actual screens, associated guides, required
backend capabilities, immutable frontend source prerequisites, stills and clips.
Light and dark appearance are captured separately. The backend's capability
endpoint is parsed as source data; no backend application code is executed.
Unknown runtime capability expressions remain unresolved, and a scenario that
needs one blocks the plan. A source-verified absent feature is recorded as
unavailable. A failed selector is a capture failure.

The real Nuxt frontend is built from its selected commit with the frozen
dependency lockfile. HTTP and WebSocket examples stay in the isolated fixture.
Embedded Sonarr uses a real disposable application pinned by image digest and
application version, with no library or provider accounts. Its cleanup checks the
exact task identity and removes only that temporary instance. Runtime origins and
demo state are not published.

The launcher checks for the pinned Sonarr image locally first. If LSCR throttles
a pull, it tries LinuxServer's Docker Hub repository with the **same manifest
digest**. If both throttle, the launcher waits 5, 15 and 45 seconds between
rounds. Other pull errors stop the capture. Docker must report the selected
repository and digest before the single launch with `--pull=never`. The local
state records the actual launch reference separately from the canonical plan
pin, and the running Sonarr API must still report the pinned version.

The capture manifest records example and simulated operations separately from
measured observations. A visible review screen is not evidence that an actual
installation, provider connection, backup, migration or playback succeeded.

The workflow packages only complete coverage. It verifies all planned scenarios
and both themes, required still/clip kinds, source identities, file signatures,
sizes and hashes. Missing controls, unexpected requests, partial local captures,
changed source commits, or a changed documentation head stop the PR update.
The homepage showcase is regenerated from the same accepted screen package.
Each beat in the [tour](showcase-scenes.json) points to a recorded chapter or
still. For example, a frontend with the live map shows Sonarr's dependency
paths; an older one uses the service's **Flow** view. A `when_unavailable`
alternative is allowed only when the source checks exclude the primary screen
in both themes. A missing recording, failed selector or missing chapter still
blocks the refresh. The verifier resolves the expected scenes independently
from the capture plan. Chapter times, full-example links, captions and the
transcript follow the selected scenes.

When adding a recording, place its screen in a gallery group and give it
reader-facing copy. The gallery and `<!-- docs:visual-recordings -->` index
pick up supported clips from the channel package. Use a video marker in the
task guide; its player also links to the matching full-size screenshot.

Capture tooling, catalog, example dataset and native-application pins are
fingerprinted. Changes to them trigger captures even when application commits
stay the same. Asset directories also include a digest of the finished package
manifests: a forced recapture with different output gets a new URL. Earlier asset
revisions remain available.

## Automatic acceptance and failures

The trusted apply step stages only the two catalogs and new immutable channel
assets, then records their complete Git tree before creating the PR. The merger
requires that exact tree, PR identity, head, base and ordinary-file inventory. It
waits for current-head documentation and CodeQL checks and their latest workflow
attempts. Immediately before a SHA-pinned squash merge, it rechecks the sources,
tree, file scope, checks and master. It never checks out or executes PR code.

Visual inspection remains useful when changing the capture design, scenarios or
application interface: check readable labels, truthful example-data captions,
availability, pacing and controls. These checks measure source and coverage;
they do not establish real provider or playback success.

A failed refresh leaves the accepted catalog and media untouched. Inspect the
failed Actions step and capture-manifest artifact, repair the fixture or scenario
for the selected source, and rerun the workflow. Never mark a failed selector as
an unavailable feature to make a run pass. A source/head race requires a new
selection and capture; an older artifact must not be applied to newer inputs.

The proposal job downloads each selected channel by its exact artifact name into
`proposals/release` or `proposals/dev`. Keep those destinations explicit: the
download action extracts a single matching artifact directly at its target path,
while multiple pattern matches can introduce artifact-name subdirectories.
Each selected channel must contain its own `plan.json`, `frontend/` and
`showcase/` before validation. Failed or unselected channels are not substituted.

The capture job has read-only repository permissions and no release credential.
A separate job starts from the trusted documentation commit, validates downloaded
data without executing generated scripts, and uses the existing release
credential only to create and accept the exact validated media PR. No application repository is
modified.

For local iteration and the capture/package commands, see the
[capture instructions](README.md). Partial captures are useful for review but
cannot replace an accepted channel package.
