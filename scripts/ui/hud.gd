extends CanvasLayer
signal ready_pressed
signal restart_pressed
signal position_changed(value: float)
signal aim_changed(angle: float, power: float)
signal shoot_pressed
var position_label: Label
var info: Label
var hand: Label
var status: Label
var ready_button: Button
var slider: HSlider
var angle_slider: HSlider
var power_slider: HSlider
var angle_label: Label
var power_label: Label
var shoot_button: Button
var left_button: Button
var right_button: Button
var controls: Array[Control] = []
const CardStrip = preload("res://scripts/ui/card_strip.gd")
var card_strip: Control
var pause_button: Button
func toggle_pause() -> void:
    get_tree().paused = not get_tree().paused
    pause_button.text = tr("RESUME") if get_tree().paused else tr("PAUSE")
func _exit_tree() -> void:
    if is_instance_valid(pause_button) and get_tree() != null:
        get_tree().paused = false

func _ready() -> void:
    var heading = make_label(Vector2(50,15),Vector2(700,40),32)
    heading.text = "CARROM CARD"
    heading.modulate = Color(1,0.83,0.5)
    info = make_label(Vector2(50,60),Vector2(700,48),19)
    var panel = Panel.new()
    panel.position = Vector2(45,830)
    panel.size = Vector2(710,150)
    var panel_style = StyleBoxFlat.new()
    panel_style.bg_color = Color("14263a")
    panel_style.border_color = Color("52677a")
    panel_style.set_border_width_all(1)
    panel_style.set_corner_radius_all(12)
    panel.add_theme_stylebox_override("panel", panel_style)
    panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
    add_child(panel)
    position_label = make_label(Vector2(58,833),Vector2(150,28),17)
    position_label.text = "POSITION: 50%"
    controls.append(position_label)
    left_button = make_button("<",Vector2(210,835),Vector2(45,36))
    right_button = make_button(">",Vector2(695,835),Vector2(45,36))
    slider = make_slider(Vector2(265,835),Vector2(420,36),190,610,400,1)
    left_button.pressed.connect(func(): slider.value -= 10)
    right_button.pressed.connect(func(): slider.value += 10)
    slider.value_changed.connect(func(v):
        position_changed.emit(v)
        update_position_label()
    )
    angle_label = make_label(Vector2(58,876),Vector2(155,32),17)
    angle_slider = make_slider(Vector2(210,876),Vector2(335,36),-85,85,0,1)
    power_label = make_label(Vector2(58,921),Vector2(155,32),17)
    power_slider = make_slider(Vector2(210,921),Vector2(335,36),5,100,65,1)
    angle_slider.value_changed.connect(func(_v): publish_aim())
    power_slider.value_changed.connect(func(_v): publish_aim())
    shoot_button = make_button("SHOOT",Vector2(560,879),Vector2(180,78))
    shoot_button.pressed.connect(func(): shoot_pressed.emit())
    controls.append_array([left_button,right_button,slider,angle_label,angle_slider,power_label,power_slider,shoot_button])
    ready_button = make_button("READY / SHOW CARDS",Vector2(60,865),Vector2(680,80))
    ready_button.pressed.connect(func(): ready_pressed.emit())
    hand = make_label(Vector2(50,983),Vector2(540,50),19)
    status = make_label(Vector2(50,1035),Vector2(700,85),17)
    var restart = make_button("NEW GAME",Vector2(600,985),Vector2(150,42))
    restart.pressed.connect(func(): restart_pressed.emit())
    card_strip = CardStrip.new()
    card_strip.position = Vector2(50, 983)
    card_strip.size = Vector2(540, 50)
    card_strip.mouse_filter = Control.MOUSE_FILTER_IGNORE
    add_child(card_strip)
    pause_button = make_button("PAUSE", Vector2(520, 15), Vector2(120, 38))
    pause_button.process_mode = Node.PROCESS_MODE_ALWAYS
    pause_button.pressed.connect(toggle_pause)
    publish_aim()
func make_label(point: Vector2, dimensions: Vector2, font_size: int) -> Label:
    var item = Label.new()
    item.position = point
    item.size = dimensions
    item.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    item.mouse_filter = Control.MOUSE_FILTER_IGNORE
    item.add_theme_font_size_override("font_size",font_size)
    add_child(item)
    return item
func make_button(title: String, point: Vector2, dimensions: Vector2) -> Button:
    var item = Button.new()
    item.text = tr(title)
    item.position = point
    item.size = dimensions
    item.add_theme_font_size_override("font_size",20)
    for state in ["normal", "hover", "pressed", "disabled"]:
        var skin = StyleBoxFlat.new()
        skin.bg_color = Color("e9c47b") if title == "SHOOT" else Color("233b51")
        if state == "hover":
            skin.bg_color = skin.bg_color.lightened(0.15)
        elif state == "pressed":
            skin.bg_color = skin.bg_color.darkened(0.18)
        elif state == "disabled":
            skin.bg_color = Color("38434d")
        skin.border_color = Color("9b8052")
        skin.set_border_width_all(1)
        skin.set_corner_radius_all(8)
        item.add_theme_stylebox_override(state, skin)
    if title == "SHOOT":
        for state in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
            item.add_theme_color_override(state, Color("132238"))
    add_child(item)
    return item
func make_slider(point: Vector2, dimensions: Vector2, low: float, high: float, initial: float, increment: float) -> HSlider:
    var item = HSlider.new()
    item.position = point
    item.size = dimensions
    item.min_value = low
    item.max_value = high
    item.step = increment
    item.value = initial
    add_child(item)
    return item
func update_position_label() -> void:
    position_label.text = tr("POS: %d%%") % int(round((slider.value - 190.0) / 420.0 * 100.0))
func publish_aim() -> void:
    angle_label.text = tr("ANGLE: %d°") % int(angle_slider.value)
    power_label.text = tr("POWER: %d%%") % int(power_slider.value)
    aim_changed.emit(angle_slider.value,power_slider.value)
func refresh(summary: String, cards: String, message: String, phase: int, x: float) -> void:
    info.text = summary
    hand.text = cards
    card_strip.visible = cards.begins_with("Your cards: ")
    hand.visible = not card_strip.visible
    card_strip.set_cards(cards.trim_prefix("Your cards: ") if card_strip.visible else "")
    status.text = message
    ready_button.visible = phase == 0
    for item in controls:
        item.visible = phase == 1 or phase == 2
    slider.editable = phase == 1
    angle_slider.editable = phase == 1
    power_slider.editable = phase == 1
    left_button.disabled = phase != 1
    right_button.disabled = phase != 1
    shoot_button.disabled = phase != 1
    slider.set_value_no_signal(x)
    update_position_label()
