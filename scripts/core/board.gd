extends Node2D
var style_index: int = 0
const CENTER = Vector2(400,470)
const POCKETS = [Vector2(95,165),Vector2(705,165),Vector2(95,775),Vector2(705,775)]
func _ready() -> void:
    wall(Vector2(400,135), Vector2(650,20))
    wall(Vector2(400,805), Vector2(650,20))
    wall(Vector2(65,470), Vector2(20,650))
    wall(Vector2(735,470), Vector2(20,650))
func wall(point: Vector2, dimensions: Vector2) -> void:
    var body = StaticBody2D.new()
    body.position = point
    var material = PhysicsMaterial.new()
    material.bounce = 0.1
    material.friction = 0.0
    body.physics_material_override = material
    var collider = CollisionShape2D.new()
    var shape = RectangleShape2D.new()
    shape.size = dimensions
    collider.shape = shape
    body.add_child(collider)
    add_child(body)
func _draw() -> void:
    var wood = [Color("86502d"), Color("493021"), Color("345c68")][clampi(style_index,0,2)]
    var ink = Color(0.43,0.20,0.10)
    draw_rect(Rect2(39,121,722,714),Color(0,0,0,0.35))
    draw_rect(Rect2(45,115,710,710),wood.darkened(0.66))
    draw_rect(Rect2(52,122,696,696),wood)
    draw_rect(Rect2(59,129,682,682), wood.lightened(0.22), false, 3)
    draw_rect(Rect2(69,139,662,662), wood.darkened(0.35))
    draw_rect(Rect2(75,145,650,650), Color("efd19b"))
    for i in range(64):
        var y: float = 146.0 + float(i) * 10.1
        var points = PackedVector2Array()
        for j in range(41):
            var x: float = 76.0 + float(j) * 16.2
            points.append(Vector2(x, y + sin(float(j)*0.4 + float(i)*1.7)*1.3))
        draw_polyline(points, Color(0.44,0.23,0.09,0.07), 1.0, true)
    draw_rect(Rect2(79,149,642,642), Color("b8894e"), false, 2.0)
    for i in range(36):
        var inset: float = float(i) * 0.9
        draw_rect(Rect2(75+inset,145+inset,650-2*inset,650-2*inset), Color(0.36,0.17,0.06,0.018), false, 1)
    for i in range(100):
        var y = 148 + i*6.4
        draw_line(Vector2(76,y),Vector2(724,y),Color(0.4,0.2,0.08,0.045))
    draw_rect(Rect2(125,195,550,550),ink,false,2)
    draw_arc(CENTER,108,0,TAU,100,ink,2,true)
    draw_arc(CENTER,18,0,TAU,60,ink,2,true)
    for y in [200,740]:
        for offset in [-11,11]:
            draw_line(Vector2(190,y+offset),Vector2(610,y+offset),ink,2,true)
        for x in [190,610]:
            draw_circle(Vector2(x,y),12,Color(0.62,0.12,0.12))
    for x in [130,670]:
        for offset in [-11,11]:
            draw_line(Vector2(x+offset,275),Vector2(x+offset,665),ink,2,true)
    for i in range(8):
        var direction = Vector2.from_angle(float(i)*TAU/8.0)
        draw_line(CENTER + direction*24, CENTER + direction*97, Color(0.43,0.20,0.10,0.18), 1.5, true)
    for p in POCKETS:
        draw_circle(p,31,wood)
        draw_circle(p,29,wood.lightened(0.25))
        draw_circle(p,27,Color(0.055,0.035,0.02))
        draw_arc(p,23,0,TAU,48,Color("4b3020"),2,true)
func in_pocket(point: Vector2) -> bool:
    for p in POCKETS:
        if point.distance_to(p) <= 25:
            return true
    return false
