extends RefCounted
var cards: Array[Dictionary] = []
var discarded: Array[Dictionary] = []
func reset() -> void:
    cards.clear()
    discarded.clear()
    for suit in ["♥", "♦", "♣", "♠"]:
        for rank in range(1, 14):
            cards.append({"rank": rank, "suit": suit})
    cards.shuffle()
func draw_card() -> Dictionary:
    if cards.is_empty():
        cards.assign(discarded)
        discarded.clear()
        cards.shuffle()
    if cards.is_empty():
        return {}
    return cards.pop_back()
func deal(count: int) -> Array[Dictionary]:
    var hand: Array[Dictionary] = []
    for i in range(count):
        var card = draw_card()
        if not card.is_empty():
            hand.append(card)
    return hand
static func label(card: Dictionary) -> String:
    var names = {1:"A",11:"J",12:"Q",13:"K"}
    return str(names.get(card.rank, card.rank)) + str(card.suit)
