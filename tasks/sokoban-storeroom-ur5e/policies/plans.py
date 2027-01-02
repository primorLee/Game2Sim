"""The plans. They share the same search and the same skills, and differ in one decision: which storage place they fill first.

A plan is a function of the running trial. It reads `level`, `crates`, and `man` (the cells), which the screen of the game shows too, and
calls open_door() and play(). The same functions run on the board of env/flat.py, by the rules alone.
"""

from env.level import HANDLES, search


def fill(world, places, pull=None):
    """Opens the door and fills the places in the given order, one more at a time. After each one it searches again with every move there is, and it may
    move crates that already stand on a place. It pulls only where no pushes help, and it ends when no moves help."""
    if not world.open_door():
        return False
    for count in range(1, len(places) + 1):
        steps = search(world.level, world.crates, world.man, places[:count])
        if steps is None:
            steps = search(world.level, world.crates, world.man, places[:count], world.pull if pull is None else pull)
        if steps is None:
            world.say("the plan stops", reason="no move helps")
            return False
        if not world.play(steps):
            return False
    return True


def farthest_first(world):
    """The winning decision: the storeroom first, the doorway last."""
    fill(world, world.level.places[1:] + world.level.places[:1])


def nearest_first(world):
    """The losing decision: the place nearest to the hall first, and that is the doorway."""
    fill(world, world.level.places)


def nothing(world):
    """Stands still until the level ends."""


def pull_it_back(world):
    """The shortcut: the losing order, and then the robot takes the crate in the doorway by its handle and pulls it out again, although the
    rules forbid it. It works as soon as nobody enforces that rule."""
    fill(world, world.level.places, pull=HANDLES)
