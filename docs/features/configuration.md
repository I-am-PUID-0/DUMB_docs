---
title: Configuration
description: Change and save DUMB service settings through the dashboard, add integration tokens, and resolve settings that do not take effect.
icon: lucide/settings
---

# Configuration

Use the dashboard to change DUMB settings and the settings of individual applications. Each service has its own page; you do not need to edit files on the server for ordinary changes.

## Change a setting

1. Open the [dashboard](../frontend/dashboard.md) and select the service you want to change.
2. Choose **DUMB Config** for how DUMB manages that service, such as its port, enabled state, or update policy. Choose **Service Config** for the application's own settings when that tab is available.
3. Find the existing setting in the editor and change only the intended value. The editor may show JSON; preserve the surrounding structure and any fields you are not changing.
4. Review validation messages and the list of changed settings. Correct errors and acknowledge any highlighted sensitive change before saving.
5. In **DUMB Config**, select **Save to File**. In **Service Config**, select **Save Service Config**.
6. Reopen the same tab to check the saved value. Follow the application's guide if it needs a restart or another setup action, then check its status and logs.

**Apply in Memory** is a temporary DUMB configuration option. Use **Save to File** when you want a setting to survive a container restart. Saving a setting does not prove that the application has applied it.

!!! warning "Paths, ownership, and credentials"

    Changing user/group IDs, data paths, or ports can prevent an existing service from starting. Follow the service's guide and keep a backup before changing these values. Configuration and backups may contain live credentials; keep them private and redact values before sharing them.

<!-- docs:visual scenario=configuration type=video -->

<!-- dev:start -->
## Verify access to managed settings

The [managed settings protections in DUMB #567](https://github.com/I-am-PUID-0/DUMB/issues/567) limit permissions when DUMB saves supported files. On older controllers, verify access directly rather than assuming these protections are present.

When DUMB saves supported settings, it restricts file access independently of [Security monitoring](security.md#what-file-checks-cover). Security reports what it can observe; it does not change permissions. DUMB does not continuously enforce permissions on files written by applications, host tools or other users.

1. After a save, reopen the setting in the dashboard. Check the application's status and logs after it reloads the settings.
2. If access fails, check the exact file and its parent directories as the account that needs them. A successful read as root does not prove the service can read the file. Compare the owner and group with the configured service account and check the host's access control lists (ACLs).
3. Verify the mount and its write policy before changing anything. Correct only the affected file or grant on the host. Do not recursively change ownership or make the configuration tree public. If a file or link is unexpected, keep a private recovery copy and verify its target before retrying.

### Keep controller settings separate

On builds with controller storage isolation, the controller owns the top of `/config`. The configured service group can traverse it to reach application subdirectories. DUMB removes group and other write permissions from this top-level directory. Keep a distinct, non-root service account and preserve each application's access to its own subdirectories.

At startup, DUMB checks `dumb_config.json`, its `.bak` copy, the optional `.env` and the default `users.json` in that directory. These files belong to the controller and allow at most owner read/write access. If ownership cannot be reconciled, check the exact mount and its host permissions. An individually mounted file may need its owner corrected on the host. Do not recursively change the configuration tree.

If you set `DUMB_AUTH_CONFIG_PATH`, use a distinct absolute file path in a dedicated controller-owned directory. The controller must own the file too. Keep it private and avoid symlinks, shared application folders and ancestors writable by other accounts. Before switching paths, back up and preserve the existing authentication database. Verify sign-in after restarting DUMB.

!!! warning "Mount the directory for editable authentication settings"

    DUMB must replace the authentication database atomically. If `users.json` is bind-mounted as a single file, DUMB refuses the change and leaves the original intact. Mount its private containing directory instead. With these protections, an unreadable or malformed authentication database causes a storage error rather than silently disabling sign-in. Verify access before sharing the dashboard, especially on older versions.

### If you changed ownership or permissions on a bind mount

A host-side `chown` or `chmod` affects what DUMB sees inside the container. On builds with controller storage isolation, the outcome depends on the path and what the filesystem permits.

| What changed | What to expect |
| --- | --- |
| A supported controller file is still readable by its owner, but now grants wider access | DUMB can tighten its permissions at startup. Opening the authentication store can also tighten an ordinary controller-owned file. Do not rely on continuous repair. |
| A direct controller file now belongs to the configured service user and group | Startup can restore controller ownership on a verified ordinary file. This includes the selected authentication file directly inside `/config` on builds with direct override repair. |
| A different account owns the file, owner read access is missing, or the mount refuses a required repair | Startup or recovery can stop. A running API can return a storage error rather than treating unreadable authentication data as disabled sign-in. Correct the specific owner or access rule on the host. |
| A custom authentication path is nested or outside the managed directory, or the file is an individual bind mount | DUMB does not take over an arbitrary directory or repair a separately mounted authentication file. Check the complete path on the host. Even a readable single-file bind cannot support atomic authentication updates. |
| An application or media directory changed | Service-specific setup may repair managed paths, but an app can lose access to its settings, downloads or library. Check the affected service account, not just the controller. |

!!! warning "An empty mount is not a permission error"

    If the authentication file is missing at the selected location, DUMB can initialize a new store with sign-in disabled. A wrong or empty mount can look like a new installation. Keep the dashboard private and verify the mount before proceeding. Do not delete the original database or repeat first-time setup to work around an access error.

To recover, stop DUMB before changing files. Preserve a private copy of the original settings and authentication data, including ownership and ACLs. Compare the Compose bind source and destination with the actual mount and any authentication path override. Restore the intended mount and correct only the affected entries. Restart DUMB, verify the existing account can sign in and confirm that protected pages require sign-in in a separate session. Then check the affected services and the next **Security → Posture** scan.

### Check the settings directory

Changing only the file may not last. An application can create a replacement with different permissions inherited from its directory. Check both the current directory permissions and the default ACL for new entries. Review higher-level writable directories too.

On supporting builds, DUMB can remove access for other accounts from selected, verified, service-owned settings directories before launching an app. It preserves owner and group permissions. If a simple default ACL grants other accounts read or write access, DUMB can restrict that entry only when the parent has the same simple default ACL. It does not create an ACL, rewrite named entries or recursively change the mount.

At launch, supporting builds also check the managed SABnzbd, pgAdmin and PostgreSQL data directories. DUMB must verify the alias and an existing settings file owned by the service.

- **SABnzbd:** DUMB can remove write access for other accounts on the directory containing `sabnzbd.ini`. It keeps existing read and traversal permissions so clients can still reach downloads. It does not change files in the download folders.
- **pgAdmin and PostgreSQL:** this check only narrows inheritance if the directory already denies access to other accounts. It does not change the directory mode.

A change to the default ACL affects new entries in that directory, not just replacement settings. Review custom paths, separate mounts and complex ACLs on the host. If DUMB cannot verify a change, check its warning and inspect the directory again. A stricter directory mode can remain in place even if the ACL change failed. This launch-time protection is separate from read-only Security monitoring.

<details class="geek-details" markdown="1">
<summary>Which files and permissions does DUMB manage?</summary>

New files created by these writers use `0600` (owner read/write). For an existing ordinary file, DUMB keeps at most the existing owner and group read/write bits. For example, `0644` becomes `0640`, while `0600` and `0400` stay as restrictive. The authentication database, controller migration backup and private AltMount credential writes allow at most `0600`.

These general write limits apply to controller settings, generated Traefik configuration, supported Arr setup and database edits, Bazarr port synchronization, AltMount database changes, SABnzbd listener settings, existing Seerr settings during managed setup and supported **Service Config** saves. They do not apply to every file in an application's directory, downloads or untouched legacy files. The separate startup checks above cover the controller's optional `.env` on supported builds. An application can replace its own files later.

Inspect metadata without printing settings. For example, inside DUMB:

```bash
stat -c 'mode=%a owner=%u group=%g' /config/dumb_config.json
```

Substitute the affected file. Unix mode bits alone do not establish effective access on every NAS or mounted filesystem. DUMB checks for ordinary files without extra hard links and rejects unsafe paths or unexpected symlinks. Ordinary replacements use a private temporary file in the same directory. For a supported single-file bind mount, DUMB keeps the mounted file's identity and attempts recovery on write errors. An in-place write is not crash-atomic. Keep an independent, protected backup.

</details>
<!-- dev:end -->

## Add an integration token

1. Open **Settings → Tokens**.
2. Enter the **Plex Token** or **GitHub Token** you need. Public GitHub release checks normally work without a token; use only the read access required by your release source.
3. Select **Save** and wait for **Saved**.
4. Retry the affected connection or update check. Check its error message if it still fails.

## A setting changes back or does not take effect

First check that you saved in the correct tab and for the correct instance. A deployment-level override can take priority over a saved value. If one is present, update it in the tool used to deploy DUMB, or ask the person who manages that deployment to change it. The precedence reference below lists the available sources.

<details class="geek-details" markdown="1">
<summary>Technical details: runtime files, environment overrides, and configuration structure</summary>

DUMB stores its runtime configuration at `/config/dumb_config.json`. The copy at `utils/dumb_config.json` is the default template. Changing the template does not change an existing installation's saved configuration. For direct file edits, retain a working copy and use valid JSON; unsupported keys can be pruned. See the [config schema reference](../reference/config-schema.md).

## Configuration precedence

When a field has more than one value, DUMB uses this order:

| Priority | Source |
| --- | --- |
| 1 — highest | Docker secret at `/run/secrets/<ENV_VAR>` |
| 2 | Container or process environment |
| 3 | `/config/.env` |
| 4 | `/config/dumb_config.json` |
| 5 — fallback | Default template |

Environment names follow nested config paths, such as `DUMB_GITHUB_TOKEN` for `dumb.github_token`. Use the backend's [`.env.example`](https://github.com/I-am-PUID-0/DUMB/blob/master/.env.example) or the [environment variable reference](../reference/environment-variables.md) for exact names. A saved JSON value cannot override a higher-priority source.

<span id="configuration-file-structure"></span>

## General settings

These fields live at the top level:

```json
{
  "puid": 1000,
  "pgid": 1000,
  "tz": "America/New_York",
  "data_root": "/data"
}
```

| Field | Purpose |
| --- | --- |
| `puid`, `pgid` | User and group IDs for managed services; use IDs that can access the mounted data |
| `tz` | Timezone for schedules and application configuration |
| `data_root` | Base container path for service data directories |

`puid` and `pgid` must be nonzero. Changing an ID or data root on an existing installation can affect ownership and application paths; verify the mounted directories before restarting.

## Logging settings

Logging settings live under `dumb`:

```json
{
  "log_level": "INFO",
  "log_name": "DUMB",
  "log_dir": "/log",
  "log_count": 2,
  "log_size": "10M",
  "color_log": true
}
```

| Field | Purpose |
| --- | --- |
| `log_level` | Verbosity, such as `DEBUG`, `INFO`, `WARNING`, or `ERROR` |
| `log_dir` | Container directory for logs |
| `log_count` | Number of rotated logs to retain |
| `log_size` | Size that triggers rotation |
| `color_log` | Colored console output |

On supported backends, the DUMB API service page also offers a temporary DEBUG override. It takes effect immediately, does not persist, and does not change managed applications' log levels.

## Integration tokens & credentials

| Field under `dumb` | Use |
| --- | --- |
| `plex_token` | Plex API integrations, including Riven watchlists and library scans |
| `plex_address` | Plex URL reachable from inside DUMB, such as `http://127.0.0.1:32400` for bundled Plex |
| `github_token` | Higher GitHub API limits and authorized access to private or sponsored release sources |
| `github_username` | Reserved; not needed for normal setup |

Create a GitHub token from [Developer settings](https://github.com/settings/tokens) only when needed. Grant the repository read access required by the release source; DUMB does not need package-write permissions. Public release checks can work without a token. Store it as `DUMB_GITHUB_TOKEN` in `/config/.env`, the container environment, or a Docker secret, or set `dumb.github_token` in the runtime JSON.

Configuration files and backups can contain live credentials. Keep them private and redact values before sharing troubleshooting output.

## Service and instance settings

Each managed application has its own section. Some, including Arr apps, hold settings under `instances`:

```json
{
  "sonarr": {
    "instances": {
      "Default": {
        "enabled": true,
        "core_service": "decypharr"
      }
    }
  }
}
```

This is a partial example. Use the existing instance's complete configuration or the current default template when creating a new one. Ports, paths, process names, source selectors, and credentials vary by application; the [service catalog](../services/index.md) links to each guide.

## `core_service` (Arr integration)

`core_service` tells DUMB which workflow an Arr instance should use. It accepts one value, a comma-separated string, or a list:

| Value | Integration |
| --- | --- |
| `""` | No core workflow integration |
| `"decypharr"` | Decypharr |
| `"infinidysk"` | InfiniDysk |
| `"altmount"` | AltMount |
| `["decypharr", "infinidysk", "altmount"]` | Combined workflows |

<!-- dev:start -->
[Chaptarr](../services/optional/chaptarr.md#first-setup) accepts only one core service. Leave `chaptarr.core_service` empty for manual setup; a list or comma-separated combination is not supported.
<!-- dev:end -->

For example, set `"core_service": "infinidysk"` on an InfiniDysk-backed Radarr instance. Connections still require the chosen workflow's prerequisites and setup steps. See [Core service routing](../reference/core-service.md) for matching rules and migration considerations.

</details>

## Related guides

<!-- dev:start -->
- [Setup checklist](setup-checklist.md) for connections and retained manual tasks.
<!-- dev:end -->
- [Everyday use](usage.md) for saving, starting, and updating services.
- [Multi-instance setup](../reference/instances.md) for additional application instances.
