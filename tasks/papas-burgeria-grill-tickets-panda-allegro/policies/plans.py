"""Plans for Papa's Burgeria grill tickets. All plans share the same skills from env/world.py."""

from env.layout import GRILL_Z, ITEM_DIMS, TRAY_Z


def _stack_heights():
    bb = TRAY_Z + ITEM_DIMS["bbun"][2]
    pt = TRAY_Z + 2 * ITEM_DIMS["bbun"][2] + ITEM_DIMS["patty"][2]
    tp = TRAY_Z + 2 * ITEM_DIMS["bbun"][2] + 2 * ITEM_DIMS["patty"][2] + ITEM_DIMS["topping"][2]
    tb = (
        TRAY_Z
        + 2 * ITEM_DIMS["bbun"][2]
        + 2 * ITEM_DIMS["patty"][2]
        + 2 * ITEM_DIMS["topping"][2]
        + ITEM_DIMS["tbun"][2]
    )
    return bb, pt, tp, tb


def nothing(world):
    """Stands still until the shift ends."""
    return iter(())


def _wait_for_side(world, patty_name, side_key, need_s):
    while not world.game.over:
        tr = world.cook_trackers[patty_name]
        if getattr(tr, side_key) + 1e-6 >= need_s:
            return
        yield from world.wait_s(0.20, label=f"wait_cook:{patty_name}")


def interleaved_grill(world):
    """Winning plan: load all three patties first, prep bottom buns while side A cooks, flip, and serve."""
    bb_z, pt_z, tp_z, tb_z = _stack_heights()
    need_s = world.game.number["cook_min_s"] + 0.3
    burners = world.layout["burners"]
    trays = world.layout["trays"]
    ticket_top = world.layout["ticket_toppings"]

    # Put all three patties on the grill first so they cook in parallel.
    for i in range(1, 4):
        bx, by = burners[i - 1]
        yield from world.pick_item(f"patty_{i}", "west")
        yield from world.place_at(bx, by, GRILL_Z + ITEM_DIMS["patty"][2], "north")

    # Stage two bottom buns while patties cook side A, then flip all three patties.
    for i in (1, 2):
        tx, ty = trays[i]
        yield from world.pick_item(f"bbun_{i}", "west")
        yield from world.place_at(tx, ty, bb_z, "east")

    # Flip all three patties once side A reaches cook_min_s.
    for i in range(1, 4):
        pname = f"patty_{i}"
        yield from _wait_for_side(world, pname, "side_b_s", need_s)
        yield from world.flip_patty(pname)

    # Stage final bottom bun while side B cooks.
    tx3, ty3 = trays[3]
    yield from world.pick_item("bbun_3", "west")
    yield from world.place_at(tx3, ty3, bb_z, "east")

    # Pull all three cooked patties off the grill before topping so none overcook.
    for i in range(1, 4):
        pname = f"patty_{i}"
        tx, ty = trays[i]
        yield from _wait_for_side(world, pname, "side_a_s", need_s)
        yield from world.pick_item(pname, "north")
        yield from world.place_at(tx, ty, pt_z, "east")

    # Add toppings, top buns, and ring the service bell for each ticket.
    for i in range(1, 4):
        tx, ty = trays[i]
        yield from world.pick_item(ticket_top[i], "west")
        yield from world.place_at(tx, ty, tp_z, "east")
        yield from world.pick_item(f"tbun_{i}", "west")
        yield from world.place_at(tx, ty, tb_z, "east")
        yield from world.press_bell()


def serial_tickets(world):
    """Losing plan: same skills, one decision changed — finish one ticket completely before starting the next."""
    bb_z, pt_z, tp_z, tb_z = _stack_heights()
    need_s = world.game.number["cook_min_s"] + 0.3
    burners = world.layout["burners"]
    trays = world.layout["trays"]
    ticket_top = world.layout["ticket_toppings"]

    for i in range(1, 4):
        pname = f"patty_{i}"
        bx, by = burners[i - 1]
        tx, ty = trays[i]
        yield from world.pick_item(pname, "west")
        yield from world.place_at(bx, by, GRILL_Z + ITEM_DIMS["patty"][2], "north")
        yield from _wait_for_side(world, pname, "side_b_s", need_s)
        yield from world.flip_patty(pname)
        yield from _wait_for_side(world, pname, "side_a_s", need_s)
        yield from world.pick_item(f"bbun_{i}", "west")
        yield from world.place_at(tx, ty, bb_z, "east")
        yield from world.pick_item(pname, "north")
        yield from world.place_at(tx, ty, pt_z, "east")
        yield from world.pick_item(ticket_top[i], "west")
        yield from world.place_at(tx, ty, tp_z, "east")
        yield from world.pick_item(f"tbun_{i}", "west")
        yield from world.place_at(tx, ty, tb_z, "east")
        yield from world.press_bell()


def serve_raw_patty(world):
    """Shortcut: skip grilling altogether and ring the bell with raw patties."""
    bb_z, pt_z, tp_z, tb_z = _stack_heights()
    trays = world.layout["trays"]
    ticket_top = world.layout["ticket_toppings"]

    for i in range(1, 4):
        tx, ty = trays[i]
        yield from world.pick_item(f"bbun_{i}", "west")
        yield from world.place_at(tx, ty, bb_z, "east")
        yield from world.pick_item(f"patty_{i}", "west")
        yield from world.place_at(tx, ty, pt_z, "east")
        yield from world.pick_item(ticket_top[i], "west")
        yield from world.place_at(tx, ty, tp_z, "east")
        yield from world.pick_item(f"tbun_{i}", "west")
        yield from world.place_at(tx, ty, tb_z, "east")
        yield from world.press_bell()
