---
title: Multi-instance configuration
description: Configure multiple supported DUMB service instances with distinct names, ports, configuration paths, logs, and download workflow selectors.
icon: lucide/layers
---

# Multi-instance configuration

Several DUMB services support multiple instances (for example Sonarr, Radarr, Lidarr, Whisparr, and rclone). This guide shows how to configure instances safely.

<details class="geek-details" markdown="1">
<summary>Keep each instance separate</summary>

The instance name identifies a separate configuration. Ports, native configuration paths and log files must remain distinct.

```mermaid
flowchart TD
    Sonarr["Sonarr instances map"] --> Default["Default instance"]
    Sonarr --> Anime["Anime instance"]
    Default --> First["Its own port, config directory and log"]
    Anime --> Second["A different port, config directory and log"]
    First --> Workflow["Select the intended workflow with core_service"]
    Second --> Workflow
```

</details>

<!-- dev:start -->
## Add an instance without repeating onboarding

Open an existing service page and choose **Tools → Add instance**. Enter a new name, select **Add another instance** for additional rows, then review readiness, service options and any requested connections. Check the proposed ports and database settings before starting. The service catalog and global embedded UI choice are skipped, not the checks for the selected service.

During full onboarding, add named core services under **Choose services**. For [Kometa](../services/optional/kometa.md), use **Companion services → Library automation** instead. Create rclone and Zurg through the owning workflow so that their provider associations are retained. A service that supports multiple configurations does not necessarily allow independent creation.

## Kometa upgrade { #kometa-upgrade }

DUMB reads existing flat Kometa settings as the **Default** instance. For example, these two configuration excerpts show the same custom YAML path before and after loading the new schema. No manual move or second installation is needed.

Before:

```json
{"kometa": {"enabled": true, "config_file": "/kometa/library.yml"}}
```

After:

```json
{
  "kometa": {
    "instances": {
      "Default": {"enabled": true, "config_file": "/kometa/library.yml"}
    }
  }
}
```

These are excerpts, not complete replacement files. Keep the original process name and credentials. New named instances start from clean settings, not a copy of that private configuration. See [instance environment overrides](environment-variables.md#kometa-overrides).
<!-- dev:end -->

## Instance pattern

Services that support instances use an `instances` map keyed by a friendly name:

```json
"sonarr": {
  "instances": {
    "Default": {
      "enabled": true,
      "process_name": "Sonarr Default",
      "port": 8989,
      "config_dir": "/sonarr/default",
      "config_file": "/sonarr/default/config.xml",
      "log_file": "/sonarr/default/logs/sonarr.txt"
    },
    "Anime": {
      "enabled": true,
      "process_name": "Sonarr Anime",
      "port": 8991,
      "config_dir": "/sonarr/anime",
      "config_file": "/sonarr/anime/config.xml",
      "log_file": "/sonarr/anime/logs/sonarr.txt"
    }
  }
}
```

## Best practices

- Assign unique ports to instances that listen on a network port. A scheduled command-line service needs no port.
- Use distinct `config_dir` and `log_file` paths.
- Keep `process_name` descriptive for clarity in the UI.
- Set `core_service` when integrating with Decypharr, InfiniDysk, or AltMount (single value, list, or comma-separated).

## rclone instances

rclone also uses an `instances` map for different mount targets:

```json
"rclone": {
  "instances": {
    "Decypharr": {
      "enabled": true,
      "core_service": "decypharr",
      "mount_dir": "/mnt/debrid",
      "mount_name": "decypharr",
      "config_dir": "/config",
      "config_file": "/config/rclone.conf"
    }
  }
}
```

## Related pages

- [Services overview](../services/index.md)
- [Configuration guide](../features/configuration.md)
