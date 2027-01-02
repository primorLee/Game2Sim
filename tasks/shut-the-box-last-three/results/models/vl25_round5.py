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

    # Generate all nonempty subsets of open tiles
    subsets = list(
        itertools.chain.from_iterable(
            itertools.combinations(open_tiles, r) for r in range(1, len(open_tiles) + 1)
        )
    )

    # Filter subsets that sum up to total
    valid_subsets = [subset for subset in subsets if sum(subset) == total]

    # Sort valid subsets by their sum in descending order
    valid_subsets.sort(key=sum, reverse=True)

    # Select the best subset
    selected_tiles = valid_subsets[0]

    # Check if the selected subset is valid
    if sum(selected_tiles) <= penalty:
        return ("bank", *selected_tiles)
    else:
        return ("press",)
