---
development_only: true
title: Security monitoring
description: Turn on DUMB security monitoring, review process and connection history, investigate findings and control who can see the data.
icon: lucide/shield-check
---

# Security monitoring

Open **Workspace → Security** to see which apps are listening for connections, investigate unusual activity and review what changed while the dashboard was closed. Security monitoring records observations and raises findings. It does **not** block traffic, stop processes or change file permissions.

## Turn on monitoring

1. Enable [DUMB authentication](authentication.md) and sign in. A login to Plex or another embedded app is not a DUMB login.
2. Open **Security → Settings**. Monitoring starts **Disabled**, including after an upgrade from a version without this feature.
3. Choose **Standard** for regular process and connection history, or **Minimal** to reduce background work. Review retention and alert settings, then select **Save settings**.
4. Check **Overview** for the active profile, collection health and the time of the latest scan. Open **Processes** and compare a running service with its entry on the dashboard.
5. On **Network**, check a known listener against the service's configured port. With **Minimal**, use **Scan now** for a current snapshot. Wait at least five seconds between manual scans. A snapshot cannot reconstruct earlier connections.

No host agent, Docker socket, new container privileges or external reputation service is needed. Collection runs on the backend; leaving this page does not stop monitoring. On native Proxmox, monitoring starts with the controller and its child processes. [Monitoring the dedicated guest](#monitor-a-dedicated-lxc) is a separate choice.

!!! warning "Who can see the data?"

    All accepted DUMB users, including local and OpenID Connect (OIDC) users, have management access. They can inspect activity and change monitoring settings. Restrict who can sign in. Disabling DUMB authentication suspends monitoring and blocks access to the detailed views; it does not delete saved data.

<!-- docs:visual scenario=security type=image -->

## Start with the overview

On dashboards with the new **Overview**, start with **Monitoring coverage** and the last scan. A dash means a count was not reported. A zero does not tell you whether a check ran.

- **Evidence now** separates conditions still observed from historical findings, one-time events and unknowns. It assesses up to the latest 1,000 unresolved findings. Check how many were assessed before interpreting a zero. **Review current findings** opens up to 50 current records, highest severity first. Choose **Back to recent findings** to return to the preview.
- **Unresolved findings** counts all retained open and acknowledged findings by severity, including historical ones. Select a severity to search **Findings**, or choose **All findings** to search across severities.
- **Recent findings** previews up to 50 of the latest unresolved records. It shows five cards at first, with **Current** evidence first and higher severity first within each evidence group. Filter by evidence or service and expand a finding. These filters do not change the overall counts.
- **Activity snapshot** shows sampled sockets by scope and processes by ownership. Choose **Inspect network** or **Inspect processes** for the underlying observations.

A high-severity finding can remain open after a fix. Check its [evidence](#investigate-a-finding) before acting. If the snapshot is stale, refresh it. Older controllers may show only the recent preview, not the evidence breakdown.

When a snapshot has several services, **By service** shows the busiest entries by observation count, not bandwidth or risk. Select a card or choose a service from the list, then use **Filter snapshot** to narrow the results. **Clear snapshot filters** restores the full sample. Use **View history** for earlier observations.

### Review repeated findings

On **Overview** and in **Findings**, a card can group similar warnings on the current preview or results page. Expand it to compare individual records. **Show individually** and **Group repeats** change only the view. The totals still count findings, not groups. Review each record separately; an exception can still apply to the entire service and rule.

### Check socket health

On supporting versions, **Overview → Operational anomalies** highlights patterns worth troubleshooting, separate from security findings. Select **View sockets** to inspect the service in **Network**.

- **CLOSE_WAIT:** the other side closed the connection, but the app still holds the socket. DUMB needs ten minutes of observed wait on the same socket and process. An incomplete scan can still confirm an individual wait. Check whether the count grows; other sockets may not have been assessed.
- **Socket replacements:** rapid turnover can come from a busy download or repeated retries. Compare the timing with service logs before treating it as a problem.

Turnover checks need three consecutive intervals between complete scheduled samples within one minute. A long **Custom** network interval or collector backoff can leave turnover unavailable even when DUMB can still report waiting sockets. A missing panel, a warm-up message or an unavailable check is not an all-clear.

With activity history enabled, search **Activity** for the rule `socket-health`. Compare the process ID and start ticks to distinguish different runs of the same service. DUMB records up to 20 new signals per sample, not their full duration or resolution.

## Choose a profile

| Profile | Use it when… |
| --- | --- |
| **Disabled** | You want no additional security collection. Ordinary authentication, service logs and [Metrics](../frontend/metrics.md) remain separate. |
| **Minimal** | You need periodic checks and audit records, but no background connection history. |
| **Standard** | You want to compare activity across restarts or investigate an event after it happened. |
| **Enhanced** | You need more frequent samples and can afford more processing and storage. |
| **Custom** | You want different collection, retention or notification settings, or want to receive events from a trusted sensor. |

### Choose frequency and history

All three active presets include administrative auditing. Notifications and incoming sensor events are off by default.

| Target or limit | Minimal | Standard | Enhanced |
| --- | --- | --- | --- |
| Processes | 30 sec | 5 sec | 2 sec |
| Listeners | 30 sec | 10 sec | 2 sec |
| Connections | On demand | 10 sec | 2 sec |
| Accounts and groups | 15 min | 5 min | 1 min |
| Posture | 6 hr | 1 hr | 15 min |
| File integrity | Off | Daily | Every 6 hr, expanded |
| Open files | Off | Off | 15 sec |
| Activity history | Off | 7 days | 30 days |
| Findings and audit | 30 days | 90 days | 180 days |
| Storage budget | 25 MiB | 150 MiB | 500 MiB |

To change collection intervals, start with a preset and edit the interval. The profile becomes **Custom**. For example, start with **Standard** and change the network interval to `30` seconds for fewer connection and listener samples without reducing the activity history period. Set a collection interval to `0` to switch off that collector. **Integrity scan window** uses UTC, not your browser's local time.

**Minimal** checks listeners with processes even though connections are on demand. Once you switch to **Custom**, a zero network interval turns off both scheduled listener and connection checks. Set a nonzero network interval if you need them.

Review the limits before you **Save settings**. A shorter policy can expire existing records. Switching to **Minimal** or setting activity history to zero discards earlier activity history. To restore a preset, select it again, check the budget and save.

More frequent scans reduce the time between observations but can still miss brief activity. A smaller history budget can shorten the time you have to investigate. Check collection health after changing the profile, particularly on a busy host or a small NAS.

### Set a storage budget

In **Security → Settings**, choose an active profile and enter a positive whole number in **Storage budget (MiB)**. For example, enter `2048` for 2 GiB. Select **Save settings**. Changing just the budget does not switch the profile to Custom.

When you switch presets, an unchanged default follows the new preset. For example, switching from Standard to Enhanced changes the default from 150 to 500 MiB. The dashboard keeps a value you edited, a saved nondefault budget or a Custom budget. Choose **Use profile default** to return to the selected preset’s size and follow preset defaults again.

If a saved budget is too large for the browser to represent exactly, the dashboard leaves the field blank and warns you instead of rounding it. Check the original value with an [API client](../api/security.md#read-and-change-settings) that supports large integers before choosing a replacement.

The budget is a cleanup target, not reserved disk space or a hard limit. Reducing it can delete older records in batches. Usage can stay above target while cleanup catches up or if the remaining data cannot fit. Check free space on the volume and compare [estimated history and time to budget](#how-much-activity-history-will-fit).

Older controllers may require **Custom** and accept only 10–1,024 MiB. [Check your saved budget before downgrading](#before-downgrading-dumb).

## Look up an earlier connection

1. Select **Network → View history**. In **Activity**, select **24 hours** under **Period**, or use **Custom range** for a specific time in your local time zone.
2. Enter the exact **Service instance**, or enter part of an address or port in **Search records**. Select **Search history**.
3. Expand a matching record and compare the local address, peer, direction and process ID. Use **Related activity** to look at the same service around that observation. Choose **Return to previous filters** to go back.

**Refresh snapshot** refreshes current data, not a saved history search. Run **Search history** again for newer observations. Check **Last scan**, not just the time your browser retrieved the snapshot.

### Read a grouped connection

A **Grouped** row combines routine, unflagged socket records that have ended. A record becomes eligible for grouping in five-minute windows only if it is still retained at least 15 minutes after its last observation. Storage pressure can remove it sooner. DUMB groups records only for the same managed process instance, peer and server port. Restarting a process creates a new identity even if Linux reuses its process ID.

For example, if DUMB observed each of three TCP connections twice, the grouped row shows **3 sessions** and **6 samples**. The group keeps the first and last observations, but not each temporary client port. These are observed connections, not a complete traffic log.

DUMB can group outbound TCP connections and local inbound traffic. On supported Docker installations, it can also group a managed loopback pair when both sockets and the listening service match. These rows count **sockets**, not requests. Direction stays unknown. External inbound connections, flagged activity, findings and audits remain separate. Live sockets and older records without the required evidence stay separate too.

On supported Docker installations, **UDP local resolver** groups cover sockets to the configured local DNS resolver. Expand the row to compare **sockets** with **Samples** on dashboards that distinguish them. Neither count tells you how many DNS queries were sent. DUMB does not inspect packets or record the names requested. Direction remains unknown. Other UDP traffic stays separate.

### Check why a connection is expected

Expand a row in **Network**. Compare **Context** (when shown), the owning process, bind address and port. Expected sockets stay visible. A familiar port alone never identifies a service.

- **InfiniDysk 2:** a temporary loopback listener can serve a local FFprobe media check. A match in the previous or next sample adds context to the original warning; it does not clear it. DUMB must see a direct FFprobe child connect to the same listener. **Probe activity nearby** is a weaker clue: a probe was active but no direct connection to that listener was verified. An unpaired or incomplete observation is not a confirmed match either.
- **Silo:** compare the listener with that instance's [native and compatibility ports](../services/core/silo.md#browser-and-client-access). A client using the configured Jellyfin interface need not use Silo's main port.
- **Traefik:** the [dashboard/API port](../reference/ports.md#dumb-listeners) is one above the managed web port (for example, 18081 for 18080). Even when the port matches, an administrative listener bound beyond loopback still needs review.

### Investigate an InfiniDysk connection burst

A burst means the observed public socket count grew quickly. If **Context** reports that the pool is still connecting or the live counts are stale, compare again once the service settles. Compare the peers with [InfiniDysk 2 provider settings](../services/core/infinidysk.md#generation-2-configuration). If all numeric destinations and ports match the live pool counts and fit the configured capacity, look for an explanation in **Activity** instead of a generic burst finding. Missing evidence or a mismatch keeps the burst eligible for a finding.

### Investigate a SABnzbd connection burst

A download can open many connections at once. On controllers that recognize the [managed SABnzbd downloader](../services/optional/sabnzbd.md#manual-first-time-setup), expand the event in **Activity** or **Findings**. Compare **Context** with the enabled servers, ports and connection limits in SABnzbd.

A complete sample can explain the burst when all observed public connections belong to the same verified downloader, match configured numeric TLS server addresses and ports, and fit each server's limit. Security compares local settings, not live provider counters. It does not verify the TLS handshake.

If **Context** says settings permissions do not establish trust, check who can write the file or replace it through its parent. Group write access can still prevent verification even after the [directory protection](configuration.md#check-the-settings-directory) runs. Do not change an entire mount to clear a warning.

A matching count alone is not enough. Keep the hostname your provider recommends rather than switching to an address just to clear a warning.

### Compare provider hostnames with DNS

This option is **off by default**. In **Security → Settings**, choose **Standard**, **Enhanced** or **Custom** with a nonzero network interval. On supporting versions, select **Match provider hostnames with DNS** and **Save settings**.

For eligible InfiniDysk 2 or SABnzbd bursts, DUMB can send configured provider names to the system resolver. The resolver may forward or log those names. This check does not contact the provider or run during **Scan now**. Leave it off if you do not want these extra lookups.

Expand the finding and check **Context**. A matching answer helps explain a destination but does not prove who operates it, verify TLS or clear the finding. Missing, changing or overlapping answers can leave the comparison inconclusive. If the check timed out, check both the service and the system resolver. If a lookup stopped after a settings change, review your saved choice rather than assuming the destination failed.

## Investigate a DUMB sign-in

1. Open **Security → Audit**. Select the local **Period** to check and leave **Service instance** blank.
2. In **Search records**, enter `login` for a local password sign-in or `oidc` for an external identity provider. Select **Search history**.
3. Expand a record and check **Operation**, **Outcome**, **Actor** and **Provider**. An accepted `login` or `exchange_oidc_code` indicates that DUMB accepted the sign-in. A redirected `oidc_callback` alone does not; look for the code exchange. A rejected attempt can show an unverified actor. Do not assume that a named user made the attempt.
4. To investigate repeated failures, open **Findings**, enter `repeated-signin-failure` under **Rule** and select **Search history**. Compare times with the identity provider's own records before changing account access.

OIDC actors appear as pseudonyms beginning with `identity-`, not as raw provider identities. Use the pseudonym to group events within DUMB. Compare timestamps with your identity provider’s records, not the identity strings themselves. A pseudonym is still sensitive.

DUMB groups rejected requests from unverified actors by operation and hour. Check the record's **Count**, **First seen** and **Last seen** rather than counting rows or assuming all attempts came from one person.

Audit history requires **Administrative audit** to have been enabled at the time. It cannot reconstruct sign-ins to embedded apps, or attempts rejected by an upstream proxy before reaching DUMB. **Accounts** lists operating system identities instead.

## Investigate a finding

**Review** records whether a finding is **Open**, **Acknowledged** or **Resolved**. **Evidence** answers a different question: does the latest relevant scan still show the condition? An open finding can be historical. Acknowledging or resolving it does not change what DUMB observes.

| Evidence | What it means |
| --- | --- |
| **Current** | The latest fresh scheduled scan still matches the same rule and identity. |
| **Historical** | A later complete scan no longer showed the condition. This does not prove it cannot recur. |
| **Unknown** | Evidence is missing, stale, incomplete, out of scope or unsupported by the controller. Check **Overview → Monitoring coverage** and **Last scan**. |
| **Event** | A one-time observation, such as a connection burst or a newly seen destination. Review what happened around that time. |

A new scan does not automatically resolve a finding. **Findings** and **Activity** show evidence as of the search. Run **Search history** again after the next scheduled scan; a manual network snapshot does not update the finding.

For example, suppose a database starts listening on all interfaces after a restart.

1. In **Findings**, open the finding and check the service instance, rule, severity and evidence. A **listener** is a socket waiting for connections; it does not mean anyone successfully connected.
2. Use **Related activity** to review nearby events. Check **Audit** for a configuration change or restart, then **Processes** and **Network** for the owning process and address. An event at a similar time is a lead, not proof of who changed the file.
3. In **Posture**, review the configuration risk and suggested fix. If only local apps need the database, check whether its bind address can be restricted to loopback. Confirm remote clients do not depend on it first.
4. After making an intentional change, wait for a new scan and verify the new listener. **Resolve** the finding when you're satisfied; resolving a record does not fix the service.

**Acknowledge** marks a finding as seen and quiets repeat alerts for that record. Higher severity can reopen it. Use **Reopen** if it needs further review.

If the activity is expected, choose **Add exception** instead of turning off the whole collector. Check its scope:

- **Managed service:** the exception applies to that service instance and rule, not just one address.
- **LXC guest:** for activity not assigned to a managed service, the exception applies only to that process instance and rule. It does not cover every process labeled **LXC guest**. A restart creates a new process instance.

Record why and how long the exception should apply without including secrets. Choose **Overview → Review exceptions**, expand the record and select **Remove exception** to end it early.

### Read the evidence

| View | What to check |
| --- | --- |
| **Activity** | Compare observations over the same interval. First and last seen are sample times, not exact start or end times. Repeated observations can describe the same socket. |
| **Processes** | Check the parent, service and operating system identity. An unrecognized process is one DUMB could not match, not necessarily malware. Helpers such as transcoders can be legitimate. |
| **Accounts** | Review changes to Linux users and groups separately from dashboard accounts. A shared user ID alone does not identify which app acted. |
| **Integrity** | A changed fingerprint indicates different content, not who wrote it or whether the original was safe. Seeing a file open does not prove the process read it. |
| **Audit** | Review DUMB actions and their outcomes. An accepted request is not proof that the underlying operation finished. The audit cannot reconstruct every action inside a separate app. |
| **Posture** | Review current settings and exposure. An unavailable check is not a pass, and a warning is not proof of compromise. |

For service configuration, search **Audit** for `read_service_config` to find requests to view settings or `write_service_config` to find requests with updates. Check **Outcome** too: a rejected write is not a saved change.

**Detection sensitivity** controls which rules produce findings. **Balanced** starts at medium severity. **Strict** includes low severity, while **High only** starts at high. This is distinct from which findings send a notification.

Open **Overview → Review baseline** to see learned process identities and public peers. Learning requires activity history. Learned patterns describe previous observations; they do not grant trust. For example, a new content delivery address after an update can be normal. Verify the update and its source before dismissing an unexpected executable change.

### Check an unrecognized process

Expand the record in **Processes** or **Findings**. **Controller child** and **Controller descendant** describe process ancestry, not a verified task. **Possible external launch** means the process or one of its ancestors may have started outside the visible Docker process tree. Compare the time with maintenance records and container events. This label does not identify an operator or confirm authorization.

### Review a service starting up

An app can open a connection before DUMB finishes registering its process. On supporting controllers, a finding can say **Later matched to** followed by the service name. Expand it to see when DUMB matched the process and whether it was the managed app, a child or a helper.

If the detail says the same socket was observed after registration, DUMB verified that specific socket before and after the app registered. This can work even if other parts of the scan were incomplete.

The original service remains **Unrecognized** in that finding. Use **Search records** to find the later name, then check **Processes** and **Network** for the current owner and any separate warnings. The match does not establish that a connection was safe or change your review decision.

### Check who can access settings

In **Security → Posture**, look for separate checks for the settings file and its parent directory. On controllers with effective access checks:

1. Compare the **Managed service identity** and **Non-service test identity** results for controller settings, authentication and environment files. **Expanded integrity targets** also checks selected application settings with the non-service identity.
2. Check both results for each identity. File access concerns reading or writing; parent access concerns possible replacement. Restrictive file permissions do not guarantee that the directory is protected.
3. Review [ownership, permissions and access control lists](configuration.md#verify-access-to-managed-settings) on the host. Preserve access needed by the responsible app. For a separately mounted file, check the source directory on the host. Recheck **Posture** after the next scheduled scan.

These checks do not read the file contents or attempt writes. A warning describes possible access, not an action taken. A pass applies only to the identity and check shown. A mode-bit check alone cannot establish effective access. Missing or **Unknown** results do not establish that access is denied.

A file that passes today can become readable by other accounts when the app replaces it. **Permissive default access** means a directory access control list (ACL) can grant that access to new files. Review the [directory and inherited permissions](configuration.md#check-the-settings-directory) and check again after the app saves its settings. **No default access list** is not a file permission check.

### What file checks cover

1. Open **Security → Overview → Integrity targets** and select **Inspect targets**, or go directly to **Integrity**. If file checks are off, choose **Standard** or **Enhanced** in **Security → Settings**, review the retention limits and select **Save settings**.
2. Expand a target. **Integrity check** explains what DUMB could verify. **Change detection** reports **Watcher active**, **Periodic scans only** or **Watcher unavailable**. A watcher can miss changes between scans.
3. If a check is unavailable, read the reason and verify the service's data mapping, mount and permissions. Check again after the next scan. An unavailable check is not proof of removal.

**Monitored** includes both content hashes and metadata-only checks. If coverage is not reported, check the interval and last scan; an older controller may not provide these details.

| Integrity check | What it tells you |
| --- | --- |
| Content hash and metadata | DUMB can compare the content of selected controller code or executables. This does not establish that the original was safe. |
| Metadata only | DUMB checks file identity, ownership, permissions and timestamps. It does not hash sensitive settings. |
| Absent | DUMB could check the target location and found no file. An optional file may not exist yet. |
| Unavailable | DUMB could not safely check the target. Do not treat it as missing or unchanged. |

**Expanded integrity targets** adds eligible application settings without walking the media library. DUMB checks direct files and recognizes a managed alias only when it matches the exact location declared for that service under the configured data root. It does not follow arbitrary symlinks. A changed mapping or an unsupported mount can limit coverage. [Check access to the affected file](configuration.md#verify-access-to-managed-settings) rather than widening permissions across the directory.

### Review a controller change after an upgrade

In **Integrity**, expand a changed controller file. On supporting builds, compare the saved fingerprint with the separate local package check:

- **Changed · matches package**: the file differs from the saved baseline but matches the local Docker image manifest. Check that the upgrade was intentional and compare the installed image digest with a trusted release before acknowledging the finding.
- **Package mismatch**: the observed content differs from the local package record. Investigate even if this is the first scan. Check for unexpected file changes and verify the installed image independently.
- **Package check unavailable**: the comparison could not be made. This can happen with older images, native installations or a file mounted over packaged code. Verify the installation source separately.

A local match does not authenticate the publisher. An upgrade does not replace the saved integrity baseline or automatically resolve a warning. Resetting the learned process and network baseline does not accept changed files.

### Interpret open files and health checks

With open-file sampling enabled, **Integrity** can show a process holding a monitored file open. DUMB uses the same verified target identity as the integrity check, so a service path and its managed data mapping can refer to one file. An open file alone does not prove a read or identify who changed it.

In Docker, DUMB needs matching process evidence to identify its packaged probe as **DUMB health check**. A Python process name, user ID or timing alone is not enough. Only the verified probe's expected read-only file descriptor for controller settings is exempt from the cross-service warning. This does not exempt authentication files, other services' settings or network activity. Ambiguous processes remain subject to normal checks.

On controllers with maintenance attribution, expand a row in **Processes** and check **Context**. A verified health check can originate from Docker or the controller. **DUMB storage diagnostic** identifies a running storage check matched to the controller's own worker. That label does not exempt file or network activity from review.

If the parent is not visible or the controller cannot verify the launch, a process can remain **Unrecognized**. Compare its timing with your maintenance records, but do not treat a matching time or executable name as proof.

## Understand network scope

Security focuses on processes in this DUMB installation. A connection can show a remote peer without making that peer's other traffic part of the report. An address can belong to a proxy rather than the original client. Direction may be inferred or unknown. A UDP endpoint is not an established session.

| Deployment | How to interpret the result |
| --- | --- |
| Docker bridge | A listener inside DUMB does not prove Docker published that port. Check the [port mappings](../deployment/networking.md). |
| Host networking | A wildcard bind such as `0.0.0.0` or `::` can expose a service on host interfaces, subject to routing and firewall rules. Loopback can reach unrelated services on the host. |
| VPN or shared network | DUMB can show a connection to a proxy without knowing the proxy's upstream destination. [Interface totals](../frontend/metrics.md) may include other traffic; they are not per-app bandwidth. |
| macvlan or ipvlan | Check routing to the container address itself. Missing Docker port mappings do not establish isolation. |
| Native [Proxmox LXC](../deployment/proxmox.md#security-in-a-native-lxc) | By default only DUMB's process tree is in scope. A verified, dedicated guest has an optional wider scope. Neither mode monitors the Proxmox host. |
| Shared process namespace or restricted container | When unsure of the boundary, DUMB follows its own process tree and skips system account inventory. Do not grant extra privileges just to fill a gap. |

## Monitor a dedicated LXC

Use **Include this dedicated LXC** only when the **entire guest** belongs to this DUMB installation. Leave it off on a shared guest. DUMB can verify technical boundaries, not who owns the workloads. No preset or upgrade opts you in.

1. In **Workspace → Security → Settings**, choose an active profile. **Standard** includes scheduled process, connection and account checks.
2. Under **Monitoring scope**, select **Include this dedicated LXC** and **Save settings**. If the option is missing, check [native prerequisites and dashboard selection](../deployment/proxmox.md#security-in-a-native-lxc).
3. After the next scans, open **Overview → Monitoring coverage**. Check **Processes**, **Network** and **Accounts**. Confirm **Scope** reports a dedicated LXC, then look for a known guest service and a local Linux account. A skipped or unavailable check is not a clean result.

Enabled collectors can now see guest processes outside the DUMB service, including other system services, their attributable sockets and local users and groups. Integrity checks also cover metadata for `/etc/passwd`, `/etc/group` and `/etc/crontab`. This does not turn on collectors you disabled. Processes labeled **LXC guest** run in this guest but are not attributed to a managed app. The scope does not include nested containers with their own process namespaces.

To return to the DUMB process tree, clear the checkbox and save. Changing between active profiles keeps your choice; saving **Disabled** clears it. Earlier guest observations remain subject to [retention](#retention-and-privacy).

If DUMB loses proof of the guest boundary, it stops guest-wide sampling, follows only the controller's process tree and marks system accounts unavailable. The saved selection can remain visible and wider checks can resume if eligibility returns. Clear the unavailable selection before saving other changes or repurposing the guest.

## Alerts and optional sensors

To get only urgent alerts without reducing collection, choose **Critical** under **Minimum notification severity** in **Security → Settings**. Leave **Detection sensitivity** unchanged and select **Save settings**. Configure a destination in [Settings → Notifications](notifications.md), check its event and severity filters and review delivery history. A successful test message bypasses normal routing; check a real finding before relying on delivery.

To receive events from a trusted external sensor, configure its credential on the server first. Keep **Processes** at a nonzero interval, select **Accept external sensor events** and save. DUMB does not install the sensor or grant it control over the host. Treat a sensor report as a claim from that source, not independent confirmation. See the [sensor API](../api/security.md#send-an-optional-sensor-event) for authentication, accepted data and limits.

## Retention and privacy

Security history and settings are stored next to the main configuration, normally in `/config/.dumb-security/history.sqlite3`. Keep the configuration volume persistent and restrict this directory to the DUMB controller. Process identities, remote endpoints and account activity are sensitive even without passwords. Redact them before sharing screenshots or logs. The parent configuration directory can be writable by managed services. DUMB blocks access to the security store when it detects relocation, but no internal collector is tamper-proof. For independent evidence, keep separate records outside DUMB, such as logs from a trusted host sensor.

Age and size limits both apply. Under storage pressure, older observations can expire before the requested number of days; even findings and audits may be discarded. Use **Security → Settings → Collector health** to check the current state. Expiry can run when the monitor starts or when you access saved data, even if background collection is off.

Selecting **Disabled** stops monitoring but keeps the previous retention limits. You can still view retained history with DUMB authentication. The latest account and integrity comparison data is kept separately, even with monitoring disabled or activity history set to zero.

**Reset baseline** clears learned patterns, not account and file comparisons or the activity log. **Purge history** removes activity, audit records, findings, patterns, comparisons and exceptions. Review what you need to keep first. Deleting local history cannot recall copies in snapshots, older archives or delivered notifications.

### How much activity history will fit?

Open **Security → Overview → History and storage** or **Security → Settings → History and storage**. Compare **Requested activity history** with **Estimated activity history**, the space used, the budget and the oldest retained activity. The oldest activity is based on when a retained record was last observed, not when you enabled monitoring.

DUMB measures **net growth of the whole security database**, including findings and audit records. It samples at five-minute intervals over at most 24 hours. The estimate needs at least one hour of usable measurements and never exceeds the requested activity period. For example, a seven-day setting can yield less than seven days of history on a busy installation.

**Estimated time to budget** answers a different question: how long until the remaining space runs out at this rate? It is not a deletion deadline. **Last storage pressure** shows the latest budget-driven cleanup, including the number of records removed and usage before and after. Ordinary age expiry does not produce this report.

A missing estimate does not mean unlimited retention. History can be off, still measuring, stable without enough positive growth, or limited by pruning or the storage budget. Stale samples and changes to the measurement window can interrupt the estimate. DUMB does not increase your budget or switch profiles automatically.

### Check why sampling slowed

In **History and storage → Collection pace**, compare **Network sample gap** with the configured interval. The gap measures time between saved network samples. **Sampling slowed** means DUMB is spacing out checks to reduce load.

- If **Collection** is slow, check the number of running processes and sockets. Consider less frequent checks.
- If **Storage work** is slow, check the configuration volume for contention or low free space.
- **Compaction lag** tracks how far behind DUMB is in checking older socket records for grouping. It excludes the recent activity DUMB deliberately keeps separate. A backlog does not mean collection stopped.

### Require the original security store

After first setup, you can pin the security store to this installation. Copy the `installation_id` UUID from the [Security overview](../api/security.md#read-and-change-settings) into `DUMB_SECURITY_EXPECTED_INSTALLATION_ID` in the controller's deployment environment, **outside the managed volume**. Restart DUMB and verify that Security opens with the expected history.

With this setting, a missing or mismatched store makes Security unavailable instead of starting fresh. Check the original storage and mount before retrying. A move to another host with this setting requires retaining the original private store; an installation archive alone is not enough.

## Backups and restores

DUMB excludes the entire `.dumb-security` directory from new [installation backups](installation-backups.md#what-an-installation-backup-contains). Restoring an installation preserves the destination's local security settings, installation ID and history. An older archive cannot replace them. A fresh destination does not inherit monitoring from the source. A restore can replace DUMB authentication settings, changing who can see the retained history. Before allowing access, verify sign-in settings and **Security → Settings** on the destination.

If you need a separate copy, stop DUMB first and protect the entire directory as controller-only data. A host or volume snapshot can include this directory even though DUMB's installation archive does not.

## Before downgrading DUMB

!!! warning "A downgrade can remove history immediately"

    [Preserve any history you need](#backups-and-restores) before starting an older controller. Even with monitoring disabled, it can immediately remove records to meet a smaller budget.

A controller that supports Security but only accepts 10–1,024 MiB reads 10 MiB for a smaller saved budget and 1,024 MiB for a larger one. Values within that range stay unchanged.

If you upgrade again without saving Security settings on the older controller, the original budget returns. Saving Security settings there replaces the previous choice. Restoring a budget does not restore deleted records.

!!! danger "Disabling monitoring does not protect saved data on an older version"

    A DUMB controller that predates Security can change the ownership of files under the configuration directory at startup. This can make private monitoring data accessible to managed apps. Complete these steps **before** starting the older image or controller, even if you disabled monitoring.

1. Stop DUMB and verify that it stays stopped. For Docker, identify the host storage mapped to `/config`. For native installations, work inside the DUMB LXC.
2. If `/config/.dumb-security` exists, move the entire directory, including hidden files, outside the configuration tree to independent private storage accessible only to the controller. Keep its ownership and restrictive permissions. Do not leave a symlink behind.
3. Verify that the private copy is complete, the original path is absent and managed services cannot access the destination. If any check fails, leave the older controller stopped.
4. Only then start the older DUMB version. Keep the private copy outside its configuration directory.

## If data is missing

- **Security is absent or unavailable:** check both versions in **Settings → About**, then confirm DUMB authentication is enabled and sign in again. An existing installation can retain an older dashboard even after a controller update. [Check the dashboard selection](../services/dumb/dumb-frontend.md#choose-a-dashboard-with-security). A dashboard update alone cannot add the backend feature.
- **No connection history:** check the selected profile and time range. Minimal only scans connections on request. Activity before monitoring started, between samples or beyond retention may be missing.
- **Partial or stale results:** check the latest successful scan, permissions and storage. A **backoff** state means DUMB has increased the time between scans. Check skipped, dropped and error counts in **Collector health**, reduce the collection frequency and recheck. An empty result during a gap is not evidence that nothing happened.
- **The installation or settings changed:** reload **Security**, confirm the installation and review its current settings or finding before trying again. Do not repeat a purge or other action against a different installation.
- **Storage unavailable:** check free space, backup or recovery activity and controller ownership. DUMB requires a private history directory and file. Do not grant group or public access to work around a permission error.
- **No alerts:** check the finding threshold, active exceptions, cooldown and destination filters. Review local findings separately from outbound delivery.
