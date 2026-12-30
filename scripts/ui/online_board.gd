extends Control
var state: Dictionary = {}
var sx: float = 300.0
var angle: float = 0.0
var power: float = 65.0
var replay_frames: Array = []
var replay_elapsed: float = 0.0
var replay_duration: float = 0.0

func _ready() -> void:
    custom_minimum_size = Vector2(600,600)
    mouse_filter = Control.MOUSE_FILTER_IGNORE

func is_replaying() -> bool:
    return not replay_frames.is_empty()

func clear_board() -> void:
    state = {}
    replay_frames.clear()
    replay_elapsed = 0.0
    queue_redraw()

func apply_snapshot(value: Dictionary) -> void:
    var old_revision: int = int(state.get("revision",-1))
    var revision: int = int(value.get("revision",-1))
    if revision < old_revision:
        return
    if revision > old_revision:
        replay_frames.clear()
        var replay: Variant = value.get("replay")
        if old_revision >= 0 and revision == old_revision + 1 and replay is Dictionary and int(replay.get("revision",-1)) == revision:
            var frames: Variant = replay.get("frames")
            if frames is Array and frames.size() >= 2 and frames.size() <= 36 and valid_frames(frames):
                replay_frames = frames.duplicate(true)
                replay_elapsed = 0.0
                replay_duration = clampf(float(frames.size()) * 0.06,0.5,2.2)
    state = value
    queue_redraw()

func valid_frames(frames: Array) -> bool:
    for frame in frames:
        if not frame is Array or frame.size() > 20:
            return false
        for coin in frame:
            if not coin is Dictionary or not coin.has_all(["n","x","y"]):
                return false
    return true

func _process(delta: float) -> void:
    if not is_replaying():
        return
    replay_elapsed += delta
    if replay_elapsed >= replay_duration:
        replay_frames.clear()
    queue_redraw()

func shown_coins() -> Array:
    if not is_replaying():
        return state.get("coins",[])
    var cursor: float = clampf(replay_elapsed / replay_duration,0.0,1.0) * (replay_frames.size()-1)
    var index: int = mini(int(cursor),replay_frames.size()-2)
    var first: Array = replay_frames[index]
    var next: Array = replay_frames[index+1]
    var positions: Dictionary = {}
    for coin in next:
        positions[int(coin.n)] = Vector2(float(coin.x),float(coin.y))
    var result: Array = []
    for coin in first:
        var pos = Vector2(float(coin.x),float(coin.y))
        pos = pos.lerp(positions.get(int(coin.n),pos),cursor-index)
        result.append({"n":coin.n,"x":pos.x,"y":pos.y})
    return result

func _draw() -> void:
    var scale_factor: float = minf(size.x,size.y)/600.0
    draw_set_transform(Vector2((size.x-600*scale_factor)/2,0),0,Vector2.ONE*scale_factor)
    draw_rect(Rect2(0,0,600,600),Color("e8c28a"))
    draw_rect(Rect2(8,8,584,584),Color("79502c"),false,8)
    for x in [18,582]:
        for y in [18,582]:
            draw_circle(Vector2(x,y),25,Color("211911"))
    draw_circle(Vector2(300,300),90,Color("a4774b"),false,2)
    for y in [60,540]:
        draw_line(Vector2(90,y),Vector2(510,y),Color("9b4731"),3)
    for c in shown_coins():
        var p = Vector2(float(c.x),float(c.y))
        var n = int(c.n)
        if n==0:
            draw_circle(p,17,Color.WHITE)
            continue
        var color = Color.FIREBRICK if n==19 else (Color.IVORY if n%2==0 else Color("252525"))
        draw_circle(p,12,color)
        draw_string(ThemeDB.fallback_font,p+Vector2(-10,4),str(n),HORIZONTAL_ALIGNMENT_CENTER,20,12,Color.BLACK if n%2==0 else Color.WHITE)
    if not state.is_empty() and not is_replaying() and state.get("winner")==null:
        var turn = int(state.turn) % 2
        var pos = Vector2(sx,540 if turn==0 else 60)
        draw_circle(pos,17,Color.WHITE)
        var sign_value: float = 1.0 if turn==0 else -1.0
        var direction = Vector2(sin(deg_to_rad(angle)),-cos(deg_to_rad(angle)))*sign_value
        for i in range(3,int(power/5)+3):
            var point = pos+direction*i*9
            if Rect2(0,0,600,600).has_point(point): draw_circle(point,2,Color.DODGER_BLUE)
