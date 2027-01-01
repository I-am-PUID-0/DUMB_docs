---
title: Install Cache and Safe Updates
description: Understand DUMB's verified dependency and build caches, transactional service updates, automatic rollback, cache maintenance, and clean rebuild recovery.
icon: lucide/package-check
---

# Install cache and safe updates

DUMB keeps reproducible downloads, package-manager data, and selected compiled
service artifacts under `/config/.cache/dumb`. The cache accelerates container
startup, updates, and exact-source reinstalls without treating a cached file as
trusted merely because it already exists.

Service configuration, databases, media, persistent-data aliases, credentials, and active
runtime directories are not cache entries.

## Container recreation and accepted install targets

Restarting an existing container keeps its installed program files. Recreating
the container replaces its writable layer, so a program installed there may
need to be installed again even though persistent configuration and databases
remain available.

Supporting controller builds offer service-specific reuse:

| Service | Reused payload | Work that still runs |
| --- | --- | --- |
| [Audiobookshelf](../services/optional/audiobookshelf.md#program-reuse-after-container-recreation) | Verified server, web client and production native modules | Matching Node/native ABI, copied-payload integrity and native SQLite checks, followed by normal startup/readiness |
| Arr programs: Sonarr, Radarr, Lidarr, Prowlarr, Whisparr and legacy Readarr | Exact accepted native program bundle | Candidate verification before stopping the prior process; existing instance, database-family and readiness checks |
| [Bazarr](../services/optional/bazarr.md) | Verified program and image/path-bound Python environment | Python/native compatibility and program checks; the writable `bin` helper directory stays in place and outside artifacts |
| [Chaptarr](../services/optional/chaptarr.md#program-reuse-after-container-recreation) | Verified program, web client and private .NET runtime | Copied-payload integrity, native runtime/application checks and normal startup/readiness |
| Source overrides for [DUMB Frontend](../services/dumb/dumb-frontend.md), [CLI Debrid / Clyde](../services/core/cli-debrid.md) and [Zilean](../services/optional/zilean.md) | Controller-qualified program closure for an accepted exact source | Image/source identity and runtime compatibility checks; defaults still use the new image's bundled program |
| [Emby](../services/core/emby.md) | Exact accepted `.deb` and complete bundled runtime | Verified extraction and bundle/native checks, preserving Emby's existing non-dpkg-registered layout |
| InfiniDysk 2 | Official native release archive bound by its existing verified release digest | Existing release provenance, API, migration, recovery and readiness checks; no second migration authority is created |
| [Jellyfin](../services/core/jellyfin.md) | Authenticated exact-version server, web, FFmpeg and required dependency packages | Local package registration in dependency order and full package/native checks; newer shared dependencies are not downgraded |
| [Plex](../services/core/plex-media-server.md#program-reuse-after-container-recreation) | Verified exact-version `.deb` package | Normal package installation, installed native-version verification and application readiness |
| Phalanx DB and Riven Frontend | Verified source-selected program, built frontend where applicable, and Node dependencies | Exact Node/native/build compatibility, copied-payload and native checks, followed by normal startup/connection readiness |
| [Riven Backend](../services/core/riven-backend.md) | Verified source and image/path-bound Python environment | Exact Python/native compatibility and dependency/import checks; normal configuration supplies private environment files afterward |
| [SABnzbd](../services/optional/sabnzbd.md) | Verified source, translations and image/path-bound Python environment | Native SABCTools/version and image prerequisites, followed by normal service readiness |
| [Silo](../services/core/silo.md#program-reuse-after-container-recreation) | Compatible verified compiled program and web client | Candidate integrity, compatibility and native smoke checks, followed by normal startup/readiness |
| Standalone release executables: Authelia, AltMount, cloudflared, Traefik, Decypharr and Zurg | The accepted executable only | Private-copy integrity/native checks; containing configuration, credentials and application state are never cached or replaced |

Other services retain their own documented installation behavior; do not assume
this support applies to every managed service. Reuse requires a qualified payload
already in the cache. An existing installation may first need an exact-source
build or package download before that reusable payload is available.
An older service-owned installation is not silently promoted into trusted cache
authority. It can continue using its existing program. If that program is already
missing and no trusted accepted target exists, DUMB normally uses the
configured first-install pin or moving selector. A service may require an
exact version instead when a new major release could migrate existing data.
See [Audiobookshelf release selection](../services/optional/audiobookshelf.md#published-releases).
A controlled install records the target for later recreation.

Services whose program already lives in a persistent directory keep that layout;
they do not need another program-volume migration. The executable-only adapters
also cover lost-file repair without moving the surrounding state. Custom source
builds and credential-bearing download overrides retain their own explicit
behavior rather than caching private inputs.

For these three image-bundled services, program reuse applies to a managed source
override, not to keeping an old default over a newer image. On supporting images,
a new bundled program wins when it matches the configured repository and source
selector. A custom selection that does not match is rebuilt for the new image
from its already accepted exact source, without advancing a moving branch or
using the prior image's incompatible artifact. The first override still needs
source qualification and its normal runtime checks. Images or native installs
without bundled-source identity retain their existing installation behavior.

These override artifacts exclude frontend environment files, caches and logs;
CLI data aliases, poster previews and private environment inputs; and Zilean
application data, environment inputs and build SDKs. Program rollback leaves
those private and mutable paths in place. A reusable program is not an account,
settings or database backup.

Direct bind-mounted files or data nested inside a replaceable program directory
are refused before builds or cleanup, preserving the existing data; use the
supported external persistent-data layout and its service-managed symlink aliases
instead.

Accepted-target records live under `/config/runtime-installations`, separately
from the rebuildable cache. InfiniDysk 2 retains its existing native release and
recovery authority instead. These records identify the selected source/package, not a
healthy installation or a database backup. Pruning cached bytes does not erase
that target or authorize moving to a newer version. Missing or corrupt bytes
must be reacquired for the same accepted target and verified again; compiled
programs may need rebuilding. If that cannot be done, the installation stops
without replacing application data. A changed platform or build recipe can also
require a same-source rebuild rather than accepting an incompatible artifact.
Compiled cache identity includes the qualified payload's actual digest as well
as its source/build profile; rebuilding the same source need not produce
byte-identical output.

<details class="geek-details" markdown="1">
<summary>Technical details: persistent-path exclusions during updates</summary>

Destructive update clears are built from guarded exclusions rather than trusting
only the saved `exclude_dirs` list. DUMB automatically preserves an in-tree
service config file, explicit config/data/database paths, conventional persistent
data/database directories, root-level SQLite files and their active sidecars,
and symlinked data directories. The guarded paths are also excluded from archive
merges, while replaceable source and runtime output can still be refreshed.


</details>

## Use the cache controls

When **Install cache** is offered by your backend, wait for any active update to finish, then choose the action that matches your goal:

```mermaid
flowchart TD
    accTitle: Choose an install-cache action
    accDescr: Wait for active updates, choose verification, pruning or clearing rebuildable artifacts, and inspect the result.
    Updates["Dashboard: Updates, then Install cache"] --> Busy{"Update already active?"}
    Busy -->|Yes| Wait["Wait for the update to finish"]
    Wait --> Updates
    Busy -->|No| Goal{"What do you need?"}
    Goal -->|Check integrity| Verify["Verify downloads"]
    Goal -->|Reclaim space| Prune["Prune to limit"]
    Goal -->|Rebuild next install| Clear["Clear build artifacts"]
    Verify --> Result["Review the result and refresh usage"]
    Prune --> Result
    Clear --> Result
```

Open **Dashboard → Updates → Install cache** when supported by your backend. Check usage and fallback state, then choose an action deliberately:

| Task | Action |
| --- | --- |
| Check cached downloads | Verify downloads |
| Reclaim rebuildable space | Prune to limit |
| Force a runtime rebuild next time | Clear build artifacts |
| Change the managed size target | Save the limit, then prune separately if desired |

After an action finishes, check its result and refresh the displayed usage. These actions do not stop services or delete active runtimes. Removing warm caches can make the next install slower. If an update is already active, wait for it to finish.

## Installing a configured release

For services using the shared release installer, an explicit configured-target
install applies the selected fixed release even when automatic updates are enabled
or that release is already installed. Scheduled setup still respects release pins;
saving a release selector alone does not request a reinstall.

For the frontend task, open the service's **Tools → Updates**, review its saved target, and select **Install configured release** when offered. Wait for completion and check service health. See [Auto-update](auto-update.md#install-a-saved-release-branch-or-commit).

Services with dedicated source installers retain their own installation behavior.
Manual installs continue to use the existing snapshot and failure-recovery flow.
A failed release download is reported as an installation failure, rather than a
successful restart of the existing version.

<details class="geek-details" markdown="1">
<summary>Technical details: verified candidate activation and rollback</summary>

## Safety model

An external project can always fail to download or build. DUMB's goal is to
make that failure non-destructive:

1. Resolve the requested release, branch head, or exact commit.
2. Download into a content-addressed cache and verify its SHA-256 digest.
   For GitHub release assets, also require the published SHA-256 digest when
   available. Conditional requests and offline reuse still check that published
   digest before accepting cached content.
3. Validate the complete archive before applying files. Unsafe paths, links,
   malformed archives, extraction errors, and configured size limits fail the
   installation.
4. Build and verify the replacement runtime.
5. Stop the old process only when the replacement is ready where the service
   layout supports candidate activation.
6. Start the replacement and require it to remain healthy for the configured
   stabilization period.
7. Restore the previous runtime automatically if activation or health
   stabilization fails.

Traefik Proxy Admin uses full same-filesystem candidate activation. Other
source-built services retain a rollback snapshot of replaceable runtime files
while their persistent paths stay in place. Services whose package manager or
database owns the upgrade transaction keep their existing service-specific
recovery behavior.
</details>

!!! warning "Application database migrations"

    A runtime rollback cannot safely undo every application-owned database
    migration. DUMB never replaces persistent data with a cached copy. If an
    upstream migration is not backward compatible, leave the restored service
    stopped and follow that application's documented database recovery path.

If an archive install fails and restoring a previous file also fails, DUMB
keeps the recovery backup and reports its location. Preserve that backup until
the service's files have been recovered. Further archive installs and automatic
directory clears stop while a recovery workspace remains, so a retry cannot
erase that evidence. A failure to remove backups after a successful install is
reported separately and does not undo the new runtime.

<details class="geek-details" markdown="1">
<summary>Technical details: publisher signatures, checksums, and trust roots</summary>

## Download verification

DUMB uses different checks for different download sources:

| Download | Verification |
| --- | --- |
| Managed Bun runtime | Verify the publisher-signed checksum manifest against a bundled, pinned Bun key, then check the selected ZIP's SHA-256 before extraction or execution. |
| Local .NET SDK bootstrap | Verify Microsoft's installer-script signature against its bundled, pinned key before running the script to resolve an SDK version. Check the SDK archive's SHA-512 against official Microsoft HTTPS release metadata before extraction or execution. |
| Shared GitHub release assets | Check the selected asset's published SHA-256 digest when the release API supplies it, including cached and offline reuse. |
| Ubuntu packages, including Tini | Use APT's authenticated repository metadata and package checksums. |

A required Bun or Microsoft signature that is missing, invalid, or signed by an
unrecognized key stops provisioning. Checksum mismatches also stop provisioning.
The existing Bun binary or local .NET SDK stays in place until a verified
candidate passes its version check. DUMB does not retry these failures with an
unsigned installer or trust a replacement key automatically.

Some GitHub release assets have no published digest. Those remain installable
with HTTPS and DUMB's cache integrity checks; the log explicitly reports the
missing published checksum. A present but malformed or unsupported digest
refuses the download. A cache's own checksum detects changed cached bytes,
but does not establish who originally published them.

Published SDK and GitHub checksums provide integrity checks, rather than a
separate publisher signature. OCI digests and package-manager lockfile hashes
also do not imply universal publisher-signature or provenance verification.
Bundled signing keys need maintenance when their publishers announce rotations
or revocations; verification does not fetch new trust roots at runtime.
</details>

<details class="geek-details" markdown="1">
<summary>Technical details: cache paths, limits, and ownership</summary>

## Configuration

```json
{
  "dumb": {
    "install_cache": {
      "enabled": true,
      "path": "/config/.cache/dumb",
      "max_size_gib": 25,
      "artifact_retention_count": 2,
      "clean_retry": true,
      "max_download_size_mb": 4096,
      "max_archive_entries": 250000,
      "max_unpacked_size_gib": 50,
      "activation_health_timeout_seconds": 120,
      "activation_stabilization_seconds": 15
    }
  }
}
```

Keep the cache on persistent local storage when possible. It may reside on a
different filesystem from service runtimes. The shared archive installer
stages extracted files and rollback backups on the service's filesystem,
including directly mounted service directories, so file activation uses atomic
same-filesystem renames. Allow enough free space there for the candidate and
temporary backups. DUMB refuses broad system/data roots such as
`/`, `/config`, `/data`, and `/mnt` as the cache root and falls back to the
default cache directory.

The cache is owned by the DUMB controller rather than managed service users.
If the cache root or one of its managed namespaces is recursively `chown`ed,
DUMB validates the tree and restores controller ownership before the next
cache operation. The repair removes group/other write permission while
preserving executable bits required by cached runtimes. It does not follow
symlinks or cross a nested mount inside the cache tree.

If the configured cache is a symlink, has an unsupported file type, contains
an unexpected nested mount during ownership repair, or cannot be repaired due
to filesystem permissions, DUMB leaves active runtimes untouched and uses a
new controller-only cache under `/tmp` for the current process. The dashboard
shows this fallback and its reason. Correct the configured path or ownership
and restart DUMB to resume the persistent cache; the temporary fallback is not
reused after restart.

</details>

<details class="geek-details" markdown="1">
<summary>Technical details: package-manager cache behavior</summary>

## Package-manager behavior

- pnpm uses a shared content-addressed store grouped by pnpm major, verifies
  store integrity, and attempts a frozen lockfile install first. A lockfile
  compatibility retry is allowed only after pnpm specifically reports a
  lockfile mismatch; it remains inside the rollback-protected install phase.
- Python services receive a clean virtual environment. pip and Poetry share
  download caches by Python ABI and architecture, and DUMB runs `pip check`
  before accepting the environment.
- NuGet packages are shared by architecture. Projects with
  `packages.lock.json` restore in locked mode; publish remains `--no-restore`.
- Go module and build caches are persistent and architecture-scoped.
- Bun, Yarn, and Deno retain persistent shared caches and use immutable/frozen
  lock behavior when their project supplies a lockfile.
- mediastorm OCI data remains digest-addressed and verified.

</details>

## Dashboard maintenance

Newer backends advertise `install_cache_management`. The dashboard **Updates**
panel then shows three distinct totals:

- **Managed cache** is the current `/config/.cache/dumb` tree and is the value
  governed by `max_size_gib`.
- **Legacy release caches** are exact DUMB-owned package-manager locations
  discovered from older releases.
- **Combined install cache** is the complete managed plus legacy disk usage.

The panel also shows current namespace sizes and actions to:

- save a managed-cache limit from 1 through 1024 GiB when the backend advertises
  `install_cache_limit_settings`;
- verify downloaded objects and quarantine corrupt entries;
- prune least-recently-used entries down to the configured limit; and
- clear compiled artifacts so the next reinstall performs a clean build.

Backends that additionally advertise `install_cache_cleanup` expose a
user-directed cleanup selector. It can remove only legacy caches, quarantine,
compiled artifacts, verified downloads, dependency caches, or all rebuildable
cache. Every scope requires confirmation. DUMB accepts named scopes rather
than filesystem paths, re-discovers legacy entries immediately before
deletion, and refuses symlinked, mounted, or moved paths. Maintenance returns
HTTP 409 until startup completes and while DUMB's service-update lock is active.

Saving the limit persists `dumb.install_cache.max_size_gib`. It does not delete
anything immediately. Select **Prune to limit** when you want DUMB to reclaim
least-recently-used rebuildable cache entries down to the new target. This split
prevents an accidental number change from immediately removing a warm cache.

Legacy discovery covers the old per-project pnpm/Bun buckets, Maintainerr Yarn
cache, Profilarr Deno cache, and DUMB-created per-service pip, Poetry, and NuGet
package caches. It does not classify generic application cache directories as
install cache, and it preserves the current Traefik Proxy Admin runtime data
that still intentionally lives below `/config/.pnpm-store`.

The frontend hides the entire section for APIs without
`install_cache_management` and independently hides scoped cleanup unless
`install_cache_cleanup=true`. The editable limit is independently gated by
`install_cache_limit_settings=true`, so a newer frontend does not submit the
new nested config field to an older backend schema.

Pruning and clearing artifacts never stop services or remove active runtimes.
Cleaning downloads or dependency caches makes later installs slower until the
cache warms again. DUMB serializes these actions against managed updates, but
operators should still avoid cleanup while another install path is actively
building.
Do not manually delete transaction journals or `dumb-previous` directories
while an update is active.

## Recovery guidance

If an update reports that the previous runtime was restored:

1. Confirm that the service is running and inspect its service log.
2. Open **Updates → Install cache** and run **Verify downloads**.
3. Use **Clear build artifacts** if the failure points to missing or invalid
   compiled output.
4. Retry the update. DUMB will reuse valid dependency downloads but rebuild the
   service runtime.
5. If rollback itself failed, do not repeatedly update. Preserve the service
   directory and logs, then restore the application's data from its normal
   backup process.
