---
title: Startup lifecycle
description: Understand DUMB startup phases, readiness checks, degraded startup, Docker health, notification baselining, and startup performance controls.
icon: lucide/activity
---

# Startup lifecycle

## Check startup progress

Use the startup result to decide whether to wait, investigate a service, or test the stack:

```mermaid
flowchart TD
    accTitle: Read startup progress before retrying a service
    accDescr: Wait while startup is progressing, test a ready stack, or diagnose degraded services through health, logs and dependencies.
    Banner["Read the dashboard startup banner"] --> State{"Normal startup state"}
    State -->|Work still progressing| Wait["Wait and watch progress"]
    Wait --> Banner
    State -->|Ready| Test["Open your apps and test import or playback"]
    State -->|Degraded| Logs["Read the affected service's health reason and logs"]
    Logs --> Dependencies["Inspect Tools: Dependencies"]
    Dependencies --> Fix["Correct the reported problem"]
    Fix --> Retry["Retry Start for the intended service"]
    Retry --> Banner
```

1. Open the dashboard and read the startup banner. DUMB can show the dashboard while larger services are still installing or starting.
2. Wait while work is progressing. If a service needs attention, open its page, read its health reason, and open **Service Logs**.
3. Use **Tools → Dependencies** to see whether that service is waiting for storage, a database, or another application. Correct the reported problem before retrying **Start**.
4. When startup reaches **Ready**, open the applications you use and test an ordinary import/playback task. **Degraded** records that at least one enabled service missed its startup check; review current readiness to see whether it still needs attention.

A green running indicator confirms that a process started. Its application and storage may still be preparing; use the readiness result and a real task to check usability.

DUMB distinguishes a service that is still starting from one that is unhealthy
in steady state. The lifecycle is:

1. `initializing`
2. `preinstalling`
3. `starting_services`
4. `stabilizing`
5. `ready` or `degraded`
6. `shutting_down`

<!-- dev:start -->
An interrupted installation restore uses a separate **`recovery_required`**
phase. DUMB starts only the configured API and already-installed frontend for
recovery; normal application setup, services and background workers remain
paused. Use direct frontend/API access, finish the offered recovery action, then
restart the container. Docker health checks the required recovery control plane
instead of treating intentionally paused applications as failed startup.
An unavailable API or missing installed frontend remains a real health failure.

<!-- dev:end -->

The DUMB API starts before enabled-service preinstall. An already-installed
frontend can also start early, so the dashboard can show startup progress while
large service installs or migrations continue.

## Readiness and stabilization

During `stabilizing`, DUMB checks every enabled process and each configured
`port`, `frontend_port`, `backend_port`, and `webdav_port`. Every enabled
service must remain ready for the stabilization window before the lifecycle
becomes `ready`.

<details class="geek-details" markdown="1">
<summary>Technical alternative: startup timing configuration</summary>

```json
{
  "dumb": {
    "startup": {
      "readiness_timeout_seconds": 300,
      "readiness_poll_interval_seconds": 5,
      "stabilization_seconds": 15
    }
  }
}
```

| Setting | Default | Purpose |
|---------|---------|---------|
| `readiness_timeout_seconds` | `300` | Maximum time to wait for all enabled services |
| `readiness_poll_interval_seconds` | `5` | Delay between readiness checks |
| `stabilization_seconds` | `15` | Continuous healthy period required before `ready` |
</details>

<!-- dev:start -->
The readiness deadline starts after the dependency-aware service-launch phase
returns; it is not a maximum duration measured from container creation. Green
process tiles show running processes while this phase also checks their configured
endpoints. The startup banner exposes pending readiness checks and their reasons
so a launch delay, an unopened port and the stabilization window can be distinguished.

<!-- dev:end -->

If the deadline expires, DUMB enters `degraded` instead of shutting down the
API/frontend. The dashboard identifies services that missed readiness, and one
consolidated degraded-startup notification can be routed to operators.

### Services recover after degraded startup

An application can fail its initial start, then become ready after a manual
retry or later recovery. Supporting dashboards keep refreshing current readiness
and distinguish **recovered startup failures** from services that still need
attention. The original degraded boot result and failure details remain as
history; recovery does not erase the earlier error or rerun the whole startup.

If every expected service now reports ready, review any retained failure as a
past startup event and test the application normally. If a readiness check is
still pending, inspect that service's health reason, logs and dependencies.
A green process tile alone is not proof that its listeners, database, storage
or real tasks work. Neither a later green result nor an old startup banner
identifies the original launch failure's cause; use logs from that attempt.
Installation or migration **recovery required** is a separate hold and is not
cleared merely because application readiness checks turn green.

<!-- dev:start -->
### Recheck readiness without restarting services

After startup, current readiness follows the services required now, not a fixed
list from boot. Disabled or removed services stop being expected; newly enabled
services are checked. A deliberately stopped service is excluded only after DUMB
verifies that its process has stopped. A crash or a failed start still needs
attention. The original boot roster and failures remain available as history.

After a clean, successful startup, the progress banner disappears automatically.
On supporting builds, sign in if authentication is enabled and choose
**Recheck readiness** in the dashboard toolbar. DUMB checks current readiness in
the background and reports the result without blocking the dashboard. This
does **not** start, restart or install services, rerun startup, or erase the
original boot failures. Correct a service's reported problem separately before
rechecking it.

Ordinary health callers may wait for a shared check of the same process and
configuration. **Recheck readiness** requests new evidence: it invalidates
previous probe results rather than accepting an older in-flight result as a
new verdict. A forced recheck can finish with fresh evidence or remain
incomplete, depending on the available time and current process state.

A recheck that reaches its wait budget while one or more service probes are
still pending is incomplete, not proof that the stack is ready or that a
service has failed. A previous service result may remain visible for the same
current process and configuration, but the aggregate stays unconfirmed until
a complete fresh scan finishes. Recheck again or wait for the next current
result; do not dismiss a recovered notice based on incomplete evidence.

Docker container health reflects the current readiness checks, not just the
retained boot outcome. Docker updates its displayed health on the next scheduled
health probe; finishing a dashboard recheck does not immediately change that
indicator. A recovery hold or an active readiness failure still needs attention.

### Dismiss recovered startup history

When every expected service has a fresh, confirmed ready result, **Dismiss
recovered notice** hides the entire recovered startup banner. The choice
is saved on the server for your DUMB account across browsers; with authentication
disabled, it belongs to the shared operator profile. It does not delete failure
history, resolve recovery or change container health.

Open **Settings → Notifications → In-app notices → Recovered startup history**
and choose **Show recovered startup history again** to restore the banner.
Active errors, installation or migration recovery, and stale or unconfirmed
readiness cannot be hidden by a saved dismissal. A different boot event needs its own review.
Older builds without these capabilities retain their existing startup display.
<!-- dev:end -->

## Startup-safe monitoring

Until startup reaches `ready` or `degraded`:

- Auto-restart does not health-check or restart services.
- Automatic service, resource, database, and recovery notifications are
  suppressed.
- Database Health does not probe a service that is still starting.
- Manual notification tests remain available.
- Docker health reports startup progress instead of declaring the container
  unhealthy merely because a slow service is still initializing.

When startup becomes terminal, notification monitoring records a fresh
baseline. It does not send recovery messages for failures that existed only
during startup. Persistent conditions must still satisfy their normal duration
threshold before they alert.

Auto-restart then applies its grace period. A successful process spawn is only
an attempt; DUMB records `service.auto_restart.succeeded` after the restarted
service passes health checks.

<details class="geek-details" markdown="1">
<summary>Technical details: install concurrency, ownership checks, and network caches</summary>

## Preinstall behavior

Every enabled instance is preinstalled. Instances of the same service key run
sequentially so shared source/runtime trees are not modified concurrently,
while different service keys can still preinstall in parallel.

A failed preinstall is retried through normal service startup. Startup is
reported as degraded only if the service still misses the final readiness
deadline.

### Restarting versus recreating the container

A restart retains the container's installed program files. Recreation starts
from a new writable layer while the configured persistent mounts remain.
Consequently, a service can need program preparation again without having lost
its database or settings.

Supporting source-built, Arr, standalone-executable and media-server package
installers can reuse compatible verified payloads from the persistent install
cache. Program artifacts restore only program files; package-based services still
perform their normal extraction or package registration. Missing, incompatible
or cleared cache entries can require rebuilding or downloading the same accepted
target. This does not authorize a newer version or skip readiness, recovery or
database checks. See [program reuse](install-cache.md#container-recreation-and-accepted-install-targets)
for the supported services and limitations.

## Ownership and network storage

Startup ownership repair no longer performs a full count pass followed by a
second walk. It caps ownership workers and treats correctly owned top-level
trees as healthy, avoiding repeated traversal of large package caches on NFS.
Service-specific setup still repairs a subtree when its top-level ownership is
wrong.

JavaScript package caches are disposable. For NFS-backed `/config`, consider
moving these existing cache roots to host-local storage with the matching
environment overrides:

- `DUMB_PNPM_STORE_ROOT`
- `DUMB_BUN_CACHE_ROOT`
- `DUMB_YARN_CACHE_ROOT`

Keep durable service configuration and databases on storage appropriate for
their recovery requirements.
</details>

<details class="geek-details" markdown="1">
<summary>Technical details: init process, child cleanup, and lifecycle API</summary>

## Container process cleanup

DUMB images run the controller under Tini, a small container init process. It
collects exited orphan processes from bundled services so they do not accumulate
and exhaust the container's PID limit. DUMB continues to supervise its services;
Tini forwards container signals to the controller and preserves its exit code.

This protection is active when using the image's default entrypoint. If you
replace that entrypoint, enable your container runtime's init option, such as
Docker `--init` or Compose `init: true`. Native systemd installations use the
host init process.

See [the PID exhaustion troubleshooting guidance](../faq/dumb.md#why-can-no-services-start-after-the-container-has-been-running-for-days)
for older images.

## API

When capability `startup_lifecycle` is true:

```http
GET /api/process/startup-status
```

The response includes the current phase, timestamps, expected services,
per-service `pending`/`starting`/`ready` state, and terminal failures.
</details>
