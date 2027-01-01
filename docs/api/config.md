---
title: Configuration API
description: Read effective DUMB settings, validate and persist configuration updates, edit native service files, and inspect onboarding and embedded UI routes.
icon: lucide/settings
---

# Configuration API

Read and update DUMB's effective configuration, inspect its schema, or work with an application's native configuration file. These are different surfaces: a change to DUMB settings does not necessarily apply every native application change immediately.

<details class="geek-details" markdown="1">
<summary>Choose the configuration surface</summary>

DUMB configuration and an application's native file are separate surfaces. Persistence is an explicit part of the DUMB configuration update.

```mermaid
flowchart TD
    Task["What are you changing?"] --> DUMB["DUMB service or global settings"]
    Task --> Native["Application-native configuration file"]
    DUMB --> Schema["Inspect GET /config/schema"]
    Schema --> Update["POST /config with updates"]
    Update --> Memory["Update loaded configuration"]
    Update --> Persist{"Persist requested?"}
    Persist -->|Yes| Disk["Save configuration to disk"]
    Native --> File["POST /config/service-config"]
    File --> Review["Review the application's apply or restart requirements"]
```

</details>

## Choose the right surface

| Task | Endpoint |
|---|---|
| Read effective DUMB configuration | `GET /config` |
| Update a DUMB service or global settings | `POST /config` |
| Inspect the supported schema | `GET /config/schema` |
| Read or edit a native application config | `POST /config/service-config` |
| Inspect embedded UI routes | `GET /config/service-ui` |

Paths are backend-native. Add `/api` through the dashboard gateway and include a bearer token when authentication is enabled. Configuration responses can contain credentials; treat them as private.

## Endpoints

### `GET /config`
Returns the currently loaded in-memory configuration. You can optionally pass `process_name` to fetch a single service block.

Example:
```bash
curl http://localhost:3005/api/config
```

### `POST /config`
Updates config in memory. When `process_name` is provided, it updates only that service block and can optionally persist to disk. Without `process_name`, it performs a global update.

<!-- dev:start -->
DUMB validates the requested keys before applying a service update. If the configuration changed during validation, reload it before retrying. A failed save restores the previous in-memory settings for this update.
<!-- dev:end -->

**Request Body:**
```json
{
  "process_name": "Riven Backend",
  "updates": {
    "log_level": "DEBUG"
  },
  "persist": true
}
```

Example:
```bash
curl -X POST http://localhost:3005/api/config \
  -H "Content-Type: application/json" \
  -d '{"process_name":"Riven Backend","updates":{"log_level":"DEBUG"},"persist":true}'
```

### `GET /config/schema`
Returns the JSON schema used for config validation.

Example:
```bash
curl http://localhost:3005/api/config/schema
```

### `POST /config/process-config/schema`
Returns the config schema subtree for a specific `process_name`.

**Request Body:**
```json
{
  "process_name": "Riven Backend"
}
```

Example:
```bash
curl -X POST http://localhost:3005/api/config/process-config/schema \
  -H "Content-Type: application/json" \
  -d '{"process_name":"Riven Backend"}'
```

### `POST /config/service-config`
Reads or updates a service-specific config file (JSON/YAML/CONF/Python/XML). If `updates` is omitted, the raw config is returned.

**Request Body:**
```json
{
  "service_name": "Zurg w/ RealDebrid",
  "updates": ""
}
```

Example:
```bash
curl -X POST http://localhost:3005/api/config/service-config \
  -H "Content-Type: application/json" \
  -d '{"service_name":"Zurg w/ RealDebrid"}'
```

### `GET /config/service-ui-map`

Returns the sanitized embedded-UI route name to backend `config_key` mapping used by the dmbdb proxy. Clients should treat this endpoint as the source of truth and use their local service-type fallback only when startup authentication prevents the map from loading.

```json
{
  "altmount": "altmount",
  "traefik_proxy_admin": "traefik_proxy_admin"
}
```

### `GET /config/service-ui`
Returns a list of enabled services with UI ports, proxied paths, and the current service UI toggle state. The list is dynamic and only includes services that are enabled and expose a UI.

**Response:**
```json
{
  "enabled": true,
  "services": [
    {
      "name": "Riven Frontend",
      "port": 3000,
      "path": "/service/ui/riven_frontend"
    },
    {
      "name": "pgAdmin 4",
      "port": 5050,
      "path": "/service/ui/pgadmin"
    },
    {
      "name": "AltMount",
      "port": 8088,
      "path": "/service/ui/altmount"
    },
    {
      "name": "Traefik Proxy Admin",
      "port": 3004,
      "path": "/service/ui/traefik_proxy_admin"
    }
  ]
}
```

### `POST /config/service-ui`
Enables or disables the embedded service UI feature. When enabled, DUMB writes Traefik routes for service UIs under `/service/ui/<service>` and the DUMB frontend can embed those routes through iframe-aware `/ui/<service>` paths.

<!-- dev:start -->
A rejected Traefik stop prevents the toggle. If setup, startup or persistence fails, DUMB restores the previous setting and attempts to recover the previous running state. Check Traefik and its logs before retrying a failed change.
<!-- dev:end -->

**Request Body:**
```json
{
  "enabled": true
}
```

**Response:**
```json
{
  "enabled": true,
  "services": [],
  "traefik_config": "/config/traefik/dynamic/services.yaml"
}
```

### `GET /config/onboarding-status`
Returns whether onboarding is required.

### `POST /config/onboarding-completed`
Marks onboarding as complete.

### `POST /config/reset-onboarding`
Resets onboarding to incomplete.

## Validation and persistence

Updates are validated against DUMB's schema. Service updates can be kept in memory with `persist: false`; they still change effective settings and are not a dry-run preview. A restart discards an unpersisted change. Global updates follow the route's persistence behavior; review the response rather than treating every config request as an inspection.

When native application settings are regenerated during service setup, DUMB-owned fields may be reconciled again. Use the application's own UI for fields its service guide leaves operator-managed.

<!-- dev:start -->
Persisting supported settings uses the same [file access checks](../features/configuration.md#verify-access-to-managed-settings) as dashboard saves. If a write fails, check the target's identity, mount and service-account access before retrying. Do not upload secret file contents to diagnose an access error.
<!-- dev:end -->

<!-- dev:start -->
## Service policy API

Supporting backends advertise `service_policies: true` and
`service_policies_protocol: 1`. Use this scoped API for the
[central policy editor](../frontend/settings.md#service-policies), rather than
round-tripping a full configuration snapshot through `POST /config`.
Paths below are backend-native; the dashboard gateway adds `/api`.

### `GET /config/service-policies`

Returns protocol `1`, an opaque `context_id`, global restart `defaults`, and a
`services` list. Each row identifies the exact `process_name`, service key and
instance, its enabled state, known policy values, supported fields, constraints
and an opaque `revision`. It does not return credentials, environment variables
or arbitrary application configuration. Responses are private and not cacheable.

### `PATCH /config/service-policies`

Fetch first and replace the example revision with the selected row's current
`revision`. Send only edited fields and explicit `persist: true`:

```json
{
  "process_name": "Sonarr",
  "expected_revision": "COPY_THE_SELECTED_ROW_REVISION_FROM_GET",
  "changes": {
    "auto_update": {
      "enabled": true,
      "mode": "check_only",
      "interval_hours": 24,
      "start_time": "04:00"
    }
  },
  "persist": true
}
```

Supported groups are `auto_update`, `auto_restart` and `logging`, according to
that row's support flags. Update mode is `check_only` or `install`; start time is
controller-local `HH:MM`. Restart `enabled` selects that service independently
of the global master switch. `auto_restart.overrides` is a per-field delta:
`null` removes one explicit override, omitted fields are preserved, and `{}`
does not clear the other overrides. Logging accepts only the fields supported
for that service.

Global restart defaults use a separate request with
`expected_defaults_revision`, a `defaults` object containing only changed
default fields, and `persist: true`; do not combine it with a service edit.

A successful PATCH returns the full current snapshot plus `effects` and any
`warnings`. A saved policy can require a scheduling retry; this is not an
installation failure or permission to install immediately. A revision-bound
no-op update delta can retry applying that saved schedule. Policy saves do not
start, stop, enable or install services, reset source pins, or persist unrelated
temporary configuration. Disabled-service update policies wait for a later start;
logging changes may require a separate restart.

Stale revisions, ambiguous case-insensitive service names and migration holds
return `409`. Reload and review before retrying, including after a controller
restart or replacement. Invalid or unsupported policy fields are rejected;
request bodies are bounded to 32 KiB. A `503` persistence error may mean disk
commit could not be confirmed: reload saved state rather than blindly replaying
the previous request. No legacy full-config write is an automatic fallback.
<!-- dev:end -->

## Related Pages
- [Services Overview](../services/index.md)
- [Logs](logs.md)
