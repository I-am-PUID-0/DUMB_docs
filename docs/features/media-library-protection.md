---
title: Media Library Protection
description: Protect Plex, Jellyfin, and Emby libraries from destructive scans when rclone, InfiniDysk, Decypharr, Zurg, AltMount, or Clyde is stopped, updated, or unavailable.
icon: lucide/shield-check
---

# Media Library Protection

Media Library Protection reduces the chance that Plex, Jellyfin, or Emby interprets a temporary storage outage as deleted media. It is **enabled by default** and can be disabled globally or per media server.

The feature covers DUMB-managed storage dependencies such as rclone, InfiniDysk, Decypharr, Zurg, AltMount, and Clyde. DUMB maps each operation to affected media servers through configured mount paths; when it cannot safely narrow the relationship, it protects every enabled media server.

!!! important "Protection is not a backup"

    This feature reduces outage risk but cannot reverse an application database change that already occurred. Keep media-server database/config backups, and avoid exposing the media server directly to mount paths that can disappear without warning.

<!-- dev:start -->
New policies created by arrangement setup stay disabled until you review their mount scope and enable them deliberately. Existing policies retain their settings.

## InfiniDysk 2 database conversion

Use the [database conversion panel](infinidysk-v2-migration.md#library-protection-deferred-the-switch)
rather than the ordinary service controls. A safe switch to PostgreSQL defers
when a protected server is busy, DUMB cannot check its activity, or a required
stop fails. Only a backend and dashboard that both support interruption
review can offer a separate confirmation to stop the listed servers.
**Keep server running** is not a conversion option.
<!-- dev:end -->

## Planned stop, restart, or update

The ordinary safe-maintenance path waits for known idle activity and checks recovery afterward:

```mermaid
flowchart TD
    accTitle: Protect a library during planned storage maintenance
    accDescr: Defer when activity is active or unknown; otherwise use protection, wait for stable storage and verify restored library access.
    Review["Review playback and scan activity"] --> Idle{"Known idle or stopped?"}
    Idle -->|No or unknown| Defer["Defer the operation"]
    Idle -->|Yes| Protect["Protect & continue"]
    Protect --> Work["DUMB guards scans and performs storage maintenance"]
    Work --> Healthy{"Storage and mounts stable?"}
    Healthy -->|No| Recovery["Read protection status and recovery guidance"]
    Healthy -->|Yes| Restore["Restore only settings and processes DUMB changed"]
    Restore --> Test["Check the library and sample playback"]
```

Before DUMB changes a storage dependency it:

1. checks active playback and library-scan activity;
2. temporarily disables automatic scan triggers and cancels a running scan where the API supports it;
3. stops an idle media server for the safest maintenance path;
4. performs the storage operation;
5. waits for the dependency and mounts to remain healthy for the configured stabilization period; and
6. restores only the scan settings and media-server processes DUMB changed.

Scheduled updates use this safe policy automatically. If playback is active or activity cannot be determined, the update is deferred.

For a manual storage stop, restart or update, the dashboard offers these choices when downstream protection applies:

| Choice | Behavior |
|---|---|
| **Protect & continue** | Guard scans, stop an idle media server, perform the operation, then recover automatically. Available only when activity is known idle/stopped. |
| **Keep server running** | Guard scans but leave the media server running. Existing playback may still fail if it needs data no longer available from the mount. |
| **Stop now & continue** | Stop the media server immediately and continue. This explicitly interrupts active streams. |
| **Defer operation** | Make no lifecycle change. Recommended while playback is active or activity is unknown. |

## Unexpected crash or outage

When a managed storage dependency exits unexpectedly, DUMB guards downstream scans as quickly as possible. Active streams are preserved. If **Stop after users become idle during an outage** is enabled, DUMB stops that media server only after its sessions naturally finish.

After the dependency restarts and remains healthy, the recovery journal restores scan settings and restarts only media servers that DUMB stopped. The journal is stored at `/config/media-protection/state.json` with mode `0600`, so a DUMB restart does not discard an active recovery state.

## Media-server setup

1. Open the Plex, Jellyfin, or Emby service page and select **Tools → Library Protection**.
2. Review the policy for that exact server and its affected storage. For Jellyfin/Emby, enter the API key described below if setup is required.
3. Select **Save protection** and wait for **Saved**.
4. Reopen the panel and check its current protection/activity status. Resolve **Setup required** before relying on unattended maintenance.

<!-- docs:visual scenario=library-protection type=image -->

### Plex

DUMB uses the Plex token it already manages for Plex integration. No second key is required.

The panel also exposes live Plex library preferences:

| Plex setting | Recommended | Why |
|---|---:|---|
| **Empty trash automatically after every scan** | Off | Highest-risk option: an outage-triggered scan can turn unavailable items into permanent removals. |
| **Scan my library automatically** | Off for remote/virtual mounts | Reconnect and filesystem events can be misleading. |
| **Run a partial scan when changes are detected** | On if automatic detection remains enabled | Limits the scan scope. |
| **Update libraries periodically** | Off unless supervised | A scheduled scan can overlap an unattended outage. |
| **Scan interval** | Deployment-specific | Used only when periodic updates remain enabled. |

Select **Save Plex settings** after changing these controls, then check the saved values. These controls write directly to Plex. The outage guard snapshots the current values and restores them after recovery; it does not permanently replace the choices saved in the panel.

### Jellyfin and Emby

If the application account and key are not configured, finish the media server's native first-run setup, create a dedicated API key, and paste it into **Library Protection**. Do not assume that a running process means this API authorization is ready.

The key is needed to inspect current sessions, identify and stop a running library scan, temporarily remove scheduled scan triggers, and disable/restore real-time monitoring for each virtual library.

The key is stored in `dumb.media_protection.services`, redacted from DUMB config/API responses and logs, and never sent to the browser after saving. Without a key, DUMB reports **Setup required**, treats activity as unknown, and defers safe unattended maintenance. An operator can still choose an explicit manual override.

<!-- dev:start -->
### Silo Server

Supported backends also advertise Silo in Library Protection. Use a dedicated **native Silo application API key**, separate from Jellyfin or Audiobookshelf compatibility credentials. In Silo, disable `scanner.empty_trash_after_scan`, restart so that the scanner actually uses it, and keep autoscan disabled. A saved setting with a pending restart or active autoscan does not satisfy the native guard.

DUMB inspects native playback and scan activity, preserves active playback during an outage, and can stop an idle Silo. If safe online protection cannot be established, it retains an actionable guard error rather than claiming scans are protected. Review and resolve that error before unattended maintenance. See [Silo Server setup and protection](../services/core/silo.md#protect-libraries-during-storage-outages).
<!-- dev:end -->

<details class="geek-details" markdown="1">
<summary>Technical alternative: media-protection configuration and mount mapping</summary>

## Configuration

```json
{
  "dumb": {
    "media_protection": {
      "enabled": true,
      "recovery_stabilization_seconds": 30,
      "recovery_timeout_seconds": 180,
      "monitor_interval_seconds": 5,
      "services": [
        {
          "process_name": "Jellyfin Media Server",
          "enabled": true,
          "api_key": "REDACTED",
          "stop_when_idle_on_outage": true,
          "protected_mounts": ["/mnt/debrid"]
        }
      ]
    }
  }
}
```

`protected_mounts` is optional. Leave it empty to use DUMB's dependency and `wait_for_mounts` mapping. Use explicit roots when one media server consumes only a subset of several independent mounts.
</details>

## Recovery and troubleshooting

- **Operation keeps deferring:** check each server's activity and API access. Wait for active work to finish or resolve the reported setup or stop error. Use an override only if the operation offers it and you accept the impact.
- **Unused storage services:** disabled services do not open new protection incidents. DUMB automatically retires completed-operation recovery records for disabled or removed targets only when no scan snapshot, server stop, guard error, or interrupted operation is recorded. Records with possible side effects remain available for recovery.
- **Protection was disabled:** this prevents new guards and later idle-stop actions; it does not discard existing scan snapshots or restart servers while storage is unavailable.
- **Protection remains active:** verify the storage process, application health probe, mount state, and directory access. Recovery begins only after all checks remain healthy for the stabilization period.
- **Media server was not restarted:** DUMB restarts only a server it stopped. A server that was already stopped remains stopped.
- **Settings were not restored:** review the active incident and DUMB logs. API authentication or a changed/deleted library can prevent restoration and produces a critical recovery notification.
- **A stream failed under Keep server running:** scan protection does not cache media bytes. Playback still depends on the mount/provider being able to serve uncached ranges.

Because an unexpected process crash and mount disappearance can be nearly simultaneous, outage guarding is best-effort. Planned maintenance provides the strongest guarantee because DUMB applies the guard before stopping the dependency.
