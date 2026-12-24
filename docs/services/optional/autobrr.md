---
development_only: true
title: Autobrr
description: Run Autobrr as an optional DUMB service, configure tracker filters and actions yourself, and protect its persistent state and local-only listener.
icon: lucide/radio
---

# Autobrr

[Autobrr](https://github.com/autobrr/autobrr) monitors supported tracker announcements and can run release actions that you configure. DUMB manages its optional process and verified upstream binary; tracker credentials, download clients, filters and actions remain under your control.

<!-- visual:service-flow -->
## At a glance

Enable Autobrr only when you want tracker-driven release automation. Review every filter and action before allowing it to trigger a download.

```mermaid
flowchart TD
    A["Enable and start Autobrr"] --> B["Complete Autobrr's first-user setup"]
    B --> C["Connect only the intended trackers and clients"]
    C --> D["Create and review filters and actions"]
    D --> E["Test a deliberately selected release"]
```

## Enable and open Autobrr

Autobrr is disabled by default. Select it from DUMB's optional services, then install and start it from the service controls. DUMB preserves its state in `/config/autobrr` on the persistent configuration volume and creates that directory with owner-only permissions.

Autobrr listens on loopback by default. Its default port is **7474**; DUMB may reserve a different free port if there is a collision. For browser access, add a trusted route through DUMB Traefik or Traefik Proxy Admin to `http://127.0.0.1:<assigned-port>` inside the DUMB container. DUMB does not create that route automatically. Keep Autobrr's built-in authentication enabled and complete its first-user registration in Autobrr.

Do not publish the loopback listener directly. A route or port that you expose needs its own access controls; DUMB dashboard authentication does not protect an upstream application route.

## Configure tracker automation

Complete the application setup in Autobrr:

1. Add only the trackers you intend to use and follow each tracker's rules.
2. Connect the download client that should receive matching releases.
3. Build filters with clear release and category rules.
4. Review the action attached to each filter and test it before enabling live downloads.

DUMB does not import tracker or download-client credentials from Prowlarr or qBittorrent, write those credentials into DUMB's config, or enable tracker actions. DUMB also removes unexpected `AUTOBRR__*` values from the managed process environment and forces the loopback host and assigned port.

## Persistence and release updates

| Path | Purpose |
|---|---|
| `/config/autobrr` | Autobrr's persistent configuration and state |
| `/opt/autobrr` | DUMB-managed Autobrr runtime |
| `/log/autobrr.log` | DUMB-managed process log |

Back up `/config/autobrr` with the rest of DUMB's persistent configuration. DUMB preserves existing files during runtime installation and updates.

DUMB pins Autobrr `v1.94.0` and verifies the reviewed SHA-256 for the matching official Linux release archive. The current integration supports x86-64, ARM64 and 32-bit ARM; unsupported architectures or a different release pin fail closed. Scheduled updates are disabled. Update availability is limited to the reviewed release pin and checksum in DUMB.

## DUMB configuration

The default settings are represented by this part of `/config/dumb_config.json`:

```json
{
  "autobrr": {
    "enabled": false,
    "release_version_enabled": true,
    "release_version": "v1.94.0",
    "port": 7474,
    "auto_update": false,
    "runtime_dir": "/opt/autobrr",
    "config_dir": "/config/autobrr",
    "log_file": "/log/autobrr.log",
    "env": {}
  }
}
```

DUMB manages the listener host and assigned port. Keep `env` empty; tracker and client credentials belong in Autobrr's protected state. If DUMB changed the port to avoid a collision, use the saved port in your trusted route.

## Resources

- [Autobrr Linux installation](https://autobrr.com/installation/linux)
- [Autobrr configuration](https://autobrr.com/configuration/autobrr)
- [Autobrr filters and actions](https://autobrr.com/filters/actions)
- [Autobrr v1.94.0 release](https://github.com/autobrr/autobrr/releases/tag/v1.94.0)
- [DUMB Autobrr integration notes](https://github.com/divicioso/DUMB/blob/dev/docs/autobrr.md)
