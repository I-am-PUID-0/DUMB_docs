---
title: InfiniDysk troubleshooting
description: Diagnose InfiniDysk startup, migration readiness, playback performance, SQLite pressure, authentication, and failed updates in DUMB.
icon: lucide/cloud
---

# InfiniDysk troubleshooting

[Back to InfiniDysk setup](infinidysk.md).

<!-- visual:service-flow -->
## At a glance

Check the reported state before restarting. A legitimate database migration can accept connections while the application is still starting.

```mermaid
flowchart TD
    A["Open status and logs"] --> B{"Migration advancing?"}
    B -->|Yes| C["Let it finish and watch progress"]
    B -->|No| D["Check storage and the reported error"]
    D --> E["Follow targeted recovery guidance"]
    C --> F["Recheck health, import and playback"]
```


## InfiniDysk starts but its port is already open

The maintained InfiniDysk fork serves a controlled migration status responder while
blocking database migrations run. During that phase the backend port can accept
connections, but `/health` returns HTTP `503` with
`{"status":"migrating"}`. DUMB's service health shows **Starting** and keeps
stack readiness open until InfiniDysk's real backend returns `Healthy`.

This is not an Auto-restart failure. Do not repeatedly restart or interrupt a
legitimate migration. Open InfiniDysk's embedded UI to view its migration progress.
If the state never advances, inspect InfiniDysk logs and available storage before
deciding whether recovery is required.

<!-- dev:start -->
## GitHub rate limit blocks InfiniDysk 2 startup or updates

After a container rebuild, DUMB may need to download the exact InfiniDysk 2
release you had installed. If GitHub limits release checks, InfiniDysk and apps
waiting for its mount can stay stopped. Keep the installed-release record and
database. Do not downgrade or repeat the migration.

1. If the error reports a **GitHub API rate limit**, wait before retrying.
   Follow the reset time (UTC) or retry interval if GitHub supplies one.
2. For a higher limit, you can [add a GitHub token](../../features/configuration.md#add-an-integration-token)
   in **Settings → Tokens**. Select **Save** and wait for **Saved**.
   DUMB uses this token for native release checks at `api.github.com`, not for
   archive downloads. Older builds may check anonymously even with a saved token.
3. Retry the update or start InfiniDysk again. Check that its mount is available
   before starting any apps that depend on it.

## Native InfiniDysk 2 reports a dead mount

A crashed native process can leave a FUSE mount reporting `Transport endpoint
is not connected`. During the next native 2.x start, DUMB can recover that
mount only when kernel mount information confirms the exact configured path,
InfiniDysk filesystem and expected user/group, with no nested mounts and with
the native data lock available. It rechecks the mount identity before
detaching it, then checks the underlying directory before starting InfiniDysk.
This detaches the dead filesystem; it does not delete library or database data.

Live, foreign, changed or uncertain mounts remain blocked. If startup still
refuses the path, inspect the reported owner and mount error instead of
force-unmounting it or changing ownership. Migration previews and prerequisite
checks remain read-only and do not perform this recovery. See
[mount and library continuity](../../features/infinidysk-v2-migration.md#mount-and-library-continuity).

## Native InfiniDysk 2 reports FUSE tuning warnings

Builds with DUMB's automatic native FUSE tuning apply the effective performance
settings selected in InfiniDysk to its mounted filesystem. DUMB checks the running
service and its exact mount before adjusting readahead, background requests and
the congestion limit. It follows accepted setting changes and new mounts while
preserving the configured service UID/GID, including an Unraid installation
configured with `99:100`.

The standard rootful [Docker FUSE configuration](../../deployment/docker.md#3-download-and-edit-the-compose-file)
provides the required device, capability and security settings. No extra host
bind, Docker socket or host service is needed. Do not change `PUID` to `0`, enable
privileged mode or grant additional capabilities to the native InfiniDysk process.

A native startup warning can appear before DUMB applies tuning. Check DUMB's
later tuning result and kernel-value readback in the logs; the earlier warning
alone does not mean the mount failed. If a rootless deployment, custom security
profile or unavailable kernel interface prevents tuning, DUMB reports an
explanatory warning and leaves the service running. Follow that warning and check
the existing FUSE permissions; do not force changes to unrelated mounts or global
kernel settings. Mount readiness and actual playback still need their own checks.
<!-- dev:end -->

## Compare InfiniDysk performance

Open the InfiniDysk service page's **AI Assist** tab and choose **Performance** to compare a selected window with the previous matching period or with the period before the latest DUMB-saved setting change.

In addition to generic logs and process metrics, DUMB can read the maintained fork's `metrics.sqlite` and `db.sqlite` in read-only mode. The evidence includes queue worker settings, segment success/missing/error/retry rates, provider latency, read-session activity, queue completion/failure timing, long-running queue processors, and busy-period throughput.

Use **Preview bundle** first to confirm native telemetry is available and check the exact coverage. These metrics do not measure Plex click-to-first-frame latency, so playback-start conclusions should remain qualified unless Plex-side timing is correlated separately.

See [AI Assistant](../../features/ai-assistant.md#infinidysk-native-evidence) for the full evidence and safety model.

## Assess SQLite pressure

By default, InfiniDysk stores its main operational database and local metrics/helper stores in SQLite. A fresh v1.2.0+ installation or successful guarded DUMB cutover can move only the main database to PostgreSQL; the DUMB migration adapter accepts official stable v1.2.0-or-newer runtimes only while the source and staged target exactly match its supported database contract. `metrics.sqlite`, `warden.db`, and `usenet-migration.db` remain local SQLite files. DUMB can monitor the detected database surfaces from **Metrics → Settings → Database Health Monitoring** or the InfiniDysk service page's **Database Health** panel.

Start with **Standard / passive** mode and collect through normal imports, health checks, and playback. Use **Enhanced / read-only probes** when you also want bounded metadata latency. Repeated lock/busy/timeout errors, sustained WAL growth, slow probes, or network-filesystem placement are stronger signals than database size alone. Moving the main database does not resolve pressure in a separate local helper store, so check which file/provider owns the signal before changing the main database provider. See [Metrics Collection](../../features/metrics.md#database-health-monitoring) for the safety boundary and interpretation guidance.

<!-- dev:start -->
## InfiniDysk 2: missing Arr root folder

Check **Settings → Media Management → Root Folders** in the Arr app. DUMB creates the library folder and registers it when the linked services start, before the first download. Keep `core_service` set to `infinidysk`. For example, a Radarr instance named `Usenet` normally uses `/mnt/debrid/infinidysk-symlinks/radarr-usenet`. Instances linked to both InfiniDysk and Decypharr use `/mnt/debrid/combined_symlinks` as the base. Existing legacy NzbDAV paths are preserved.

* After updating DUMB, restart the affected Arr service and check the root again. If it is missing, check the Arr API and directory ownership. Lidarr also needs quality and metadata profiles.
* Before creating a download client, DUMB adds the instance category (for example, `radarr-usenet`) to InfiniDysk's SAB categories without removing existing entries. If an environment override locks that list, add the missing category to the override and restart InfiniDysk.
* A green **Test** under **Download Clients** verifies the connection, not the library folder. A manually configured client with a different category can still need review. DUMB leaves conflicting clients alone and checks the root separately. Do not delete a working client to trigger root setup.
<!-- dev:end -->

## Integration and update checks

!!! warning "Permission changes"

    DUMB updates Arr media-management permissions to enable chmod operations (folder `777`, file `666`).
    If you manage permissions manually, review these settings after integration.

* If rclone fails to authenticate, verify `WEBDAV_USER`/`WEBDAV_PASSWORD` and restart the container.
* If Arr download clients are not created, confirm each Arr instance is enabled and has a readable `config.xml` for API key discovery.
* If Arr root folders are missing, verify `core_service` includes `infinidysk` and the Arr API is reachable.
* Every release install automatically tries InfiniDysk's matching verified Linux
  x64/ARM64 prebuilt archive first. If the archive is absent, has no published
  SHA-256 digest, fails validation, or is not available for the current
  architecture, DUMB keeps the live runtime untouched and automatically falls
  back to the source build. This behavior is inherent and has no user-facing
  toggle. For the official InfiniDysk repository, the moving `prerelease` selector
  follows its `rc` channel; this avoids selecting a newer development snapshot.
  Its installed marker is `<tag>-<short-sha>`; update checks resolve the current
  tag commit before comparing, so an unchanged prerelease is reported as current
  while a tag moved to a different commit remains detectable.
  Source fallback resolves the selected tag to its immutable commit before
  downloading; branch/commit installs use an on-demand managed .NET SDK.
  DUMB merges the InfiniDysk-specific build variables with the container environment so system tools
  remain available, and invokes `/bin/bash` explicitly when installing the SDK.
  An error such as `No such file or directory: 'bash'` indicates an image that
  predates this fix and should be retested after pulling a fixed tag and
  recreating the container.
* If a production v1.2.0 update fails with a permission error for
  `session.key`, update/restart DUMB so its bounded writable-state preflight
  repairs that file to the configured PUID/PGID. DUMB also protects
  `session.key` from release archive clear/merge replacement. Do not delete
  the key unless you intentionally want to invalidate existing InfiniDysk
  sessions.
* Check `/log` for InfiniDysk startup errors, and ensure `frontend_port`/`backend_port` are not already in use.

---
