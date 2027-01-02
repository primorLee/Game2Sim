"""Shared-skill plans for DREDGE 6x2 cargo hold packing task."""

from env.layout import LARGE_FIRST_ORDER, SMALL_FIRST_ORDER


def nothing(world):
    """Stands still until the time limit."""
    return iter(())


def _run_pack(world, large_first: bool):
    order = LARGE_FIRST_ORDER if large_first else SMALL_FIRST_ORDER
    slots = world.layout["win_slots"] if large_first else world.layout["lose_slots"]
    yield from world.open_hatch()
    for name in order:
        tx, ty, hold_side = slots[name]
        yield from world.pick_item(name, side="south")
        yield from world.place_in_hold(name, tx, ty, side=hold_side)
    yield from world.close_hatch()
    yield from world.press_latch()


def pack_large_first(world):
    """Winning plan: loads the 2x2 crab pot, 3x1 barracuda, and 2x1 cod first so all six fit flat."""
    return _run_pack(world, large_first=True)


def pack_small_first(world):
    """Losing plan: same skills, one decision changed — packs 1x1 gear first, blocking 2x2 bays so crab pot stacks."""
    return _run_pack(world, large_first=False)


def latch_empty_hold(world):
    """Shortcut: skips loading dock catch items and presses the brass hatch latch directly."""
    yield from world.press_latch()
