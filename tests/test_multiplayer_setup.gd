extends SceneTree
const Game = preload("res://scripts/core/game_manager.gd")
const Setup = preload("res://scripts/core/match_setup.gd")
var failures: int = 0
func check(ok: bool, title: String) -> void:
    print("PASS: " if ok else "FAIL: ",title)
    if not ok:
        failures += 1
func _initialize() -> void:
    call_deferred("run")
func run() -> void:
    for count in range(2,9):
        var game = Game.new()
        game.seat_count = count
        root.add_child(game)
        check(game.players.size()==count,"Player count %d" % count)
        check(game.deck.cards.size()==52-count*Setup.cards_per_player(count),"Deck reserve %d" % count)
        game.begin_turn()
        for i in range(count):
            check(game.active==i,"Turn %d of %d" % [i+1,count])
            game.finish_shot()
        check(game.active==0,"Turn wraps %d" % count)
        game.free()
    var cpu = Game.new()
    cpu.bot_count = 1
    root.add_child(cpu)
    cpu.begin_turn()
    cpu.finish_shot()
    check(cpu.is_bot(),"Computer turn")
    cpu._process(1.0)
    cpu._process(1.0)
    check(cpu.phase==Game.Phase.MOVING,"Computer shoots")
    cpu.free()
    quit(1 if failures else 0)
