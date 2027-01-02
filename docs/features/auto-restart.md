---
title: Auto-restart
description: Configure DUMB service health monitoring, restart thresholds, retry backoff, recovery tracking, and automatic failure notifications.
icon: lucide/refresh-cw
---

# Auto-restart

Auto-restart monitors explicitly selected services and retries a restart after repeated health failures. It is disabled by default. Use it for recoverable application failures; investigate repeated failures rather than raising the retry limit.

<!-- dev:start -->
Supporting builds also provide
[Settings → Service Policies](../frontend/settings.md#service-policies), with all
services and instances in one overview. Select a service, choose **Allow automatic
restart for this service**, and use **Save selected service policies**. The
separate global master switch must also be enabled. Saving global defaults does
not opt in any service or erase its explicit overrides. Saving a policy does not
restart a process; a disabled service's selection applies when it is started.
<!-- dev:end -->

## Enable it for a service

1. Open the service page and select **Tools → Auto-restart**.
2. Turn on **Enable auto-restart** and **Restart on unhealthy checks**.
3. Under **This Service**, turn on **Enable auto-restart for** the selected service.
4. Start with the defaults. For a known slow application, use **Override defaults** to allow a longer **Grace period (sec)** before health failures count.
5. Select **Save to File** and check the saved indicator. **Apply in Memory** is temporary and is lost when DUMB restarts.
6. Check the service's health/restart indicator on the dashboard. If it repeatedly restarts, open **Service Logs** and investigate the underlying error.

An empty service list monitors nothing, even when the global switch is enabled. A deliberate manual stop disables monitoring for that service until it is started again.

<!-- docs:visual scenario=auto-restart type=video -->

<!-- dev:start -->
## When a restart is deferred

A slow application may still be working. For example, if storage is busy, a
service can miss several health checks while opening its database. Restarting it
again would make it repeat that work.

1. Open the affected service from the dashboard. Check the recovery reason, next check and deadline in the service header when available. **Restart deferred** means DUMB is waiting, not that the application passed its health check.
2. If several services slow down together, check the shared storage and host load. The pressure readings show where tasks are waiting, not which application caused it. Avoid restarting the whole stack.
3. If the service recovers, try a normal task such as playback. If the restart remains blocked, check mounts, storage and application logs before trying manual controls. Do not start a second copy of a process stuck waiting for I/O.

On supporting builds, DUMB checks the same running process again after backoff,
before stopping it. A recovered service keeps running without using a restart
attempt. A manual stop or a replacement process cancels the old action. A
confirmed exit does not have to wait for pressure to clear.

An ordinary health check can wait briefly for a shared probe of the same
process and configuration. A forced check before a restart needs new evidence:
it cannot use an already-running probe as its final verdict. If it can start a
new probe, it can return a confirmed result; if a suitable new result is not
available, the check may remain pending. A pending observation is not a new
confirmed failure: it does not advance the unhealthy threshold or prove recovery.
Wait for a current result and check the service's reported reason rather than
initiating another restart. A probe that actually finishes with a restart-relevant
failure remains subject to the configured threshold and existing recovery policy.
Late observations from a retired process do not count against its replacement.

When several services need recovery, DUMB handles automatic restarts one at
a time and prioritizes a waiting dependency over its consumers. An individual
service can still reach its normal retry limit.
<!-- dev:end -->

<details class="geek-details" markdown="1">
<summary>Technical details: monitoring and restart lifecycle</summary>

## How it works

This diagram shows the ordinary retry path. A scheduled retry is not a
guarantee that DUMB will stop the process.

```mermaid
flowchart LR
    Ready[Stack ready/degraded] --> Grace[Wait service grace period]
    Grace --> Check[Check service health]
    Check -->|Consecutive unhealthy threshold| Limit{Within retry limit?}
    Limit -->|Yes| Restart[Wait backoff, restart]
    Restart --> Grace
    Limit -->|No| Hold[Wait for attempts to age out]
    Check -->|Healthy, degraded, or starting| Check
```

DUMB checks the tracked process, configured ports, and an allowlisted read-only application endpoint where available. Monitoring pauses while the stack is starting. After a restart, DUMB records success only when health checks pass.
</details>

## Health states and application probes

| State | Meaning | Restart behavior |
| --- | --- | --- |
| Healthy | Process, ports, and applicable probe passed | Reset consecutive failures |
| Degraded | Reachable, with a warning or an unsupported/protected optional probe | Keep running; show the reason |
| Starting | Application reports initialization or migration | Wait without counting a failure |
| Unhealthy | Process/port failure or a restart-relevant application failure | Count toward the threshold |

Indexer/provider warnings, missing articles, and content-health failures are not restart signals. Check the provider, storage, or application error first; restarting a healthy application will not usually repair them.

<details class="geek-details" markdown="1">
<summary>Technical details: application probes</summary>

Current application probes include InfiniDysk `/health`, Servarr `/ping`, Jellyfin `/health`, Emby ping, Plex `/identity`, Seerr status, TPA health, PostgreSQL `pg_isready`, pgAdmin ping, and rclone's local RC version endpoint when enabled. Unknown services retain process/port checks.

Indexer/provider warnings, missing articles, and content-health failures are not restart signals. Restarting a healthy application does not usually repair those conditions. InfiniDysk's migration response, `503 {"status":"migrating"}`, is treated as Starting rather than a restart failure.


</details>

<details class="geek-details" markdown="1">
<summary>Technical details: restart JSON and field reference</summary>

## Configuration

Set defaults under `dumb.auto_restart`:

```json
{
  "dumb": {
    "auto_restart": {
      "enabled": true,
      "restart_on_unhealthy": true,
      "healthcheck_interval": 30,
      "unhealthy_threshold": 3,
      "max_restarts": 3,
      "window_seconds": 300,
      "backoff_seconds": [5, 15, 45, 120],
      "grace_period_seconds": 30,
      "services": [
        {
          "process_name": "Riven Backend",
          "enabled": true,
          "grace_period_seconds": 60
        }
      ]
    }
  }
}
```

This example enables monitoring for Riven Backend. The shipped defaults have `enabled: false` and `services: []`.

| Field | Shipped default | Meaning |
| --- | --- | --- |
| `enabled` | `false` | Global switch |
| `restart_on_unhealthy` | `true` | Allow unhealthy checks to trigger a restart |
| `healthcheck_interval` | `30` | Seconds between checks |
| `unhealthy_threshold` | `3` | Consecutive failures before retry |
| `max_restarts` | `3` | Attempts allowed within the rolling window |
| `window_seconds` | `300` | Length of that window in seconds |
| `backoff_seconds` | `[5, 15, 45, 120]` | Explicit delays between attempts |
| `grace_period_seconds` | `30` | Wait after stack readiness or a later launch |
| `services` | `[]` | Policy objects containing an exact `process_name` |

Use process names from `GET /process/processes`, not guessed display labels. There is no separate `health_check` configuration object.

</details>

<!-- dev:start -->
<details class="geek-details" markdown="1">
<summary>Technical details: pressure and slow startup settings</summary>

## Pressure and startup settings

The global auto-restart switch is **off by default**. On supporting controllers,
the following defaults apply under `dumb.auto_restart.pressure` when auto-restart
is enabled. These are controller settings, not additional switches in
**Service Policies**. When you [edit the configuration](configuration.md),
keep existing service selections and other fields. If you edit
`/config/dumb_config.json` directly, save a backup first, restart the controller
to load the change, then verify the saved settings and service status.

| Field | Default | Effect |
| --- | --- | --- |
| `enabled` | `true` | Allow pressure-aware recovery |
| `enter_percent` | `15` | Enter after sustained high pressure on any monitored resource |
| `exit_percent` | `5` | Clear after sustained low pressure across resources; keep below the entry threshold |
| `max_defer_seconds` | `180` | Limit how long pressure can postpone a restart decision |
| `startup_budget_seconds` | `180` | Allow a slow launch more time when there is progress or contention |
| `defer_updates` | `true` | Delay new [scheduled service updates](auto-update.md#scheduled-work-and-deferrals) during pressure |
| `sabnzbd_limit_kib` | `0` | Leave download speeds alone; a positive value opts into a [temporary SABnzbd limit](../services/optional/sabnzbd.md#temporary-download-limit) in KiB/s |

Linux Pressure Stall Information (PSI) measures the share of time when at
least one task is waiting for I/O, memory or CPU. It is **not** disk space,
RAM in use or CPU utilization. DUMB samples the `some` 10-second averages
every five seconds.
Pressure starts after 15 seconds with at least one reading at or above the
entry threshold. It clears after 30 seconds with all readings at or below
the exit threshold. The separate thresholds filter out brief spikes and dips.

DUMB prefers readings from its own Linux control group (cgroup v2). It falls
back to host readings, which may include unrelated workloads. If neither
source is usable or the last sample is over 15 seconds old, pressure is
**unavailable**, not zero. Without usable PSI, normal health checks and retry
limits still work. No privileged container or additional monitoring service
is required.

For one slow application, set `startup_budget_seconds` on its existing
`dumb.auto_restart.services` entry. This is a total startup allowance, not
extra seconds added to the grace period. DUMB respects a longer configured
grace period. It does not extend the stack's
[startup deadline](startup-lifecycle.md). For example, a 30-second grace
period and a 180-second startup budget allow up to 180 seconds from launch,
not 210. A ready service does not have to
wait out its budget.

Repeated failed probes do not renew the deferral deadline. When time runs
out, DUMB reassesses the service rather than waiting forever. A process still
blocked in uninterruptible I/O needs operator attention, not repeated stop
signals.

</details>
<!-- dev:end -->

## Backoff schedule

The delay comes from the configured list, not an exponential multiplier. The example uses 5, 15, 45, then 120 seconds for later attempts. Any attempt beyond the list uses its last entry.

## Restart limits

The default permits three attempts within a rolling five-minute window. Attempts age out automatically. A manual start re-enables monitoring after an intentional stop but does not erase the recent-attempt record.

A slow application can receive a longer per-service grace period without delaying other services. Choose it from observed startup time. The stack's readiness deadline is separate; see [Startup lifecycle](startup-lifecycle.md).

<details class="geek-details" markdown="1">
<summary>Technical details: process and port checks</summary>

## Health checks

Checks reject missing/zombie PIDs and test the service's configured `port`, `frontend_port`, `backend_port`, and `webdav_port`, including corresponding environment values. Incorrect configured ports can therefore create false failures.

A longer grace period helps a known slow startup. It does not fix a wrong port, failed database connection, or broken mount.
</details>

## Monitoring restart status

Hover the dashboard or service-page health/restart indicator for its current reason. [Notifications](notifications.md) can send restart success/failure events when their severity and routing rules match.

<details class="geek-details" markdown="1">
<summary>Technical alternative: inspect restart state through the API</summary>

For API access:

```bash
curl 'http://localhost:3005/api/process/service-status?process_name=Riven%20Backend&include_health=true'
```

Add an Authorization header when DUMB authentication is enabled. The response includes `health_status`, `health_reason`, `health_details`, and a `restart` object:

| Restart field | Meaning |
| --- | --- |
| `restart_attempts`, `restart_successes`, `restart_failures` | Recorded outcomes |
| `recent_restart_attempts` | Attempts still in the rolling window |
| `pending`, `next_restart_time` | Scheduled retry state |
| `last_restart_time`, `last_exit_time`, `last_exit_reason` | Recent lifecycle evidence |
| `unhealthy_count`, `unhealthy_threshold` | Consecutive failure count and policy |
| `disabled` | Whether monitoring is disabled for this process |

Live process updates arrive through [`/ws/status`](../api/websocket.md). [Notifications](notifications.md) can deliver success/failure events; the destination's severity filter still applies.

</details>

## Disabling auto-restart

Open **Tools → Auto-restart** on the service page. Clear **Enable auto-restart for** that service and select **Save to File**. Reopen the panel to confirm the switch is off. To pause monitoring for every service, turn off the global **Enable auto-restart** switch and save.

<details class="geek-details" markdown="1">
<summary>Technical alternative: disable monitoring in configuration</summary>

Remove the entry from `dumb.auto_restart.services` or set that entry to `"enabled": false`. Set `dumb.auto_restart.enabled` to `false` to disable all monitoring while retaining saved service entries.
</details>



## Troubleshooting

| Symptom | Check first |
| --- | --- |
| Repeated restarts | Actual service error, dependency health, mounts, and configured ports |
| No automatic restart | Global switch, exact enabled service entry, startup/grace state, and rolling-window limit |
| Long wait before retry | Current backoff entry and recent attempts; verify the underlying failure before shortening delays |

## Related pages

- [Dashboard](../frontend/dashboard.md)
- [Process management API](../api/process.md)
- [Startup lifecycle](startup-lifecycle.md)
