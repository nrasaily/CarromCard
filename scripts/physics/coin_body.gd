extends RigidBody2D
var number: int = 0
var radius: float = 14.0
var shade: Color = Color.IVORY
var collected: bool = false
func configure(n: int, r: float, c: Color) -> void:
    number = n
    radius = r
    shade = c
    mass = 1.6 if n == 0 else 1.0
    gravity_scale = 0.0
    linear_damp_mode = RigidBody2D.DAMP_MODE_REPLACE
    linear_damp = 1.7
    lock_rotation = true
    continuous_cd = RigidBody2D.CCD_MODE_CAST_SHAPE
    var material = PhysicsMaterial.new()
    material.bounce = 0.72
    material.friction = 0.0
    physics_material_override = material
    var collider = CollisionShape2D.new()
    var circle = CircleShape2D.new()
    circle.radius = radius
    collider.shape = circle
    add_child(collider)
func _draw() -> void:
    draw_circle(Vector2(2,3), radius, Color(0,0,0,0.24))
    draw_circle(Vector2.ZERO, radius, shade.darkened(0.32))
    draw_circle(Vector2(0,-1), radius-1.5, shade)
    draw_arc(Vector2(0,-1), radius-2.2, PI, TAU, 32, shade.lightened(0.45), 1.3, true)
    draw_arc(Vector2.ZERO, radius-3, 0, TAU, 48, Color(0.25,0.45,0.65) if number == 0 else Color(0.55,0.43,0.3), 2, true)
    if number != 0:
        var ink = Color.WHITE if shade.get_luminance() < 0.4 else Color.BLACK
        draw_string(ThemeDB.fallback_font, Vector2(-radius,5), str(number), HORIZONTAL_ALIGNMENT_CENTER, radius*2, 15, ink)
func collect() -> void:
    collected = true
    linear_velocity = Vector2.ZERO
    freeze = true
    collision_layer = 0
    collision_mask = 0
    hide()
func place_at(point: Vector2, locked: bool = false) -> void:
    freeze = true
    position = point
    linear_velocity = Vector2.ZERO
    angular_velocity = 0.0
    collision_layer = 1
    collision_mask = 1
    collected = false
    show()
    freeze = locked
    sleeping = true
