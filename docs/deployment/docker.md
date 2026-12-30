---
title: Deploy with Docker
description: Install DUMB with Docker Compose on Linux, prepare persistent directories, set user IDs, and verify the dashboard and first-run setup.
icon: fontawesome/brands/docker
---

# Deploy with Docker

Use Docker Compose to run DUMB on a Linux host. If you already manage containers with [Portainer](portainer.md) or [Dockge](dockge.md), use that guide instead. Windows users should prepare [WSL2](wsl.md) first.

## From Compose to the dashboard

Prepare the folders before starting the container. A running container is the start of application setup, rather than the final playback check.

```mermaid
flowchart TD
    Engine["Check Docker Engine and Compose"] --> Storage["Create config, log, data and media folders"]
    Storage --> Compose["Edit host paths, user IDs and published port"]
    Compose --> Validate["Validate the Compose file"]
    Validate --> Start["Start DUMB and follow startup logs"]
    Start --> Open["Open the dashboard on port 3005"]
    Open --> Setup["Complete onboarding and app setup"]
    Setup --> Test["Import and play one test item"]
```

## 1. Check Docker Engine and Compose

You need Docker Engine, the Compose plugin, a supported 64-bit host (`amd64` or `arm64`), and a non-root account with permission to use Docker. Commands below use `sudo` for Docker operations.

Install Docker using its official package instructions for [Ubuntu](https://docs.docker.com/engine/install/ubuntu/), [Debian](https://docs.docker.com/engine/install/debian/), or your distribution. Use a currently supported OS release. Docker's convenience script is intended for testing and development, so use the package repository for an ongoing installation.

```bash
docker --version
docker compose version
sudo docker run --rm hello-world
```

Avoid the Snap build for DUMB; its confinement can interfere with the mount and device access used by FUSE workflows. If you prefer Docker without `sudo`, follow [Docker's Linux post-installation guide](https://docs.docker.com/engine/install/linux-postinstall/). Membership in the `docker` group grants control equivalent to host root.

## 2. Prepare persistent storage

Create a directory as the non-root account that will own DUMB's application data:

```bash
mkdir -p "$HOME/docker/DUMB"/{config,log,data,mnt/debrid}
cd "$HOME/docker/DUMB"
id -u
id -g
```

Keep the numeric UID and GID for the next step. `PUID` and `PGID` must be greater than zero.

| Host subdirectory | Path inside DUMB | Contents |
|---|---|---|
| `config` | `/config` | DUMB settings, authentication, and feature state |
| `log` | `/log` | DUMB and collected application logs |
| `data` | `/data` | Persistent application data |
| `mnt/debrid` | `/mnt/debrid` | Mounts, generated links, and library paths |

DUMB maps internal application paths such as `/plex` and `/postgres_data` into `/data`. Do not add a separate bind mount for every service on a new installation.

<!-- dev:start -->
### Troubleshoot startup ownership errors

At startup DUMB checks and repairs ownership of managed paths, including entries under `/config`. If it cannot verify a required path, startup stops. Check the path in the error before changing permissions:

- On an existing installation, keep `PUID` and `PGID` aligned with the DUMB account. Changing IDs requires migrating both the account and persistent files.
- Check the host mount for read-only access, restrictive ACLs or NFS root squashing. DUMB does not follow symbolic links or descend into nested mounts under `/config`. Manage those mounts on the host.
- If the log reports a scan limit, check the unexamined paths separately. The configuration scan stops at 100,000 entries and skips branches deeper than 64 levels. A warning means some ownership was left unchanged.
<!-- dev:end -->

<!-- dev:start -->
If an individual settings save fails, [verify access to that file](../features/configuration.md#verify-access-to-managed-settings) on the mapped host storage. Check the service's numeric user and group, directory access, read-only mounts and inherited ACLs. With the managed settings protections in DUMB #567, supported single-file bind mounts keep their host file identity, but writes are not crash-atomic. For editable authentication settings, mount the private containing directory, not `users.json` alone: the authentication database requires atomic replacement.
<!-- dev:end -->

## 3. Download and edit the Compose file

```bash
curl --fail --show-error --location \
  https://raw.githubusercontent.com/I-am-PUID-0/DUMB/master/docker-compose.yml \
  --output docker-compose.yml
```

Open `docker-compose.yml` and review:

| Setting | What to enter |
|---|---|
| Host volume paths | Replace `/home/username/docker/DUMB` with the absolute directory created above |
| `PUID`, `PGID` | The nonzero values returned by `id -u` and `id -g` |
| `TZ` | A time zone such as `Etc/UTC` |
| Image | `ghcr.io/i-am-puid-0/dumb:latest` for the stable channel; see [documentation versions](../reference/doc-versions.md) for development |
| Ports | Keep `3005:3005` for normal dashboard/API access |
| `/dev/dri` | Keep for supported GPU acceleration; remove this device mapping if the host has no such device |
| `/dev/fuse`, `SYS_ADMIN`, AppArmor option | Required by workflows that create FUSE/rclone mounts |

These guides use GitHub Container Registry (GHCR). Docker Hub remains available
as `iampuid0/dumb:<tag>`. To move an existing deployment to GHCR, change the
`image` reference and keep its tag, persistent mounts, and other settings. Pull
the image with `sudo docker compose pull`, then recreate the container with
`sudo docker compose up -d`.

For example, the environment section can use:

```yaml
environment:
  - TZ=Etc/UTC
  - PUID=1000
  - PGID=1000
```

Use your actual user IDs. Do not leave the template's ID fields blank.

!!! note "External consumers of FUSE mounts"

    A private `/mnt/debrid` bind is sufficient if all consumers run inside DUMB. If an external Arr or media-server container needs DUMB-created submounts, prepare a shared Linux host mount before adding `:rshared`. See [Before you install](../getting-started/installation.md#decide-who-reads-the-library). Docker Desktop does not support this propagation.

## 4. Start DUMB

From the directory containing the Compose file:

```bash
sudo docker compose config --quiet
sudo docker compose up -d
sudo docker compose logs --follow --tail=100
```

The first start may take longer while services are installed. Leave the process running and inspect the logs for the actual failure if startup stalls. Press `Ctrl+C` to leave the log viewer; this does not stop the detached container.

## 5. Open the dashboard

Open `http://<host>:3005`, then complete [onboarding](../frontend/onboarding.md). The same listener forwards REST requests under `/api` and WebSockets under `/ws`.

<!-- dev:start -->
### Keep or replace the configured frontend source

**First start:** [Docker Image CI](../services/dumb/dumb-frontend.md#build-a-development-image-with-a-chosen-frontend) chooses which dashboard to bundle. The configuration chooses which dashboard to run. With the standard configuration and no overrides:

- **Latest release** (the workflow default) and **Exact commit** leave the controller's default dashboard pin unchanged. A fresh installation can therefore install a different commit from the one bundled in the image.
- **dmbdb dev** on a DUMB `dev` build sets the default pin to the exact dashboard commit verified in that image. It does not follow later branch changes.

A fresh native Proxmox installation uses the controller's default pin, not the Docker build selection.

**Existing installation:** Pulling `:dev` alone does not replace a saved selection or override your environment settings. If the dashboard differs from the image, [check the selected and installed sources](../services/dumb/dumb-frontend.md#frontend-pin) before changing either. Updating the dashboard does not enable live monitoring of external Radarr or Sonarr instances. [View activity](../features/external-connections.md#view-queue-and-library-activity) runs a one-time check.

Leave `DUMB_FRONTEND_SYNC_SOURCE` unset for normal upgrades if you want to keep your selected frontend repository, branch, release or commit. Set it to `1` only if you want the image to control the frontend source. For an enabled frontend using the image-managed runtime and valid image metadata, synchronization saves the bundled repository and commit to your configuration. Removing the setting later stops future synchronization; it does not restore the previous values. Record your selections before opting in.
<!-- dev:end -->

The backend-native API binds to `127.0.0.1:8000` inside DUMB and is not published by the maintained Compose file.

If the page is unavailable, check:

```bash
sudo docker compose ps
sudo docker compose logs --tail=200
```

Confirm the published port, host firewall, and address. A service that starts successfully still needs its accounts, providers, root folders, and media libraries configured before an import/playback test.

## Direct service access

Embedded UIs can use the dashboard address. When another client needs a native service port, add it alongside `3005`, using the assigned runtime port:

```yaml
ports:
  - "3005:3005"
  - "7878:7878"   # Radarr, if its configured port is 7878
  - "32400:32400" # Plex
```

Apply changes with `sudo docker compose up -d`. Compare bridge and host networking in [Networking and ports](networking.md).

Do not publish `8000` for normal use. A mapping alone cannot expose its loopback listener; direct backend access also requires an intentional bind-address change and appropriate access controls.

<!-- dev:start -->
## Intel GPU transcoding

AMD64 images containing the Silo Intel correction include the Jellyfin FFmpeg bundle at `/usr/lib/jellyfin-ffmpeg`, including its iHD media driver, without installing the Jellyfin server or web service. The distribution's `/usr/bin/ffmpeg` and `ffprobe` remain in place for other uses. ARM64 skips this Intel bundle. Use an image containing the correction; updating a managed app alone does not add these image dependencies.

Pass `/dev/dri` into DUMB and include the render/video devices' **numeric GIDs** in Compose `group_add`. Check the host devices with `ls -ln /dev/dri/renderD* /dev/dri/card*`; those device groups are separate from the application `PUID`/`PGID`. DUMB retains explicit `group_add` grants when launching managed services. Verify the actual Silo or Jellyfin process's groups, not only an interactive root shell, and keep device permissions restricted.

The media driver and OpenCL compute runtime serve different parts of the pipeline. Existing AMD64 current/legacy OpenCL runtime packaging is unchanged; configure the intended app and test a real transcode, including HDR-to-SDR when required. See [Silo hardware acceleration](../services/core/silo.md#hardware-acceleration) or [Jellyfin hardware acceleration](../services/core/jellyfin.md#hardware-acceleration).

Keep working host-bundle mounts and FFmpeg/driver overrides while validating a replacement. A mount can hide the new image's bundle; test the new image separately before changing the working container's configuration.
<!-- dev:end -->

<!-- dev:start -->
## Optional external connections

To save [external service connections](../features/external-connections.md), first [prepare private storage and access](../features/external-connections.md#prepare-private-storage) on the host. The controller needs read/write access. Add this **one entry** to the existing `DUMB` service's `volumes` list in `docker-compose.yml`; keep its other mounts:

```yaml
- type: bind
  source: /var/lib/dumb-external-connections
  target: /var/lib/dumb-external-connections
  bind:
    create_host_path: false
```

Run `sudo docker compose config --quiet`, then `sudo docker compose up -d` to apply the mount. Recreating the container interrupts its services. Verify the saved list through **Settings → Onboarding → Connect an existing service**. Do not save keys in the container's writable layer or expose a Docker socket.

## Optional SABnzbd storage

The normal `/data` mount preserves SABnzbd's configuration in `/data/sabnzbd`, exposed inside DUMB as `/sabnzbd`. Add explicit persistent download storage, then configure incomplete/completed folders and categories in SABnzbd itself. Keep local library roots separate from streaming mounts. DUMB does not configure Usenet credentials or Arr clients for this optional service. See [SABnzbd](../services/optional/sabnzbd.md).

## Optional Audiobookshelf storage

The normal `/data` mount preserves `/data/audiobookshelf/config` and `/data/audiobookshelf/metadata`. Add separate media mounts for books and podcasts. The SQLite configuration directory must be on local storage; if `/data` is network-backed, use a separate local bind and set `audiobookshelf.config_dir` to that container path. See [Audiobookshelf](../services/optional/audiobookshelf.md).

## Optional Chaptarr conversion tooling

Use an image that includes the [Chaptarr MP3-to-M4B helpers](../services/optional/chaptarr.md#optional-mp3-to-m4b-conversion), then pull and recreate the container to apply those image-level dependencies. An application/controller update alone does not add PHP and helper binaries to an older container. Development containers need a rebuild too.

Bundling the tools does not enable conversion profiles or change existing library/download connections. Keep Chaptarr's configuration persistent and test conversion using independent copies of a small audiobook before choosing an M4B target for the intended native quality profile.
<!-- dev:end -->

## Update or stop

<!-- dev:start -->
**Before switching to an image that predates Security**, stop DUMB and [move its private monitoring directory out of the configuration tree](../features/security.md#before-downgrading-dumb). Disabling monitoring does not prevent older images from changing ownership at startup.
<!-- dev:end -->

To adopt a new DUMB image while preserving bind-mounted data:

```bash
sudo docker compose pull
sudo docker compose up -d
```

DUMB's application auto-updates are separate from replacing the container image. Review [Auto-update](../features/auto-update.md).

To stop without removing the container, use `sudo docker compose stop`. `sudo docker compose down` removes the container and Compose network while leaving the bind-mounted directories in place. Keep a backup before upgrades or storage changes.

For a shell when diagnosing a problem:

```bash
sudo docker compose exec DUMB bash
```

Use `exit` to leave the shell. If you attach to the container's main process instead, Docker's default detach sequence is `Ctrl+P`, then `Ctrl+Q`.
