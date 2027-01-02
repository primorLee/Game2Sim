def player(obs):
    if obs["total"] is None:
        return ("press",)

    open_tiles = sorted(obs["open"])
    total = obs["total"]
    rack = sorted(obs["rack"])
    penalty = obs["penalty"]  # noqa: F841
    score = obs["score"]
    seconds = obs["seconds"]  # noqa: F841

    # Check if the current setup is optimal
    if len(open_tiles) == 2:
        return ("bank", open_tiles[0], open_tiles[1])

    best_score = float("inf")
    best_tiles = []

    for i in range(len(open_tiles)):
        for j in range(i + 1, len(open_tiles)):
            selected_tiles = [open_tiles[i], open_tiles[j]]
            if sum(selected_tiles) == total:
                # Calculate the penalty for the current selection
                penalty_for_selection = sum(rack) - sum(selected_tiles)
                current_score = score + penalty_for_selection
                if current_score < best_score:
                    best_score = current_score
                    best_tiles = selected_tiles

    if best_tiles:
        return ("bank", *best_tiles)

    return ("press",)
