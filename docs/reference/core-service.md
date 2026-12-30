---
title: Core service routing
description: Look up core_service workflow selectors, understand Arr and indexer routing, and configure separate or combined Debrid and Usenet instances.
icon: lucide/waypoints
---

# Core service routing

`core_service` is the flag DUMB uses to route automation between Arrs and the core
download workflows. It keeps Debrid- and Usenet-based stacks isolated while
still allowing multiple instances of the same Arr service.

## Where `core_service` is used

| Config block | Purpose |
|-------------|---------|
| Arr instances (`sonarr`, `radarr`, `lidarr`, `whisparr`) | Selects the download workflow(s) to auto-wire. |
<!-- dev:start -->
| [Sportarr](../services/core/sportarr.md) | Connects the sports instance to the selected streaming clients. |
| [Chaptarr](../services/optional/chaptarr.md#first-setup) | Leave blank for manual book setup or select one download service. |
<!-- dev:end -->
| NeutArr instances | Filters which Arr instances are sent to NeutArr. |
| Profilarr instances | Filters which Arr instances are auto-linked to Profilarr. |
| rclone/zurg instances | Labels the instance for the workflow it supports. |

## Routing map

```mermaid
%%{ init: { "flowchart": { "curve": "basis" } } }%%
flowchart TD
    ARR[Arr instances]
    CS{core_service}
    DEC[Decypharr Debrid/Usenet workflow]
    NZB[InfiniDysk workflow]
    ALT[AltMount workflow]
    PROWLARR[Prowlarr apps + tags]
    IDX[Tagged indexers]
    NEUTARR[NeutArr instance]
    PROFILARR[Profilarr instance]

    ARR ==> CS
    CS -- decypharr --> DEC
    CS -- infinidysk --> NZB
    CS -- altmount --> ALT
    DEC ==> PROWLARR
    NZB ==> PROWLARR
    ALT ==> PROWLARR
    PROWLARR ==> IDX
    IDX ==> ARR
    CS ==> NEUTARR
    CS ==> PROFILARR
```

## Supported values

Use one or more of the core workflow keys:

| Value | Workflow | Typical use |
|-------|----------|-------------|
| `decypharr` | Debrid and/or Usenet workflow | Decypharr torrent and Sabnzbd-compatible Arr clients |
| `infinidysk` | Usenet workflow | InfiniDysk + Usenet indexers |
| `altmount` | Usenet workflow | AltMount SABnzbd-compatible client + Usenet indexers |

Leave `core_service` empty if you do not want DUMB to auto-wire a service into a
workflow. To combine workflows, set `core_service` to a list or use a
comma-separated string.

<!-- dev:start -->
**Chaptarr is a single-service exception.** Set `chaptarr.core_service` to one of the three keys above, not a list or comma-separated string. An empty value keeps the native setup manual even when a downloader is enabled. Selecting a core enables [book clients, separate format categories and library roots](../services/optional/chaptarr.md#connect-one-download-service). Prowlarr assignment and Audiobookshelf import notifications are separate choices, not automatic results of the routing map.
<!-- dev:end -->

## What DUMB does with it

When `core_service` is set on an Arr instance, DUMB:

- Configures matching download clients (Decypharr, InfiniDysk, and/or AltMount).
- Adds or updates Arr root folders and permissions where that workflow's setup
  hook owns them. AltMount configures the download-client connection but leaves
  its import strategy and Arr root folders operator-managed.
- Creates Prowlarr apps tagged with the same core service(s) so indexers sync
  only to the intended Arrs.

When `core_service` combines Decypharr with InfiniDysk or AltMount, DUMB uses the
shared `/mnt/debrid/combined_symlinks/<slug>` base for the Decypharr-owned Arr
root. InfiniDysk without Decypharr keeps its InfiniDysk symlink root, and AltMount does
not independently rewrite the Arr root folder.

When `core_service` is set on a NeutArr instance, DUMB:

- Sends Arr instances whose core services overlap the NeutArr instance.

When `core_service` is set on a Profilarr instance, DUMB:

- Auto-links only Arr instances whose core services overlap the Profilarr instance.
- Seeds profile/custom format/regex/media-management sync for those Arr instances (when `use_profilarr` is enabled on the Arr).

## Example: split Debrid and Usenet workflows

```json
"radarr": {
  "instances": {
    "Debrid": {
      "enabled": true,
      "core_service": "decypharr",
      "use_neutarr": true,
      "use_profilarr": true,
      "port": 7878
    },
    "Usenet": {
      "enabled": true,
      "core_service": "infinidysk",
      "use_neutarr": false,
      "use_profilarr": false,
      "port": 7879
    }
  }
}
```

In this layout:

- The Debrid Radarr instance syncs with Decypharr and Debrid indexers.
- The Usenet Radarr instance links to InfiniDysk because its `core_service` is `infinidysk`. Change that field to select another workflow.
- NeutArr only receives the Debrid instance because `use_neutarr` is set there.
- Profilarr only links the Debrid instance because `use_profilarr` is set there.

## Example: combine workflows on one Arr instance

```json
"sonarr": {
  "instances": {
    "Combined": {
      "core_service": ["decypharr", "infinidysk", "altmount"],
      "use_neutarr": true,
      "use_profilarr": true
    }
  }
}
```

In this layout, DUMB wires Decypharr, InfiniDysk, and AltMount download clients for
the same Sonarr instance. Decypharr and InfiniDysk coordinate the DUMB-managed
combined root; AltMount's import strategy and compatible Arr paths still need
to be reviewed in AltMount.

## Related references

- [Multi-instance setup](instances.md)
- [Prowlarr](../services/core/prowlarr.md)
- [NeutArr](../services/core/neutarr.md)
