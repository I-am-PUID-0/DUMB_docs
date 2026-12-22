---
title: Service Reset and Removal
description: Safely reset one DUMB service or instance to defaults, or remove only its scoped DUMB-managed files after a reviewed preview.
icon: lucide/trash-2
---

# Service Reset and Removal

DUMB can reset one previously configured service or instance without requiring a full stack reset. When the backend advertises `service_reset`, open the service page and select **Reset / Remove**.

## Reset or remove one service

1. Open the service or instance page and choose **Tools → Reset / Remove**.
2. Choose the operation that matches your goal. **Reset DUMB configuration** keeps files and the entry. **Remove service files** can delete the managed paths in the preview. Where available, **Remove instance, keep files** drops just the custom entry.
3. Read **Review warnings**, **Always retained**, and, for removal, **Managed paths to clear**. Cancel if any path or dependency is unexpected. Make an independent application backup before deleting files.
4. Type the exact process name shown in the confirmation field.
5. Confirm the selected operation and wait for the result. DUMB stops the target and either disables it or removes the custom entry.
6. Check the confirmation and service state. To use the service again, review its saved settings and application data before enabling and starting it. If the operation fails, follow [recovery guidance](#configuration-backup-and-recovery) before retrying.

<details class="geek-details" markdown="1">
<summary>Technical details: reset transaction and scheduled-job cleanup</summary>

For an eligible service, DUMB:

- builds a read-only preview;
- shows the exact configuration action and every managed path eligible for cleanup;
- stops the selected process;
- writes a private backup of the complete DUMB configuration;
- applies the selected reset or removal; and
- cancels its automatic-update and scheduled symlink-backup jobs.

<!-- dev:start -->
DUMB cancels these jobs only after applying the operation. If startup or another cleanup is in progress, wait for it to finish and refresh the preview.
<!-- dev:end -->

You must type the exact process name before DUMB accepts the operation.


</details>

## Choose an operation

The selected service stops. Reset keeps the entry disabled; removal can delete a custom entry. Review the files at risk before you confirm:

```mermaid
flowchart TD
    accTitle: Choose reset or removal after reviewing the preview
    accDescr: Reset keeps application files; removal deletes only previewed managed paths. Back up and cancel if the target or paths are unexpected.
    Target["Open Reset / Remove for the exact service"] --> Choice{"Keep the application's files?"}
    Choice -->|Yes| Entry{"Keep the DUMB entry?"}
    Entry -->|Yes| Reset["Reset DUMB configuration"]
    Entry -->|No| Detach["Remove instance, keep files if offered"]
    Detach --> Preview
    Choice -->|No| Backup["Keep an independent application backup"]
    Backup --> Remove["Remove service files"]
    Reset --> Preview["Review warnings, retained paths and dependencies"]
    Remove --> Preview
    Preview --> Expected{"Preview matches your intention?"}
    Expected -->|No| Cancel["Cancel and investigate"]
    Expected -->|Yes| Confirm["Type the exact process name and confirm"]
    Confirm --> Verify["Check the result before enabling the service again"]
```

### Reset DUMB configuration

This option keeps the service's application files and data. DUMB disables the selected service/instance and restores its DUMB configuration fields to the current defaults.

- A single-instance service returns to its disabled default block.
- A built-in/default instance returns to its disabled instance template.
- A custom instance keeps its identity, port, and instance-specific paths, but other DUMB settings and generated secrets return to template values.

Use this when DUMB configuration is wrong but the application's own database, settings, and runtime files should remain available.

<!-- dev:start -->
### Remove instance, keep files

Choose this for a retired **custom instance** when you want to remove its DUMB entry without deleting application data. The API calls this `detach`. The default template cannot be detached. If you remove the last custom entry and no instance remains, DUMB restores a disabled Default.

Check the exact process name and warnings about other services. Their references are not rewritten. A configuration-only operation does not require stopping every service with the same user ID. If the preview lists files for deletion, DUMB can require other processes sharing that ID to stop. Choose **Remove instance, keep files** instead if deleting files is not your intention.

For [Kometa](../services/optional/kometa.md), a named reset preserves the daily schedule and paths. Its installation contains user YAML and artwork, so even file removal retains the application directory.
<!-- dev:end -->

### Remove service files

This option performs the configuration reset and also clears the previewed DUMB-owned config/runtime/data paths.

- A custom instance is removed from the service's `instances` object. If it was the last instance, DUMB writes the disabled default template in the same operation instead of temporarily saving an empty `instances` object.
- A required default instance or single-instance service is reset to its disabled template. DUMB keeps that template because config loading would recreate it anyway.
- Only paths attributed exclusively to the selected process are eligible.

Removed application files are not backed up and cannot be restored by DUMB. Review the path list carefully.

## Safety boundary

DUMB intentionally retains:

- `/mnt` content, mountpoints, media roots, and symlink libraries;
- shared install/dependency caches;
- PostgreSQL databases and other external data stores;
- directories shared by another configured DUMB service;
- custom paths outside the selected service's known DUMB-managed root; and
- configuration belonging to other services.

For example, Clyde and CLI Battery share parts of the Clyde tree, while rclone instances share an rclone configuration file. The preview keeps those shared locations and explains why. PostgreSQL is a stack dependency, so resetting its DUMB block never deletes the shared database cluster.

!!! warning "Database-backed services"

    Removing a service's files does not drop its PostgreSQL database. A later reinstall may reconnect to existing database state. Drop or archive a database separately only after confirming that no other service uses it.

!!! warning "Dependent services"

    DUMB warns when another configured service references the target, but it does not rewrite that other service's `core_service`, `core_services`, URL, mount, or application integration settings. Review dependencies before starting the remaining stack.

## Configuration backup and recovery

Before changing `dumb_config.json`, DUMB writes a mode-`0600` full-config backup under:

```text
/config/service-reset-backups/
```

The API response includes the exact backup path. The backup can recover DUMB configuration, including a removed custom instance, but it does not contain deleted service files.

If an operation reports failure, the selected process remains stopped. Check the DUMB log and the backup directory before retrying. Restore configuration only while DUMB is stopped, then restart the container so configuration is reloaded consistently.

<details class="geek-details" markdown="1">
<summary>Technical details: reset/removal API</summary>

## API

The frontend uses two capability-gated endpoints:

```http
GET /api/process/service-reset/preview?process_name=Sonarr%20Movies&action=remove
```

<!-- release:start -->
```http
POST /api/process/service-reset
Content-Type: application/json

{
  "process_name": "Sonarr Movies",
  "action": "remove",
  "confirmation": "Sonarr Movies"
}
```
<!-- release:end -->
<!-- dev:start -->
```http
POST /api/process/service-reset
Content-Type: application/json

{
  "process_name": "Sonarr Movies",
  "action": "remove",
  "confirmation": "Sonarr Movies",
  "preview_token": "<token from this removal preview>"
}
```
<!-- dev:end -->

<!-- dev:start -->
For **remove** and **detach**, also send `preview_token` in the JSON body, using the exact value from the latest preview. A missing or outdated token fails the request. Review a fresh preview and confirm again after a controller restart or a target change. DUMB checks targets again after stopping the service and refuses unsafe mount crossings. A refused stop does not authorize deletion.
<!-- dev:end -->

Use the preview returned immediately before the POST; DUMB recalculates and validates the plan again when applying it.

The DUMB API and DUMB Frontend control-plane services cannot be reset through this workflow.

</details>

## Related pages

- [Service pages](../frontend/service-pages.md)
- [Configuration](configuration.md)
- [Multi-instance setup](../reference/instances.md)
- [Process Management API](../api/process.md)
