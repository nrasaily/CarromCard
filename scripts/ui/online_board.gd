extends Control
var state: Dictionary = {}
var sx: float = 300.0
var angle: float = 0.0
var power: float = 65.0
func _ready() -> void:
    custom_minimum_size = Vector2(600,600)
    mouse_filter = Control.MOUSE_FILTER_IGNORE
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
    for c in state.get("coins",[]):
        var p = Vector2(float(c.x),float(c.y))
        var n = int(c.n)
        var color = Color.FIREBRICK if n==19 else (Color.IVORY if n%2==0 else Color("252525"))
        draw_circle(p,12,color)
        draw_string(ThemeDB.fallback_font,p+Vector2(-10,4),str(n),HORIZONTAL_ALIGNMENT_CENTER,20,12,Color.BLACK if n%2==0 else Color.WHITE)
    if not state.is_empty() and state.get("winner")==null:
        var turn = int(state.turn) % 2
        var pos = Vector2(sx,540 if turn==0 else 60)
        draw_circle(pos,17,Color.WHITE)
        var sign_value: float = 1.0 if turn==0 else -1.0
        var direction = Vector2(sin(deg_to_rad(angle)),-cos(deg_to_rad(angle)))*sign_value
        for i in range(3,int(power/5)+3):
            var point = pos+direction*i*9
            if Rect2(0,0,600,600).has_point(point): draw_circle(point,2,Color.DODGER_BLUE)
