---
development_only: true
title: Sportarr
description: Set up sports replay monitoring in DUMB with Sportarr, Prowlarr, per-instance download clients and a sports library your media server can read.
icon: lucide/trophy
---

# Sportarr

[Sportarr](https://github.com/Sportarr/Sportarr) tracks leagues, teams and events, finds replays and organizes them for a media server. It is off by default. It does not supply indexers, provider accounts or live channels.

## Set up one league

1. During guided setup, enable Arr automation and **Include sports replay automation (Sportarr)**. For a sports-only setup, choose **Sportarr** under **Library automation** in manual selection. Pick the intended download workflow and add **Prowlarr** if you want indexer synchronization.
2. Start the services. Open **Embedded UI** on the Sportarr service page. Complete Sportarr's sign-in setup before exposing it to other users. DUMB sign-in does not protect a separately published native port.
3. In [Prowlarr](prowlarr.md), select the exact Sportarr instance. Test its application and confirm the intended indexers appear in Sportarr. DUMB uses the native Sportarr application when available, otherwise the [Sonarr-compatible application](https://wiki.sportarr.net/integrations/prowlarr/). TV/Sport is category **5060**.
4. Under **Settings → Download Clients**, test the saved client. Check **Media Management** for the sports root. Choose your quality profile, add one league or team and monitor one event before enabling wider monitoring.
5. Follow one authorized replay through search, queue and import. Confirm the imported link resolves from your media server, then scan and play it. For [Plex](https://wiki.sportarr.net/integrations/plex/), use a separate TV Shows library with Sportarr's metadata provider. Configure metadata agents in your media server, not in Sonarr.

## What DUMB connects

| Workflow | Sportarr settings |
|---|---|
| [Decypharr](decypharr.md) | Native torrent client with a callback to this instance. A configured Usenet provider also enables the separate experimental Decypharr Usenet client. |
| [InfiniDysk](infinidysk.md) | NZBdav-compatible client using the local SAB API and an instance-specific category. |
| Both | Separate clients with a shared sports root under `/mnt/debrid/combined_symlinks`. |
| [AltMount](altmount.md) | SABnzbd-compatible client. Select and verify your own import root. |

DUMB requests symlink imports and leaves automatic removal off on new streaming clients. Sportarr may copy media if linking fails. Check free space, link targets and mount access before enabling unattended imports. If the mount disappears, pause imports and automatic cleanup until it returns. Review [media library protection](../../features/media-library-protection.md) for the playback server.

DUMB preserves conflicting or disabled clients. If a test fails, check the selected instance, port, category and credentials instead of adding duplicates. After a provider key or port change, review the saved client and test it again. Local downloaders such as SABnzbd require their own manual client and storage configuration.

## Instances and updates

The first native port is `1867`. Each instance needs a distinct port and data directory. The default directory is `/sportarr/default`, persisted under DUMB's data root. Back up its configuration and SQLite database together. Keep the API key private.

DUMB installs the native Linux x64 or ARM64 release. Use the service page for logs, health and release updates. Leave Sportarr's own automatic updater off. Monitoring, quality choices, metadata providers and optional [IPTV recording](https://wiki.sportarr.net/features/iptv-dvr/) remain under your control.
