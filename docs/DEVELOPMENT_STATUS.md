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

## Remaining priorities

1. Compare the reconstructed branch against the actual Mac project. Preserve any later files, app data, database and migration history. Verify rules and complete local visual/physics testing.
2. Online match completeness: live 2–8 device tests, consistent shot animation/simulation, robust reconnection, stall/timeout recovery, rematch scheduling, results and rankings integrity.
3. Security/reliability: production HTTPS/WSS configuration, PostgreSQL concurrency/migration validation, Redis channels/presence, anti-cheat/load tests, rate limits, account lifecycle, privacy, moderation/reporting, backups and observability.
4. Product polish: responsive mobile controls, accessibility, tutorial, translations, performance, native voice if desired.
5. Platform readiness: test exported iOS, Android, web, macOS, Windows and Linux builds; configure signing, identifiers, store assets and privacy/terms.
6. Payments only after sandbox store validation, server-side receipt verification and compliance. Existing coins/gifts are virtual demo functionality, not a real-money game.

Keep this branch separate from the owner's current local work until the merge comparison is complete.
