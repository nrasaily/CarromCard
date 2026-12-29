extends Control
signal closed
const Client = preload("res://scripts/network/api_client.gd")
var api = Client.new()
var body: VBoxContainer
var status: Label
var output: RichTextLabel
var username: LineEdit
var password: LineEdit
var display_name: LineEdit
var target: LineEdit
var message: LineEdit
var room_name: LineEdit
var capacity: SpinBox
var account: Label
var actions: Array[Button] = []
func _ready() -> void:
    set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    var bg = ColorRect.new()
    bg.color = Color("101c29")
    add_child(bg)
    bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    var scroll = ScrollContainer.new()
    add_child(scroll)
    scroll.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    scroll.offset_left = 30
    scroll.offset_right = -30
    scroll.offset_top = 20
    scroll.offset_bottom = -20
    scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
    body = VBoxContainer.new()
    body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    body.add_theme_constant_override("separation",10)
    scroll.add_child(body)
    label("CARROM CARD • ONLINE",38)
    label("Local development server. Online accounts and guest coins are separate.",20)
    status = label("Not connected",22)
    account = label("Guest — no online session",24)
    action("BACK TO HOME / CONTINUE AS GUEST",func(): closed.emit())
    action("CHECK SERVER",func(): await perform("health/",HTTPClient.METHOD_GET,{},false))
    label("PLAYER ACCOUNT",28)
    username = field("Username",150)
    display_name = field("Display name (registration)",40)
    password = field("Password",128)
    password.secret = true
    label("AVATAR PREFERENCES (optional)",22)
    avatar_style = OptionButton.new()
    for item in ["Any style", "Male style", "Female style", "Cartoon"]:
        avatar_style.add_item(item)
    body.add_child(avatar_style)
    avatar_age = OptionButton.new()
    for item in ["Any age", "18–29", "30–44", "45–59", "60+"]:
        avatar_age.add_item(item)
    body.add_child(avatar_age)
    avatar_picture = TextureRect.new()
    avatar_picture.custom_minimum_size = Vector2(120,120)
    avatar_picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
    avatar_picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
    body.add_child(avatar_picture)
    avatar_choices = OptionButton.new()
    body.add_child(avatar_choices)
    avatar_choices.item_selected.connect(func(_i): preview_avatar(avatar_choices.get_item_text(avatar_choices.selected)))
    action("LOAD MATCHING AVATARS",load_avatars)
    action("SAVE SELECTED AVATAR",save_avatar)
    action("RANDOM MATCHING AVATAR",random_avatar)
    label("PERSONAL PHOTO (visible to other signed-in players)",20)
    label("JPEG, PNG or WebP • maximum 1 MB • choosing a built-in avatar replaces your photo.",18)
    action("UPLOAD MY PROFILE PHOTO",choose_photo)
    action("REMOVE MY PHOTO / USE AVATAR",remove_photo)
    photo_dialog = FileDialog.new()
    photo_dialog.title = "Choose your profile photo"
    photo_dialog.access = FileDialog.ACCESS_FILESYSTEM
    photo_dialog.file_mode = FileDialog.FILE_MODE_OPEN_FILE
    photo_dialog.filters = PackedStringArray(["*.jpg,*.jpeg ; JPEG images", "*.png ; PNG images", "*.webp ; WebP images"])
    add_child(photo_dialog)
    photo_dialog.file_selected.connect(upload_photo)
    action("REGISTER",register_player)
    action("LOGIN",login_player)
    action("LOGOUT (THIS DEVICE)",logout_player)
    action("MY PROFILE",my_public_profile)
    profile_rows = VBoxContainer.new()
    body.add_child(profile_rows)
    label("MY MATCH HISTORY",28)
    action("REFRESH MY MATCH HISTORY",show_match_history)
    history_rows = VBoxContainer.new()
    body.add_child(history_rows)
    label("SERVER WALLET",28)
    action("BALANCE & TRANSACTION HISTORY",func(): await perform("wallet/"))
    action("CLAIM DAILY REWARD +500",func(): await perform("wallet/daily/",HTTPClient.METHOD_POST))
    label("FRIENDS & PRIVATE MESSAGES",28)
    label("Use the other player's numeric account ID. To accept a request, enter its friendship ID instead. Messaging requires accepted friendship.",20)
    target = field("Player / friendship / room ID",12)
    action("VIEW TARGET PROFILE",target_profile)
    action("LIST FRIEND REQUESTS",func(): await perform("friends/"))
    action("SEND FRIEND REQUEST",func(): await target_action("friends/"))
    action("ACCEPT FRIEND REQUEST ID",accept_friend)
    action("BLOCK PLAYER ID",func(): await target_action("block/"))
    action("UNBLOCK PLAYER ID",func(): await target_action("block/",HTTPClient.METHOD_DELETE))
    message = field("Private message (max 500 characters)",500)
    action("SEND PRIVATE MESSAGE",send_message)
    action("REFRESH MESSAGES",func(): await perform("messages/"))
    label("ONLINE ROOM LOBBY",28)
    label("Fill a 2–8 player room before initializing. All players must ready up.",20)
    room_name = field("Room name",60)
    capacity = SpinBox.new()
    capacity.min_value = 2
    capacity.max_value = 8
    capacity.value = 2
    capacity.custom_minimum_size.y = 52
    body.add_child(capacity)
    action("QUICK MATCH (PUBLIC)",quick_match)
    action("LEADERBOARD WITH AVATARS",show_ranking)
    action("CREATE ROOM",create_room)
    action("LIST ROOMS",func(): await perform("rooms/"))
    action("JOIN ROOM ID",join_room)
    label("PRIVATE ROOMS & FRIEND PRESENCE",28)
    private_code_field = field("Invitation code (case sensitive)",16)
    action("CREATE PRIVATE ROOM",create_private_room)
    action("JOIN WITH INVITATION CODE",join_private_room)
    action("MY ROOMS / RESUME IDs",func(): await perform("rooms/mine/"))
    action("OWNER: ROTATE CODE (TARGET ROOM ID)",rotate_private_code)
    action("LEAVE ROOM (TARGET ROOM ID)",leave_private_room)
    presence_choice = OptionButton.new()
    for item in ["Online","Busy","Playing"]: presence_choice.add_item(item)
    body.add_child(presence_choice)
    action("REFRESH FRIEND PRESENCE",refresh_presence)
    presence_rows = VBoxContainer.new()
    body.add_child(presence_rows)
    label("ONLINE MATCH • 2–8 PLAYERS",28)
    board_room = field("Joined room ID",12)
    action("OWNER: INITIALIZE MATCH",func(): await board_action("",HTTPClient.METHOD_POST))
    action("OPEN / RESUME MATCH",func(): await board_action(""))
    action("READY FOR MATCH",func(): await board_action("ready/",HTTPClient.METHOD_POST))
    board_info = label("Join a room first.",22)
    roster_rows = VBoxContainer.new()
    body.add_child(roster_rows)
    online_board = preload("res://scripts/ui/online_board.gd").new()
    body.add_child(online_board)
    board_slider("Position",90,510,300,func(v): online_board.sx=v; online_board.queue_redraw())
    board_slider("Angle",-85,85,0,func(v): online_board.angle=v; online_board.queue_redraw())
    board_slider("Power",5,100,65,func(v): online_board.power=v; online_board.queue_redraw())
    action("SHOOT ONLINE",online_shoot)
    action("STOP MATCH REFRESH",func(): active_room=0)
    label("LIVE COMMUNICATION",28)
    live_status = label("Live socket disconnected",20)
    search_field = field("Search username",80)
    action("FIND PLAYERS",search_players)
    invite_room = field("Room ID for invitation",12)
    action("SEND GAME INVITATION TO TARGET",func(): await send_signal("invite"))
    action("REQUEST VOICE CALL TO TARGET",func(): await send_signal("call"))
    label("Incoming requests (signaling only)",20)
    incoming = label("No pending request",20)
    action("ACCEPT REQUEST",func(): await answer_signal(true))
    action("DECLINE REQUEST",func(): await answer_signal(false))
    action("CLEAR LIVE EVENTS",func(): events.clear(); unread = 0; event_log.text = "")
    event_log = RichTextLabel.new()
    event_log.custom_minimum_size.y = 220
    body.add_child(event_log)
    label("SERVER RESPONSE",26)
    output = RichTextLabel.new()
    output.bbcode_enabled = false
    output.custom_minimum_size.y = 330
    output.add_theme_font_size_override("normal_font_size",20)
    body.add_child(output)
    action("BACK TO HOME",func(): closed.emit())
func label(value: String, font_size: int) -> Label:
    var l = Label.new()
    l.text = value
    l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    l.add_theme_font_size_override("font_size",font_size)
    body.add_child(l)
    return l
func field(hint: String, limit: int) -> LineEdit:
    var f = LineEdit.new()
    f.placeholder_text = hint
    f.max_length = limit
    f.custom_minimum_size.y = 55
    f.add_theme_font_size_override("font_size",23)
    body.add_child(f)
    return f
func action(value: String, callback: Callable) -> void:
    var b = Button.new()
    b.text = value
    b.custom_minimum_size.y = 55
    b.add_theme_font_size_override("font_size",22)
    b.pressed.connect(callback)
    body.add_child(b)
    actions.append(b)
func lock(value: bool) -> void:
    for b in actions:
        b.disabled = value
func perform(endpoint: String, method: int = HTTPClient.METHOD_GET, data: Dictionary = {}, auth: bool = true, show_result: bool = true) -> Dictionary:
    if auth and api.access.is_empty():
        status.text = "Please log in first."
        return {"code":401,"data":{}}
    lock(true)
    status.text = "Contacting server…"
    var result: Dictionary = await api.request(self,endpoint,method,data,auth)
    lock(false)
    status.text = "Server response: HTTP %d" % int(result.code) if result.code != 0 else "Connection failed — check Django server."
    if show_result:
        output.text = JSON.stringify(without_photos(result.data),"  ")
        if endpoint == "wallet/" and result.code == 200 and result.data is Dictionary:
            status.text = "Online wallet: %s coins" % str(result.data.get("balance",0))
    if api.access.is_empty():
        account.text = "Guest — no online session"
    return result
func register_player() -> void:
    var payload = {"username":username.text.strip_edges(),"password":password.text,"display_name":display_name.text.strip_edges(),"avatar_style":style_key(),"avatar_age":age_key()}
    password.clear()
    var result: Dictionary = await perform("auth/register/",HTTPClient.METHOD_POST,payload,false)
    if result.code == 201:
        status.text = "Account created. Enter your password again to log in."
func login_player() -> void:
    var payload = {"username":username.text.strip_edges(),"password":password.text}
    password.clear()
    logout_player()
    var result: Dictionary = await perform("auth/login/",HTTPClient.METHOD_POST,payload,false,false)
    output.clear()
    if result.code == 200 and result.data is Dictionary and result.data.has("access"):
        api.access = str(result.data.access)
        api.refresh_token = str(result.data.get("refresh",""))
        var profile: Dictionary = await perform("me/")
        if profile.code == 200 and profile.data is Dictionary:
            account.text = "%s • Account ID %s" % [str(profile.data.get("display_name","Player")),str(profile.data.get("id","?"))]
            display_my_portrait(profile.data)
            status.text = "Signed in. Open server wallet to see your balance."
    else:
        status.text = "Login failed. Check credentials and connection."
func logout_player() -> void:
    api.logout()
    account.text = "Guest — no online session"
    avatar_picture.texture = null
    clear_rows(profile_rows)
    clear_rows(roster_rows)
    clear_rows(presence_rows)
    clear_rows(history_rows)
    active_room = 0
    roster_signature = ""
    board_room.clear()
    online_board.state = {}
    online_board.queue_redraw()
    board_info.text = "Signed out."
    target.clear()
    invite_room.clear()
    private_code_field.clear()
    avatar_choices.clear()
    output.clear()
    status.text = "Signed out locally."
func id_value() -> int:
    if not target.text.is_valid_int() or int(target.text) < 1:
        status.text = "Enter a positive numeric ID."
        return 0
    return int(target.text)
func target_action(endpoint: String, method: int = HTTPClient.METHOD_POST) -> void:
    var id = id_value()
    if id > 0:
        await perform(endpoint,method,{"user_id":id})
func accept_friend() -> void:
    var id = id_value()
    if id > 0:
        await perform("friends/%d/accept/" % id,HTTPClient.METHOD_POST)
func send_message() -> void:
    var id = id_value()
    if id > 0 and not message.text.strip_edges().is_empty():
        var result: Dictionary = await perform("messages/",HTTPClient.METHOD_POST,{"user_id":id,"text":message.text})
        if result.code == 201:
            message.clear()
func create_room() -> void:
    await perform("rooms/",HTTPClient.METHOD_POST,{"name":room_name.text.strip_edges(),"capacity":int(capacity.value)})
func join_room() -> void:
    var id = id_value()
    if id > 0:
        await perform("rooms/%d/join/" % id,HTTPClient.METHOD_POST)

var socket: WebSocketPeer
var live_status: Label
var search_field: LineEdit
var invite_room: LineEdit
var incoming: Label
var event_log: RichTextLabel
var events: Array[String] = []
var pending: Array[Dictionary] = []
var unread: int = 0
var retry_at: int = 0
var authenticated_socket: bool = false
var socket_token: String = ""
func _process(_delta: float) -> void:
    poll_board(_delta)
    tick_presence(_delta)
    if not is_instance_valid(live_status):
        return
    if api.access.is_empty():
        clear_rows(history_rows)
        if socket != null:
            socket.close()
            socket = null
        live_status.text = "Sign in to connect live events."
        pending.clear()
        events.clear()
        event_log.text = ""
        incoming.text = "No pending request"
        unread = 0
        return
    if socket != null and socket_token != api.access:
        socket.close()
        socket = null
    if socket == null:
        if Time.get_ticks_msec() < retry_at:
            return
        socket = WebSocketPeer.new()
        socket_token = api.access
        authenticated_socket = false
        if not OS.has_feature("web"):
            socket.handshake_headers = PackedStringArray(["Origin: http://127.0.0.1:8000"])
        var url = api.base.trim_suffix("api/").replace("https://","wss://").replace("http://","ws://") + "ws/player/"
        if socket.connect_to_url(url) != OK:
            socket = null
            retry_at = Time.get_ticks_msec() + 5000
            return
    socket.poll()
    match socket.get_ready_state():
        WebSocketPeer.STATE_OPEN:
            if not authenticated_socket:
                authenticated_socket = true
                socket.send_text(JSON.stringify({"type":"auth","token":api.access}))
            while socket.get_available_packet_count() > 0:
                var value = JSON.parse_string(socket.get_packet().get_string_from_utf8())
                if value is Dictionary:
                    live_event(value)
        WebSocketPeer.STATE_CLOSED:
            socket = null
            retry_at = Time.get_ticks_msec() + 3000
            live_status.text = "Disconnected — reconnecting. Refresh profile if token expired."
func live_event(value: Dictionary) -> void:
    if value.get("event") == "authenticated":
        live_status.text = "Live connection authenticated"
        return
    unread += 1
    if value.get("event") == "signal_request":
        pending.append(value)
        update_pending()
    var clean = value.duplicate()
    clean.erase("token")
    events.push_front(JSON.stringify(clean))
    if events.size() > 50:
        events.resize(50)
    event_log.text = "Live events: %d\n%s" % [unread,"\n".join(events)]
func update_pending() -> void:
    if pending.is_empty():
        incoming.text = "No pending request"
    else:
        var item: Dictionary = pending[0]
        incoming.text = "%s from player %s (%d pending)" % [item.get("kind","request"),str(item.get("sender_id","?")),pending.size()]
func search_players() -> void:
    await perform("players/search/?q=" + search_field.text.strip_edges().uri_encode())
func send_signal(kind: String) -> void:
    var id = id_value()
    if id <= 0:
        return
    var data = {"user_id":id,"kind":kind}
    if kind == "invite":
        if not invite_room.text.is_valid_int() or int(invite_room.text) < 1:
            status.text = "Enter a valid room ID."
            return
        data["room_id"] = int(invite_room.text)
    await perform("signals/",HTTPClient.METHOD_POST,data)
func answer_signal(accept: bool) -> void:
    if pending.is_empty():
        status.text = "No pending request."
        return
    var result: Dictionary = await perform("signals/respond/",HTTPClient.METHOD_POST,{"token":pending[0].get("token",""),"accept":accept})
    if result.code in [200,400,403,409]:
        pending.pop_front()
        update_pending()
func _exit_tree() -> void:
    if socket != null:
        socket.close()

var board_room: LineEdit
var board_info: Label
var online_board
var active_room: int = 0
var board_elapsed: float = 0.0
func board_slider(caption_value: String, low: float, high: float, initial_value: float, callback: Callable) -> void:
    label(caption_value,20)
    var slider = HSlider.new()
    slider.min_value=low
    slider.max_value=high
    slider.value=initial_value
    slider.custom_minimum_size.y=40
    slider.value_changed.connect(callback)
    body.add_child(slider)
func board_action(suffix: String, method: int = HTTPClient.METHOD_GET, data: Dictionary = {}) -> void:
    if not board_room.text.is_valid_int() or int(board_room.text)<1:
        status.text="Enter a valid room ID."
        return
    var room_id = int(board_room.text)
    var result: Dictionary = await perform("rooms/%d/board/" % room_id + suffix,method,data,true,false)
    if result.code==200 and result.data is Dictionary:
        active_room=room_id
        update_board(result.data)
    else:
        board_info.text=str(result.data)
func update_board(value: Dictionary) -> void:
    render_roster(value)
    online_board.state=value
    online_board.queue_redraw()
    board_info.text="Ready: %d/%d | Turn: player %s | Your ID: %s\nHand: %s\nLast pockets: %s" % [value.ready.size(),value.ids.size(),str(value.ids[int(value.turn)]),str(value.you),str(value.hand),str(value.last)]
    if value.winner!=null:
        board_info.text += "\nWinner: " + str(value.winner)
func online_shoot() -> void:
    if online_board.state.is_empty() or active_room!=int(board_room.text): return
    await board_action("shoot/",HTTPClient.METHOD_POST,{"revision":online_board.state.revision,"x":online_board.sx,"angle":online_board.angle,"power":online_board.power})
func poll_board(delta: float) -> void:
    if not is_instance_valid(online_board) or active_room==0: return
    if api.access.is_empty():
        active_room=0
        online_board.state={}
        online_board.queue_redraw()
        board_info.text="Signed out."
        return
    board_elapsed+=delta
    if board_elapsed<2.0 or api.busy: return
    board_elapsed=0.0
    var room_id=active_room
    var result: Dictionary=await api.request(self,"rooms/%d/board/" % room_id)
    if result.code==200 and active_room==room_id and not api.access.is_empty(): update_board(result.data)

func quick_match() -> void:
    var result: Dictionary = await perform("matchmaking/",HTTPClient.METHOD_POST,{"capacity":int(capacity.value)})
    if result.code in [200,201] and result.data is Dictionary:
        target.text=str(result.data.id)
        board_room.text=str(result.data.id)
        status.text="Public room %s — %s/%s players" % [str(result.data.id),str(result.data.members),str(result.data.capacity)]

var avatar_style: OptionButton
var avatar_age: OptionButton
var avatar_picture: TextureRect
var avatar_choices: OptionButton
func style_key() -> String:
    return ["any","male","female","cartoon"][avatar_style.selected]
func age_key() -> String:
    return ["any","young","adult","middle","senior"][avatar_age.selected]
func preview_avatar(key: String) -> void:
    var path = "res://assets/avatars/" + key + ".svg"
    if ResourceLoader.exists(path):
        avatar_picture.texture = load(path)
    else:
        avatar_picture.texture = null
func load_avatars() -> void:
    var result: Dictionary = await perform("avatars/?style=" + style_key() + "&age=" + age_key(),HTTPClient.METHOD_GET,{},true,false)
    if result.code == 200 and result.data is Dictionary:
        avatar_choices.clear()
        for item in result.data.get("avatars",[]):
            avatar_choices.add_item(str(item))
        if avatar_choices.item_count > 0:
            avatar_choices.select(0)
            preview_avatar(avatar_choices.get_item_text(0))
func save_avatar() -> void:
    if avatar_choices.selected < 0:
        status.text = "Load matching avatars first."
        return
    var result: Dictionary = await perform("avatars/me/",HTTPClient.METHOD_POST,{"avatar_id":avatar_choices.get_item_text(avatar_choices.selected)})
    if result.code == 200:
        preview_avatar(str(result.data.get("avatar_id","")))
func random_avatar() -> void:
    var result: Dictionary = await perform("avatars/me/",HTTPClient.METHOD_POST,{"style":style_key(),"age":age_key()})
    if result.code == 200:
        preview_avatar(str(result.data.get("avatar_id","")))

var profile_rows: VBoxContainer
var history_rows: VBoxContainer
var roster_rows: VBoxContainer
var roster_signature: String = ""
func clear_rows(container: VBoxContainer) -> void:
    if not is_instance_valid(container): return
    for child in container.get_children():
        container.remove_child(child)
        child.queue_free()
func player_card(container: VBoxContainer, data: Dictionary, extra: String = "") -> void:
    var row = HBoxContainer.new()
    row.add_theme_constant_override("separation",12)
    container.add_child(row)
    var portrait = TextureRect.new()
    portrait.custom_minimum_size = Vector2(68,68)
    portrait.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
    portrait.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
    var path = "res://assets/avatars/" + str(data.get("avatar_id","cartoon_1")) + ".svg"
    if ResourceLoader.exists(path): portrait.texture = load(path)
    var personal: Texture2D = photo_texture(data)
    if personal != null: portrait.texture = personal
    row.add_child(portrait)
    var details = Label.new()
    details.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    details.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    details.text = "%s  •  ID %s\n%s" % [str(data.get("display_name","Player")),str(data.get("player_id","?")),extra]
    row.add_child(details)
func show_profile(id: int) -> void:
    if id < 1: return
    var result: Dictionary = await perform("profiles/%d/" % id)
    clear_rows(profile_rows)
    if result.code == 200 and result.data is Dictionary:
        var d: Dictionary = result.data
        player_card(profile_rows,d,"Played %s | Wins %s | Losses %s | Win rate %s%%" % [str(d.played),str(d.wins),str(d.losses),str(d.win_rate)])
func my_public_profile() -> void:
    var result: Dictionary = await perform("me/",HTTPClient.METHOD_GET,{},true,false)
    if result.code == 200 and result.data is Dictionary:
        await show_profile(int(result.data.get("id",0)))
func target_profile() -> void:
    await show_profile(id_value())
func show_ranking() -> void:
    var result: Dictionary = await perform("profiles/leaderboard/")
    clear_rows(profile_rows)
    if result.code == 200 and result.data is Array:
        for item in result.data:
            if item is Dictionary:
                player_card(profile_rows,item,"#%s | %s wins / %s played" % [str(item.rank),str(item.wins),str(item.played)])
func show_match_history() -> void:
    clear_rows(history_rows)
    var result: Dictionary = await perform("profiles/me/match-history/",HTTPClient.METHOD_GET,{},true,false)
    if result.code == 200 and result.data is Array and not api.access.is_empty():
        render_match_history(result.data)
    else:
        status.text = "Could not load match history. Sign in and try again."
func render_match_history(rows: Array) -> void:
    clear_rows(history_rows)
    if rows.is_empty():
        var empty = Label.new()
        empty.text = "No initialized online matches yet."
        history_rows.add_child(empty)
        return
    for value in rows:
        if not value is Dictionary:
            continue
        var entry: Dictionary = value
        var outcome: String = str(entry.get("outcome","")).replace("_"," ").capitalize()
        var summary = Label.new()
        summary.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
        summary.add_theme_font_size_override("font_size",21)
        summary.text = "%s | %s | %d players\nRoom #%d • Created %s" % [
            str(entry.get("room_name","Room")), outcome, int(entry.get("player_count",0)),
            int(entry.get("room_id",0)), str(entry.get("room_created_at","")).left(10)]
        history_rows.add_child(summary)
        if entry.get("can_resume",false):
            var resume = Button.new()
            resume.text = "RESUME ROOM #%d" % int(entry.get("room_id",0))
            resume.custom_minimum_size.y = 48
            resume.pressed.connect(resume_history_room.bind(int(entry.get("room_id",0))))
            history_rows.add_child(resume)
func resume_history_room(room_id: int) -> void:
    if api.access.is_empty() or api.busy or room_id < 1:
        return
    board_room.text = str(room_id)
    await board_action("")
func render_roster(value: Dictionary) -> void:
    var players: Array = value.get("players",[])
    var signature = JSON.stringify(players) + str(value.get("turn")) + str(value.get("ready"))
    if signature == roster_signature and roster_rows.get_child_count() > 0: return
    roster_signature = signature
    clear_rows(roster_rows)
    var ids: Array = value.get("ids",[])
    var turn_index = int(value.get("turn",0))
    for item in players:
        if not item is Dictionary: continue
        var id = int(item.get("player_id",0))
        var extra = "Ready" if id in value.get("ready",[]) else "Waiting"
        if turn_index >= 0 and turn_index < ids.size() and int(ids[turn_index]) == id: extra += " | Current turn"
        player_card(roster_rows,item,extra)

var private_code_field: LineEdit
var presence_choice: OptionButton
var presence_rows: VBoxContainer
var presence_elapsed: float = 20.0
func apply_private_room(result: Dictionary) -> void:
    if result.code in [200,201] and result.data is Dictionary:
        target.text = str(result.data.id)
        board_room.text = str(result.data.id)
        invite_room.text = str(result.data.id)
        if result.data.has("code"): private_code_field.text = str(result.data.code)
        status.text = "Private room %s | %s/%s players" % [str(result.data.id),str(result.data.members),str(result.data.capacity)]
func create_private_room() -> void:
    var result: Dictionary = await perform("rooms/private/",HTTPClient.METHOD_POST,{"name":room_name.text.strip_edges(),"capacity":int(capacity.value)})
    apply_private_room(result)
func join_private_room() -> void:
    var result: Dictionary = await perform("rooms/join-code/",HTTPClient.METHOD_POST,{"code":private_code_field.text.strip_edges()})
    apply_private_room(result)
func rotate_private_code() -> void:
    if id_value() > 0:
        var result: Dictionary = await perform("rooms/%d/rotate-code/" % id_value(),HTTPClient.METHOD_POST)
        apply_private_room(result)
func leave_private_room() -> void:
    var room_id = id_value()
    if room_id <= 0: return
    var result: Dictionary = await perform("rooms/%d/leave/" % room_id,HTTPClient.METHOD_POST)
    if result.code == 200:
        if active_room == room_id: active_room = 0
        private_code_field.clear()
        board_room.clear()
        target.clear()
func presence_payload() -> Dictionary:
    return {"status":["online","busy","playing"][presence_choice.selected]}
func tick_presence(delta: float) -> void:
    if not is_instance_valid(presence_choice): return
    if api.access.is_empty():
        presence_elapsed = 20.0
        return
    presence_elapsed += delta
    if presence_elapsed < 20.0 or api.busy: return
    presence_elapsed = 0.0
    await api.request(self,"presence/",HTTPClient.METHOD_POST,presence_payload())
func refresh_presence() -> void:
    await perform("presence/",HTTPClient.METHOD_POST,presence_payload(),true,false)
    var result: Dictionary = await perform("presence/friends/")
    clear_rows(presence_rows)
    if result.code == 200 and result.data is Array:
        for item in result.data:
            if item is Dictionary:
                player_card(presence_rows,item,str(item.get("presence","offline")).capitalize())

var photo_dialog: FileDialog
func without_photos(value: Variant) -> Variant:
    if value is Dictionary:
        var cleaned: Dictionary = {}
        for key in value:
            cleaned[key] = "[profile photo]" if key == "photo_jpeg" else without_photos(value[key])
        return cleaned
    if value is Array:
        var cleaned_array: Array = []
        for item in value:
            cleaned_array.append(without_photos(item))
        return cleaned_array
    return value
func photo_texture(data: Dictionary) -> Texture2D:
    var encoded: String = str(data.get("photo_jpeg", ""))
    if encoded.is_empty() or encoded.length() > 150000: return null
    var img = Image.new()
    if img.load_jpg_from_buffer(Marshalls.base64_to_raw(encoded)) != OK: return null
    return ImageTexture.create_from_image(img)
func display_my_portrait(data: Dictionary) -> void:
    preview_avatar(str(data.get("avatar_id","cartoon_1")))
    var personal: Texture2D = photo_texture(data)
    if personal != null: avatar_picture.texture = personal
func choose_photo() -> void:
    if api.access.is_empty():
        status.text = "Log in before uploading a photo."
        return
    photo_dialog.popup_centered_ratio(0.8)
func upload_photo(path: String) -> void:
    if api.access.is_empty(): return
    var file = FileAccess.open(path, FileAccess.READ)
    if file == null:
        status.text = "Could not open photo."
        return
    if file.get_length() > 1048576 or file.get_length() == 0:
        status.text = "Choose a photo no larger than 1 MB."
        file.close()
        return
    var encoded: String = Marshalls.raw_to_base64(file.get_buffer(file.get_length()))
    file.close()
    var result: Dictionary = await perform("profiles/me/photo/",HTTPClient.METHOD_POST,{"photo":encoded},true,false)
    if result.code == 200 and result.data is Dictionary:
        display_my_portrait(result.data)
        status.text = "Profile photo saved."
        await my_public_profile()
    elif result.data is Dictionary:
        status.text = str(result.data.get("detail","Upload failed."))
func remove_photo() -> void:
    var result: Dictionary = await perform("profiles/me/photo/",HTTPClient.METHOD_DELETE,{},true,false)
    if result.code == 200 and result.data is Dictionary:
        display_my_portrait(result.data)
        status.text = "Photo removed. Built-in avatar restored."
        await my_public_profile()
