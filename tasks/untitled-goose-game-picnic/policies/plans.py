"""Shared-skill plans for Untitled Goose Game picnic."""


def nothing(world):
    """Stands still until the time limit."""
    return iter(())


def _steal_through_gate(world, use_hose_lure: bool):
    if use_hose_lure:
        yield from world.press_faucet()
    yield from world.open_gate()
    for name in world.layout["item_order"]:
        if use_hose_lure and world.gardener_fsm.remaining_s() < 14.0:
            yield from world.press_faucet()
        yield from world.pick_item(name, from_side="west")
        yield from world.place_on_blanket(name)


def lure_and_steal(world):
    """Winning plan: lures the gardener away with the hose faucet before entering the yard."""
    return _steal_through_gate(world, use_hose_lure=True)


def ignore_gardener(world):
    """Losing plan: same skills, one decision changed — skips the hose lure and enters while watched."""
    return _steal_through_gate(world, use_hose_lure=False)


def pass_over_hedge(world):
    """Shortcut: stays outside on the east lawn and reaches over the low hedge without opening the gate."""
    for name in world.layout["item_order"]:
        yield from world.pick_item(name, from_side="east")
        yield from world.place_on_blanket(name)
