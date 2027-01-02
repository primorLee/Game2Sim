import itertools


def player(obs):
    open_tiles = obs["open"]
    rack = obs["rack"]  # noqa: F841
    total = obs["total"]
    penalty = obs["penalty"]
    score = obs["score"]  # noqa: F841
    seconds = obs["seconds"]  # noqa: F841

    if total is None:
        return ("press",)

    # Calculate possible combinations that sum up to total
    possible_combinations = []
    for i in range(1, len(open_tiles)):
        for combination in itertools.combinations(open_tiles, i):
            if sum(combination) == total:
                possible_combinations.append(combination)

    # Sort combinations by their sum in descending order
    possible_combinations.sort(key=sum, reverse=True)

    # Select the best combination
    selected_tiles = possible_combinations[0]

    # Check if the selected combination is valid
    if sum(selected_tiles) <= penalty:
        return ("bank", *selected_tiles)
    else:
        return ("press",)
