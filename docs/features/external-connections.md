---
development_only: true
title: External service connections
description: Test and manage existing media apps in DUMB, rotate credentials, transfer saved definitions and disconnect a server without removing its data.
icon: lucide/unplug
---

# Connect an existing media service

Use **Connect an existing service** to save an API connection without installing another copy of the app. You can keep a built-in Radarr for one library and register a separate Radarr for another. Give them different display names so you can tell them apart.

Saving a connection **does not** start monitoring, set up downloads, verify shared storage, expose a public route or let DUMB control the remote process. It does not change your local service selections.

!!! note "Already using an external server in the setup checklist?"

    The [Existing external services](setup-checklist.md#connect-the-running-apps) list belongs to a setup workflow. DUMB does not enroll those servers automatically or copy their saved keys. You can [adopt a definition explicitly](#back-up-or-adopt-connection-definitions). Clearing a setup selection does not disconnect a saved connection, and disconnecting does not clear the setup record.

## Before connecting

Use a dashboard and backend that support external connections. An operator must enable [DUMB authentication](authentication.md), [prepare private storage and permissions](#prepare-private-storage) and grant your account access. A login alone does not grant permission. With inspection access you can view saved connections but cannot add or remove them.

With [host-approved administration](external-administration.md), a designated manager can also review access grants and storage declarations and run optional controller-only checks. Ordinary connection access does not grant this role.

## Test and save a connection

Choose among the applications your backend offers. Older versions list only Radarr and Sonarr. The check does not install software or change remote settings.

| Application | What to enter | What the test checks |
| --- | --- | --- |
| Radarr, Sonarr, Lidarr, Whisparr | Application API key | App and version, library root count |
| Prowlarr | Application API key | App and version, indexer API access |
| Plex | Plex token | Server identity, version and library section count |
| Jellyfin, Emby | Server API key | Server identity, product and version |
| SABnzbd | Full API key, not the NZB submission key | Queue API and version |
| qBittorrent | Web UI username and password | Temporary sign-in, app and Web API versions, then a sign-out attempt |
| Seerr | Application API key | Authenticated user and server version |

For SABnzbd, qBittorrent and Seerr, a successful check establishes the expected API behavior, product and version plus any available account information. It does **not** uniquely identify the physical server. Verify the intended address and TLS settings before sending a credential.

qBittorrent checks create a temporary login session. DUMB uses its issued cookie to request logout. An interrupted check or failed logout may leave that session active until it expires. Inspect the sessions in qBittorrent and revoke any unexpected access before trying again.

Only Radarr and Sonarr offer the separate **View activity** and **Path mapping** controls. A missing count is not a report of zero libraries.

1. Open **Settings → Onboarding → Connect an existing service**. You do not need to relaunch the wizard. During initial onboarding, the same button is on the service selection step.
2. Under **New connection**, choose an **Application** and enter a **Display name**. This name is visible to other authorized users. Never put an address, API key or other sensitive information in it.
3. Enter the **API base URL** as reachable from DUMB, including any reverse proxy base path, for example `https://media.example.org/movies`. Do not append an API endpoint such as `/api/v3`, include credentials in the URL or use an address that redirects. Enter the credential separately: **Plex token**, **Username** and **Password** for qBittorrent, or **API key** for the other apps.
4. Enable **Allow a private network address** only for a trusted private destination. Use HTTPS and keep **Verify TLS certificate** on. HTTP does not protect your key in transit; turning off verification means DUMB cannot verify the server's identity.
5. Select **Test connection**. This sends the credential to the selected server for verification. Review the application, version and any reported root or section count. This count does not prove DUMB or another app can access the files.
6. Choose **Cancel** to discard the review, or **Confirm connection** to recheck the server and save the connection. Check **Saved connections** for the name, application and short ID. The form does not show the stored key.

Confirm within five minutes using the same account and inputs. If anything changes or the controller restarts, test again. If you lose the response while saving, **Reload connections** before trying again.

On compatible controllers, DUMB may reject a display name that looks like an address or credential. If it detects a matching pattern in a saved name, it shows **External service** and the short ID without changing the stored name. An archive preview may also show a neutral name. These checks cannot catch every secret. Review names yourself and use **Edit connection** to replace sensitive text before sharing or exporting.

## Test or update a saved connection

In **Saved connections**, select **Test saved connection** to check the current credential at its saved address. This is a one-time request, not monitoring. It does not show the credential.

To change a connection, remove its references from the [storage declarations](#declare-a-download-location-for-mappings) first. Record the previous selections so you can recreate them against the new revision.

1. Select **Edit connection** beside the intended server. Review the **Display name**.
2. To rotate the login at the same address, select **Replace credentials**. To change the destination or network settings, select **Change address or trust settings** and enter the complete address, private network and TLS choices, and a fresh credential. DUMB does not send the saved secret to a different destination.
3. Select **Preview changes**. Check the identity and version. Select **Cancel** if anything differs or **Confirm changes** to recheck and save.
4. Reload the list, run **Test saved connection** and review any storage views you removed. The saved ID stays the same, but a successful edit changes the revision. Do not reuse a previous approval or storage revision.

This updates the copy DUMB uses. It does not change a password or issue a new token in the remote application. If a save is interrupted, reload and [check the outcome](#if-a-connection-fails) before attempting another change.

**If the saved credential is missing or an interrupted edit left it out of sync**, use **Change address or trust settings**, even when the server has not moved. Re-enter the verified address without any embedded key, confirm the display name and both trust settings, and supply a fresh credential. **Replace credentials** alone cannot verify an address when the previous key is unverified. A connection already retired by disconnect cannot be repaired this way.

## Back up or adopt connection definitions

Open **Backup and recovery** in the external connections dialog. This is separate from [installation backups](installation-backups.md). A definition contains the app type, display name, address and private network and TLS choices. It does **not** include credentials, grants, IDs, revisions, storage mappings, media or remote application data.

- **Export definitions:** choose a strong, unique **Passphrase** of 12–256 characters and select **Download encrypted file**. Confirm that `dumb-external-definitions.txt` downloaded. Store the file and passphrase separately. DUMB cannot recover a lost passphrase.
- **Restore definitions:** select the **Archive file** (at most 256 KiB), enter the original passphrase and choose **Preview definitions**.
- **Adopt from setup:** enter the 32-character lowercase hexadecimal **Setup plan ID**, not the run ID, then choose **Preview definitions**. Only the specified retained plan is read. Nothing is scanned, and saved setup credentials and selections are not copied or changed.

Previews can reveal private addresses. Verify the source of the file or plan before using it. Neither preview contacts a server or enrolls a connection. Choose **Use definition** for one entry, verify the address and trust settings again, supply fresh credentials, then choose **Test connection** and **Confirm connection**. Repeat for other entries only if needed. An existing connection is not overwritten; [edit it instead](#test-or-update-a-saved-connection).

**If only some setup entries appear:** a plan can contain both eligible and unsupported external Arr entries. **Setup entries unavailable on this controller** counts entries that this controller cannot offer. The other eligible definitions remain available. **No eligible definitions found** means there is nothing to select; it does not mean the original entries were deleted. Check the plan ID, app support and saved addresses. DUMB skips incomplete or redacted entries. If entries point to the same destination, DUMB skips all of them rather than picking one. A blank display name or one containing the server address falls back to the setup entry ID. Check the address rather than relying on a shortened name.

**If the whole preview fails:** check for sensitive information in the original labels and addresses. DUMB can reject the complete review rather than return unsafe details. An encrypted archive is checked as a whole, not filtered like a mixed setup plan. Keep the original file intact, verify its passphrase and use a controller that supports the exported applications. Do not publish the file or paste its contents into a support report.

**If setup was edited:** wait until any save finishes, then preview again. DUMB compares the retained connection details with the plan you selected. If an address or trust setting has changed since that plan was created, use a new plan containing the intended settings or enter the connection manually. Do not edit saved setup files to make them match.

**If export is refused:** DUMB checks the saved connection names and addresses against the credentials it holds. A missing or retired credential, or a credential embedded in a name or proxy path, can block the entire export. Review the affected connections privately. Replace or recover missing credentials and use a clean base address and display name. If a secret was exposed, rotate it in the application and update its other clients. Never put credentials in a URL.

A common qBittorrent username can also match an unrelated display name or part of an address. Choose a distinct name and a verified address that does not contain the login. Do not change the destination just to bypass the check.

After recovering a missing or out-of-sync credential, DUMB cannot check the other definitions against the lost credential. Export stays blocked until you [review each remaining connection](#test-or-update-a-saved-connection) using **Change address or trust settings**. Check the name, enter a clean full address, confirm both trust choices and supply fresh credentials. A rename or key-only change does not complete this review.

Older plans without a verified credential history cannot be adopted, even if the saved addresses look correct. A plan that exposed a key in its metadata can remain ineligible after the key changes. Adoption also requires the private setup filesystem to preserve user extended attributes. If a restore, an older controller or the filesystem loses that evidence, use a new plan on supported storage or enter the connection manually. Setup itself can still run. Do not add attributes by hand or restore old credentials to bypass the check.

## Before switching to an older controller

Finish any interrupted disconnect on the compatible controller first. Older versions cannot verify the record of which other connections were checked during retirement. A downgrade is not a way to clear a pending export review.

Controllers with expanded application support keep Radarr and Sonarr records in `registry/external-instances.json` and additional families in `registry/external-applications.json` under the [private connection directory](#prepare-private-storage). Older controllers cannot manage the additional records. An empty or shorter list on an old version does not mean those credentials were retired.

1. While the compatible controller is running, [export encrypted definitions](#back-up-or-adopt-connection-definitions) and keep the passphrase separately. Record any storage references you need to recreate. The export does not include credentials or grants.
2. For each family the older controller cannot manage, detach its storage references, then [disconnect it](#disconnect-without-deleting-the-remote-service) and verify the saved list. Preserve unrelated connections and policy entries.
3. Stop the controller before making a private-directory backup. Protect the complete copy as sensitive data. Never merge the two registry files or restore stale key files over current credentials.
4. Check whether the older version supports the policy fields in use before starting it. Preserve your reviewed configuration separately. If you already downgraded and need to retire a connection, return to a compatible version first. Do not delete individual registry rows or keys by hand.

### If connections are unavailable after upgrading again

If you skipped the disconnect step, an older controller may have added a destination already recorded in the other registry or pushed the combined total above 32. The newer controller refuses to use an inconsistent inventory. Stop it and preserve a private backup of the entire connection directory. If you can identify the conflicting or excess entries, run the older controller alone and use **Disconnect** only on those entries it added. Stop it, return to the compatible version and verify **Saved connections**. If you cannot establish which entries were added, keep the evidence and investigate before proceeding. Never edit registry or credential files by hand.

## View queue and library activity

In **Saved connections**, choose **View activity** beside the intended server. DUMB checks that connection and shows a read-only summary. It does not open the remote web interface or start background monitoring.

- **Queue:** the total covers the whole queue. The counts for downloading, paused, queued and other states cover only the returned sample from the first page (up to 50 items). For example, if the total is 80 and the sample is 50, those counts describe 50 items, not all 80.
- **Library:** the app reports how many root folders it has and, when available, how many it can access. Unknown does not mean zero. This does not test access from DUMB or another container.

Choose **Refresh activity** for a new reading or **Back to connections** to leave the view. If the connection changes or is removed, reload the list before choosing it again. If the view is unavailable, check your sign-in, [activity permission](#allow-activity-views) and the server's availability. Use the app itself for individual queue items or changes.

## Review a download path mapping

Use this when a downloader and Radarr or Sonarr see the same completed files at different paths. A mapping tells **the external app** how to translate that path. It does not mount storage, move files, configure a new client or change a library root.

Before starting, have the operator [declare the shared folder and grant mapping access](#declare-a-download-location-for-mappings). Verify that the same completed files are already visible to both apps. In the external Radarr or Sonarr, identify the enabled SABnzbd or qBittorrent client you intend to use. If needed, use that application's own authenticated `GET /api/v3/downloadclient` response to match the client name and host to its numeric `id`. Do not share the response or paste its credentials into DUMB.

1. In **Saved connections**, choose **Path mapping** beside the correct server. Under **Declared download location**, select the matching folder and downloader. If no choice is available, verify the storage declaration and current connection revision.
2. Enter the **Download client ID** from Radarr or Sonarr, not a port, DUMB service ID or storage key. Select **Preview mapping**. This step does not write to the application.
3. Verify the selected client, both paths and the proposed action. **Remote path** is what the downloader reports (for example, `/downloads/complete`). **Local path** is how Radarr or Sonarr sees those files (for example, `/media/inbox`), not the controller's path.
4. Select **Cancel** if anything differs. Otherwise select **I authorize this mapping in the external service**, then **Apply mapping** within five minutes. Changing the selection requires a new preview. An exact mapping already present needs no new entry.
5. Review **Mapping created** or **Mapping already present** and the returned mapping ID. Check the result in the external app's **Settings → Download Clients → Remote Path Mappings**. DUMB reads back a new setting, but this does not prove the mount works or an automatic import succeeded. Verify the files and a real import separately.

Remote path mappings apply by **host**, not by client ID or port. DUMB refuses ambiguous shared hosts, disabled or mismatched clients and conflicting overlapping paths rather than replacing a mapping. If the request fails after submission or the result is uncertain, check the native mapping before deciding whether another preview is needed. Do not retry automatically.

## Disconnect without deleting the remote service

DUMB can block disconnect or credential rotation if another saved name or address contains the credential being retired. Review the other definitions privately and correct the affected name or address first. Do not delete private key files to work around the check. If a credential was exposed, rotate it in the remote application and update its clients.

If two definitions contain each other's credentials, use **Change address or trust settings** to correct one connection, then the other. Remove the exposed text completely from both names and addresses. Confirm each change separately. Export remains blocked between changes. If saving a clean replacement was interrupted, check private storage and confirm a fresh full review. Do not remove the review markers manually.

If a storage declaration references this connection, disconnect is blocked. An unreadable or invalid declaration must also be corrected before DUMB can check for references. Check the affected workflow, remove only that connection's references from `storage.json` and reload the list. Removing a declaration does **not** delete the native mapping. Review any mapping you no longer need directly in Radarr or Sonarr.

Under **Saved connections**, check the application, display name and short ID. Choose **Disconnect**, then **Confirm disconnect**. Check that the selected entry disappears. A different entry with the same name is a different connection.

DUMB forgets its active local key and removes the connection. It does not uninstall the remote app, delete media, change setup history, invalidate the API key on the remote server or rewrite historical backups. If the key was exposed, rotate it in the remote application and update its other clients separately.

## Prepare private storage

This is an **optional operator task**. DUMB does not create these directories or grant access automatically. Keep the private files on a local, persistent filesystem. Do not share this directory with managed apps or place it inside, mount it under, or alias it into configuration, data, media or backup locations.

1. For [Docker](../deployment/docker.md#optional-external-connections), prepare the directory on the Docker host. For [native Proxmox](../deployment/proxmox.md#existing-plex-or-arr-applications-in-other-lxcs), prepare it **inside the DUMB LXC**. Use the DUMB controller's effective UID and GID, **not** the service `PUID` and `PGID`. Account for host-to-container ID mapping.
2. Create `/var/lib/dumb-external-connections` and two separate subdirectories, `registry/` and `credentials/`, on the same filesystem. All three directories must be controller-owned with mode `0700`. Use real directories, not symlinks.
3. Create `access.json` directly in the parent directory as a controller-owned regular file with mode `0600`. Replace `local:operator` below with the exact account that should manage connections. Do not put any passwords or API keys in this file.

    ```json
    {"version": 1, "inspect": [], "manage": ["local:operator"]}
    ```

4. Add read-only accounts to `inspect`. Accounts in `manage` can also inspect. Use `local:username` for local accounts or `oidc:subject` for the subject in the **DUMB session**. For OIDC this is the username DUMB resolved at login, not necessarily the provider's raw subject. Wildcards are not supported. DUMB reads the policy on each request.
5. On Docker, add the dedicated bind mount before testing. Open **Connect an existing service** with a permitted account and verify the list loads. An empty list means no connections have been saved.

!!! warning "Protect the private directory"

    The controller stores credentials in private files without encryption. Treat encoded logins as plaintext too. A [DUMB installation backup](installation-backups.md#what-an-installation-backup-contains) does not include this directory. Host or guest backups may include it. Protect them as sensitive data. On a fresh recovery, provision the storage and policy again and explicitly reconnect with current credentials. Do not replay setup runs or restore old key files over current state.

### Allow activity views

This is optional. First check that the backend [supports the activity view](../api/process.md#external-connection-activity). Older connection policies reject unknown fields; omit `activity` on those versions, including before a downgrade.

To enable the view, include the same exact account in both `manage` and `activity` in `access.json`. Preserve existing grants. For example:

```json
{"version": 1, "inspect": [], "manage": ["local:operator"], "activity": ["local:operator"]}
```

Management access alone does not enable activity. Inspection alone is insufficient, even if the account appears in `activity`. Do not grant management just to let someone see the queue: it also lets them save and disconnect services. Remove the account from `activity` to withdraw view access on subsequent requests.

### Declare a download location for mappings

This optional feature lets a manager add a remote path mapping **in the external application**. Check [mapping support](../api/process.md#external-download-mappings) before adding the `mappings` field to `access.json`. Omit it on older backends, including before downgrading. Keep other grants intact. Only an exact account listed in both `manage` and `mappings` can review or apply mappings. Neither inspection nor activity access grants this permission.

```json
{"version": 1, "inspect": [], "manage": ["local:operator"], "mappings": ["local:operator"]}
```

Create `storage.json` alongside `access.json` in `/var/lib/dumb-external-connections`. Make it a regular controller-owned file with mode `0600`, not a link. Never include credentials. Replace the example values:

- Choose a unique location ID and label. Start the ID with a lowercase letter and use only lowercase letters, digits, underscores or hyphens (up to 64 characters). Only `downloads` locations are offered. Use the directory as DUMB sees it for `controller_path`.
- For `local`, specify the downloader family (`sabnzbd` or `qbittorrent`), its exact instance key and the folder it reports. The key identifies this declared producer; it is not the numeric client ID in Radarr or Sonarr.
- For `external_api`, copy the full `id` into `key`, plus `revision` and `service_key`, from the [saved connections list](../api/process.md#external-connections). Do not use the short dashboard ID. Supply the same folder as seen by this Radarr or Sonarr.

```json
{
  "version": 1,
  "locations": [
    {
      "id": "completed",
      "kind": "downloads",
      "label": "Completed downloads",
      "controller_path": "/srv/downloads/complete",
      "views": [
        {
          "provider": "local",
          "service_key": "sabnzbd",
          "key": "Primary",
          "path": "/downloads/complete"
        },
        {
          "provider": "external_api",
          "service_key": "radarr",
          "key": "11111111111141118111111111111111",
          "revision": "22222222222242228222222222222222",
          "path": "/media/inbox"
        }
      ]
    }
  ]
}
```

Use absolute Linux directory paths without trailing slashes, duplicate separators or `..`. Avoid overlapping locations in any one service's view. The example describes three names for the same files. Declaring them does not create mounts or grant access.

### Update a live policy or storage declaration

Coordinate changes to `access.json` and `storage.json` with anyone using the connections. **Do not edit either file in place.** An operation already in progress may finish under the previous policy.

Prepare a complete replacement in the same private directory, for example `storage.next`. Verify its contents, controller ownership and mode `0600` before replacing the current file. As the controller owner, take an exclusive lock on the **directory itself** while renaming the file:

```bash
flock -x /var/lib/dumb-external-connections mv -- \
  /var/lib/dumb-external-connections/storage.next \
  /var/lib/dumb-external-connections/storage.json
```

For the access policy, use `access.next` and `access.json` instead. On Docker, lock the actual bind-mounted directory, not a copy. The command waits for other operations using the same lock. If you cannot take that lock, stop DUMB before replacing the file. Reload connections and start a new review after any change.

## If a connection change was interrupted

Signing in again or refreshing a session can close the dialog while DUMB is saving a change. If you see **An earlier connection change may have been applied**, do not repeat it yet. The warning does not store the account, server, credential or action.

- **Connect:** reload **Saved connections** and compare the IDs with your list from before the change. Names can repeat, and a lost confirmation may leave you without the new ID. The list does not show addresses. If the result is unclear, privately [export the current definitions and preview that archive](#back-up-or-adopt-connection-definitions). Check for the intended application and full address without choosing **Use definition**. The archive shows destinations, not IDs. If you cannot verify whether the destination is already saved, ask the controller operator to check before connecting again.
- **Address or trust change:** neither the saved list nor the edit form shows the current address and trust settings. Verify the intended destination independently. Start a fresh edit, choose **Change address or trust settings**, enter the full address and both trust choices, and supply a fresh credential. Confirm the review and wait for a successful save before acknowledging the warning.
- **Credential rotation:** **Test saved connection** checks whether the saved credential works. If both credentials are valid, a successful test cannot tell you which one DUMB saved. Keep the old credential valid while you reconcile the change. If needed, start a fresh edit with **Replace credentials**, supply the intended credential, confirm the review and wait for a successful save. If DUMB requires the full destination, follow the [saved connection recovery steps](#test-or-update-a-saved-connection). Test again before retiring the old credential, and check whether other clients still use it.
- **Disconnect:** check whether the original entry disappeared. If it remains, its key may already be retired. A failed test or a dashboard message about a busy connection or storage dependency does not identify the cause. Before retrying, ask the controller operator to [verify the interrupted disconnect](#if-a-connection-fails).
- **Path mapping:** check the mapping in the external application itself. Reloading the connection list cannot confirm a remote write.
- **Administration:** reload the grants or storage declarations. If a save is still blocked, follow [document recovery](external-administration.md#recover-a-previous-document).

Choose **Acknowledge connection check** only after verification. This clears the warning in the current tab. It does not finish, repeat or undo the change.

## If a connection fails

- **Button missing:** check the backend version and the installed dashboard under **Tools → Updates**. A saved [frontend source selection](../services/dumb/dumb-frontend.md#frontend-pin) can keep an older dashboard after a Docker image or native controller update. Both components must support external connections.
- **Sign-in or permission error:** sign in again, then check that DUMB authentication is enabled and that the correct account has the required permission.
- **Test failed:** check the address from DUMB's network, certificate, API key, application type and base path. Do not share the key or a full request body in support reports.
- **Duplicate or changed connection:** select **Reload connections** and review the current entries. A different name does not make the same destination a new server.
- **Storage error or uncertain result:** check the mount, policy and ownership, then reload. A listed entry is not proof that its key is still active.
- **Interrupted disconnect:** pause other connection edits. The dashboard uses the same message for several conflicts. Do not disconnect other entries based on that message. Ask the controller operator to check the original request's HTTP 409 response detail privately, if available, and verify the affected entry and dependencies before deciding whether to retry. Do not replay a disconnect just to get the response.
    - If the controller confirms that other connections changed, restore their previously checked, credential-free names and addresses or arrange to disconnect only the new or changed entries.
    - If the controller explicitly reports that no checks were saved, ask the operator to distinguish active connections from interrupted retirements. DUMB can recognize another fully retired key for the exact saved revision. An active or unverified entry still blocks the retry. Verify private storage first. If disconnecting other entries is necessary, plan for lost local credentials, dependencies and re-enrollment before approving any removal.
    - If the cause is unclear, keep the records intact and investigate with the operator. Never restore an old key or delete records by hand.

For clients, see the [external connections API](../api/process.md#external-connections).
