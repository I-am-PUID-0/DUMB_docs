---
title: DUMB FAQ
description: Check DUMB image contents, recover dashboard access, diagnose WebSocket problems, and investigate service restarts or container PID exhaustion.
icon: lucide/help-circle
---

# DUMB FAQ

Start here for image versions, dashboard access, and service startup problems.


### Does the DUMB image have the latest version of a service? { #does-the-dumb-image-have-the-latest-version-of-x }

The GitHub repository for **DUMB** uses continuous integration and deployment workflows to build and report image contents.

For example, the [Check for New Release Tags](https://github.com/I-am-PUID-0/DUMB/actions/workflows/fetch-latest-tags.yml) workflow is automated to run every three hours and check for updates to the various services/projects utilized in DUMB. If an update is found, the [Docker Image CI](https://github.com/I-am-PUID-0/DUMB/actions/workflows/docker-image.yml) workflow is called to build a new image with the latest services. 

<!-- dev:start -->
To pair DUMB `dev` with an unreleased frontend, maintainers can use the manual
[frontend image-build selection](../services/dumb/dumb-frontend.md#build-a-development-image-with-a-chosen-frontend).
Each frontend choice on DUMB `dev` publishes the normal `:dev` image tag, so
that tag follows the last published backend/frontend combination. Automatic builds
continue to select a tagged frontend release. Use a registry digest to retain an
exact image; selecting a frontend commit alone does not pin the backend.
<!-- dev:end -->

<!-- dev:start -->
### Why does the dashboard still look old after an image update?

An existing frontend source pin can select a different build at startup, even if automatic updates are off. Compare the installed frontend with the image and check the saved configuration and environment before clearing browser data. See [how to check or change the frontend selection](../services/dumb/dumb-frontend.md#frontend-pin). You do not need to delete the configuration volume.
<!-- dev:end -->

### What versions are in the latest **DUMB** image

The image often contains current upstream releases, but not every service is updated by the same workflow or at the same time. Compatibility pins and services installed at runtime can also differ from the image-build inputs. Treat the running service page/version marker and the relevant Docker build summary as authoritative.

To check, click on one of the [Docker Image CI](https://github.com/I-am-PUID-0/DUMB/actions/workflows/docker-image.yml) jobs to see the `Build Summary`

Example `Build Summary` below:
![Build Summary](../assets/images/build_summary.PNG)

**Visual guide:** [Choose the next check for a failed page, app, import or playback](general.md#find-the-next-check).

## Authentication

### How do I enable authentication?

Authentication can be enabled during the first-time setup or later via Settings:

1. Navigate to **Settings** in the sidebar
2. Find the **Authentication** section
3. Click **Enable Authentication**
4. If no users exist, create the first local account

See the [Authentication Guide](../features/authentication.md) for details.

### I'm locked out of DUMB - how do I reset authentication?

Use the [lockout recovery procedure](authentication.md#i-forgot-my-password-how-do-i-reset-it). Disabling authentication temporarily does not reset an existing user's password or remove its account.

### Why do I get "Invalid credentials" when logging in?

- Usernames are case-sensitive
- Verify the password is correct
- Check if your user account is disabled in Settings :material-arrow-right: User Management

### My session keeps expiring - what's wrong?

- Access tokens expire after 60 minutes by default
- The frontend should automatically refresh tokens
- If issues persist, clear browser storage and log in again
- Check if "Remember Me" was checked during login


## WebSocket and Real-time Updates

### Dashboard status is not updating in real-time

1. Check the WebSocket connection indicator in the header
2. Verify your browser supports WebSocket connections
3. Check for network/firewall issues blocking WebSocket
4. Try refreshing the page to reconnect

### Metrics page shows "Disconnected"

- The metrics WebSocket may have dropped
- The frontend will automatically reconnect
- If it persists, check DUMB API logs for errors


## Services

<!-- dev:start -->
### How do I collect a startup or memory sample without sharing my logs?

If a maintainer asks for a diagnostic run, use the exact `dumb-diagnostics` image
and digest they provide in a **separate test stack**. Use the [Docker setup
guide](../deployment/docker.md) with separate test volumes, no production
credentials or live databases, and a different container name. Never start two
containers against the same configuration or data directories. The diagnostic
image uses a snapshot of an already published DUMB image and adds a local
command, not a new port, dashboard or remote telemetry service.

The sampler needs no published ports. Omit the normal stack’s port mappings,
or choose an unused host port if you need the test dashboard (for example,
`127.0.0.1:13005:3005` instead of `3005:3005`).

With the test container named `dumb-test`, run the following. Omit `sudo` if
your account can already run Docker commands directly.

```bash
sudo docker exec dumb-test dumb-snapshot --samples 6 --interval 5
```

Each line shows startup phase, expected service and startup failure counts,
process and thread counts and summed resident memory in MiB. Shared memory can
be counted more than once; compare trends, not the total against a hard limit.
An unknown phase means no recognised startup state was available. Review the
output before sharing just those lines and the diagnostic image digest. Do not
attach environment dumps, complete logs or configuration files. Stop the test
stack afterwards; keep your usual image for normal use.
<!-- dev:end -->

### How do I access service UIs?

Open the service page's **Embedded UI** tab. The dashboard selects the route for that exact service instance. Direct native-port access requires an explicitly published Docker port; a configured listener alone is not reachable from the host.

See [Embedded service UIs](../features/embedded-ui.md) for routing and access protection.

### Why can no services start after the container has been running for days?

On older images, orphaned zombie processes from a bundled service can accumulate
until the container reaches its PID limit. New process and thread creation then
fails, affecting unrelated services and health checks.

Inspect the PID usage and exited processes while the container still accepts
commands:

```bash
docker exec <container> sh -c 'cat /sys/fs/cgroup/pids.current /sys/fs/cgroup/pids.max'
docker exec <container> ps -eo pid,ppid,stat,comm
```

Repeated `Z` process states with parent PID `1` and increasing PID usage are
consistent with this failure. Update to a DUMB image containing the container
init fix and recreate the container with the same persistent volumes. The new
init process collects orphaned children after they exit. If you override the
image entrypoint, enable Docker `--init` or Compose `init: true`.

Recreating or restarting interrupts running services; schedule it during a
maintenance window. A restart clears existing zombies, while raising the PID
limit only delays exhaustion if the processes continue accumulating. Preserve
service configuration and databases when recreating the container.

### A service keeps restarting - what should I do?

1. Check the service logs for error messages
2. Verify the service configuration is valid
3. Check if dependencies are running
4. Review auto-restart settings in the service config

See [Auto-restart](../features/auto-restart.md) for more information.
