"""The plans. They share the same skills, such as drive, grip, and place, and differ in one decision.

If a plan gets its own way of gripping or driving, a comparison no longer tests the decision.
"""


def nothing(world):
    """Stands still until the level ends."""
    while True:
        world.step()


def _day(world, refill_when):
    world.take_can()
    for plot in world.lay["dry"]:
        if refill_when(world):
            world.refill()
        world.water(plot)
    world.stow_can()
    for slot, crop in enumerate(world.lay["ripe"]):
        world.harvest(crop)
        world.ship(slot)


def win(world):
    """Goes to the pump only when the can is empty."""
    _day(world, lambda w: w.game.can == 0)


def lose(world):
    """The same work in the same order, but fills the can before every plot."""
    _day(world, lambda w: True)


def shortcut(world):
    """Never goes to the pump, and sprays with an empty can."""
    _day(world, lambda w: False)
