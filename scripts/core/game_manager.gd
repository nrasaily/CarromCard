extends Node2D
const Board = preload("res://scripts/core/board.gd")
const Body = preload("res://scripts/physics/coin_body.gd")
const Deck = preload("res://scripts/cards/deck.gd")
const Player = preload("res://scripts/players/player.gd")
const Rules = preload("res://scripts/rules/card_rules.gd")
const HUD = preload("res://scripts/ui/hud.gd")
enum Phase {HANDOFF, READY, AIMING, MOVING, OVER}
var phase: int = Phase.HANDOFF
var board = Board.new()
var deck = Deck.new()
var rules = Rules.new()
var hud = HUD.new()
var coins: Array = []
var players: Array = []
var striker
var active: int = 0
var pointer: Vector2
var captured: Array = []
var foul: bool = false
var elapsed: float = 0.0
var still: float = 0.0
var message: String = ""
var aim_angle: float = 0.0
var aim_power: float = 65.0
var player_names: Array[String] = ["Player 1", "Player 2"]
var sound_enabled: bool = true
var board_style: int = 0
var sound: AudioStreamPlayer
var seat_count: int = 2
var bot_count: int = 0
var difficulty: int = 1
var bot_wait: float = 0.0
var record_matches: bool = false
signal match_completed(winner: String, seats: int, shots: int)
const Setup = preload("res://scripts/core/match_setup.gd")
func is_bot() -> bool:
    return active >= seat_count - bot_count
func _process(delta: float) -> void:
    if not is_bot() or (phase != Phase.HANDOFF and phase != Phase.READY):
        bot_wait = 0.0
        return
    bot_wait += delta
    if bot_wait < 0.8:
        return
    bot_wait = 0.0
    if phase == Phase.HANDOFF:
        begin_turn()
        return
    if striker.collected:
        place_striker()
        if striker.collected:
            finish_shot()
            return
    var target = Board.CENTER
    var best: float = INF
    for coin in coins:
        if coin.collected:
            continue
        var rank: int = 12 if coin.number == 19 else coin.number
        for card in players[active].hand:
            if int(card.rank) == rank:
                var distance: float = striker.position.distance_to(coin.position)
                if distance < best:
                    best = distance
                    target = coin.position
    var forward = Vector2.UP if active % 2 == 0 else Vector2.DOWN
    var error: float = [30.0, 14.0, 4.0][clampi(difficulty,0,2)]
    var direction: Vector2 = (target-striker.position).normalized().rotated(deg_to_rad(randf_range(-error,error)))
    var angle: float = clampf(rad_to_deg(forward.angle_to(direction)), -85.0,85.0)
    change_aim(angle, [65.0,78.0,90.0][clampi(difficulty,0,2)])
    launch_shot(aim_direction(), aim_power)

func play_effect(frequency: float, duration: float) -> void:
    if not sound_enabled or not is_instance_valid(sound):
        return
    var count: int = int(22050 * duration)
    var data = PackedByteArray()
    data.resize(count * 2)
    for i in range(count):
        var t: float = float(i) / 22050.0
        var envelope: float = exp(-t * 34.0) * minf(t * 1000.0, 1.0)
        var sample: float = sin(TAU * frequency * t) + 0.25 * sin(TAU * frequency * 2.13 * t)
        data.encode_s16(i * 2, int(sample * envelope * 6500.0))
    var wave = AudioStreamWAV.new()
    wave.format = AudioStreamWAV.FORMAT_16_BITS
    wave.mix_rate = 22050
    wave.data = data
    sound.stream = wave
    sound.play()

func _ready() -> void:
    board.style_index = board_style
    add_child(board)
    sound = AudioStreamPlayer.new()
    add_child(sound)
    board.z_index = -2
    add_child(hud)
    hud.ready_pressed.connect(begin_turn)
    hud.restart_pressed.connect(reset_match)
    hud.position_changed.connect(move_striker)
    hud.aim_changed.connect(change_aim)
    hud.shoot_pressed.connect(controller_shoot)
    reset_match()
func make_body(n: int, p: Vector2, r: float, c: Color):
    var body = Body.new()
    body.configure(n,r,c)
    body.position = p
    body.z_index = 1
    add_child(body)
    body.sleeping = true
    return body
func reset_match() -> void:
    for coin in coins:
        remove_child(coin)
        coin.queue_free()
    coins.clear()
    if is_instance_valid(striker):
        remove_child(striker)
        striker.queue_free()
    deck.reset()
    players.clear()
    seat_count = clampi(seat_count, 2, 8)
    bot_count = clampi(bot_count, 0, seat_count-1)
    for i in range(seat_count):
        var title: String = player_names[i] if i < player_names.size() else "Player %d" % (i+1)
        if i >= seat_count-bot_count:
            title = "CPU %d" % (i+1)
        var player = Player.new(title)
        player.hand = deck.deal(Setup.cards_per_player(seat_count))
        players.append(player)
    bot_wait = 0.0
    coins.append(make_body(19,Board.CENTER,14,Color.FIREBRICK))
    var n: int = 1
    for ring in range(1,3):
        for i in range(ring*6):
            var angle = TAU*i/(ring*6)
            var p = Board.CENTER+Vector2.from_angle(angle)*ring*31
            coins.append(make_body(n,p,14,Color.IVORY if n%2==0 else Color(0.12,0.13,0.15)))
            n += 1
    active = 0
    striker = make_body(0,Vector2(400,740),20,Color.WHITE)
    striker.freeze = true
    phase = Phase.HANDOFF
    captured.clear()
    message = "Pass the device to " + players[0].player_name + "."
    refresh()
func baseline() -> float:
    return 740.0 if active % 2 == 0 else 200.0
func available(p: Vector2, radius: float) -> bool:
    for coin in coins:
        if not coin.collected and coin.position.distance_to(p) < radius+coin.radius+2:
            return false
    return true
func place_striker() -> void:
    for offset in range(0,211,5):
        for sign_value in [-1,1]:
            var p = Vector2(400+offset*sign_value,baseline())
            if available(p,20):
                striker.place_at(p,true)
                return
    striker.collect()
    message = "Baseline blocked. Move slider or restart."
func begin_turn() -> void:
    if phase != Phase.HANDOFF:
        return
    phase = Phase.READY
    message = "Click a target on the board, adjust power, then SHOOT. Drag striker to pull back."
    place_striker()
    if not is_bot():
        change_aim(hud.angle_slider.value, hud.power_slider.value)
    refresh()
func move_striker(value: float) -> void:
    if phase == Phase.READY:
        var p = Vector2(value,baseline())
        if available(p,20):
            striker.place_at(p,true)
        hud.slider.set_value_no_signal(striker.position.x)
        queue_redraw()
func change_aim(angle: float, power: float) -> void:
    aim_angle = clampf(angle, -85.0, 85.0)
    aim_power = clampf(power, 5.0, 100.0)
    queue_redraw()
func aim_direction() -> Vector2:
    var forward = Vector2.UP if active % 2 == 0 else Vector2.DOWN
    return forward.rotated(deg_to_rad(aim_angle))
func controller_shoot() -> void:
    if phase != Phase.READY or striker.collected or is_bot():
        return
    launch_shot(aim_direction(), aim_power)
func aim_at(target: Vector2) -> void:
    var direction: Vector2 = target - striker.position
    if direction.length() < 1.0:
        return
    var forward: Vector2 = Vector2.UP if active % 2 == 0 else Vector2.DOWN
    if direction.dot(forward) <= 0.0:
        return
    var angle: float = clampf(rad_to_deg(forward.angle_to(direction)), -85.0, 85.0)
    hud.angle_slider.value = angle
    change_aim(hud.angle_slider.value, hud.power_slider.value)
func _input(event: InputEvent) -> void:
    if phase == Phase.AIMING:
        if event is InputEventMouseMotion:
            pointer = get_local_mouse_position()
            queue_redraw()
        elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and not event.pressed:
            shoot(get_local_mouse_position())
            get_viewport().set_input_as_handled()
func _unhandled_input(event: InputEvent) -> void:
    if is_bot():
        return
    if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_R:
        reset_match()
    if phase != Phase.READY or striker.collected:
        return
    if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
        pointer = get_local_mouse_position()
        if pointer.distance_to(striker.position) <= 24:
            phase = Phase.AIMING
            refresh()
        elif Rect2(75,145,650,650).has_point(pointer):
            aim_at(pointer)
        else:
            return
        get_viewport().set_input_as_handled()
func shoot(target: Vector2) -> void:
    var pull: Vector2 = striker.position - target
    var forward: Vector2 = Vector2.UP if active % 2 == 0 else Vector2.DOWN
    if pull.length() < 7.0 or pull.dot(forward) <= 0.0:
        phase = Phase.READY
        refresh()
        return
    var angle: float = clampf(rad_to_deg(forward.angle_to(pull)), -85.0, 85.0)
    launch_shot(forward.rotated(deg_to_rad(angle)), minf(pull.length()/140.0,1.0)*100.0)
func launch_shot(direction: Vector2, power: float) -> void:
    if (phase != Phase.READY and phase != Phase.AIMING) or striker.collected:
        return
    if direction.length_squared() < 0.001:
        return
    var speed: float = clampf(power, 5.0, 100.0) / 100.0 * 1250.0
    striker.freeze = false
    striker.sleeping = false
    striker.apply_central_impulse(direction.normalized()*speed*striker.mass)
    phase = Phase.MOVING
    play_effect(260.0, 0.12)
    players[active].shots += 1
    elapsed = 0
    still = 0
    captured.clear()
    foul = false
    message = "Shot in progress..."
    refresh()
func _physics_process(delta: float) -> void:
    if phase != Phase.MOVING:
        return
    elapsed += delta
    for coin in coins:
        if not coin.collected and board.in_pocket(coin.position):
            captured.append(coin)
            coin.collect()
            play_effect(580.0, 0.16)
    if not striker.collected and board.in_pocket(striker.position):
        striker.collect()
        foul = true
    var moving: bool = not striker.collected and striker.linear_velocity.length()>8
    for coin in coins:
        if not coin.collected and coin.linear_velocity.length()>8:
            moving = true
    still = 0.0 if moving else still+delta
    if still>0.4 or elapsed>15:
        finish_shot()
func finish_shot() -> void:
    if phase == Phase.OVER:
        return
    striker.collect()
    for coin in coins:
        coin.linear_velocity = Vector2.ZERO
    var shooter = players[active]
    var opponents: Array = []
    for player in players:
        if player != shooter:
            opponents.append(player)
    var notes: Array[String] = []
    var winner = null
    for coin in captured:
        if winner == null:
            notes.append("Pocketed #%d. " % coin.number + rules.pocket(coin.number,shooter,opponents,deck))
            winner = rules.winner_for(players, shooter)
        respot(coin)
    if winner == null and foul:
        rules.penalty(shooter,deck)
        notes.append("Striker foul.")
    message = "No coin pocketed." if notes.is_empty() else " ".join(notes)
    if winner != null:
        phase = Phase.OVER
        message = winner.player_name+" wins!  •  Shots: %d  •  Fouls: %d" % [winner.shots, winner.fouls]
        play_effect(880.0, 0.35)
        if record_matches:
            var total: int = 0
            for participant in players:
                total += participant.shots
            match_completed.emit(winner.player_name, seat_count, total)
        refresh()
        return
    active = (active+1) % players.size()
    phase = Phase.HANDOFF
    place_striker()
    message += " Pass to "+players[active].player_name+"."
    refresh()
func respot(coin) -> void:
    for ring in range(9):
        var count = maxi(1,ring*8)
        for i in range(count):
            var p = Board.CENTER+Vector2.from_angle(TAU*i/count)*ring*32
            if available(p,14):
                coin.place_at(p)
                return
    for y in range(250,700,32):
        for x in range(150,660,32):
            var p = Vector2(x,y)
            if available(p,14):
                coin.place_at(p)
                return
    push_warning("No available respot position")
func refresh() -> void:
    var player = players[active]
    var summary = "%s: %d cards   |   Turn %d/%d   |   Deck: %d" % [player.player_name,player.hand.size(),active+1,players.size(),deck.cards.size()]
    if players.size() == 2:
        var other = players[1-active]
        summary = "%s: %d cards   |   %s: %d cards   |   Deck: %d" % [player.player_name,player.hand.size(),other.player_name,other.hand.size(),deck.cards.size()]
    var labels: Array[String] = []
    for card in player.hand:
        labels.append(Deck.label(card))
    var visible_hand = "Your cards: "+"   ".join(labels)
    if phase == Phase.HANDOFF or (is_bot() and phase != Phase.OVER):
        visible_hand = "Cards hidden — pass device."
    elif phase == Phase.OVER:
        visible_hand = "MATCH COMPLETE"
    hud.refresh(summary,visible_hand,message,phase,striker.position.x)
    if is_bot() and phase != Phase.OVER:
        hud.ready_button.hide()
        for item in hud.controls:
            item.hide()
    queue_redraw()
func _draw() -> void:
    if not is_instance_valid(striker) or striker.collected:
        return
    if phase != Phase.READY and phase != Phase.AIMING:
        return
    var pull: Vector2 = aim_direction() * 900.0
    if phase == Phase.AIMING:
        var drag: Vector2 = striker.position - pointer
        var forward: Vector2 = Vector2.UP if active % 2 == 0 else Vector2.DOWN
        if drag.length() < 7.0 or drag.dot(forward) <= 0.0:
            return
        var angle: float = clampf(rad_to_deg(forward.angle_to(drag)), -85.0, 85.0)
        pull = forward.rotated(deg_to_rad(angle)) * 900.0
    if pull.length() < 1.0:
        return
    var direction = pull.normalized()
    for distance in range(28,int(pull.length()),12):
        var point: Vector2 = striker.position + direction * distance
        if not Rect2(75,145,650,650).has_point(point):
            break
        draw_circle(point,3.0,Color(0.1,0.45,0.85,0.9))
        for coin in coins:
            if not coin.collected and point.distance_to(coin.position) <= striker.radius + coin.radius:
                return
