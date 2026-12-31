---
title: Dashboard
description: Read DUMB service status, start or stop an app, check update notices, and find logs and configuration from the dashboard.
icon: lucide/home
---

# Dashboard

The dashboard shows configured services, their health, and start/stop/restart controls. Select a card to open its logs, configuration, and application interface.

---

## Overview

<!-- docs:visual scenario=dashboard type=image -->

<!-- dev:start -->
If the service list fails to load, select **Retry**. A failed refresh keeps the last known list visible. **No services are enabled** means the list loaded successfully but had no enabled entries.

The dashboard connects after sign-in. Missing or stale samples are checked through the API in batches of up to four requests. **Live** means a recent WebSocket snapshot arrived; **API fallback** means individual checks are supplying status. A service with no fresh observation for over 20 seconds becomes unknown, not stopped. Maintenance can pause updates.

**Stack health** counts running, stopped and unknown services. Degraded and unhealthy counts describe running services only. Select **Expand cards** for wider cards with version, auto-restart policy and available restart counts, ports and health details. **Compact cards** fits more services on screen while keeping health and controls visible. Select **Split view** directly in the dashboard toolbar to open two services side by side. Use **Find service** in the independently scrolling Services section to filter the list. Select **Ctrl K** or press **Ctrl+K** (**Cmd+K** on Mac) for the command palette, even when the sidebar is collapsed. Use the arrow keys and Enter to open a result.

### Live service map

Choose **Open live map** on the dashboard or **Live service map** in the sidebar. Expand **Diagnostics** for request and cache counts. Use **Filter the map** to find an instance, or select **Show disabled** to include inactive configurations. The map starts with enabled services and excludes disabled services from attention counts. Select a service to inspect its status and connections, then choose **Open service controls** to manage it.

- **Live topology** (**Family map** on small screens) groups services by function and draws the selected service’s connections. Turn on **All paths** to see connections between other services too. An arrow points from the provider to the service that uses it. A dashed link is optional or documented, not a required startup dependency.
- **Dependency paths** focuses on the selected service. Use **Links** to include optional connections or show required ones only.
- **List** (**Service list** on small screens) lets you select services without navigating the diagram.

Status updates and relationship checks are separate. After changing configuration, use **Refresh links**. If a refresh fails, the last successful relationships may remain visible; check the timestamp before relying on them.

<!-- docs:visual scenario=live-service-map type=video -->

### Minimal mode

Turn on **Minimal mode** under **Settings → Display → Appearance** to reduce motion and background work in this browser. The dashboard switches to a service list. On the map, **Paused** means automatic relationship requests are paused, not that the services are stopped. You can still search the list, inspect status and open service controls. Choose **Load real links** to fetch connections on demand, or turn off Minimal mode to return to the normal map views.

Use [Settings → Dashboard](settings.md#dashboard) to hide stack health or the service map independently, choose a card layout, and set the default map view. These preferences are saved in this browser.

Hidden tabs pause the service status feed, update inventory checks and Rclone optimizer polling. When you return, the dashboard reconnects and checks for stale status. This only changes monitoring in the browser, not the services themselves.
<!-- dev:end -->

The dashboard displays service cards for each configured service, showing:

- Service name and status
- Health indicator
- Auto-restart badge
- Quick action and available-update buttons

---

<!-- dev:start -->
## Setup checklist

Compatible backends retain the latest or remembered setup run, automatic/manual tasks and independent connection results. Correct inputs, retry an action or recheck connections without repeating successful installations. Leaving onboarding does not complete missing tasks. See [Setup checklist and automation](../features/setup-checklist.md).

<!-- dev:end -->

## Service cards

Each service is represented by a card with the following elements:

### Status indicator

| Color | Status |
|-------|--------|
| :material-circle:{style="color: #4caf50"} Green | Running and healthy |
| :material-circle:{style="color: #ff9800"} Amber | Running but degraded |
| :material-circle:{style="color: #29b6f6"} Blue | Application is starting or migrating |
| :material-circle:{style="color: #e91e63"} Rose | Running but application health is unhealthy |
| :material-circle:{style="color: #f44336"} Red | Stopped |
| :material-circle:{style="color: #9e9e9e"} Gray | Unknown status |

### Health badge

When a service has health checks enabled, you'll see:

- **Healthy** - Service is responding correctly
- **Degraded** - Application is reachable but reports a warning
- **Starting** - Application is initializing or migrating
- **Unhealthy** - Application failed a restart-relevant health check

Hover the indicator or health badge to see the probe, reason, and component
states supplied by the backend. The sidebar's **Unhealthy** filter includes
only restart-relevant unhealthy states, not degraded or starting services.

### Auto-restart badge

If auto-restart is enabled for a service:

- Shows restart count (e.g., "Restarts: 2")
- Indicates the auto-restart feature is active

<!-- dev:start -->
A recovery badge such as **Restart deferred** describes what DUMB is doing,
not whether the application is usable. Open the service to see the reason,
next check, deadline and available pressure readings. See
[When a restart is deferred](../features/auto-restart.md#when-a-restart-is-deferred).
Older controllers do not supply these details.
<!-- dev:end -->

### Expanded card policies

<!-- dev:start -->
Choose **Expand cards** in the stack health header to compare versions and policies without opening each service. Choose **Compact cards** to switch back.

<!-- docs:visual scenario=dashboard-expanded type=video -->
<!-- dev:end -->

**Auto-update** shows Off, Notify only, or Install, the configured interval and the next scheduled check in browser-local time when available. **Media protection** on a media server shows its policy, not whether anyone is playing media. On a storage provider, **Last check** summarizes the most recent update protection review. Use **Updates → Review protection** for a fresh check. Expanding cards does not query individual media servers.

### Resource badges (Geek Mode)

With [Geek Mode](settings.md#geek-mode) enabled, each service card shows live resource badges:

- **CPU%** - Color-coded by usage (green < 50%, amber < 80%, red >= 80%)
- **Memory RSS** - Current resident memory usage
- **Threads** - Process thread count on expanded cards, alongside CPU to one decimal place when reported
- **DB Healthy/Moderate/High/Critical + score** - Current Database Health pressure for services explicitly opted into monitoring, color-coded by severity; hover for provider, mode, score, and recommendation

Metrics are polled every 5 seconds while Geek Mode is active and stop automatically when disabled. Database Health badges are omitted for unsupported services and services whose Database Health monitoring is disabled. Geek Mode never enables collection automatically.

---

## Quick actions

Each service card provides action buttons:

| Button | Action | Description |
|--------|--------|-------------|
| :material-play: | Start | Start a stopped service |
| :material-stop: | Stop | Stop a running service |
| :material-restart: | Restart | Restart a running service |
| :material-download: | Update | Install the version already reported as available |
| :material-open-in-new: | Open in New Tab | Open an eligible application's local interface in a separate browser tab |

The per-service Update button appears only after DUMB has recorded an ordinary
available update. It restarts that service as part of the install. Saved release,
branch, commit, and pinned-version choices are never overridden by this shortcut.

On supporting dashboard builds, **Open in New Tab** is a local-access shortcut.
It appears when you open the dashboard through a local/LAN address, service UIs
are enabled in Settings, and DUMB confirms a matching enabled application UI.
The button is omitted for remote access, unsupported services, older or
unconfirmed backends, and while UI-link information is loading or unavailable.

The shortcut opens the same local address as the service page's **Open in New
Tab** action. It does not open the embedded tab or start, stop or restart the
application; its own sign-in still applies. Configured public/SSO portal links
remain on the service page rather than becoming card shortcuts. Selecting the
rest of the card still opens its DUMB service page.

!!! tip "Tooltips"

    Hover over action buttons to see what each will do.

## Check and update multiple services

Choose **Updates** on the dashboard or under **Workspace** in the sidebar to open the same dialog. Scroll inside it to review services. Press **Esc** or use the close button to return to the dashboard. Closing the dialog does not cancel a running update. Saved source choices still need an individual review.

<!-- dev:start -->
![Dashboard Updates dialog with service rows and update controls](../assets/images/instance-setup/updates.png)
<!-- dev:end -->

<!-- release:start -->
```mermaid
flowchart TD
    accTitle: Review and install selected dashboard updates
    accDescr: Check enabled services, review pinned source choices individually and confirm only the available updates you intend to install.
    Open["Open dashboard Updates"] --> Check["Check all"]
    Check --> Rows["Review versions and each service result"]
    Rows --> Source{"Row says Review source?"}
    Source -->|Yes| Individual["Open that service's Updates panel"]
    Source -->|No| Available{"Update available?"}
    Available -->|No| Keep["Keep the current service version"]
    Available -->|Yes| Select["Select the intended available updates"]
    Select --> Confirm["Install selected and confirm restarts"]
    Confirm --> Verify["Review results, health and logs"]
```
<!-- release:end -->
<!-- dev:start -->
```mermaid
flowchart TD
    accTitle: Review each dashboard update target
    accDescr: Review saved sources and major upgrades individually. The same service can also offer a compatible update. Only selectable compatible updates go into Install selected.
    Check["Check all"] --> Row["Review each target on the service row"]
    Row -->|Review source| Source["Inspect the saved source on the service page"]
    Row -->|Major update available| Major["Choose Review service for the major upgrade"]
    Row --> Bulk{"Is a compatible update selectable?"}
    Bulk -->|No| Skip["Skip this service in bulk"]
    Bulk -->|Yes| Select["Select only the compatible update"]
    Select --> Confirm["Install selected and confirm restarts"]
    Confirm --> Verify["Review results, health and logs"]
```
<!-- dev:end -->

Use **Updates** in the dashboard header to review every enabled service that
supports DUMB-managed updates.

The button shows a pending count when cached checks report available updates.
This includes checks run manually and services configured with scheduled
**Show on dashboard** (`auto_update_mode: check_only`). The dashboard refreshes
the inventory periodically while open, so a completed background check can
light the badge without reloading the page.

1. Select **Check all** to check the services sequentially.
2. Review current and available versions plus any updater message.
3. Select some updates, or use **Select available**.
4. Select **Install selected** and confirm the restart warning.

Checks and installs run one service at a time. The panel shows the active service
and retains a result on each row. You can close the panel without cancelling the
operation: the dashboard shows a background-progress banner, and reopening
**Updates** reattaches to the same progress and row states.

After an install finishes, newer DUMB backends show two measurements on the
service row:

- **Install** is the complete update operation, including download/cache
  restore, build, activation, readiness checks, stabilization, and rollback when
  required.
- **Downtime** starts immediately before DUMB stops the old managed process and
  ends when the replacement first passes its application-readiness probe. The
  stabilization window after that first ready response remains part of Install,
  not Downtime. If no running process was stopped, the row says downtime was not
  observed. A failed update that never regains verified readiness reports a
  minimum measured downtime and says readiness was not confirmed.

These values use DUMB's monotonic server clock and bounded readiness polling, so
they measure the managed service interruption rather than browser request time.
The display is gated by the `update_timing_metrics` backend capability; older
backends continue to show normal update results without the timing row.

Only eligible updates can be bulk-selected. A row marked **Review source**
has a saved release, branch, commit, or version choice;
open that service page to decide whether to install its configured target or use
the explicit **Override + latest** action. The bulk workflow never overrides it.

<!-- dev:start -->
**Major update available** counts once for that service, even when a compatible
update is available too. **Select available** and **Install selected** never
include the major upgrade. If the same row also shows a compatible update,
its checkbox selects only that update. Choose **Review service** to
[review the major update](../features/auto-update.md#review-a-major-update)
on the service page.
<!-- dev:end -->

<!-- dev:start -->
### Review protection before a dashboard update

In **Dashboard → Updates**, a supported row's **Review protection** shows
downstream media-server activity and its active incident count. This is a
read-only review; opening it does not install an update or approve an interruption.

After **Install selected**, protected rows show the existing **Media library
protection** dialog before their install begins:

- **Protect & install update** is available only when activity is known to be
  safe. DUMB protects scanning and restores the affected server after storage is ready.
- **Keep server running** leaves the media server running while protecting scans.
  Playback can still fail if it needs storage interrupted by the update.
- **Stop now & install update** permits stopping the affected server immediately,
  including interruption of active playback.
- **Cancel** or **Defer operation** leaves this update pending and continues to
  the next selected service.

Each choice covers only that row and that attempt, not the rest of the queue.
Busy or unknown activity does not offer the safe choice. A failed protection
check does not authorize installation, and a later backend hold is not reported
as a completed update. Review each row's pending, held, progress or error result.
If authentication, the saved source, or the available target changes, review the
new state rather than reusing an earlier confirmation.

See [Media Library Protection](../features/media-library-protection.md) for
the protection and playback tradeoffs. After any completed install, verify the
application's health and an ordinary task; the dialog alone is not that proof.
<!-- dev:end -->

Checking never restarts a service. Installing does. DUMB Frontend and DUMB API
updates are ordered last so the loaded dashboard can report as much progress as
possible.

For a DUMB Frontend update, the backend downloads, builds, and validates an
adjacent replacement while the current dashboard continues serving requests.
It stops the old frontend only for the final atomic swap, restart, and readiness
check. The loaded dashboard treats that brief proxy disconnect as expected,
reconnects to the backend's retained update status, and reloads itself after the
replacement is ready. A failed candidate build leaves the current frontend
running; a failed activation restores the previous runtime. DUMB API updates can
still interrupt the final inventory refresh because the API is the update control
plane itself. After a bulk update, verify service health and logs before
continuing normal operation.

---

## Service detail navigation

Click anywhere on a service card (except the action buttons) to open its service page. For a full breakdown
of service-page controls (config editors, logs, auto-restart overrides, and embedded UIs), see
[Service pages](service-pages.md).

---

## Real-time updates

The dashboard automatically receives updates via WebSocket:

- Status changes arrive over the live connection
- Health results update as backend checks complete
- Reconnect after a lost connection to obtain current state

The connection status is shown in the header area. If disconnected, the frontend will automatically attempt to reconnect.

---

## Toolbar and log viewer

Expand **Sidebar tools** at the top to manage filters and saved views. Collapse **Workspace**, **Services** or **Realtime Logs** independently to make room for the other sections. The service list scrolls separately, even when disabled services are included.

On narrow screens, **Realtime Logs** shows each event with the timestamp and level above the service and wrapped message. Tap **Filters** to search, limit the number of events or select a service and level. Closing the filters keeps your choices active. Use **Pause** to read without incoming events moving the view, then **Resume** to follow new events.

<!-- dev:start -->
![Realtime Logs on a narrow screen with Resume, Filters and Download controls](../assets/images/instance-setup/mobile.png)
<!-- dev:end -->

The [service-page screenshot](service-pages.md#status-and-controls) shows the configuration, log and tool controls for one application.

From here you can:

- Show disabled services
- Jump to a service’s logs or config
- Open a selected service's DUMB Config or Service Config editor

### Real-time logs

For one application's log filters and refresh controls, follow the [service-logs demonstration](service-pages.md#logs).

The log viewer supports:

- Filtering by text or log level
- Selecting process names
- Pausing/resuming the stream
- Downloading log snapshots (`DMB_logs.txt`)

---

## Filtering and organization

Enabled services are displayed in a grid layout, organized by:

- **DUMB services first** - The API/frontend lead the default list
- **Alphabetical order** - Other services follow by name until you save a custom order

<!-- docs:visual scenario=disabled-services type=image -->

---

## Tile reordering

You can reorder dashboard service tiles with drag-and-drop.

- Drag a tile (or use the drag handle) to move it
- Other tiles shift in real time while you drag
- The same order is applied to the Services list in the sidebar

The order is saved for the dashboard and sidebar.

<details class="geek-details" markdown="1">
<summary>Technical details: stored service order</summary>

The order is persisted in `dumb_config.json` under `dumb.ui.sidebar.service_order`.
</details>



### Mobile and touch behavior

On mobile, touch reordering is protected by a lock toggle to prevent accidental tile moves while scrolling:

- **Reorder Off** (default): touch scrolling only, no tile movement
- **Reorder On**: drag-handle touch reordering is enabled

---

## System alerts

When system resources are critically high, alerts appear at the top of the dashboard:

| Alert | Trigger |
|-------|---------|
| CPU Warning | CPU usage exceeds threshold (default 85%) |
| Memory Warning | Memory usage exceeds threshold (default 85%) |
| Disk Warning | Disk usage exceeds threshold (default 90%) |

Set browser-local alert thresholds on the [Metrics page](metrics.md#alert-thresholds). Outbound notifications have separate persistent settings.

---

## Sidebar navigation

<!-- release:start -->
The sidebar provides quick access to:

- **Home** - Return to dashboard
- **Settings** - Configuration and preferences
- **Metrics** - System monitoring
- **Onboarding** - Re-run setup wizard
<!-- release:end -->
<!-- dev:start -->
- **Workspace** opens the dashboard, live service map, updates and Stack AI Assist.
- **Services** opens individual service pages. Use **Sidebar tools** to include disabled services.
- **Realtime Logs** opens the log viewer.

Use the dashboard header to open [Metrics](metrics.md) or [Settings](settings.md). To run onboarding again, open **Settings → Services & setup**.
<!-- dev:end -->

The Services section follows the same persisted `service_order` used by dashboard tiles.

---

## Related pages

- [Service Management](../services/dumb/dumb-frontend.md) - Detailed service controls
- [Metrics](metrics.md) - System resource monitoring
- [Settings](settings.md) - Dashboard preferences
