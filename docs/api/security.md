---
development_only: true
title: Security monitoring API
description: Check DUMB security monitoring availability, query local history, manage findings and authenticate optional sensor submissions.
icon: lucide/shield-check
---

# Security monitoring API

Use the [Security guide](../features/security.md) to choose a profile and interpret findings. Detailed records and management actions require [DUMB authentication](auth.md), even on a trusted network. Send a valid DUMB bearer token; do not put credentials or search terms in the URL.

## Dashboard and backend routes

The table uses backend-native paths. Through the dashboard, replace `/security/` with `/api/dumb-security/`. Submit sensor events directly to the backend, not to the dashboard gateway.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/security/status` | Check support, availability and whether monitoring is enabled. |
| `GET` | `/security/overview` | Read the current inventory, health, policy, installation ID and settings revision. |
| `POST` | `/security/history` | Query retained records using a JSON body, not query parameters. |
| `PUT` | `/security/settings` | Save the selected profile and policy. |
| `POST` | `/security/action` | Apply an explicit action such as acknowledging a finding. |
| `POST` | `/security/sensor` | Submit an external observation with a separate sensor credential. |

For example, check the dashboard gateway from the machine running DUMB:

```bash
curl --fail -H "Authorization: Bearer $DUMB_ACCESS_TOKEN" \
  http://localhost:3005/api/dumb-security/status
```

Check for `security_monitoring=true` and numeric `security_monitoring_protocol=1` in [process capabilities](process.md). On `/security/status`, check `version`, `available`, `enabled` and `reason` before requesting detail. Treat an unsupported version or missing route as unavailable, not as a healthy system with no findings. The dashboard refreshes snapshots over HTTP; security monitoring is separate from the Metrics WebSocket.

## Distinguish review totals from current evidence

`GET /security/overview` reports `counts` by severity across **all** retained open and acknowledged findings. The `findings` preview contains only the latest 50. Neither is a count of currently observed conditions.

On supporting controllers, `evidence_counts` reports:

- `total`: all unresolved findings. `assessed` is the number classified, up to the latest 1,000. When `truncated` is true, older records are excluded from the classification.
- `current`, `historical`, `event` and `unknown`: counts by [evidence state](#interpret-a-finding) within that assessed set. Their sum equals `assessed`.

`current_findings` contains up to 50 current records from that set, highest severity first and most recent first within each severity. It can overlap `findings`. Use the individual record IDs for actions. If these fields are missing or the snapshot is stale, do not infer a live total from the preview.

## Check native guest scope

On a compatible native controller, `GET /security/overview` reports `lxc_guest_available` (current eligibility) separately from `settings.lxc_guest` (saved consent). Check both and inspect `coverage` for actual results. If the availability field is missing, omit the scope field when saving: older protocol 1 controllers do not support it.

For a [dedicated LXC](../features/security.md#monitor-a-dedicated-lxc), opt in only after operator review and when `lxc_guest_available` is true. In the [settings request](#read-and-change-settings), set `lxc_guest` inside `settings` alongside an active preset or the Custom policy. For example, the policy portion alone can be `{"profile":"standard","lxc_guest":true}`. Pass the reviewed scope explicitly when saving settings. Omitting it defaults to false. For Disabled, omit it or send false to clear consent; true is invalid.

With guest monitoring active, `coverage.scope` identifies the dedicated guest. Processes outside DUMB's tree can report `ownership: guest`. A socket with `scope: guest` has both ends observed inside the guest; it is not necessarily a connection between two managed services.

If eligibility is lost, the controller can report saved consent with availability false. It refuses a new opt-in and falls back to the controller's process tree. Do not submit a new true value while unavailable.

## Read integrity and storage coverage

These additions to `GET /security/overview` are optional in protocol 1. Older controllers may omit them. Missing data means unknown coverage or an unavailable estimate, not a passed check or zero use.

Each `inventory.integrity` row can include:

| Field | Interpretation |
| --- | --- |
| `coverage` | `fingerprinted` for a content comparison, `metadata` for file attributes only, `absent` for a verified missing file, or `unavailable` when the target could not be checked safely. |
| `reason` | A safe explanation of the check or limitation. Do not rely on the text as a status code. |
| `watch` | `active`, `periodic` or `unavailable`. Interpret this separately from what was checked. |

A process with `ownership: "healthcheck"` and `service: "DUMB health check"` is the verified packaged probe. On controllers with maintenance attribution, `context` can distinguish Docker and controller launches. Only the expected read-only controller settings descriptor is exempt from the cross-service warning. Authentication files, other service settings and network activity are not exempt. See [integrity and open-file checks](../features/security.md#what-file-checks-cover) for mapping and attribution limits.

A supervised storage worker can report `ownership: "diagnostic"` and `service: "DUMB storage diagnostic"` while its active launch, process generation, identity and interpreter match. This does not exempt its file or network activity. For `ownership: "unrecognized"`, optional `context` can explain missing parent or launch evidence. Do not parse this text as a status code.

For unrecognized processes and their sockets, optional `launch_origin` describes observed ancestry: `controller_child`, `controller_descendant`, `external_candidate` (the process or an ancestor may have launched across the Docker PID boundary) or `unknown`. It does not identify an actor or change ownership, severity or authorization.

### Compare controller files with the installed package

On supporting controllers, the integrity rows for `main.py`, `utils/processes.py` and `api/api_service.py`, and associated findings, can include:

- `package_state`: `matched` or `mismatch` compares the observed content with local Docker build evidence. `unavailable` means no reliable comparison, including native or unsupported layouts, missing hashes or a shadowed target.
- `baseline_changed`: a boolean when both a saved baseline and a current fingerprint are available. Omission is not equivalent to `false`.

A changed baseline can still produce a high-severity `executable-integrity` finding on a local package match. A `controller-package-mismatch` finding is independent of baseline history and can occur on the first observation. Neither check authenticates the publisher. Keep the original rule, review status and observation state separate.

### Read settings access checks

On supporting controllers, `inventory.posture` reports separate file and parent checks. Read `service`, `summary` and `result` (`pass`, `finding` or `unknown`). A finding can include an `access-` rule, for example `access-sample-application-settings-parent`. The existing `permission-` rules describe world read/write mode bits only.

- `service` in the rule identifies the configured service account; `sample` identifies one distinct test identity. Probes run without supplementary groups or effective capabilities.
- `file` checks read and write access. `parent` checks potential replacement through the containing directory, accounting for sticky permissions. A separate file mount makes the parent check inconclusive.
- `expanded: true` adds selected application settings for the test identity. These checks follow `posture_sec`, not the file integrity schedule. Unavailable probes or unverified targets are not passes. See [settings access checks](../features/security.md#check-who-can-access-settings).

With expanded targets, a separate application settings check can report `inheritance`. A parent-directory check may also carry this field. `permissive` means a simple POSIX default ACL allows read or write for other accounts and can produce a medium-severity `permissive-settings-inheritance` finding. `restricted` means those bits are clear, `none` means no default ACL was detected and `unknown` means the check was inconclusive. Missing data is not a pass. These values describe inheritance, not current file access.

### Read collection timing

When reported, `health.collection_ms` and `health.storage_ms` measure collection and storage work for the latest scheduled scan. `health.network_gap_seconds` measures elapsed time between consecutive committed scheduled network samples. It needs two samples. These fields can be `null`. A larger `health.interval_multiplier` indicates backoff; it is not a measurement of elapsed time.

### Read the retention estimate

The optional `health.storage` object describes one local security database:

| Field | Meaning |
| --- | --- |
| `used_bytes`, `budget_bytes` | Active SQLite pages and configured budget, in bytes. File length can differ. |
| `minimum_budget_mb` | Minimum budget in MiB. A value of `1` indicates support for independent budgets on enabled presets. |
| `compaction_lag_seconds` | How far the oldest pending socket record is behind the grouping cutoff. Zero means caught up, not that every row was grouped. `null` if unavailable. |
| `history_days` | Requested activity retention, not guaranteed coverage. |
| `oldest_activity` | Oldest retained activity `last_seen` in Unix seconds, or `null` if there is none. |
| `growth_bytes_per_day` | Net growth of the whole database expressed as bytes per day, not a per-service write rate. `null` outside `estimating`. |
| `measured_seconds` | Duration of the growth measurement, not the age of retained activity. |
| `estimated_days` | Estimated effective activity retention, capped at `history_days`. `null` outside `estimating`. |
| `seconds_to_budget` | Estimated time to consume the remaining budget at the measured growth rate. An integer in seconds, or `null` outside `estimating` or if the projection exceeds the safe integer range for JavaScript. |
| `last_pressure` | Latest budget-driven cleanup: `at` (Unix seconds), `before_bytes`, `after_bytes` and `evicted` (records removed in that pass). Otherwise `null`. Ordinary age expiry does not create this report. |
| `state` | `off` when history is disabled, `limited` after recent age or size pruning or at budget, `measuring` for insufficient or stale samples, `stable` for insufficient positive growth, or `estimating` when a projection is available. |

Samples are five minutes apart over a maximum 24-hour window. A projection needs at least an hour of usable measurements. Do not extrapolate through a gap, clock rollback, policy change or purge. Saving a policy or purging history clears the pressure report. Older controllers can omit both projections and pressure data.

## Read socket health

The optional `operational` object in `GET /security/overview` is independent of finding counts. Treat a missing field, `state: "unavailable"` or `state: "warming_up"` as insufficient evidence. For `state: "monitoring"`, `total` counts active signals and `items` contains up to 20, highest count first. Each item includes `service`, `kind`, `summary`, `count` and `seconds`. Identify the process instance by `pid`, `start_ticks` and `user`, plus `guest_process` when present. A service can have several process instances.

Check `operational.churn_available` separately. When false, fewer than three consecutive complete sample intervals fit within the last 60 seconds. This can happen with a slow Custom interval or collector backoff, even while other socket checks are active. Do not interpret missing turnover evidence as zero turnover.

| `kind` | Interpretation for one process instance |
| --- | --- |
| `close_wait` | `count` sockets observed in `CLOSE_WAIT` for at least 600 seconds. `seconds` is the longest observed wait. |
| `connection_churn` | At least 50 TCP socket additions and 50 removals within 60 seconds, with additions across at least three intervals. `count` is the smaller total; `seconds` is the sampled window. |

Turnover requires complete scheduled samples. For `CLOSE_WAIT`, a row with `verified_socket: true` can contribute positive evidence even if the overall scan is incomplete. A brief scheduler delay can preserve accrued wait time without counting the late interval. A missing socket, changed identity or longer interruption breaks continuity. When `operational.partial` is true, only individually verified waits are reported; do not infer coverage of other sockets.

With activity history enabled, up to 20 newly detected signals per sample can produce informational network records with `rule: "socket-health"`. These records retain the process identity. Read `socket_count` for the signal magnitude; history reserves `count` for observations. This is not a security finding or a stream of updates. [Check socket health](../features/security.md#check-socket-health).

## Search history

To read the most recently observed connections, send this JSON body to `POST /security/history`:

```json
{"section": "network", "limit": 50, "offset": 0}
```

Use `total` and `items` to page through results. `limit` accepts 1–200 (default 50); `offset` starts at zero. Order is most recently seen first. New observations can move entries between pages. The row's `count` measures observations, not distinct connection attempts.

- Use exact `section`, `service`, `severity`, `rule` or `status` filters. Use `q` for a substring such as a port number.
- Set `since` and `until` to Unix timestamps in seconds. Rows whose observation period overlaps the requested interval can match.
- For `section` use `processes`, `network`, `accounts`, `integrity`, `files`, `posture`, `audit`, `findings`, `exceptions`, `baseline`, `sensor` or `intelligence`.

### Interpret grouped TCP history

A TCP history row with `status: "grouped"` combines eligible ended socket records in a five-minute window. Only records still retained at least 15 minutes after `last_seen` qualify. This is not a minimum retention guarantee; storage pressure can evict data earlier. `count` is the number of samples and `occurrences` is the number of combined socket records shown as sessions. Neither is a packet count.

Groups preserve the managed process generation (PID and start ticks), peer, server port and observation times. Do not expect the temporary client port or individual socket inode. Only unflagged outbound or local inbound TCP traffic normally qualifies. Local inbound means loopback or a matching pair inside the installation or opted-in guest.

A verified Docker loopback pair can also carry `local_peer` with the peer's `service`, `pid`, `start_ticks` and `user`. This requires both managed endpoints and a unique matching service listener in the same sample. Groups keep both process generations and the peer's `port`; `occurrences` counts sockets. Both `direction` and `confidence` stay `unknown`. Do not infer a pair from old unmarked records. [See the operator example](../features/security.md#read-a-grouped-connection).

### Interpret grouped resolver sockets

On supported Docker installations, a network row can carry `dns_resolver_socket: true` for a managed UDP peer matching the configured local resolver. Only eligible ended records with that evidence can share a group under the same timing and process constraints as TCP. Older unmarked UDP records are not grouped retroactively.

For these `grouped` rows, `occurrences` counts sockets and `count` counts samples. Expect `protocol: "UDP"`, `state: "PEER"`, `scope: "host-local"` and the resolver's `port`. Both `direction` and `confidence` remain `unknown`. Do not infer DNS names, query counts or packets from these observations.

### Interpret a finding

Findings in `GET /security/overview` and `POST /security/history` can include `observation_state` alongside the review `status`. For example, `{"status":"open","observation_state":"historical"}` means the finding still needs review even though a later complete sample no longer matched it.

| `observation_state` | Meaning |
| --- | --- |
| `current` | The latest fresh, applicable scheduled sample still matches the same rule and identity. |
| `historical` | A later complete, applicable sample no longer matches. |
| `unknown` | Missing, stale, incomplete, out-of-scope or unsupported evidence prevents a determination. |
| `event` | A one-time event, such as a burst, first observation, change, audit event or sensor report. |

For `current` or `historical` findings, optional `observation_at` is the Unix timestamp in seconds of the sample used for that assessment. It is not the review time. It can be later than `last_seen` when the condition is no longer observed.

Older protocol 1 controllers can omit these fields. Treat missing or unrecognized values as unknown, not as historical or resolved. Keep `status` for the existing review filter and actions. Read the finding again for a fresh assessment; do not infer current activity from `last_seen` alone.

The dashboard can group repeats on the visible preview or search page. The API still returns individual findings. Use each finding's own `id` for review actions, never a group label or count.

### Interpret later process attribution

A retained `unknown-process`, `unexpected-listener` or `unknown-public-peer` finding can gain `registration_service`, `registration_ownership` (`managed`, `child` or `helper`) and `registration_at` (Unix seconds of the later match). The original `service`, severity, timestamps, count and review status remain intact. Search the later name with `q`; the service filter still uses the original label.

This is a bounded comparison of scheduled samples during service startup. It requires matching process generation, executable path identity, account and ancestry, plus a live managed registration. For an exact TCP match, `registration_evidence: "same_socket"` can link a warning across adjacent startup samples with partial coverage. The same socket, endpoints and process identity must be verified in both samples. A reused process ID or matching port alone is insufficient. A match does not verify the safety of earlier traffic or suppress separate warnings. Missing fields do not prove a process was unrelated.

### Interpret network context

An observation can include a `context` string explaining the classification. A network row with `infinidysk_native: true` identifies the verified InfiniDysk 2 owner; it does **not** establish that every peer or listener is expected.

- A verified InfiniDysk loopback listener can report `ffprobe_match: "same_sample"` when a direct FFprobe child connected to it. An `unexpected-listener` finding can instead gain `previous_sample` or `next_sample` with `ffprobe_at` (Unix seconds). This requires the same listener socket and process generation in adjacent complete scheduled samples no more than 12 seconds apart. The original warning and review status remain intact.
- For an unexpected native loopback listener, `listener_context` can indicate a nearby probe (`probe_active`), no verified peer (`unpaired`) or incomplete evidence (`partial`). None of these means `ffprobe_match`.
- Silo compatibility ports and Traefik's separate API port are checked against the owning service's configuration. An expected port does not remove an administrative exposure warning.

A fully matched **numeric** provider pool can produce an informational `provider-pool` event in network history instead of a generic finding. [InfiniDysk 2](../features/security.md#investigate-an-infinidysk-connection-burst) compares live counts and capacity. [SABnzbd](../features/security.md#investigate-a-sabnzbd-connection-burst) compares trusted settings and configured TLS server limits, not live counters. Like `infinidysk_native`, `sabnzbd_native: true` identifies the managed owner, not the provider.

With `provider_dns` enabled, only eligible scheduled bursts can trigger bounded forward lookups of configured provider names through the system resolver. No reverse lookups of observed peers or lookups during `scan_network`. Even a DNS match adds only `context`: it neither verifies TLS nor changes a `connection-burst` into an exemption. The finding policy still applies. A diagnostic can describe an incomplete sample, unsettled pool, unsuitable settings permissions, timeout or lookup failure. Display `context` as an explanation, not a stable error code.

## Read and change settings

Read `GET /security/overview` before editing. Keep `installation_id` and `revision` from the same response as `settings` and `presets`. The installation ID and revision are strings. Treat the revision as an opaque value, not a sequence number.

Send three fields to `PUT /security/settings`: copy `installation_id` into `expected_installation_id`, copy `revision` into `expected_revision`, and put the policy in `settings`. For example, to enable Standard **for the first time**, when the overview reports an empty installation ID and revision `initial`, send:

```json
{
  "expected_installation_id": "",
  "expected_revision": "initial",
  "settings": {"profile": "standard"}
}
```

Do not reuse these initial values for an existing installation. Use an explicit `profile` for every update. For a preset, the profile alone selects its defaults **inside** `settings`. For other collection or retention changes, copy the full current policy into `settings`, set its `profile` to `custom` and edit the intended keys. This is not a partial update.

On supporting controllers, set `max_mb` alongside an enabled preset to change only its [storage budget](../features/security.md#set-a-storage-budget). For example, `{"profile":"enhanced","max_mb":2048}` selects Enhanced with a 2 GiB target. Omitting `max_mb` on an enabled preset selects that preset's default. To retain an edited or Custom budget when changing presets, include the value explicitly. Disabled preserves the previous limits.

Use a positive whole number of MiB that your client can transmit exactly. Storage is not preallocated. Large reductions can take multiple cleanup passes. If `health.storage.minimum_budget_mb` is absent, support is unknown: older controllers can require Custom and restrict values to 10–1,024 MiB.

Supporting controllers persist the exact accepted `max_mb`. On downgrade, a controller limited to 10–1,024 MiB reads `10` below the minimum or `1024` above the maximum. This fallback can immediately expire records even when monitoring is disabled. [Preserve history before downgrading](../features/security.md#before-downgrading-dumb). On re-upgrade the original value returns unless the older controller saved a new Security policy. Re-read the effective settings after changing versions.

Check for a boolean `settings.provider_dns` before offering [provider hostname checks](../features/security.md#compare-provider-hostnames-with-dns). Omit the field on older controllers. On supporting controllers, omission defaults to false. To opt in, send `"provider_dns": true` alongside `"profile": "standard"` or `"profile": "enhanced"`, or in a Custom policy with `network_sec` greater than zero. True is invalid for Minimal or Disabled. Consent is tied to the saved revision; include the reviewed choice on each update.

The response is the effective policy. Re-read the overview for the current installation ID and revision before another change. Changing profiles can shorten retention or switch off external event ingestion.

| Custom fields | Accepted values |
| --- | --- |
| `processes_sec`, `network_sec` | 0 to disable, otherwise at least 2 seconds. |
| `accounts_sec`, `posture_sec` | 0 or at least 60 seconds. |
| `integrity_sec`, `files_sec` | 0 or at least 300 and 15 seconds respectively. |
| `integrity_hour` | −1 for any hour or 0–23 UTC. |
| `audit`, `baseline`, `expanded`, `sensors` | Booleans. `sensors: true` requires a nonzero `processes_sec`. |
| `sensitivity` | `balanced`, `strict` or `high_only`. |
| `notify`, `cooldown_min` | `off`, `medium`, `high` or `critical`; 1–1440 minutes. |
| `history_days`, `audit_days`, `findings_days` | 1–365 days. Activity history also accepts 0. |
| `max_mb` | Positive whole MiB; not a hard disk quota. |

All collection intervals use whole seconds up to 604800. In Custom, `network_sec` controls scheduled listener and connection scans together. Minimal is a special case: listeners are checked with the process inventory without retaining connection history. Set `settings` to `{"profile":"disabled"}` to stop monitoring, not a Custom configuration with zero intervals.

## Act on a record

Send a JSON object to `POST /security/action`. **Every action**, including a scan, baseline reset or purge, requires `expected_installation_id` from the overview you reviewed. For actions on records, also use the numeric `id` from that installation's history, not a process ID. Replace the example UUID with the overview's `installation_id` and `42` with the finding's ID:

```json
{
  "expected_installation_id": "00000000-0000-4000-8000-000000000000",
  "action": "acknowledge",
  "id": 42
}
```

| `action` | Input and effect |
| --- | --- |
| `acknowledge`, `resolve`, `reopen` | Supply the finding `id` to change its review status. |
| `suppress` | Supply the finding `id`, a non-sensitive `reason` (3–120 characters) and `hours` (1–8760). Replaces the exception for that managed service instance and rule. For unassigned `LXC guest` activity, the scope is the individual process instance and rule, not the shared label. A restarted process is a new instance. |
| `remove_exception` | Supply the exception record's `id`, not the original finding's ID. |
| `scan_network` | Request an on-demand snapshot at most once every five seconds. No connection history is written. |
| `reset_baseline` | Forget learned patterns. |
| `purge` | Permanently remove retained activity, audits, findings, exceptions and learned patterns. Settings remain. |

Confirm destructive actions in your client before submitting. If a request times out, check current state before retrying. Do not log response bodies containing operator activity.

## Send an optional sensor event

1. Configure a dedicated, randomly generated `DUMB_SECURITY_SENSOR_TOKEN` of 32–512 printable, non-whitespace ASCII characters in the backend environment. Restart DUMB with the updated environment. Keep the token separate from dashboard tokens. The controller reads the token once at startup and removes it from the environment inherited by managed services. Protect the deployment environment too: do not commit tokens, and rotate a compromised token by replacing it and restarting the controller.
2. Enable DUMB authentication and monitoring. Opt into external sensors in **Security → Settings** and save. Read the installation ID and the exact service name from the current process inventory. Process collection must be active and have completed a scan. Set nonzero activity retention to keep sensor history.
3. Send JSON to `POST /security/sensor` with `Authorization: Bearer <sensor-token>`. For the default [Docker deployment](index.md#connect-through-the-dashboard), run the trusted event forwarder in DUMB's network namespace and use `http://127.0.0.1:8000/security/sensor`. For example, a separate Compose forwarder can share that namespace with `network_mode: "service:DUMB"` when the Compose service is named `DUMB`. This gives the forwarder access to other loopback services too. Only share the namespace with software you trust.

    A sensor on a different host or bridge network cannot use its own loopback address to reach DUMB. Use a private, authenticated and encrypted connection to a local forwarder, or leave sensors off. Do not publish the backend port to make this work.

4. Check for the event in **Security → Activity**, under **Intelligence** for advisories and reputation reports or **Sensor** for other reports. Use a heartbeat to verify the link without reporting an incident. Check the installation ID, clock, service name and token if the report is rejected.

| Field | Requirement |
| --- | --- |
| `installation_id` | UUID for this installation. |
| `event_id` | A new canonical lowercase UUID. Replays are rejected. |
| `timestamp` | Integer Unix time in seconds, within five minutes of the backend clock. |
| `service` | Exact, case-sensitive service name from the current process inventory. |
| `kind` | `execution`, `file_access`, `connection`, `advisory`, `reputation` or `heartbeat`. |
| `severity` | `info`, `low`, `medium`, `high` or `critical`. |
| `indicator` | IP address for `reputation`; CVE identifier for `advisory`. Required for those event types. |
| `pid` | Optional positive process ID. |
| `operation` | Optional: `open`, `read`, `write`, `execute` or `connect`. |
| `target` | Optional category: `configuration`, `credential`, `executable`, `media` or `other`. |

The monitor limits ingestion to 120 attempts per minute; a report that passes authentication but fails validation can still count against the budget. **Collector health** reports the sensor stale or offline after five minutes without an accepted event. Local monitoring continues independently.

Do not send raw sensor logs, file contents, command lines or free text. A provider needs to translate its events into this restricted format. An advisory does not prove that an installed version is vulnerable, and a reported IP does not establish that a connection occurred. DUMB does not submit destinations to an external reputation service.

## Handle failures

| HTTP status | Check |
| --- | --- |
| 401 / 403 | Verify DUMB authentication and the credential for this route. A sensor token does not grant dashboard access. |
| 404 | Check support and refresh history; the requested record may no longer exist. |
| 409 | The installation or settings revision changed. Fetch the overview, confirm the target and review the latest policy or record again. Do not automatically replay an old change with new identifiers. |
| 413 / 422 | Keep JSON bodies within 16 KiB. Check field types, scope, timestamps, duplicate IDs and policy limits. |
| 429 | Back off. Collection or persistence may be busy or paused, or sensor events may be arriving too quickly. |
| 503 | Check controller storage permissions, free space and recovery state. Do not loosen permissions on the history database. |
