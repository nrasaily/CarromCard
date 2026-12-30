extends Control
const Wallet = preload("res://scripts/core/wallet.gd")
const GameScene = preload("res://scenes/main.tscn")
const ROOMS = {"Practice":0,"Beginner":100,"Bronze":250,"Silver":500,"Gold":1000,"Platinum":5000,"Diamond":10000,"Royal":25000}
const PRICES = ["$0.99","$2.99","$4.99","$9.99","$19.99","$49.99"]
var wallet = Wallet.new()
var wallet_ok: bool = false
var content: VBoxContainer
var balance_label: Label
var notice: Label
var selected_room: String = "Practice"
var game: Node
var menu: Control
var overlay: CanvasLayer
var preferences = ConfigFile.new()
const LocaleMenu = preload("res://scripts/ui/localization.gd")
var language: String = "en"
var first_name: String = "Player 1"
var second_name: String = "Player 2"
var sound_enabled: bool = true
var board_style: int = 0
var seats: int = 2
var bots: int = 0
var level: int = 1
const MatchSetup = preload("res://scripts/core/match_setup.gd")
var match_history: Array = []
const SocialModel = preload("res://scripts/core/social_session.gd")
const SocialPanel = preload("res://scripts/ui/social_panel.gd")
var social = SocialModel.new()
var social_layer: CanvasLayer
var social_count: int = 0
func open_social() -> void:
    if is_instance_valid(social_layer):
        return
    var was_paused = get_tree().paused
    get_tree().paused = true
    social_layer = CanvasLayer.new()
    social_layer.layer = 30
    social_layer.process_mode = Node.PROCESS_MODE_ALWAYS
    add_child(social_layer)
    var panel = SocialPanel.new()
    panel.model = social
    var count: int = seats - bots
    if is_instance_valid(game):
        count = game.seat_count - game.bot_count
    for i in range(count):
        panel.names.append(first_name if i == 0 else second_name if i == 1 else "Player %d" % (i+1))
    count = maxi(2, count)
    if social_count != count:
        social = SocialModel.new()
        panel.model = social
        social_count = count
    if panel.names.size() < 2:
        panel.names.append("Demo friend")
    panel.closed.connect(func():
        social_layer.queue_free()
        social_layer = null
        get_tree().paused = was_paused
    )
    social_layer.add_child(panel)

func load_history() -> void:
    var cfg = ConfigFile.new()
    if cfg.load("user://match_history_v04.cfg") == OK:
        var entries = cfg.get_value("matches","entries",[])
        if entries is Array:
            match_history = entries
func record_match(winner: String, count: int, shots: int) -> void:
    match_history.push_front({"winner":winner,"players":count,"shots":shots,"date":Time.get_date_string_from_system()})
    if match_history.size() > 100:
        match_history.resize(100)
    var cfg = ConfigFile.new()
    cfg.set_value("matches","entries",match_history)
    if cfg.save("user://match_history_v04.cfg") != OK:
        push_warning("Could not save match history")
func show_matches() -> void:
    shell("MATCH HISTORY")
    content.add_child(make_label("Completed matches: %d" % match_history.size()))
    for entry in match_history:
        content.add_child(make_label("%s • %s won • %d players • %d shots" % [entry.date,entry.winner,entry.players,entry.shots],20))
    button("BACK",show_home)
func show_setup() -> void:
    shell("MATCH SETUP")
    var count = SpinBox.new()
    count.min_value = 2
    count.max_value = 8
    count.value = seats
    count.custom_minimum_size.y = 56
    content.add_child(make_label("Total players"))
    content.add_child(count)
    var cpu = SpinBox.new()
    cpu.min_value = 0
    cpu.max_value = seats-1
    cpu.value = bots
    cpu.custom_minimum_size.y = 56
    content.add_child(make_label("Computer opponents"))
    content.add_child(cpu)
    var deal = make_label("")
    content.add_child(deal)
    deal.text = "%d cards per player" % MatchSetup.cards_per_player(seats)
    count.value_changed.connect(func(v):
        cpu.max_value = v-1
        deal.text = "%d cards per player" % MatchSetup.cards_per_player(int(v)))
    var skill = OptionButton.new()
    for item in ["Easy","Medium","Hard"]:
        skill.add_item(item)
    skill.select(level)
    skill.custom_minimum_size.y = 56
    content.add_child(make_label("Computer difficulty"))
    content.add_child(skill)
    button("SAVE MATCH SETUP",func():
        seats = int(count.value)
        bots = int(cpu.value)
        level = skill.selected
        show_home())
    button("BACK",show_home)

func load_preferences() -> void:
    if preferences.load("user://presentation_v1.cfg") == OK:
        first_name = str(preferences.get_value("players", "first", "Player 1"))
        second_name = str(preferences.get_value("players", "second", "Player 2"))
        sound_enabled = bool(preferences.get_value("settings", "sound", true))
        board_style = clampi(int(preferences.get_value("settings", "board", 0)), 0, 2)
        language = str(preferences.get_value("settings","language","en"))
        if not language in LocaleMenu.LOCALES:
            language = "en"
    LocaleMenu.apply(language)
func save_preferences() -> void:
    preferences.set_value("players", "first", first_name)
    preferences.set_value("players", "second", second_name)
    preferences.set_value("settings", "sound", sound_enabled)
    preferences.set_value("settings", "board", board_style)
    preferences.set_value("settings", "language", language)
    if preferences.save("user://presentation_v1.cfg") != OK:
        notice.text = "Could not save settings."
func show_settings() -> void:
    shell("PLAYERS & SETTINGS")
    var first = LineEdit.new()
    first.text = first_name
    first.max_length = 20
    first.custom_minimum_size.y = 54
    content.add_child(make_label("Player 1 name"))
    content.add_child(first)
    var second = LineEdit.new()
    second.text = second_name
    second.max_length = 20
    second.custom_minimum_size.y = 54
    content.add_child(make_label("Player 2 name"))
    content.add_child(second)
    var toggle = CheckButton.new()
    toggle.text = "Sound effects"
    toggle.button_pressed = sound_enabled
    content.add_child(toggle)
    var styles = OptionButton.new()
    for name_value in ["Classic teak", "Dark walnut", "Ocean blue"]:
        styles.add_item(name_value)
    styles.select(board_style)
    styles.custom_minimum_size.y = 54
    content.add_child(make_label("Free board themes"))
    content.add_child(styles)
    button("SAVE SETTINGS", func():
        first_name = first.text.strip_edges() if not first.text.strip_edges().is_empty() else "Player 1"
        second_name = second.text.strip_edges() if not second.text.strip_edges().is_empty() else "Player 2"
        sound_enabled = toggle.button_pressed
        board_style = styles.selected
        save_preferences()
        show_home()
    )
    button("BACK", show_home)

func _ready() -> void:
    set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    load_preferences()
    load_history()
    wallet_ok = wallet.load_wallet()
    show_home()
func make_label(value: String, size_value: int = 24) -> Label:
    var label = Label.new()
    label.text = tr(value)
    label.add_theme_font_size_override("font_size", size_value)
    label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    return label
func button(value: String, callback: Callable) -> Button:
    var b = Button.new()
    b.text = tr(value)
    b.custom_minimum_size.y = 66
    b.add_theme_font_size_override("font_size", 22)
    var primary = value.begins_with("PLAY FREE")
    for state in ["normal", "hover", "pressed", "disabled", "focus"]:
        var style = StyleBoxFlat.new()
        style.bg_color = Color("e9c47b") if primary else Color("1e344b")
        if state == "hover":
            style.bg_color = style.bg_color.lightened(0.14)
        elif state == "pressed":
            style.bg_color = style.bg_color.darkened(0.14)
        elif state == "disabled":
            style.bg_color = Color("26313e")
        elif state == "focus":
            style.bg_color = Color(0,0,0,0)
        style.border_color = Color("e9c47b") if primary or state == "focus" else Color("405970")
        style.set_border_width_all(2 if state == "focus" else 1)
        style.set_corner_radius_all(12)
        b.add_theme_stylebox_override(state, style)
    if primary:
        for state in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
            b.add_theme_color_override(state, Color("132238"))
    b.pressed.connect(callback)
    content.add_child(b)
    return b
func shell(title: String) -> void:
    if is_instance_valid(menu):
        remove_child(menu)
        menu.queue_free()
    menu = Control.new()
    add_child(menu)
    menu.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    var bg = ColorRect.new()
    bg.color = Color("0c1726")
    menu.add_child(bg)
    bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    var scroll = ScrollContainer.new()
    menu.add_child(scroll)
    scroll.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    scroll.offset_left = 36
    scroll.offset_right = -36
    scroll.offset_top = 28
    scroll.offset_bottom = -40
    scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
    content = VBoxContainer.new()
    content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    content.add_theme_constant_override("separation", 12)
    scroll.add_child(content)
    var heading = make_label(title, 42)
    heading.modulate = Color("f4ce82")
    content.add_child(heading)
    balance_label = make_label("", 30)
    balance_label.modulate = Color("f4ce82")
    content.add_child(balance_label)
    notice = make_label("", 20)
    content.add_child(notice)
    refresh_wallet()
func refresh_wallet() -> void:
    balance_label.text = tr("COIN WALLET  •  %d") % wallet.balance if wallet_ok else tr("Wallet unavailable")
    notice.text = wallet.error if not wallet.error.is_empty() else tr("Local demo • no real payments or cash value")
func section_title(value: String) -> void:
    var label = make_label(value, 18)
    label.modulate = Color("a8c1d8")
    content.add_child(label)
func show_home() -> void:
    shell("CARROM CARD")
    content.add_child(make_label("THE BOARD IS YOURS", 32))
    content.add_child(make_label(tr("Skill, strategy and cards • %d players • %d bots") % [seats,bots], 20))
    button("PLAY FREE — PRACTICE", func(): start_game("Practice"))
    button("SELECT GAME ROOM", show_rooms)
    section_title("PLAY & CONNECT")
    button("ONLINE ACCOUNT & LOBBY", open_online)
    button("MATCH SETUP — 2–8 PLAYERS", show_setup)
    button("CHAT & CALL DEMO", open_social)
    section_title("WALLET & REWARDS")
    button("DAILY REWARD  +500", claim_reward).disabled = not wallet_ok
    button("COIN STORE", show_store)
    button("TRANSACTION HISTORY", show_history)
    section_title("YOUR GAME")
    button("MATCH HISTORY",show_matches)
    button("PLAYERS & SETTINGS", show_settings)
    button("HOW TO PLAY", show_help)
    button("LANGUAGE",show_language)
    content.add_child(make_label("Practice and rooms use virtual coins only.",18))
func claim_reward() -> void:
    if wallet_ok:
        wallet.claim_daily(Time.get_date_string_from_system())
        refresh_wallet()
        if wallet.error.is_empty():
            notice.text = "500 daily coins added!"
func show_rooms() -> void:
    shell("GAME ROOMS")
    content.add_child(make_label("All rooms use your selected local match setup. Fees are simulated access charges.", 20))
    for room in ROOMS:
        add_room(str(room), int(ROOMS[room]))
    button("BACK", show_home)
func add_room(room: String, cost: int) -> void:
    button(room + (" — FREE" if cost == 0 else " — %d coins" % cost), func(): confirm_room(room)).disabled = cost > 0 and (not wallet_ok or wallet.balance < cost)
func confirm_room(room: String) -> void:
    selected_room = room
    shell(room.to_upper())
    content.add_child(make_label("Enter for %d coins? Access fee is charged once per session. Restarting a match in this session is free." % int(ROOMS[room]), 24))
    button("ENTER ROOM", func(): start_game(room))
    button("CANCEL", show_rooms)
func show_store() -> void:
    shell("COIN STORE")
    content.add_child(make_label("TEST STORE — these packages add demo coins only. No payment is requested.", 22))
    for i in range(Wallet.PACKAGES.size()):
        add_package(i)
    button("BACK", show_home)
func add_package(i: int) -> void:
    button("%d coins • %s (demo)" % [Wallet.PACKAGES[i], PRICES[i]], func(): confirm_package(i)).disabled = not wallet_ok
func confirm_package(i: int) -> void:
    shell("TEST PURCHASE")
    content.add_child(make_label("Add %d simulated coins? No real money is charged." % Wallet.PACKAGES[i], 26))
    button("ADD DEMO COINS", func():
        wallet.buy_demo(i)
        show_store()
    )
    button("CANCEL", show_store)
func show_history() -> void:
    shell("WALLET HISTORY")
    for item in wallet.history:
        var entry: String = "%+d  •  %s\n%s" % [int(item.get("amount",0)),str(item.get("reason","")),str(item.get("date",""))]
        content.add_child(make_label(entry, 20))
    button("BACK", show_home)
func show_language() -> void:
    shell("LANGUAGE")
    # Native language names are shown regardless of current translation.
    for i in range(LocaleMenu.LOCALES.size()):
        var choice = button(LocaleMenu.LANGUAGES[i],select_language.bind(LocaleMenu.LOCALES[i]))
        choice.disabled = LocaleMenu.LOCALES[i]==language
    button("BACK",show_home)
func select_language(new_language: String) -> void:
    if not new_language in LocaleMenu.LOCALES: return
    language = new_language
    LocaleMenu.apply(language)
    save_preferences()
    show_home()
func show_help() -> void:
    shell("HOW TO PLAY")
    for step in [
        ["1. Deal cards","For 2–7 players, deal seven cards each. Eight players receive five each."],
        ["2. Aim and shoot","Move the striker along the baseline. Adjust angle and power, then shoot."],
        ["3. Match ranks","Coins 1–13 match A–K; coin 19 matches Q. Pocketing a rank removes every matching card from all hands."],
        ["4. Fouls and winning","Neutral coins 14–18 and a pocketed striker cause a penalty card when available. The first empty hand wins; if several hands empty together, the shooter wins (provisional rule)."]
    ]:
        content.add_child(make_label(step[0],26))
        content.add_child(make_label(step[1],21))
    button("PLAY FREE — PRACTICE",func(): start_game("Practice"))
    button("BACK",show_home)
func start_game(room: String) -> void:
    var cost: int = int(ROOMS.get(room,0))
    if cost > 0 and (not wallet_ok or not wallet.enter_room(cost,room)):
        refresh_wallet()
        return
    social = SocialModel.new()
    menu.hide()
    game = GameScene.instantiate()
    game.player_names.assign([first_name, second_name])
    game.seat_count = seats
    game.bot_count = bots
    game.difficulty = level
    game.record_matches = true
    game.match_completed.connect(record_match)
    game.sound_enabled = sound_enabled
    game.board_style = board_style
    add_child(game)
    overlay = CanvasLayer.new()
    overlay.layer = 10
    add_child(overlay)
    var back = Button.new()
    back.text = tr("HOME")
    back.position = Vector2(650, 12)
    back.size = Vector2(105, 42)
    overlay.add_child(back)
    back.pressed.connect(leave_game)
    var chat = Button.new()
    chat.text = tr("CHAT")
    chat.position = Vector2(535,12)
    chat.size = Vector2(105,42)
    chat.process_mode = Node.PROCESS_MODE_ALWAYS
    overlay.add_child(chat)
    chat.pressed.connect(open_social)
func leave_game() -> void:
    get_tree().paused = false
    if is_instance_valid(game):
        remove_child(game)
        game.queue_free()
    if is_instance_valid(overlay):
        remove_child(overlay)
        overlay.queue_free()
    show_home()

var online_panel: Control
func open_online() -> void:
    if is_instance_valid(online_panel):
        return
    menu.hide()
    online_panel = preload("res://scripts/ui/online_panel.gd").new()
    add_child(online_panel)
    online_panel.closed.connect(func():
        online_panel.queue_free()
        online_panel = null
        show_home())
