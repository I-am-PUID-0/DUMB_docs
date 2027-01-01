---
development_only: true
title: SABnzbd
description: Run SABnzbd as an optional DUMB downloader, configure Usenet and local storage manually, and connect only the Arr instances intended for local files.
icon: lucide/download
---

# SABnzbd

[SABnzbd](https://sabnzbd.org/) downloads, repairs, and extracts complete Usenet files onto local storage. DUMB can install and supervise it as an **optional service, disabled by default**. It is separate from the SABnzbd-compatible APIs provided by InfiniDysk, AltMount, and Decypharr.

Enabling SABnzbd does not change your existing streaming workflow. DUMB does **not** configure its Usenet accounts, download folders, categories, indexers, or Arr download clients. This service does not add a Keep Locally list or copy an existing streamed item into a local library.

<!-- visual:service-flow -->
## At a glance

Choose persistent storage before submitting a download. Complete the application setup yourself, then connect only the intended consumers.

```mermaid
flowchart TD
    A["Enable and start SABnzbd"] --> B["Configure access, Usenet server and folders"]
    B --> C["Create categories and connect the intended Arr"]
    C --> D["Test connection, authorized download and local import"]
```

## Enable and open SABnzbd

Select **SABnzbd** in the **Companion services** onboarding step. For an existing installation, enable `sabnzbd.enabled` in DUMB configuration, save, and start the service. The service page provides process controls, logs, updates, and its web UI.

The listener defaults to **8085**, with the native application path **`/sabnzbd/`**. Use the port actually assigned by DUMB if a collision changed it.

- Embedded access uses the dashboard's service UI; no separate service port mapping is required.
- Direct access requires publishing the assigned port, for example `8085:8085`, and opening `http://<dumb-host>:8085/sabnzbd/`.
- External clients must use an address they can reach. `127.0.0.1` works only for applications inside the same DUMB container.

DUMB manages the listener address, port, and `/sabnzbd` URL base. Keep that base path when configuring a reverse proxy. Configure SABnzbd's own credentials and access controls; DUMB dashboard authentication does not protect a directly published upstream port.

## Manual first-time setup

1. Open SABnzbd and complete its setup wizard.
2. Enter your Usenet server, port, TLS setting, credentials, and connection limit. Use an allocation that leaves room for any existing streaming providers using the same account.
3. Configure SABnzbd's username/password and the permitted access addresses. If SABnzbd rejects a dashboard or proxy hostname, add only the intended hostname to **Config → Special → `host_whitelist`** using a trusted direct connection. DUMB does not disable this protection.
4. Set **Temporary Download Folder** and **Completed Download Folder** to persistent, writable container paths. Confirm free space for complete files, repair, and extraction.
5. Create the categories you intend to use, with separate output folders where appropriate.
6. Configure indexers or a selected Arr download client manually. Test its connection before allowing searches or downloads.

See [SABnzbd's configuration guide](https://sabnzbd.org/wiki/configuration/4.5/) for the upstream application controls.

## Storage and persistence

| Location | Purpose |
|---|---|
| `/opt/sabnzbd` | DUMB-managed application and isolated Python runtime; not a download destination |
| `/sabnzbd/sabnzbd.ini` | Native SABnzbd configuration, including private settings |
| `/sabnzbd/admin` | Native queue and history state; preserve with the matching configuration and incomplete downloads |
| `/sabnzbd/logs/sabnzbd.log` | Native log |
| `/data/sabnzbd` | Default persistent namespace backing `/sabnzbd` when using DUMB's normal data-root mapping |
| Operator-selected download folders | Incomplete and completed file storage; mount and configure these explicitly |

For example, bind a host directory to `/downloads`, then choose `/downloads/incomplete` and `/downloads/complete` in SABnzbd. Mount your final local media library separately or use a common storage root when you deliberately want same-filesystem moves/hardlinks. Do not use a streaming mount or an application-runtime directory as the download destination.

SABnzbd and the importing Arr must see the same completed-file path and have suitable permissions. Applications inside DUMB use the configured service UID/GID. When a consumer is outside DUMB, align its container paths or deliberately configure a remote path mapping. Remote path mappings do not copy files or grant filesystem access.

Keep native configuration, queue, and SQLite history state on a local filesystem; download and library files can use separate persistent mounts. Back up the INI and native admin/queue/history state together, retaining matching incomplete files if you need to resume interrupted downloads. Preserve completed downloads separately.

Disabling or resetting the service is not a request to delete downloaded media. SABnzbd service-file removal preserves settings, queue, history, and downloads; it removes only the recognized managed runtime. Review any removal preview and your chosen paths before authorizing deletion.

If you change SABnzbd's native log directory, update the advanced DUMB `sabnzbd.log_file` setting to the same native log file. DUMB does not move an existing native log directory for you.

## Program reuse after container recreation

Supporting controller builds retain the accepted SABnzbd source and can restore
its verified program, translations and Python dependencies from the install
cache. Reuse is bound to the image's Python/native ABI and the final install
path; DUMB does not treat an arbitrary copied virtual environment as portable.
Native SABCTools/version checks still run before activation. Configuration,
queue/history and downloads remain outside the program artifact. A missing or
incompatible cache can require rebuilding the same accepted source. See
[install-cache behavior](../../features/install-cache.md#container-recreation-and-accepted-install-targets).

## Connect an Arr manually

In the **intended** Sonarr, Radarr, Lidarr, or Whisparr instance, add a **SABnzbd** download client:

| Setting | Example for an Arr inside DUMB |
|---|---|
| Host | `127.0.0.1` |
| Port | Assigned SABnzbd port; initially `8085` |
| Use SSL | No for the internal HTTP listener |
| URL Base | `/sabnzbd` |
| API Key | SABnzbd's own API key from **Config → General** |
| Category | The dedicated category you created in SABnzbd |

Test and save the connection. Keep the key private; do not reuse an InfiniDysk, AltMount, or Decypharr key. Configure completed-download handling and a normal local library root in that Arr, then verify a deliberately small, authorized download completes, imports, and plays from local storage.

Do not add SABnzbd indiscriminately to your streaming Arr instances. If you want separate local and streaming libraries, use separate Arr instances or an explicitly reviewed client/tag policy, independent local roots, and distinct media-server libraries. A second downloader alone does not create selective retention or guarantee which client an Arr chooses.

## Temporary download limit

DUMB leaves download speeds alone by default. If downloads compete with
other services for storage, you can opt into a temporary cap during
[sustained resource pressure](../../features/auto-restart.md#when-a-restart-is-deferred).
This does not identify the cause of a slowdown or limit repair and extraction.

With auto-restart and pressure monitoring enabled, set
`dumb.auto_restart.pressure.sabnzbd_limit_kib` in
[DUMB configuration](../../features/configuration.md) to a positive number
of KiB/s. For example, `10240` caps downloads at 10 MiB/s. Check the actual
limit in SABnzbd. A different positive setting takes effect on the next
incident. Set it to `0` to disable the cap.

DUMB uses the managed local SABnzbd API. It does not raise a lower limit,
pause or resume the queue, or manage remote downloaders. When pressure
clears or the cap is disabled, DUMB restores the previous rate only if the
same process still has the limit DUMB applied. A different limit set in
SABnzbd takes precedence. Avoid changing the limit at the same instant as
DUMB: the native API cannot make that check and write one atomic operation.

DUMB keeps a private record of the original limit to check after a controller
restart. If the limit looks wrong, check that the local API is reachable and
that DUMB can read the managed API key. DUMB retries when the API is available.
Never share the key in logs or support requests.

## Updates and troubleshooting

DUMB controls application installation and updates; keep your selected version and auto-update policy deliberate. Native configuration and operator-selected download files must survive an application update. Stop active downloads before an intentional service interruption, and verify queue/history and folder settings after the update.

A runtime rollback does not undo changes a newer SABnzbd may have made to native configuration, queue, or history formats. Retain a matching pre-update native-data backup before upgrading if you need a complete rollback path.

- **UI unavailable:** check the DUMB-assigned port, service logs, and the complete `/sabnzbd/` path.
- **Hostname rejected or login loops:** review SABnzbd's own host whitelist, access settings, credentials, and proxy configuration. Do not turn off authentication to troubleshoot an embedded view.
- **Repair/extraction unavailable:** check the service logs for missing native helpers and update the DUMB image or maintained native installation. A running Python process does not prove repair/extraction readiness.
- **Import cannot see files:** compare completed-folder paths, filesystem permissions, categories, local root folders, and any external Arr path mapping.
- **Readiness is healthy:** this confirms local application responsiveness, not NNTP credentials, remote downloads, import, or playback.

## Related pages

- [Optional services](index.md)
- [Service ports](../../reference/ports.md)
- [Docker deployment](../../deployment/docker.md)
- [Multi-instance configuration](../../reference/instances.md)
- [Auto-update](../../features/auto-update.md)
