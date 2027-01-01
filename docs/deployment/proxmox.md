---
title: Deploying on Proxmox
description: Install DUMB and its managed services natively in a Proxmox VE LXC with the Community Scripts helper, with no Docker layer.
icon: simple/proxmox
---

# Deploying DUMB on Proxmox

The native helper runs DUMB and its managed services directly in one LXC, without a Docker layer. The helper currently uses the maintainer validation branch described below.

This keeps the normal DUMB topology simple:

```text
Proxmox host
└── DUMB LXC
    ├── DUMB API and frontend
    ├── rclone / Decypharr / InfiniDysk
    ├── Arr applications
    └── Plex / Jellyfin / Emby
```

Because every consumer is in the same LXC, DUMB-created FUSE mounts only need
to exist inside that LXC. No mount propagation back to the Proxmox host is
required.

## Native LXC installation boundaries

The native helper keeps DUMB and its managed applications in one LXC. Applications in another LXC need an explicit storage-sharing plan.

<!-- dev:start -->
[Security monitoring](#security-in-a-native-lxc) covers the controller's process tree by default. Monitoring the rest of a dedicated guest requires a separate opt-in.

[Auto-restart](../features/auto-restart.md#when-a-restart-is-deferred) uses
Linux pressure readings when the LXC can read them. Host readings may include
work outside the guest. If readings are unavailable, ordinary restart checks
still work. Do not make the LXC privileged or expose host filesystems for
this feature.
<!-- dev:end -->

```mermaid
flowchart TD
    Host["Proxmox host: run the reviewed helper"] --> LXC["Dedicated DUMB LXC"]
    LXC --> Controller["DUMB controller and dashboard"]
    Controller --> Apps["Managed workflow apps and media servers"]
    Controller --> Storage["Persistent config, data and media paths"]
    Browser["Your browser"] --> Dashboard["LXC address on port 3005"]
    Dashboard --> Controller
    External["Apps in another LXC"] -. "Separate sharing plan required" .-> Storage
```

## Install the validation build

While the helper is awaiting upstream acceptance, run the maintainer-fork build from the **Proxmox VE host shell**:

```bash
COMMUNITY_SCRIPTS_URL="https://raw.githubusercontent.com/I-am-PUID-0/ProxmoxVED/feat/dumb" \
  bash -c "$(curl -fsSL https://raw.githubusercontent.com/I-am-PUID-0/ProxmoxVED/feat/dumb/ct/dumb.sh)"
```

`COMMUNITY_SCRIPTS_URL` makes the shared Community Scripts engine fetch the
matching `install/dumb-install.sh` from the same fork and branch. Do not omit it
while using the validation build.

The default controller source is the latest stable DUMB release. For an
advanced test installation, set **DUMB Controller Branch** in the script
generator's app settings or pass `var_dumb_branch` from the host shell. For
example, this installs the current `dev` branch:

```bash
var_dumb_branch=dev \
COMMUNITY_SCRIPTS_URL="https://raw.githubusercontent.com/I-am-PUID-0/ProxmoxVED/feat/dumb" \
  bash -c "$(curl -fsSL https://raw.githubusercontent.com/I-am-PUID-0/ProxmoxVED/feat/dumb/ct/dumb.sh)"
```

Any valid branch in `I-am-PUID-0/DUMB` can be selected. Branch heads are
mutable development targets and may be less stable than a published release;
the same candidate validation and controller rollback protections still apply.
Take an independent backup first: controller rollback restores `/opt/dumb`, but
it does not reverse configuration migrations or application-state changes under
`/config` or `/data`.

!!! warning "Validation build"

    This branch is for controlled testing before the upstream pull request. Use
    a new LXC, keep independent backups, and report the DUMB version plus the
    relevant `journalctl -u dumb` output when a test fails.

After the script is validated, submitted to `community-scripts/ProxmoxVED`, and
promoted into `community-scripts/ProxmoxVE`, the production command will become:

```bash
bash -c "$(curl -fsSL https://raw.githubusercontent.com/community-scripts/ProxmoxVE/main/ct/dumb.sh)"
```

The default installation creates an unprivileged Debian 13 LXC with:

- 4 vCPU;
- 8 GiB RAM;
- 40 GiB disk;
- FUSE enabled for rclone and other DUMB-managed mounts;
- optional Intel/AMD GPU device passthrough; and
- DUMB plus its required runtimes installed directly on the guest OS.

Use **Advanced Settings** when a large stack, source builds, the install cache,
or a media server needs more resources. Both amd64 and arm64 have completed the
recorded native acceptance tests with DUMB 2.21.0: clean Proxmox VE installation,
controller update and rollback, reboot, FUSE namespace isolation, and stopped
backup/restore. That qualification applies to the tested versions; it does not establish every later application update or GPU path.

When installation finishes, open:

```text
http://<DUMB-LXC-IP>:3005
```

The frontend can take several minutes to appear on first boot while DUMB
installs its initial managed services. Follow progress inside the LXC with:

```bash
journalctl -u dumb -f
```

Then continue with [Getting Started](../getting-started/index.md).

<!-- dev:start -->
## Security in a native LXC

A new installation with the updated controller defaults selects a dashboard that supports Security. An existing installation keeps its saved dashboard choice. If **Workspace → Security** or its scope control is missing, [check the frontend selection](../services/dumb/dumb-frontend.md#choose-a-dashboard-with-security) as well as the controller version. Updating just one of them may not provide both controls.

[Turn on monitoring](../features/security.md#turn-on-monitoring) after signing in. DUMB starts with its own process tree, not every process in the guest. To [include the dedicated LXC](../features/security.md#monitor-a-dedicated-lxc), use an unprivileged guest installed with the native helper and reserved for DUMB. This does not extend monitoring to the Proxmox host or other LXCs.

<details class="geek-details" markdown="1">
<summary>Why the guest-wide option may not be available</summary>

DUMB checks the native controller under `/opt/dumb`, its `dumb.service` systemd context and the helper's `/etc/dumb/controller-source` record. It also checks guest process and mount isolation, including the guest's own systemd and process view. Linux account files must belong to the guest, not be mounted in from elsewhere.

A generic LXC, a Docker deployment inside an LXC or an unverified process boundary does not qualify just because it runs on Proxmox. Do not create marker files, expose host account files or make the guest privileged to enable this option. Use the narrower scope if the checks cannot establish isolation.

</details>
<!-- dev:end -->

## Native runtime updates

The native helper provisions operating-system packages and language runtimes
separately from DUMB's Python controller. Updating the controller or selecting
its `dev` branch does not apply Dockerfile changes to an existing LXC. Use the
matching native helper revision when a feature adds system dependencies.

!!! note "Validation helper runtime updates"

    The `feat/dumb` validation helper adds Silo's `libvips-dev` and PostgreSQL 16
    `pgvector` packages to fresh installations and updates, makes `gpgv`
    explicit for publisher-signature verification, and checks Node.js
    `>=24.15.0 <25` with Corepack and pnpm. Use the matching helper revision
    when updating an existing installation.

    The revised updater repairs these prerequisites even when the selected
    controller is already current. For controllers that include signed pgAdmin
    asset preparation, it also verifies the installed web assets and builds
    missing assets from authenticated source matching the installed pgAdmin
    version. This can require extra build time, memory and disk space.

    The helper also provisions public runtimes with `umask 0022`
    and repairs `/etc/profile.d/dumb.sh` to mode `0644` on fresh installations
    and updates, including when the controller is already current. DUMB's service
    account must be able to read this profile to load the PostgreSQL binary path.
    If PostgreSQL setup reports `initdb: command not found`, check readability
    and command discovery as that account. Replace `SERVICE_USER` with the
    account for your configured PUID:

    ```bash
    stat -c '%a %n' /etc/profile.d/dumb.sh
    runuser -u SERVICE_USER -- sh -c 'test -r /etc/profile.d/dumb.sh && . /etc/profile.d/dumb.sh && command -v initdb'
    ```

Controller candidates install their locked Python dependencies serially and
check the Zstandard codec when that controller declares it. Failed candidate
checks prevent controller activation. Controller rollback does not undo native
package changes or changes to pgAdmin's separate environment.

<!-- dev:start -->
!!! note "Native Cleanuparr"

    Cleanuparr runs as a native DUMB-managed process, without Docker inside the LXC. Official release installations are self-contained. Branch and commit selections build immutable source using private Node.js and .NET build tools; they do not replace the Node.js runtime used by the DUMB dashboard. Allow additional download time and disk space for source builds.

    Each instance keeps its program under `/opt/cleanuparr/<instance>` and its persistent state under `/cleanuparr/<instance>`. Existing NeutArr instances are retained until an explicit reviewed migration. See the [Cleanuparr guide](../services/core/cleanuparr.md) for setup, native sign-in and PostgreSQL migration.

    The existing fresh-install and updater prerequisites cover this integration; no additional native-helper package step is required. Native ARM64 process and source-build checks are separate from full LXC fresh-install, update and restore qualification.

!!! note "Optional Chaptarr conversion tooling"

    The matching development helper prepares Chaptarr's bundled MP3-to-M4B tools and required PHP extensions on fresh installations and updates, including when the selected controller is already current. Selecting a newer controller branch alone does not apply this helper-side dependency change. Use the matching helper revision, then follow the [Chaptarr conversion guide](../services/optional/chaptarr.md#optional-mp3-to-m4b-conversion) for deliberate profile opt-in and a small-copy test.

    Installing the tools does not enable conversion profiles, rewrite native settings, or qualify an existing media library. A controller rollback does not remove newly installed operating-system packages, restore an earlier already-activated conversion bundle, or reverse media/database changes.

!!! note "Development controller corrections"

    Updated `dev` controller source preserves the existing managed PostgreSQL port when onboarding Silo with pgAdmin, and budgets memory for Silo's web-interface build while preserving explicit `NODE_OPTIONS` heap limits. See [Silo build and startup guidance](../services/core/silo.md#version-selection-and-troubleshooting) for the memory budget.

    These changes require a controller revision that includes the corrections; updating the native helper alone does not apply them.
<!-- dev:end -->

## .NET repository checks

Debian 13 has an [official Microsoft .NET feed](https://learn.microsoft.com/en-us/dotnet/core/install/linux-debian).
An updater message claiming that the feed does not exist can also come from a
failed network probe.

The DUMB install/update scripts wrap the existing Community Scripts .NET
installer with a local repository check. On Debian, this check runs before the
shared installer can remove an existing Microsoft source/keyring, retries
transient failures, and reuses a successful result for the duration of that
.NET setup invocation. Failed checks stop the update before repository changes.
The wrapper also avoids the shared probe's reversed cached success/failure
handling without modifying core or changing checks for other applications.

Use the updated DUMB helper scripts for this fix; updating only DUMB's Python
controller does not change native runtime reconciliation. No core fork or
`COMMUNITY_SCRIPTS_CORE_URL` override is required. Existing running services
remain on the previous controller if dependency reconciliation fails before
activation.

## Native LXC paths

| LXC path | Purpose |
|---|---|
| `/opt/dumb` | DUMB controller source and Python environment |
| `/config` | DUMB configuration, authentication state, snapshots, and feature state |
| `/data` | Persistent managed-service data |
| `/log` | DUMB and managed-service logs |
| `/mnt/debrid` | FUSE mounts, generated links, and symlink libraries |
| `/postgres_data` | DUMB-managed PostgreSQL cluster when enabled |
| `/zurg/config.yml`, `/zurg/plex_update.sh` | Base Zurg files copied into newly configured Zurg instances |
| `/etc/dumb/controller-source` | Root-managed stable or branch selection used by `update` |
| `/etc/systemd/system/dumb.service` | Native DUMB systemd service |

These are normal LXC filesystem paths, not Docker bind mounts. DUMB preserves
its established internal paths so the same service configuration works in the
native and container-image deployments.

The helper also configures `systemd-logind` to retain IPC owned by DUMB's
managed-service UID. This is required for PostgreSQL POSIX shared memory after
temporary setup sessions end. Package-provided PostgreSQL, Plex, and Jellyfin
systemd units are kept inactive because DUMB, not the distribution unit, supervises
those processes inside this dedicated LXC.

<!-- dev:start -->
On controllers with [storage isolation](../features/configuration.md#keep-controller-settings-separate), check ownership inside the LXC after installation or update. The controller owns the top of `/config`; application accounts still need access to their own subdirectories.

For a settings access error, [check the file inside the guest](../features/configuration.md#verify-access-to-managed-settings) as the account that uses it. For a host bind mount, also check the unprivileged guest's user and group mappings and the host ACLs. Do not change the whole data tree to fix one file.
<!-- dev:end -->

## GPU passthrough and Jellyfin

When GPU passthrough is enabled, the installer invokes the Community Scripts
hardware-acceleration helper to select the vendor's drivers and required Debian
repository components. The update path also reconciles drivers when updating
the controller. Intel GPU support requires the appropriate VA-API driver;
OpenCL tone mapping additionally depends on a compute runtime compatible with
the GPU generation. Installing a package does not prove either path works.

DUMB creates and maintains its own service account. Adding only the
package-created `jellyfin` account to `render`/`video` does not grant access to
DUMB's Jellyfin process. After applying the installer and controller fixes,
restart DUMB and inspect the actual Jellyfin process:

```bash
pgrep -a -f '/usr/lib/jellyfin/bin/jellyfin'
ls -ln /dev/dri/renderD*
# Replace <PID> with the Jellyfin PID shown above.
grep -E '^(Uid|Gid|Groups):' /proc/<PID>/status
```

The command should select `/usr/lib/jellyfin-ffmpeg/ffmpeg` unless a custom path
was configured. The process's primary or supplementary groups must include the
render device's numeric GID. For an unprivileged LXC, unmapped ownership must be
corrected in the Proxmox device mapping; making render nodes world-writable is
not required by DUMB.

Verify playback by forcing a transcode and checking the Jellyfin FFmpeg log for
the selected binary, QSV/VA-API codec, and successful device initialization.
Testing only as root can conceal service-user permission failures. See the
[Jellyfin service guide](../services/core/jellyfin.md#hardware-acceleration).

<!-- dev:start -->
### Silo and its FFmpeg bundle

An updated native helper prepares Jellyfin's FFmpeg bundle for Silo on **amd64**, without installing the Jellyfin server or web service. It reuses a healthy matching FFmpeg/FFprobe 7 or 8 bundle with its iHD driver, repairs the installed family when needed, and chooses version 8 when no bundle is installed. ARM64 skips this package step and keeps the existing system/custom fallback. Global FFmpeg commands and explicit overrides are preserved.

Both fresh installation and the native `update` path perform this preparation, including an update already on its selected controller revision. Use a helper revision containing the correction: selecting a newer DUMB Python controller alone does not add the helper's package preparation. Native package changes are separate from controller-candidate rollback.

Silo uses DUMB's configured service UID/GID and supplementary GPU groups. Inspect its actual process and the device GIDs:

```bash
pgrep -a -f '/opt/silo/silo'
ls -ln /dev/dri/renderD*
# Replace <PID> with the Silo PID shown above.
grep -E '^(Uid|Gid|Groups):' /proc/<PID>/status
```

Keep a working custom FFmpeg bundle, bind mount and `LIBVA_*` overrides until the replacement is verified with that account and GPU. Review [Silo's FFmpeg selection](../services/core/silo.md#ffmpeg-selection-and-existing-overrides), then test an actual transcode. QSV/VA-API success and OpenCL HDR-to-SDR tone mapping are separate checks.
<!-- dev:end -->

### Intel OpenCL tone mapping

QSV/VA-API video acceleration and OpenCL tone mapping use separate Intel
runtimes. QSV can keep working after a compute-runtime update drops support for
an older GPU. An OpenCL error such as `CL_PLATFORM_NOT_FOUND_KHR` or
`Failed to get number of OpenCL platforms: -1001` means that no OpenCL platform
was available to that process.

!!! note "Unreleased native helper correction"

    The native helper correction adds Intel's
    [legacy compute runtime](https://github.com/intel/compute-runtime/blob/master/documentation/LEGACY_PLATFORMS.md)
    alongside the current runtime for its supported Intel GPU setup path on
    amd64 Debian 13 (trixie). This includes Gen9–Gen11 GPUs recognized by that
    path; older GPU setup paths are unchanged.

    Once the corrected helper is published, run `update` inside the LXC.
    Selecting DUMB's `dev` controller branch or updating Jellyfin alone does
    not install this helper change. The helper checks OpenCL device enumeration
    and warns if no Intel GPU is found.

Check the installed compute packages and ICD registrations inside the LXC:

```bash
dpkg-query -W 'intel-opencl*' 'intel-igc*'
ls -l /etc/OpenCL/vendors/
```

Then check OpenCL as the account running DUMB's media-server process, using the PID
from the earlier process check:

```bash
ps -o user=,pid=,args= -p <PID>
# Replace <service-user> with the account shown above.
runuser -u <service-user> -- clinfo -l
```

The output should list an Intel GPU platform and device. This checks runtime
loading and device access; it does not prove that the selected FFmpeg can use
OpenCL with QSV. After applying the corrected native helper, force an HDR-to-SDR
transcode with tone mapping enabled and inspect the media server's FFmpeg log. A listed
`tonemap_opencl` filter or `opencl` hardware-acceleration type only describes
FFmpeg's compiled features.

If playback still fails, include the package versions, `clinfo` output and
Silo or Jellyfin FFmpeg error in the report.

## Manage and update DUMB

Useful commands inside the LXC:

```bash
systemctl status dumb
journalctl -u dumb -f
systemctl restart dumb
```

Run the Community Scripts updater inside the LXC to update the currently
selected DUMB source. Stable installations follow the latest published release,
while branch installations follow the current head of their saved branch:

```bash
update
```

To switch an existing LXC to `dev` or another DUMB branch, pass the branch for
one update run:

```bash
DUMB_CONTROLLER_BRANCH=dev update
```

The branch choice is saved only after the candidate starts and passes the API
health check, so later `update` runs continue following it.

<!-- dev:start -->
**Before switching to a controller that predates Security**, stop DUMB and [move its private monitoring directory out of the configuration tree](../features/security.md#before-downgrading-dumb). Disabling monitoring does not prevent older controllers from changing ownership at startup.
<!-- dev:end -->

Return to the stable release channel with:

```bash
DUMB_CONTROLLER_BRANCH=latest update
```

Switching back to stable can be a controller downgrade. Verify that the branch
did not introduce configuration or data changes that the stable release cannot
read before making that switch.

The updater reconciles the required native dependencies, downloads the new
controller into a candidate directory, builds its locked Python environment,
and validates it while the current controller is still running. It then backs
up `/opt/dumb`, stops DUMB only for activation, starts the candidate, and waits
for the API health check. A failed build, start, or health check automatically
restores and verifies the previous controller. An interrupted update is
recovered the next time `update` runs.

Configuration and managed application data under `/config`, `/data`,
`/postgres_data`, and `/mnt/debrid` remain outside the replaced controller
directory. The update backup is removed after the replacement passes health
verification.

Use DUMB's own Updates controls for the individual services it manages.

## Backups and FUSE

Back up at least `/config` and `/data`, plus any application-native backups
required by the services you enabled. `/mnt/debrid` normally contains live or
re-creatable mount views and should not be treated as the only copy of data.

<!-- dev:start -->
A [DUMB installation archive](../features/security.md#backups-and-restores)
excludes local monitoring state. A full stopped-mode Proxmox backup can include
it when the configuration directory is on a backed-up volume. Protect that
backup as sensitive data. After restoring a guest, verify its monitoring
identity, settings and history as well as its sign-in and service status.
<!-- dev:end -->

!!! warning "Proxmox snapshot backups and FUSE"

    Proxmox [strongly advises against FUSE mounts inside an LXC](https://pve.proxmox.com/pve-docs/pct.1.html)
    because freezing the container for suspend/snapshot-mode backups can fail.
    Prefer a stopped-mode backup window after stopping DUMB, or otherwise test
    the exact backup mode and mount stack before relying on it.

## Existing Plex or Arr applications in other LXCs

<!-- dev:start -->
To [save a connection to an existing service](../features/external-connections.md) without moving it into DUMB, [provision the private directories and policy](../features/external-connections.md#prepare-private-storage) at `/var/lib/dumb-external-connections` inside the **DUMB LXC**. Neither a fresh helper install nor a controller update provisions this optional store. The helper runs `dumb.service` as root; verify the effective account if you customized the unit. Keep this directory outside `/opt/dumb` and the managed application paths. A full guest backup can include its plaintext keys.

Saving a connection does not share files between guests.
<!-- dev:end -->

An external Plex or Arr LXC cannot see `/mnt/debrid` merely because it uses the
same path name. It needs a separately designed storage boundary that exposes
both the symlink library and every target path those symlinks reference.

The helper deliberately does not add that boundary automatically. Reverse
propagation of a mount created inside an LXC depends on the host mount namespace,
LXC propagation flags, FUSE permissions, UID/GID mappings, backup behavior, and
the consumer's own mount namespace. A configuration that gets one of those
boundaries wrong can look healthy until a remount leaves Plex or an Arr app on
a stale path.

Choose one of these approaches:

1. Move the consumer into the DUMB LXC. This is the supported and simplest
   layout.
2. Mount the remote storage on the Proxmox host, then bind-mount the same
   host-managed tree into DUMB and every consumer LXC. In that layout, disable
   the duplicate DUMB-managed rclone mount and keep the same absolute paths in
   all applications.
3. Export the complete DUMB mount/link tree through a deliberately managed
   network filesystem and mount it in each consumer. Validate symlink target
   paths, permissions, disconnect/reconnect behavior, and startup ordering.
4. Build a custom `rshared`/`rslave` LXC topology only after proving mount and
   unmount propagation in both directions on the exact Proxmox/LXC version.

!!! danger "Do not add a host mount over an active `/mnt/debrid`"

    A new bind mount hides the directory that was previously at that path. If
    DUMB is already configured, stop it, take independent backups, and migrate
    the mount and symlink trees deliberately. Never attach an empty host path
    over an active deployment and assume the old files moved into it.

For a custom propagation topology, verify all of the following before allowing
an Arr import or media-server scan:

```bash
# DUMB LXC
findmnt -R /mnt/debrid
findmnt -no TARGET,PROPAGATION /mnt/debrid

# Proxmox host and every consumer LXC
findmnt -R <shared-path>
readlink <representative-symlink>
```

Test a provider remount while each consumer is running. A consumer should see
the replacement mount without retaining `Transport endpoint is not connected`.
Also confirm that consumer unmounts cannot propagate back and tear down DUMB's
producer mount.

## Troubleshooting

### The DUMB page is unavailable

Inside the LXC:

```bash
systemctl status dumb --no-pager
journalctl -u dumb -n 200 --no-pager
ss -lntp | grep -E ':(8000|3005)\b'
```

The API normally listens on port `8000`; the user-facing frontend is port
`3005`. The LXC firewall and network must allow the frontend port from your
operator workstation.

### `/dev/fuse` is missing

On the Proxmox host, inspect the generated container configuration:

```bash
pct config <CTID> | grep -E 'features|dev/fuse'
```

The Community Scripts default enables FUSE. Stop and start the LXC after fixing
its configuration; restarting only the DUMB service cannot add a missing device
to the LXC.

### A managed service cannot find a runtime

Confirm the native toolchain and controller environment:

```bash
python3.11 --version
python3.12 --version
node --version
pnpm --version
go version
dotnet --info
rclone version
/opt/dumb/venv/bin/python -m pip check
```

Run `update` to repair the DUMB controller source/environment. Service-specific
install failures remain visible in `journalctl -u dumb` and can then be retried
from the DUMB UI.

### PostgreSQL reports a missing shared-memory segment

If several PostgreSQL-backed services fail together and the journal contains
`could not open shared memory segment "/PostgreSQL..."`, verify the native LXC
safeguard:

```bash
systemd-analyze cat-config systemd/logind.conf | grep -A2 dumb.conf
```

The effective configuration must include `RemoveIPC=no`. Run `update`, then
restart DUMB, if the drop-in is absent. A healthy restart recreates the
PostgreSQL shared-memory objects and keeps them after the managed UID's setup
session closes.

### Plex fails to install or cannot create its Cache directory

Older test builds created a direct `/etc/systemd/system/plexmediaserver.service`
mask before Plex was installed. Plex's Debian package rejects that path during
its pre-install check. If the package was then repaired manually, the generated
`/plex/Plex Media Server` tree could also remain owned by the package account.

Current LXC helpers use a supported systemd drop-in with an unmet condition.
That lets the Debian package install successfully without starting its own Plex
process; DUMB remains the only process supervisor and repairs the writable tree.

```bash
test ! -e /etc/systemd/system/plexmediaserver.service
systemctl cat plexmediaserver.service | grep -F 'ConditionPathExists=/run/dumb-allow-package-services'
systemctl is-active plexmediaserver.service
```

The first command should produce no output, the second should show the condition,
and the package-owned unit should report `inactive`. For an LXC created with an
older test build, reconcile the helper and restart the DUMB controller:

```bash
update
systemctl restart dumb
```

If `dpkg` still reports an interrupted installation, complete its pending work
after `update` has removed the legacy mask:

```bash
dpkg --configure -a
apt-get -f install
```

## Related pages

- [Getting Started](../getting-started/index.md)
- [Configuration](../features/configuration.md)
- [Docker deployment](docker.md)
- [Docker networking and ports](networking.md)
