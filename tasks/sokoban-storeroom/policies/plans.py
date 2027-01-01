"""The plans. They share the same search and the same skills, and differ in one decision: which storage place they fill first."""

from env.level import search


def follow(order, world):
    """Fills the places in the given order, one more at a time. After each one it searches again with every move there is, and it may
    move crates that already stand on a place. It ends when no moves help."""
    places = order(world.level)
    for count in range(1, len(places) + 1):
        steps = search(world.level.free, world.crates, world.man, places[:count], world.can_pull)
        if steps is None:
            return
        yield from steps


def farthest_first(level):
    """The winning decision: the storeroom first, the doorway last."""
    return level.places[1:] + level.places[:1]


def nearest_first(level):
    """The losing decision: the place nearest to the hall first, and that is the doorway."""
    return level.places
