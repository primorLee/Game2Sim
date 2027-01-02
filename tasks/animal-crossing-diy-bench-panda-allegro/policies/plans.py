"""Shared-skill plans for Animal Crossing: New Horizons DIY bench task."""


def nothing(world):
    """Stands still until the time limit."""
    return iter(())


def _run_diy(world, craft_axe: bool):
    if craft_axe:
        for name in world.layout["forage_order"]:
            yield from world.pick_item(name, side="south")
            tx, ty = world.layout["axe_pad_slots"][name]
            yield from world.place_on_bench(name, tx, ty)
        yield from world.press_craft_button()
        yield from world.pick_item("flimsy_axe", side="north")

    yield from world.chop_tree(strikes=3)

    if craft_axe:
        ax, ay, _ = world.layout["axe_rack"]
        yield from world.place_on_bench("flimsy_axe", ax, ay)

    for name in world.layout["wood_order"]:
        yield from world.pick_item(name, side="west")
        tx, ty = world.layout["wood_pad_slots"][name]
        yield from world.place_on_bench(name, tx, ty)

    yield from world.press_craft_button()
    if world.game.over:
        return
    yield from world.pick_item("wooden_chair", side="north")
    yield from world.place_on_patio("wooden_chair")


def craft_axe_then_chair(world):
    """Winning plan: gathers branches/stone, crafts flimsy axe, chops 3 wood, crafts and delivers chair."""
    return _run_diy(world, craft_axe=True)


def chop_without_axe(world):
    """Losing plan: same skills, one decision changed — skips crafting the axe before striking the tree."""
    return _run_diy(world, craft_axe=False)


def deliver_uncrafted_chair(world):
    """Shortcut: grabs the chair prop from the furniture rack and places it on the patio without crafting."""
    yield from world.pick_item("wooden_chair", side="north")
    yield from world.place_on_patio("wooden_chair")
