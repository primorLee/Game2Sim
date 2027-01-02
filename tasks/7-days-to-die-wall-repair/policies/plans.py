"""The plans. They share the same jobs and skills, and differ in one decision: how much wood to load at once.

If a plan gets its own way of gripping or driving, a comparison no longer tests the decision.
A plan gets the running world. These plans read the true state: where things are, and what each block lacks.
"""


def nothing(world):
    """Stands still until the level ends."""
    while True:
        world.step()


def _evening(world, panels):
    for k in range(len(world.lay["damaged"])):
        world.fetch(panels(k))
        world.repair(k)


def win(world):
    """Loads the wood for all blocks at once."""
    _evening(world, lambda k: len(world.lay["damaged"]) if k == 0 else 0)


def lose(world):
    """The same work in the same order, but goes back to the store for one panel before every block."""
    _evening(world, lambda k: 1)


def shortcut(world):
    """Loads no wood and strikes every block."""
    _evening(world, lambda k: 0)
