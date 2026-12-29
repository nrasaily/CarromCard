extends SceneTree
const Deck = preload("res://scripts/cards/deck.gd")
const Player = preload("res://scripts/players/player.gd")
const Rules = preload("res://scripts/rules/card_rules.gd")
var failures: int = 0
func check(ok: bool, name: String) -> void:
    print("PASS: " if ok else "FAIL: ",name)
    if not ok:
        failures += 1
func _initialize() -> void:
    var deck = Deck.new()
    deck.reset()
    check(deck.cards.size()==52,"52 cards")
    var unique = {}
    for card in deck.cards:
        unique[Deck.label(card)] = true
    check(unique.size()==52,"Unique cards")
    var a = Player.new("A")
    var b = Player.new("B")
    a.hand = deck.deal(7)
    b.hand = deck.deal(7)
    check(a.hand.size()==7 and b.hand.size()==7 and deck.cards.size()==38,"Deal")
    var rules = Rules.new()
    a.hand.clear()
    a.hand.append({"rank":7,"suit":"♥"})
    rules.pocket(7,a,b,deck)
    check(a.hand.is_empty(),"Matching card removed")
    rules.pocket(14,a,b,deck)
    check(a.hand.size()==1 and a.fouls==1,"Neutral penalty")
    rules.penalty(a,deck)
    check(a.hand.size()==2,"Striker penalty")
    quit(1 if failures else 0)
