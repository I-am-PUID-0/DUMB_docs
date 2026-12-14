---
development_only: true
title: Silo Server
description: Set up Silo Server in DUMB with persistent PostgreSQL and library state, native browser access, separate client compatibility ports, and guarded media maintenance.
icon: lucide/play
---

# Silo Server

[Silo Server](https://github.com/Silo-Server/silo-server) serves an existing media library through its native browser interface and supported client compatibility interfaces. DUMB installs and manages Silo as a core media server. It is disabled until you select it.

## First setup

1. Select **Silo Server** during onboarding, either as the guided media server or from **Media servers and playback**. Review its native and compatibility ports on the options page.
2. Start Silo and wait for its installation and PostgreSQL checks to complete. The first installation builds the server and web interface from official source and can take longer than installing a prebuilt service.
3. Open the Silo service page and select **Embedded UI**. Complete its initial administrator setup, or sign in to an existing account. DUMB login and Silo login are separate.
4. Add the intended media libraries using folders visible **inside the DUMB container**. For an Arr workflow, use the curated root folder saved in that Arr instance. Check that the folder is readable and the provider mount is available before scanning.
5. Scan a small library, review the identified items, then play and seek through one item. Test the actual client and transcoding settings you intend to use.
6. Configure [Media Library Protection](#protect-libraries-during-storage-outages) before allowing unattended maintenance of a remote or virtual mount.

A running service, successful login, or successful scan does not establish that the full playback path works. If an item is missing, compare Silo's library path with the workflow's saved root; if playback fails, inspect Silo's native logs and confirm the mount is available.

## Setup checklist

With the supported backend setup capability, DUMB can initialize an **explicitly fresh** Silo administrator using the username, email and password you provide. It retains a dedicated native application API key privately after verification. Existing initialized accounts are preserved.

Administrator setup and library setup are separate steps. In **Create the first
Silo administrator**, enter the administrator details and choose **Apply
configuration**. Review the result before continuing to **Create or reuse
selected media libraries**. Applying the administrator step does not create
libraries; saved library choices remain available in their own step.

The library task supports movie and TV libraries. It reuses an exact matching name, media type and folder selection. Creating a library requires your explicit choice to create it **and** consent to the initial scan: Silo automatically queues that first scan, so DUMB cannot create a fresh library with scanning suppressed. Review the paths and mount before approving creation.

Choose **Browse folders** beside a library's paths to navigate folders visible
inside DUMB, then choose **Use this folder**. You can add multiple paths or enter
them manually. Choosing a folder only edits the draft; it does not create a
library or run a scan. For each missing library, select **Create this library
only when missing** and approve its initial scan, then choose **Apply
configuration** in the library step. Review the result to see whether DUMB
verified the libraries or still needs input. If browsing reports an unavailable
folder, check its mount and permissions before proceeding.

Use the [setup checklist](../../features/setup-checklist.md) to review remaining actions. DUMB does not add a new acquisition or download workflow merely because Silo is selected. Upstream Silo does not currently support `.strm` libraries; point it at supported readable media files or mounted files instead.

## Storage and PostgreSQL

DUMB uses its managed **PostgreSQL 16 or newer** service and a separate Silo database with the **pgvector** extension. pgvector is a PostgreSQL extension required by Silo. A custom database must meet the same requirements; DUMB verifies it before starting Silo.

Keep Silo's private application state on positively identified local persistent storage. DUMB rejects remote or unsupported state filesystems, including NFS, SMB, FUSE, 9p and Ceph. Media library folders may still use remote or FUSE mounts. By default, `/silo` follows DUMB's service data-root mapping. It contains the encryption key, managed database connection reference, artwork, plugin state, client compatibility state and SQLite user-state files. The managed program itself lives separately under `/opt/silo`.

### Private application-state permissions

Silo's `config_dir`, normally reached through the managed `/silo` mapping, uses the configured service UID/GID (`PUID`/`PGID`). It is separate from the controller-owned [recovery receipts](#recovery-ownership-after-a-container-recreation) under `/config/silo-updates/`.

On a clean install, a directory under a TrueNAS/ZFS dataset can inherit shared permissions or a default ACL. A controller containing the storage correction creates new Silo state directories with owner-only permissions (`0700`). It can also prepare an empty managed `<data_root>/silo` directory after verifying its ownership, local filesystem and mount/ACL checks. A basic inherited POSIX default ACL is preserved; the correction does not change the parent dataset or neighboring services.

Populated directories and unsafe custom or directly mounted targets are not automatically repaired. If an existing directory is rejected, preserve its catalog, original encryption key and other state for review. Unrelated owners, unexpected links, access ACLs and NFSv4 ACLs also require review. Do not use recursive `chmod`/`chown` or broad dataset ACL changes to bypass the guard.

Native Silo plugins run with the configured service user's trust and file access. Install only plugins you trust with that account and the mounted files it can read or change.

!!! warning "Restore the original key with the database"

    Preserve Silo's original encryption key together with its database and application state. An existing database must not be started with a newly generated replacement key. DUMB stops preparation if the expected original key is missing. Restore it from the matching backup before retrying.

Use a **whole-installation** [Installation Backup & Restore](../../features/installation-backups.md) archive for the managed PostgreSQL cluster together with Silo's application state and original key, or use Silo's native backup and documented restore procedure. DUMB's **selected-service backup/restore is unavailable for Silo**: its native PostgreSQL extensions require privileges that the restricted per-service restore deliberately does not grant. The preview explains this before starting a backup or restore.

External databases and secret files outside the managed configuration directory need their own coordinated backup. A native restore target needs the required PostgreSQL extensions prepared and Silo's original encryption key. Silo libraries and media mounts must be backed up separately from the application runtime.

DUMB enables Silo's native backup support by default with `SILO_BACKUP_ENABLED=true`, while preserving an explicit `false` setting. Check the native backup configuration and keep a verified recovery copy before upgrading.

Before updating Silo, preserve a matching database/state backup. Retaining the previous program on a failed build does not reverse an upstream database migration. See [Install cache and safe updates](../../features/install-cache.md).

## Source selection and updates

DUMB defaults to an exact Silo source commit because that snapshot was qualified
with DUMB's native build, PostgreSQL compatibility, APIs and migration handling.
The pin makes the chosen revision repeatable across installations; it does not
mean Silo can never be updated.

On December 4, 2026, upstream had no published GitHub releases or Git tags.
Its rolling container labels, such as `latest` and `build-N`, are not numbered
product releases or native binary downloads. Upstream now documents a
[SemVer release policy](https://github.com/Silo-Server/silo-server/blob/a55887d319d5c4b4dbe60ef228cc435ab18deeaa/docs/release-versioning.md);
check the [release page](https://github.com/Silo-Server/silo-server/releases)
for later changes. Future release tags can identify source revisions to qualify
and build, even if no native binary assets are published.

To choose a moving source branch instead of the default snapshot, clear the
`commit_sha` value, enable `branch_enabled`, and set `branch` to `main` or another
intended official branch. A non-empty commit SHA takes precedence over the
branch choice. DUMB records the exact resolved commit in the installed program's
source metadata.

Branch mode supports manual update checks and installation of the selected
source. An ordinary service restart reuses a matching installed program. If
container recreation or removal leaves the program absent, installation can
resolve the branch again and select a newer commit. Review the source selection
and keep a matching backup before reinstalling or upgrading; a branch selection
does not certify every later commit against the existing database or clients.

## Browser and client access

The embedded UI uses Silo's **native** interface. Silo's optional Jellyfin and Audiobookshelf compatibility listeners are separate interfaces for clients that support those protocols; they are not the native Silo API.

| Interface | Default DUMB port | Use |
|---|---:|---|
| Native Silo | `8070` | Silo web UI, native API and native clients |
| Jellyfin compatibility | `8071` | Supported Jellyfin-compatible clients |
| Audiobookshelf compatibility | `8072` | Supported Audiobookshelf-compatible clients |

DUMB reserves all three configured ports to prevent collisions. Startup may move conflicting ports; use the values saved in the running configuration. Direct client access requires the corresponding Docker host port to be published. Only publish the interfaces you intend to use.

Review compatibility enablement in Silo's native server settings and restart when Silo marks a change as requiring restart. A compatible client may support only part of its protocol; test sign-in, library visibility, playback, seeking and the user's permissions in that client. Do not point a Jellyfin-compatible client at Silo's native port, or use Jellyfin credentials as a native Silo application key.

The dashboard keeps each embedded Silo instance's browser storage and OAuth cookies separate from DUMB and other services. It preserves native bearer authentication, ranged media responses and WebSocket ticket subprotocols. Native application routes retain their own path after navigation and reload.

OAuth sign-in still requires the provider and Silo's reachable public URL to be configured correctly. The embedded route is an operator access path, not a substitute for the public callback origin. Test the configured provider before relying on remote sign-in.

## Protect libraries during storage outages

Open **Silo Server → Tools → Library Protection** when the backend advertises Silo protection support. Supply a dedicated **native Silo application API key**, then review the protected mount roots and save the policy.

With the consented Silo setup capability, the saved setup guide can prepare
these prerequisites for you:

1. Open the Silo library-protection step and review the current settings.
2. Agree separately to disable **Empty trash after scan** and **Autoscan** for
   the settings you want DUMB to change. The agreements start unchecked. Settings
   already disabled are reused without another write.
3. Choose **Preview changes**, review the proposal, then choose **Apply
   configuration**. Avoid editing these settings in another tab while applying.
   DUMB preserves Autoscan's current polling and debounce choices and reports
   changes it can confirm; a partial or uncertain result stays incomplete.
4. Finish active playback and wait for ongoing scans to become idle, then use
   the Silo service's **Restart** control in DUMB. The guide does not restart
   Silo for you or schedule a restart after
   playback. A saved setting is not proof that the running process has applied it.
5. Wait for Silo to be ready and choose **Recheck this step**. DUMB must observe
   the required restart and quiet scan activity before marking these prerequisites
   verified. Do not rely on online protection while a check remains incomplete.
6. Review the protected mounts in **Library Protection** and explicitly enable
   the policy. Preparing the settings does not enable a new protection policy.

In the currently qualified Silo build, `scanner.empty_trash_after_scan` is an
admin API setting without a native web UI control; the consented DUMB action
handles that request. Native Autoscan's enable switch is under **Admin →
Autoscan → Sources** (`/admin/autoscan`), rather than its Settings page.
**Restart after playback finishes** is an instruction to the operator, not a
Silo setting. Silo's own restart button appears in a pending-restart banner and
does not wait for active streams to finish.

Older DUMB controllers can only check these prerequisites. Configure the
empty-trash setting through Silo's native admin settings API, disable Autoscan
on its Sources page, and restart Silo when idle before rechecking. Keep unresolved
guard errors visible rather than treating saved configuration as verified runtime.

DUMB checks native playback and scan activity. It can stop an idle Silo during a storage outage and preserve a busy server while playback finishes. It refuses online scan protection if the native settings cannot be safely preserved, including enabled autoscan or an unacknowledged restart. A guard error remains visible for recovery; it does not mean protection succeeded.

Changing native library roots can itself queue a scan. Do not change roots during an outage. See [Media Library Protection](../../features/media-library-protection.md) for manual-operation choices, recovery and policy scope.

## Hardware acceleration

For supported Intel hardware, use a DUMB image or native helper containing the FFmpeg bundle correction. AMD64 images include Jellyfin's FFmpeg bundle and its Intel iHD media driver even when the Jellyfin service is disabled. OpenCL HDR-to-SDR tone mapping also needs a compatible compute runtime; the existing current/legacy Intel OpenCL packages remain separate from the media driver. ARM64 keeps the system or custom FFmpeg fallback and does not receive this Intel bundle.

1. Prepare [Docker GPU access](../../deployment/docker.md#intel-gpu-transcoding) or [native Proxmox GPU access](../../deployment/proxmox.md#silo-and-its-ffmpeg-bundle). The actual Silo service account must be able to use the selected `/dev/dri/renderD*` device through its primary or supplementary groups. A successful root-only test does not establish that access.
2. In Silo, review **Admin → Settings → Playback** (`/admin/settings/playback`), including hardware acceleration, render device and tone-mapping choices. DUMB supplies the FFmpeg path; it does not force Silo's GPU or playback policy. Restart Silo when idle after changing its launch environment.
3. Force a short transcode by choosing a lower resolution or bitrate, then inspect Silo's logs for the selected binary, hardware decoder/encoder and errors. Test HDR-to-SDR separately if you need tone mapping. Direct play, a listed encoder/filter, or a healthy service does not prove this path works.

Check hardware-generation and codec support in [Jellyfin's Intel guide](https://jellyfin.org/docs/general/post-install/transcoding/hardware-acceleration/intel/). Its driver and device requirements apply to the shared FFmpeg tools; configure playback in Silo itself.

### FFmpeg selection and existing overrides

DUMB chooses the launch path in this order; a nonempty override always wins:

1. A nonempty `silo.env.SILO_FFMPEG_PATH` in DUMB Config.
2. A nonempty `SILO_FFMPEG_PATH` inherited from the Docker or native controller environment.
3. The executable `/usr/lib/jellyfin-ffmpeg/ffmpeg`.
4. `ffmpeg` found on `PATH`.

Use an absolute path **inside DUMB** for a custom override, and keep the matching `ffprobe` beside a normally named `ffmpeg` binary. The qualified Silo source derives that probe path from FFmpeg. An explicit path is preserved even if it is missing; it is not silently replaced with a different build. Explicit `LIBVA_DRIVER_NAME` and `LIBVA_DRIVERS_PATH` overrides are preserved too.

Older controllers may have saved an automatically selected `/usr/bin/ffmpeg` into `silo.env`. DUMB cannot distinguish that value from an intentional override, so it remains selected. After verifying the replacement bundle and service-account GPU access, clear only the obsolete `SILO_FFMPEG_PATH` value, and any inherited override you no longer want, to resume automatic selection. New automatic or inherited selections are supplied at launch without being saved as per-service overrides.

Keep a working FFmpeg bind mount, host package and environment overrides until the replacement is verified. A bind mount over `/usr/lib/jellyfin-ffmpeg` hides the image's bundle at that path; validate the new image separately before changing the working deployment. Updating Silo's source alone does not install missing image packages.

## Version selection and troubleshooting

Silo currently has no supported release assets. DUMB's default is an exact reviewed source commit. On **DUMB Config**, use the advertised source controls to choose a different full 40-character commit SHA or an official branch. A commit pin takes precedence over the branch and prevents automatic advancement. Branch updates remain subject to the selected update policy.

DUMB's source build applies a narrow PostgreSQL compatibility adjustment to the initial schema dump: it sets `transaction_timeout` only when the selected PostgreSQL server supports that parameter. The schema and data statements retain their upstream behavior. Build provenance records the upstream revision, `source_modified=true`, and compatibility patch level `1` so the installed program remains identifiable.

If installation reports a missing Go or Node.js toolchain, update or rebuild the DUMB image before retrying. Updating this dashboard alone cannot replace the container's build tools or add pgvector.

!!! note "Development controller corrections"

    Updated `dev` controller source gives Silo's web-interface build a Node.js heap limit of half the memory currently available, capped at **4096 MiB**. It preserves any explicit heap limit in `NODE_OPTIONS` and applies only to the web build.

    Supporting memory estimates discount kernel-reported reclaimable inactive
    file cache when evaluating the container's working set. This affects the RAM
    budget, not disk cleanup or application-data persistence.

    It also preserves the existing managed PostgreSQL port when starting Silo and pgAdmin together, recognizing the database process that DUMB has already started.

    Use a controller build containing these corrections. Stable installations need a release that includes them.

### Starting after a database migration

Silo may migrate its database before opening the native web port. Allow that work to complete and read the logs before retrying a start. DUMB's readiness deadline observes startup; it does not kill a child that is still migrating.

A failed or interrupted startup leaves a private recovery receipt and holds further launches and automatic restarts. Review the receipt and logs, confirm the native backup, and restore the matching database, original encryption key and program revision when recovery requires it. Clear only the identified receipt after that review and recovery, then retry. Replacing the program alone cannot undo a database migration; DUMB does not automatically roll back the runtime after a possible schema change.

A normal ready startup marks its receipt healthy automatically. Disabling an optional compatibility listener does not prevent the native Silo port from becoming ready.

### Recovery ownership after a container recreation

Silo's recovery receipts under `/config/silo-updates/` belong to the **DUMB controller account**. They are separate from Silo's persistent application data, which uses the configured service UID/GID (`PUID`/`PGID`). A controller containing the ownership correction protects this receipt directory during startup instead of assigning it to the service account.

A controller containing the legacy-ownership repair can automatically restore this directory and its receipts from the configured service UID/GID to the controller account. It first validates the whole tree, including its owners, private modes, mount identity and supported native receipt filenames, format and status. It repairs only recognized managed state and preserves the receipt contents and recorded phase.

If that validation rejects an unrelated owner, a link, a separate mount or a malformed receipt, DUMB preserves the state for operator review. Do not recursively change permissions or delete receipts to bypass the refusal. Review the exact directory, ownership, mount and receipt provenance before any manual metadata repair.

Correcting ownership does not clear a `starting` or `recovery_required` hold. Those states still require the database, original key and program-revision review described above.

Container recreation can also remove the program under `/opt/silo` while
persistent configuration, PostgreSQL and the original key remain. A receipt
ownership repair does not reinstall that program; keep the persistent state
intact while installation or [program reuse](#program-reuse-after-container-recreation)
runs.

### Program reuse after container recreation

On supporting controller builds, DUMB retains Silo's exact accepted source
revision separately from its replaceable program directory. If that directory
is missing, a compatible verified compiled program and web client can be restored
from the persistent install cache without repeating their source builds.

DUMB checks the copied candidate against its retained digest, build/platform
identity and native smoke test before activation. It then performs normal
startup and readiness checks. A cache miss, corrupt payload or incompatible
image/build environment triggers a rebuild of the same accepted revision, not
an implicit move to a newer branch head. If the required source cannot be
retrieved and verified, installation stops with existing data preserved.

An older installed runtime can remain usable without being eligible for this
compiled cache. Its exact source is retained, but the first recreation may
still require a source build. DUMB does not recursively change that historical
tree's permissions merely to make it cacheable; a later fresh candidate is
prepared separately.

Keep `/config` and the normal Silo data/PostgreSQL mounts. The controller-owned
accepted-target records under `/config/runtime-installations` are separate from
the recovery receipts under `/config/silo-updates` and from pruneable cache
bytes. Neither cache reuse nor an accepted-target record clears a recovery hold,
restores a database or proves client playback. See
[install-cache behavior](../../features/install-cache.md#container-recreation-and-accepted-install-targets).

| Symptom | Check |
|---|---|
| Installation or startup fails | Silo logs, image toolchains, FFmpeg, PostgreSQL version and pgvector |
| Existing database refuses to start | Original encryption key, exact database selection and matching private state |
| Configuration directory is rejected | Check [private application-state permissions](#private-application-state-permissions); only a recognized empty managed directory can be prepared automatically. Preserve rejected populated state for review |
| Recovery directory must be controller-owned and private | Use a controller containing the validated legacy-ownership repair; if it still refuses the tree, preserve `/config/silo-updates/` and review the reported owner, permissions, mount and receipt format |
| Startup is held after a failed update or restart | Review the identified recovery receipt and logs; restore matching database, key and runtime before clearing the hold |
| Native UI works but a client fails | Correct compatibility listener, enabled native settings, published port and client protocol support |
| Protection reports a guard error | Native application key, trash setting, completed restart and disabled autoscan |
| Media is missing or cannot seek | Mounted library path, provider availability, ranged access and client/transcoding logs |

<details class="geek-details" markdown="1">
<summary>Technical details: managed configuration and persistence</summary>

The service key is `silo`, with the default process name `Silo Server`. The generated embedded route uses the sanitized process name, normally `/ui/silo_server/` through the dashboard and `/service/ui/silo_server/` through Traefik. Native routes must not be given Jellyfin's `/web` prefix.

Key DUMB settings are `port`, `jellyfin_port`, `audiobookshelf_port`, `config_dir`, `runtime_dir`, `commit_sha`, `branch_enabled` and `branch`. DUMB runs the integrated Silo mode and supplies separate native listener ports. Native settings and their restart requirements remain authoritative.

The managed database URL and encryption key are stored in private files under the configuration directory; do not paste their contents into support logs or configuration examples. An externally provided `DATABASE_URL_FILE` or `SECRET_KEY_FILE` must remain readable to the configured service user and be backed up separately when it is outside this directory.

Upstream still expects `/var/lib/silo` for some native state. DUMB binds that managed state path to the selected configuration directory and refuses to replace unrelated existing state there. Preserve and migrate an older installation before retrying a conflicting setup.

`startup_timeout_seconds=0` derives a readiness observation budget from the native migration and backup limits. The current default is `6615` seconds, allowing for lock waits, migration/index work, bootstrap backups and final stabilization. A positive value overrides the observation budget; it still does not authorize killing a migrating process. Explicit per-service `auto_restart.grace_period_seconds` values remain honored.

Recovery receipts live under `/config/silo-updates/`, named using a 24-character hash of the configuration directory. They retain the old/new program revision, configuration fingerprint and phase without the encryption key or database URL. Preserve the identified receipt as recovery evidence, and clear only that exact file after resolving its recorded state.

Silo's native JSON or text logs appear in the DUMB log view with native timestamps, severity and component context. Reset/removal is a separate operation: review its exact managed-path preview and the files it proposes to preserve before applying it. Media folders are not runtime directories.

</details>
