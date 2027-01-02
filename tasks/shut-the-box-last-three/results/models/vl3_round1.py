def player(obs):
    if obs["total"] is None:
        return ("press",)
    open_tiles = list(obs["open"])
    total = obs["total"]
    # Find all combinations of distinct open tiles that sum to total
    from itertools import combinations

    legal_moves = []
    for r in range(1, len(open_tiles) + 1):
        for combo in combinations(open_tiles, r):
            if sum(combo) == total:
                legal_moves.append(combo)
    # If no legal moves, return None (should not happen per problem assumption)
    if not legal_moves:
        return None
    # Choose the move with the smallest penalty (sum of remaining open tiles)
    # This minimizes the penalty and thus maximizes score
    best_move = None
    min_penalty = float("inf")
    for move in legal_moves:
        remaining_tiles = [tile for tile in open_tiles if tile not in move]
        penalty = sum(remaining_tiles)
        if penalty < min_penalty:
            min_penalty = penalty
            best_move = move
    return ("bank", *best_move)
