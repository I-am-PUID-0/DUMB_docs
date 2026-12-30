---
title: SQLite to PostgreSQL Migration
description: Rehearse, validate, cut over, and roll back supported DUMB services from SQLite to managed PostgreSQL with persistent backups and job status.
icon: lucide/database-backup
---

# SQLite to PostgreSQL Migration

DUMB provides a guarded tool for moving an existing supported service from SQLite to DUMB-managed PostgreSQL. Open the service page and select **Tools → Database Migration**.

<!-- dev:start -->
For InfiniDysk, this page describes the generation 1 adapter. Generation 2 uses
its separate [native PostgreSQL conversion workflow](infinidysk-v2-migration.md#native-postgresql-conversion)
after a validated fresh installation or major upgrade; the frontend selects the
tool for the active generation.

<!-- dev:end -->

This tool is deliberately separate from `postgres_enabled`. For most services,
enabling PostgreSQL directly changes the database used at the next start; it
does not copy existing SQLite data. InfiniDysk additionally blocks a direct
provider switch when an existing main SQLite database is present.

## Supported services

| Service | SQLite source | PostgreSQL target | Important note |
|---|---|---|---|
| Sonarr | `sonarr.db`, optional `logs.db` | Per-instance main/log databases | Requires Sonarr 4.0.0.615 or newer; Servarr calls migration unsupported |
| Radarr | `radarr.db`, optional `logs.db` | Per-instance main/log databases | Requires Radarr 4.1.0.6133 or newer; Servarr calls migration unsupported |
| Lidarr | `lidarr.db`, optional `logs.db` | Per-instance main/log databases | Requires Lidarr 1.1.2.2890 or newer; upstream guide is community/unsupported |
| Prowlarr | `prowlarr.db`, optional `logs.db` | Per-instance main/log databases | Upstream guide calls migration unsupported |
| Whisparr | `whisparr.db`, optional `logs.db` | Per-instance main/log databases | Follow the same guarded rehearsal and validation rules |
<!-- dev:start -->
| Cleanuparr | Required `cleanuparr.db`, `events.db` and `users.db` | One per-instance database with `data`, `events` and `users` schemas | Mandatory all-store rehearsal; native migration runs on copies; an existing target is never reset |
| Chaptarr | Active `chaptarr.db`/`readarr.db`/`audioarr.db`, required existing `cache.db`, optional `logs.db` | Separate main/log/cache databases | Explicit backend support required; `staging.db` stays local SQLite and its cold state is retained for rollback |
<!-- dev:end -->
| Bazarr | `/bazarr/data/db/bazarr.db` | `bazarr` by default | The SQLite database must have been upgraded by Bazarr 1.1.5 or newer; timestamp columns require type conversion |
| Pulsarr | `/pulsarr/data/db/pulsarr.db` | `pulsarr` by default | DUMB runs Pulsarr's migration script in staging; migration metadata tables are recreated and are not copied |
| Seerr | `/seerr/config/db/db.sqlite3` | Per-instance database | Migration metadata is recreated by Seerr and is not copied |
| AltMount | Configured `database.path` | `altmount` by default | AltMount supports both providers; DUMB validates the data-only conversion against AltMount's current schema |
| InfiniDysk | Configured main `db.sqlite` | `infinidysk` by default | Migration requires an official stable v1.2.0-or-newer runtime whose source SQLite and staged PostgreSQL schemas exactly match DUMB's supported contract; after cutover, official releases, branches, and exact commits are allowed only at or after the recorded cutover commit; only the main store moves and auxiliary stores remain SQLite |

Services that use PostgreSQL only, such as mediastorm, Riven Backend, Zilean, and Traefik Proxy Admin, do not have a SQLite source to migrate. Services without a confirmed PostgreSQL backend are not offered the tool.

<!-- dev:start -->
!!! note "Seerr media-added dates"

    Some Seerr SQLite databases contain invalid-date markers instead of a
    media-added date. DUMB imports the recognized markers as an empty date
    (`NULL`) only in Seerr's optional media-added field. The migration result
    reports how many values were converted. Valid dates, the original SQLite
    database, and its backups are not changed.

<!-- dev:end -->

<details class="geek-details" markdown="1">
<summary>Technical details: InfiniDysk 1 schema and provenance contract</summary>

!!! info "InfiniDysk migration is DUMB-managed"

    InfiniDysk v1.2.0+ upstream supports selecting PostgreSQL only for a fresh
    installation and does not provide an in-place `db.sqlite` migration.
    DUMB's guarded workflow is separate. Official v1.2.0 commit
    [`8c960ffc39fc85fdf9166aafd6cb2846878ec3c2`](https://github.com/infinidysk/infinidysk/commit/8c960ffc39fc85fdf9166aafd6cb2846878ec3c2)
    is the audited contract baseline, not a runtime pin. DUMB accepts an
    official stable v1.2.0-or-newer runtime only when the live SQLite database
    and the migration-only staged PostgreSQL database exactly match the
    same audited contract. The v1.7.3 contract covers 24 application tables,
    including setup wizard state. DUMB still accepts the exact earlier 23-table
    contracts. A missing, extra, or changed table, column, index,
    trigger, foreign key, identity, function, or migration-history entry fails
    preflight until DUMB is updated. The workflow requires a successful
    rehearsal, imports and validates only the main store, and switches
    providers only after cutover validation. `metrics.sqlite`, `warden.db`, and
    `usenet-migration.db` remain local SQLite files.

    Since InfiniDysk v1.2.6, the application writes
    [`db-contract.json`](https://www.infinidysk.com/v1/operations/postgresql/#database-contract-file-since-126)
    after each successful database migration pass. DUMB validates the
    `infinidysk-db-v1` shape, provider, exact transient-object declaration,
    top-level/main-entry agreement, and the migration count, terminal ID, and
    full-history hash recomputed from the live SQLite database. It repeats the
    provider and history checks against the isolated PostgreSQL target after
    schema staging. A present but malformed, stale, unsafe, or mismatched file
    blocks migration. A missing file remains a non-blocking warning for
    pre-v1.2.6 compatibility, but DUMB still requires all of its existing exact
    audited schema, migration-history, catalog, key, and full-row checks.
    `db-contract.json` proves provenance; it does not authorize a database
    history that DUMB has not audited.

    A successful cutover records the full InfiniDysk commit as the PostgreSQL
    runtime floor. Later official release tags, branch heads, and exact commit
    pins are accepted only when GitHub proves that their resolved commit is the
    recorded cutover commit or one of its descendants. Older, diverged, and
    unverifiable targets fail before DUMB saves the source change or launches
    InfiniDysk.

</details>

!!! warning "The cutover commit becomes the minimum InfiniDysk revision"

    The runtime installed when cutover begins becomes the permanent minimum
    revision for that PostgreSQL deployment. DUMB will not install a release,
    branch head, or exact commit that predates or diverges from it. Running an
    older build requires first using the guarded rollback to restore SQLite;
    later PostgreSQL writes are not copied back into the SQLite snapshot.

    If a legacy installation still needs either NzbDAV-to-InfiniDysk identity
    migration or the optional full namespace migration, complete that before
    selecting PostgreSQL or starting the database-migration workflow. DUMB
    blocks every namespace mode once PostgreSQL is selected: the full path
    rewrites the SQLite main store, while an identity rename would disconnect
    guarded rollback job lookup.

<!-- dev:start -->
## Chaptarr main, cache, and local staging

Chaptarr's supported adapter is separate from the Servarr assistance disclaimer. It is offered only when the backend explicitly includes `chaptarr` in its migration service list and returns the required cache-migration/rehearsal contract. Older generic PostgreSQL capabilities do not opt it in.

Review **three** native PostgreSQL targets: main, logs, and cache. Main and existing cache data migrate together; cache is not an optional discard. The existing **Migrate the service log database too** checkbox controls only old diagnostic log entries. Without it, the PostgreSQL log target starts fresh. A positively absent cache file is distinct from unknown/unreadable source state; the native PostgreSQL cache target is still initialized.

The panel also identifies the local SQLite stores retained after cutover. Chaptarr always keeps `staging.db` local, and its first PostgreSQL startup can move cache state out of that store. The migration therefore preserves its cold state with the configuration backup for guarded rollback; it does not claim that every live SQLite file remains untouched. Keep a verified independent backup of the complete Chaptarr native directory.

During rehearsal, DUMB reports the current SQLite store and page counts. For databases in WAL mode, the backup reads a consistent snapshot while Chaptarr continues writing. Allow space for WAL growth, the recovery snapshots, and a private temporary import copy on the controller. If backup progress stops for two minutes, DUMB aborts on the next backup callback. Check free space and database activity before retrying; do not start a second rehearsal while the first is running.

Rehearsal must validate the exact runtime, SQLite schema set, and all three PostgreSQL target names before cutover. Changing those inputs requires a fresh rehearsal, not reuse of an older green result. All three final targets must be absent: Chaptarr refuses existing databases, including empty ones, and creates new owned targets instead of resetting or dropping existing databases. The Chaptarr acknowledgement authorizes creation; the existing typed confirmation and backup acknowledgement remain required. There is no cache-opt-out request flag.

After cutover, check books, files, profiles, queues/conversions, acquisition connections, and Audiobookshelf handoff. Continue backing up local staging/configuration as well as PostgreSQL. A failure before final PostgreSQL application launch may restore SQLite automatically. Once launch has been attempted, DUMB holds the service stopped with PostgreSQL copies and cold recovery proof for explicit typed rollback or manual review, rather than silently dropping possible new writes through automatic fallback. Guarded rollback restores cold local state but does not merge later PostgreSQL or local queue/staging writes; it does not undo media-file operations.

See [Chaptarr's provider and migration guide](../services/optional/chaptarr.md#postgresql-and-guarded-sqlite-migration) for fresh-install settings and the step-by-step review.
<!-- dev:end -->

## What DUMB automates

The workflow:

1. Confirms that the service is enabled, still configured for SQLite, and has a healthy SQLite source.
2. Verifies PostgreSQL connectivity, database-creation privileges, and storage for staging plus backups.
3. Creates consistent SQLite backups with SQLite's backup API and verifies each copy.
4. Lets the service create its current schema in isolated PostgreSQL staging databases. For InfiniDysk, DUMB runs only the installed v1 backend's `--db-migration` maintenance command with an isolated configuration path; it never boots the normal application against staging.
5. Imports data into that schema, converts values according to PostgreSQL target types, resets sequences, and compares every imported table's row count.
6. For cutover, clones the validated application schema into the named production databases, imports a fresh cold snapshot, and enables `postgres_enabled` only after validation succeeds.
7. Restores the saved application configuration and SQLite mode automatically if cutover fails.

Jobs and backups remain in the original compatibility location:

```text
/config/arr-postgres-migration/
├── jobs/
└── backups/
```

Existing Sonarr/Radarr job history and rollback backups therefore remain visible after upgrading. DUMB never deletes the source SQLite database.

<!-- dev:start -->
### Automatic handling of orphaned records

SQLite can retain a record after another record it refers to has been deleted.
PostgreSQL may reject that relationship because its foreign-key constraints are
stricter. DUMB handles these orphaned records as part of migration; users do not
need to edit the production SQLite database first.

DUMB inspects the application's PostgreSQL foreign keys across the imported
tables, rather than applying a service-specific or narrator-link exception. It
keeps the complete original snapshot for recovery and prepares a separate import
copy. Orphaned records are excluded from that copy, along with any records that
would become orphaned as a result, until the remaining relationships are valid.
The live SQLite source and original snapshot are not changed by this step. The
original snapshot retains every excluded record; DUMB does not invent missing
parent records or weaken PostgreSQL constraints to make the import pass.

The rehearsal and cutover results report affected tables and how many records
were quarantined from the import. Review those counts before confirming cutover:
the excluded records remain recoverable in the complete SQLite backup but are
not part of the application's active PostgreSQL data. A passed rehearsal does
not switch the provider or authorize cutover automatically.

DUMB validates the retained import and accounts for every quarantined row. For
an import with quarantined records, it compares the remaining counts and full
contents, record keys, foreign keys, and sequences. This is not a general repair
for arbitrary database corruption. An incompatible schema, missing table or
column, or foreign-key comparison that DUMB cannot safely reproduce stops the
job with its recovery evidence intact rather than guessing or requesting manual
production SQL edits.

<!-- dev:end -->

!!! warning "Keep an independent backup"

    DUMB's job-specific recovery bundle is not a substitute for a verified
    backup stored outside the managed migration paths. For InfiniDysk, back up
    its complete configuration directory before rehearsal or cutover.

## Recommended flow

A rehearsal and a cutover are separate jobs. Keep the backup until the application has been checked:

```mermaid
flowchart TD
    accTitle: Rehearse before database cutover
    accDescr: Back up, pass preflight and rehearsal, then explicitly cut over and validate the application. Failed jobs require recovery review.
    Backup["Keep an independent application backup"] --> Preflight["Run preflight"]
    Preflight --> Checks{"Checks allow migration?"}
    Checks -->|No| Resolve["Resolve the reported blocker"]
    Resolve --> Preflight
    Checks -->|Yes| Rehearse["Run rehearsal and wait for a passed result"]
    Rehearse --> Confirm["Review downtime and confirm guarded cutover"]
    Confirm --> Result{"Cutover completed?"}
    Result -->|No| Recover["Preserve the job and follow its recovery action"]
    Result -->|Yes| Validate["Check application data, integrations and playback"]
    Validate --> Retain["Retain SQLite backup and test PostgreSQL backups"]
```

Plan downtime for cutover and keep a tested independent backup. Rehearsal verifies a staged conversion; it does not switch the application. After cutover, validate real application behavior before accepting PostgreSQL as the working provider.

### 1. Run preflight

Open **Database Migration** on the service page and review every check. A failure blocks the job. A warning requires review but may be expected, such as a version that cannot be detected or a target database that already contains data.

The panel shows the latest persisted job for the current service, including its service name and start time. Historical failed or completed jobs remain visible after navigation and restarts; opening a panel or running preflight does not start a migration.

Preflight does not change the service configuration.

<!-- docs:visual scenario=postgres-migration type=image -->

If preflight reports a recovered or incompatible source database, stop here. Preserve the original, recovered copy, and independent backup; removing a reported table does not prove the application data is sound. Resolve the reported issue before rehearsal.

<details class="geek-details" markdown="1">
<summary>Technical details: source schema, search paths, and recovered SQLite databases</summary>

#### Source schema and recovered databases

DUMB imports columns by name, so differing column order is supported. The source must still be compatible with the installed application's PostgreSQL schema. Imports, table resets, and validation address the application tables explicitly in PostgreSQL's `public` schema. Before truncating those tables, DUMB checks that the source tables and importable columns exist in that schema. A missing-column error identifies the affected table and columns.

The application must also resolve its unqualified table names to those same `public` tables. If the database role's `search_path` selects a same-name table in another schema or hides the `public` table, DUMB blocks import before truncation and reports the mismatch. This check leaves role and server settings unchanged; review the application's database configuration before retrying.

Preflight blocks the default SQLite recovery table `lost_and_found` in the main database and reports a warning when it appears in an optional Arr log database. Import also rejects it if that database is selected. Preserve the original database, recovered copy, unassigned rows, and an independent backup while investigating. Removing the artifact alone does not validate the recovered application data.

[SQLite recovery](https://www.sqlite.org/recovery.html) can alter values and types or move content between tables. Its recovery-table name can also be customized, so the default-name check does not identify every recovery result. A successful `quick_check` does not prove that application values or types are correct. Reconcile recovered data on a separate copy, let the application complete its own SQLite upgrades, and validate its important objects before repeating the PostgreSQL rehearsal.

For a schema or type failure, review the persisted job's error and detailed progress. Useful diagnostic information includes the affected table and column names, SQLite `PRAGMA table_info` column types, PostgreSQL `information_schema.columns` types and schema names, and `search_path`. Share schema metadata and the error message while keeping database rows and credentials private.

<!-- dev:start -->
#### Seerr unavailable media-added dates

The Seerr adapter recognizes the exact TypeORM markers
`NaN-NaN-NaN NaN:NaN:NaN.NaN` and `0NaN-aN-aN aN:aN:aN.NaN` in
`media.mediaAddedAt`. It substitutes `NULL` in the imported value only when the
application-created PostgreSQL column is a timestamp and permits `NULL`.
Existing `NULL` values remain unchanged. This is not a general invalid-date
repair: other malformed values, required date columns, and other services do not
receive this substitution. Keep the normal rehearsal and validation steps.

<!-- dev:end -->
</details>

### 2. Run a rehearsal

Choose **Rehearsal**, review the acknowledgements and displayed confirmation, then select **Run rehearsal**. Wait for **Rehearsal passed — ready for PostgreSQL cutover** before continuing. If it fails, preserve its job/backups and inspect the reported error rather than enabling PostgreSQL directly.

Rehearsal is required before dmbdb enables cutover. It:

- takes a consistent SQLite snapshot;
- lets the service initialize isolated PostgreSQL staging databases;
- leaves InfiniDysk on its existing SQLite runtime throughout the rehearsal (a running instance stays running and a stopped instance stays stopped);
- performs the longer import against staging;
- validates all table counts and selected high-value tables; and
- removes the staging databases.

Other supported services may need a short schema-bootstrap interruption. InfiniDysk uses its migration-only maintenance command instead because its normal v1 runtime starts background cleanup and integration services. Do not restart DUMB or manually start/stop the service while a job is active.

Closing the migration popup does not cancel an active job. dmbdb asks for confirmation, then keeps a **Database migration running in the background** indicator on the service page with current progress and an **Open progress** action. For InfiniDysk, the 99% `finalizing` stage remains active while DUMB writes the durable PostgreSQL cutover authorization; the indicator and polling remain in place until the backend publishes a terminal result. Reopen the panel at any time to resume the detailed event view. Do not restart the DUMB API or container while the job is active.

When a guarded cutover finishes, the panel displays **Migration completed successfully — PostgreSQL cutover is complete**. If it finishes while the popup is closed, the service page replaces the running indicator with a dismissible completion notice. This confirms that DUMB imported and validated the snapshot and switched the database configuration; still verify service health, application data, and integrations afterward.

When validation succeeds, the panel displays **Rehearsal passed — ready for PostgreSQL cutover** and automatically selects **Cut over to PostgreSQL**. The service is still using SQLite at this point. Review the safeguards, enter the confirmation text again, and click **Start guarded cutover** to perform the actual switch.

<!-- dev:start -->
If the result reports quarantined orphaned records, review the affected-table
counts as part of that decision. DUMB has preserved those records in the original
SQLite snapshot and handled their exclusion from the import copy automatically;
do not delete them from the live database to repeat the migration. Cutover takes
a fresh snapshot and repeats the same checks and handling.
<!-- dev:end -->

### 3. Run guarded cutover

Cutover stops the service, creates a fresh cold backup, resets the named PostgreSQL target databases, imports and validates the snapshot, switches the application configuration, and starts the service when it was running before the job. InfiniDysk cutover is stricter: the SQLite service must already be running with healthy `/health` and `/ready` responses, and DUMB requires the PostgreSQL service to remain healthy after restart before declaring success.

<!-- dev:start -->
Chaptarr is an exception to target reset: its three final PostgreSQL databases must not already exist. Cutover creates new owned targets from the verified schema templates; it never resets or drops an existing target, even one that is empty.
<!-- dev:end -->

Downtime depends mainly on SQLite size and storage speed.

### 4. Validate the application

Check the service's important objects and integrations, then perform a harmless write such as saving an unchanged setting. For an Arr, verify libraries, files, root folders, profiles, indexers, download clients, and history. For Bazarr, verify shows/movies, providers, history, and subtitle searches. For request services, verify users, requests, settings, and integrations.

For InfiniDysk, verify its UI plus provider, queue, and history state; confirm
WebDAV or rclone access and Arr category/download-client behavior; and test
representative playback and seeking. Confirm `metrics.sqlite`, `warden.db`,
and `usenet-migration.db` remain healthy local files.

Keep the SQLite backup until PostgreSQL and its
[backup schedule](../faq/pgadmin.md#example-scheduled-backups-with-pgagent) have
been proven with a test restore.

## Arr log databases are optional

The five Arr services have a separate `logs.db`. Leave **Migrate the service log database too** disabled unless old application log entries matter. The main database already contains application configuration, library state, and history; starting fresh for diagnostic logs shortens cutover.

The option is hidden for Bazarr, Pulsarr, Seerr, AltMount, and InfiniDysk because they have one migrated main SQLite database.

<!-- dev:start -->
Chaptarr also offers optional migration of old diagnostic logs, but its cache store is separate and always included when present. Leaving log migration disabled does not authorize dropping Chaptarr cache data. Its local staging store remains SQLite.
<!-- dev:end -->

## If an import reports an identity-column error

Radarr can report `SQLSTATE 428C9` or `cannot insert a non-DEFAULT value into
column "Id"`, for example in `public.AlternativeTitles`, when its PostgreSQL
schema requires explicit handling of generated record IDs. Use an updated DUMB
build with the identity-column import fix. Migration must preserve the existing
IDs without weakening the application's schema.

Keep SQLite and all backups. A failed PostgreSQL target may contain partial
rows. Reopen **Database Migration**, review the failed job and any offered
recovery action, then repeat preflight and rehearsal before guarded cutover.
Do not regenerate IDs, manually truncate target tables or change native column
definitions to bypass the failure.

## Rollback behavior

For a completed cutover, the panel can restore the preserved application configuration, set `postgres_enabled: false`, and restart against the preserved SQLite state.

For InfiniDysk, rollback restores only the preserved main `db.sqlite` state;
the three auxiliary SQLite stores never move. DUMB blocks directly toggling
`postgres_enabled` off after a guarded cutover; use the migration job's
explicit rollback action so the preserved source is validated before restart.

!!! warning "Rollback is not reverse migration"
    Changes written after PostgreSQL cutover are not copied into SQLite. Roll back promptly if validation fails. A later rollback can lose settings, library changes, history, requests, or other PostgreSQL writes.

An active database-migration job is marked `interrupted` if the DUMB API
restarts. Do not toggle `postgres_enabled`, replace `db.sqlite`, or restore the
whole backup bundle manually. Reopen **Database Migration** and use the guarded
rollback action whenever the job exposes it. For InfiniDysk, an interrupted,
failed, or `rollback_failed` result remains visible as a red service-page
recovery banner after the popup closes or the page reloads. The banner reopens
the persisted job and does not disappear merely because background polling
reached a terminal error.

A terminal `rollback_failed` result has two distinct recovery meanings:

- `rollback.retry_safe: true` means DUMB stopped before changing saved data.
  The guarded rollback remains available and may be retried after fixing the
  reported blocker.
- `rollback.retry_safe: false` means rollback had already started changing
  state. DUMB treats this as manual-attention recovery and freezes InfiniDysk
  lifecycle/provider changes. Review the private job evidence and the precise
  failed recovery surface before taking a targeted action; do not blindly
  restore the complete bundle or force the provider toggle.

## PostgreSQL backups after migration

Application-native backups generally do not contain PostgreSQL data. Configure
scheduled `pg_dump` backups for every migrated database by following the
[pgAdmin and pgAgent example](../faq/pgadmin.md#example-scheduled-backups-with-pgagent),
including retention and restore testing. Also protect the mounted data
directory's `postgres` subtree (container path `/data/postgres`, service path
`/postgres_data`) with the normal backup plan.

For InfiniDysk, also retain an independent filesystem backup of its complete
configuration directory so the auxiliary SQLite stores, blobs, `session.key`,
and other local state are protected alongside the PostgreSQL logical backup.

## Upstream references

- [Sonarr PostgreSQL setup](https://wiki.servarr.com/en/sonarr/postgres-setup)
- [Radarr PostgreSQL setup](https://wiki.servarr.com/radarr/postgres-setup)
- [Lidarr PostgreSQL setup](https://wiki.servarr.com/lidarr/postgres-setup)
- [Prowlarr PostgreSQL setup](https://wiki.servarr.com/prowlarr/postgres-setup)
- [Whisparr PostgreSQL setup](https://wiki.servarr.com/whisparr/postgres-setup)
- [Bazarr PostgreSQL database](https://wiki.bazarr.media/Additional-Configuration/PostgreSQL-Database/)
- [Pulsarr SQLite-to-PostgreSQL migration](https://jamcalli.github.io/Pulsarr/docs/installation/postgres-migration)
- [Seerr database configuration and migration](https://docs.seerr.dev/extending-seerr/database-config/)
- [InfiniDysk PostgreSQL guide](https://www.infinidysk.com/v1/operations/postgresql/)
- [InfiniDysk native migration tracking issue #1012](https://github.com/infinidysk/infinidysk/issues/1012)

<!-- dev:start -->
## Cleanuparr three-store scope

Cleanuparr moves application settings (`cleanuparr.db`), event history (`events.db`) and authentication (`users.db`) together into one PostgreSQL database with `data`, `events` and `users` schemas. Preflight must identify all three stores and the exact target. Rehearse first; changing the runtime, source or target requires another rehearsal. The guarded adapter runs the native migrator on copies and refuses an existing destination instead of resetting it.

The dashboard requires an explicit backend scope capability before offering this operation. There is no option to discard events or user accounts. For a fresh installation only, `postgres_enabled` can select PostgreSQL directly; existing SQLite state requires the migration workflow. See [the Cleanuparr service guide](../services/core/cleanuparr.md#postgresql).
<!-- dev:end -->
