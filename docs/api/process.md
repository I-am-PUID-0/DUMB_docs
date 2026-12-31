---
title: Process Management API
description: List DUMB services, control their lifecycle, inspect startup readiness, discover dependencies, and check backend capability flags.
icon: lucide/cpu
---

# Process Management API

Use these endpoints to list services, inspect startup state, and start, stop, or restart a managed process. Process names must match the names returned by `GET /process/processes`; do not infer them from configuration keys.

All paths are backend-native. When calling through port `3005`, prefix REST paths with `/api`. Authentication is enforced by the backend.

<!-- dev:start -->
Concurrent start, stop, restart, update, reset or removal requests for the same service return **409 Conflict** rather than queuing a second action. Check the first operation and refresh the service status before retrying.
<!-- dev:end -->

**Visual guide:** [See the backend control-plane and request flows](../architecture/backend.md#control-plane-flow).

## Find the right workflow

| Task | Reference |
|---|---|
| Service lifecycle, status, discovery, and runtime log level | This page |
| Check or install updates; maintain the install cache | [Updates and install cache](updates.md) |
| Repair, back up, compare, or restore symlinks | [Symlink operations](symlinks.md) |
| Move a supported application from SQLite to PostgreSQL | [PostgreSQL migration](postgres-migration.md) |
| Benchmark an InfiniDysk-backed rclone mount | [Rclone optimizer](rclone-optimizer.md) |
| Rename a legacy NzbDAV installation to InfiniDysk | [Namespace migration](infinidysk-migration.md) |
<!-- dev:start -->
| Map dependencies across services | [Aggregate dependency graph](#get-processdependency-graphaggregate) |
| Plan and complete a service arrangement | [Setup](setup.md) |
| Back up or restore a managed installation | [Installation backups](installation-backups.md) |
| Register an archive destination | [Backup storage](backup-storage.md) |
| Install or migrate to native InfiniDysk 2 | [InfiniDysk 2](infinidysk-v2.md) |
<!-- dev:end -->

<!-- dev:start -->
## External connections

These endpoints manage saved connections, **not** local processes. Check `external_connections: true` and `external_connections_protocol: 1` in [backend capabilities](#capabilities). Support does not imply permission or a configured store. Enable [authentication](../features/authentication.md) and [provision the access policy](../features/external-connections.md#prepare-private-storage). Supply the DUMB bearer access token on every request.

Use `/process/external-connections` as the base path:

| Request | Result |
| --- | --- |
| `GET` on the base path | `200` with `can_manage` and a `services` list. Each row has `id`, `revision`, `service_key` and `label`. Requires inspection or management access. |
| `POST /preview` | Read-only application check. Returns `service_key`, `version`, `root_count` and a single-use `confirmation`. |
| `POST /confirm` | Rechecks the reviewed connection. Returns `201` with `id`, `revision` and `service_key` after registration. |
| `DELETE /{id}` | Retires the active key and removes local metadata only. Returns `204` with **no body**. |

Both POSTs and DELETE require management access. For preview, send JSON containing an advertised `service_key`, `label`, `url`, `api_key`, and optionally `allow_private` (default `false`) and `verify_tls` (default `true`). To confirm, send the same inputs plus `confirmation` as the same principal within five minutes. Test again after changes, expiration or a controller restart. Keep request bodies and confirmation values out of logs.

For DELETE send `If-Match: "revision"` with the current revision **inside quotes**, and `X-DUMB-Confirm: disconnect`. A missing `If-Match` returns `428`; a malformed or stale revision returns `412`. A missing connection returns `404`. Refresh and review the exact ID before confirming again.

A missing or invalid session returns `401`; disabled authentication or insufficient permission returns `403`. On `422` correct invalid fields. On `409` check the current connections and any conflicting operation. On `502` test the connection again. On `503` check local storage and [reconcile the result](../features/external-connections.md#if-a-connection-fails) before another write. Treat responses as private and do not cache them.

### Application families and inventory versions

When `external_connection_families_protocol: 1` is present, use the advertised `external_connection_families` list. Supported keys are `radarr`, `sonarr`, `lidarr`, `whisparr`, `prowlarr`, `plex`, `jellyfin`, `emby`, `sabnzbd`, `qbittorrent` and `seerr`. For the extended list send `X-DUMB-Inventory: 2` on the base GET. Without that header the list remains limited to Radarr and Sonarr. Only those two families support activity and download mappings.

For qBittorrent, pass a JSON **string** encoding a username and password object in `api_key` (for example, the result of `JSON.stringify({username, password})`), not an object or a browser cookie. Plex uses a token; otherwise use the application's API key. The preview's `root_count` may be `null`; for Plex it counts sections.

### Recheck or edit one connection

Requires management access, `external_connection_edit: true` and `external_connection_edit_protocol: 1`. Use `/process/external-connections/{id}` as the base and send `If-Match: "revision"` using the current quoted revision on each POST.

1. `POST /test` with an empty JSON object checks the saved credential and returns `service_key`, `version` and `root_count`.
2. `POST /edit/preview` with `label` and optionally a fresh `api_key`. When recovering a missing credential or supplying any of `url`, `allow_private` or `verify_tls`, include all three and a fresh credential. The result adds a single-use `confirmation` to the test fields.
3. `POST /edit/confirm` within five minutes as the same account with the same inputs plus `confirmation` and `consent: true`. Success returns `200` with `id`, `revision` and `service_key`. Remove storage references before editing; use the new revision for subsequent operations.

### Transfer definitions

Requires management access, `external_connection_transfer: true` and `external_connection_transfer_protocol: 1`. Use `/process/external-connections/transfer` as the base. These operations handle private addresses. Never log the request, archive, passphrase or returned definitions.

- `POST /export` with `passphrase` (12–256 characters) returns `archive`, an authenticated encrypted text value of at most 256 KiB. Save it intact. If a credential is missing, retired or present in the metadata, export can return `409` without an archive.
- `POST /restore` with `archive` and `passphrase`, or `POST /setup` with the exact saved `plan_id`, returns `connections`. Each item has only `service_key`, `label`, `url`, `allow_private` and `verify_tls`.

A successful `POST /setup` also returns `unavailable`, the number of entries omitted because the controller could not offer them for enrollment. Show this count separately from the eligible `connections`, which can be empty. A missing retained plan returns `404`. A busy setup returns `409`. An unverified credential history or mismatched plan can reject the entire preview with `422`. Entries with the same normalized destination are all omitted and counted as unavailable. Archive restore instead rejects duplicates as a group.

An archive can hold up to 32 definitions. Restore validates the complete archive and returns no partial list if validation fails. Keep the encrypted text unchanged. The transfer request limit is 264 KiB, including the JSON envelope; the archive itself is still limited to 256 KiB. A changed policy or registry can invalidate a review (`409`); if recovery is busy (`429`), wait for the active operation and request a fresh preview.

These routes do not register a connection. [Review one definition](../features/external-connections.md#back-up-or-adopt-connection-definitions) and obtain a fresh credential before starting ordinary preview and confirmation.

### External connection activity

Check `external_connection_activity: true` and `external_connection_activity_protocol: 1` in [backend capabilities](#capabilities). The connection list reports `can_view_activity`. Treat a missing flag as unavailable. The caller needs [both management and activity permission](../features/external-connections.md#allow-activity-views).

For a user-requested snapshot, send `GET /process/external-connections/{id}/activity` with the current quoted `If-Match: "revision"` from the list and the DUMB bearer token. Refresh the list if the reference is stale. The response contains only:

- `service_key`: `radarr` or `sonarr`.
- `queue`: `total`, `sampled`, and counts for `downloading`, `paused`, `queued` and `other` within the first page of up to 50 records.
- `library`: `roots` and `accessible`. The latter is a count, or `null` if the app does not report accessibility for every root.

The backend selects fixed read-only API calls for the saved destination. It does not forward browser credentials or cookies to the app, send its API key to the browser, proxy arbitrary paths or publish remote HTML. The view is not a status feed.

### External download mappings

Check `external_connection_mappings: true` and `external_connection_mappings_protocol: 1` in [backend capabilities](#capabilities) and `can_map: true` on the connection list. Use the DUMB bearer token and a quoted `If-Match: "revision"` header from that list on **every** mapping request. The caller needs [management and mapping permission plus a declared downloads location](../features/external-connections.md#declare-a-download-location-for-mappings).

Use `/process/external-connections/{id}/mappings` as the base. Replace `{id}` with the full saved connection ID. Do not send paths, a service address or a remote API key.

1. `GET` on the base returns `options`. Each entry has `storage_id`, `label`, `producer_family` and `producer_key`. An empty list means no eligible declaration for this connection.
2. `POST /preview` with JSON containing `storage_id`, `producer_family`, `producer_key` and `client_id` (the positive integer ID of the native download client). This reads the current configuration and returns `remote_path`, `local_path`, `action` (`create` or `already_present`) and a single-use `confirmation`.
3. After reviewing the client and paths, `POST /apply` as the same account within five minutes. Repeat the selection exactly and add `confirmation` and `consent: true`. The result includes `outcome` (`created` or `already_present`), the numeric `mapping_id`, `storage_verified: false` and `import_verified: false`.

Missing or stale revisions require a fresh selection. For a conflict, check declarations and native settings before previewing again. If apply times out or returns an uncertain result, inspect the remote app first. **Never automatically retry a write.** Keep paths and confirmation values out of logs.

### External connection administration

Requires `external_connection_admin: true`, `external_connection_admin_protocol: 1`, management permission and [explicit host approval](../features/external-administration.md). Use `/process/external-connections/admin` as the base with a DUMB bearer token.

- `GET` returns `revision`, `access`, `storage`, `roots`, `protected_principals`, `allow_probes` and `allow_write_probes`. The two editable documents use the version 1 policy and storage formats. The response is not a copy of the host administrator file.
- `POST /{kind}/preview` accepts a JSON object containing `document` for `access` or `storage`. It returns the normalized `document` and a single-use `confirmation`. Review this full replacement before saving.
- `POST /{kind}` accepts the reviewed `document`, `confirmation` and `consent: true`. A successful replacement returns the updated administration view. The same account must confirm within five minutes.
- `POST /diagnostics` accepts `source` and `destination` **location IDs**, `consent: true` and a boolean `allow_write`. It never takes a path or user ID. Results include `scope: controller_namespace`, source and destination directory, write and readback observations, same-device and same-mount indicators, link checks and `cleanup_complete`. [Interpret the results](../features/external-administration.md#check-two-storage-locations) before repeating a test.

Send the current quoted `If-Match: "revision"` header with every POST. The storage document is limited to 256 KiB and the access document to 16 KiB. The full request can use up to 262,656 bytes, including the confirmation envelope. Missing or stale revisions return `428` or `412`. On `409`, reload and review the latest state. On `503`, check private storage, prior copies or probe cleanup before retrying. Do not log submitted documents, paths or confirmations.
<!-- dev:end -->

## Service endpoints

### `GET /process/processes`

Returns all configured processes, including enabled status, version, repo URL,
sponsorship URL, manual-update support, and the last recorded update status. The
dashboard uses the latter two fields to build its update inventory without one
status request per service.

#### Example Response:

```json
{
  "processes": [
    {
      "name": "rclone w/ RealDebrid",
      "process_name": "rclone w/ RealDebrid",
      "enabled": true,
      "config": { "enabled": true, "...": "..." },
      "version": "1.65.1",
      "key": "rclone",
      "config_key": "rclone",
      "repo_url": "https://rclone.org",
      "sponsorship_url": "https://rclone.org/sponsor/",
      "supports_manual_update": true,
      "update_status": {
        "status": "update_available",
        "current_version": "1.65.1",
        "available_version": "1.66.0"
      }
    }
  ]
}
```

### `GET /process`

Fetch details about a specific process.

#### Required Query Parameter:

* `process_name` (string)

#### Example Response:

```json
{
  "process_name": "rclone w/ RealDebrid",
  "config": { "enabled": true, "...": "..." },
  "version": "1.65.1",
  "config_key": "rclone",
  "repo_url": "https://rclone.org",
  "sponsorship_url": "https://rclone.org/sponsor/"
}
```

### `POST /process/start-service`

Starts a specific process.

#### Request Body:

```json
{
  "process_name": "rclone w/ RealDebrid"
}
```

#### Example Response:

```json
{
  "status": "Service started successfully",
  "process_name": "rclone w/ RealDebrid"
}
```

### `POST /process/stop-service`

Stops a running process.

<!-- dev:start -->
If the process manager explicitly refuses the stop, DUMB returns HTTP 409 instead of reporting success. Check the service logs and resolve the hold before retrying.
<!-- dev:end -->

#### Request Body:

```json
{
  "process_name": "rclone w/ RealDebrid"
}
```

### `POST /process/restart-service`

Restarts a running process.

<!-- dev:start -->
If the process manager refuses the stop step, DUMB returns HTTP 409 without launching a replacement. The original process may still be running.
<!-- dev:end -->

#### Request Body:

```json
{
  "process_name": "rclone w/ RealDebrid"
}
```

<!-- dev:start -->
### `GET /process/dependency-graph/aggregate`

Use one read to build a map across services instead of fetching a graph for each process. Check [capabilities](#capabilities) for both `dependency_graph_aggregate: true` and `dependency_graph_aggregate_protocol: 1`. Use the same authentication as for the [single-process graph](#get-processdependency-graph): supply an access token when authentication is enabled. Read [startup readiness](#get-processstartup-status) separately.

```http
GET /process/dependency-graph/aggregate?scope=all&include_disabled=false HTTP/1.1
```

Omit `scope` or use `runtime` for required links only. Use `all` to include optional and documented links. With `include_disabled=false` (the default), only enabled processes are queried. A disabled neighbor can still appear in a link. Set `include_disabled=true` to query disabled processes too. Only `true` and `false` are accepted, regardless of case.

A `200` response contains the requested `scope`, a UTC `updated_at` timestamp and three lists:

| List | How to interpret it |
|---|---|
| `results` | One `process_name` and `status` per queried process. An `ok` result with no links is valid. A `failed` result marks an incomplete map, not a stopped service. No error detail is returned for that process. Keep the successful results and offer a retry. |
| `nodes` | Match instances by `process_name` (also `id`), not by service `key` or display `label`. Use `state` only when live status is unavailable. |
| `edges` | Each `source` → `target` pair points from provider to consumer. Each edge has sorted, unique `signals` codes. For multiple reasons, `strength` takes the strongest value: `hard_runtime`, then `hard_configured`, then `soft_linkage`. The corresponding `classification` is `hard` for required links and `linkage` for optional ones. |

The graph omits raw configuration, paths, connection details, credentials and exception messages. Treat service names and relationships as private.

| Error | What to check |
|---|---|
| `400` or `422` | Correct the scope (`400`) or the boolean value for `include_disabled` (`422`). |
| `409` | Check every `process_name`, including disabled processes, for duplicates or invalid characters. See the rules below. |
| `413` | The inventory exceeds 128 processes (including disabled ones), the graph exceeds 4,096 directed edges or the response exceeds 2 MiB. The request fails rather than returning a truncated map. |
| `500` | DUMB could not build the shared graph. The response does not expose the underlying exception. |

**Process names:** The route validates the whole inventory before filtering disabled processes.

- Names must be unique, with case preserved: `Example` and `example` are distinct. Use 1–256 characters with at least one letter or number and no leading or trailing whitespace.
- Use letters, numbers, ordinary spaces, underscores, or the punctuation `.`, `(`, `)`, `+`, `,`, `'`, `&`, `[`, `]` and `-`. A slash is allowed only in the literal sequence ` w/ ` (with a space on each side), as in `rclone w/ RealDebrid`. For example, `Worker #2` fails but `Worker (2)` is valid.
- Avoid paths, URLs and address-like names. A dot directly between a word character and an ASCII letter is rejected, so `App.Test` fails but `App 2.0` is valid. The route also rejects IPv4-style dotted numbers.

Fall back to per-process reads only if the capability is unsupported or the route is absent. Do not retry each service separately on access denial, timeouts, capacity limits, server errors, or incomplete or malformed responses.

### POST `/process/kometa/instances` { #kometa-create }

Use this endpoint when `kometa_instances=true` and you want to **save a disabled instance** without installing or starting it. To plan and start several instances together, use [setup plans](setup.md#kometa-plans) instead.

```json
{"name": "Movies", "schedule": "02:30"}
```

Only `name` and `schedule` are accepted. Use 1–40 ASCII letters, digits, underscores or hyphens, beginning with a letter or digit. Names are unique ignoring case; `Default` is reserved. The optional daily time is 24-hour `HH:MM` in server time (default `05:00`).

**201 Created**:

```json
{"process_name": "Kometa Movies", "instance_name": "Movies", "enabled": false}
```

Use the returned `process_name` with `POST /process/start-service` when ready to install. Complete [Plex configuration](../services/optional/kometa.md) before the first scheduled run. Creation uses a clean template, not another instance's credentials. An invalid name or time returns **400**. An existing name, conflicting process or retained installation returns **409**. Inspect the existing entry or choose a different name; do not delete retained files just to retry.
<!-- dev:end -->

### `GET /process/service-reset/preview`

Returns the guarded reset/removal plan when capability `service_reset=true`.

Required query parameter: `process_name`. The standard actions are `reset` (default) and `remove`. The response identifies whether DUMB will reset a required template or remove a custom instance, reports `default_instance_after_removal` when removing the final custom instance will restore the disabled default template, lists exact eligible file targets, and reports retained/shared paths and dependency-reference warnings. Preview is read-only.

<!-- dev:start -->
For custom instances, check `can_detach` in the preview. If true, request a **new preview** with `action=detach` to remove only the DUMB entry. This keeps the application files and removes the instance from the configuration, unlike `reset`. Do not substitute `remove` when detach is unavailable.
<!-- dev:end -->

### `POST /process/service-reset`

Applies a revalidated plan to one eligible service. The operation includes a service stop, a private full-config backup and cancellation of DUMB schedules for that service.

<!-- release:start -->
```json
{
  "process_name": "Sonarr Movies",
  "action": "remove",
  "confirmation": "Sonarr Movies"
}
```
<!-- release:end -->
<!-- dev:start -->
```json
{
  "process_name": "Sonarr Movies",
  "action": "remove",
  "confirmation": "Sonarr Movies",
  "preview_token": "<token from this removal preview>"
}
```
<!-- dev:end -->

<!-- dev:start -->
For **remove** and **detach**, also send `preview_token` in the JSON body, using the exact value from the latest preview. A missing or outdated token fails the request. Review a fresh preview and confirm again after a controller restart or a target change. DUMB checks targets again after stopping the service and refuses unsafe mount crossings. A refused stop does not authorize deletion.
<!-- dev:end -->

`confirmation` must exactly match `process_name`. `reset` preserves application files. `remove` clears only the returned DUMB-owned paths. Neither action removes mounts, symlink libraries, shared caches, PostgreSQL databases, external data stores, or other service configuration. DUMB API and DUMB Frontend are excluded.

See [Service Reset and Removal](../features/service-reset.md) for template behavior, safety boundaries, and recovery.

### `GET /process/service-status`

Gets the current status of a process.

Pass `include_health=true` to include structured health and Auto-restart state.
The `health_status` value is `healthy`, `degraded`, `starting`, or `unhealthy`.
`healthy` remains for backward compatibility; use `health_status` when the
difference between an application starting, degraded, and restart-worthy
unhealthy state matters.

<!-- dev:start -->
On supporting controllers, read these optional fields separately from
`health_status`:

- `restart.pressure`: `source` (`cgroup`, `host` or `unavailable`), `active`, sample age in `age_seconds`, and `io`, `memory` and `cpu` stall percentages. Do not display missing values as zero.
- `restart.recovery`: the decision for this service, or `null`. The `state` can be `starting`, `deferred`, `waiting`, `blocked`, `escalated` or `recovered`. Use `reason` for context. Where present, `next_check_at` and `deadline_at` are Unix timestamps in seconds.

See [Auto-restart](../features/auto-restart.md#when-a-restart-is-deferred)
for the difference between waiting and a restart attempt.
<!-- dev:end -->

#### Example Response:

```json
{
  "process_name": "InfiniDysk",
  "status": "running",
  "healthy": true,
  "health_status": "starting",
  "health_reason": "InfiniDysk reports migrating",
  "health_details": {
    "probe": "InfiniDysk backend health",
    "endpoint": "/health",
    "supported": true,
    "http_status": 503,
    "reported_status": "migrating"
  },
  "restart": {}
}
```

Health details expose only bounded probe metadata and component names/statuses.
They do not include response bodies, credentials, or arbitrary remote URLs.

### `GET /process/startup-status`

Returns the readiness-aware container startup lifecycle when capability
`startup_lifecycle` is true. The response includes phase/timestamps, expected
service names, each service's `pending`, `starting`, or `ready` state, and
terminal failure summaries.

```json
{
  "phase": "stabilizing",
  "terminal": false,
  "expected_services": ["DUMB API", "DUMB Frontend", "InfiniDysk"],
  "services": {
    "DUMB API": {"state": "ready", "reason": null},
    "DUMB Frontend": {"state": "ready", "reason": null},
    "InfiniDysk": {
      "state": "starting",
      "reason": "InfiniDysk reports migrating",
      "health_status": "starting",
      "health_details": {
        "probe": "InfiniDysk backend health",
        "endpoint": "/health",
        "http_status": 503,
        "reported_status": "migrating"
      }
    }
  },
  "failures": {}
}
```

## Runtime API logging

These endpoints are available when `/process/capabilities` advertises
`runtime_api_log_level`.

### `GET /process/runtime-log-level`

Returns the configured and effective DUMB API logging levels and whether a
temporary DEBUG override is active.

```json
{
  "configured_level": "INFO",
  "configured_uvicorn_level": "INFO",
  "effective_level": "DEBUG",
  "debug_enabled": true,
  "override_active": true,
  "temporary": true,
  "resets_on_restart": true
}
```

### `POST /process/runtime-log-level`

Enables or disables a temporary DEBUG override without restarting the DUMB
container or API. Enabling changes the running shared DUMB logger and Uvicorn
loggers immediately. Disabling restores their configured levels.

```json
{
  "debug_enabled": true
}
```

The override is intentionally not written to `dumb_config.json` and is cleared
by a container restart. It does not modify managed-service logging settings.
DEBUG output can be substantially larger and may contain additional operational
details; DUMB's normal log redaction remains active.

### `POST /process/start-core-service`

Starts one or more core services and all required dependencies. This is used during onboarding.

The `core_services` field can be a single object or an array. The `name` can be the config key (e.g., `riven_backend`) or a display name (e.g., `Riven`).

#### Request Body Examples:

=== "Riven"

    ```json
    {
      "core_services": {
        "name": "riven_backend",
        "debrid_service": "RealDebrid",
        "debrid_key": "abc123",
        "service_options": {}
      },
      "optional_services": ["zilean", "pgadmin", "riven_frontend"]
    }
    ```

=== "Decypharr"

    ```json
    {
      "core_services": {
        "name": "decypharr",
        "debrid_service": "RealDebrid",
        "debrid_key": "abc123",
        "service_options": {
          "decypharr": {
            "mount_type": "dfs",
            "mount_path": "/mnt/debrid/decypharr"
          }
        }
      },
      "optional_services": []
    }
    ```

=== "Clyde"

    ```json
    {
      "core_services": {
        "name": "cli_debrid",
        "debrid_service": "RealDebrid",
        "debrid_key": "abc123",
        "service_options": {
          "phalanx_db": { "enabled": true }
        }
      },
      "optional_services": ["zilean"]
    }
    ```

#### Example Response:

```json
{
  "results": [
    {"service": "riven_backend", "status": "started"},
    {"service": "decypharr", "status": "started"}
  ],
  "errors": []
}
```

!!! note "Notes"
    * Dependencies like Zurg or rclone are created using templates and attached to the calling core service.
    * Optional services such as `pgadmin`, `zilean`, `bazarr`, `pulsarr`, `maintainerr`, `mediastorm`, `traefik_proxy_admin`, or `cloudflared` are started only if included.
    * `debrid_key` is injected into Zurg or Decypharr as needed.
    * `service_options` can override config values such as `log_level`, `port`, or `enabled`.
    * Any startup errors appear in the `errors` list.

### `GET /process/core-services`

Returns the available core services, their dependencies, and default service options (used by onboarding).

### `GET /process/dependency-graph`

Returns backend-resolved dependency relationships for a specific process, including:

* static core dependencies (with instance-scoped matching for `rclone`/`zurg`)
* inferred links from `core_service`/`core_services`
* inferred links from `wait_for_url`/`wait_for_dir` entries (including localhost port matching)
* inferred links from `wait_for_mounts` by matching required mount paths to provider service mount points
* rclone provider links (`zurg_enabled`, `decypharr_enabled`, `key_type=infinidysk`) to reflect WebDAV provider dependencies directly
* non-core hard dependency map for service-specific startup requirements (for example `riven_frontend -> riven_backend`, `zilean -> postgres`, `pgadmin -> postgres`)
* conditional startup dependencies from the backend startup ordering logic -- config-aware dependencies like `tautulli -> plex` (when plex is enabled), `bazarr -> sonarr/radarr` (when those Arrs are enabled), `prowlarr -> sonarr/radarr` (when those Arrs are enabled), `neutarr -> sonarr` (when Sonarr has `use_neutarr` enabled), etc. For instance-scoped services (`rclone`, `zurg`), conditional deps are filtered per-instance so that only the specific associated instances are shown (for example, a rclone instance with `zurg_enabled` only shows its own zurg instance, not zurg instances belonging to other rclone configurations)
* documented integration links (soft linkage, `scope=all` only) -- for example `seerr -> sonarr/radarr` request routing
* per-process status state used by the frontend dependency graph panel
* `dependency_truth_table` describing the 12 dependency signal types and whether each is treated as hard dependency vs linkage
* `signals` array on each row/edge identifying which detection signals established the relationship (for example `["core_service_map"]`, `["rclone_provider_zurg", "conditional_startup_map"]`)

#### Required Query Parameter:

* `process_name` (string)

#### Optional Query Parameter:

* `scope` (string): `runtime` (default) or `all`
    * `runtime` returns runtime/configured hard dependencies
    * `all` additionally includes soft linkage edges (for example optional Zilean integrations)

The response includes `parallel_groups` metadata describing concurrent
prerequisite/dependent stages around the selected service.

#### Example Response (shape):

```json
{
  "process_name": "Seerr Main",
  "config_key": "seerr",
  "context": { "mode": "core", "key": "seerr", "core": { "key": "seerr", "name": "Seerr", "dependencies": [] } },
  "scope": "runtime",
  "startup_order": [{ "key": "seerr", "label": "Seerr", "state": "running" }],
  "dependency_rows": [],
  "dependent_rows": [],
  "linked_outgoing_rows": [{ "process_name": "Plex Media Server", "key": "plex", "label": "Plex Media Server", "state": "running" }],
  "linked_incoming_rows": [],
  "nodes": [{ "id": "Seerr Main", "process_name": "Seerr Main", "key": "seerr", "label": "Seerr Main", "state": "running" }],
  "edges": [{ "source": "Seerr Main", "target": "Plex Media Server", "signals": ["wait_for_url"], "strength": "hard_runtime" }],
  "parallel_groups": [{ "id": "pre_core", "label": "Parallel prerequisites", "type": "parallel", "members": ["PostgreSQL", "Rclone w/ Riven"] }],
  "updated_at": "2026-02-11T18:45:00Z"
}
```

### `GET /process/optional-services`

Returns optional services. You can pass `core_service` and `optional_services` query params to tailor the list.

### `GET /process/mediastorm-initial-admin-password`

Returns mediastorm's active bootstrap credential while its first-login password file exists:

```json
{
  "available": true,
  "username": "admin",
  "password": "admin",
  "credential_kind": "default"
}
```

After the administrator changes the password, mediastorm deletes the file and the endpoint returns:

```json
{
  "available": false,
  "username": "admin",
  "password": null,
  "credential_kind": null
}
```

`credential_kind` is `default` when the file contains mediastorm's current public `admin` password
and `installation_specific` for an older generated password or an explicit
`STRMR_INITIAL_ADMIN_PASSWORD` value.

On current mediastorm builds, clients using the public default must provide a replacement
`newPassword` in the same login request. A login containing only `admin` / `admin` returns HTTP
`428` with code `password_change_required`; the replacement is committed before the first session
is created.

The endpoint uses the existing DUMB authentication dependency, accepts no caller-supplied path, and
reads only the fixed mediastorm cache credential. It refuses symlinks, non-regular files, oversized
values, and multiline values. Responses include `Cache-Control: no-store, private` and
`Pragma: no-cache`; clients must not persist the password.

DUMB checks both `initial_admin_password` and `initial_admin_password.txt` through mediastorm's
configured persistent cache directory. Clients should gate this endpoint on the
`mediastorm_initial_admin_password` capability.

## Capabilities

### `GET /process/capabilities`

Read capabilities before offering an optional workflow. The response is the authority for that running backend; the docs channel or the dashboard version alone cannot establish support.

```bash
curl -H "Authorization: Bearer $DUMB_ACCESS_TOKEN" \
  http://localhost:3005/api/process/capabilities
```

Common capability groups:

| Fields | Controls |
|---|---|
| `manual_update_check`, `configured_source_install`, `commit_sha_pinning` | Manual update checks and saved source targets |
| `auto_update_start_time`, `auto_update_mode` | Schedule anchors and report-only schedules |
| `startup_lifecycle` | Readiness-aware `GET /process/startup-status` |
| `runtime_api_log_level` | Temporary DEBUG control for the running API |
| `symlink_*` | Individual repair, manifest, job, restore, and scheduling operations |
| `postgres_migration*`, `postgres_migration_service_keys` | Guarded database migration and the supported service list |
| `metrics_history_storage`, `metrics_history_hot_activation` | History providers and live PostgreSQL activation |
| `metrics_filesystem_selection`, `metrics_network_interface_selection` | Selected filesystem and interface metrics |
| `infinidysk_migration*` | Legacy identity and namespace migration |
| `rclone_optimizer_infinidysk` | InfiniDysk generation 1 rclone optimizer |
| `mediastorm_initial_admin_password` | No-store bootstrap credential readback |
<!-- dev:start -->
| `major_update_confirmation` | [Major release warnings and exact-version confirmation](updates.md#post-processupdate-install) |
<!-- dev:end -->
<!-- dev:start -->
| `dependency_graph_aggregate`, `dependency_graph_aggregate_protocol` | [Dependency map for multiple processes](#get-processdependency-graphaggregate); protocol `1` |
| `setup_arrangements` | Retained service setup plans and action runs |
| `kometa_instances` | Create one disabled Kometa instance |
| `kometa_onboarding_instances` | Include named Kometa instances and daily times in setup |
| `setup_infinidysk_runtime_choices`, `setup_infinidysk_runtime_protocol` | Native runtime selection handoff; protocol `1` |
| `installation_backup`, `installation_backup_protocol` | Installation backup/restore; protocol `1` |
| `installation_backup_cancellation`, `installation_backup_phase_progress` | Job-specific cancellation and measured phase progress |
| `backup_storage_selection`, `backup_storage_protocol` | Registered archive destinations; protocol `1` |
| `backup_storage_shared_permissions` | Explicit shared-permissions consent per storage profile |
| `infinidysk_v2`, `infinidysk_v2_migration`, `infinidysk_v2_migration_protocol` | Native generation 2 workflow; protocol `1` |
| `infinidysk_v2_postgres` | Native generation 2 PostgreSQL conversion |
| `infinidysk_v2_async_preview` | Background migration preview with progress, cancellation and result retrieval |
| `infinidysk_v2_consumer_recovery`, `infinidysk_v2_consumer_recovery_protocol` | Retained target/consumer recovery; protocol `1` |
| `infinidysk_v2_cleanup`, `infinidysk_v2_cleanup_protocol` | Guarded v1 retirement; protocol `1` |
| `infinidysk_v2_low_space_migration`, `infinidysk_v2_external_blob_staging` | Explicit capacity-saving migration choices |
<!-- dev:end -->

Require the exact protocol advertised by the relevant workflow. Treat an absent flag as unsupported. Legacy `arr_postgres_migration*`, `nzbdav_install_info`, and `rclone_optimizer_nzbdav` aliases exist for older clients; new clients should use canonical names.

<!-- dev:start -->
Generation 2 also requires valid `api_version` SemVer at least `2.24.0`. Its runtime, mount backend, and database provider are separate choices. `infinidysk_v2_rclone_optimizer` is currently false, including when a generation 2 installation retains rclone.
<!-- dev:end -->

## Previously on this page

These section links remain available for existing bookmarks:

### Setup plans and retained runs
<!-- dev:start -->
See [Setup API](setup.md).
<!-- dev:end -->
<!-- release:start -->
The guided arrangement API is available in the development documentation.
<!-- release:end -->

### Install cache
See [install cache endpoints](updates.md#install-cache).

<span id="get-processupdate-status"></span>
<span id="get-processupdate-notices"></span>
<span id="post-processupdate-check"></span>
<span id="post-processupdate-install"></span>
<span id="post-processauto-updatereschedule"></span>

### Updates and scheduling
See [Updates and install cache API](updates.md).

### Installation backup and restore
<!-- dev:start -->
See [Installation backups API](installation-backups.md).
<!-- dev:end -->
<!-- release:start -->
Managed installation archives are available in the development documentation.
<!-- release:end -->

### Registered backup storage
<!-- dev:start -->
See [Backup storage API](backup-storage.md).
<!-- dev:end -->
<!-- release:start -->
Registered archive destinations are available in the development documentation.
<!-- release:end -->

<span id="post-processsymlink-repair"></span>
<span id="post-processsymlink-repair-async"></span>
<span id="post-processsymlink-manifestbackup"></span>
<span id="post-processsymlink-manifestbackup-async"></span>
<span id="get-processsymlink-job-status"></span>
<span id="get-processsymlink-job-latest"></span>
<span id="post-processsymlink-manifestrestore"></span>
<span id="get-processsymlink-manifestcompare"></span>
<span id="post-processsymlink-manifestrestore-async"></span>
<span id="get-processsymlink-backup-status"></span>
<span id="get-processsymlink-backup-manifests"></span>
<span id="get-processsymlink-manifest-files"></span>
<span id="post-processsymlink-backupreschedule"></span>

<span id="get-processpostgres-migrationpreflight"></span>
<span id="post-processpostgres-migrationstart"></span>
<span id="get-processpostgres-migrationstatus"></span>
<span id="get-processpostgres-migrationlatest"></span>
<span id="post-processpostgres-migrationrollback"></span>

### Symlink operations
See [Symlink operations API](symlinks.md).

### SQLite-to-PostgreSQL Migration
See [PostgreSQL migration API](postgres-migration.md).

### Rclone streaming optimizer
See [Rclone optimizer API](rclone-optimizer.md).

### InfiniDysk 2 workflows
<!-- dev:start -->
See [InfiniDysk 2 API](infinidysk-v2.md).
<!-- dev:end -->
<!-- release:start -->
Native InfiniDysk 2 support requires the development backend.
<!-- release:end -->

<span id="get-processinfinidysk-migrationstatus"></span>
<span id="post-processinfinidysk-migrationremind-later"></span>
<span id="post-processinfinidysk-migrationpreflight"></span>
<span id="get-processinfinidysk-migrationjob-status"></span>
<span id="get-processinfinidysk-migrationcleanup-preview"></span>
<span id="post-processinfinidysk-migrationcleanup"></span>
<span id="post-processinfinidysk-migrationstop-playback"></span>
<span id="post-processinfinidysk-migrationapply"></span>

### InfiniDysk migration
See [Namespace migration API](infinidysk-migration.md).

## Related pages

- [Configuration API](config.md)
- [Process router source](https://github.com/I-am-PUID-0/DUMB/blob/dev/api/routers/process.py)
