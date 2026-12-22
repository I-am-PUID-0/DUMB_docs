---
development_only: true
title: Kometa
description: Configure scheduled Plex collection and metadata updates in DUMB, create independent Kometa instances, and preserve existing YAML and library assets.
icon: lucide/calendar-clock
---

# Kometa

Kometa updates collections, metadata and artwork on a Plex server. It runs on a schedule and has **no Web UI or port**. A running process means the scheduler is active, not that Plex accepted the changes.

## Choose one schedule or several

One instance can manage several libraries. Keep **Default** if those libraries share rules and a schedule. Add named instances when they need separate settings, release pins or run times. Each one uses extra disk space for its installation and cache.

- **During onboarding:** Select **Kometa** under library automation. Clear **Start Default** if you only want named instances. Choose **Add another instance** and enter each name and daily time. An already enabled Default is not selected again.
- **After onboarding:** Open a Kometa service page and choose **Tools → Add instance**. This starts a focused setup rather than reopening the full catalog. Add each instance, review its settings and start the selected services.

For example, schedule **Movies** at 02:30 and **Shows** at 05:30 in the server's time zone. Allow enough time for one run to finish before the next, and avoid making two instances responsible for the same collections or artwork.

![Kometa instance editor showing Movies at 02:30 and Shows at 05:30 in server time](../../assets/images/instance-setup/instances.png)

## Configure Plex before the first run

1. Pick a time far enough ahead to finish setup. After installation, open **Service Config** on the intended instance. Stop it if you need more time to review the YAML.
2. If using the dashboard editor, enter a JSON object rather than pasting raw YAML. DUMB saves it in the service file format. Configure the Plex connection, credentials, library names and collection rules. Start with one test library. Keep tokens and private configuration out of shared logs and examples.
3. Save the file and start or restart that instance. Check **Service Logs** after its scheduled run, then verify the expected collection in Plex and confirm unrelated libraries were unchanged.

| Instance | Default YAML path | DUMB log |
|---|---|---|
| Default | `/kometa/config/config.yml` | `/log/kometa.log` |
| Movies | `/data/kometa-instances/movies/config/config.yml` | `/log/kometa-movies.log` |
| Shows | `/data/kometa-instances/shows/config/config.yml` | `/log/kometa-shows.log` |

The table assumes the default data root. For a custom location, check the instance's `config_file`. Keep it inside that installation. With persistent storage DUMB can link `/kometa` directly to the data root's `kometa` directory, normally `/data/kometa`; other link targets are rejected.

## Upgrades and removal

DUMB moves the original flat settings into `kometa.instances.Default` without moving the YAML. Existing flat environment overrides still apply to Default. See the [migration example](../../reference/instances.md#kometa-upgrade) and [environment overrides](../../reference/environment-variables.md#kometa-overrides).

**Reset DUMB configuration** keeps a named instance's identity, paths and daily schedule. **Remove instance, keep files** drops the custom entry, not its installation. Even file removal retains the application tree because YAML, library definitions and artwork live there; only the default log is eligible for cleanup. A retained installation blocks creating another instance at that path. Choose a different name instead of deleting files to bypass the check.

A one-time update does not replace a saved version pin. On restart, DUMB selects the pinned release again. For automation, compare [reviewed setup](../../api/setup.md#kometa-plans) with [creating a disabled instance](../../api/process.md#kometa-create).
