---
title: Deploy with Synology
description: Deploy DUMB with Synology DSM Container Manager using a Compose project, persistent folders, mounts, permissions, and required ports.
icon: simple/synology
---

# Deploy with Synology Container Manager

DSM 7.2 Container Manager supports Docker Compose through **Projects**. A project
can upload a Compose file or use the built-in YAML editor.

## Create the Synology project

Use the persistent shared folder in the Compose mappings so a project update keeps DUMB's settings and application data.

```mermaid
flowchart TD
    Folders["Create the DUMB folders in a persistent share"] --> Permissions["Grant access to the chosen UID and GID"]
    Permissions --> Project["Container Manager: Project → Create"]
    Project --> Compose["Upload or paste Compose and replace host paths"]
    Compose --> Start["Create and start the project"]
    Start --> Dashboard["Open the NAS address on port 3005"]
```

## Prerequisites

- A Synology model/architecture supported by the DUMB image (`amd64` or `arm64`)
- DSM Container Manager installed
- A shared folder for persistent DUMB storage
- A numeric UID/GID with read/write access to that folder
- `/dev/fuse` and the required container capabilities if the selected workflow
  creates FUSE mounts

Synology documents the project workflow in
[Container Manager: Project](https://kb.synology.com/en-us/DSM/help/ContainerManager/docker_project).

## Prepare persistent storage

Create this structure in File Station or over SSH:

```text
/volume1/docker/DUMB/
├── config/
├── data/
├── log/
└── mnt/debrid/
```

Replace `volume1` if the share is on another volume. Apply permissions for the
same UID/GID you will enter as `PUID` and `PGID`.

<!-- dev:start -->
### Private controller state

`PUID` and `PGID` control application access. DUMB also keeps private controller
records under `/config/.dumb-setup`, `/config/installation-backups` and
`/config/backup-storage`. These folders must retain controller ownership and
private access; do not include them in a blanket ownership reset to the
application account.

DSM permissions can be inherited from a parent folder. If DUMB still reports
unsafe private-state permissions, inspect the named folder and its parent in
**File Station → Properties → Permission**. **Permission Inspector** shows the
selected account's effective access. Have the NAS administrator review inherited
and explicit entries for that private folder while preserving controller access.
See [Synology's ACL management guide](https://kb.synology.com/en-us/DSM/tutorial/How_to_manage_ACL_settings_on_your_Synology_NAS)
for these controls.

Limit any correction to the identified controller state after reviewing its
ownership and retained records. Avoid recursive permission resets across the
project or media share, and preserve recovery records and backups. DUMB's
directory repair verifies the result it can observe, but cannot establish the
NAS's full ACL policy. See
[Startup and private recovery state](../features/installation-backups.md#startup-and-private-recovery-state)
before retrying a held installation.
<!-- dev:end -->

## Create the project

1. Open **Container Manager** → **Project** → **Create**.
2. Enter a project name such as `dumb` and choose a project working directory.
3. Upload or paste the current
   [DUMB Compose file](https://github.com/I-am-PUID-0/DUMB/blob/master/docker-compose.yml).
4. Replace `/home/username/docker/DUMB` with `/volume1/docker/DUMB`.
5. Set `TZ`, `PUID`, and `PGID`.
6. Review the summary, create the project, and start it.

The persistent mounts should resolve to:

```yaml
volumes:
  - /volume1/docker/DUMB/config:/config
  - /volume1/docker/DUMB/log:/log
  - /volume1/docker/DUMB/data:/data
  - /volume1/docker/DUMB/mnt/debrid:/mnt/debrid
```

Open `http://<synology-address>:3005`. DUMB API requests use the frontend proxy
at `/api`; the native backend on `8000` is intentionally not published.

## FUSE and mount propagation

Prepare the producer host path as a shared Linux mount before relying on
`rshared`/`rslave`. Compose propagation flags alone do not change the host
mount. Check both the producer and consumer mount namespaces.

Keep `/dev/fuse`, `SYS_ADMIN`, and the security options from the maintained
Compose file when your workflow needs rclone/FUSE. Support can vary by DSM,
model, and kernel. A successful container start alone does not prove that an
external media-server container can see nested mounts.

For external consumers, set the DUMB bind to:

```yaml
- /volume1/docker/DUMB/mnt/debrid:/mnt/debrid:rshared
```

Mount that host directory into the consumer at `/mnt/debrid` using `rslave` or
an equivalent propagation mode. If DSM does not preserve propagation, keep the
producer and consumers inside DUMB or select a workflow that exposes ordinary
files/symlinks.

## Updating

In **Project**, edit the YAML if the upstream Compose file changed, pull the
current image, and rebuild/recreate the project. Do not use **Clean** or delete
the persistent shared folders unless you intend to remove DUMB data.

Continue with [Getting Started](../getting-started/index.md).
