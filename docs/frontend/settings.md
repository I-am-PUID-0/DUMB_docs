---
title: Settings
description: Find DUMB dashboard preferences, authentication settings, embedded UI controls and system information, with links to each configuration guide.
icon: lucide/settings
---

# Settings

Open **Settings** from the sidebar. Expand a section to change its values. Closing a section changes only the layout; it does not disable the feature.

<!-- release:start -->
Sections start expanded and remember their open/closed state in each browser.
<!-- release:end -->
<!-- dev:start -->
Choose a category in the left sidebar (above the controls on phones), or type a keyword such as **Plex**, **theme** or **Geek Mode** in **Find a setting**. Press Enter to open the first result.

| Category | Sections |
| --- | --- |
| Display | Dashboard, Appearance, Log Timestamp Format |
| Notifications | In-app notices, destinations, routing and delivery history |
| Services & setup | Service Policies, Onboarding, Embedded UIs, Advanced |
| Access & tokens | Authentication and user management when supported, Tokens |
| Backups & restore | Backup storage, schedules, archives and recovery |
| About & support | About, Service artwork and licenses, Support, Contributors |

Dashboard opens by default. Each browser remembers explicit open/closed choices. Following a section link temporarily opens its category and panel without replacing your saved choice.
<!-- dev:end -->

<!-- docs:visual scenario=settings-overview type=image -->

## Find a setting

| Section | What to change |
| --- | --- |
| Appearance | System, light, or dark theme |
| About | Review installed API/frontend versions and retained update notices |
| Onboarding | Reopen saved setup tasks or launch the setup wizard again |
| Embedded UIs | Enable proxied service interfaces |
| Notifications | In-app notice choices, outbound destinations, event routing, tests, and delivery history |
| Tokens | Plex and GitHub credentials |
| Log Timestamp Format | Date order, 12/24-hour clock, and zero padding |
| Advanced | Geek Mode |
| Authentication | Sign-in provider and enabled DUMB users |
| Support and Contributors | Project and maintainer links |

<!-- dev:start -->
The **Advanced** section also includes service utilities.
On supporting builds, **Service Policies** appears before Advanced and provides
one overview of update, automatic-restart and logging policies for services and instances.
<!-- dev:end -->

<!-- dev:start -->
## Dashboard

Use **Show stack health** and **Show service map** independently. Hiding the map removes both navigation links and stops the map from loading connections. It does not turn off service health checks. Choose **Compact** or **Expanded** service cards and **Graph** or **List** as the default map view. The dashboard card shortcut also changes the saved layout. These choices apply to this browser. [Minimal mode](dashboard.md#minimal-mode) temporarily shows a list instead of the graph without replacing the saved default.

<!-- docs:visual scenario=settings-dashboard type=image -->
<!-- dev:end -->

## Appearance

<!-- release:start -->
Choose **System Default** to follow your operating system, or select a light/dark palette. This preference is stored in the browser and does not change backend configuration.
<!-- release:end -->
<!-- dev:start -->
Open **Settings → Display → Appearance**. Enable [Minimal mode](dashboard.md#minimal-mode) to reduce motion and polling for this browser only, independently of the shared theme. Choose **System Default** to follow each device’s light or dark preference, or select a palette.

- **All browsers** (default) saves the theme for everyone on this DUMB installation. Connected dashboards follow changes through the live status feed.
- **This browser only** keeps a separate choice on this browser. Previously saved browser themes remain local after upgrading.
- To stop overriding the shared theme, select **All browsers**. To share your local choice instead, select **Use this theme for all browsers**. Other browsers with overrides keep them.

If shared appearance is unavailable, theme changes stay in this browser.
<!-- dev:end -->

<!-- docs:visual scenario=settings-appearance type=video -->

## About section

### Version information

The About section shows the installed API, frontend, and service versions. Select an **Update available** badge to open the **DUMB Updates** dialog. Where GitHub history includes the installed release, it also shows how many releases the component is behind. Moving development builds show **Dev build** instead of an invented release count.

For enabled services with a support link, select **Sponsor** to open the project’s sponsorship or donation page.

Dismissing a banner does not remove the backend's update result from About.
Supporting builds save the visibility choice in your account's
[in-app notice preferences](#in-app-notices), rather than only in that browser.

<!-- dev:start -->
Ordinary stable notices are suppressed when the installed version is equal to or newer than that release. Explicit branch, commit, and release selections remain available for review.
<!-- dev:end -->

<!-- docs:visual scenario=settings-about type=image -->

<!-- dev:start -->
### Service artwork and licenses

Open **Settings → About & support → Service artwork and licenses**, or search Settings for **icon attribution**. Select **Artwork sources and notices** for individual icon sources and credits. Services without a bundled logo use a generic symbol.

<!-- docs:visual scenario=settings-service-artwork type=image -->
<!-- dev:end -->

### Launch Onboarding

Choose **Launch Onboarding** and confirm to review services again. If onboarding has already completed, you can go directly to optional services.

Existing application data is retained, but the wizard can apply new settings over the current configuration. Already enabled non-instance services are not offered as new selections; use their service pages for ordinary configuration changes.

<!-- dev:start -->
Choose [**Connect an existing service**](../features/external-connections.md) to test, save or disconnect a supported external service without relaunching the wizard. This requires DUMB authentication and separate access grants.

Choose **Open setup checklist** to return to saved tasks without restarting
onboarding. If you dismissed the current setup's automatic panels, **Show
checklist on dashboard again** restores them on the dashboard and matching
service pages for the current notice-preference profile. Hiding or reopening the checklist does not
complete unfinished tasks. See [Setup checklist and automation](../features/setup-checklist.md#follow-progress-and-finish-later).
<!-- dev:end -->

<!-- docs:visual scenario=settings-onboarding type=image -->

## Embedded service UIs

Select **Enable embedded service iFrames** to add embedded application tabs, direct links, and full-window controls to supported service pages. Disabling it removes dashboard access through those routes; native-port access still depends on your deployment's port mappings.

<!-- docs:visual scenario=settings-embedded-uis type=image -->

See [Embedded service UIs](../features/embedded-ui.md) for routing, application logins, and Authelia/TPA SSO exceptions.

## Notifications

In-app reminder visibility and outbound event delivery have independent controls.

### In-app notices

On supporting backend and dashboard builds, **Settings → Notifications → In-app
notices** manages saved dismissals and reminders for DUMB updates, InfiniDysk
upgrade invitations and completed jobs, and the saved setup checklist. The same
backend preferences retain the walkthrough's display position.

<!-- dev:start -->
Open **Notifications** to manage these preferences. They apply across the dashboard, not just to the page where you dismissed a notice.
<!-- dev:end -->

Preferences belong to your authenticated DUMB account on this installation and
follow that account across browsers and site addresses. When authentication is
disabled, everyone uses one shared profile. Old origin-wide browser choices are
not automatically assigned to an account, so you may need to dismiss a reminder
once again after moving to account preferences.

Each category shows its hidden or snoozed notices. Choose **Show again** for
that category, or **Refresh saved choices** to reload the latest preferences.
Restoring notice visibility does not change your saved walkthrough position.
You can always open saved tasks through
**Settings → Services & setup → Onboarding → Open setup checklist**.
Hiding or snoozing a notice does not complete, resolve, cancel or reset its work.
Active operations, errors, recovery, required cleanup and required restarts
override suppression. A different update target or setup/job identity can show
a new notice.

<!-- dev:start -->
**Recovered startup history** has a separate server-saved choice in this same
section. After all expected services have a fresh, confirmed ready result, use
**Dismiss recovered notice** to hide the entire recovered startup banner.
Choose **Show recovered startup history again** here to restore the banner.
This follows your account, or the shared profile when authentication is
disabled; it never deletes boot failures, changes container health or hides
active, recovery-required, stale or unconfirmed readiness. See
[Startup lifecycle](../features/startup-lifecycle.md#recheck-readiness-without-restarting-services)
for the non-restarting **Recheck readiness** action in the dashboard toolbar.
These startup-history controls have no browser-only fallback on older backends.
<!-- dev:end -->

Older unsupported backends keep clearly labeled **browser-only** choices. If a
supporting preference API is temporarily unavailable, the dashboard reports the
problem instead of silently saving a different browser-only choice. Restore the
connection and retry; clearing browser data is not an account-preference reset.

### Outbound delivery

Outbound controls require the backend's `notifications` capability. Delivery
continues without an open browser and is not disabled by dismissing an in-app
notice.

1. Enable notifications and add an Apprise or generic webhook destination.
2. Choose minimum severity, event types, and intended enabled services.
3. Save and test the destination.
4. Review delivery history if a normal event does not arrive.

The default **Warning** minimum excludes normal **Success** events, including successful auto-restarts. **Save & test** bypasses enable switches and routing filters for that test; it does not prove a normal event matches your rules.

Saved destination URLs and headers stay on the server. A blank secret field preserves its existing value. Apprise normally delivers directly from DUMB to the provider; `apprise://` and `apprises://` explicitly use an Apprise API server.

[Notifications](../features/notifications.md) documents events, startup baselining, retries, thresholds, and delivery limitations. Browser-local Metrics banners use separate settings on the Metrics page.

<!-- docs:visual scenario=settings-notifications type=image -->

## Token settings

| Token | Used for |
| --- | --- |
| Plex | Plex API access and selected integrations, such as Riven watchlists/scans |
| GitHub | Higher API limits and authorized private/sponsored release downloads |

A GitHub token should grant only the read access required by the selected source. Public release checks normally need no token. Enter the required token here, select **Save**, and wait for **Saved**. Retry the connection or update check that needed it. Technical deployments can also use a supported [configuration override](../features/configuration.md#configuration-precedence).


<!-- docs:visual scenario=settings-tokens type=image -->

## UI preferences

**Log Timestamp Format** controls MDY/DMY date order, 12/24-hour time, and leading zeros. It changes log presentation, not the backend's timezone or original log timestamps.


<!-- docs:visual scenario=settings-log-timestamps type=image -->

<!-- dev:start -->
## Service Policies

Use **Settings → Services & setup → Service Policies** to review configured and effective policies
without opening each service page. The list includes disabled services and
individual instances; saving a disabled service's policy does not enable or start it.

<!-- docs:visual scenario=settings-service-policies type=video -->

1. Search for a service or instance and select its name.
2. Under **Automatic updates**, choose **Notify only** or **Install updates**,
   the check interval, and the daily start time where supported. The time uses
   the controller's timezone, not the browser's timezone.
3. Under **Automatic restart**, opt in that service. Leave restart overrides
   unchecked to inherit defaults, or use **Use global defaults for this service**
   to remove its explicit restart overrides.
4. Change supported **Logging** fields if needed, then select
   **Save selected service policies**. Check the result and any follow-up note.

Saving applies only the edited policy fields. It does not install an update,
enable a service, start or stop a process, change a source pin, or save unrelated
temporary configuration edits. Logging changes may need a separate normal
service restart. Pins and source-specific update restrictions remain in force.
**Install updates** does not approve a
[major update](../features/auto-update.md#review-a-major-update).

**Global auto-restart defaults** has a separate **Save global restart defaults**
button. Its master switch and defaults apply only to opted-in services, without
changing their selection or explicit overrides. An empty selection monitors
nothing, even with the master switch on. These are not global auto-update defaults
and do not automatically opt in future services or instances.

If settings changed elsewhere, reload the current policies and review your
draft again; a stale save is not applied automatically. If a policy was saved but
rescheduling failed, use **Retry applying saved update schedule** after restoring
the connection. That retry applies the saved schedule, not an immediate update.

Older unsupported backends link to existing service-page controls. If support
cannot be confirmed, retry loading instead of assuming a policy was saved.
For individual operations, use [Auto-update](../features/auto-update.md) and
[Auto-restart](../features/auto-restart.md).

<!-- dev:end -->

## Advanced

<!-- dev:start -->
### Service utilities

Choose **Service or instance**, then a tool for that exact target. The selector includes enabled/running services and instances with saved utility state, and omits unconfigured disabled templates.

Available shortcuts include Media Protection, Symlinks, Database Health/Migration, InfiniDysk 2 migration, Rclone Optimizer, Seerr Sync, and Plex Status. They depend on backend and service capabilities. Opening a tool does not run it or accept its confirmations. Viewing Database Health does not enable collection.
<!-- dev:end -->

### Geek Mode

This is a preference in the **DUMB dashboard**, separate from the Geek mode switch in this documentation site's header. The dashboard preference adds diagnostic controls to the application; the docs switch reveals explanations and alternative methods in these guides.

Open **Settings → Services & setup → Advanced → Geek Mode** and enable it for extra diagnostic details. Return to a service page to see the additional controls:

| Location | Additional information |
| --- | --- |
| Service header | Internal config key and process name |
| Dependencies | API latency, Copy JSON, and Mermaid source in Flow |
| Process Metrics | PID, uptime, CPU/RSS, I/O, listening ports, paths, and restart history |
| Dashboard cards | CPU/RSS badges, refreshed every five seconds |
| Supported database services | Summary of explicitly enabled Database Health collection |

Database Health stays opt-in per service. Geek Mode does not run repair, integrity checks, or migrations.

The [dependency-panel example](service-pages.md#dependency-graph-view) shows its ordinary views. Geek Mode adds the diagnostic controls listed above.

<!-- docs:visual scenario=settings-advanced type=image -->

## Authentication settings

### Authentication provider

<!-- release:start -->Choose **Local**, **Hybrid**, or **OIDC only** when supported by the connected API. Hybrid retains local login for recovery. OIDC-only requires an explicit lockout-risk confirmation.<!-- release:end --><!-- dev:start -->Under **Authentication mode**, choose **Local accounts only**, **SSO + local fallback (recommended)** when available, or **SSO only**. Local fallback lets you sign in if your provider is unavailable. Switching to **SSO only** requires explicit confirmation that you understand the lockout risk.<!-- dev:end -->

The provider editor supports managed/external Authelia and provider presets including Google, Authentik, Keycloak, Entra ID, Auth0, Okta, ZITADEL, Dex, and generic OIDC. Each external provider needs a web application, client ID/secret, and the exact browser-facing HTTPS callback:

```text
https://dumb.example.com/api/auth/oidc/callback
```
<!-- dev:start -->
For external providers, register the exact callback at the provider. If Settings opened through a local address or IP, enter the browser-facing HTTPS address first. Select **Check discovery**, resolve any errors and select **Save provider**. Keep local fallback enabled while you test sign-in in a separate private browser window.
<!-- dev:end --><!-- release:start -->
Opening Settings through localhost or an IP address leaves the callback blank. Enter the real HTTPS FQDN and register the exact value at the provider. Select **Check discovery**, correct any reported error, then select **Save provider**. Keep Hybrid mode while testing provider sign-in in a separate private browser window.

For bootstrapped DUMB-managed Authelia, **Link managed Authelia** creates/reuses a dedicated client and transfers its secret without displaying it. Use the [Authelia wizard](../services/optional/authelia.md) for bootstrap and route setup.
<!-- release:end --><!-- dev:start -->
For bootstrapped DUMB-managed Authelia, linking creates or reuses a dedicated client and transfers its secret without displaying it. Use the [Authelia wizard](../services/optional/authelia.md) for bootstrap and route setup.

For the managed preset, choose **Route handling**, then **Review managed link**.
Settings can configure the Authelia portal route, not the DUMB frontend route.
See [Review managed Authelia linking](../features/authentication.md#review-managed-authelia-linking) for confirmation and recovery.
<!-- dev:end -->
Provider TLS verification stays enabled by default. **Allow private endpoint IPs** and **Allow HTTP** are explicit outbound connection exceptions for a trusted provider; changing presets resets them. The full [authentication guide](../features/authentication.md#configure-an-oidc-provider) covers claim mapping and provider restrictions.

<!-- docs:visual scenario=settings-auth-provider type=image -->

### Enable/disable authentication

Enable authentication before allowing untrusted network access. Disabling it exposes DUMB controls to anyone who can reach the API.

### User management

Add, disable, enable, or delete local users under Authentication. DUMB protects the last active user from disable/delete. All enabled users have the same operator privileges; groups do not create viewer or administrator roles.

Follow the [sign-in and access-check diagram](../features/authentication.md#sign-in-and-check-access) when testing an authentication change.

<!-- docs:visual scenario=settings-authentication type=image -->

<!-- dev:start -->
## Backups and restore

<!-- docs:visual scenario=settings-backups type=image -->

1. Register an already-mounted destination.
2. Choose `.tar` or `.tar.zst`, then run **Preview backup**.
3. Review coverage, capacity, exclusions, and downtime before confirming archive creation.
4. Follow the application-wide progress notice until completion.

The preview scans while applications remain running. **Cancel preview** waits for its cleanup; closing the page does not cancel backend work. Manual compression and schedule compression are separate choices, and compression does not encrypt an archive.

A fresh installation can reach restore before application onboarding after normal authentication setup/login. **Recovery required** retains instructions and may block service/setup actions until recovery completes. Reconnect after a lost connection to establish the actual terminal state. Do not stop DUMB or the host during a running backup or restore.

Use [Installation backup and restore](../features/installation-backups.md) for the complete procedure and [Backup storage](../features/backup-storage.md) for destination identity and mount checks.
<!-- dev:end -->

## Support and contributors

Open **Settings → Support** for project links. Expand **Contributors** to load
the people maintaining DUMB and its frontend from GitHub. The list loads only
when the section opens and is reused until you leave Settings. If GitHub is
unavailable, select **Retry**. Neither section requires Geek Mode.

<!-- docs:visual scenario=settings-support type=image -->

<!-- docs:visual scenario=settings-contributors type=image -->

## Related pages

- [Dashboard](dashboard.md) for service cards and updates.
- [Service pages](service-pages.md) for per-service controls and configuration editors.
- [Metrics](metrics.md#alert-thresholds) for browser-local alert thresholds.
