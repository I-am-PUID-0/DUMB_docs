---
title: PostgreSQL migration API
description: Preflight, rehearse, apply, monitor, or roll back a supported DUMB-managed application migration from SQLite to PostgreSQL.
icon: lucide/code
---

# PostgreSQL migration API

Endpoint paths below are backend-native. Add `/api` when using the dashboard gateway, for example `http://localhost:3005/api/process/capabilities`.

<details class="geek-details" markdown="1">
<summary>Database migration and recovery</summary>

The preflight is an inspection. The migration starts only after its requirements are satisfied; retain the reported recovery information until the result is verified.

```mermaid
flowchart TD
    Preflight["GET PostgreSQL migration preflight"] --> Review["Review eligibility, paths and backup requirements"]
    Review --> Start["POST migration start"]
    Start --> Poll["GET migration status"]
    Poll --> Result{"Migration result"}
    Result -->|Completed| Verify["Verify the application and database"]
    Result -->|Needs recovery| Rollback["Review the retained state and rollback route"]
```

</details>

## SQLite-to-PostgreSQL Migration

These endpoints power the guarded migration workflow for Sonarr, Radarr,
Lidarr, Prowlarr, Whisparr, Bazarr, Pulsarr, Seerr, AltMount, and InfiniDysk.
See [SQLite to PostgreSQL Migration](../features/arr-postgres-migration.md) for
operator guidance and service-specific limitations.

### `GET /process/postgres-migration/preflight`

Query parameter: `process_name`.

Returns non-mutating SQLite integrity, detected application version when available, PostgreSQL connectivity/role, target database, and backup-space checks. `ready` is false when any blocking check fails. The response never includes the PostgreSQL password. `supports_log_migration` tells clients whether to offer the separate Arr log-database option.

For InfiniDysk, this is a DUMB-managed migration adapter; upstream still
supports PostgreSQL selection only for fresh installs. The adapter accepts an
official stable v1.2.0-or-newer runtime only when the source SQLite database and
migration-only staged PostgreSQL database exactly match DUMB's supported
contract. InfiniDysk v1.7.3 adds a 24-table contract alongside the 23-table
v1.2.0, v1.2.3 and v1.2.5 contracts. The staged target must match the source
contract before DUMB clears any application table. Missing,
extra, or changed schema objects or migration-history entries
make `ready` false until DUMB is updated. It migrates only the main `db.sqlite`;
`metrics.sqlite`, `warden.db`, and
`usenet-migration.db` remain SQLite, and `supports_log_migration` is false.
Any pending compatibility or full namespace migration must complete before
PostgreSQL is selected or this workflow starts.

InfiniDysk v1.2.6+ also returns an `infinidysk_database_contract_file` preflight
check. DUMB validates `infinidysk-db-v1`, the main provider, declared transient
objects, mirrored main fields, and a migration-history count, terminal ID, and
hash recomputed from the live SQLite database. A present invalid or stale file
makes `ready` false. A missing file is a warning for older releases and does not
replace the existing audited schema checks. Rehearsal/cutover binds the verified
source contract fingerprint and requires the isolated PostgreSQL staging pass to
emit a valid PostgreSQL contract before the rehearsal can authorize cutover.
Unknown migration histories remain blocked even when their file is internally
consistent.

Successful cutover authorization records the exact runtime commit. Subsequent
official release, branch, or exact-commit selections are accepted only when the
resolved commit equals or descends from that recorded cutover commit. Older,
diverged, and unverifiable targets are rejected before configuration is saved
or InfiniDysk starts.

### `POST /process/postgres-migration/start`

Queues a persisted rehearsal or cutover job.

```json
{
  "process_name": "Sonarr InfiniDysk",
  "mode": "rehearsal",
  "include_logs": false,
  "confirmation": "MIGRATE Sonarr InfiniDysk",
  "acknowledge_unsupported": true,
  "acknowledge_backup": true,
  "acknowledge_target_reset": true
}
```

`mode` must be `rehearsal` or `cutover`. The backend requires every acknowledgement and exact confirmation text. Jobs and detailed stage events persist under `/config/arr-postgres-migration/jobs`.

<!-- dev:start -->
### Chaptarr provider scope

Clients must require `postgres_migration: true`, `chaptarr_postgres_migration_scope_review: true`, and an explicit `chaptarr` entry in `postgres_migration_service_keys`; do not add it to the older fallback list. Chaptarr preflight returns:

| Field | Contract |
|---|---|
| `supports_cache_migration` | `true` for the supported adapter |
| `cache_migration_required` | `true`; existing cache data is not an optional discard |
| `rehearsal_required` | `true`; runtime, SQLite schema set, and target identities must match |
| `postgres.main_database`, `postgres.log_database`, `postgres.cache_database` | All three native target names |
| `sqlite.main`, `sqlite.log`, `sqlite.cache`, `sqlite.staging` | Source entries including `path`, `exists`, `bytes`, and `display_size` |
| `preserved_sqlite_stores` | Array of local path strings, including the local `staging.db` path |
| `migration_notice` | Backend-provided scope/recovery explanation for display as text |

Treat missing required-cache flags or target names as an incompatible preflight, not authorization for a two-database migration. Unknown sizes must remain unknown; `exists: false` explicitly reports an absent file and is not interchangeable with unavailable observations.

Chaptarr start requests additionally require `acknowledge_chaptarr_scope: true`. This protocol acknowledgement is sent only after the client has displayed a complete cache/three-target/local-staging review; it is not a cache opt-out or another checkbox. An older client that submits only the two-database review is rejected before queueing. Omit this field entirely for other services so their existing strict request models and payloads remain compatible.

The legacy `acknowledge_target_reset: true` field authorizes Chaptarr's creation of new owned targets, not resetting existing databases: all three final targets must be absent, including empty databases. The Chaptarr adapter uses schema-template creation and never drops or resets an existing target. `include_logs` controls old diagnostic log entries; there is no cache-discard flag. Main and existing cache data are included, all three native PostgreSQL targets are initialized, and `staging.db` remains local SQLite. The manager preserves its cold recovery state because first PostgreSQL startup may move staging cache data.

A failure before the final PostgreSQL launch may restore SQLite automatically. After launch is attempted, a failed job retains PostgreSQL copies/cold proof and keeps the service stopped; clients must show its failed/recovery state and existing guarded rollback action rather than claim automatic fallback. Explicit typed rollback restores saved configuration/cold local state, but does not merge later PostgreSQL or local staging/queue writes and does not undo media-file operations.

See [Chaptarr operator guidance](../services/optional/chaptarr.md#postgresql-and-guarded-sqlite-migration). This contract does not make another application's adapter valid for Chaptarr or qualify arbitrary future native schemas.
<!-- dev:end -->

### `GET /process/postgres-migration/status`

Query parameter: `job_id`.

Returns stage, percentage, recent detailed events, result counts, errors, and rollback state for one job. Active statuses are `queued`, `running`, `finalizing`, and `rolling_back`. InfiniDysk uses `finalizing` at 99% while DUMB persists the controller-owned cutover authorization; clients must continue polling and must not offer rollback until a terminal status is returned.

### `GET /process/postgres-migration/latest`

Query parameter: `process_name`.

Returns the most recently updated migration job for that service so dmbdb can resume visibility after navigation or refresh.

### `POST /process/postgres-migration/rollback`

```json
{
  "job_id": "example-job-id",
  "confirmation": "ROLLBACK Sonarr InfiniDysk"
}
```

Restores the job's preserved application configuration when applicable,
persists `postgres_enabled: false`, and restarts the service against SQLite
when it was running. This does not reverse-copy changes made after PostgreSQL
cutover. For InfiniDysk, rollback restores the preserved main SQLite state;
the three auxiliary SQLite stores were never migrated.

Do not manually toggle the provider or restore the whole job bundle after an
interruption or rollback error. Use this guarded rollback route when the job
advertises `rollback_available`. For `status: rollback_failed`,
`rollback.retry_safe: true` means no saved-data mutation began and the guarded
rollback may be retried; `false` is an attention-required state that freezes
InfiniDysk lifecycle/provider changes until the precise failed recovery surface
is reviewed.

The former `/process/arr-postgres-migration/*` paths remain available as hidden compatibility aliases for older dmbdb clients and existing Sonarr/Radarr deployments.
