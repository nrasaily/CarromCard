# CarromCard — recovery and development audit

Date: December 29, 2026 (New York)
Remote baseline: main, commit 2a2430854165712f61e85136298554f3c4394a23.
The original GitHub main contained only empty README and gitignore files.
The 26 saved setup and upgrade scripts were replayed in an isolated working directory in their original order and compatible source checks passed through V0.14.2. No Mac project or personal game data was accessed. The Django migrations were regenerated from seven historical model states, so verify them against the real Mac migrations before adopting this branch.

## Implemented in recovered code

- Godot: 52-card deck, unique cards, 19 coins, local shooting controls, position/angle/power, dotted aiming, pocket handling, respotting, player rotation, 2–8 seats, CPU opponents, themes, sound effects, pause and handoff.
- Rules: rank matching across hands, neutral/striker penalties and provisional simultaneous-finish rule. Seven cards per seat for 2–7 players and five for 8. Confirm gameplay assumptions with the owner.
- Local economy: welcome/daily coins, simulated packages, access fees, free practice, wallet history.
- Django: JWT registration/login/refresh, profiles, avatars and photo handling, friendship/blocking/messages, public and private rooms, invitation codes, presence, authoritative settled-state board updates, ready state, turn and revision validation, matchmaking, rankings.
- Online demo economy: wallet buckets, demo shop and gifts. Real purchases are not configured.
- Voice: browser-only WebRTC pilot and signaling; not native production voice.
- Added this increment: authenticated, read-only personal match history with resume and account-switch display clearing.

## Validation

- Fresh SQLite migration/check passed; 57 recovered Django tests passed before the increment, 63 after (including six history tests).
- Godot headless import and scene smoke completed; six recovered test scripts passed 107 assertions and the new match-history test script passed four assertions.
- No evidence of physical iOS/Android or multi-device tests in this environment.
- No live production deployment, store approvals, purchases, or public release.
- Godot editor import reported engine snapshot-directory and null-image warnings/errors during headless startup, but scripts and scene smoke returned success. Visual asset rendering still needs device review.

## Continuation increment (December 29, 2026)

Implemented and locally tested:
- Server-owned turn clock and timeout, revisions, idempotent shot retries, bounded
  shot replays, authenticated WebSocket revision hints, automatic resynchronization,
  and consensual rematches with history preserved.
- Per-capacity matchmaking database gate, blocked/inactive player checks,
  retryable database errors, no-store API responses, short-lived WebSocket
  authentication, production settings requiring PostgreSQL/Redis/strong secret
  and explicit hosts, HTTPS-only remote client transport.
- Private player reports and password-confirmed/cancellable deletion requests.
  Actual account erasure is not implemented.
- Starter menu, tutorial and basic-control translations in English, Nepali,
  Hindi, Spanish, Simplified Chinese and Arabic. Secondary screens and server
  errors remain incompletely translated; typography/RTL and accessibility need
  real-device inspection.
- Migration 0008 adds matchmaking gates, reports and deletion requests.
  Existing application data is not deliberately modified by the migration.

Verification on disposable cloud development data:
- 77 Django tests passed; no pending model migrations detected.
- 9 Godot headless test scripts passed 145 checks; scene smoke passed.
  Headless import exited successfully but emitted snapshot-directory and
  null-image engine messages; visual assets require real-device review.
- 15 live loopback ASGI checks passed, with separate synthetic accounts and
  a temporary SQLite database: registration, login/refresh, invitations,
  ready/shot/retry, WebSocket, reconnect, private hands/history, reporting,
  deletion request/cancellation and wallet preservation.
- Production configuration check with fixture settings had two HSTS warnings
  (subdomain coverage and preload intentionally deferred); no live PostgreSQL,
  Redis, TLS endpoint, platform export, or real-device test was performed.

## Remaining priorities

1. Compare the recovered branch and regenerated migrations (including 0008)
   against the actual Mac project before merging or migrating real data.
   Preserve newer local changes, accounts and user records.
2. Confirm the provisional rules, including neutral coin mapping, simultaneous
   finishes, 90-second timeout without penalty for new matches, timeout
   processing by active clients, and free private rematch with rotated starter.
   Test real 2–8 client synchronization, physics, restart, latency and network
   interruption. Consider a background timeout worker and monitor performance.
3. Test PostgreSQL concurrency, Redis multi-worker operation, production
   HTTPS/WSS, token/session lifecycle, observability, backups and restore,
   abuse/load handling. Establish moderation operations and actual account
   deletion/anonymization with session revocation; review privacy/terms.
4. Complete localization, accessibility, responsive visual polish, and native
   voice if required (browser pilot only). No real purchases, cash-out or
   wagering. Store purchases require sandbox products and receipt verification.
5. Build and verify iOS, Android, web, macOS, Windows and Linux exports; configure
   signing, store assets, identifiers and store review before distribution.

Keep this branch separate from the owner's current local work until the merge
comparison is complete. See [online reliability](ONLINE_RELIABILITY.md),
[account safety](ACCOUNT_SAFETY.md) and [release checklist](DEPLOYMENT_AND_PLATFORM_CHECKLIST.md).
