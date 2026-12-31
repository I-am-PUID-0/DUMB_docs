---
development_only: true
title: Audiobookshelf
description: Run Audiobookshelf in DUMB for audiobook, ebook, and podcast libraries with persistent storage, first-run accounts, media mounts, and updates.
icon: lucide/book-open
---

# Audiobookshelf

[Audiobookshelf](https://www.audiobookshelf.org/) serves audiobook and podcast libraries, tracks listening progress, and provides basic ebook reading. DUMB runs it inside the DUMB container as an optional managed service.

<!-- visual:service-flow -->
## At a glance

Use folders mounted inside DUMB. Audiobookshelf library setup is separate from acquiring new book files.

```mermaid
flowchart TD
    A["Open Audiobookshelf"] --> B
    B["Create or sign in to its administrator account"] --> C
    C["Add the mounted book or podcast folders"] --> D
    D["Scan and review identified items"] --> E
    E["Test listening or reading"]
```


DUMB handles installation, updates, process control, and web access. Add existing book files through your media mounts and configure libraries in Audiobookshelf. Book acquisition and download-client integration remain separate workflows; podcast subscriptions and episode downloads are configured in Audiobookshelf.

[Chaptarr](chaptarr.md) is an optional companion for finding and organizing audiobook and ebook files. Enable it separately. To [set up import notifications](chaptarr.md#connect-audiobookshelf-deliberately), use the exact same book folders, one mapping per format, and an administrator-linked Audiobookshelf API key. Enabling either service alone does not connect them.

## First-time setup

1. Start Audiobookshelf and open its UI from the DUMB service page.
2. On a new server, create its first administrator account and password.
   If you expected an existing library, [check the configuration directory](#the-setup-screen-appears-again-after-container-replacement)
   before creating an account.
3. Sign in with your Audiobookshelf account.
4. Add a book or podcast library and choose one or more mounted container folders.
5. Scan the library and review the identified items before listening or reading.

The account created here is used by Audiobookshelf's web and mobile clients. See the [upstream initialization API](https://api.audiobookshelf.org/#initialize-the-server) for the corresponding first-run setup contract.

For direct access, publish the assigned port on the DUMB container and open:

```text
http://<dumb-host>:13378/audiobookshelf/
```

DUMB uses Audiobookshelf's standard `/audiobookshelf/` application path. Reverse proxies must preserve that path and support WebSocket connections. See [service ports](../../reference/ports.md) for port publishing and [upstream reverse proxy guidance](https://audiobookshelf.org/docs/category/reverse-proxy/).

<!-- dev:start -->
## Setup checklist and remaining work

The checklist can guide demonstrably fresh root-account setup and explicit library creation/reuse. Initialized servers remain preserved. Choose audiobook/podcast paths and user access, then test scans and actual playback. Readiness is not a library/playback test.

Requires the backend setup-arrangement capability. See [Setup checklist and automation](../../features/setup-checklist.md) for retained tasks, coverage and safe retries.
<!-- dev:end -->

## Runtime requirements

The managed installation supports Linux amd64 and arm64 and uses Node.js 24 and FFmpeg from the DUMB image. Update the DUMB image before enabling Audiobookshelf if an older image lacks these runtimes.

## Enable Audiobookshelf

Select **Audiobookshelf** in the **Optional Services** onboarding step. For an existing installation, open its service page, enable it in **DUMB Config**, save, and start it.

The relevant defaults are:

```json
{
"audiobookshelf": {
  "enabled": false,
  "process_name": "Audiobookshelf",
  "release_version_enabled": false,
  "release_version": "latest",
  "commit_sha": "",
  "branch_enabled": false,
  "branch": "master",
  "auto_update": false,
  "auto_update_interval": 24,
  "auto_update_start_time": "04:00",
  "port": 13378,
  "runtime_dir": "/opt/audiobookshelf",
  "config_dir": "/audiobookshelf/config",
  "metadata_dir": "/audiobookshelf/metadata"
}
}
```

| Setting | Purpose |
| ------- | ------- |
| `port` | Listener port; use the actual assigned port shown in DUMB |
| `runtime_dir` | Managed application files, separate from persistent state |
| `config_dir` | SQLite database, accounts, libraries, settings, and progress |
| `metadata_dir` | Metadata, images, cache, streams, logs, and backups |
| `release_version_enabled` / `release_version` | Follow the [supported release line](#published-releases) with `latest`, or select an exact published tag |
| `branch_enabled` / `branch` | Build the selected official source branch, defaulting to `master` |
| `commit_sha` | Pin an exact full 40-character source commit; overrides branch and release selection |
| `auto_update` | Enable scheduled release updates; branch and commit selections disable automatic updates |

Use `config_dir` and `metadata_dir` to choose the persistent data paths. Library folders are selected separately in Audiobookshelf.

## Persistent storage and media mounts

With DUMB's normal `/data` volume, `/audiobookshelf` maps to `/data/audiobookshelf`. The default database and metadata therefore persist under `/data/audiobookshelf/config` and `/data/audiobookshelf/metadata`. Keep both directories when upgrading or replacing the container. Application files in `/opt/audiobookshelf` are managed separately.

Keep the SQLite configuration directory on local storage. Audiobookshelf's [storage requirements](https://audiobookshelf.org/docs/documentation/install/docker/#docker-compose) exclude network-backed configuration databases. If your `/data` volume uses NFS or SMB, mount a local directory separately, for example at `/audiobookshelf-config`, and set `config_dir` to that path.

Add your media folders to the existing DUMB Compose service. For example:

```yaml
services:
  DUMB:
    volumes:
      - ./data:/data
      - /srv/media/audiobooks:/audiobooks:ro
      - /srv/media/ebooks:/ebooks:ro
      - /srv/media/podcasts:/podcasts
```

Adjust the host paths to your folders. Inside Audiobookshelf, select the container paths `/audiobooks`, `/ebooks`, or `/podcasts`, rather than their host paths.

The managed service uses DUMB's configured `puid` and `pgid`. It needs read access to book folders and write access to a podcast folder when downloading episodes. The read-only book examples support scanning and playback; tools that modify source files need a writable mount.

### Program reuse after container recreation

Recreation can remove `/opt/audiobookshelf` without removing the separately
persisted configuration and metadata. Supporting controller builds retain the
exact accepted source revision and can restore a compatible verified server,
web client and production native modules from the persistent install cache.

DUMB verifies the copied program against its retained digest and checks the
Node.js/native-module ABI before loading its native SQLite module. Normal
application startup and readiness still follow. An incompatible image, missing
payload or corrupt cache can require rebuilding the same accepted revision;
it does not silently advance a selected branch or reset the server.

Keep the normal configuration, metadata and media mounts. Runtime reuse does
not create accounts, alter libraries or verify scanning and listening. See
[install-cache behavior](../../features/install-cache.md#container-recreation-and-accepted-install-targets)
for prerequisites, cache maintenance and accepted-target records.

## Organize books and podcasts

For books made of multiple files, keep each book in its own folder. A simple layout is:

```text
/audiobooks/Example Author/Example Book/01.mp3
/audiobooks/Example Author/Example Book/02.mp3
/ebooks/Example Author/Example Book/Example Book.epub
```

Audiobook and ebook files can also share the same book folder. Follow the [book directory structure guide](https://audiobookshelf.org/docs/documentation/libraries/book-library/directory-structure/) to keep separate titles from being grouped together.

Ebook support is basic. Supported formats include EPUB, PDF, CBR, CBZ, AZW3, and MOBI; AZW3 and MOBI do not track reading progress. See [Audiobookshelf's ebook guide](https://audiobookshelf.org/docs/documentation/libraries/book-library/ebooks/) for primary and supplementary ebooks.

Create podcast libraries and subscriptions in Audiobookshelf. Its own podcast controls can fetch episodes into a writable library folder. See [podcast libraries](https://audiobookshelf.org/docs/category/podcast-library/).

## Updates and backups

DUMB builds the server from the [official Audiobookshelf repository](https://github.com/audiobookshelf/audiobookshelf)
and checks the server and web client together before replacing the installed
application. Older DUMB configurations that name the previous repository
owner still work; you do not need to edit the repository settings.

The 2.x source includes the Nuxt client. For 3.x, supporting DUMB builds
use the official React client release specified by the server, including
for branch and commit builds. DUMB checks the client archive against its
published SHA-256 digest and verifies the application path before installation.
If either check fails, DUMB leaves the existing installation in place.

### Published releases

On DUMB builds that support both Audiobookshelf 2.x and 3.x, `latest`
does not authorize a major upgrade. Normal startup can reuse an accepted
installation without looking for a newer release.

| Installation | What `latest` selects |
| --- | --- |
| New server with no existing data | The latest supported stable release, currently 3.x |
| Existing 2.x server | A compatible 2.x release, currently `v2.39.0` when upstream's latest is 3.x |
| Existing 3.x server | A supported 3.x release, not a downgrade to 2.x |
| Existing data but no reliable version record | DUMB asks for an exact release or commit rather than guessing which major version can open the database |

Enable `auto_update` for scheduled updates within the supported release line.
To keep a specific 2.x release, use its published tag instead of `latest`
in the release settings below. An exact release pin disables automatic updates.

<!-- dev:start -->
**Major update available** can show 3.x even when your 2.x installation is
up to date. DUMB hasn't pinned a release or changed your settings. Neither a
scheduled check nor a bulk install moves you to 3.x.

If prompted during the upgrade, confirm only the exact 3.x version you reviewed.
<!-- dev:end -->

### Upgrade from 2.x to 3.x

1. Verify a [backup of your configuration database and metadata](#backups-and-recovery)
   before changing versions. Keep the original media mounts and data paths.
2. Check whether any integrations use legacy user API tokens.
   [Audiobookshelf 3.0 removed these tokens](https://github.com/audiobookshelf/audiobookshelf/releases/tag/v3.0.0).
   If none do, continue to step 3. Otherwise:

    - [API keys were introduced in 2.26.0](https://github.com/audiobookshelf/audiobookshelf/releases/tag/v2.26.0).
      If your server is older, first update to a compatible **2.x** release
      that supports API keys, such as `v2.39.0`, using the exact release
      controls below. Verify the library and take a new backup before
      proceeding. Keep the original backup too.
    - While still on 2.x, switch each affected integration to an API key
      and test access to the intended library. If an integration cannot
      use API keys, check its upgrade options before moving to 3.x.

3. Open Audiobookshelf's **DUMB Config**, clear `commit_sha`, turn off
   `branch_enabled`, set `release_version_enabled` to `true` and enter a
   published 3.x tag such as `v3.0.1` in `release_version`. Select **Save to File**.
4. Select **Check for updates**, confirm the target and select **Install
   configured release**. For an exact source build, you can instead use a
   [full commit pin](#branches-and-source-commits). A moving branch is not
   approval to change major versions.
5. Sign in with your existing account and check the library, listening progress
   and playback. To resume release updates on 3.x, clear any commit pin,
   disable branch selection and set `release_version` to `latest`. Select
   **Save to File**, then review the automatic update schedule.

DUMB refuses to install 2.x over a recognized 3.x installation. Changing
the program version cannot undo a database migration. Do not open 3.x data
with a 2.x runtime.

### Branches and source commits

To use a branch, save these source settings in Audiobookshelf's **DUMB Config**:

```json
{
"release_version_enabled": false,
"commit_sha": "",
"branch_enabled": true,
"branch": "master"
}
```

Select **Check for updates**, then **Install configured branch** to build the selected branch head. The branch is resolved to an exact commit before building; the installed version includes its branch name and shortened commit SHA. A branch can change without changing Audiobookshelf's package version, so update checks compare the source commit.

To pin an exact revision, set `commit_sha` to its full 40-character hexadecimal GitHub commit SHA, save, and select **Install configured commit**. This selection takes precedence over the branch and release fields. Clear it before following a branch or release again.

DUMB disables scheduled automatic updates while a branch or commit is selected. Use the manual update controls to advance a branch or select another commit. A normal restart can reuse the installed build for the same branch; it does not require fetching the branch head on every start.

### Backups and recovery

Stop Audiobookshelf before copying its SQLite configuration directory, or use a SQLite-consistent backup method. Back up the configuration database, metadata, DUMB configuration, and your media separately. The application runtime is disposable; replacing it does not replace the libraries you mounted or the persistent state directories. Keep library paths stable so the saved configuration continues to locate your files.

Audiobookshelf may migrate its database after an application update. Switching to an older release, branch, or commit does not reverse those migrations; restore a compatible pre-update database backup when the older application cannot use the newer data.

DUMB's [Database Health Monitoring](../../features/metrics.md#database-health-monitoring) can observe `config_dir/absdatabase.sqlite` in Standard or Enhanced read-only mode. Enable both the global collector and monitoring for Audiobookshelf; this monitoring does not back up or repair the database.

[Reset / Remove](../../features/service-reset.md) follows DUMB's normal service controls. **Reset DUMB configuration** keeps application files and data while restoring disabled defaults. **Remove service files** lists the managed configuration, metadata, runtime, and log paths it can clear. Review that preview: custom paths outside managed roots, shared directories, and unrecognized runtimes are retained, along with media libraries and unrelated siblings under the persistent data root.

### Known upstream dependency audit

An integration check of Audiobookshelf **v2.37.1** using `npm audit --omit=dev` on **2026-10-14 (UTC)** reported **40 affected package entries** in its installed production dependency graph: **4 critical, 22 high, 6 moderate, and 8 low**. The graph includes transitive dependencies and native-build tools retained after pruning development dependencies. Runtime exploitability was not established for every reported entry.

This result covers that 2.x build, not the dependencies in every release. Proposed fixes for `axios`, `nodemailer`, and `sqlite3` include major-version changes that require separate compatibility work. This application audit is separate from the DUMB backend's Python dependency audit.

## Troubleshooting

DUMB captures the managed process log at `/log/audiobookshelf.log`; view it from the service page's logs. The native health endpoint is `http://127.0.0.1:13378/healthcheck` inside the DUMB container; replace `13378` with the saved service port if it changed.

### Audiobookshelf does not start after an update or container replacement

**Expected startup service is not running: Audiobookshelf** reports a missing
process, not the cause. Look earlier in DUMB's startup log for the first
Audiobookshelf installation, build or launch error.

- **Missing client files or an unsupported release:** check the DUMB version
  and the selected Audiobookshelf tag, branch or commit. Older installers
  expect the 2.x client source. Use a DUMB build that supports the selected
  major version. Do not replace the client by hand.
- **The matching React client cannot be verified:** check access to GitHub
  releases and confirm the selected server version specifies a published
  client with a digest. Retry the same source after resolving the error;
  do not substitute a different client or disable verification.
- **Existing data, version unknown:** if the configuration or metadata
  directory contains files but the program and installation record cannot
  identify a version, neither `latest` nor a branch is safe. Use the last
  successful installation or backup records to identify the matching
  release or commit. If you cannot establish which version used the database,
  preserve the data and ask for help before selecting a version. Do not
  reset the service or remove its configuration to make it appear new.

### The library is empty or files are missing

Confirm that the folder exists inside the DUMB container, then use that container path in the library settings. Check permissions for DUMB's configured user and follow the supported book folder layout. Start a library scan after adding your files.

### The setup screen appears again after container replacement

Check that `config_dir` still points at the original persistent database directory and that the `/data` or custom local bind is present. An empty configuration directory starts a new Audiobookshelf server.

### Playback or live updates fail through a reverse proxy

Verify the proxy preserves `/audiobookshelf/` and allows WebSocket upgrades. Compare the result with direct access to the assigned service port.

### Search does not ignore accents

On 2.x, DUMB does not install the optional nuSQLite search extension. Audiobookshelf uses its [standard SQLite search fallback](https://github.com/audiobookshelf/audiobookshelf/blob/v2.37.1/server/Database.js#L985), so searches do not automatically remove accents. Include accents in your search when needed.

## Resources

- [Audiobookshelf documentation](https://audiobookshelf.org/docs/)
- [Official source and releases](https://github.com/audiobookshelf/audiobookshelf)
- [Library overview](https://audiobookshelf.org/docs/documentation/libraries/common-content/overview/)
