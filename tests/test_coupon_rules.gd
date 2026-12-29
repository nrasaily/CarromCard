extends SceneTree
const Deck = preload("res://scripts/cards/deck.gd")
const Player = preload("res://scripts/players/player.gd")
const Rules = preload("res://scripts/rules/card_rules.gd")
func _initialize() -> void:
    var deck = Deck.new()
    deck.reset()
    var rules = Rules.new()
    var a = Player.new("A")
    var b = Player.new("B")
    var c = Player.new("C")
    a.hand.append({"rank":5,"suit":"H"})
    a.hand.append({"rank":5,"suit":"D"})
    a.hand.append({"rank":2,"suit":"H"})
    b.hand.append({"rank":5,"suit":"C"})
    c.hand.append({"rank":5,"suit":"S"})
    rules.pocket(5,a,[b,c],deck)
    var ok: bool = a.hand.size()==1 and b.hand.is_empty() and c.hand.is_empty() and deck.discarded.size()==4 and rules.winner_for([a,b,c],a)==a
    c.hand.append({"rank":3,"suit":"S"})
    ok = ok and rules.winner_for([a,b,c],a)==b
    print("PASS: Coupon rules" if ok else "FAIL: Coupon rules")
    quit(0 if ok else 1)
