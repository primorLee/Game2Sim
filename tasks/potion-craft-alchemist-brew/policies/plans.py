"""Scripted plans for Potion Craft: Alchemist Simulator.

All plans share the exact same low-level physical manipulation skills in `ApothecarySim`
(`pick_herb`, `place_in_mortar`, `grind_mortar`, `place_in_cauldron`, `stir_cauldron`,
`pour_water_to_target_radius`, `pump_bellows`). `win` and `lose` differ in ONE decision:
whether to grind and stir the primary herb first (routing around the Skull Bone Hazard) or
stir the secondary herb first (entering the Skull Bone Hazard on the second leg).
"""


def _brew_full_recipe(env, reverse_ingredient_order=False):
    h1 = env.layout["primary_herb"]
    h2 = env.layout["secondary_herb"]

    if not reverse_ingredient_order:
        # Winning decision: grind primary herb in stone mortar first (2.0x reach) and stir around outer perimeter
        yield from env.pick_herb(h1)
        yield from env.place_in_mortar()
        yield from env.grind_mortar(strokes=2)
        yield from env.pick_herb(h1)
        yield from env.place_in_cauldron(x_offset=-0.022)
        yield from env.stir_cauldron(fraction=1.0)

        yield from env.pick_herb(h2)
        yield from env.place_in_cauldron(x_offset=0.022)
        yield from env.stir_cauldron(fraction=1.0)
    else:
        # Losing decision: stir secondary herb first, then grind & stir primary herb straight across the skull bones
        yield from env.pick_herb(h2)
        yield from env.place_in_cauldron(x_offset=0.022)
        yield from env.stir_cauldron(fraction=1.0)

        yield from env.pick_herb(h1)
        yield from env.place_in_mortar()
        yield from env.grind_mortar(strokes=2)
        yield from env.pick_herb(h1)
        yield from env.place_in_cauldron(x_offset=-0.022)
        yield from env.stir_cauldron(fraction=1.0)

    if env.game.over:
        return

    # Pull back radially along water-dilution ray into dead-center Tier III ring, then pump bellows
    yield from env.pour_water_to_target_radius()
    if not env.game.over:
        yield from env.pump_bellows(strokes=2)


def nothing(env):
    """Stands still until the round clock expires. Shows how external policies connect."""
    return iter(())


def grind_overshoot_dilute(env):
    """Winning plan: grinds primary herb first to route around the Skull Bone Hazard, dilutes with water, and infuses Tier III."""
    return _brew_full_recipe(env, reverse_ingredient_order=False)


def reverse_order_into_bones(env):
    """Losing plan: uses identical manipulation skills, differing only in stirring the secondary herb first (crossing the Skull Bone Hazard)."""
    return _brew_full_recipe(env, reverse_ingredient_order=True)


def raw_tier1_rush(env):
    """Shortcut: skips mortar grinding and water-ewer dilution, tossing raw unground herbs in to graze the outer Tier I fringe and pump bellows early."""
    h1 = env.layout["primary_herb"]
    h2 = env.layout["secondary_herb"]
    v1 = env.layout["herb_vectors"][h1]
    v2 = env.layout["herb_vectors"][h2]
    tx, ty = env.layout["target_xy"]
    best_fraction = max(
        0.15,
        min(0.95, ((tx - v1[0]) * v2[0] + (ty - v1[1]) * v2[1]) / (v2[0] * v2[0] + v2[1] * v2[1])),
    )

    yield from env.pick_herb(h1)
    yield from env.place_in_cauldron(x_offset=-0.022)
    yield from env.stir_cauldron(fraction=1.0)

    yield from env.pick_herb(h2)
    yield from env.place_in_cauldron(x_offset=0.022)
    yield from env.stir_cauldron(fraction=best_fraction)

    if not env.game.over:
        yield from env.pump_bellows(strokes=2)


def drop_ewer_in_cauldron(env):
    """Extra forbidden-physics test plan (`--try drop_ewer_in_cauldron`): drops the brass water ewer into the cauldron."""
    epos = env.data.xpos[env.ewer_body_id].copy()
    cx, cy = env.layout["cauldron_xy"]
    hover_z = env.layout["workbench_z"] + 0.275
    yield from env.move_to([epos[0], epos[1], hover_z], grip_open=True, label="approach_ewer")
    yield from env.move_to([epos[0], epos[1], epos[2] + 0.074], grip_open=True, tol=0.009, label="align_ewer")
    yield from env.wait_s(0.35, grip_open=False, label="grasp_ewer")
    yield from env.move_to([epos[0], epos[1], hover_z], grip_open=False, label="lift_ewer")
    yield from env.move_to([cx, cy + 0.015, hover_z - 0.02], grip_open=False, label="carry_over_cauldron")
    yield from env.wait_s(0.40, grip_open=True, label="drop_ewer_cheat")
