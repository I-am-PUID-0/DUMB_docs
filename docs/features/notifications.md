---
title: Notifications
description: Send DUMB health and operational alerts through Apprise or JSON webhooks with routing, severity filters, retries, cooldowns, and recovery events.
icon: lucide/bell-ring
---

# Notifications

Notifications send health and operation events from the backend, including when no browser is open. Delivery is disabled by default. Browser-local Metrics banners have separate settings.

## What it provides

| Need | Control |
| --- | --- |
| Send to a provider | Apprise URL or generic JSON webhook destination |
| Choose which events arrive | Minimum severity, event selection, and exact service filters |
| Reduce repeated messages | Cooldown and recovery options |
| Inspect a failed delivery | Delivery history and retry status |

Use **Settings → Notifications** to configure destinations, send a test or manual message, and review history.

<!-- docs:visual scenario=settings-notifications type=image -->

## Configure a destination

A successful destination test is followed by a separate check of normal event delivery:

```mermaid
flowchart TD
    accTitle: Test a destination and verify event routing
    accDescr: The destination test bypasses normal filters. Enable delivery and check a real event to verify severity, event and service routing.
    Configure["Add the destination and routing choices"] --> Test["Save and test"]
    Test --> Delivered{"Test delivered?"}
    Delivered -->|No| History["Review the delivery error"]
    History --> Configure
    Delivered -->|Yes| Enable["Enable destination and outbound notifications"]
    Enable --> Event["Wait for an expected real event"]
    Event --> Received{"Message received?"}
    Received -->|No| Filters["Check minimum severity, events and service filters"]
    Filters --> Enable
    Received -->|Yes| Done["Confirm normal delivery in history"]
```

1. Open **Settings → Notifications**.
2. Select **Add destination**.
3. Give the destination a recognizable name.
4. Choose **Apprise URL** or **Generic JSON webhook**.
5. Enter the destination URL.
6. Select the minimum severity, cooldown, event types, and optional service filters.
7. Select **Save & test**.
8. Enable the destination and outbound notifications after the test succeeds; save any remaining settings.
9. Review **Delivery history** after an expected real event. A successful test checks the destination, while normal delivery also depends on the selected event, severity, and service filters.

An empty event list matches every event. Leaving every service unchecked also matches all events. Selected services use exact process names from the currently enabled catalog.

Disabled templates are not offered, and removed/disabled names do not remain hidden filters. If service discovery is unavailable, refresh Settings before saving or testing.

!!! important "Minimum severity is evaluated first"

    The default minimum is **Warning**. It excludes `Info` and `Success` events even when those events are selected—or when the empty event list matches everything. Set the minimum to **Success** to include successful Auto-restarts, successful updates, and successful symlink jobs. Set it to **Info** to also include update-available notices.

**Save & test** saves the destination and then bypasses the global switch, destination switch, severity/event/service filters, and cooldown for that one test. This is why a disabled destination can still be tested safely before normal delivery is enabled.

!!! warning "Destination URLs are credentials"

    Apprise URLs and webhook URLs commonly contain tokens, passwords, or unguessable paths. Do not post them in logs, screenshots, issues, or chat. DUMB stores them in its protected configuration and returns only `configured` state to the notification settings UI.

## Apprise destinations

DUMB uses the embedded Apprise Python library. It normally connects directly from the DUMB container to the provider named in the notification URL. Messages are not relayed through appriseit.com, and you do not need an Apprise account, hosted relay, separate Apprise API container, or sidecar.

!!! note "The optional Apprise API is different"

    An `apprise://` or `apprises://` notification URL explicitly targets an Apprise API server. DUMB uses that server only when you intentionally configure one of those URLs. Provider URLs such as `discord://`, `ntfy://`, `tgram://`, and `mailto://` are handled locally by the embedded library and sent directly to that provider.

Examples of URL families include:

- `discord://...`
- `ntfy://...`
- `tgram://...`
- `mailto://...`
- `gotify://...`
- `slack://...`

Use the official [Apprise URL Builder](https://appriseit.com/url-builder/) or [notification service documentation](https://appriseit.com/services/) to construct the URL for a provider. DUMB never displays a saved URL after it has been stored. Leave the field blank to preserve the existing secret or enter a new URL to replace it.

Apprise's provider cache is kept in `/config/notifications/apprise`.

<details class="geek-details" markdown="1">
<summary>Technical details: generic webhook payload and headers</summary>

## Generic webhook payload

Generic webhooks receive an HTTP `POST` with JSON shaped like:

```json
{
  "source": "DUMB",
  "event_id": "generated-event-id",
  "event_type": "service.auto_restart.failed",
  "severity": "critical",
  "title": "Auto-restart failed for Sonarr",
  "body": "Redacted failure summary",
  "service_name": "Sonarr",
  "timestamp": 1784300000.0
}
```

Optional request headers can be entered as a JSON object. Leave the headers field blank after saving to preserve existing secret headers.

TLS certificate verification is enabled by default. Disable it only for a deliberately trusted private endpoint using a self-signed certificate.

</details>

## Event sources

<!-- dev:start -->
### Security findings

[Security monitoring](security.md) can send `security.finding` events when a finding meets the monitoring threshold. Medium and high findings use **Warning** delivery severity; critical findings use **Critical**. Check both the Security threshold and the destination filters. These are installation-wide summaries without a service name: leave service filters empty on the receiving destination.
<!-- dev:end -->

### Service and startup events

| Event | Severity | Trigger and prerequisites |
|-------|----------|---------------------------|
| DUMB startup ready | Success | Every enabled service passes readiness for the configured stabilization window |
| Degraded DUMB startup | Critical | The startup readiness deadline expires with one or more services unavailable while the API and frontend remain available |
| Service preinstall failure | Critical | Supported for direct lifecycle events, but transient automatic startup events are consolidated during container startup |
| Service start failure | Critical | Setup fails, the process exits during startup, or DUMB otherwise cannot start it |
| Service unhealthy | Critical | Requires [Auto-restart](auto-restart.md) health monitoring for the exact service; emitted after the configured consecutive unhealthy-check threshold |
| Unexpected service stop | Critical | A managed process exits unexpectedly; emitted before any eligible restart is scheduled |
| Automatic restart attempt | Warning | Requires Auto-restart for the service; emitted immediately before the restart attempt |
| Automatic restart succeeded | Success | Requires Auto-restart for the service; this is a separate event and is not controlled by **Recovery messages** |
| Automatic restart failed | Critical | Requires Auto-restart for the service; DUMB could not restart the process |
| Automatic restart suppressed | Critical | Requires Auto-restart for the service; its restart limit was reached |

<!-- dev:start -->
On supporting builds, [a deferred restart](auto-restart.md#when-a-restart-is-deferred)
also uses **Automatic restart suppressed**: a warning when DUMB waits and a
critical event if a process remains blocked in I/O past its deadline. A service
that recovers while waiting can send a **Recovery** message without an
**Automatic restart succeeded** event. Check the reason before treating a
suppressed restart as a retry-limit failure.
<!-- dev:end -->

!!! note "What counts as down"

    Notifications do not poll the dashboard's displayed `Stopped` state as a generic down alarm. A deliberately disabled service or a service intentionally stopped by an operator is not a generic service-down event. During container startup, transient lifecycle events are suppressed and represented by the final ready/degraded result. After startup, unexpected process exits notify immediately. Health-based unhealthy and restart events require Auto-restart to be enabled globally and for the exact service.

### Update events

- Update available when a service first enters the available state or the available version changes; unchanged scheduled checks do not resend it
- Update succeeded
- Update failed

### Symlink operations

- Repair, backup, or restore job succeeded
- Repair, backup, or restore job failed

### Rclone optimizer

- InfiniDysk rclone optimization completed (Success): the report and recommendation are ready; settings were not applied automatically
- InfiniDysk rclone optimization failed (Warning): the background test stopped safely and the production rclone command remains unchanged

See [Rclone Streaming Optimizer](rclone-optimizer.md).

### Media Library Protection

- Protection activated for planned maintenance (Warning)
- Unexpected storage outage protection activated (Critical)
- Protected media servers and scan settings recovered (Success)
- Recovery failed or exceeded its configured delay (Critical)

See [Media Library Protection](media-library-protection.md).

### Persistent conditions

- CPU pressure
- Memory pressure
- Disk-capacity pressure
- Inode pressure
- Database pressure
- Database-health probe failure
- Recovery after the condition clears

Persistent conditions must remain active for `duration_sec` before DUMB sends them. This prevents a short spike from producing a notification.

Database events require Database Health collection to be enabled for the relevant service. Notification monitoring does not silently enable Database Health.

<details class="geek-details" markdown="1">
<summary>Technical details: startup baselining and notification admission</summary>

### Startup baselining

Automatic service, resource, database, and recovery events are paused while
DUMB is `initializing`, `preinstalling`, `starting_services`, or `stabilizing`.
Manual destination tests remain available. When startup becomes `ready` or
`degraded`, DUMB records current conditions as a new baseline and starts their
normal duration timers. It does not send a recovery for a startup-only failure
that was never alerted.

See [Startup lifecycle](startup-lifecycle.md).
</details>

## Severity and routing

Severities are ordered as:

1. `info`
2. `success`
3. `warning`
4. `critical`

A destination receives events at or above its selected minimum. Recovery messages are controlled separately by **Recovery messages**, so a success recovery can still follow a warning or critical condition.

The routing order is:

1. Destination enabled state
2. Minimum severity
3. Event selection
4. Exact service-name filter
5. Recovery preference and cooldown

`Automatic restart succeeded`, `Update succeeded`, `Symlink job succeeded`, and `Rclone optimization completed` are normal `Success` events and are filtered by a `Warning` minimum. A `recovery` event, such as a resource or Database Health reading returning to normal, bypasses the minimum-severity check and requires **Recovery messages** to be enabled.

Manual destination tests bypass normal routing plus the global and destination enable switches. This allows configuration testing before outbound notifications are enabled. A normal manual message bypasses the global switch and routing filters but still skips disabled destinations. If a destination is disabled after an automatic event has already been queued, DUMB keeps that record queued without consuming a retry attempt and resumes delivery only after the destination is enabled again.

## Cooldowns, retries, and history

Cooldowns are evaluated independently for each destination, event type, and service. Repeated matching events during the cooldown are recorded as `suppressed` but are not delivered.

Failed delivery uses exponential backoff starting at `retry_base_sec`. A delivery becomes `failed` after `max_attempts`.

Delivery history statuses are:

| Status | Meaning |
|--------|---------|
| `queued` | Waiting for the delivery worker |
| `retrying` | A prior attempt failed and another is scheduled |
| `sent` | Provider confirmed delivery |
| `failed` | Attempt limit was reached |
| `suppressed` | A matching cooldown prevented delivery |

History is stored in `/config/notifications/notifications.sqlite`. Completed records older than `history_retention_days` are removed automatically. Clearing history from the UI does not delete queued or retrying deliveries.

<details class="geek-details" markdown="1">
<summary>Technical details: locked notification storage and background retry</summary>

Notification storage is optional to DUMB startup. If SQLite is temporarily
locked while the container starts, DUMB retries schema initialization and then
starts the API and frontend in a notification-degraded state instead of exiting.
The delivery worker continues retrying the existing database in the background;
DUMB does not delete `notifications.sqlite`, its WAL files, queued deliveries, or
history. Existing delivery attempts are not consumed while storage is
unavailable. A new automatic event cannot be persisted while the queue remains
locked, so DUMB logs the queue failure and allows the originating service or
startup operation to continue.
</details>

## What it cannot guarantee

- A provider accepting a message does not guarantee a phone, email client, or chat application displayed it.
- DUMB cannot recover provider-side messages deleted or rejected after a successful API response.
- Notifications cannot be sent while the container, host, network, DNS, or destination provider is unavailable. Queued/retrying records survive a normal container recreation when `/config` is persistent.
- Resource thresholds are diagnostic signals, not proof that a service is failing.
- Database pressure does not predict the performance improvement from changing database providers.

## Compatibility

Outbound notification controls require the backend `notifications` capability.
The separate [In-app notices](../frontend/settings.md#in-app-notices) controls
manage reminder visibility when their preference API is supported; hiding a
banner does not change outbound routing or delivery. Other Settings functions
continue to work when either feature is unsupported.

## Troubleshooting

### A test fails

1. Open **Delivery history** and inspect the redacted error.
2. Confirm the URL syntax using the provider's Apprise documentation.
3. Confirm the DUMB container can resolve and reach the destination.
4. Verify certificates and system time for HTTPS endpoints.
5. For generic webhooks, confirm the endpoint accepts `POST` JSON.

### Health events do not arrive

1. Confirm outbound notifications are enabled globally.
2. Confirm the destination is enabled.
3. Check minimum severity, event selections, and exact service filters.
4. Check whether the event was recorded as `suppressed` by a cooldown.
5. For database events, confirm Database Health is enabled for that service.
6. For `Service unhealthy` and Auto-restart events, confirm Auto-restart is enabled globally and for the exact service.
7. To receive successful Auto-restart/update/symlink events, set minimum severity to **Success** or **Info**.

### The notification database is locked

When startup reports that notification SQLite storage is locked, DUMB keeps the
control plane available and retries automatically. Notification history, tests,
and manual delivery can temporarily return HTTP `503` until recovery completes.

If the condition does not recover, check that only one DUMB container uses the
same `/config` directory and that `/config/notifications` is on storage with
working SQLite file locking. Do not delete `notifications.sqlite-wal` or
`notifications.sqlite-shm` while any DUMB process is running. Preserve the
database files and logs when requesting support.

## Related pages

- [Settings](../frontend/settings.md)
- [Metrics](metrics.md)
- [Auto-restart](auto-restart.md)
- [Auto-update](auto-update.md)
- [Symlink Operations](symlinks.md)
- [Notifications API](../api/notifications.md)
