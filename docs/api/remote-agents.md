---
development_only: true
title: Remote agent API
description: Read approved nodes and targets, request bounded observations and confirm a single reviewed operation through the authenticated DUMB API.
icon: lucide/server
---

# Remote agent API

Check `remote_agents: true` and `remote_agents_protocol: 1` in [backend capabilities](process.md#capabilities). This is the DUMB HTTP interface for [paired agents](../features/remote-agents.md). Clients do not connect directly to an agent or supply a host address, shell command, Compose file, mount path or Docker socket.

Use `/process/external-connections/nodes` as the base path. Add `/api` when using the dashboard gateway. Supply the current DUMB bearer token on every request and send JSON for POST requests. Responses are private. Do not store review tokens or include them in logs.

## Discover approved targets

1. `GET` on the base returns `nodes`, with `id` and `can_manage` for each permitted node. This reads controller policy, not agent health.
2. `GET /{node}` requests the current inventory. It returns `version`, `node`, `arch` and `targets`. Each target has an `id`, a `kind` (`docker` or `storage`) and an `actions` list. Only offer granted actions. Management permission alone does not make every operation available.

## Read or review one action

For a read, send `POST /{node}/read`. For a change, start with `POST /{node}/preview`. Both use a target ID and a single advertised action. For example, to check directory visibility on the storage target in the pairing guide:

```json
{"target": "files", "action": "visibility"}
```

| Kind | Read | Review and confirm |
| --- | --- | --- |
| Storage | `visibility` | `probe` |
| Docker | `status`, `logs`, `metrics` | `adopt`, `start`, `stop`, `restart`, `deploy`, `update`, `rollback` |

Visibility and probe results describe the agent's namespace only. Check `cleanup_complete` after any temporary writes. Docker log summaries contain line, error and warning counts plus a truncation indicator, not raw output. Resource readings do not establish application readiness.

## Confirm a change

A successful preview returns `target`, `action`, `revision`, `confirmation` and `expires_in` (120 seconds). Show the selected node, target and action to the operator before accepting consent.

Only on approval, send `POST /{node}/apply` as the same principal with the reviewed `target`, `action`, `revision`, `confirmation` and `consent: true`. The approval is single-use. Never substitute another target, transfer the token across users or replay a submission after a lost response.

If the target or policy changes, refresh inventory and review again. A denied, incompatible, busy or offline response does not grant fallback access. An uncertain write requires a [local state check](../features/remote-agents.md#revoke-or-troubleshoot-access) before another request.
