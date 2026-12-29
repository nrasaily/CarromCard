# V0.10 voice pilot
Open http://127.0.0.1:8000/api/voice/demo/ in two browser profiles. Login as accepted friends. Request using the other account ID. Accept and allow microphones. Use headphones.
Local development only: no TURN, no native Godot microphone, no group calls, no background alerts. Calls expire after three minutes from last signaling update; closing a tab stops local capture but peer state may persist until expiry. JWT stays in memory. Production requires HTTPS, shared signaling storage, TURN and platform permissions.
