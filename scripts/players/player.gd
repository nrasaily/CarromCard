extends RefCounted
var hand: Array[Dictionary] = []
var player_name: String
var fouls: int = 0
var shots: int = 0
func _init(title: String = "Player") -> void:
    player_name = title
func discard_rank(rank: int) -> Array[Dictionary]:
    var removed: Array[Dictionary] = []
    for i in range(hand.size()-1, -1, -1):
        if hand[i].rank == rank:
            removed.append(hand[i])
            hand.remove_at(i)
    return removed
