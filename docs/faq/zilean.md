---
title: Zilean FAQ
description: Diagnose Zilean import logs, database setup and startup issues in DUMB, and check whether the indexer is ready for your media workflow.
icon: lucide/book-open
---

# Zilean FAQ


---

**Visual guide:** [See the service-page log walkthrough](../frontend/service-pages.md).

## Why does Zilean produce so many import logs? { #why-is-zilean-spamming-my-logs }

An initial hash-list import can be busy. Progress messages are expected; repeated exceptions or failed PostgreSQL connections need investigation.

Zilean parses all the [Debrid Media Manager](https://github.com/debridmediamanager/debrid-media-manager) (DMM) hash lists and saves them into the PostgreSQL database. 

Then, it will run a scheduled update to add/remove any new hash content. 

Import time depends on the source lists, database performance, and host. Check that progress continues rather than treating every long run as healthy.

## Why does `dotnet restore` say that no .NET SDKs were found?

The production DUMB image intentionally contains the .NET runtime without the
full build SDK. The prebuilt Zilean service does not need an SDK to run. A
release, branch, or fork rebuilt inside the running container needs a managed
local .NET 10 SDK.

<!-- release:start -->

The source installer normally keeps this SDK under the managed source directory,
such as `/zilean/.dotnet-sdk` for the default layout.

<!-- release:end -->

<!-- dev:start -->

Development image-runtime override builds keep their verified SDK under
`<install-cache>/dependencies/image-runtime-dotnet/.dotnet-sdk`. With the default
[install-cache location](../features/install-cache.md), that is
`/config/.cache/dumb/dependencies/image-runtime-dotnet/.dotnet-sdk`.
Legacy or custom source-installer paths can still use a local `.dotnet-sdk`
directory such as `/zilean/.dotnet-sdk`; use the executable path in the logs to
identify the path actually selected.

<!-- dev:end -->

Current DUMB startup verifies that the selected `dotnet` executable exposes the
required SDK immediately before restore and logs both the SDK major and binary
path. If restore still returns the runtime-only error (normally exit code 145),
DUMB prepares a verified replacement for the managed local SDK and retries once.
A persistent failure remains visible in DUMB logs while the DUMB API and Frontend
stay available.

When reporting this issue, include the lines before `dotnet_env_restore` that
contain `Using .NET SDK` or `Retrying zilean restore`. When retesting a fix, confirm
that the published image includes its controller commit before pulling and
recreating the container.

<!-- dev:start -->

## Why does startup say the installed override differs from its accepted bytes?

This is DUMB's accepted-program integrity check, separate from SDK provisioning.
It checks program entries, contents, permission modes and supported links, not
just a version label. In affected older development builds, DUMB's configure
phase could add the public `wwwroot` → `app/wwwroot` alias after the override was
accepted, causing a mismatch on the next restart.

Development builds containing the layout repair qualify that alias before
recording the program. Recovery of known alias-only drift must reconstruct a
candidate from authenticated accepted cache bytes or the same accepted source;
it does not approve changed live files. Different assemblies, assets, permissions
or unexpected aliases remain blocked. Publishing a source fix does not update
an already-built dev image.

Preserve the program tree, application data, PostgreSQL data and accepted-target
records while diagnosing this error. Do not delete receipts or integrity markers
to bypass it. See [accepted install targets](../features/install-cache.md#container-recreation-and-accepted-install-targets).

<!-- dev:end -->

## Why does a Zilean fork warn that the PostgreSQL password is empty or `postgres`?

Some forks emit this security warning when the configured database password is
empty or is the default `postgres`. The warning is not fatal by itself and does
not explain an SDK activation or accepted-program integrity failure.

For DUMB's managed PostgreSQL connection, review the central PostgreSQL settings
and Zilean's connection settings together. Changing a configuration value alone
does not necessarily change an existing database role's password. Coordinate any
credential change with the existing role and every client using it; do not rotate
credentials or remove database data as a blind repair for an override error.
Do not include passwords or connection strings in support reports.
