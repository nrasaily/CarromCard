extends SceneTree
const Wallet = preload("res://scripts/core/wallet.gd")
var failures: int = 0
func check(ok: bool, name_value: String) -> void:
    print("PASS: " if ok else "FAIL: ", name_value)
    if not ok:
        failures += 1
func _initialize() -> void:
    var path: String = "user://wallet_test_%d.cfg" % Time.get_ticks_usec()
    var w = Wallet.new(path)
    check(w.load_wallet() and w.balance == 5000, "Welcome coins")
    var again = Wallet.new(path)
    check(again.load_wallet() and again.balance == 5000, "Welcome only once")
    check(again.claim_daily("2026-12-01") and again.balance == 5500, "Daily reward")
    check(not again.claim_daily("2026-12-01") and again.balance == 5500, "Duplicate daily blocked")
    check(not again.claim_daily("2026-11-30"), "Earlier date blocked")
    check(again.buy_demo(0) and again.balance == 7500, "Demo package")
    check(not again.buy_demo(-1), "Invalid package blocked")
    check(again.enter_room(100,"Beginner") and again.balance == 7400, "Room access deduction")
    check(not again.enter_room(25000,"Royal") and again.balance == 7400, "Insufficient funds blocked")
    check(again.enter_room(0,"Practice") and again.balance == 7400, "Free practice")
    var saved = Wallet.new(path)
    check(saved.load_wallet() and saved.balance == 7400 and saved.history.size() == 4, "Persistence and history")
    DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
    quit(1 if failures else 0)
