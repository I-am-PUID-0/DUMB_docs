---
title: Updates and install cache API
description: Inspect DUMB service update status, install selected versions, manage update schedules, and maintain the verified installation cache.
icon: lucide/code
---

# Updates and install cache API

Endpoint paths below are backend-native. Add `/api` when using the dashboard gateway, for example `http://localhost:3005/api/process/capabilities`.

<details class="geek-details" markdown="1">
<summary>Check, install and inspect an update</summary>

A check reports availability. Installation is a separate request that returns its result after the operation; a client can also read retained update status while the operation runs or after reconnecting.

```mermaid
sequenceDiagram
    participant Client
    participant API as DUMB API
    Client->>API: POST /process/update-check
    API-->>Client: Update availability
    Note over Client: Review the intended service and version
    Client->>API: POST /process/update-install
    loop While the installation request is running
        Client->>API: GET /process/update-status
        API-->>Client: Recorded progress
    end
    API-->>Client: Installation result, failure or blocked response
```

</details>

## Updates and scheduling

### `GET /process/update-status`

Returns the last recorded update state for the required `process_name` query parameter.

<!-- dev:start -->
Scheduled work can add the following fields to `update_status`:

| Field | Meaning |
| --- | --- |
| `scheduler_state` | `running`, `deferred`, `error`, `blocked`, `disabled`, or `completed` for the scheduled callback |
| `scheduler_job` | `update` or `api` |
| `scheduler_message` | Progress or outcome message for the scheduled callback |
| `scheduler_started_at` | Callback start time as Unix seconds |
| `scheduler_elapsed_seconds` | Observed running duration |
| `scheduler_long_running` | Whether the callback has been running for at least five minutes |
| `retry_after_seconds`, `next_retry_at` | Retry delay and Unix retry time when admission is deferred |
| `last_run_status` | Completed callback outcome, including `rescheduled` when its due time moved before execution |

These fields supplement the existing `status`, `message`, schedule, and install
timing fields. Polling clients should display the message and tolerate absent
fields on older backends. A long-running flag does not mean the callback has
been stopped or its locks released. Scheduled service updates remain serial;
other due services can report `deferred` while the active callback finishes.
For DUMB API and DUMB Frontend, a known available update remains in `status`
and `message` during a recheck or deferral. Read `scheduler_state` and
`scheduler_message` for live progress; a failed recheck also records
`last_check_error` without discarding that known result.
Scheduled backups publish corresponding worker fields through
[`GET /process/symlink-backup-status`](symlinks.md#get-processsymlink-backup-status),
with `scheduler_job: "symlink_backup"` and `next_backup_at`.
<!-- dev:end -->

### `GET /process/update-notices`

Returns available, informational, and recently applied update notices. `scope=project` (default) limits notices to DUMB/dmbdb; `scope=all` includes managed services.

Project terminal statuses are retained by the backend in `/config/update_notices.json`. Available DUMB API/frontend entries can include `releases_behind` when the installed release is present in the bounded GitHub release history, plus `last_check_error`/`last_check_failed_at` when a transient recheck failure leaves a known available result in place. Browser dismissals are presentation-only and do not mutate this endpoint's retained state.

The DUMB API is checked at startup and daily regardless of service auto-update opt-in. Its check is always report-only; applying a new API image remains external to this endpoint.

### `POST /process/update-check`

Runs a manual update check without installing it.

```json
{
  "process_name": "AltMount",
  "force": true
}
```

<!-- dev:start -->
On backends advertising `major_update_confirmation` in
[`GET /process/capabilities`](process.md#get-processcapabilities), a check
result, cached `update_status`, or an available update notice can include
these fields:

| Field | Meaning |
| --- | --- |
| `major_update_available` | `true` signals a potentially breaking upgrade that requires individual review. |
| `major_update_version` | Version to show and review. It may differ from `available_version`, the target for the selected source. |

Show the installed version, the eligible target and the major warning
separately. An advisory alone is **not** an installable update. For example,
Audiobookshelf on `latest` can return this `update_status`:

```json
{
  "status": "update_available",
  "current_version": "2.38.0",
  "available_version": "2.39.0",
  "major_update_available": true,
  "major_update_version": "v3.0.1"
}
```

Here only `2.39.0` is eligible. Once it's installed, Audiobookshelf can report
`status: "blocked"` and `reason: "major_update_requires_selection"` until the
operator selects a 3.x release.

Older backends can omit `major_update_available`. Display the reported status;
a missing flag proves neither compatibility nor consent. For example:

```json
{
  "status": "update_available",
  "current_version": "4.1.2.3456",
  "available_version": "5.0.0.1234"
}
```

Keep the reported label (`4.1.2.3456`) visible for diagnosis. Four-part builds
and calendar versions can be valid service versions even though DUMB can't
compare them as SemVer. If `current_version` is absent, unknown, the `0.0.0`
placeholder or otherwise not comparable, show **Installed SemVer unknown**
alongside any raw label. Have the operator check the installed build and
release notes for compatibility before automatic or bulk installation.
This is client guidance, not a blanket restriction on non-SemVer services.

A **true** flag without a usable target is different. For example, this
incomplete status still needs review:

```json
{
  "status": "update_available",
  "current_version": "1.8.4",
  "available_version": "2.0.0",
  "major_update_available": true
}
```

If any of the three versions is missing, invalid or inconsistent, keep the
warning visible and mark the upgrade as unverified. Don't guess the major
target from `available_version`. Block individual and bulk installs for that
service, check again and review the configured source. A separate eligible
update on the installed major, as in the Audiobookshelf example, isn't a
conflict.
<!-- dev:end -->

### `POST /process/update-install`

Set `allow_override: true` without `target` to request the newest eligible
stable release for one install. DUMB restores the saved selection afterward.
`target` accepts supported selectors, not arbitrary release tags.
For an exact tag, save it in the service configuration and use
`target: "configured"` to apply that selection without overriding it.

Configured-target update-check responses include
`configured_target_kind` (`release`, `branch`, or `commit`) and
`configured_target_installed`. Clients can use these fields to offer the
matching configured-target installation action only when it is needed.

```json
{
  "process_name": "InfiniDysk",
  "allow_override": false,
  "target": "configured"
}
```

<!-- dev:start -->
A source override doesn't bypass major upgrade rules. For example,
Audiobookshelf 2.x still needs an explicit 3.x selection.

**An install request is not a dry run.** If the installed version is missing,
unknown or not comparable as SemVer, DUMB may install without returning
HTTP 409. Don't send an install or override request to discover the target.
First verify the installed build, intended release and compatibility manually.
If you can't verify them, stop.

`POST /process/update-check` checks the saved source without installing.
It accepts `process_name` and optional `force`, not `target` or
`allow_override`. It cannot preview **Override + latest**.

- **Need an exact release?** Don't override. Review the release notes and,
  if supported, save the exact tag in the service configuration. That
  changes the saved source. Run a fresh check and use `target: "configured"`
  only if the reported target matches the reviewed tag. If you can't select
  and verify the tag, stop.
- **Want the latest eligible release instead?** Use an override only if
  the operator accepts a moving target. Never confirm it from a saved-source
  check. If the install returns a major upgrade HTTP 409, use the `detail`
  object from that response for that action only.

Send `confirm_major_version` only when all of the following are true:

- The controller advertises `major_update_confirmation: true`.
- That check or 409 `detail` reports `major_update_available: true`.
- `current_version`, `available_version` and `major_update_version` are all
  comparable SemVer releases, not placeholders, dates or four-part builds.
- `major_update_version` has a strictly higher major than `current_version`
  and matches `available_version` exactly, ignoring only a leading `v` or `V`.
- The operator has reviewed and approved that exact version for this service.

Copy the returned `major_update_version` unchanged. For example, if the
configured release was checked and approved as `2.0.0`:

```json
{
  "process_name": "Example Service",
  "target": "configured",
  "confirm_major_version": "2.0.0"
}
```

Never infer approval from version numbers, dates, four-part builds, branches,
commits, or unknown versions. If a flagged target is missing or invalid, stop
for manual review and check again. For an advisory with a different eligible
version, follow the service's upgrade procedure and check the new selection
first. Confirmation neither changes the source nor overrides playback
protection. Never send it from a bulk or scheduled job.

When DUMB detects a major upgrade or a changed confirmation target, it
can stop the install with HTTP 409. Inspect `detail.reason`:
`major_update_confirmation_required` means the major needs explicit approval;
`major_update_target_changed` means the reviewed version no longer matches.
Discard the previous confirmation. Apply the checks above to `detail`.
After fresh approval, repeat the same action (including `allow_override` or
`target`) with that exact version. If the response lacks a valid major
target, run a new check. Never retry automatically.
<!-- dev:end -->

A completed install response can include backend-measured timing fields when
`update_timing_metrics` is advertised:

```json
{
  "status": "updated",
  "message": "Updated InfiniDysk to v0.10.0-rc.2.",
  "install_duration_seconds": 97.4,
  "downtime_seconds": 21.8,
  "downtime_status": "completed",
  "timing_completed_at": "2026-08-05T12:34:56+00:00"
}
```

`install_duration_seconds` covers the complete backend update operation.
`downtime_seconds` is the sum of observed intervals from stopping the managed
process until an application readiness probe succeeds. `downtime_status` is
`completed`, `ongoing`, or `not_observed`. An `ongoing` value is a lower bound
captured when the operation ended without verified readiness; `not_observed`
means no running managed process was stopped. Scheduled installs publish the
same fields through cached `update_status` data.

### `POST /process/auto-update/reschedule`

Recomputes the next automatic-update run after changing a service's enabled
state, interval, start time, or `auto_update_mode`. The supported modes are
`install` (the backward-compatible default) and `check_only` (record the result
without installing or restarting the service).

```json
{
  "process_name": "AltMount"
}
```

Clients should gate manual update actions on the `manual_update_check`
capability, configured-target installation on `configured_source_install`, and
the start-time control on `auto_update_start_time`, and the scheduled-action
selector on `auto_update_mode`. The dashboard multi-service
workflow is gated on `dashboard_bulk_updates`; it orchestrates the existing
per-service check/install endpoints sequentially and never sends bulk source
overrides. Clients should show update timing only when
`update_timing_metrics=true`.

### Install cache

These endpoints are available when `/process/capabilities` advertises
`install_cache_management=true`:

- `GET /process/install-cache/status` returns the full managed, legacy, and
  combined totals; namespace sizes; exact discovered legacy entries; configured
  limits; file counts; recent install-operation stages; and cache-root recovery
  fields (`configured_path`, active `path`, `using_fallback`, and
  `fallback_reason`).
- `POST /process/install-cache/verify` hashes cached download objects and
  quarantines invalid entries.
- `POST /process/install-cache/prune` accepts optional
  `{"max_size_gib": 25}` and removes least-recently-used cache entries until
  the limit is met.
- `POST /process/install-cache/artifacts/clear` accepts an optional
  `service_key`; omitting it clears all compiled build artifacts.

When `install_cache_limit_settings=true`, the dashboard persists a changed
limit through the normal global config update endpoint using
`{"dumb":{"install_cache":{"max_size_gib":25}}}`. The global schema accepts
1 through 1024 GiB. Pruning remains an explicit maintenance action.

When `install_cache_cleanup=true`,
`POST /process/install-cache/cleanup` accepts a non-empty `scopes` array. Valid
values are `downloads`, `dependencies`, `artifacts`, `quarantine`, and
`legacy`. Paths are not accepted. For example:

```json
{
  "scopes": ["legacy", "quarantine"]
}
```

Maintenance endpoints return HTTP 409 during nonterminal startup phases or
while DUMB's service-update lock is active.

Cache maintenance never deletes service configuration, databases, media, or
the currently active runtime. See [Install cache and safe
updates](../features/install-cache.md).
