---
development_only: true
title: Chaptarr
description: Find and organize audiobooks and ebooks with optional Chaptarr in DUMB, persistent storage, manual download connections, and Audiobookshelf playback.
icon: lucide/book-open
---

# Chaptarr

[Chaptarr](https://github.com/Chaptarr/chaptarr) finds and organizes audiobooks and ebooks. DUMB runs it as an **optional managed service, disabled by default**. [Audiobookshelf](audiobookshelf.md) serves your book library and tracks playback; neither service requires the other.

Chaptarr is beta software. Choose its search, import, rename, upgrade, and recycling settings deliberately before using an existing library. Keep a separate backup of media and application data.

## At a glance

```mermaid
flowchart TD
    A["Enable and start Chaptarr"] --> B["Configure account, indexers, client, roots and profiles"]
    B --> C["Acquire or import a deliberately chosen book"]
    C --> D["Verify imported files and metadata"]
    D --> E["Scan the matching Audiobookshelf library"]
    E --> F["Open the actual item and verify playback or reading"]
```

DUMB manages installation, updates, process control, and embedded web access. Indexer credentials, download-client connections and categories, root folders, quality/metadata profiles, and Audiobookshelf credentials remain under your control. Enabling Chaptarr does not rewrite existing streaming clients, move libraries, or add a Keep Locally workflow.

## Enable and open Chaptarr

Select **Chaptarr** under **Companion services → Library automation** in onboarding. On an existing installation, enable `chaptarr.enabled` in DUMB configuration, save, and start the service. Older backends that do not advertise Chaptarr cannot install it through a newer dashboard.

The default port is **8789**, with the native path **`/chaptarr/`**. DUMB may assign another port if a conflict exists; use the saved port.

- Embedded access uses the service page's **Web UI** and needs no additional published port.
- Direct access requires a mapping such as `8789:8789`, then `http://<dumb-host>:8789/chaptarr/`.
- DUMB manages the listener and native `/chaptarr` URL base. Preserve that base and WebSocket support in a reverse proxy.
- Complete Chaptarr's own account/authentication setup. DUMB dashboard authentication does not protect a directly published application port.

## First setup

1. Open Chaptarr and configure its access protection.
2. Choose persistent, writable audiobook and ebook root folders. Use paths visible inside DUMB, not host-only paths or the managed runtime directory.
3. Configure metadata and quality profiles, monitored titles, rename behavior, and the recycling bin before allowing automated imports or upgrades.
4. Add only the intended indexers and download client. Set a dedicated category and compare completed-download paths with the paths Chaptarr sees.
5. Test a deliberately chosen import or authorized small download. Verify the resulting files and metadata before broadening automation.

A successful download-client **Test** confirms a connection, not a complete search/download/import workflow. Prowlarr synchronization is not configured automatically; only use upstream connection methods that support the installed Chaptarr version.

## Storage and persistence

| Location | Purpose |
|---|---|
| `/opt/chaptarr` | Controller-managed application runtime; not a library or download destination |
| `/chaptarr/config` | Persistent native configuration and SQLite databases |
| `/chaptarr/config/logs/chaptarr.txt` | Native application log |
| `/data/chaptarr` | Normal persistent namespace backing `/chaptarr` with DUMB's default data-root mapping |
| Operator-selected download and library folders | Completed/incomplete downloads and imported media; mount and back these up separately |

Keep SQLite state on local storage. If your general data mount is network-backed, select an appropriate local persistent `config_dir` before first launch. Preserve the entire configuration directory, not only `config.xml`: the main database, logs/cache state, and other native files belong to this application.

Use a common media/download mount when same-filesystem hardlinks or atomic moves are intended, for example `/books/downloads`, `/books/audiobooks`, and `/books/ebooks`. Different filesystems cannot hardlink even when their paths share an ancestor. Chaptarr and the download client need compatible file paths and UID/GID access. A remote path mapping translates paths; it does not copy files or grant permissions.

Use the same imported book folder in Audiobookshelf, or make any intentional mapping explicit. Do not place media in `/opt/chaptarr`, and do not point acquisition at Audiobookshelf's configuration or metadata directories.

Disabling or resetting Chaptarr keeps files. For removal, review the exact preview before authorizing deletion; application removal is not a request to delete your book library or downloader data.

## Connect Audiobookshelf deliberately

Either use Audiobookshelf's own library watcher or configure Chaptarr's **Audiobookshelf** connection to request a scan after relevant import events. The applications remain independently configured.

For Audiobookshelf in the same DUMB installation:

| Setting | Value |
|---|---|
| Host | `127.0.0.1` |
| Port | Audiobookshelf's saved port; initially `13378` |
| Use SSL | No for the internal HTTP listener |
| URL Base | `/audiobookshelf` |
| API key | Audiobookshelf's own key linked to an administrator account |

Keep the key private; it is not a DUMB dashboard token. Current upstream Chaptarr requires administrator access for its Audiobookshelf connection. In **Library mappings**, select the intended **Chaptarr root folder**, **audiobook or ebook media type**, and destination **Audiobookshelf library and folder**. Save and re-open the connection to confirm those mappings persisted. Select only the import/upgrade events you intend to trigger scans, and retain the native application access settings.

Create the Audiobookshelf library yourself and include the exact imported folder with suitable read permissions. After an import, locate the actual item in Audiobookshelf and verify playback or reading. A connection **Test** can succeed with empty library mappings; it does not validate the complete mapping or event handoff. A watcher notification or scan HTTP 200 likewise does not prove that the item was scanned, matched correctly, or playable.

## Optional MP3-to-M4B conversion

DUMB includes Chaptarr's conversion helpers: `m4b-tool`, PHP with the required extensions, the MP4v2 tools, and FFmpeg/ffprobe. Installing the helpers does **not** enable conversion or change existing native quality profiles. An audiobook profile without a conversion target continues to import its allowed source formats normally. Previously selected conversion targets remain selected; review them before restarting an existing acquisition workflow with the new tools available.

The managed conversion bundle lives separately from the Chaptarr application in `/opt/chaptarr-tools`. DUMB exposes its `bin` directory to the managed Chaptarr process:

| Component | Bundled/runtime requirement |
|---|---|
| `m4b-tool` | **0.5.2+dumb.1**, based on upstream 0.5.2 with a documented DUMB dependency compatibility patch; PHP PHAR at `/opt/chaptarr-tools/bin/m4b-tool` |
| MP4v2 | Pinned **2.1.3** native `mp4info`, `mp4tags`, `mp4chaps`, and `mp4art` in the same `bin` directory |
| PHP | Distribution CLI **8.2 or newer**, with Phar, JSON, mbstring, DOM, SimpleXML/libxml, ZIP, and cURL |
| Audio processing | Distribution FFmpeg/ffprobe; the bundled conversion path uses FFmpeg's native AAC encoder |

The recipe verifies the pinned publisher inputs, applies the documented dependency compatibility patch, and builds the MP4 tools for the target Linux architecture. The result is a DUMB-modified package, not an unchanged publisher PHAR. Docker and development images include the bundle; the maintained native installer/updater prepares the same recipe locally. Tool-bundle replacement and Chaptarr application replacement are separate operations. A controller/application rollback does not remove installed PHP packages or restore an earlier already-activated tool bundle.

The packaged bundle was qualified on Linux arm64 as an unprivileged service user: two synthetic MP3 inputs produced an AAC M4B with two chapters and retained title/artist tags, decoded without FFmpeg errors, and left those input hashes unchanged. This tests the packaged tools with Chaptarr-equivalent arguments; it does not establish a complete automatic tracked-download/conversion/import workflow or real-library audio quality. Verify your intended workflow using the small-copy test below.

To opt in, edit the **intended audiobook quality profile** in Chaptarr and choose **M4B** as its conversion target. Keep M4B allowed in that profile and apply the profile only to the authors and workflows you intend to convert. Review the native conversion settings for bitrate, channels, tags, CPU limits, and concurrency before allowing imports. Re-encoding can change audio quality; DUMB does not choose those settings for you.

Test with independent copies before using an existing library:

1. Back up Chaptarr's native configuration and the original media separately. Make ordinary **copies, not hardlinks**, of a small MP3 audiobook into a disposable download/library layout.
2. Confirm Chaptarr can find its external tools and that its configured service account can read the inputs and write the conversion/import workspace. Allow space for the inputs, intermediate files, and output.
3. Use the intended completed-download import flow, or **Retry Import** for a reviewed download after selecting its conversion target. **Manual Import imports the selected files as-is**; it is not a promise to convert them.
4. Wait for both conversion and import to finish. Check the resulting M4B's duration, chapter boundaries, ordering, tags, and cover; then listen and seek through it before expanding the policy.
5. If using Audiobookshelf, verify the converted item appears in the mapped library and plays there. Tool availability or a successful conversion command alone does not prove the complete import/scan/playback workflow.

Chaptarr writes conversion output into a separate workspace and validates it before automatic import. That is **not an independent backup of the originals**: subsequent import, replacement, recycling, and download-client cleanup follow the native application's saved policies. Keep the original backup outside those managed paths, and review import/upgrade choices before allowing files to be replaced or removed. Runtime rollback does not undo media changes or database migrations.

### Apply the conversion tooling update

- **Docker:** use a DUMB image that includes the bundle, then pull and recreate the container while retaining its persistent mounts. Updating Chaptarr or the Python controller alone does not add image-level PHP packages and helper binaries. See [Docker updates](../../deployment/docker.md#update-or-stop).
- **Development container:** rebuild the devcontainer to apply its build-time tooling changes; reattaching to an older container does not install them.
- **Native Proxmox:** use the matching fresh-install/update helper revision to install the PHP dependencies and prepare the conversion bundle, including when the selected controller is already current. See [native runtime updates](../../deployment/proxmox.md#native-runtime-updates).

Leave conversion targets unset until the application can find the required tools and the small-copy test passes. The bundled helpers do not configure acquisition, conversion profiles, or library mappings automatically.

## PostgreSQL and guarded SQLite migration

SQLite remains the default. PostgreSQL selection for a **fresh installation** and migration of **existing SQLite data** are separate operations. A PostgreSQL checkbox does not copy an existing book library database.

### Fresh managed PostgreSQL installations

Before the first start of an installation without existing SQLite data, select `chaptarr.postgres_enabled: true` to use DUMB-managed PostgreSQL. The optional database-name overrides are:

| DUMB setting | Default when empty |
|---|---|
| `postgres_main_db` | `chaptarr-main` |
| `postgres_log_db` | `chaptarr-log` |
| `postgres_cache_db` | `chaptarr-cache` |

Use separate names for Chaptarr's three stores and do not point them at another application's databases. Review the managed [PostgreSQL configuration](../dependent/postgres.md) and retain its connection credentials privately.

Existing explicit native PostgreSQL environment/XML choices remain operator-owned. DUMB does not silently replace those connections, provision an external cluster, or treat external databases as its managed migration targets. A conflicting managed selection is refused; review the exact existing provider before changing it.

PostgreSQL does **not** remove Chaptarr's local-storage requirement: `staging.db` remains SQLite in `config_dir`, alongside native configuration and other state. Keep that directory on persistent local storage even when the main provider is PostgreSQL.

### Migrate an existing SQLite installation

Use **Tools → Database Migration** only when the backend explicitly advertises Chaptarr migration and complete-scope review support. An older backend's generic PostgreSQL capability does not establish Chaptarr support. Missing required-cache metadata, target names, or retained staging path blocks the new panel rather than presenting a partial two-database plan. Older dashboard clients that cannot review that full scope cannot start the Chaptarr migration.

| Store | SQLite source | After cutover |
|---|---|---|
| Main | The active `chaptarr.db`, or existing `readarr.db`/`audioarr.db` selected by Chaptarr | Main PostgreSQL database |
| Cache | `cache.db` | Cache PostgreSQL database; existing cache is required migration data, not an optional discard |
| Logs | `logs.db` | Separate PostgreSQL log database; old diagnostic entries migrate only when selected |
| Local staging | `staging.db` | Remains local SQLite; DUMB preserves its cold recovery copy |

Follow the [guarded migration workflow](../../features/arr-postgres-migration.md#chaptarr-main-cache-and-local-staging):

1. Keep an independent backup of Chaptarr's **complete native configuration directory**, plus the media backup. Plan downtime and finish active imports or conversions first.
2. While still using SQLite, choose **unused** main/log/cache PostgreSQL target names. All three final target databases must be absent; even an empty existing database is refused. Do not turn on PostgreSQL to attempt a migration.
3. Open **Database Migration**, run preflight, and review the detected SQLite source and **all three PostgreSQL targets**. Chaptarr creates new owned targets; it does not reset, drop, or reuse existing databases. Cache size/state that is unknown or unreadable is not proof that it is empty. A file positively reported absent is a different condition; native PostgreSQL still needs its cache target.
4. Choose whether to migrate old log entries. Cache migration is always included; there is no cache-discard checkbox. Complete the existing acknowledgements and displayed `MIGRATE` confirmation, then run a rehearsal.
5. Wait for a validated rehearsal using the **same runtime, SQLite schemas, and target names**. If those choices change, refresh the review and rehearse again. Rehearsal does not switch the live provider.
6. Review the plan again, type the confirmation again, and explicitly start guarded cutover. Wait for the backend's completed, validated result; opening or refreshing the panel never starts the move.
7. Verify books/files, roots, profiles, import and conversion state, indexer/downloader connections, and Audiobookshelf handoff. Test logical PostgreSQL backups for the managed stores and continue backing up the local native directory.

The first PostgreSQL start can move cache state out of local staging. Therefore, do not assume that every SQLite file still has its pre-cutover contents. A failure before final PostgreSQL application launch may restore SQLite automatically. After a launch attempt, DUMB holds the service stopped and retains PostgreSQL copies/cold recovery proof for review; it does not silently discard possible new writes by falling back to SQLite. Use the job's explicit typed rollback when offered, or follow its manual-review instructions. Do not manually toggle providers or copy only the main database over a partially changed staging store.

Rollback is not reverse migration: PostgreSQL writes and local queue/staging writes made since the launch attempt are not merged back into the cold SQLite state. Media imports, renames, tag changes, and other file operations are not undone. Review those effects before confirming rollback. Keep the job and backups until application checks and backup/restore testing succeed. See [rollback and recovery guidance](../../features/arr-postgres-migration.md#rollback-behavior).

## Versions and runtime

Upstream currently supports its own Docker image and does not publish native release archives. DUMB's managed integration builds the official source rather than using incomplete historical native packages or running a nested Docker container. Linux amd64 and arm64 builds use a private .NET 10 SDK, Node.js 24, pinned private Yarn 1.22.22, and FFmpeg/ffprobe. The installed application includes its private .NET runtime; an ordinary restart does not need Node.js or the SDK. Update the DUMB image or maintained native installation if required system tools are missing.

A first source build needs substantial temporary and dependency-cache space. Use disk-backed build/cache storage when `/tmp` is a small memory-backed mount; the tested first build exhausted an 8 GiB tmpfs during NuGet preparation. That is not a fixed minimum: the source revision, platform, existing cache, and concurrent builds affect the required space.

DUMB supports official releases, an explicitly enabled branch, or a full 40-character commit SHA. A commit pin takes precedence over an enabled branch, then release selection applies. Selected source is resolved to an immutable revision before building. Startup can reuse a matching installed runtime; a manual configured-target installation can advance a selected branch. Keep exact-release, branch, and commit changes deliberate rather than expecting automatic updates to override your pin.

The candidate server and web client are staged and validated before activation. Native data is separate from runtime files. Keep pre-update native-data backups: replacing an application binary cannot reverse database migrations made by a newer version.

Use DUMB's update controls. Native Chaptarr self-updates are disabled so an application update cannot bypass the managed source selection and replacement process.

SQLite is the default. For PostgreSQL, distinguish [fresh managed selection from guarded SQLite migration](#postgresql-and-guarded-sqlite-migration); never substitute another Arr application's migration procedure for Chaptarr's three-store plan and retained local staging state.

### Program reuse after container recreation

Supporting controller builds can restore a compatible verified Chaptarr program,
web client and private .NET runtime from the persistent install cache. The copied
candidate must match the retained payload digest before DUMB executes its private
runtime and native checks. A compatible cache hit does not repeat the Node/Yarn
or .NET SDK source build.

The exact accepted source revision is retained separately from cached bytes.
Missing, corrupt or incompatible payloads require rebuilding that same revision
with the normal build prerequisites, not silently advancing a branch. The
runtime's license, corresponding source and build notices stay with the cached
program.

Configuration, SQLite/PostgreSQL state, staging, downloads and libraries remain
outside this program cache. Reuse does not reset those paths, reverse database
migrations, enable conversion or change quality profiles. The separate
conversion-tool bundle retains its own installation checks. See
[install-cache behavior](../../features/install-cache.md#container-recreation-and-accepted-install-targets)
for accepted-target records and cache maintenance.

## Backups and troubleshooting

Stop Chaptarr before copying its native SQLite directory, or use a SQLite-consistent backup method. Back up native configuration/state, DUMB configuration, and media separately. Native backups and settings contain credentials; keep them private. Restore matching native data when reverting an application version that cannot read a newer database schema.

- **UI unavailable:** check assigned port, `/chaptarr/`, service logs, and native access settings.
- **Build fails:** retain the existing runtime and check the selected source and image/native prerequisites. Do not replace a working installation with an incomplete build.
- **Imports cannot see files:** compare downloader/category paths, roots, permissions, and deliberate remote path mappings.
- **Converter or PHP dependency missing:** apply the image/devcontainer rebuild or matching native helper update, then recheck tool discovery as the service account. Do not enable additional conversion profiles to work around a missing dependency.
- **Unexpected converter version:** upstream Chaptarr prefers an existing `/usr/local/bin/m4b-tool` over `PATH` discovery. Review any operator-provided file there before assuming the managed bundle is selected; DUMB does not silently replace unrelated custom helpers.
- **Conversion failed or retained output is reported:** inspect the native job and logs before retrying. A readable retained file is not necessarily a verified successful conversion or import; do not force it into the library or delete the original backup merely because it exists.
- **Audiobookshelf connection rejected:** check its full `/audiobookshelf` URL base, saved port, and administrator-linked API key.
- **Scan succeeds but no item appears:** verify the exact library folder, supported layout, metadata, and actual imported files. Check both applications' native logs.
- **Process is healthy:** local responsiveness does not establish external metadata availability, downloader credentials, correct imports, or playback.

Chaptarr uses its upstream metadata service and is not compatible with Readarr's metadata sources. Review [upstream privacy and metadata information](https://github.com/Chaptarr/chaptarr#privacy) before enabling searches or matching.

Chaptarr is GPLv3 software. DUMB retains its license, copyright notices, immutable corresponding-source archive, source revision, and build instructions alongside the managed runtime, including separate .NET notices. Preserve these materials when redistributing built application files. See [the official repository and license](https://github.com/Chaptarr/chaptarr).

The conversion bundle separately retains its notices and source materials. `m4b-tool`'s own code uses the MIT license and MP4v2 uses MPL 1.1, but the PHAR also contains dependencies under other licenses, including GPL/LGPL. The documented DUMB compatibility replacement uses GPLv3. Its preferred PHP source, modified-build notice, recipe, and the remaining unpacked dependency source/full notices are retained with the bundle. Do not treat the entire PHAR as MIT-only, describe it as an unchanged publisher artifact, or discard those materials when redistributing it.

## Related pages

- [Audiobookshelf](audiobookshelf.md)
- [SABnzbd](sabnzbd.md)
- [Optional services](index.md)
- [Service ports](../../reference/ports.md)
- [Auto-update](../../features/auto-update.md)
- [Service reset and removal](../../features/service-reset.md)
