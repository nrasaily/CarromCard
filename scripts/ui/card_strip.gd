extends Control
var cards: PackedStringArray = []
func set_cards(text: String) -> void:
    cards = text.split("   ", false)
    queue_redraw()
func _draw() -> void:
    if cards.is_empty():
        return
    var width: float = minf(68.0, size.x / float(cards.size()))
    var font = ThemeDB.fallback_font
    for i in range(cards.size()):
        var card: String = cards[i]
        var rect = Rect2(i * width, 1, maxf(2.0, width - 3.0), 47)
        var style = StyleBoxFlat.new()
        style.bg_color = Color("fff8e8")
        style.border_color = Color("b59a6b")
        style.set_border_width_all(1)
        style.set_corner_radius_all(5)
        var shadow = StyleBoxFlat.new()
        shadow.bg_color = Color(0,0,0,0.35)
        shadow.set_corner_radius_all(5)
        draw_style_box(shadow, Rect2(rect.position + Vector2(1,2), rect.size))
        draw_style_box(style, rect)
        var color = Color("b62d36") if card.ends_with("♥") or card.ends_with("♦") else Color("20232a")
        var font_size: int = clampi(int(width * 0.34), 8, 22)
        draw_string(font, rect.position + Vector2(1, 29), card, HORIZONTAL_ALIGNMENT_CENTER, rect.size.x - 2, font_size, color)
