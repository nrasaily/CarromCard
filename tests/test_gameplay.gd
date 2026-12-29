extends SceneTree
const Game = preload("res://scripts/core/game_manager.gd")
var failures: int = 0
func check(ok: bool, title: String) -> void:
    print("PASS: " if ok else "FAIL: ", title)
    if not ok:
        failures += 1
func _initialize() -> void:
    call_deferred("run_tests")
func run_tests() -> void:
    var game = Game.new()
    root.add_child(game)
    await process_frame
    check(game.coins.size() == 19, "19 coins")
    var numbers = {}
    for coin in game.coins:
        numbers[coin.number] = true
    check(numbers.size() == 19, "Unique numbered coins")
    check(game.active == 0 and game.phase == Game.Phase.HANDOFF, "Player 1 starts with private hand")
    game.hud.ready_button.pressed.emit()
    check(game.phase == Game.Phase.READY, "Ready button enables controller")
    var x: float = game.striker.position.x
    game.hud.left_button.pressed.emit()
    check(is_equal_approx(game.striker.position.x, x - 10.0), "Left button moves striker")
    game.hud.right_button.pressed.emit()
    check(is_equal_approx(game.striker.position.x, x), "Right button moves striker")
    game.hud.slider.value = 500.0
    check(is_equal_approx(game.striker.position.x, 500.0), "Position slider")
    game.hud.angle_slider.value = 30.0
    check(is_equal_approx(game.aim_angle, 30.0) and game.aim_direction().x > 0.0, "Angle updates aim direction")
    game.hud.power_slider.value = 80.0
    check(is_equal_approx(game.aim_power, 80.0), "Power slider")
    game.hud.power_slider.value = 5.0
    game.hud.shoot_button.pressed.emit()
    check(game.phase == Game.Phase.MOVING, "Shoot works at minimum power")
    check(game.hud.shoot_button.disabled, "Shoot disabled during motion")
    await physics_frame
    await physics_frame
    # Controlled pocket fixture: move a real coin to a pocket while a shot is active.
    var coin = game.coins[1]
    var n: int = coin.number
    game.players[0].hand.clear()
    game.players[0].hand.append({"rank": n, "suit": "♥"})
    game.players[0].hand.append({"rank": 13, "suit": "♠"})
    coin.place_at(game.board.POCKETS[0], true)
    game._physics_process(0.0)
    check(coin.collected and game.captured.has(coin), "Numbered coin pocket detection")
    game.finish_shot()
    check(not coin.collected, "Pocketed coin respotted")
    check(game.players[0].hand.size() == 1, "Pocketed matching rank removes card")
    check(game.active == 1 and game.phase == Game.Phase.HANDOFF, "Switch to Player 2")
    check(game.hud.hand.text.begins_with("Cards hidden"), "Cards hidden during handoff")
    game.hud.ready_button.pressed.emit()
    check(is_equal_approx(game.striker.position.y, 200.0), "Player 2 baseline")
    game.hud.angle_slider.value = 0.0
    check(game.aim_direction().y > 0.0, "Player 2 shoots toward board")
    game.reset_match()
    check(game.active == 0 and game.coins.size() == 19, "Restart resets match")
    print("Gameplay test failures: ", failures)
    quit(1 if failures else 0)
