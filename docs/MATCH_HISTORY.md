# Personal online match history (development increment)

Signed-in players can refresh their latest 25 initialized online rooms in the Online panel.
The endpoint `GET /api/profiles/me/match-history/` is read-only and checks both
current room membership and participation recorded in the board state.
It returns a room ID, room name, room creation date, player count, relative outcome
(waiting, in progress, won or lost), and resume availability. It never returns the
card hands, deck, private invite codes or other players' profiles.
The Resume button opens the existing authorized board endpoint; it does not
create a new match or charge coins. Completed boards remain intact.
History is cleared on logout and before login. The timestamp is room creation,
not match completion. No new database field is required.

Test account switching, resume after app restart, private rooms, and live two-device
play before release. The feature uses the existing development server and does not
add automatic persistent login or production network configuration.
