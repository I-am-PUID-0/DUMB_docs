---
development_only: true
title: Navidrome
description: Mount a music library, start Navidrome in DUMB, test playback, and preserve the database and encryption key when moving or restoring the server.
icon: lucide/music
---

# Navidrome

Navidrome streams music you already have. It does not download albums. Choose it under **Media libraries and playback** in [onboarding](../../frontend/onboarding.md) if you want a music server independent of your video library.

## Play the first album

1. Make the music folder visible inside DUMB. The default is `/data/music`. For a different mount, set `navidrome.music_folder` to its **container** path. A read-only library mount is sufficient for playback.
2. Confirm the service account can read the files and traverse the parent directories. Keep application state writable and separate from the music.
3. Start Navidrome and open its UI. For a directly published default port, use `http://<host>:4533/navidrome/`. The default DUMB Compose file does not publish this port. See [service ports](../../reference/ports.md).
4. Create the first administrator account. Wait for the scan, search for an album you know is present, and play a track.

If the library is empty, compare the folder shown inside DUMB with the configured music folder. Check **Service Logs** or `/log/navidrome.log` for access or scanner errors before changing permissions.

## Preserve the server

Persist `/config/navidrome`, including the default data directory `/config/navidrome/data`. Back up the private encryption key and database together, including the database separately if you changed its location. A database without its original key may not start. Back up the music itself separately.

If removal reports a retained database recovery journal, preserve the configuration directory, journal and original key. DUMB checks the journal before the next start. Do not delete the key to clear a warning. Review [reset and removal](../../features/service-reset.md) before retrying.
