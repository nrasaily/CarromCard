extends Control
signal closed
var model
var names: Array[String] = []
var sender: int = 0
var target: int = -1
var body: VBoxContainer
var log_view: RichTextLabel
var entry: LineEdit
var status: Label
var call_area: VBoxContainer
func _ready() -> void:
    process_mode = Node.PROCESS_MODE_ALWAYS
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
    scroll.offset_top = 24
    scroll.offset_bottom = -24
    scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
    body = VBoxContainer.new()
    body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    body.add_theme_constant_override("separation",12)
    scroll.add_child(body)
    label("PLAYER COMMUNICATION",36)
    label("Local shared-device demo. No network, microphone or actual calls. Switching identities is for testing, not secure private messaging.",22)
    action(body,"BACK TO GAME / HOME",func(): closed.emit())
    label("Act as player (demo)",24)
    var people = OptionButton.new()
    for i in range(names.size()):
        people.add_item(names[i],i)
    people.select(sender)
    people.custom_minimum_size.y = 52
    body.add_child(people)
    label("Send to",24)
    var recipients = OptionButton.new()
    recipients.custom_minimum_size.y = 52
    body.add_child(recipients)
    fill_recipients(recipients)
    people.item_selected.connect(func(i: int):
        sender = i
        target = -1
        fill_recipients(recipients)
        refresh()
    )
    recipients.item_selected.connect(func(i: int):
        target = recipients.get_item_id(i) - 1
        refresh()
    )
    log_view = RichTextLabel.new()
    log_view.bbcode_enabled = false
    log_view.custom_minimum_size.y = 230
    log_view.add_theme_font_size_override("normal_font_size",24)
    log_view.scroll_following = true
    body.add_child(log_view)
    entry = LineEdit.new()
    entry.placeholder_text = "Write a message..."
    entry.max_length = 240
    entry.custom_minimum_size.y = 56
    entry.add_theme_font_size_override("font_size",24)
    body.add_child(entry)
    entry.text_submitted.connect(func(_value: String): send_text(entry.text))
    action(body,"SEND",func(): send_text(entry.text))
    var quick = GridContainer.new()
    quick.columns = 2
    body.add_child(quick)
    for phrase in ["Good luck!","Nice shot!","Well played!","Thank you!","Rematch?","Great game!"]:
        add_quick(quick,phrase)
    status = label("",22)
    action(body,"REQUEST VOICE CALL (DEMO)",request_call)
    action(body,"BLOCK / UNBLOCK SELECTED PLAYER",block_target)
    call_area = VBoxContainer.new()
    body.add_child(call_area)
    refresh()
func label(value: String, font_size: int) -> Label:
    var l = Label.new()
    l.text = value
    l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    l.add_theme_font_size_override("font_size",font_size)
    body.add_child(l)
    return l
func action(parent: Container,value: String,callback: Callable) -> Button:
    var b = Button.new()
    b.text = value
    b.custom_minimum_size.y = 52
    b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    b.add_theme_font_size_override("font_size",22)
    parent.add_child(b)
    b.pressed.connect(callback)
    return b
func add_quick(parent: Container, phrase: String) -> void:
    action(parent,phrase,func(): send_text(phrase))
func fill_recipients(options: OptionButton) -> void:
    options.clear()
    options.add_item("Match group",0)
    for i in range(names.size()):
        if i != sender:
            options.add_item(names[i],i+1)
    options.select(0)
func send_text(value: String) -> void:
    if model.send(sender,target,value):
        entry.clear()
        status.text = "Message added to local demo."
    else:
        status.text = "Message blocked or invalid."
    refresh()
func request_call() -> void:
    if target < 0:
        status.text = "Select a player first."
    elif model.request(sender,target):
        status.text = "Request sent locally. Switch to recipient to accept or decline."
    else:
        status.text = "Call unavailable or blocked."
    refresh()
func block_target() -> void:
    if target >= 0:
        model.toggle_block(sender,target)
        status.text = "Block preference updated for this session."
    refresh()
func refresh() -> void:
    log_view.clear()
    for m in model.visible(sender,target):
        log_view.add_text(names[int(m["from"])] + ": " + str(m.text) + "\n")
    for child in call_area.get_children():
        call_area.remove_child(child)
        child.queue_free()
    if target >= 0 and not model.allowed(sender,target):
        status.text = "Communication with this player is blocked."
    if not model.pending.is_empty():
        if int(model.pending["to"]) == sender:
            action(call_area,"ACCEPT DEMO CALL FROM " + names[int(model.pending["from"])],func(): model.respond(sender,true); refresh())
            action(call_area,"DECLINE DEMO CALL",func(): model.respond(sender,false); refresh())
        elif int(model.pending["from"]) == sender:
            action(call_area,"CANCEL CALL REQUEST",func(): model.end(sender); refresh())
    if not model.call.is_empty() and (int(model.call["from"]) == sender or int(model.call["to"]) == sender):
        action(call_area,"DEMO CALL ACTIVE — END (NO AUDIO)",func(): model.end(sender); refresh())
