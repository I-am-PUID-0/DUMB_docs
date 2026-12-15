---
development_only: true
title: Cleanuparr
description: Configure Cleanuparr searches and download cleanup in DUMB, connect selected Arr instances automatically, migrate from NeutArr, and move SQLite state to PostgreSQL.
icon: lucide/list-restart
---

# Cleanuparr

[Cleanuparr](https://github.com/Cleanuparr/Cleanuparr) searches for missing media and upgrades through **Seeker**, and provides separate download-cleanup features. DUMB manages its installation, updates, processes, persistent state and embedded interface. It is disabled by default.

New DUMB onboarding offers Cleanuparr in place of NeutArr. Existing NeutArr instances remain available and are never converted automatically. Older backends retain their existing NeutArr onboarding options until upgraded.

## First setup

1. Select **Cleanuparr** in onboarding, or enable a Cleanuparr instance in DUMB configuration. Guided setup can create separate Debrid and Usenet automation instances.
2. Select only the Arr instances to manage. DUMB's `use_cleanuparr` option opts an Arr into automatic connection setup; existing `use_neutarr` selections do not silently become Cleanuparr selections.
3. Start the chosen services and follow the saved setup checklist. DUMB prepares supported selected Arr and managed download-client connections, preserving unrelated native connections and intentional user disables. Fresh automatic setup enables **Seeker searching only** for the opted-in targets; **cleanup jobs remain off**. A failed or deferred connection remains unfinished rather than being reported as verified.
4. Expand **Native Cleanuparr sign-in** on the service page and explicitly **Reveal native sign-in** for the account DUMB created. Sign in in **Embedded UI**, then review connections, Seeker's schedule, monitoring and upgrade choices. Existing native accounts are preserved rather than reset; use their normal sign-in when no DUMB bootstrap account is available.
5. Review cleanup rules separately before enabling download removal. The initial safe setup does not authorize deletion or make every cleanup job active.

Connection setup does not choose your content, indexer subscriptions, retention policy or cleanup destinations. A successful connection test does not prove that a complete download and import will succeed.

## Ports and storage

The default port is **11011**, with the native base **`/cleanuparr/`**. Additional instances need distinct ports. Use the assigned port saved by DUMB if a conflict changes it.

| Location | Purpose |
|---|---|
| `/opt/cleanuparr/default` | Controller-owned installed runtime for the default instance |
| `/cleanuparr/default` | Persistent native configuration and SQLite state for the default instance |
| `cleanuparr.db` | Application data and settings |
| `events.db` | Events and activity history |
| `users.db` | Accounts, authentication and related state |

Each instance has its own runtime/source selection and configuration directory. Keep SQLite on suitable local persistent storage and back up the **complete configuration directory**. Download and library files remain separate; removal of an application is not permission to remove those files.

Use DUMB's **Embedded UI**. The managed listener binds to **`127.0.0.1`**, so publishing `11011:11011` alone does **not** expose it outside the container. The same loopback-only boundary applies to native Proxmox installations. An intentional external route needs a reverse proxy that can reach this loopback listener; keep the application's own authentication. The embedded proxy keeps Cleanuparr's browser authentication state separate for each instance. Bootstrap credentials are fetched only after explicit reveal and are cleared from the panel on close, tab hide or navigation; they are not stored in browser preferences.

## Automatic connections and operator choices

DUMB can reconcile supported connections using its setup checklist. Inspect per-instance `arr_instance_name`, `core_service` and explicit `arr_instances` choices when running more than one automation instance. A null target list inherits the selected Arr opt-ins; an empty list selects none. A null `downloader_instances` list selects supported managed defaults; an empty list selects none.

Automatic setup is controlled by `auto_setup`. Initial `setup_safe_mode` applies a **search-only** policy: selected Seeker searches can run, but download-cleanup jobs stay disabled. Review Seeker's cadence and eligible content, and enable any cleanup rule separately in Cleanuparr rather than interpreting a running process as consent to download removal.

SABnzbd and supported torrent clients have different native capabilities. Cleanuparr's queue cleaner supports failed imports and failed SABnzbd jobs; torrent-specific seeding and stall rules are not universal Usenet features. See the upstream [supported applications](https://github.com/Cleanuparr/Cleanuparr/blob/main/docs/docs/3_supported-apps.mdx) and [Queue Cleaner settings](https://github.com/Cleanuparr/Cleanuparr/blob/main/docs/docs/configuration/queue-cleaner/index.mdx).

Failed-import handling uses strikes and the check interval, not an exact file-age timeout. Exclude recoverable errors such as missing paths or insufficient disk space when appropriate. Keep orphan auto-purge disabled during initial evaluation rather than assuming dry run protects every file-cleanup operation.

## Move an existing NeutArr instance

Open the existing NeutArr service page and expand **Move this NeutArr instance to Cleanuparr**. The option appears only when the backend supports the guarded transition.

1. Choose the exact source and target instances and select **Preview migration**. Preview is read-only.
2. Review selected Arr mappings and unmatched settings. Independent search intervals, custom schedules, processed/search history and Swaparr strike history are not assumed to have identical Cleanuparr meanings.
3. Select **Prepare paused Cleanuparr instance**. NeutArr keeps running; the target's jobs remain paused and its cleanup is not activated.
4. Compare the displayed source and proposed Seeker settings, and use **Open prepared Cleanuparr in a new tab** to review its native account and policy. Explicitly confirm and select **Switch to Cleanuparr**. DUMB verifies the target before stopping only the selected NeutArr instance and switching its selected automation links. Reviewed Seeker searching can then run; **cleanup jobs stay disabled** until you enable them deliberately in Cleanuparr.
5. Inspect the target and retain the source data. Reopening the section resumes its saved transition; **Resume saved migration** can retrieve it explicitly without repeating preparation. **Restore NeutArr automation** uses the saved transition to restore the original selection and pause replacement automation without deleting either application's state.

If settings change after preview, obtain a fresh preview instead of applying a stale plan. Do not run both applications' searches or cleanup rules against the same targets unintentionally. Rollback restores automation configuration; it cannot undo downloads, removals or other actions already performed by external applications.

## PostgreSQL

SQLite is the default. Cleanuparr also supports PostgreSQL. For a **fresh** instance, opt into DUMB-managed PostgreSQL using `postgres_enabled` and optionally choose a distinct `postgres_database`. DUMB's configured PostgreSQL host, port and credentials supply the managed connection.

All three stores share **one PostgreSQL database**, in the **`data`**, **`events`** and **`users`** schemas. This is not an Arr-style pair of main/log databases. Account and authentication state must not be omitted.

For an existing SQLite instance, use **Tools → Database Migration**, not a provider-checkbox flip. The guarded workflow requires a read-only preflight and successful rehearsal bound to the selected runtime, all three SQLite sources and the exact PostgreSQL target. It uses Cleanuparr's native migrator on copies, preserves source/configuration backups and refuses to reset an existing target. All three stores move together; there is no optional events/users discard.

After cutover, verify sign-in, connections, job state, event history and new database writes. Keep an independent backup and review the retained recovery state before a rollback. Later PostgreSQL changes and external cleanup/search actions are not merged back into preserved SQLite copies. See [SQLite to PostgreSQL migration](../../features/arr-postgres-migration.md).

An existing externally configured native PostgreSQL selection is preserved rather than silently rewritten as a managed DUMB target. Conflicting native configuration/environment settings must be resolved explicitly. An external database is not automatically covered by DUMB's managed health, migration or backup reporting.

## Versions and licensing

Use DUMB's per-instance release, branch or exact-commit controls. DUMB stages and checks replacement runtimes before activation; source selection does not authorize database rollback or cleanup-policy changes. Native Proxmox deployments run Cleanuparr directly under DUMB supervision, not in nested Docker.

Cleanuparr is GPLv3 software. Its license, notices and corresponding source remain available with the managed runtime; DUMB does not relicense the application. Use [upstream documentation](https://cleanuparr.github.io/Cleanuparr/) for native feature-specific settings.
