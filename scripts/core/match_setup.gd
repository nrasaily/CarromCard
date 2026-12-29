extends RefCounted
static func cards_per_player(count: int) -> int:
    return 7 if count <= 7 else 5
