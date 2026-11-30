---
title: Clyde / CLI Debrid FAQ
description: Understand the Clyde rename, upgrade an existing CLI Debrid install, and resolve source, mount, Battery, and library questions in DUMB.
icon: lucide/terminal
---

# Clyde / CLI Debrid FAQ { #cli-debrid-faq }

**Service guide:** [Set up Clyde or upgrade an existing CLI Debrid installation](../services/core/cli-debrid.md).

## Is Clyde a different DUMB service?

Clyde is the renamed CLI Debrid project. DUMB keeps the `cli_debrid` configuration key, legacy process name, environment variables, and `/cli_debrid` paths. Keep using your existing service; do not reset it or rename its data to follow the new branding.

## How do existing CLI Debrid installations update to Clyde?

Review the saved repository and release, branch, or commit selection, then use the existing service's **Tools → Updates**. Keep a working pin or custom repository unless you intend to change it. Confirm your accounts, database, library paths, and mount settings after installation, then test one item. Follow the [upgrade steps](../services/core/cli-debrid.md#upgrade-an-existing-cli-debrid-installation) before changing a working installation.

<!-- dev:start -->
DUMB changes only the exact official `godver3/cli_debrid` repository alias to `godver3/clyde`. It preserves your selectors, process name, paths, custom repository, and native configuration. Existing mount settings are not switched to built-in mode by the rename.
<!-- dev:end -->
<!-- release:start -->
DUMB 2.23.0 predates the newer Clyde integration. The old GitHub address redirects, but this does not make every newer source compatible with the older DUMB runtime. Keep the release-specific dependency guidance below.
<!-- release:end -->

## Does selecting prerelease mean the dev branch?

No. `prerelease` selects a GitHub prerelease. To install the `dev` branch, enable branch selection and choose `dev`. A release tag, `main`, and `dev` can resolve to different commits. DUMB installs source; upstream Docker image tags are a different selector. See [source selection](../services/core/cli-debrid.md#choose-the-source-deliberately).

## Should an existing install switch to the built-in mount?

Only as an intentional migration. Keep a working external mount and its paths during an application upgrade. DUMB's **Auto** mount selection reads retained native settings; fresh recognized Clyde sources expect the built-in arrangement. **Zurg** prepares Zurg/rclone, while **Built-in** and **External** do not create them. Configure actual mount paths and credentials in Clyde. Built-in mounting needs supported source and runtime, FUSE access, mount permissions, and matching media-server paths. A successful source build does not verify those native boundaries. See [mount considerations](../services/core/cli-debrid.md#mount-considerations).

## What does DUMB start with CLI Debrid?

Current official Clyde sources embed Battery and do not use the separate Battery API on port `5001`. Legacy CLI Debrid pins can still need standalone Battery and PhalanxDB. Mount dependencies also depend on the selected workflow; a retained external Zurg/rclone mount still needs those services.

<!-- dev:start -->
DUMB uses source capabilities for setup choices and verifies the installed Battery layout before launching. It suppresses only DUMB's default managed standalone Battery for a recognized embedded layout. Custom Battery commands and source directories retain their configuration.
<!-- dev:end -->
<!-- release:start -->
The DUMB 2.23.0 workflow starts standalone Battery and PhalanxDB with the selected Zurg/rclone provider path. Its handling of the historical embedded rewrite is described below.
<!-- release:end -->

## Does CLI Debrid v0.7.29 still need a separate CLI Battery process?

Not in that upstream pre-release architecture. The
[v0.7.29 pre-release](https://github.com/godver3/cli_debrid/releases/tag/v0.7.29)
includes a
[CLI Battery rewrite](https://github.com/godver3/cli_debrid/commit/ef4deb5bbed60826ef2aaa48be0ecb17250ea87e)
that imports Battery as an in-process Python module instead of running its Flask
service on port `5001`.

<!-- dev:start -->
DUMB inspects the installed CLI Debrid files. For a recognized embedded layout it removes the managed standalone Battery dependency and skips that separate process, even if its saved toggle remains enabled. Older layouts that still provide `cli_battery/main.py` need the standalone service. A missing entrypoint alone does not prove the embedded layout; an unrecognized installation needs repair.
<!-- dev:end -->
<!-- release:start -->
DUMB 2.23.0 still uses the standalone Battery dependency. If you deliberately install an upstream layout with the in-process rewrite, disable the standalone Battery service and review whether onboarding or **Start Core Service** re-enables it. The release backend does not provide the newer installed-layout detection.
<!-- release:end -->

## Why is CLI Battery on a separate port?

A standalone Battery service is separate from the CLI Debrid interface. DUMB configures the connection automatically, so you should not need to edit its port just to use CLI Debrid.

<details class="geek-details" markdown="1">
<summary>Geek details: standalone Battery ports and embedded layouts</summary>

In the standalone/stable integration, CLI Debrid's UI defaults to `5000` and CLI
Battery defaults to `5001`. During setup DUMB writes
`cli_debrid.env.CLI_DEBRID_BATTERY_PORT` from the actual `cli_battery.port`,
including any dynamically reassigned port. The upstream v0.7.29 pre-release
removes this separate network hop.

</details>

## Why do I see HTTP 423 responses?

CLI Battery uses `423 Locked` while a resource is deliberately unavailable or still being prepared. For a standalone layout, confirm CLI Battery and Phalanx are running. Open their service cards and select **Service Logs**, where available; inspect CLI Debrid's logs too. Review the layout note above if Battery is integrated. Do not change ports or delete data merely because a request returns 423.

## Where are its persistent files and symlinks?

- Application data inside the container: `/cli_debrid/data` (persisted below `/data/cli_debrid` in the maintained layout)
- Curated library root: `/mnt/debrid/clid_symlinks`
- DUMB log: `/cli_debrid/data/logs/debug.log`

The raw provider mount path and the curated symlink root serve different purposes; point Arr/media-library imports at the curated root expected by your workflow.

## How should I change symlink layouts?

Use the service page's **Symlinks** tools for a dry run, snapshot, retarget, copy, or root migration. Do not bulk-edit link targets first. See [Symlink Operations](../features/symlinks.md).

## How do I troubleshoot a failed update?

Check the update status and **Service Logs**, then verify the selected repository and release, branch, or exact commit still exists. Preserve `/cli_debrid/data` and any custom absolute data paths. A failed engine build, unsupported installed layout, or mount error needs its specific diagnostic; do not reset the database or enable legacy Battery to bypass it. Use **Override + install** only when you intentionally want DUMB to reinstall the configured target.

## Related pages

- [Clyde / CLI Debrid service guide](../services/core/cli-debrid.md)
- [CLI Battery](../services/dependent/cli-battery.md)
- [Phalanx DB](../services/dependent/phalanx-db.md)
- [Auto-update](../features/auto-update.md)
