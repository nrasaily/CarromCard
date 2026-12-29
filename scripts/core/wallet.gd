extends RefCounted
const WELCOME: int = 5000
const DAILY: int = 500
const PACKAGES: Array[int] = [2000, 6000, 12000, 28000, 65000, 200000]
var balance: int = 0
var last_daily: String = ""
var history: Array = []
var save_path: String
var error: String = ""
func _init(path: String = "user://wallet_v1.cfg") -> void:
    save_path = path
func load_wallet() -> bool:
    var cfg = ConfigFile.new()
    var result = cfg.load(save_path)
    if result == ERR_FILE_NOT_FOUND:
        return transact(WELCOME, "Welcome bonus")
    if result != OK:
        error = "Wallet could not be loaded. No new bonus issued."
        return false
    balance = int(cfg.get_value("wallet", "balance", -1))
    last_daily = str(cfg.get_value("wallet", "last_daily", ""))
    var saved_history = cfg.get_value("wallet", "history", [])
    if balance < 0 or not saved_history is Array:
        error = "Invalid wallet data."
        return false
    history = saved_history
    return true
func transact(delta: int, reason: String, daily_date: String = "") -> bool:
    error = ""
    if balance + delta < 0:
        error = "Not enough coins. Practice is always free."
        return false
    var next_history: Array = history.duplicate(true)
    next_history.push_front({"amount":delta,"reason":reason,"date":Time.get_datetime_string_from_system()})
    var next_daily: String = last_daily if daily_date.is_empty() else daily_date
    var cfg = ConfigFile.new()
    cfg.set_value("wallet", "balance", balance + delta)
    cfg.set_value("wallet", "last_daily", next_daily)
    cfg.set_value("wallet", "history", next_history)
    var temp: String = save_path + ".tmp"
    if cfg.save(temp) != OK:
        error = "Could not save wallet."
        return false
    if DirAccess.rename_absolute(ProjectSettings.globalize_path(temp), ProjectSettings.globalize_path(save_path)) != OK:
        error = "Could not replace wallet file."
        return false
    balance += delta
    last_daily = next_daily
    history = next_history
    return true
func claim_daily(today: String) -> bool:
    if not last_daily.is_empty() and today <= last_daily:
        error = "Daily reward already claimed."
        return false
    return transact(DAILY, "Daily reward", today)
func buy_demo(index: int) -> bool:
    if index < 0 or index >= PACKAGES.size():
        error = "Unknown package."
        return false
    return transact(PACKAGES[index], "DEMO purchase - no real money")
func enter_room(cost: int, room: String) -> bool:
    if cost < 0:
        error = "Invalid room price."
        return false
    if cost == 0:
        return true
    return transact(-cost, "Room access: " + room)
