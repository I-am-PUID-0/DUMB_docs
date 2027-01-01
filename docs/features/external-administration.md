---
development_only: true
title: External connection administration
description: Delegate connection permissions, review storage declarations and run optional checks as a restricted account without exposing the controller filesystem.
icon: lucide/shield-check
---

# Administer external connections

Use **Administration** to change who can manage [saved connections](external-connections.md), describe how apps see the same folders, or check two folders from DUMB. The host operator controls who can administer these settings and which directories can be selected.

## Enable administration on the host

1. Set up [private connection storage and authentication](external-connections.md#prepare-private-storage). Keep a working host login for recovery. Neither Docker nor the native Proxmox installer grants administration automatically.
2. In `access.json`, put the exact DUMB sign-in account in `manage`. A manager alone cannot edit the policy.
3. In the same private directory, create `admin.json` as a regular controller-owned file with mode `0600`. Replace the example account and directories below. For Docker, edit the existing host bind source. For a native installation, edit `/var/lib/dumb-external-connections` **inside the DUMB LXC**. No second mount is needed.

    ```json
    {
      "version": 1,
      "admins": ["local:operator"],
      "roots": [
        "/srv/downloads/complete",
        "/srv/media/movies",
        "/downloads/complete",
        "/media/inbox"
      ],
      "allow_probes": false,
      "allow_write_probes": false
    }
    ```

4. Sign in with that account. Open **Settings → Onboarding → Connect an existing service → Administration**. Verify that the named account is marked **Protected**. If the button is missing, check your management grant and that the installed dashboard and backend both support [connection administration](../api/process.md#external-connection-administration).

Each entry in `roots` approves **one exact absolute Linux path**, not a tree or pattern. Include the controller path and the paths each app sees. For example, the first, third and fourth entries above could all refer to the [same downloads folder](external-connections.md#declare-a-download-location-for-mappings). Use only trusted locations. A listed path can be selected for the controller as well as for a consumer. Never list a directory containing application settings or private data.

Only a host operator can change `admin.json` or the grants of a protected account. Keep at least one administrator in both lists. To transfer responsibility, add and test the replacement before removing the original account. For live file changes, use the [directory lock and atomic replacement procedure](external-connections.md#update-a-live-policy-or-storage-declaration) for each file, including `admin.json`.

## Review and save changes

Choose one document at a time:

- **Access:** enter an existing DUMB account as `local:username` or `oidc:subject`, choose **Add account**, then select its grants. **Inspect** lists connections. **Manage** includes inspection and allows connection changes. **Activity** and **Mappings** each also require **Manage**. Clear all grants to remove access; this does not delete the DUMB user.
- **Storage:** choose **Add location**. Enter a unique **Location ID** and **Label**, choose **Purpose** and select the **Controller path**. Choose **Add view**, then a **Consumer** and its **Path**. For a local instance enter the exact service and instance keys; for an external instance select the saved connection. DUMB checks the current registration and revision. Avoid overlapping folders in the same app's view.

1. Choose **Preview changes**. Compare **Current** and **Proposed**, including entries you did not intend to change. Saving replaces the **whole document**, not just the visible row. Preview does not write files or change a remote app.
2. Choose **Cancel** if anything differs. Otherwise check **I approve this replacement** and choose **Save changes** within five minutes.
3. Reopen the section and check the saved settings. If another user changed the configuration, the review expired or DUMB restarted, reload and review again. Do not repeat an uncertain save before [checking the files](#recover-a-previous-document).

Saving storage declarations neither mounts folders nor changes any remote settings. [Applying a native download mapping](external-connections.md#review-a-download-path-mapping) requires a separate review and permission. Remove references to a saved connection before disconnecting it.

## Check two storage locations

Diagnostics are off by default. To enable them, the host operator sets `allow_probes` to `true` and adds numeric `probe_uid` and `probe_gid` to `admin.json`. Use a dedicated **non-root** UID and GID with only the intended access in the controller's environment. Do not use the controller's administrator identity. Keep `allow_write_probes` false unless temporary test writes are also approved.

1. Save two distinct locations. In **Diagnostics**, choose **Source location** and **Destination location**.
2. Leave **Allow temporary writes and link tests** off for a read-only directory check. When the host permits it, selecting this option creates private temporary marker files and tests readback, hard links and symbolic links. Missing roots are never created.
3. Check **I approve this controller-only check** and choose **Run diagnostics**. Review **Controller results** for each directory and operation.

**Unknown** does not mean success. The same device or mount does not prove hard links work. These checks use an isolated worker as the host-approved account in DUMB's mount namespace. They do not establish access by an external service, playback or successful import.

The dashboard must be able to read this tab's cleanup warning before it allows storage edits or checks. If it cannot, restore access to tab storage and choose **Recheck tab storage**. A pending warning pauses storage edits and new checks until you verify cleanup. If the dashboard can confirm there is no pending warning but cannot save a new one, use a read-only check instead.

If a check is interrupted, open **Diagnostics** and note the **Configuration revision**, **Original source** and **Original destination** if shown. When the configuration still matches, verify the displayed locations on the controller. If the paths are missing or the configuration has changed, **do not substitute the current paths**.

The revision identifies the whole configuration. It is not a checksum of `storage.json`. Another save can replace `storage.previous.json`. Use a private copy only if a record from the time of the check ties that exact copy to the displayed revision, or independently confirms both original location IDs, controller paths and mounts. Sort the copy's locations by ID and count from 1. Verify that the two numbered entries match the recorded pair, in order, on the original mounts.

If no copy can be verified, preserve the warning and any evidence. Ask the controller operator to find the original snapshot or mount records. Do not delete files or acknowledge cleanup on a guess. A restart can release a worker reservation, but it cannot identify the original directories or prove cleanup.

Wait for the worker to exit. Inspect the two selected directories on the original mounts for matching `.dumb-check-<32hex>0` and `.dumb-check-<32hex>1` directories. Identify only the temporary `marker`, `probe-hard` and `probe-soft` entries that belong to that check. Never follow replacement links or delete recursively. If you cannot establish ownership, stop and investigate locally.

For manual cleanup, confirm that all previous check workers have exited. Remove only identified test entries and their empty scratch directories. **Sync both selected parent directories successfully**, even if no remnants were visible. Use the [two-directory sync example](remote-agents.md#recover-an-interrupted-storage-probe) with the controller's actual roots. On failure preserve the evidence, leave the warning in place and resolve the storage problem before another check. These controller diagnostics do not use an agent receipt.

After verifying cleanup, select **I verified cleanup on the controller** and **Acknowledge cleanup** if prompted. This clears a warning in the current dashboard tab only. It does not remove files, stop workers or prove cleanup on another host.

A timed-out check may still be waiting on the filesystem. While the worker is running, DUMB can refuse another check, an InfiniDysk migration or an installation backup. After confirming the worker has exited and verifying cleanup, run an authorized **read-only** check to clear any remaining reservation. If that is not possible, check for active work before arranging a safe controller restart. Acknowledging the dashboard warning does not release the worker.

## Recover a previous document

A save retains the prior document as `access.previous.json` or `storage.previous.json` in the private directory. The first storage save records an empty inventory if none existed. This is a single previous copy, not a history or a backup of credentials.

If a save is interrupted, an `access.pending.json` or `storage.pending.json` file may hold the document that was active just before the attempted change. Another dashboard save of that document is blocked while its pending file remains.

While `storage.pending.json` remains, DUMB also blocks connection edits, disconnects and mapping previews or changes. The previous storage document may still need those connections. You can inspect saved connections and view the active mapping options, but those options do not tell you which document to restore.

1. Stop the controller and preserve the active, previous and pending files privately. Do not assume which generation is current from the error alone.
2. Compare all available copies with the approved change. If the old document is still active, keep the existing previous copy. If the new document is active, the matching pending predecessor is the rollback copy. It may be identical to the previous copy if the interruption occurred just before DUMB cleared the pending file. Verify the identities, paths and grants before choosing which version to keep.
3. Restore the reviewed active and previous documents as controller-owned, mode-`0600` regular files. Move the pending file out of the active directory only after accounting for both versions. Do not restore an entire credential directory to recover permissions.
4. Start DUMB and confirm that the intended administrator can sign in, review current grants and load the declarations. If any generation is uncertain, keep the files intact for local review.
