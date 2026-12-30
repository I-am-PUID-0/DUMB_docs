---
development_only: true
title: InfiniDysk 2 Installation and Upgrade
description: Review InfiniDysk 2 installation, guarded major upgrades, rclone or native FUSE mounts, library paths, recovery, and native PostgreSQL conversion in DUMB.
icon: lucide/arrow-up-circle
---

# InfiniDysk 2 installation and upgrade

DUMB keeps **InfiniDysk 1 (legacy)** as the default. **InfiniDysk 2** has stable
upstream releases, but a different native runtime, data layout and feature set.
[Review the differences](#choosing-1x-or-2x) before choosing it.

For a new empty installation, select **InfiniDysk 2** directly in onboarding's
[Installation choices](../frontend/onboarding.md#installation-choices). This
opens the guarded wizard in fresh-install mode: preview, prepare the selected
official 2.x runtime, then explicitly activate it. **Installing 1.x first is not
required.** Existing 1.x installations remain on 1.x until you deliberately use
**Tools → InfiniDysk 2 migration** and complete its separate migration workflow.
Fresh installations and services already running 2.x do not receive upgrade
invitations. An enabled, eligible 1.x service with existing data can show an
optional invitation: **Review upgrade** opens the wizard, **Remind me tomorrow**
or **Remind me in a week** hides it for that period, and **Don't show again**
hides that invitation until you restore it. Supporting builds save these choices
for your signed-in DUMB account across browsers; authentication-disabled access
uses a shared profile. Older unsupported backends label their choices as
browser-only. Manage them in
[Settings → Notifications → In-app notices](../frontend/settings.md#in-app-notices).
The service's **Tools** menu remains available.

These preferences do not hide progress or required recovery for previews and jobs
you have started. During onboarding, those status notices appear below the
controls.

The wizard requires DUMB API **2.24.0 or newer**, explicit InfiniDysk 2 capabilities
and migration protocol **1**. An older, unknown or temporarily unavailable
backend cannot start a migration. Previously discovered job identities and
recovery information remain visible. For a 1.x migration, review the **importer
version on the preview**. DUMB uses the verified **v2.4.0** importer for a
compatible source with history links. Older layouts without that column and
retained jobs prepared with **v2.0.0-beta.6** keep the earlier converter.
DUMB does not switch converters to retry a failed import.

An eligible fresh installation uses the
saved official **2.x** release selection, which defaults to **latest**.
Review the exact selected tag: a selected prerelease is still a prerelease,
even though stable 2.x releases are available. The pinned importer is not a
claim that all 2.x runtimes are beta.
After a fully completed activation, normal runtime updates can follow official
**2.x** releases; see
[updating after activation](#update-infinidysk-2-after-activation).
Selecting 2.x through a 1.x release or source field is refused.

## Choosing 1.x or 2.x

Stable does not mean full 1.x feature parity. Both generations provide the core
SAB-compatible Arr download API and WebDAV workflow. Generation 2 adds a native
Rust runtime and built-in FUSE, while retaining WebDAV as an alternative.
Choose against the features your installation actually uses, not the release
label alone.

Keep 1.x if you depend on its currently missing 2.x built-ins:

| Capability | Current choice boundary |
| --- | --- |
| Integrated search, indexers and Prowlarr | These built-ins are currently absent from 2.x. This does **not** prevent using DUMB's separate Prowlarr-to-Arr integration. |
| Addon routes, Watchtower, Preflight and Warden | Currently absent from 2.x; retain 1.x if they are part of your workflow. |
| Native sub-path hosting (`URL_BASE`) | 1.x supports it; native 2.x expects its own host/root URL. DUMB's capability-gated **Embedded UI** proxy is a separate adapter, not native sub-path support or a rewrite of signed playback origins. |
| OIDC read-only users | Native 2.x OIDC is admin-only; it does not provide 1.x's read-only role. DUMB also retains its separate OIDC-source migration blocker. |
| Global provider connection cap | Do not assume 1.x's global cap exists in 2.x; review each provider's allocation and other apps sharing the account. |
| PAR2 repair | Available in 2.x as an **experiment**, not equivalent to a fully qualified 1.x repair workflow. |

AltMount import is **not** a missing 2.x feature: upstream added it in
[v2.2.0](https://github.com/infinidysk/infinidysk/releases/tag/v2.2.0), including
SQLite/PostgreSQL sources and preserved links. Use the
[upstream AltMount procedure](https://www.infinidysk.com/v2/upgrade/altmount/)
for that source. DUMB's guarded v1-to-v2 importer described here is a different
workflow; it does not become an AltMount importer automatically.

Before deciding, check the selected version's
[official release notes](https://github.com/infinidysk/infinidysk/releases),
[version-pinned project status](https://github.com/infinidysk/infinidysk/blob/v2.2.0/README.md#status)
and [upstream comparison](https://www.infinidysk.com/v2/whats-new/#feature-comparison).
Comparison pages can lag releases; the older AltMount “not yet” entry is
superseded by its release notes. These limits can change in later versions.

## Choose your path

Keep major installation, recovery and the optional database conversion as separate decisions:

```mermaid
flowchart TD
    accTitle: Choose an InfiniDysk 2 installation or recovery path
    accDescr: Fresh installs and existing 1.x data use a preview and prepared candidate; failed work needs recovery, while an existing 2.x runtime has a separate optional database conversion.
    Start{"Current installation"}
    Start -->|Empty and eligible| Preview["Preview the fresh or migration target"]
    Start -->|Existing 1.x data| Backup["Keep independent backups"]
    Backup --> Preview
    Preview --> Passed{"Preview checks allow preparation?"}
    Passed -->|No| Blocker["Resolve the blocker without changing source data"]
    Blocker --> Preview
    Passed -->|Yes| Prepare["Prepare the generation 2 candidate"]
    Prepare --> Activate["Review and explicitly activate that candidate"]
    Activate --> Validate["Check accounts, mounts, imports and playback"]
    Start -->|Already on 2.x| Current["Keep the current runtime; review database conversion separately"]
    Start -->|Failed or interrupted| Recovery["Follow retained job recovery first"]
```

| Starting point | Workflow |
| --- | --- |
| Empty eligible installation | Preview the empty target, prepare it, then explicitly activate it |
| Existing InfiniDysk 1.x data | Back up independently, preview, prepare once, then review and activate that same converted candidate |
| Running InfiniDysk 2 with SQLite | Use the separate [native PostgreSQL conversion](#native-postgresql-conversion) only if wanted |
| Interrupted or failed work | Open [recovery guidance](#progress-cancellation-and-recovery) before changing settings |

Keep this page open for the complete procedure. Migration can interrupt storage and downstream applications; choosing a generation in setup does not convert existing data.

## Separate the choices

| Choice | Initial behavior |
|--------|------------------|
| Runtime generation | Keep 1.x until an explicit, validated 2.x installation or cutover |
| Mount | Preserve the existing rclone-over-WebDAV mount by default; native FUSE is an explicit alternative |
| Database | Import v1 SQLite or v1 PostgreSQL into a separate generation 2 SQLite database first; PostgreSQL conversion is optional afterward |
| Import strategy | Preserve existing outputs; changing generation or mount does not regenerate symlinks or STRM files |

InfiniDysk's native importer converts the generation 1 schema and data into the
generation 2 format while DUMB retains a recoverable original source. You can
keep generation 2 SQLite or later use InfiniDysk's native SQLite-to-PostgreSQL
engine. DUMB coordinates the backups, checks, service lifecycle and recovery
around those native engines.

For existing-data migration, the original 1.x runtime, configuration and data remain the rollback source,
locally by default or in the verified archive when local storage is reused.
Generation 2 program files and data use separate directories. The native runtime
uses its verified artifact; active 1.x branch/commit selectors are cleared in
the prepared 2.x configuration while the original selection stays in recovery.
Do not toggle the generation or provider fields to bypass the wizard.

A fresh installation has no v1 database to import and no original v1 runtime to
restore. Review its own retained job and recovery actions; do not install v1 or
invent a v1 rollback source to satisfy a migration-only instruction.

## Before starting

Keep independent backups of the source database, configuration, identity and
signing keys, symlink trees and existing STRM files. DUMB's retained migration
state is useful recovery evidence, not a replacement for those backups.

An existing source must meet the 1.3-era database schema floor checked by the
backend. By default its **InfiniDysk 1 download-task queue** must be empty after
applications stop. Supporting builds offer an explicit
[option to continue without queued downloads](#queued-downloads).
Failed history records alone do not block this queue check.

This check does not require deleting Sonarr history or media-library files.
If an Arr application reports a separate failed-download problem, review that
queue item and its actual error in the Arr application. DUMB does not
automatically clear those records. The release label alone does not establish
schema compatibility. Finish or resolve any existing namespace or database
migration before starting another workflow.

Sources with OIDC configured are currently blocked until the target policy has
been verified. The login/OIDC acknowledgement does not override that blocker.

Review every affected Arr, request producer and media server. Stop new imports,
playback and scans for the approved downtime. The preview records managed
mounts, enabled managed consumers and configured link roots. Check external
consumers, remote path mappings, library roots and signed stream URLs separately;
an empty recorded STRM list does not prove that none exist.

The major workflow validates the retained source and selected target dependency
orders before stopping managed processes. It stops dependants first, restores
the selected InfiniDysk service and mount, verifies delivery readiness, then
resumes the previously running consumers in dependency order. Sonarr/Radarr
therefore resume before a dependent Prowlarr. Configured consumers that were
already stopped remain stopped; DUMB does not enable unrelated applications.

The recorded migration scope determines downtime. Review its source, mount and
managed consumers before starting. Shared PostgreSQL, the DUMB API and frontend,
proxies and utilities outside that scope can remain running. A v1 PostgreSQL
source needs its database server available while DUMB captures and verifies the
snapshot. Green indicators for those other services do not mean that the
affected Arr, request or media applications are still running.

With a native FUSE target, the old associated rclone process stays stopped.
Rollback, or an older backend's test recovery, restores the original transport
when it was previously running. An upstream start failure or uncertain original-process
termination keeps recovery held instead of starting downstream consumers over
an unverified mount.

!!! warning "Contained import and provider reads"

    DUMB runs the actual upstream importer in a private environment.
    Writes outside its working candidate and general external networking remain
    denied. The host must support the required Linux namespaces, `nsenter` and
    Landlock ABI 3 or newer. Failed containment checks block the operation.

    Some older metadata needs NNTP article reads to recover segment sizes or
    inspect RAR volumes. Supporting builds provide a read-only relay restricted
    to the source's configured providers. It uses at most two connections per
    provider and four overall, respecting any lower configured provider limit,
    with one article request at a time on each connection. DUMB stops v1 and its
    affected managed consumers first so the source does not compete for those
    provider connections. Active TLS-enabled providers must pass certificate
    verification; an insecure legacy setting on an active provider is blocked.

    Temporary relay addresses belong only to the contained import. Normal
    provider settings are preserved for the restored v1 service and the live
    v2 runtime. Provider failures, unexplained omissions or incompletely proven
    media still prevent activation. There is no unrestricted network fallback.

A v1 PostgreSQL source also needs a backend-supported source snapshot adapter
and successful dump/restore proof. If that path is unavailable or unverified,
the preview blocks it. The major importer does not directly reuse the v1
PostgreSQL database as a generation 2 database.

### Queued downloads

DUMB checks the available live queue before large preview scans. It checks again
after stopping the affected applications, before PostgreSQL backup and full file
checks. A live count is advisory and can change before that stopped-source
check. If the live queue cannot be inspected, its count is unknown.

By default, finish the pending tasks before migrating. On a supporting backend,
**Continue without queued downloads** instead excludes the entire captured queue
from the private database supplied to the v2 importer. It does not cancel jobs
through the live v1 API or delete the original queue, completed/failed history,
library files or blobs. The original database and recovery backup retain those
queued jobs.

Review the displayed policy and count in the fresh preview. Changing the option
requires a new review before preparation. The running job reports its captured
count; an omitted count is confirmed only after the private importer database
has been verified. This choice applies to the whole queue, rather than guessing
which jobs are failed.

Preparation retains the original pending queue for recovery. Rollback restores
that queue to v1; the older separate test flow also restores v1 when it ends.
After activation those jobs are absent from v2, and Arr applications may submit
them again. This option is for an existing v1-to-v2 upgrade only; older backends
keep the empty-queue requirement.

## Choose migration storage

**Migration backup location** is where DUMB saves the verified v1 recovery
archive for this migration. It does not select the live v2 database location.
Choose the existing local backup tree or
[registered local/NAS archive storage](backup-storage.md). To use a share,
mount it inside the DUMB container first, then expand **Register a backup
destination** and register that existing directory.

Registration does not move existing files or set a global default. The separate
**Global default** controls save or clear that preference. Review the selected
location and its available space in each new preview.

### Choose what stays on local storage

| Choice | What DUMB does | Space to allow |
|--------|----------------|----------------|
| Keep v1 local (default) | Retains the original v1 installation and creates a separate migration candidate. | The original, recovery archive, candidate and new v2 output can coexist. An external backup location moves the archive off local storage. |
| Reuse v1 directory (avoid a second copy) | Verifies the recovery archive, then reuses the original local data as the candidate. | Avoids a second complete local source copy. Old blobs still occupy local storage while the new v2 database grows. |
| Move legacy blobs to migration backup location | Verifies the recovery archive and a separate copy of the legacy blobs on the selected share, then removes the corresponding owned local blob files. | Frees their local allocation for v2 output. The share needs room for both the recovery archive and expanded legacy input. |

The last two choices are separate, explicit options on supporting backends.
Selecting a migration backup location alone keeps v1 local. Both require a
registered destination on a different filesystem and a supported local
source/candidate layout. Mounted source roots or incompatible layouts block the
preview. Generate a new preview after changing the storage choice.

### Which storage choice is fastest?

The quickest choice depends on the disks, the share and the source data. Saving
local space can add transfer and verification work. The preview's **How storage
affects migration time** comparison explains the work for the selected layout;
it is not a benchmark or a promised finish time.

There is no storage mode that is always fastest. Compare the work each one adds
and where that work happens:

| Choice | Work that differs | When it can help |
| --- | --- | --- |
| Reuse v1 directory | Avoids a second complete local candidate copy, but relies on additional reads of the verified recovery archive before reuse and at later acceptance boundaries. | Local copying is expensive and the separate recovery destination is fast and reliable. |
| Keep v1 local | Reads and writes an additional complete candidate copy while keeping the original tree locally. | There is enough local capacity; the original local tree remains available for recovery. |
| Move legacy blobs externally | Adds a separate blob transfer, readback and file checks; the importer then reads those blobs from the selected storage. | Local space is too limited for the other choices. It trades additional external work for released local space. |

**Keep v1 local can be fastest when local storage is fast and the recovery
archive is on a slow share.** **Reuse v1 directory can be faster when avoiding
the local copy saves more time than its additional archive reads.** Reuse can
therefore take longer even during preparation. External blob staging is primarily
a way to make the migration fit on local storage; it also makes importer reads
and individual file checks depend on the external storage.

A fast separate disk can beat a busy local disk. An archive stored on a slow NAS
can dominate any choice: writing it, reading it back and later rechecking it are
separate passes. Thousands of small files can take longer than their byte count
suggests. Reusing the source still needs room for the new local v2 database and
does not bypass integrity checks. The comparison accounts for the selected
workflow; source-derived byte budgets describe work, not measured disk or network
performance.

Restoring v1 changes the comparison. Reuse and external-blob modes need to read
the recovery archive, write v1 back locally and verify the restored files. Keep
v1 local retains that original tree. A failed attempt, a requested restore or
the older **Test migration** flow can therefore make reuse slower overall,
even though its preparation copies less. The comparison shows preparation and
restoration work separately so that this tradeoff stays visible.

For scale, reading **60 GiB once at a sustained 100 MiB/s takes about 10 minutes
14 seconds**. At **12 MiB/s it takes about 1 hour 25 minutes**. Two complete
passes take roughly twice that transfer time before file-opening, hashing,
database and other overhead. These are arithmetic examples, not measured speeds
for your installation. Use the job's current measured pace for its current pass.

Other work is independent of the storage choice. A v1 PostgreSQL source needs
its snapshot, independent restore and SQLite export checks. The native importer
may need provider article reads to reconstruct older metadata; provider latency,
missing articles and retries can dominate the conversion. None of the storage
choices removes that work. Preparation runs the native conversion once and
retains its result for activation; the older separate test/start workflow
repeats conversion when the actual migration starts.

### Reuse local v1 storage

**Reuse v1 directory** avoids a duplicate source tree; it does not make the
old blobs disappear or increase reported free space. DUMB stops v1 and its
affected consumers, writes and verifies the complete recovery archive, then
reuses the original local data as the private candidate.

Native conversion still writes a new v2 database. Allow space for that output,
runtime files, local verification scratch and safety headroom. The preview
includes a conservative estimate because native metadata and compression
formats differ from v1.

### Move legacy blobs to migration backup location

This option also reuses the local source, but moves its legacy blob input out of
the way before native import. DUMB first verifies the complete recovery archive,
then copies and verifies the legacy blobs separately on the selected storage.
It frees the corresponding local blob files only after that copy is verified,
then checks the actual available local space again before import. Preview's
projected release is an estimate, not free space already available to use.
The importer reads that expanded legacy input without changing it while writing
the new v2 database locally.

Copying, preparing access permissions, reading back the staged files, checking
the retained local input and releasing the verified local files are separate
steps. A completed copy does not mean its readback has finished. Network storage
can spend substantial time checking many small files even after all bytes have
been transferred. DUMB can read the input and archive again at later verification
boundaries; keep the share available until the job reaches its confirmed result.

The recovery archive and expanded input have different jobs: the archive can
restore v1, while the expanded files let the importer read individual legacy
blobs. DUMB needs space for both on the share. Moving only the archive does not
free the local blobs, and an expanded input copy does not replace the verified
recovery archive.

Active SQLite databases, DUMB job/control state and PostgreSQL dump/restore
verification scratch still require local storage. External blob input can be
on a mounted NAS share; it is not a request to run the live database there.
Do not manually move the source or replace blob paths with symlinks to bypass
the workflow.

After a successful accepted import or a completed v1 restore, DUMB attempts to
remove only that job's recorded, unchanged expanded input. The verified recovery
archive stays available. If the working copy cannot be safely removed, the job
reports that staging cleanup needs attention and retains its evidence. A changed
directory is kept for review; do not delete it just to clear that warning.

### Recovery when v1 storage is reused

The verified archive is the v1 recovery source for both low-space choices.
Source recovery or rollback can need to remove the owned v2 candidate before
restoring v1 from that archive. Keep the selected storage mounted and readable
through migration and any recovery.

Review the archive-recovery acknowledgement before continuing. Restoring v1
takes time and needs local capacity; later v2 writes are not merged into v1.
An unavailable, replaced or damaged recovery archive keeps recovery held;
DUMB does not start v1 over an empty directory. Import needs its expanded legacy
input, but recovery restores from the verified archive if that working copy is
missing. After an interruption, reconnect the same storage and use the job's
recovery action. Keep its files and evidence until recovery completes.

For a migration that moved legacy blobs externally, **Rollback** starts a
persistent recovery job and returns before the archive has finished restoring.
Follow that job until v1 and its retained services are restored; keep the
container and selected storage available while it runs. Returning to the panel
or refreshing status does not restart the restore.

## Review and run

The preview inventories the complete source data and runtime trees and checks
copy capacity. Filesystem entry counts include application blob stores and any
build or dependency directories inside those trees; they are not counts of
titles or media files. The storage review shows source entry counts and logical
size, then each filesystem's required space, available space, shortfall and status.
Required space accounts for the selected storage choice: recovery archive,
candidate or staged legacy input, new v2 output, PostgreSQL verification and
restore overhead when applicable, up to 512 MiB for the inventory manifest, and
a safety margin. The review shows local and external requirements separately;
paths on the same filesystem share one budget. An unavailable estimate does not
pass the capacity check.

On supporting builds, **Preview migration** shows the request immediately,
then follows the background check's current stage. Scanning a large installation
can take time, especially on slower storage. Services keep running during preview; DUMB does not
copy, move or remove source files. You can close the panel and reopen it to
follow the same check. Use **Cancel preview scan** to stop it; this does not
start migration recovery.

A completed preview remains available for review until its authorization expires.
The review period starts when the scan finishes. If a connection fails, use
**Refresh status** before starting another preview; a lost response does not mean
the check stopped.

These estimates do not reserve space. DUMB checks capacity again before copying;
keep enough space available throughout the operation.

If an inventory or capacity check blocks the preview, keep the original
installation and its files intact. Do not bypass the check, truncate the
inventory or delete blobs or build files to get past it. Review the configured
source locations and available space, and resolve the blocker before retrying.

1. Open the guarded tool from onboarding's **Installation choices** for a new
   empty installation, or the service's **Tools** menu for an existing one.
   Review the detected fresh/migration mode, any source, target directories,
   database and exact mount path.
2. Keep **historical rclone over WebDAV**, or explicitly choose **native FUSE**.
   For a fresh rclone installation, first enable one managed InfiniDysk
   rclone mount at the exact library path. The wizard does not create an owner
   or take over a different mount. If you do not have one, choose native FUSE
   after checking the requirements below. Review the path in every consumer.
3. Generate a preview. Review its checks, blockers, warnings and recorded scope,
   including the queued-download policy and any observed count.
   Existing migrations preserve the exact mount path; they do not rename the
   virtual library namespace or change import strategy.
4. Review and accept the acknowledgements displayed for this mode, including
   the selected release/features, downtime, login/OIDC policy and downstream
   paths, then type the displayed confirmation. Existing-data migration also
   requires the independent source backup; fresh mode has no v1 source to restore.
   Review the selected 2.x release and its differences from v1; this is not a
   blanket acknowledgement that stable 2.x is beta. Review the exact importer
   in the preview, especially if an older source needs the beta converter.
   Fresh mode does not run an importer.
   The downstream review confirms existing Arr/media mount paths, remote path
   mappings, symlinks and STRM origins, and that external writers/scanners are
   stopped. It is an operator review, not an automatic audit of external players.
5. Select **Prepare migration**, or **Prepare InfiniDysk 2** for a fresh
   installation. DUMB captures the recovery state, runs InfiniDysk's native
   conversion in the isolated candidate and verifies it. A fresh installation
   prepares an eligible empty target instead. Follow the persistent job;
   accepting the request does not mean preparation has finished.
6. When the job is ready for activation, review the import report for existing
   data, any omitted items, the mount choice and recovery information. The candidate is kept
   for this job. **For existing-data migration, v1 and its affected managed
   applications remain paused during this review.** In fresh mode, follow the
   displayed target/consumer status instead. Keep external writers stopped and
   required storage connected.
7. Select **Activate prepared InfiniDysk 2** and type its exact confirmation.
   DUMB activates **the same prepared candidate**, checks live delivery and
   resumes the previously running managed consumers. It does not repeat the
   native conversion. Complete the playback and downstream checks below before
   resuming external imports and scans.

Preparation does not select v2 for normal use. Closing the panel leaves the
prepared job waiting for your explicit decision; it does not restore v1 or
activate v2. To return instead, use **Restore v1**, or **Restore previous setup**
for a fresh installation. Do not change the source, candidate or migration options
while review is held. The backend rechecks the retained job and its proofs before
activation.

The prepared job and recovery evidence survive reloading and controller restarts.
After a restart, DUMB serves the installed API and frontend while holding normal
applications and background workers. Reopen the same prepared job; it remains
waiting for your guarded activation or restore decision. Use the direct frontend
address if a stopped proxy is unavailable. A restart does not activate v2.

If the completed activation or restore asks for a DUMB restart, restart the
container once, then verify normal startup. The affected v2 consumers may already
be running after activation, but unrelated applications and normal workers still
need that final restart. **Waiting for review alone does not require a restart.**
If the prepared state cannot be confirmed, preserve its evidence and follow the
offered recovery path.

### Retry a paused DUMB step

On supporting builds, a temporary storage or database-access error can pause a
retryable DUMB step instead of immediately restoring v1. The panel identifies
the step that stopped and offers a retry. Work completed before that step is
kept: retrying the converted-library check, for example, uses the same converted
database rather than repeating the native import, source capture or archive.
A long file or archive check can restart its current pass. A failed archive
transfer restarts that transfer after DUMB confirms removal of its incomplete
file; earlier source capture and database preparation stay retained. Transfers
do not continue from their last byte.

Review the error, reconnect the required storage or resolve the reported access
or free-space problem, then select **Retry this DUMB step**.
Nothing retries automatically. A repeated failure leaves the same job paused
for another decision. Keep DUMB and its required storage running, and keep
the affected applications and external writers stopped while deciding.
To abandon the attempt, use the job's cancellation control and follow the
confirmed restoration result.

Retry does not bypass changed or damaged input, an invalid report, failed
ownership checks or uncertainty about whether a migration helper stopped.
Those conditions still block continuation and retain the recovery path.
The native import's reported omissions have their own
[review and acceptance decision](#review-native-import-omissions); retrying a
DUMB check does not ask the native importer to repair missing items.

Reloading the page can reopen the paused job. **Restarting DUMB cannot resume
this failed-step checkpoint:** the old worker is gone, so the job instead offers
its retained recovery path. This differs from a fully prepared installation
waiting for activation, which has its own restart-safe verification record.

### Fresh preparation reports a changed runtime

An eligible empty installation uses the selected official 2.x release; the
pinned importer is only for converting existing 1.x data. Supporting
builds verify a fresh candidate against its selected runtime and retain the
exact prepared runtime and database fingerprints for activation.

If fresh preparation reports **The pinned native runtime changed**, first
check the installed DUMB and InfiniDysk versions. An older DUMB build can reject
a newer official fresh-install release because it applies the importer's
fixed-version check. The message alone does not establish that someone changed
the installed files. Update DUMB to a build with fresh-runtime validation, keep
the job and recovery evidence, and follow its offered recovery action before
starting another preview. Do not force the importer version, edit fingerprints
or delete the retained job to bypass the check. A genuinely changed prepared
runtime or database still blocks activation.

### Older backend: separate test and migration

A backend without prepared-activation support keeps the earlier
**Test migration → Start migration** workflow. For existing data, a successful
test matching the reviewed plan is required. DUMB stops the test candidate,
restores v1 and its previously running consumers, and can remove the job's full
private candidate while retaining backup and verification evidence. Starting the
migration later repeats native conversion in its new working candidate.

A successful test refreshes its matching preview authorization for 30 minutes.
Changed options or source facts require a fresh review and test. Failed tests
retain investigation evidence; low-space recovery can remove the owned candidate
before restoring v1 from its verified archive. A fresh installation still has to
prove that its target is eligible and will not overwrite existing data.

Closing the panel or visiting another page does not cancel the backend job.
The global notice reopens progress or recovery after navigation and reload.
Only opaque job and pending database-request identities are saved for browser
recovery; preview authorizations and database passwords are not. A transport
error does not prove that a job stopped.
Refresh status before retrying, and retain an unconfirmed job's recovery evidence.

After a confirmed successful completion, **Dismiss** hides that job's completion
notice. Supporting builds retain the choice in your account's in-app preferences,
separately from upgrade-invitation reminders. The migration and database-conversion
tools still retain the job, its results and any available rollback action.
Active or unconfirmed work, errors, required restarts, unfinished service recovery
and required cleanup cannot be dismissed; a new recovery or cleanup requirement
makes the notice visible again. Restore visibility through
[In-app notices](../frontend/settings.md#in-app-notices), not by deleting job state.

The migration view refreshes status automatically while visible and rechecks it
when you return. These checks do not repeat preview, preparation, activation or legacy test
request. Use **Refresh status** if a connection is interrupted. Supporting builds
also refresh the affected services from their actual process status; if that
read fails, their indicators become unknown until status can be confirmed.

### Progress, cancellation and recovery

On supporting builds, **Migration stages** shows the required steps for this
job in order and updates with its automatic status checks. A typical existing
v1 preparation follows this path:

1. Check the plan and available storage.
2. Pause the affected managed applications.
3. Capture and verify the source database, when the source uses PostgreSQL.
4. Save and verify the v1 recovery state.
5. Prepare the import input for the selected storage choice.
6. Run InfiniDysk's native conversion.
7. Validate the import and reconcile the retained evidence.
8. Wait for your activation or restore decision.
9. Activate the prepared candidate and verify live delivery.
10. Resume the previously running managed applications.

Fresh installations omit steps that do not apply. Optional conversion of an
already running v2 SQLite database to PostgreSQL is a separate workflow; it is
not the source-database step above. Older separate tests show their v1 restore
and candidate-cleanup steps instead of an activation decision. Failure recovery
appears as its own restore branch; restoring v1 does not complete the remaining
v2 activation stages.

Each step has a status such as queued, in progress, completed, waiting for your
decision, failed or not run. DUMB marks a step complete only when the relevant
work records its completion. An older retained job may have no historical step
records; the view identifies that missing evidence instead of marking all
earlier stages complete. A completed preview shows a plan of the stages, not
evidence that any migration work has run. The number of completed stages is not
a percentage of elapsed time: one import or archive check can take longer than
several other steps combined.

The displayed phase distinguishes native import, DUMB validation and source
recovery. Progress is shown while work is running; a finished job shows its
result and next step. Native counts and any time estimate describe that phase
only, rather than an overall completion percentage. Unknown counts do not
establish completion. **Native stage: done** means the upstream conversion
finished; DUMB still needs to reconcile its report and database identities.
A prepared candidate waits for explicit activation with its affected applications
paused. Activation must validate the live target before normal v2 work starts.
Only the older separate test flow restores v1 automatically after a passed test.

Before pausing applications, supporting builds show the current filesystem
scan's entries, measured pace and, when possible, approximate time remaining
**in that scan**. An earlier review can supply its approximate entry total.
Each new scan starts a separate estimate; the operation's elapsed timer keeps
counting across phases.

DUMB pauses the time estimate when the total is unknown, the measured pace is
not ready, the count grows beyond the earlier estimate or measurements are more
than 30 seconds old. The scanned count and elapsed time remain useful while an
estimate is unavailable. Later copying, database checks, native import and v1
recovery have separate work, so this estimate does not predict the whole test's
finish time. Older backends show their existing stage and message without a
scan estimate.

Supporting builds also show bytes or entries processed for the current archive,
input-copy, verification or restoration pass, with measured pace and approximate
time remaining when available. Archive writing can use an estimated total;
archive readback and restoration use the retained archive's size. Each new pass
starts its own counters and estimate. These numbers do not predict the whole
operation's finish time, and reaching the byte total does not establish
that integrity checks or service recovery have passed.

After InfiniDysk finishes conversion, DUMB shows its own record checks separately:
reading the original and converted library and history, comparing download
history, and verifying file records and their source details. Each pass shows
records processed, its total when known, elapsed time and a measured pace with
an approximate time remaining **for that pass**. Reading larger metadata files
shows bytes read instead of counting a file as complete before it has been read.
These checks continue after the native importer reports **done**; an import count
alone does not establish that the converted library or history was preserved.

The converted SQLite database's integrity check shows elapsed time and regular
status updates. SQLite does not expose a useful total for that check, so DUMB
keeps its progress indeterminate and does not invent a percentage or finish time.

An unknown total, a new or stale measurement, or work exceeding an earlier
estimate can leave time remaining unavailable. A failed or cancelled attempt can
still need a lengthy v1 restoration. Follow the job's confirmed outcome.
Copy completion alone does not mean preparation or recovery has finished.

For PostgreSQL source snapshots and verification, supporting builds show the
current phase and observed table or row counts when available. These describe
database preparation, not how many media files have migrated. Stages without a
measurable total remain indeterminate; a quiet counter alone does not establish
that the worker stopped.

| Result | What to do next |
| --- | --- |
| Cancelled before applications paused | DUMB left the source unchanged. No restore is needed. Obtain a fresh preview before another preparation. |
| Checks failed before applications paused | Resolve the blocker and obtain a fresh preview. No source restore is needed. |
| DUMB step paused; retry offered | Resolve the reported temporary problem, then retry that step using its current confirmation, or cancel and follow restoration. Earlier completed work stays retained. |
| Prepared; waiting for activation | Conversion and preparation checks passed. Applications remain paused. Review this job and explicitly activate its candidate, or restore the previous setup. |
| Preparation failed or was cancelled, with v1 restoration confirmed | v1 is available again. Resolve the reported error and obtain a fresh preview before trying again. No additional recovery action is needed. |
| Older backend: test passed | v1 and its previous managed services were restored. Review the matching preview and start migration while its authorization remains valid. |
| Older backend: test failed with v1 restored | Resolve its error, obtain a fresh preview and repeat the test. No additional source recovery is needed. |
| Recovery required | Restoration or target recovery has not finished. Preserve the evidence and use the job's offered action; do not assume either installation is ready. |
| Migration completed | Validate running v2, downstream paths and playback before resuming normal imports and scans. |

Restoring v1 after a failure does not make the preparation or legacy test successful.
Likewise, a retained archive or an available rollback control does not by itself
mean that recovery is running. Follow the job's result and reported error.

CIFS/SMB shares can finalize file timestamps when an upload closes. Supporting
builds record those closed-file values before later checks; every copied file
still needs complete content verification before local blobs are removed.

A failed input check can identify the source or staged copy, entry type, changed
metadata fields and a digest reference without exposing the original path.
Preserve that reference and the job evidence when reporting a failure; do not
change timestamps, move files or delete retained input to make a check pass.

Bulk migration work has **no fixed overall time limit**. Large file copies,
PostgreSQL dump and restore verification, and native import can take longer on
slow local or network storage. DUMB does not stop a running worker just because
an elapsed-time or inactivity threshold was reached.

After 30 minutes without observable native progress or provider-read activity,
DUMB shows a warning and keeps waiting. A status polling heartbeat or changing
time estimate does not clear that warning; observed progress does. PostgreSQL
steps similarly warn when their activity cannot be observed. A warning is a
reason to review the current stage, not proof that the operation has failed.
Actual process failure, a failed native report or failed verification still
stops acceptance and preserves the recovery path.

A supporting backend offers **Cancel migration** while its current job permits
restoring v1. Use that job's exact confirmation. Cancellation is cooperative:
DUMB records the request and waits for an owned checkpoint. If cancelled before
applications were paused, the job confirms that the source was unchanged; no
restore is needed. Once execution has begun, DUMB stops the contained native
writer and restores v1 before reporting completion. Once the live v2 target has
been exposed and may have accepted writes, cancellation cannot silently restore
v1. Closing the panel does not request cancellation.
A slow or blocked operating-system I/O call can delay a cancellation checkpoint;
wait for the job's confirmed outcome rather than assuming the request completed.
Keep imports, scans and playback stopped while source restoration or recovery runs.

After a controller restart, or if recovery fails, review the retained job's
current authorized actions. A pre-activation job can offer **Restore v1**
(**Rollback** on the older flow) with its exact confirmation to recover v1. A job that still blocks new work takes priority
over newer completed attempts in the migration panel; its current recovery
actions determine what can proceed. Low-space recovery
also requires the selected migration backup location to be mounted and readable.
Keep any expanded legacy input until the job no longer needs it.
Preserve the job files, native report, archives and any retained candidate.
If DUMB cannot confirm that its owned helper stopped, recovery remains held.
Rollback becomes available only after helper termination is confirmed; retain
the private recovery files while reviewing that state.
Deleting a database or job file to clear a lock can destroy the recovery path.

### Migration-state ownership after an upgrade

Retained migration records belong to the DUMB controller, not the InfiniDysk
service account. On supporting builds, startup validates eligible records left
with the currently configured service UID/GID and restores controller ownership
before inspecting recovery. This does not rerun a migration, change job contents
or clear a recovery hold. Retained databases, backup archives and migration
candidates are not part of this ownership repair.

Unknown owners, invalid records, unsafe links or shared payload permissions still
need review. DUMB keeps normal applications paused when recovery state cannot be
trusted; its configured API and already-installed dashboard can serve the
recovery-only control plane. A disabled or missing dashboard does not get
installed automatically during recovery.

If startup reports unsafe migration-state identity or permissions, preserve the
logs and the complete retained migration directory before making changes.
Do not delete records, loosen permissions or recursively change ownership of
the migration tree to clear the error. An older build without this repair may
need an updated DUMB image or native controller; review any remaining ownership
problem against the actual controller and configured service identities.

### Recover v2 activation or pending consumers

Starting the live v2 target establishes a different recovery boundary from the
isolated prepared candidate. It may already contain new writes. DUMB retains that target
and the original v1 recovery evidence instead of automatically restoring v1
because a later activation check or downstream start failed.

After native health and the selected delivery mount are verified, DUMB records
the accepted cutover before resuming the previously running consumers. A
consumer start failure leaves that cutover retained and the job held for service
recovery. Review the named failed and pending services and their reported reasons.
Ordered process launch is not proof that every Arr API or playback client is
healthy; verify those separately.

Backends advertising the guarded service recovery controls offer:

- **Verify/restart v2 and retry consumers**, or **Retry pending consumers** after
  accepted cutover. Type the job's displayed confirmation. The backend verifies
  the owned target, current configuration, native health and delivery mount,
  restarting its selected runtime or mount when needed. It then retries only
  the retained pending consumers in dependency order, without repeating the
  import or duplicating already-running services. This action can be available
  while the target still needs verification; a failed verification keeps the hold.
- **Finish with pending services stopped** only when the backend has verified
  the v2 runtime and delivery mount. Review every pending service, acknowledge
  leaving those services stopped and type the separate confirmation. Completion
  retains their warnings as recovery history. Review their errors before
  starting them later.

A verified, explicitly acknowledged finish resolves the consumer-recovery
decision even when some services were left stopped. On supporting backends,
those historical pending or failed entries do not by themselves prevent
ordinary InfiniDysk 2 updates. Active migrations, unverified activation,
required staging cleanup and an outstanding DUMB restart still retain their
own guards. Existing v1 recovery files and backups remain saved.

If you already finished recovery on an older backend, refresh status after
updating DUMB to a build with this correction. DUMB recognizes the retained
verified acknowledgement; it does not require another import or editing the
migration records. Older or incomplete records without that evidence still need
review. A supporting dashboard can dismiss the completed notice while keeping
the recovery history available.

Status can also show current running/stopped process observations separately
from that history. Refreshing these observations does not start services or
rewrite the migration result. A running process does not establish that its
download-client connection, import workflow or playback has passed.

When resuming Prowlarr, DUMB omits its generated waits for managed Arr instances
that are now disabled. This does not remove custom or external waits from the
recovery start or change the saved migration configuration.

If DUMB started with only its recovery control plane, retry or finish can resume
retained services and complete the job before normal background workers have
been initialized. Follow an explicit **restart DUMB** instruction in the job:
restart the container, then refresh status and verify normal startup. The API
marks this condition with `result.restart_required: true`; a completed recovery
job alone does not replace that restart.

Keep media protections and retained evidence while recovery is held. Database
provider changes and old-installation cleanup remain blocked until the held
operation is resolved. Lost mount readiness or uncertain process ownership is
not a successful degraded migration; retain the data and follow the reported
recovery checks.

An older job that already activated v2 can lack the private target-binding
evidence required for these recovery controls. Such a held job needs manual
review of both retained v1 and existing v2 data. Updating DUMB does not invent a
new acceptance receipt or authorize blindly restoring v1; keep both data sets
and the job evidence while resolving its reported blocker.

After a healthy completed cutover, a supporting backend can offer a separate
manual v1 rollback. Its confirmation also requires explicitly accepting the
loss of writes accepted by v2. Preserve any v2 data you need first. This action
restores retained v1 state; it does not merge v2 writes into v1. A held activation
or consumer recovery does not offer this ordinary rollback.

### Review native import omissions

The job's import report distinguishes imported files, omitted files and their
reported reasons. Omitted files are absent from v2; a completed native import does
not establish that those files will be repaired or replaced automatically.

If the importer finishes and DUMB can account for every imported and omitted
file, the prepared installation can wait for your review. This includes items
skipped because of missing articles, provider or connection problems, source
incompatibilities, or another reported reason. Those reasons describe why an
item was skipped; they do not mean it is safe to lose or cannot be recovered.

1. Review the **Native import report**, including its imported and skipped
   counts. Expand **Skipped paths and reasons**, and choose **Show full native
   report** when the summary does not show every item.
2. Decide whether to keep this result or try to recover the missing items.
   Provider or connection problems may be temporary. To retry, choose
   **Restore v1**, resolve the reported problems, then prepare again. Nothing
   retries automatically.
3. To keep the result, explicitly accept the listed missing items, enter the
   displayed confirmation, then choose **Activate prepared InfiniDysk 2**.
   Those items will be absent from the v2 library. Acceptance does not repair,
   retry or delete them from the retained v1 recovery copy.

Acceptance applies only to this candidate's complete recorded list of missing
items and reasons. The dashboard's limited samples cannot replace that evidence.
Activating the prepared candidate does not run another import. v1 and affected
apps stay stopped while the prepared result waits for your decision.

On the older separate test workflow, cutover can omit the same items or fewer,
including none, when the complete
canonical source media and history census is unchanged. Every remaining omitted
identity, name, path and exact reason must match the reviewed evidence. An item
that succeeds at cutover no longer needs omission consent. New omissions or
changed identities or reasons require another verified review; there is no
generic allowance for a maximum number or percentage of skipped files.

The complete proof also binds referenced metadata and NZB blob contents;
identifiers alone do not establish that those bytes stayed unchanged. Validation
can therefore read many metadata files from the retained source. This proof uses
filesystem reads rather than adding NNTP requests. Keep its full private
evidence with the job; a bounded public sample cannot replace it.
Volatile health scheduling is excluded from this census. Changed source facts
or stale private proof require a fresh preparation and review, or a new test on
an older backend.

A lower count in one native import report is not accepted as a history-loss
tolerance. Every required completed and failed source-history identity must
still exist in the actual v2 database. Unsupported source states, invalid
reserved identities and missing required history remain blockers.

During preparation, DUMB keeps InfiniDysk's automatic history cleanup paused
until the converter stops, so older completed and failed records remain
available for this check. After activation, InfiniDysk's normal history
retention applies, including removal of completed and failed records older
than 30 days.

An unexplained missing file, ambiguous or unrecognized report format, changed
identity or name, database integrity failure, missing required history, or failed
containment check still blocks migration. Accepting missing items cannot bypass
these checks. A reported item-level reason, including a provider failure or an
unfamiliar reason, can be reviewed only when DUMB verifies the exact missing
files and the rest of the converted library.

Supporting builds show **Provider activity** while importing and retain those
observations after the importer stops. Provider numbers follow the captured
provider order. The counts distinguish requests, retries, article-not-found
replies, and connection or protocol errors without showing server addresses or
credentials. Expand **Connection and protocol errors** to see which step failed.
An attempt can recover through a retry or another provider, so these counters
alone do not mean a file was lost. Use the native import report to see which
files remain missing and whether the result can be reviewed. Older jobs may not
contain these observations.

The dashboard bounds its path/reason samples and identifies truncated details;
DUMB retains the full native report privately with the migration job. The
job's report action retrieves that plain-text report through the authenticated
API. Preserve that report and the retained candidate when investigating a
blocked import.
In low-space mode, recovery can need to release the candidate's storage before
restoring v1; the retained archive and diagnostic report remain protected.

## Mount and library continuity

Both mount choices expose InfiniDysk's virtual filesystem. Keeping
`/mnt/debrid/infinidysk` alone is insufficient: existing relative paths such as
`content/<category>/...`, completed-download paths, categories and link semantics
must still identify the same media.

| Mount | Consequences |
|-------|--------------|
| rclone over WebDAV | Native FUSE stays off. DUMB uses the generation 2 HTTP endpoint and Basic login, keeps `--links`, and keeps a 20-second directory cache even with optional refresh notifications. The first start uses the new endpoint without rewriting the saved command or credentials needed for rollback. |
| Native FUSE | Requires working FUSE access, permissions and mount visibility in every consumer namespace. The old associated rclone owner must stop and detach before the native mount takes its exact path. Rclone flags and optimizer recommendations do not apply. |

A foreign, ambiguous, busy or stale mount blocks a transition. DUMB does not
mount over another owner or force-detach a mount to make the check pass. Keep
unrelated rclone instances and shared storage workflows intact.

Before stopping the source, the native FUSE prerequisite check reports missing
`/dev/fuse`, `fusermount3`, or an explicit `user_allow_other` policy in
`/etc/fuse.conf` for a non-root configured mount owner. DUMB's image includes
that policy; review it in a custom image if the check fails. The check does not
edit the policy, detach a stale mount or change unrelated directory ownership.

For later native 2.x starts, DUMB can detach a confirmed dead FUSE mount at the
service's own configured path, then recheck the directory before starting
InfiniDysk. It verifies the mount's identity and user/group from kernel mount
information. Live, foreign, nested or uncertain mounts, and a native data lock held by
another process, still block startup. This recovery does not run during
migration previews or prerequisite checks. See
[native dead-mount recovery](../services/core/infinidysk-troubleshooting.md#native-infinidysk-2-reports-a-dead-mount).
For performance warnings after a successful native mount, see
[automatic native FUSE tuning](../services/core/infinidysk-troubleshooting.md#native-infinidysk-2-reports-fuse-tuning-warnings).

For symlinks, compare raw targets and verify they resolve through the selected
mount. For STRM files, preserve identity/signing material and the original
reachable origin and signed path. A valid token does not repair a retired URL
route. Generic preview/view links may differ between generations. DUMB's symlink
repair tool does not rewrite STRM URLs.

Choose any later symlink/STRM strategy change separately in InfiniDysk's native
configuration. A global STRM selection still produces symlinks for music and
book jobs. Validate playback from the actual media server/player network;
STRM does not establish compatibility with every media server or remove all
filesystem requirements.

## Native PostgreSQL conversion

After activating generation 2 and validating the running installation, open
**Tools → InfiniDysk 2 database
conversion**. This uses the native copy, synchronization and cutover engine,
not DUMB's generation 1 SQLite-to-PostgreSQL adapter.

1. For DUMB's own PostgreSQL, keep **Use DUMB-managed PostgreSQL** selected,
   choose a dedicated database name and select **Prepare database and review**.
   DUMB creates the empty database with the required settings and configured
   owner, or checks and reuses an existing compatible empty database. PostgreSQL
   must already be enabled and running; this action does not start or restart
   services. You do not need to run SQL or add the database to the ordinary
   database list first. For an external server, ask its administrator to prepare
   the empty destination described below, then enter its connection details.
2. Review the destination checks shown after preparation, including the
   physical cluster identity, database OID and schema. **Preview existing
   database** checks an already prepared managed destination without creating
   one. External destinations use **Check destination and review**.
3. Confirm backups and the destination reset acknowledgement, type the exact
   confirmation, then start native copying and synchronization.
4. When you see **Ready to switch — awaiting your approval**, the initial
   copy is complete. The job can stay in `syncing` indefinitely: SQLite still
   serves your library and PostgreSQL receives new changes. Closing the panel
   does not interrupt synchronization or approve the switch.
5. In **DUMB**, review both acknowledgements, type `SWITCH TO POSTGRESQL` and
   select **Switch to PostgreSQL**. Do not switch in InfiniDysk's own UI.
   DUMB never switches automatically. The native restart may retain its process
   ID; wait for DUMB to verify the provider and service health.

The ready notice requires a current, confirmed status check permitting the
switch for this job. If a check fails or a blocker appears, refresh status and
resolve it before switching. Zero pending changes or a completed table alone
does not authorize the switch.

Supporting builds save a visible job before preparing the SQLite recovery
snapshot. The panel shows destination checks, snapshot copying, snapshot
validation and fingerprinting, then native copying and synchronization. Large
snapshots can take time before any records reach PostgreSQL. Where available,
it shows snapshot pages or bytes, the current database table's copied rows and
changes waiting to synchronize. A table reaching its total does not mean the
whole conversion has finished; remaining-time estimates cover only the current
phase and are omitted when its work cannot be measured reliably.

The recovery copy uses a consistent point-in-time view while InfiniDysk keeps
accepting writes. This requires SQLite's write-ahead log (WAL) mode and enough
free space for the snapshot and the active write log. DUMB monitors storage
headroom; an unsafe mode or insufficient space stops preparation before native
conversion. It does not change the source database's journal mode.

If a snapshot copy restarts, its page count can go backward. The panel shows
the restart count and hides the phase's pace and remaining-time estimate.
Counts describe the current pass. A recent status check does not make an old
work measurement current; estimates require recent, reliable measurements.
Older backends without that evidence still show counts and elapsed time.

If **Start** times out, keep the panel open or reopen it. Automatic read-only
checks discover the saved job after navigation or reload. **Refresh status**
also works while a request is pending and reports whether the latest check
succeeded. An uncertain Start is retained without its token or credentials;
DUMB does not automatically send another Start. Keep checking status instead
of starting a second copy. Cutover still requires its separate confirmation.

### Library protection deferred the switch

If you see **Library protection deferred PostgreSQL cutover** (HTTP 409),
DUMB has not asked InfiniDysk to switch. Waiting for `syncing` to finish
will not resolve it.

Keep the current job. Do not reboot, cancel the copy, drop the destination or
try to stop services individually. DUMB can block normal service controls
while the conversion is active.

The interruption review requires **both** the backend changes in
[DUMB #613](https://github.com/I-am-PUID-0/DUMB/pull/613) and the dashboard
changes in [dmbdb #351](https://github.com/I-am-PUID-0/dmbdb/pull/351), or
equivalent revisions. Check the installed builds, not just the image tag.
An older backend or dashboard cannot offer this choice. Wait for idle servers,
check their API access and retry the normal switch in DUMB. Do not bypass
protection in InfiniDysk.

With both changes, review each affected server in the conversion panel:

- **Busy:** let playback, recordings or scans finish. Retry **Switch to
  PostgreSQL** for a fresh activity check.
- **Activity unknown:** no visible streams does not prove the server is idle. Check
  connectivity and the server's **Tools → Library Protection** setup. Silo
  needs a native application API key, not a compatibility key. See
  [media-server setup](media-library-protection.md#media-server-setup).
- **Could not stop:** review the DUMB logs for the named server and resolve the
  failed stop before retrying. Do not force the switch.

If a busy or unknown server blocks the switch, the panel may offer a separate
checkbox. Select it **only if you can interrupt all listed servers**. The button
then changes to **Stop servers and switch to PostgreSQL**. This can interrupt
playback, scans and recordings. The normal switch remains the safe choice.
If the review expires or the list changes, retry the normal switch to check
activity again.

### Prepare a PostgreSQL destination

Copying prepares a destination while SQLite stays current; switching providers is a later confirmation:

```mermaid
flowchart TD
    accTitle: Copy before confirming native PostgreSQL cutover
    accDescr: Explicitly prepare a managed destination or supply an external one, review its checks, copy while SQLite remains active and confirm provider cutover separately.
    SQLite["Validate the running generation 2 SQLite installation"] --> Database["Prepare the managed database, or supply a prepared external database"]
    Database --> Preview["Preview the exact destination"]
    Preview --> Valid{"Destination checks passed?"}
    Valid -->|No| Correct["Resolve the reported destination problem"]
    Correct --> Preview
    Valid -->|Yes| Copy["Confirm backups and start native copying"]
    Copy --> Sync["Wait for synchronization and offered cutover"]
    Sync --> Confirm["Review and confirm cutover separately"]
    Confirm --> Verify["Verify provider state, service health and playback"]
```

The conversion needs a separate, empty PostgreSQL database with DUMB's supported
`C` locale. **Prepare database and review** creates only the selected managed
database, with the correct locale and owner, then runs the read-only destination
preview. It does not copy library data or select PostgreSQL as the active
provider. DUMB refuses an existing nonempty or incompatible database and never
drops or changes it to make these checks pass. Keep the existing v1 database and
every other application's database intact.

The form never creates anything simply because it is opened or a name is typed.
If the preparation button is unavailable, update DUMB; older backends can only
preview a destination that has already been prepared.

<details class="geek-details" markdown="1">
<summary>External servers and technical alternative: prepare the destination with SQL</summary>

The following PostgreSQL 16 example creates a **new** database with an explicit
locale. Connect as a database administrator to a maintenance database such as
`postgres`, and run the statement outside a transaction. Replace
`example_role` with the existing role that the conversion will use; for
DUMB-managed PostgreSQL this is its configured `postgres.user`. The managed
preparation button performs this setup for you. Choose an unused
database name and enter that same name in the conversion form.

```sql
CREATE DATABASE infinidysk_v2
  OWNER "example_role"
  TEMPLATE template0
  ENCODING 'UTF8'
  LOCALE_PROVIDER libc
  LC_COLLATE 'C'
  LC_CTYPE 'C';
```

`template0` permits an explicit locale even when the cluster was initialized
with another default. Adding an ordinary database-list entry alone can inherit
`C.UTF-8`, which differs from DUMB's supported exact-`C` destination contract.
Do not change an existing cluster's locale or drop/recreate an existing database
to make the preview pass. Select a separate, empty destination; retain the old
v1 database and all other applications' databases.

InfiniDysk's native tool can warn and continue with other collations; DUMB's
guarded workflow requires `C` so its supported destination keeps the intended
folder ordering and path-search behavior. See PostgreSQL's
[CREATE DATABASE reference](https://www.postgresql.org/docs/16/sql-createdatabase.html)
and the native [PostgreSQL preparation guide](https://www.infinidysk.com/v2/operate/postgresql/).
</details>

Successful playback after the major upgrade verifies the current SQLite-backed
installation. It does not establish that this separate PostgreSQL destination
exists or is reachable. SQLite remains current while native copying and
synchronization run; PostgreSQL is selected only after confirmed cutover.

### Destination preview problems

Preview failures concern the selected PostgreSQL destination. Resolve the
reported condition, then request and review a fresh preview:

| Reported condition | Next step |
| --- | --- |
| The destination database does not exist | For managed PostgreSQL, select **Prepare database and review**. For an external server, have its administrator create the dedicated empty database with the same name and role as the form. |
| Managed PostgreSQL is not enabled or running | Enable and start PostgreSQL from its service controls, then retry preparation. Database preparation does not start or restart services. |
| Database preparation is blocked by the current workflow | Follow the specific reason in the error. Refresh database-conversion status and resolve the reported migration, recovery, provider or native-state condition before preparing a destination. This does not mean the destination database needs to be created manually. |
| PostgreSQL rejects the credentials | Check the configured role, password and PostgreSQL connection/authentication policy. Keep credentials out of screenshots and shared logs. |
| Physical identity inspection is denied | Ask the database administrator to review the named permission in the destination database. Keep the identity check enabled. |
| The destination could not be verified | Check that the server is running and listening, the address/port and database name are correct, and the connection and TLS policies permit DUMB's selected connection. |
| The database does not satisfy DUMB's `C`-collation or emptiness checks | Prepare a different dedicated destination with the supported locale. Keep the existing database intact. |

Routine metrics, notifications and Seerr synchronization history do not block
database conversion. Active service or database changes, installation backup or
restore, and unresolved recovery can still block it; follow the reported reason.

<details class="geek-details" markdown="1">
<summary>Technical alternative: grant a specifically denied identity-inspection function</summary>

Ordinary PostgreSQL roles can normally execute the catalog identity function.
If an administrator has revoked it and the preview explicitly reports that
denial, the administrator can grant only the required function in the
**destination database**, using the role selected for conversion:

```sql
GRANT EXECUTE ON FUNCTION pg_catalog.pg_control_system()
  TO "example_role";
```

This does not require making the application role a superuser. A successful
login alone does not establish that DUMB can verify the destination's physical
identity and safety requirements. PostgreSQL documents the
[control data functions](https://www.postgresql.org/docs/16/functions-info.html#FUNCTIONS-CONTROLDATA)
and [function privileges](https://www.postgresql.org/docs/16/ddl-priv.html).
</details>

### Copy, cutover and recovery

External credentials are sent only to the private backend preview and cleared
from the form. They are not returned in public status or browser job storage.
The backend checks the current job and physical source/target identities before
each destructive action; a changed target or stale preview blocks it.

!!! warning "Dedicated destination required"

    Native cancellation can empty the migration destination's tables. Never
    use a database belonging to another application or reuse the source as the
    destination. Cancel and rollback are offered only when their current
    backend guards permit them; do not call upstream cleanup routes to bypass
    those checks.

The native **cancel** and retained **rollback** actions require their own exact
confirmation and acknowledgements. Rollback restores retained SQLite state; it
does not merge later PostgreSQL writes. A fresh 2.x deployment configured directly
through `INFINIDYSK_DATABASE_URL` is environment-managed and disables the native
provider conversion UI. After upgrading to beta.12 or newer,
`INFINIDYSK_DATABASE_URL_FILE` can supply that URL from a secret file instead.
DUMB reads the file to identify the active provider and startup dependencies;
it does not save its contents. The file must be a readable UTF-8 regular file.
DUMB checks ownership and standard Unix permissions for the configured native
user/group; it does not verify ACLs. Native startup still has to read the file
successfully. Use one URL source. Neither variable converts an existing store.

Cancellation can complete with a nonblocking **native cleanup needs review**
notice while SQLite remains active. Retained private warnings can concern
PostgreSQL destination tables or SQLite change-capture cleanup. Review that
evidence under `/config/migrations/infinidysk-v2-postgres` before reusing the
destination or changing capture state. The private bundle also contains
connection credentials. If the native
warning calls for a restart, use a normal managed restart after reviewing it;
do not delete tables or provider files to clear the notice. A nonempty destination
still fails a later preview. If the job is confirmed cancelled and SQLite
is still active, prepare a **new, empty database** for a new attempt. Keep the
previous database intact.

Rollback can restore the retained SQLite source while PostgreSQL is unreachable.
DUMB records the restored file identity before restarting it. If mount recovery
is delayed, retrying verifies that same SQLite file and its health without
restoring over writes accepted since the first restart. A missing or replaced
file remains blocked for investigation.

#### InfiniDysk already shows PostgreSQL

If you switched in InfiniDysk's own UI, **do not switch again in DUMB**.
Keep DUMB running while you check the result. Do not start another copy,
cancel or roll back. Preserve PostgreSQL, both SQLite copies, the DUMB
job record, InfiniDysk's provider settings and independent backups.

DUMB can recognize the completed switch only if **DUMB started the transfer
and confirmed that InfiniDysk accepted it**. A migration started entirely in
InfiniDysk, an unconfirmed start or a **Native transfer disappeared** warning
is not proof of a successful switch.

- [DUMB #613](https://github.com/I-am-PUID-0/DUMB/pull/613) covers a job that
  DUMB last saw synchronizing (`syncing`).
- [DUMB #638](https://github.com/I-am-PUID-0/DUMB/pull/638) covers an
  earlier record: InfiniDysk may have finished and switched while DUMB
  still showed `copying` or `verifying`. Only startup on a build that
  **includes this change** can verify that record. The stages alone
  never authorize a switch.
- On an older or unknown build, **Refresh status** cannot add recovery
  support. Verify the replacement build, independent backups and the original
  configuration, data and database mounts before a planned update or container
  recreation. If you cannot confirm them, seek help before making changes.

**After a power loss:** Let the next startup on a compatible build check
whether the switch finished before power was lost. If InfiniDysk is still
copying or synchronizing, that is not a completed switch. DUMB does not
replay the switch or roll back to SQLite. It checks the saved provider
and the original PostgreSQL destination, verifies the SQLite snapshot taken
before copying and the original SQLite file retained at the switch, and
checks InfiniDysk health and the selected delivery mount. It can start the
recorded database and delivery services as needed. Normal service startup
continues only after verification. A running database or a working library
alone is not enough.

**If startup pauses for verification**, check the original database, data
mounts and service availability. **Refresh status** in the conversion panel
can verify a switch after a confirmed `syncing` stage. It cannot verify an
earlier copy record or start missing services.

For an earlier `copying` or `verifying` record, first identify and correct
the failed prerequisite. For example, restore access to the original mount
and verify that it contains the expected data. Only then restart DUMB once
to retry the startup checks. This retry does not require a verified message
in the panel. Do not repeat the copy or switch. If the cause is unclear or
verification still fails, stop and seek help rather than restarting again.

The [updated dashboard](https://github.com/I-am-PUID-0/dmbdb/pull/351)
shows the result:

- **PostgreSQL switch verified:** keep both SQLite copies and verify an
  independent PostgreSQL backup. If verification succeeded during startup,
  no extra restart is needed. If the switch was verified later in recovery
  mode and normal services are still paused, restart DUMB once. Check
  library access, imports and playback. DUMB does not offer rollback for a
  switch made outside DUMB.
- **PostgreSQL needs verification:** keep both databases and all recovery
  files. Follow the checks above. Do not edit provider files or treat this
  warning as permission to switch again.

If normal startup is paused and the dashboard is unavailable, use an
authenticated [status request](../api/infinidysk-v2.md#native-generation-2-postgresql)
(`GET /process/infinidysk-v2/postgres/status`) if the API is available.
Otherwise, preserve the installation and seek help. Share only redacted
status and relevant errors, never connection details, credentials or private
recovery files.

#### After a switch through DUMB

After confirmed PostgreSQL cutover, `infinidysk.sqlite.pre-postgres` is the
SQLite rollback copy. Keep it until you have a verified PostgreSQL backup and
deliberately choose to give up SQLite rollback. After that decision, the old
SQLite database is not a permanent startup requirement. DUMB checks the saved
PostgreSQL selection in InfiniDysk's database journal (`database.toml`) against
the effective provider, with no unfinished conversion. Removing the rollback
copy does not switch the provider back to SQLite or repeat the migration. The separate
`before-native-copy.sqlite` snapshot can lack writes accepted during conversion.
Do not remove `metrics.sqlite` or `warden.db` as conversion leftovers; they
remain separate live stores.

## Existing Arr download-client credentials

InfiniDysk 1.x could accept both the API key stored in its settings and the
separate `FRONTEND_BACKEND_API_KEY`. InfiniDysk 2 uses one **SAB-compatible
download API key**. Carrying the old frontend/backend variable into v2 does not
preserve that second accepted key. An Arr client using it can therefore return
HTTP 401 after an earlier migration.

DUMB keeps the generation 2 download-client key in
`infinidysk.env.INFINIDYSK__SAB__API_KEY`, visible on the service's **DUMB
Config** tab. An existing nonblank setting is preserved. If it is blank or
missing, DUMB leaves the native key unchanged at launch and saves its effective
value after the first successful native startup. For a prepared migration or
fresh installation, the verified candidate's key is saved at activation. A fresh
installation creates its key once. The saved value is reused across starts and
restarts; no manual key lookup or copy is needed. An explicit leaf setting
controls the next native launch; the old
frontend/backend variable is not used to replace the native key automatically.
After adoption, manage this key in **DUMB Config**. Save and restart InfiniDysk
to apply a deliberate change. The persisted leaf becomes a native environment
override on that next start; adoption does not change the already running
process's launch settings. A prepared candidate receives its saved key on first
activation.

After upgrading to beta.12 or newer, you can instead use
`INFINIDYSK__SAB__API_KEY_FILE` to read the key from a secret file. Keep either
the direct setting or its `_FILE` setting, not both. DUMB preserves the file
setting as the authority and can use the authenticated running key for managed
Arr synchronization; it does not replace the file setting with a plaintext key.

Use individual native fields and one source for each setting. DUMB reports a
prelaunch error for conflicting direct/file settings, duplicate case aliases,
or whole authentication, mount or WebDAV section overrides that hide
DUMB-managed fields. Resolve the named conflict before restarting.

For a new v1-to-v2 migration, DUMB verifies that the canonical v1 download API
key survives the native import. Before pausing v1, it also identifies and tests
the existing download clients belonging to the affected, running DUMB-managed
Radarr, Sonarr, Lidarr and Whisparr instances. Once v2 is active and those apps
resume, DUMB checks each proven client against the current native SAB key. If a
key change is needed, it updates only that client's API key, preserving its ID
and all other settings, and tests the result before completing consumer recovery.

If those checks fail, the accepted v2 installation remains available and DUMB
holds the affected consumer recovery for review. Use **Retry pending consumers**
or **Verify/restart v2 and retry consumers**, as offered; this retries the
retained client checks without repeating the native import or restoring v1.
DUMB does not create replacement clients or
adopt one merely because its name matches. Missing pre-migration proof, changed
client settings or ambiguous client identities require review.

Whole-section JSON overrides such as `INFINIDYSK__SAB` are refused during
v1-to-v2 migration: native section replacement can hide the retained download API
key. Remove that override or express the settings as individual
`INFINIDYSK__SAB__...` fields. An explicit `INFINIDYSK__SAB__API_KEY` is the native
SAB key override and must match the retained canonical v1 key during migration;
other individual SAB fields remain supported. The obsolete
`FRONTEND_BACKEND_API_KEY` is removed from the new v2 launch configuration; the
retained v1 source configuration is unchanged. If DUMB
requests renewed key proof, generate and review a fresh preview, then prepare a
new candidate. An older backend requires its separate test before migration.

After ordinary starts and restarts, DUMB also checks enabled managed Radarr,
Sonarr, Lidarr and Whisparr instances linked to the InfiniDysk core. It verifies
that the effective native key matches DUMB's configured key before synchronizing
verified managed client IDs. Successful migration proof becomes a retained
binding for those later checks. Missing dependencies get bounded startup retries;
ownership or configuration conflicts remain for review.

DUMB reports client-specific review separately for each Arr instance and
continues checking the other eligible instances. A temporary startup or guarded
operation can defer synchronization and receive bounded retries. A migration or
runtime recovery that needs your decision stays paused until that recovery is
resolved. A later normal restart starts a fresh reconciliation attempt.

An older completed installation without a binding can be recognized only when
its managed instance, exact client identity, local endpoint and category match
and its saved connection test already passes. A broken or ambiguous unowned
client is kept intact. If DUMB asks you to review an older connection:

1. In the affected Arr's **Settings → Download Clients**, open the existing
   InfiniDysk client. Verify its host, port and category belong to this
   InfiniDysk installation, then run **Test** with its unchanged saved settings.
2. If **Test passes**, leave the working API key and all other settings unchanged.
3. Only if Test reports an **authentication or credential error**, compare the
   client's API key with the canonical SAB download key configured in
   InfiniDysk's **DUMB Config** at `env.INFINIDYSK__SAB__API_KEY` (or its
   configured secret file when using `_FILE`). Correct only the API key if
   necessary, save, then run **Test** again.
4. For other failures, follow the actual Test error rather than replacing the
   credentials.

Once the saved client passes, DUMB can verify and remember the working
connection on its next synchronization, including the next normal restart of
that managed Arr.

Review each affected Arr separately; a working connection in one application
does not repair another application's saved settings. External/unmanaged Arr
instances also need manual review and remain outside automatic management. The
native administrative API key is separate; do not substitute it into an Arr
SAB download client.
Updating DUMB does not rotate working native credentials back to an old key.

Check any Arr notification or connection entries configured inside InfiniDysk
separately. A passing Arr download-client test verifies that connection only;
it does not verify InfiniDysk's notifications, an import or playback.

## Authentication with the retained backend port

When `backend_port` differs from `frontend_port`, DUMB runs a compatibility
relay so existing SAB, WebDAV and signed-stream URLs can retain their port.
The relay cannot preserve the original network peer identity, so DUMB locks
native **Required** authentication at launch while it is enabled. Native **Local** or
**Disabled** exemptions cannot be used through this relay.

The wizard reports this policy, and the native settings UI shows the
DUMB-enforced authentication lock. Explicit conflicting `INFINIDYSK__AUTH__MODE`
overrides are rejected before installation or migration. DUMB does not rewrite
the saved native authentication setting; the runtime override keeps it inactive
while compatibility forwarding is enabled, including after native UI/API changes.

To use native authentication policy without this relay, configure matching
backend and frontend ports. Review and update existing client and stream origins
before removing the old port. Authentication requirements on the native listener
then follow its own configuration. Setup and restart preserve an explicit
shared port for generation 2. If another service owns the port, both values
move together. Check any host mapping after a change. Generation 1 still
requires two separate ports.

## Check the active installation

After activation or a service update, open **Tools → InfiniDysk 2 migration**
and select **Check setup**. This checks the running service, not a release
preference. It does not install an update, restart a service or change settings.
If the control is missing, check that both DUMB and the dashboard support it
and finish any pending recovery first.

- **Arr categories:** InfiniDysk advertises the manual category as well as
  the saved list. A wildcard does not stand in for a named Arr category.
  For a missing category, check the linked Arr client and native SAB settings.
  If the list is locked, change it at its source. Older releases may require
  a service update or a manual addition before you retry setup.
- **FUSE tuning:** Support means the running release provides the required
  settings. It does not prove that the kernel accepted them. Check the
  [tuning result](../services/core/infinidysk-troubleshooting.md#native-infinidysk-2-reports-fuse-tuning-warnings)
  and read a file from the consuming application.
- **rclone refresh:** If offered, select **Enable rclone refresh** to notify
  the local managed mount when directories change. Restart InfiniDysk when
  idle, then check again. DUMB preserves custom endpoints, credentials and
  locked settings. If the RC port changes, review the old address in
  InfiniDysk before using it again. The short directory cache remains in place.

If a check requires a newer runtime, finish recovery before using the
service's normal update controls. Do not repeat the migration.

## Validate and recover

Before resuming normal work, verify queue/history/provider settings, timezone,
login and OIDC policy, virtual categories, existing symlinks, representative
file/range/seek reads, signed STRM playback and paths from each real consumer.
Run a deliberate test import only after those checks and review the resulting
Arr and media-server paths. A healthy process or a successful fixture test is
not proof of real provider/account playback.

On supporting backend and dashboard builds, **Embedded UI** displays InfiniDysk 2
through DUMB's own address. This also works when DUMB is reached through a reverse
proxy: the browser uses DUMB's service path, and DUMB forwards it internally.
The adapter preserves InfiniDysk's native login and security restrictions while
routing its pages, API calls and live updates.

Keep both DUMB and its dashboard updated. The embedded view checks a small
read-only routing endpoint independently of dashboard sign-in, while
InfiniDysk still handles its own login. If the embedded page says its routing
cannot be confirmed, check that both components contain this support and that
the backend is reachable. Disabling dashboard authentication is not required.

Direct access such as `http://server:3000/` and a dedicated reverse-proxy hostname
such as `https://infinidysk.example.com/` remain separate options. DUMB does not
change the native **Public URL**, existing playback URLs or the direct listener
to enable its embedded adapter. **Open in New Tab** remains available. Older
builds without the adapter continue to use that direct option.

InfiniDysk itself still requires the root of its own address; DUMB's adapter
provides the extra routing needed for its embedded service path. See the
[upstream reverse-proxy guide](https://www.infinidysk.com/v2/operate/reverse-proxy/).

SSO needs additional care. A provider or native callback configured for a
different hostname may send sign-in out of DUMB, and that external session may
not be available inside the embedded page. Use **Open in New Tab** for that
existing sign-in flow. An embedded SSO setup needs a callback registered for
DUMB's embedded path; changing the native callback can also change where direct
SSO access returns. Preserve working sign-in addresses until that setup has
been tested. Password sign-in does not require changing the native Public URL.

If the job is interrupted or needs recovery, keep the original data, any exposed
v2 target and private job evidence under `/config/migrations/infinidysk-v2`.
Use the offered action for that recovery boundary: retrying v2 service recovery
keeps the target, while an authorized v1 rollback restores retained v1 state.
Post-cutover rollback requires accepting discarded v2 writes; those writes are
not copied back. A failed rollback or unavailable recovery action needs
investigation before restarting imports, scans or services. Do not delete
retained state to clear a banner.

## Update InfiniDysk 2 after activation

Converting existing 1.x data keeps the fixed importer version through
preparation, testing and recovery. A fresh installation uses its selected
official 2.x runtime instead; a prepared candidate stays bound to the exact
runtime accepted during preparation. Once activation has completed and all
required service recovery and restart work is finished, DUMB releases any
internal migration pin. The active service uses
the same `release_version` and `release_version_enabled` controls as other DUMB
services; `runtime_generation` selects the appropriate installer.

Use the service's normal update controls to check for and install newer
official 2.x releases. Stable 2.x releases are available; review the resolved tag
and any prerelease warning rather than treating the entire generation as beta.
The installer can also accept supported official 2.x prereleases. It never
selects a 1.x or 3.x release. Leave
`release_version_enabled: false` to follow latest. To pin an exact tag, enable
that setting and set `release_version` to the exact official tag you reviewed.
An enabled value of `latest` or a blank value also follows latest. Disabled
release selection ignores any retained value. Native v2 does not use branch or
commit selection.

Existing `v2_release_version` settings are converted automatically when DUMB
loads the configuration; do not rename or delete the field yourself. Conversion
preserves the selected version. A completed migration's internal pin is
released once, while a later deliberate pin is preserved.

Historical rollback actions created with the older release-setting format are
unavailable after this change. DUMB retains their archives and source plans; it
does not convert those old rollback records. It may record that the migration
pin has been released. Recovery for new native runtime updates continues to use
the current update journal normally.

Your automatic-update preference is preserved. **Check only** continues to
notify without installing. Normal startup reuses the verified installed
runtime; it does not resolve latest or repeat conversion on every restart.
DUMB retains the exact installed release separately from ordinary settings.
If a container rebuild removes its program files, DUMB reinstalls that same
verified release. Changes to an API key or other ordinary settings do not
invalidate this record or select another release. Use **Updates** to install a
different release; a fresh installation or a requested update resolves latest.
Active preparation, migration, provider conversion, required restarts and
unresolved service recovery block runtime updates.

If GitHub limits release checks during startup or an update, follow the
[GitHub rate limit recovery steps](../services/core/infinidysk-troubleshooting.md#github-rate-limit-blocks-infinidysk-2-startup-or-updates).

Early 2.x installations may not have saved this record. At normal startup,
DUMB restores their missing program files using the existing configured release
selection, then saves an independent installed-release record. This works for
both migrated and fresh 2.x installations; no migration history or repeated
major migration is needed. Later container rebuilds restore the exact recorded
release. An existing installed-release or completed-update record takes
precedence over the configured selection, even if it contains an older pin.
Invalid records and unfinished updates still require their guarded recovery;
they do not fall back to the configured selection.

DUMB verifies the official archive, published checksum, exact release and commit
before stopping the service. Create an independent service backup before an
update. Starting a newer binary can upgrade its database schema. At that point
DUMB retires the old major-migration and provider-conversion rollback actions;
their retained backups are not deleted. Later recovery should use a compatible
backup rather than starting an older binary against a newer database.

If DUMB refuses an update during its initial checks and verifies that the
installed runtime is still safe, it leaves an already-running service running.
A failure after replacement but before the new program starts restores
the previous program files. A failure after launch retains the replacement,
previous program files and update journal, and stops automatic runtime rollback.
After resolving the reported problem, retry **Update** to start and verify that
same retained replacement. This retry does not download another release or repeat the major
migration. The installed-release record cannot bypass an unfinished update:
its retained configuration and recovery evidence must still pass the stricter
recovery checks. Interrupted work before launch or changed recovery evidence
needs inspection rather than an automatic retry.

## Retire the old v1 installation

After a verified cutover and real-library validation, the same migration panel
can offer **Retire the old v1 installation** for a migration that retained the
original local tree. Low-space migrations have already reused that data and do
not offer original-tree retirement. Their recovery archive remains separate from
temporary migration copies; keep it for recovery.
Keep independent backups and confirm successful playback and a test import
before retiring a retained local installation.

1. Select **Review old-installation cleanup** and review the exact old paths,
   estimated reclaim and retained backups.
2. Confirm playback, test-import and rollback-retirement acknowledgements, then
   type the server's exact confirmation.
3. Select **Retire rollback and remove reviewed v1 files** and follow the job.

Cleanup verifies the retained source backup and unchanged v1 files, then durably
retires automated major rollback before removing reviewed entries. Backups and
receipts remain retained; PostgreSQL databases, shared mounts and unrelated
libraries are not removed. Later v2 writes are never merged into a v1 backup.

After container recreation, **An original source alias changed** can refer to a
missing or recreated `/infinidysk` or `/nzbdav` shortcut even when the persistent
v1 data is unchanged. After updating to a build containing the container-replacement
cleanup fix, select **Review old-installation cleanup** again so the fresh review
verifies the retained old data, backups and current shortcuts. Existing path,
dependency and backup checks still apply, as does verification of the retained
removal plan for interrupted cleanup. Do not recreate symlinks or edit migration
receipts by hand; this shortcut mismatch alone does not require another migration.

If cleanup stops, the old tree can be partially removed and automated rollback
stays retired. Preserve the job and deletion-manifest evidence; use a fresh
review to resume the same removal plan. Changed files or mounts stop remaining
removal, and new files are retained rather than added to the deletion plan.
Do not delete backups or job state to clear a cleanup warning.

See [Process Management API](../api/process.md#infinidysk-2-workflows),
[Media Library Protection](media-library-protection.md),
[Symlink Operations](symlinks.md) and the
[generation 1 PostgreSQL migration guide](arr-postgres-migration.md) for the
separate existing workflows.
