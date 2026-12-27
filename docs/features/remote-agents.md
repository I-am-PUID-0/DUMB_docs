---
development_only: true
title: Remote agents
description: Pair a Linux host with DUMB, restrict storage and Docker actions, review changes in the dashboard and revoke access without deleting services.
icon: lucide/network
---

# Manage a host through a remote agent

A remote agent is a separate process on a Linux host. The host operator decides which storage checks and Docker actions it can perform. DUMB contacts it only when you request an operation. It does not automatically discover hosts or run commands supplied by the browser.

To connect an application's API without managing its host, use [external connections](external-connections.md) instead. Saving an application connection does not authorize Docker actions. An agent does not need an application API key.

## Use the dashboard

After an operator [pairs the host](#pair-a-host), sign in to DUMB with a permitted account.

1. Open **Settings → Onboarding → Remote agents** or choose **Remote agents** on the wizard's first service selection step.
2. Choose an **Agent node** and select **Read targets**. Check the node, target ID and available actions. The list contains only configured targets and allowed actions.
3. For storage, choose **Visibility** for a read-only check. For Docker, choose **Status**. After adoption, **Log summary** shows counts, not log messages, and **Metrics** shows resource observations. Use **Back to targets** to return.
4. To make a change, choose the corresponding review button, for example **Review restart**. Check the target and action. Select **Cancel** if anything differs. Otherwise check **I approve this action on the selected agent**, then choose **Apply restart** within two minutes.
5. Read the result. Use **Back to agents**, select the node again and request a fresh observation. Confirm application behavior separately; a running process does not prove playback or an import works.

!!! warning "A lost response does not mean the operation failed"

    Do not retry an interrupted change automatically. Check the host, actual container identity, service state and any pending recovery first. Select **Reload agents** and repeat the review only after deciding a new operation is appropriate.

If the dashboard reports an uncertain change or incomplete cleanup, inspect the affected host and [recover any interrupted probe](#recover-an-interrupted-storage-probe) first. When prompted, select **I checked the affected target and any temporary files**, then **Acknowledge inspection**. This only clears the warning for the current tab. It does not stop workers, remove receipts or override the agent's checks.

## Pair a host

This is an opt-in operator task. Start with storage visibility or a single status-only Docker target. Use a trusted network and restrict the agent listener to the DUMB controller. Do not publish the listener through a public route.

1. On the controller, [enable authentication and prepare private storage](external-connections.md#prepare-private-storage). The controller root is `/var/lib/dumb-external-connections` in Docker or the native DUMB LXC. On Docker use the existing dedicated host bind, not a second mount. Do not mount the Docker socket in the controller.
2. On the agent host, use a trusted, compatible DUMB source checkout and Python 3.11 or newer. The standalone agent uses the Python standard library. Choose a dedicated local directory outside the checkout, for example `/var/lib/dumb-agent`. Run storage-only agents as a restricted account with access just to the intended folders.
3. Choose a node ID such as `media`. On the controller create `nodes/media/` under its private root. Use mode `0700` for the private directories, including `nodes/`, and `0600` for regular files. Each side must own its own files and private directory as the account running that process. Keep ancestor directories trusted. Do not use symlinks or hard links.
4. Provision **different** client and server certificates using a dedicated trusted certificate authority. The controller needs a client certificate; the agent needs a server certificate with its reachable IP address as an IP subject alternative name. Use the corresponding client and server authentication purposes. In each peer directory put the trusted CA certificate in `ca.pem`, the local certificate in `cert.pem` and its matching unencrypted private key in `key.pem`. Never transfer one side's private key to the other or put the CA signing key on either side.
5. Verify each peer certificate's SHA-256 fingerprint through a trusted channel. For a certificate in the current directory, calculate the fingerprint of its DER bytes:

    ```bash
    set -o pipefail
    openssl x509 -in cert.pem -outform DER | sha256sum
    ```

6. Create `peer.json` in both peer directories: `nodes/media/` on the controller and the agent's private directory on its host. Replace the example IP and fingerprint. Use the agent's **bind IP** on the agent and the **destination IP** on the controller. The address must be a specific IP, not a hostname or wildcard. Use a port from 1024 to 65535. Both peers must use the same node ID.

    ```json
    {
      "version": 1,
      "node": "media",
      "address": "192.0.2.10",
      "port": 8443,
      "peer_sha256": "<other side's 64 lowercase hexadecimal digits>"
    }
    ```

    The controller pins the **agent** certificate. The agent pins the **controller** certificate. A pin does not replace normal certificate validation. Both sides require TLS 1.3.

### Test a new pairing before granting access

On a **new** agent, create `grants.json` in the agent's private directory with the following contents. Do not overwrite an existing agent's grants.

```json
{"version": 1, "targets": []}
```

From the matching DUMB source checkout on the agent host, start the listener in the foreground. Substitute your private directory if it differs. DUMB does not start this listener automatically.

```bash
python3 -m utils.remote_agent /var/lib/dumb-agent
```

On the controller, run this read-only check from the matching checkout as the account that owns the peer files. Replace `media` with the node ID you chose.

```bash
python3 -c 'from utils.remote_agent import RemoteAgent; print(RemoteAgent("/var/lib/dumb-external-connections/nodes/media").inventory())'
```

Check that the returned node ID matches and that `targets` is empty. This verifies the paired connection without granting storage or Docker access. If the ID differs, stop and check the pairing before adding targets. Stop the test listener with **Ctrl+C** before starting a listener in the following sections.

## Allow a storage check

On the agent, create `storage.json` in its private directory. Here `controller_path` refers to the path **as the agent process sees it**. These example roots must already be mounted. Replace them with the two intended folders.

```json
{
  "version": 1,
  "locations": [
    {"id": "downloads", "kind": "downloads", "label": "Incoming", "controller_path": "/srv/downloads/complete", "views": []},
    {"id": "movies", "kind": "library", "label": "Movies", "controller_path": "/srv/media/movies", "views": []}
  ]
}
```

In the same agent directory, create `grants.json`. The two IDs select these locations. They are not paths supplied by a client.

```json
{
  "version": 1,
  "targets": [
    {"id": "files", "kind": "storage", "actions": ["visibility"], "source": "downloads", "destination": "movies"}
  ]
}
```

On the controller, create `nodes.json` directly under `/var/lib/dumb-external-connections`, **not** under the peer directory. Replace the example accounts with the exact DUMB accounts already authorized in `access.json`.

```json
{
  "version": 1,
  "nodes": [
    {
      "id": "media",
      "inspect": ["local:reader"],
      "manage": ["local:operator"],
      "targets": [
        {"id": "files", "kind": "storage", "actions": ["visibility"]}
      ]
    }
  ]
}
```

Access requires both a connection policy grant and a node grant. Changing a target also requires management permission in **both** places. The agent's own grants independently limit each action. Only allow the actions you intend. Use up to 32 nodes and 32 targets per node. IDs start with a lowercase letter and use lowercase letters, digits, underscores or hyphens, up to 64 characters.

From the agent's source checkout, start the storage-only listener in the foreground:

```bash
python3 -m utils.remote_agent /var/lib/dumb-agent
```

Use **Read targets → Visibility** to check the two directories. This tests the agent's account and mount namespace, not a container's access to the same paths. To allow a temporary write and link test, add `probe` to this target's actions on **both** sides. Choose **Review probe** and approve only when temporary files are acceptable. Check the cleanup result. If cleanup is uncertain, inspect the exact locations before another test. No probe proves an automatic import.

Use storage locations separate from the agent's private directory. Do not use the private directory itself as a source or destination, even through a different mount path.

A busy directory can invalidate a write probe review. For example, another application may have added a file between preview and confirmation. If the agent reports that the target changed, check both locations and request a fresh review. If the outcome is uncertain, inspect the host first, even if the dashboard can no longer list the agent.

### Recover an interrupted storage probe

A write probe records its exact location IDs, roots and scratch names in a private `probe-<32hex>.json` receipt on the agent. A timeout, crash or incomplete cleanup can leave this receipt behind. **A directory that looks empty is not proof that the removal will survive a power loss.**

Any retained receipt or occupied probe slot blocks **all new write probes**, even for another location. There are four worker slots. Never delete or replace the private `worker-0.lock` through `worker-3.lock` files to bypass a busy slot. A read-only **Visibility** check can still run in an available slot if the agent can verify that the opened directories are independent of pending work, including after a restart. A different name or path alone is not enough.

A stalled **Visibility** check can also occupy a worker slot without creating a write receipt. If needed, restore access to the mount and wait for the worker to exit. Restarting the listener does not release a slot held by a running worker.

An unreadable receipt also prevents new writes. **Visibility** may still report the current directories, but that cannot prove where an earlier check ran or whether it cleaned up. If you cannot verify the receipt, preserve it and investigate locally. Never infer the scratch paths from the filename or remove a receipt just to unblock a check.

1. Stop the agent and confirm **all previous probe workers have exited**. A timeout or kill request alone is not confirmation. Keep the agent stopped throughout recovery. Preserve a separate private copy of the receipt and the original mount information before making changes.
2. Verify both original mounts and the identities of the source and destination directories. If either is uncertain, leave the receipt and all files intact and investigate locally. Identify the exact `.dumb-check-<32hex>0` and `.dumb-check-<32hex>1` directories from the receipt. Remove only confirmed test remnants (`marker`, `probe-hard` and `probe-soft`) and then the two empty scratch directories. Never follow a replacement link, rely on a name alone or delete recursively.
3. Confirm both scratch directories are absent. **Sync both original parent directories, even if the scratch directories were already gone.** On Linux with GNU Coreutils, substitute the two verified roots from the receipt in this example:

    ```bash
    sync -- /srv/downloads/complete /srv/media/movies
    ```

    If either sync fails or cannot be verified, **leave the receipt in place**. Do not restart the agent or clear the warning. Resolve the storage problem first.
4. Only after both syncs succeed, remove the single matching receipt from the agent's private directory. **Sync the agent directory after removing the receipt**; substitute your actual private directory:

    ```bash
    sync -- /var/lib/dumb-agent
    ```

5. If that final sync fails, the receipt removal is uncertain. Keep the private evidence and agent stopped until you have verified the receipt state and successfully synced the directory. If any identity is uncertain, stop and investigate locally. Otherwise restart the agent, check **Visibility** and review any new write separately.

## Allow a Docker target

!!! warning "Docker access is privileged"

    Only the agent performing Docker operations needs access to the local Docker daemon. Protect that account and its configuration as privileged. Never expose the socket to the dashboard or a network listener. If you only need storage checks, keep the storage-only listener and omit Docker targets.

Install Docker on the agent host. The agent uses `/usr/bin/docker` with the local Unix socket `/var/run/docker.sock`. Managed deployment also needs the Docker Compose v2 plugin. Add this target to the agent's `grants.json` and to the matching controller node's `targets` list, retaining any other targets:

```json
{"id": "movies", "kind": "docker", "actions": ["status", "adopt", "logs", "metrics", "start", "stop", "restart"]}
```

For an existing standalone container, create `docker-movies.json` on the agent. Replace the example container name:

```json
{"version": 1, "container": "movies"}
```

For an existing Compose service, specify its exact project and service as well:

```json
{"version": 1, "container": "movies", "compose": {"project": "media", "service": "radarr"}}
```

Run the Docker-enabled listener **instead of** the storage-only listener:

```bash
python3 -m utils.remote_docker /var/lib/dumb-agent
```

Check **Status**, confirm the container and Compose identity on the host, then choose **Review adopt**. Approval binds the target to that container's immutable ID in `adopted-movies.json`. Keep this state private. If another tool replaces the container, stop and reconcile the identity on the host. A reused name is not proof it is the same container.

Adoption does not transfer deployment ownership. Continue to update an externally managed Compose project with its existing tools.

## Deploy and update a dedicated Compose service

For a **new**, agent-managed service, reserve an unused container name and a dedicated, empty, single-service Compose project. Use a separate target, for example `worker`. Grant `status`, `deploy` and only the lifecycle and recovery actions you need in both target lists. Do not use `adopt` for this path.

Create `docker-worker.json` on the agent. Replace the placeholder below with a real, locally cached image digest and choose a non-root numeric UID and GID appropriate for that image. The agent never pulls or builds images.

```json
{
  "version": 1,
  "container": "worker",
  "compose": {
    "project": "worker",
    "service": "worker",
    "current": {
      "image": "registry.example.org/media@sha256:<64 lowercase hexadecimal digits>",
      "user": "1000:1000",
      "network": "none",
      "restart": "no"
    }
  }
}
```

The container has a read-only root, dropped capabilities, no new privileges, a 256-process limit and temporary `/tmp` and `/run` filesystems. Check that the image supports these restrictions. Optional fields inside `current`:

| Field | Effect |
| --- | --- |
| `restart` | `no` or `unless-stopped` |
| `network` | `none` by default, or `bridge` |
| `port` and `target_port` | Supply both as numbers from 1024 to 65535 with bridge networking. The host port binds only to agent loopback. |
| `config_volume` and `media_volume` | Existing named volumes mounted at `/config` read/write and `/media` read-only, respectively |
| `cache_name` | Temporary storage under `/var/cache/<name>` |

1. Review the complete local specification, volume ownership and downtime. Choose **Review deploy**, approve and verify the service on the host.
2. Before updating, make an independent backup of application data. Keep the old image available. Set `previous` inside `compose` to the **exact old** `current` object. Set `current` to the desired replacement. Choose **Review update** only after confirming the running service still matches the prior managed release.
3. To roll back, keep both specifications and images available. The active release must match `current`. Choose **Review rollback** to recreate `previous`.

Automatic rollback after a failed update requires `rollback` permission on **both** the controller and the agent for that target. DUMB must also verify that the failed replacement belongs to this update and uses the expected image. An unavailable status check alone is not proof that the replacement failed. If the result is uncertain, inspect the host before retrying. Never assume rollback ran or succeeded.

Rollback changes the container specification, **not** application data, databases or volume contents. Recheck the actual service, data compatibility and any migration before proceeding.

### Reconcile an interrupted Compose change

If Docker changed a container but the agent stopped before recording the result, further changes can be blocked by a private `pending-<target>.json` receipt. **Do not repeat the deployment or delete the receipt.** A container with the expected name is not enough to establish ownership.

1. Stop the listener on the agent host. Confirm no deployment, rollback or other Compose operation is still running. Keep other management tools idle and preserve the target policy, receipt and adoption record privately.
2. Check the actual container name, full ID, image, state and health. Verify the Compose project and service, including that the project has no other members. Compare the `io.dumb.agent.operation` and `io.dumb.agent.release` labels with the intended change. If the original container is unchanged, verify its prior ID and release instead.
3. For the example target `worker`, set `container_id` to the verified full ID and `operation` to the 32-character operation value in `pending-worker.json`. Run this from the matching checkout as the agent account:

    ```bash
    python3 -m utils.remote_docker /var/lib/dumb-agent \
      --reconcile worker --expect-id "$container_id" --expect-operation "$operation"
    ```

    Use the literal `absent` instead of an ID only if you have independently verified that the container is absent, its project is empty and no deployment remains in progress. This can retire a stale local ownership record.

4. Reconciliation updates the agent's private records only. It does not start, replace, remove or repair containers. On success, retain the `reconciled-<target>-<operation>.json` evidence, restart the listener and check **Status**. If ownership, policy or health cannot be verified, keep the evidence and investigate on the host. Do not edit ownership records by hand.

### If automatic rollback was interrupted

The failed update may still be present even though the receipt records a rollback. Follow the host checks above first. If the original release was restored, use ordinary reconciliation. **Do not treat the failed container as a successful rollback.**

If the container is still `exited`, `dead` or `unhealthy`, verify its full ID against `failed_id`, its operation label against `failed_operation` and its image and release against `current`. Only if all match, add `--retain-failed-update` to the reconciliation command above. Use the failed container's full ID for `--expect-id` and the pending rollback's `operation` for `--expect-operation`, not the failed update's operation.

The result `failed_update_retained` records ownership only. The container has not been repaired or replaced. Restart the listener, check **Status** and separately review and approve a rollback if appropriate. If the receipt lacks `failed_id` or any identity is uncertain, do not use this option. Preserve the receipt and investigate on the host.

## Revoke or troubleshoot access

- **Inspection warning with controls unavailable:** inspect the affected target on the host first. Return to Settings to acknowledge inspection when access is restored. Acknowledgement does not resolve a connection or permission error.
- **Controller busy:** let active requests finish before retrying. The controller limits concurrent exchanges per agent, per account and across the controller process. Check the host before retrying any change with an uncertain outcome.

- **No node or missing action:** check the authenticated account, connection grants, node policy and agent target grants. A storage-only agent cannot handle Docker targets.
- **Agent unavailable:** verify the specific address, firewall, clock, certificates, fingerprints, private file permissions and matching protocol. The controller does not queue work while the agent is offline.
- **Review expired, state changed or agent restarted:** check actual state and request a new review. For uncertain changes, inspect the host first.
- **Revoke:** remove the node or grant on the controller and withdraw its permission on the agent. Remove the peer file or replace the approved peer pin to break pairing. Coordinate changes with running operations. Restart the listener after changing its bind address. Revocation does not undo completed changes or remove containers, volumes or media.

See the [remote agent API](../api/remote-agents.md) for client request and response boundaries.
