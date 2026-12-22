---
development_only: true
title: Kavita
description: Set up Kavita in DUMB, add an existing ebook or comic library, verify the reader and distinguish persistent application data from the book files.
icon: lucide/book-open
---

# Kavita

Kavita serves ebooks, comics and manga in a browser. Use it to read an existing collection, not to acquire titles. For audiobook playback, see [Audiobookshelf](audiobookshelf.md).

## Open a book

1. Mount your books or comics inside DUMB, for example at `/books`. The service account needs read access to the library. You do not need to move books into the application directory.
2. Select **Kavita** under **Media libraries and playback** in [onboarding](../../frontend/onboarding.md). Use version 0.9.2 or newer. Keep the private data directory writable and persistent.
3. Open the Web UI and complete account setup. If you publish the default port directly, use `http://<host>:5000/kavita/`. Port 5000 is not published by the default Compose file.
4. Add a library, select its type and choose the mounted container path. After the scan, open a known title and turn a page to verify that the reader can fetch the content.

Use the embedded reader without publishing a port. For a direct OPDS client, check Kavita's assigned port before mapping it: Clyde also defaults to 5000.

DUMB verifies the published SHA-256 checksum for stable Linux releases on AMD64 and ARM64. It blocks versions older than 0.9.2. Updates and service resets retain the library state separately from the program files.

## Check paths and startup

| Path inside DUMB | Purpose |
|---|---|
| `/data/kavita` | Persistent application state and initialized settings. Back this up separately from the books. |
| `/opt/kavita` | Installed program. Do not make this directory writable to fix first-run settings. |
| `/log/kavita.log` | Startup and scan diagnostics, also available through **Service Logs**. |

DUMB configures the base path `/kavita/` during installation. Kavita 0.9.2 can still log **There was an error setting base url** when it tries to rewrite the read-only web entry point. Verify that the page, scripts and reader load before treating this as harmless. If direct access works but embedded access fails, check the installed version and proxy path rather than resetting the library.
