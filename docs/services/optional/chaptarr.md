---
development_only: true
title: Chaptarr
description: Set up Chaptarr for audiobooks and ebooks in DUMB. Keep manual connections or select a download service, book folders, Prowlarr and Audiobookshelf.
icon: lucide/book-open
---

# Chaptarr

[Chaptarr](https://github.com/Chaptarr/chaptarr) finds and organizes audiobooks and ebooks. DUMB runs it as an **optional managed service, disabled by default**. [Audiobookshelf](audiobookshelf.md) serves your book library and tracks playback; neither service requires the other.

Chaptarr is beta software. Choose its search, import, rename, upgrade, and recycling settings deliberately before using an existing library. Keep a separate backup of media and application data.

## At a glance

```mermaid
flowchart TD
    A["Enable Chaptarr and secure its account"] --> S{"Choose a download service?"}
    S -->|No| M["Keep or configure your own connections"]
    S -->|Yes| G["Review the selected client, categories and book folders"]
    G --> B["Check indexers, profiles and import policy"]
    M --> B
    B --> C["Acquire or import a deliberately chosen book"]
    C --> D["Verify imported files and metadata"]
    D --> E["Scan the matching Audiobookshelf library"]
    E --> F["Open the actual item and verify playback or reading"]
```

DUMB manages installation, updates, process control and embedded web access in either mode. **Leave the core service blank to keep your current setup.** Choosing a core service opts Chaptarr into download-client and book-folder setup. Prowlarr and Audiobookshelf each require a separate choice.

## Enable and open Chaptarr

Select **Chaptarr** under **Companion services → Library automation** in onboarding. On an existing installation, enable `chaptarr.enabled` in DUMB configuration, save, and start the service. Older backends that do not advertise Chaptarr cannot install it through a newer dashboard.

The default port is **8789**, with the native path **`/chaptarr/`**. DUMB may assign another port if a conflict exists; use the saved port.

- Embedded access uses the service page's **Web UI** and needs no additional published port.
- Direct access requires a mapping such as `8789:8789`, then `http://<dumb-host>:8789/chaptarr/`.
- DUMB manages the listener and native `/chaptarr` URL base. Preserve that base and WebSocket support in a reverse proxy.
- Complete Chaptarr's own account/authentication setup. DUMB dashboard authentication does not protect a directly published application port.

## First setup

In **Book downloads → Chaptarr core service**, choose **Manual configuration** or one supported download service. If Chaptarr is already enabled, select **Review Chaptarr connections** in the companion services step to revisit these choices, or leave it unchecked to make no changes. If your backend does not offer these options, continue with manual setup.

### Keep manual configuration

Leave `chaptarr.core_service` empty (the default). DUMB does not infer a connection from other running services, create book folders, or configure Chaptarr's clients, Prowlarr or Audiobookshelf. Existing native connections keep working independently. Clearing the selection later stops future automatic book setup; it does **not** undo saved changes or delete files.

In Chaptarr, choose the library folders and profiles, configure your own indexers and download client, and check the completed-download paths and categories. Use this mode for a separately configured [SABnzbd](sabnzbd.md) client. A standalone SABnzbd service is not the same as a core service's SABnzbd-compatible interface.

### Connect one download service

1. Enable and configure the intended download service. Select **one** of the following values for `chaptarr.core_service`. Chaptarr accepts one core service, not a list or comma-separated combination.
2. Review `audiobook_category` (default `chaptarr`) and `ebook_category` (default `chaptarr-ebooks`). Use 1–64 ASCII letters, digits, hyphens or underscores. Start each name with a letter or digit. DUMB ignores case when comparing the two names, so `Books` and `books` conflict. Keep them separate from other apps' categories.
3. Choose the [book folders](#choose-book-folders) or accept the shared default. Review the [setup checklist](../../features/setup-checklist.md) and apply the connection tasks. With a core saved, DUMB also attempts to configure missing clients, categories and roots at DUMB startup. Configure optional links in the checklist, not by relying on a restart.

| Core service | Chaptarr download client | Shared default book folder |
|---|---|---|
| [Decypharr](../core/decypharr.md) (`decypharr`) | qBittorrent-compatible client, plus a SABnzbd-compatible client when Usenet accounts are configured | `/mnt/debrid/decypharr_symlinks/chaptarr` |
| [InfiniDysk](../core/infinidysk.md) (`infinidysk`) | SABnzbd-compatible client; finish native setup first for generation 2 | `/mnt/debrid/infinidysk-symlinks/chaptarr` |
| [AltMount](../core/altmount.md) (`altmount`) | SABnzbd-compatible client; enable AltMount's SAB API and choose its import layout first | `/mnt/debrid/altmount_symlinks/chaptarr` |

An existing InfiniDysk installation using the legacy namespace keeps `/mnt/debrid/nzbdav-symlinks/chaptarr`. The folder names alone do not guarantee symlink imports, hardlinks or working mounts.

If setup reports a conflicting client, inspect its address, categories and credentials in Chaptarr. DUMB does not overwrite it. If Decypharr saved the categories but has not refreshed its SAB cache, restart Decypharr when idle and retry the connection task.

### Choose book folders

- **Both fields empty with a core selected:** DUMB creates the shared folder above and registers one mixed audiobook and ebook root. The underlying `/mnt/debrid` directory must already be present. Verify your intended storage is mounted before applying.
- **One format:** Set only `audiobook_root` or `ebook_root`. DUMB sets up only that format's root.
- **Both formats:** Set both fields to the same path for a mixed root or use two separate, non-overlapping paths. DUMB can create missing directories inside its selected Chaptarr folder. Other paths must be existing directories visible inside DUMB. Use real paths, not directory symlinks.

DUMB sets ownership only on directories it creates. Existing roots, ownership and profile settings are preserved. For a new root, DUMB uses each format's matching quality and metadata profiles. If a choice is ambiguous, enter a native profile ID or exact name in the checklist. New roots start without automatic monitoring. Review monitored titles, rename and upgrade behavior, sidecar metadata and recycling in Chaptarr before importing.

### Add Prowlarr indexers

Enable **Set up Prowlarr** (`use_prowlarr`) in Chaptarr's options, then select **Chaptarr** under **Connect these Arr instances** for the intended [Prowlarr](../core/prowlarr.md) instance. Review the synchronization policy and apply that connection. A new link defaults to **Add indexers only** unless you choose another policy. The switch alone does not select a Prowlarr instance.

DUMB uses Prowlarr's **Readarr** application adapter with Chaptarr's saved port, `/chaptarr` URL base and book categories. It tests compatibility before adding the connection. If the adapter is unavailable, the test fails or an existing application needs review, check the entry in Prowlarr instead of creating a duplicate. Confirm the intended indexers actually appear in Chaptarr.

### Verify one book

Run the client's **Test**, then try one small, authorized download or import. Check the category, final file path and book metadata. If you use Audiobookshelf, open the imported item and test listening or reading before enabling broader monitoring. A successful connection test does not verify a download or import.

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

Use Audiobookshelf's library watcher, set up an import notification, or configure the connection yourself. Enabling the two services alone does not link them.

### Guided import notification

1. Configure the Chaptarr roots and create or reuse a **book** library in [Audiobookshelf](audiobookshelf.md). Each root must match exactly one library folder. For ebooks, the library must not be restricted to audiobooks.
2. With a core selected, enable **Set up Audiobookshelf** (`use_audiobookshelf`). In the checklist, use the managed Audiobookshelf server's protected setup key or provide a dedicated API key linked to an active administrator. Chaptarr stores the key for future notifications.
3. Apply the connection task. DUMB tests the native connector, saves the import notification and checks the saved mappings. A mixed root needs two mappings, one per format, even when both use the same folder. Setup does not start a scan or replace an existing notification. You can enable other events, such as upgrades, in Chaptarr yourself.

### Manual connection

For Audiobookshelf in the same DUMB installation:

| Setting | Value |
|---|---|
| Host | `127.0.0.1` |
| Port | Audiobookshelf's saved port; initially `13378` |
| Use SSL | No for the internal HTTP listener |
| URL Base | `/audiobookshelf` |
| API key | Audiobookshelf's own key linked to an administrator account |

Keep the key private; it is not a DUMB dashboard token. Current upstream Chaptarr requires administrator access for its Audiobookshelf connection. In **Library mappings**, select the intended **Chaptarr root folder**, **audiobook or ebook media type**, and destination **Audiobookshelf library and folder**. Save and re-open the connection to confirm those mappings persisted. Select only the import/upgrade events you intend to trigger scans, and retain the native application access settings.

Include the exact imported folder in the Audiobookshelf library and grant the server read access. After an import, locate the actual item in Audiobookshelf and verify playback or reading. A connection **Test** can succeed with empty library mappings; it does not validate the complete mapping or event handoff. A watcher notification or scan HTTP 200 likewise does not prove that the item was scanned, matched correctly, or playable.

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

- **UI unavailable:** check the assigned port, `/chaptarr/`, service logs and native access settings.
- **Remote access reports an invalid or restricted host:** Open Chaptarr locally and check **Settings → General → Host → Allowed Hosts**. If you restrict the list, preserve trusted entries and add the hostnames or IPs used for DUMB, Chaptarr and your reverse proxy, including any custom non-loopback Traefik host. Separate entries with commas; omit schemes, ports and paths. Keep **Authentication Required** set to **Enabled** under **Security**. Do not publish the native port to work around a proxy error. DUMB does not change your account or host list.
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
