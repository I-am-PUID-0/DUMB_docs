---
title: Optional Services Overview
description: Choose optional DUMB tools for subtitles, requests, monitoring, streaming, database administration, identity, and application routing.
icon: lucide/puzzle
---

# Optional services

Add these tools when you need their specific function. They are not required by every DUMB installation, but other applications or users may depend on them once configured.

<!-- visual:service-flow -->
## At a glance

Add an optional tool for a specific job and verify its connections before relying on its automation.

```mermaid
flowchart TD
    A["Choose a job"] --> B["Requests or watchlists"]
    A --> C["Subtitles or monitoring"]
    A --> D["Remote access or sign-in"]
    B --> E["Connect only the intended applications"]
    C --> E
    D --> E
    E --> F["Test the complete task"]
```


## Optional Service Index

| Service                           | Description                                                 | Used By                        |
| --------------------------------- | ----------------------------------------------------------- | ------------------------------ |
| [pgAdmin](../optional/pgadmin.md) | Web-based PostgreSQL administration UI                      | PostgreSQL                     |
| [Riven Frontend](../optional/riven-frontend.md) | Web-based UI for management of the [Riven Backend](../core/riven-backend.md) | Riven |
| [Tautulli](../optional/tautulli.md) | Plex monitoring and statistics                            | Plex Media Server              |
<!-- dev:start -->
| [Navidrome](navidrome.md) | Stream a mounted music library | Music listeners |
| [Kavita](kavita.md) | Read and organize ebooks and comics | Readers |
| [Kometa](kometa.md) | Manage Plex collections and metadata | Plex administrators |
| [SABnzbd](sabnzbd.md) | Complete local Usenet downloads; manual server, storage and Arr setup | Explicitly chosen local-download consumers |
| [Audiobookshelf](audiobookshelf.md) | Audiobook and podcast libraries with basic ebook reading | Standalone media libraries |
| [Chaptarr](chaptarr.md) | Audiobook and ebook acquisition and organization | Manually connected indexers, download clients, and book libraries |
| [Autobrr](autobrr.md) | Monitor tracker announcements and run manually configured release actions | Operator-configured trackers, filters and download clients |
<!-- dev:end -->
| [Bazarr](../optional/bazarr.md) | Subtitle search and management                              | Sonarr, Radarr                 |
| [Pulsarr](../optional/pulsarr.md) | Plex watchlist request automation                         | Plex, Sonarr, Radarr           |
| [Maintainerr](../optional/maintainerr.md) | Rule-based library cleanup and leaving-soon collections | Plex/Jellyfin/Emby, Sonarr, Radarr, Seerr, Tautulli |
| [mediastorm](../optional/mediastorm.md) | Self-hosted streaming for Debrid, torrent, and Usenet sources | PostgreSQL, playback providers |
| [AIOStreams](../optional/aiostreams.md) | Configurable Stremio addon aggregator for Debrid and Usenet playback | Prowlarr, Zilean, InfiniDysk, AltMount |
| [Traefik Proxy Admin](../optional/traefik-proxy-admin.md) | User-managed Traefik reverse proxy routes | Traefik, PostgreSQL |
| [Authelia](../optional/authelia.md) | Identity provider, DUMB/TPA OIDC, and Traefik ForwardAuth | Traefik, PostgreSQL |
| [Cloudflared](../optional/cloudflared.md) | Cloudflare Tunnel connector for DUMB Traefik | Traefik |
| [Zilean](../optional/zilean.md)   | Debrid scraper and metadata cache for various core services | Riven, Clyde |

---

## Before enabling a tool

- Check its service guide for required databases, upstream accounts, and first-run setup.
- Confirm library paths are visible inside the DUMB container before configuring a media consumer.
- Review schedules before enabling a tool that searches, downloads, or removes content.
- Configure access protection before publishing an application route.

## Common choices

| Need | Tool |
|---|---|
| Inspect PostgreSQL or schedule database jobs | [pgAdmin](pgadmin.md) |
| See Plex activity and playback history | [Tautulli](tautulli.md) |
| Add subtitles to Sonarr/Radarr libraries | [Bazarr](bazarr.md) |
| Route Plex watchlist requests | [Pulsarr](pulsarr.md) |
| Review library retention rules | [Maintainerr](maintainerr.md) |
<!-- dev:start -->
| Download and unpack complete Usenet files locally | [SABnzbd](sabnzbd.md); configure its connections manually |
| Serve books and podcasts | [Audiobookshelf](audiobookshelf.md) |
| Find and organize audiobook or ebook files | [Chaptarr](chaptarr.md); connect acquisition and playback separately |
| Automate private-tracker release workflows | [Autobrr](autobrr.md); review each filter and action before enabling it |
<!-- dev:end -->
| Aggregate Stremio addons | [AIOStreams](aiostreams.md) |
| Add identity and protected application routes | [Authelia](authelia.md), [Traefik Proxy Admin](traefik-proxy-admin.md), and optionally [Cloudflared](cloudflared.md) |

AIOStreams needs a dedicated trusted HTTPS `BASE_URL` for remote Stremio clients. Its embedded DUMB UI is an administration view; it is not the addon installation address.

<!-- dev:start -->
These services are disabled by default. Use the detailed guides for container paths and first-start checks.

## Navidrome

[Set up Navidrome](navidrome.md) to stream an existing music library. Keep the database and encryption key together.

## Kavita

[Set up Kavita](kavita.md) to read books and comics. Mount the library separately from the server's application data.

## Kometa

[Set up Kometa](kometa.md) to schedule Plex metadata and collection updates. Choose one configuration or separate schedules by library.
<!-- dev:end -->

## Related pages

- [All services](../index.md)
- [Core services](../core/index.md)
- [Dependent services](../dependent/index.md)
