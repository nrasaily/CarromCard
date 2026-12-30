# Staging and release checklist

Do not deploy the recovered baseline over an existing installation until the
original project, migrations, secrets, media, and database are backed up and
compared. Use a distinct staging database and accounts.

## Backend
- Install backend/requirements.txt. Optional loopback QA:
  install backend/requirements-qa.txt as well.
- Configure CARROM_DEBUG=0, CARROM_SECRET_KEY (unique strong secret),
  CARROM_ALLOWED_HOSTS (explicit hosts), POSTGRES_DB, POSTGRES_USER,
  POSTGRES_PASSWORD, POSTGRES_HOST, POSTGRES_PORT and REDIS_URL through the
  hosting platform's secret/configuration manager. Never put values in Git.
- Terminate TLS correctly; enable CARROM_TRUST_PROXY_HTTPS=1 only if the trusted
  proxy removes untrusted forwarded headers. Set CARROM_CSRF_TRUSTED_ORIGINS
  to the exact authorized HTTPS origins where required.
- Verify database and Redis networking, restricted access, backups and restore.
  Run migration plan and check --deploy before migrating the staging database.
  HSTS is enabled; subdomain and preload settings require domain-wide review.
- Deploy an ASGI server with HTTPS/WSS, secure static/media serving, health
  checks, observability (without tokens or private hands in logs), abuse
  monitoring and load tests. Shared Redis is used for cache and channel layer.
- Set the Godot project setting carrom/network/api_base to the verified HTTPS
  API origin/path; plain HTTP is accepted only for loopback development.
- Keep demo purchases disabled outside isolated QA. Real platform purchases
  require store agreements, sandbox products, receipt validation, refunds and
  restoration. No cash-out, real-money wagering, or native payment integration
  is provided.

## Clients
| Target | Remaining validation |
|---|---|
| iOS | Mac/Xcode export, identifiers, signing, iPhone touch/layout, background/resume |
| Android | SDK export, signing, low-memory device and network checks |
| Web | browser export, WebSocket/TLS, CORS/origin review, browser compatibility |
| macOS | native export, keyboard/mouse, signing/notarization |
| Windows | native export, input/display, installer and signing |
| Linux | native export, input/display and packaging |

Install matching Godot export templates before exporting. No signing
credentials, platform builds or distribution approvals are included. Test
different aspect ratios, accessible controls, language rendering (especially
Arabic RTL and non-Latin fonts), performance, account switching and recovery
across real devices.

## Launch gates
Complete actual deletion and moderation workflows, privacy/terms and support
review, confirm the rules and virtual economy with the owner, and complete the
platform-specific release tests. Native production voice remains separate
from the existing browser pilot.
