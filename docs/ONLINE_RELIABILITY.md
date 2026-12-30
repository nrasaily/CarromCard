# Online reliability increment

The Django server is the source of truth for settled board state, turn order,
hands, results and wallet changes. New matches start their 90-second server
turn clock only when all members are ready. A connected client or a reconnecting
client requests timeout processing. The server checks its own clock and current
revision; a timeout skips a turn without a coin or card penalty. Legacy boards
without a clock continue unchanged. A scheduled server timeout worker is not
included.

Each shot has a UUID request identifier and expected revision. Retrying the same
request and payload returns the existing result/current authorized state rather
than performing another shot. A conflicting payload, stale revision or wrong
turn is rejected. Database lock/unavailability errors can return 503, after
which the client must synchronize before shooting again.

The server supplies bounded sampled animation frames (up to 36), then the client
settles to canonical positions. These are replay frames, not real-time streaming
or proof of visually identical motion on all devices. WebSocket messages carry
only a room/revision hint; authorized polling retrieves private state separately.
Disconnected clients retry with backoff and cannot shoot until synchronized.
After restarting the application, sign in and select the match from history.
The client does not persist online login tokens across an app restart.

After a finished match, every eligible participant must vote yes to create a
fresh private rematch with newly dealt cards, readiness reset and a rotated
starting player. The previous match remains in history and rankings; there is no
additional entry charge. A no vote, inactive account or blocked relationship
prevents the rematch.

Test server timing, simultaneous requests, physics replay, background/resume,
network interruption, WebSocket renewal and 2–8 real clients on staging. For
production concurrency, validate PostgreSQL row locks and Redis across separate
ASGI workers. Local SQLite tests are not proof of multi-worker correctness.
