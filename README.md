# CarromCard

Original carrom-and-card game. **Recovered V0.14.2 development baseline with personal match history, online reliability, account safety and starter localization increments.** Godot 4.x (GDScript) client and Django REST/Channels backend.

This branch was reconstructed from the 26 saved setup/upgrade scripts dated December 2, 2026. It is not a byte-for-byte copy of the owner's current Mac project. Do not replace that project or run these regenerated migrations against an existing database until the source, migration history and data have been compared and backed up.

## Play locally

Open `project.godot` in Godot 4, import assets, then run the Home scene (F5).
Practice mode is free. Local play supports 2–8 seats and CPU players. Position the striker, choose an aim and power, then shoot. See [coupon rules](docs/COUPON_RULES_V0142.md); the simultaneous-finish interpretation and coin 19 mapping remain provisional.

## Start a fresh development backend (macOS / Linux)

Use a fresh clone and disposable data only:

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export CARROM_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(64))')"
python manage.py migrate
python manage.py check
CARROM_DEMO_PURCHASES=1 python manage.py test game
python manage.py runserver 127.0.0.1:8000
```

The secret environment variable is development-only and should be managed persistently for a real deployment. Never commit secrets, account data, SQLite files, or media uploaded by users. Run the Godot online panel on the same machine and use distinct test accounts. Set the Godot project setting `carrom/network/api_base` to the verified HTTPS API URL for staging; the localhost default does not work unchanged on a separate phone. Demo coin purchases are disabled unless explicitly enabled for testing with `CARROM_DEMO_PURCHASES=1`; no real payment, cash-out, wagering, or rewards of real value are implemented.

## Verify the recovered source

From the repository root:

```sh
godot --headless --editor --import --quit
for test in tests/test_*.gd; do
  godot --headless --path . --script "res://$test" || exit 1
done
```

Use a temporary Godot user-data directory for destructive tests. The recovery was tested in separate cloud data, not on the owner's Mac or production accounts.

For the optional live loopback smoke test (fresh temporary database and disposable accounts), install `backend/requirements-qa.txt` and run from the repository root:

```sh
backend/.venv/bin/python backend/scripts/live_smoke.py --python backend/.venv/bin/python
```

## Development status

- [Audit and remaining launch work](docs/DEVELOPMENT_STATUS.md)
- [Online reliability and rematches](docs/ONLINE_RELIABILITY.md)
- [Account safety and reporting](docs/ACCOUNT_SAFETY.md)
- [Deployment and release checklist](docs/DEPLOYMENT_AND_PLATFORM_CHECKLIST.md)
- [Personal match history and resume](docs/MATCH_HISTORY.md)
- [Current rules](docs/COUPON_RULES_V0142.md)
- [Advanced multiplayer](docs/ADVANCED_MATCH.md)
- [Private rooms](docs/PRIVATE_ROOMS.md)
- [Wallet buckets](docs/WALLET_BUCKETS.md)
- [Gift demo](docs/GIFTS.md)

Older version-specific documents are preserved as historical notes; their rules and limitations may have changed in later upgrades.
