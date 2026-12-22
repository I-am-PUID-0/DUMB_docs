---
title: Seerr Sync Guide
description: Configure one-way Seerr request replication across multiple DUMB-managed households or media stacks, with filtering and persistent sync state.
icon: lucide/refresh-ccw
---

# Seerr Sync

Seerr Sync copies requests from one primary Seerr instance to one or more subordinate instances. Each subordinate sends those requests to its own Sonarr/Radarr stack. It is one-way replication, not a shared request database or bidirectional sync.

Use it when independent stacks should receive the same requests—for example, separate Debrid and Usenet stacks, or libraries at two locations. Each stack still needs working indexers, download clients, profiles, and storage.

## Set it up

1. Open the primary Seerr service page and choose **Tools → Seerr Sync**.
2. Choose the role of each managed instance and select **Save role**. Use the external-instance editors for Seerr servers outside this DUMB installation.
3. Enter reachable URLs and API keys. Use **Test connection** for each external endpoint and correct errors before continuing. Review the sync options and polling interval.
4. Enable sync and select **Save to file**. Wait for **Seerr sync saved**, then reopen the panel to confirm the choices. **Apply in memory** is temporary.
5. Create an intended test request on the primary. Check sync status, the subordinate request, and the resulting Arr entry. If any step is missing, use the checks below before retrying the request.

<details class="geek-details" markdown="1">
<summary>Technical details: configuration ownership and API integration</summary>

Configuration is stored in the top-level `seerr_sync` block and each managed Seerr instance's `sync_role`. The [Seerr service guide](../services/core/seerr.md) documents fields and validation rules; the [API reference](../api/seerr-sync.md) covers status and failed-request reporting.
</details>



## Example: Debrid and Usenet stacks

```mermaid
flowchart LR
    accTitle: One-way Seerr request replication
    accDescr: The primary Seerr copies requests to a subordinate. Each instance sends requests to its own independent Arr stack.
    Primary[Primary Seerr] --> Debrid[Debrid Sonarr/Radarr]
    Primary --> Sync[Seerr Sync]
    Sync --> Secondary[Subordinate Seerr]
    Secondary --> Usenet[Usenet Sonarr/Radarr]
```

A request made on the primary is copied to the subordinate. The two Arr stacks resolve and download it independently; success on one does not prove success on the other.

## Check a missing request

| Check | What it rules out |
| --- | --- |
| Correct primary/subordinate roles | A request originating on the wrong instance |
| Reachable URL and valid API key | Authentication or container-network problems |
| Sync options and failed-request status | Filtering or a rejected replication attempt |
| Subordinate Seerr request and Arr entry | A downstream problem after replication |

Inspect the failed request before repeatedly retrying it. Seerr Sync does not repair an invalid quality profile, missing indexer, blocked download client, or unavailable media path.

## Clean up old connections

After removing a subordinate from the saved configuration, refresh **Seerr Sync**. Under **Subordinates**, select **Removed · Forget history** and confirm. This removes only that connection's local mappings and failures, not requests in either Seerr instance. A configured but unreachable subordinate is not a removed connection. If a sync or backup is running, wait for it to finish.

For TV requests with specific seasons, Seerr may report **No seasons available to request** when the seasons are already requested or available. DUMB rechecks this like a duplicate, without taking ownership. Existing failures are reassessed on the next eligible retry. A response without a request ID or a recognized explanation still counts as a failure.

When Seerr reports a duplicate request, DUMB waits up to a day before checking the same unchanged request again. It does not adopt the existing request for approval or deletion. A failed or incomplete primary poll skips synchronization rather than treating missing results as deletions.
