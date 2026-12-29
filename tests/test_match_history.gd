extends SceneTree
const OnlinePanel = preload("res://scripts/ui/online_panel.gd")
var failures: int = 0
func check(value: bool, title: String) -> void:
    print("PASS: " if value else "FAIL: ", title)
    if not value:
        failures += 1
func _initialize() -> void:
    call_deferred("run")
func run() -> void:
    var panel = OnlinePanel.new()
    root.add_child(panel)
    await process_frame
    panel.render_match_history([])
    check(panel.history_rows.get_child_count() == 1 and "No initialized" in panel.history_rows.get_child(0).text, "Empty history state")
    panel.render_match_history([
        {"room_id": 42,"room_name":"Practice room","player_count":2,"outcome":"in_progress","room_created_at":"2026-12-29T10:00:00Z","can_resume":true},
        {"room_id": 41,"room_name":"Finished room","player_count":2,"outcome":"won","room_created_at":"2026-12-28T10:00:00Z","can_resume":false}
    ])
    check(panel.history_rows.get_child_count() == 3, "Two history results; only active room has a resume action")
    check("RESUME ROOM #42" == panel.history_rows.get_child(1).text, "Resume control targets correct room")
    panel.logout_player()
    check(panel.history_rows.get_child_count() == 0 and panel.active_room == 0 and panel.online_board.state.is_empty(), "Account logout clears private match display")
    panel.queue_free()
    await process_frame
    quit(1 if failures else 0)
