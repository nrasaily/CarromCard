extends RefCounted
func penalty(player, deck) -> void:
    player.fouls += 1
    var card: Dictionary = deck.draw_card()
    if not card.is_empty():
        player.hand.append(card)
func pocket(number: int, shooter, opponent, deck) -> String:
    if number >= 14 and number <= 18:
        penalty(shooter, deck)
        return "Neutral coin: penalty."
    var rank: int = 12 if number == 19 else number
    if rank < 1 or rank > 13:
        return "Unrecognized coin."
    var opponents: Array = opponent if opponent is Array else [opponent]
    var count: int = 0
    for player in [shooter] + opponents:
        var removed: Array[Dictionary] = player.discard_rank(rank)
        count += removed.size()
        deck.discarded.append_array(removed)
    return "Rank %d: %d cards removed across all players." % [rank, count]
func winner_for(players: Array, shooter):
    var finished: Array = []
    for player in players:
        if player.hand.is_empty():
            finished.append(player)
    if finished.size() > 1:
        return shooter
    if finished.size() == 1:
        return finished[0]
    return null
