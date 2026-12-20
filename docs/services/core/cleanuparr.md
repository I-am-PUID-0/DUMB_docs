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
4. Expand **Native Cleanuparr sign-in** on the service page, or choose **Tools → Native Cleanuparr sign-in**, then explicitly **Reveal native sign-in** for the account DUMB created. Sign in in **Embedded UI**, then review connections, Seeker's schedule, monitoring and upgrade choices. Existing native accounts are preserved rather than reset; use their normal sign-in when no DUMB bootstrap account is available.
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

DUMB keeps Cleanuparr's managed state private. It can correct permissions on a recognized, empty DUMB-managed legacy namespace without changing the parent directory's permissions or ACLs. If a repair would involve populated or custom state, a separate mount, different ownership or unsupported ACLs, DUMB leaves that state unchanged for operator review. Healthy existing private state is preserved.

Use DUMB's **Embedded UI** or **Open in New Tab**. The managed `bind_address` defaults to **`0.0.0.0`**, allowing direct access on the assigned port when your network and port publishing permit it. Set `bind_address` to **`127.0.0.1`** for embedded/proxy-only access; a direct link to that port will not work outside the container. Native Proxmox installations use the same setting. Cleanuparr's own authentication still applies, and the embedded proxy keeps browser authentication separate for each instance.

**The sign-in card can stay hidden.** On supporting builds, **Hide sign-in card** saves your choice for this instance and DUMB profile. **Tools → Native Cleanuparr sign-in** reopens it without revealing credentials or clearing that choice; **Show card automatically** restores the default display. Older backends offer visit-only hiding. **Reveal native sign-in** displays the original bootstrap credentials DUMB saved; these do not update after native username or password changes, so use your current native sign-in in that case. Hiding or revealing does not delete or reset the protected account. Revealed credentials are cleared on close, tab hide or navigation and are never stored in browser preferences.

## Automatic connections and operator choices

DUMB can reconcile supported connections using its setup checklist. Inspect per-instance `arr_instance_name`, `core_service` and explicit `arr_instances` choices when running more than one automation instance. A null target list inherits the selected Arr opt-ins; an empty list selects none. A null `downloader_instances` list selects supported managed defaults; an empty list selects none.

Automatic setup is controlled by `auto_setup`. Initial `setup_safe_mode` applies a **search-only** policy: selected Seeker searches can run, but download-cleanup jobs stay disabled. Review Seeker's cadence and eligible content, and enable any cleanup rule separately in Cleanuparr rather than interpreting a running process as consent to download removal.

SABnzbd and supported torrent clients have different native capabilities. Cleanuparr's queue cleaner supports failed imports and failed SABnzbd jobs; torrent-specific seeding and stall rules are not universal Usenet features. See the upstream [supported applications](https://github.com/Cleanuparr/Cleanuparr/blob/main/docs/docs/3_supported-apps.mdx) and [Queue Cleaner settings](https://github.com/Cleanuparr/Cleanuparr/blob/main/docs/docs/configuration/queue-cleaner/index.mdx).

Failed-import handling uses strikes and the check interval, not an exact file-age timeout. Exclude recoverable errors such as missing paths or insufficient disk space when appropriate. Keep orphan auto-purge disabled during initial evaluation rather than assuming dry run protects every file-cleanup operation.

## Move an existing NeutArr instance

Open the existing NeutArr service page, select **Open Cleanuparr migration**, and expand **Move this NeutArr instance to Cleanuparr**. The option appears only when the backend supports the guarded transition.

**You do not need to enable Cleanuparr or complete onboarding first.** The source dropdown defaults to the NeutArr instance whose service page you opened. You can select another existing source if needed. The replacement defaults to the **same instance name**. Expand the optional choices to change its name before preview, or deliberately review reuse of an existing paused Cleanuparr instance.

1. Check the selected source and proposed Cleanuparr name, then select **Preview migration**. Preview is read-only: it shows the proposed replacement without creating or starting it.
2. Review the selected Arr mappings and unmatched settings. The proposed new replacement inherits the source's core-service assignments, including separate Debrid or Usenet associations. NeutArr history, processed IDs and Swaparr strikes remain with NeutArr. Search counts, independent missing/upgrade intervals and custom schedules are **not** copied as if they had identical Cleanuparr meanings.
3. Select **Create and prepare paused Cleanuparr**. DUMB creates and prepares the named replacement with its own runtime, state directory and port; a separate onboarding step is not required. Existing unrelated instances and storage are not overwritten. **The selected NeutArr keeps running**, while the prepared target's jobs remain paused and its cleanup is not activated. Preparation continues in the backend if you close the panel or return later.
4. Compare the displayed source and proposed Seeker settings, and use **Open prepared Cleanuparr in a new tab** to review its native account and policy. Preparing the target does not switch your automation.
5. Explicitly confirm and select **Switch to Cleanuparr**. DUMB verifies the target before stopping only the selected NeutArr instance and switching its selected automation links. Reviewed Seeker searching can then run; **cleanup jobs stay disabled** until you enable them deliberately in Cleanuparr.
6. Inspect the target and retain the source data. Reopening the migration tool retrieves its saved transition; use **Refresh saved migration status** if needed instead of starting another preparation. **Restore NeutArr automation** uses the saved transition to restore the original selection and pause replacement automation without deleting either application's state.

If settings change after preview, obtain a fresh preview instead of applying a stale plan. Do not run both applications' searches or cleanup rules against the same targets unintentionally. Rollback restores automation configuration; it cannot undo downloads, removals or other actions already performed by external applications.

### Prepare a fresh replacement after a failed attempt

If you deliberately removed a failed Cleanuparr replacement, NeutArr remains selectable even when the earlier target is blocked. When offered, select **Prepare a fresh replacement**, then **Preview fresh replacement**. Preview is read-only. Review and check the acknowledgment before selecting **Prepare confirmed fresh replacement**. Earlier failed migration history is preserved, and NeutArr keeps running until you separately switch automation.

This option is offered only when no replacement configuration, files, native sign-in state or process remains, and the earlier attempt shows no native handover or NeutArr shutdown. Otherwise, keep the target blocked and review its retained record; do not manually remove more state to force recovery.

### Hide the offer without losing the migration

Use **Hide migration tool** to select a temporary duration or permanent dismissal for that NeutArr instance. The saved choice follows your account across browsers. **Dismissal is not cancellation:** it does not stop either service, remove a prepared target or discard a saved transition.

**Open Cleanuparr migration** remains available on the NeutArr service page after either dismissal. Active or interrupted work instead offers **Open migration progress / recovery**. A paused preparation or a transition needing recovery remains accessible so you can resume or restore NeutArr automation; hiding the offer is not a substitute for either action. Use **Show this invitation again**, or **Settings → Notifications → In-app notices**, to restore automatic offers.

## PostgreSQL

SQLite is the default. Cleanuparr also supports PostgreSQL. For a **fresh** instance, opt into DUMB-managed PostgreSQL using `postgres_enabled` and optionally choose a distinct `postgres_database`. DUMB's configured PostgreSQL host, port and credentials supply the managed connection.

All three stores share **one PostgreSQL database**, in the **`data`**, **`events`** and **`users`** schemas. This is not an Arr-style pair of main/log databases. Account and authentication state must not be omitted.

For an existing SQLite instance, use **Tools → Database Migration**, not a provider-checkbox flip. The guarded workflow requires a read-only preflight and successful rehearsal bound to the selected runtime, all three SQLite sources and the exact PostgreSQL target. It uses Cleanuparr's native migrator on copies, preserves source/configuration backups and refuses to reset an existing target. All three stores move together; there is no optional events/users discard.

<!-- dev:start -->
If a rehearsal reports a table-content mismatch, keep SQLite selected. Older DUMB builds could reject populated lists such as Queue Cleaner's failed-import patterns because SQLite stores the list as JSON and PostgreSQL uses a text array. Update DUMB and run **Rehearsal** again without clearing those settings. If validation still fails, report the table name from **Latest migration job**, not the database contents or private recovery files.
<!-- dev:end -->

After cutover, verify sign-in, connections, job state, event history and new database writes. Keep an independent backup and review the retained recovery state before a rollback. Later PostgreSQL changes and external cleanup/search actions are not merged back into preserved SQLite copies. See [SQLite to PostgreSQL migration](../../features/arr-postgres-migration.md).

An existing externally configured native PostgreSQL selection is preserved rather than silently rewritten as a managed DUMB target. Conflicting native configuration/environment settings must be resolved explicitly. An external database is not automatically covered by DUMB's managed health, migration or backup reporting.

## Versions and licensing

Use DUMB's per-instance release, branch or exact-commit controls. DUMB stages and checks replacement runtimes before activation; source selection does not authorize database rollback or cleanup-policy changes. Native Proxmox deployments run Cleanuparr directly under DUMB supervision, not in nested Docker.

Cleanuparr is GPLv3 software. Its license, notices and corresponding source remain available with the managed runtime; DUMB does not relicense the application. Use [upstream documentation](https://cleanuparr.github.io/Cleanuparr/) for native feature-specific settings.
