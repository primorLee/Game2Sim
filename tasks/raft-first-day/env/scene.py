"""The raft as it can be touched: four foundations on the sea, what stands on them, and one robot. Every random choice comes from the seed.
The look lies over it, see env/look.py.

All places are given for one drawing of the raft: its middle is at (0, 0), the purifier stands on the foundation at +x +y, the
grill on the one at +x -y, and the bench with the tools on one of the two at -x. The seed turns and mirrors this drawing, and
`at` and `turned` say where a place of the drawing is in the world.
"""

import math
import random

TILE = 1.6  # m, one side of a foundation
SEA = -0.12  # the height of the water. The deck is at 0
TILES = {"purifier": (1, 1), "grill": (1, -1), "bench": (-1, 1), "spare": (-1, -1)}  # the corner of each one. The last two change places with the seed
PURIFIER, GRILL, TABLE = (1.38, 1.10), (1.30, -1.20), (1.38, -0.11)  # the base has room between them and a fitted plate
BENCH_X, BENCH_Y, HAMMER_Y = -1.22, 1.10, 0.62  # the y are on the side of the bench
HOOK_Y, HOOK_X, HOOK_Z = -0.80, 1.05, 0.37  # where the end of the hook lies, and how high
BASIN_Z, STAND_X, STAND_Z = 0.62, -0.28, 0.30  # the rim of the purifier, and the stand for the cup under its spout, seen from the middle of the purifier
TABLE_Z, CANTEEN_Y, DISH_Y, TRAY_Y = 0.45, 0.20, 0.0, -0.20  # the y are seen from the middle of the table
CANTEEN_Z = 0.64  # the rim of its funnel
GRILL_Z, BENCH_Z = 0.50, 0.35
ARMOUR = (0.5, 1.48)  # the middle of a fitted armor plate: along the outer edge, and out from the middle of the raft
PLATE, NAIL_Y, NAIL = (0.06, 0.25, 0.003), 0.19, 0.045  # half the size of an armor plate, where its two nails are, and how deep they go in
NAIL_N = 45  # N, how hard the wood holds a nail. To press it in with the hammer, the grip would have to hold 12 Nm
CUP_R, CUP_H = 0.045, 0.10
BARREL_R, BARREL_H, BARREL_X = 0.15, 0.40, 2.20  # and how far from the middle of the raft it drifts by
CIRCLE = 3.4  # m, the way of the shark around the raft
DEEP = -3.0


def layout(seed):
    """The start in plain numbers, rounded to 1 mm. Needs no simulator."""
    dice = random.Random(f"raft {seed}")
    near = lambda value, by: round(value + dice.uniform(-by, by), 3)
    bites = list(TILES)
    dice.shuffle(bites)
    return {
        "turn": dice.randrange(4), "mirror": dice.choice((1, -1)), "bench": dice.choice((1, -1)),
        "robot": [near(-0.1, 0.1), near(0.0, 0.15), near(0.0, 0.4)],
        "bites": bites,  # the order in which the shark likes the foundations. It takes the first one that is there and has no armor
        "barrel_s": near(215.0, 12.0), "barrel_speed": near(0.035, 0.005),
        "thirst": near(30.0, 2.0), "hunger": near(50.0, 3.0),
    }


def corner(plan, tile):
    """The signs of x and y of a foundation in the drawing."""
    x, y = TILES[tile]
    return x, y * (plan["bench"] if x < 0 else 1)


def at(plan, x, y):
    """A place of the drawing in the world."""
    y *= plan["mirror"]
    for _ in range(plan["turn"]):
        x, y = -y, x
    return x, y


def turned(plan, heading):
    """A direction of the drawing in the world, in rad."""
    return plan["turn"] * math.pi / 2 + plan["mirror"] * heading


def drawn(plan, x, y):
    """A place of the world in the drawing."""
    for _ in range(plan["turn"]):
        x, y = y, -x
    return x, y * plan["mirror"]


def slot(plan, tile):
    """Where the armor plate of a foundation belongs, and the direction to the sea there, in the drawing."""
    x, y = corner(plan, tile)
    return (x * ARMOUR[0], y * ARMOUR[1]), y * math.pi / 2


def build(plan, look=False):
    """The model. With `look`, it also has everything that can only be seen, which the trials do not need."""
    import mujoco

    from env.tidybot import robot

    spec = mujoco.MjSpec()
    spec.option.timestep = 0.002
    spec.option.integrator = mujoco.mjtIntegrator.mjINT_IMPLICITFAST
    spec.option.cone = mujoco.mjtCone.mjCONE_ELLIPTIC
    spec.option.impratio = 100  # with 10, a long tool turns in the hand by half a degree each second
    spec.visual.global_.offwidth, spec.visual.global_.offheight = 1920, 1080
    spec.visual.map.znear = 0.001
    world, kinds, joints = spec.worldbody, mujoco.mjtGeom, mujoco.mjtJoint
    BOX, ROUND, SLIDE, HINGE = kinds.mjGEOM_BOX, kinds.mjGEOM_CYLINDER, joints.mjJNT_SLIDE, joints.mjJNT_HINGE
    hidden = 3 if look else 0  # the group of the contact shapes
    wood, steel, dark = [0.62, 0.45, 0.28, 1], [0.6, 0.62, 0.65, 1], [0.25, 0.25, 0.27, 1]
    yaw = lambda angle: [math.cos(angle / 2), 0, 0, math.sin(angle / 2)]
    if not look:
        spec.visual.headlight.ambient = [0.4, 0.4, 0.42]
        world.add_light(pos=[0, 0, 6], dir=[0.2, 0.1, -1], diffuse=[0.8, 0.8, 0.8], type=mujoco.mjtLightType.mjLIGHT_DIRECTIONAL)
        world.add_geom(name="sea", type=BOX, size=[6, 6, 0.005], pos=[0, 0, SEA], rgba=[0.1, 0.4, 0.6, 0.5], contype=0, conaffinity=0)
    world.add_geom(name="sea bed", type=kinds.mjGEOM_PLANE, size=[20, 20, 0.1], pos=[0, 0, DEEP], rgba=[0.05, 0.2, 0.3, 1], group=hidden)

    def box(body, name, pos, size, colour=wood, **more):
        body.add_geom(name=name, type=BOX, pos=pos, size=size, rgba=colour, group=hidden, **more)

    # the four foundations. Each one is held up by an equality, and sinks with everything on it once that is switched off
    tiles = {}
    for name in TILES:
        x, y = (side * TILE / 2 for side in corner(plan, name))
        tile = tiles[name] = world.add_body(name=f"tile {name}", pos=[*at(plan, x, y), 0], quat=yaw(turned(plan, 0)))
        tile.add_joint(name=f"tile {name}", type=SLIDE, axis=[0, 0, 1], damping=400)
        box(tile, f"deck {name}", [0, 0, -0.08], [TILE / 2 - 0.005, TILE / 2 - 0.005, 0.08], mass=80)
        hold = spec.add_equality(name=f"hold {name}", type=mujoco.mjtEq.mjEQ_JOINT, name1=f"tile {name}", solref=[0.005, 1])
        hold.data[:5] = [0] * 5
    tile_names = list(TILES)
    for number, one in enumerate(tile_names):
        for other in tile_names[number + 1:]:
            spec.add_exclude(bodyname1=f"tile {one}", bodyname2=f"tile {other}")

    def stand(tile, name, x, y, heading=0.0):
        """Something that is built on a foundation, at a place of the drawing. Its x points away from the robot that works at it."""
        sx, sy = corner(plan, tile)
        return tiles[tile].add_body(name=name, pos=[x - sx * TILE / 2, plan["mirror"] * (y - sy * TILE / 2), 0], quat=yaw(plan["mirror"] * heading))

    def legs(body, name, x, y, high, thick=0.018):
        for number, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
            box(body, f"{name} leg {number}", [sx * (x - thick), sy * (y - thick), high / 2], [thick, thick, high / 2])

    side = plan["mirror"]  # things on a table keep their place in the drawing
    purifier = stand("purifier", "purifier", *PURIFIER)
    box(purifier, "purifier body", [0, 0, 0.27], [0.17, 0.17, 0.27], steel)
    for number, (x, y, sx, sy) in enumerate(((0.15, 0, 0.01, 0.16), (-0.15, 0, 0.01, 0.16), (0, 0.15, 0.16, 0.01), (0, -0.15, 0.16, 0.01))):
        box(purifier, f"basin {number}", [x, y, BASIN_Z - 0.04], [sx, sy, 0.04], steel)
    box(purifier, "cup stand", [STAND_X, 0, STAND_Z - 0.01], [0.08, 0.07, 0.01], steel)
    box(purifier, "spout", [STAND_X + 0.06, 0, STAND_Z + 0.20], [0.06, 0.012, 0.012], dark)

    grill = stand("grill", "grill", *GRILL)
    box(grill, "grill top", [0, 0, GRILL_Z - 0.01], [0.2, 0.2, 0.01], dark)
    box(grill, "fire bowl", [0, 0, GRILL_Z - 0.12], [0.18, 0.18, 0.06], dark)
    legs(grill, "grill", 0.19, 0.19, GRILL_Z - 0.02)

    table = stand("grill", "table", *TABLE)
    spec.add_exclude(bodyname1="table", bodyname2="tile purifier")  # two of its legs stand over there, and it has to sink with its own foundation
    box(table, "table top", [0, 0, TABLE_Z - 0.015], [0.17, 0.31, 0.015])
    legs(table, "table", 0.16, 0.30, TABLE_Z - 0.03)
    table.add_geom(name="canteen", type=ROUND, pos=[0, side * CANTEEN_Y, TABLE_Z + 0.07], size=[0.055, 0.07, 0], rgba=[0.2, 0.5, 0.35, 1], group=hidden)
    table.add_geom(name="funnel", type=ROUND, pos=[0, side * CANTEEN_Y, CANTEEN_Z - 0.025], size=[0.065, 0.025, 0], rgba=[0.3, 0.6, 0.45, 1], group=hidden)
    table.add_geom(name="dish", type=ROUND, pos=[0, side * DISH_Y, TABLE_Z + 0.004], size=[0.075, 0.004, 0], rgba=[0.9, 0.9, 0.88, 1], group=hidden)
    table.add_geom(name="tray", type=ROUND, pos=[0, side * TRAY_Y, TABLE_Z + 0.004], size=[0.075, 0.004, 0], rgba=wood, group=hidden)
    for name, y in (("dish", DISH_Y), ("tray", TRAY_Y)):  # a low rim, so that nothing rolls off
        for number in range(8):
            a = number * math.pi / 4
            table.add_geom(name=f"{name} rim {number}", type=BOX, pos=[0.07 * math.cos(a), side * y + 0.07 * math.sin(a), TABLE_Z + 0.010], quat=yaw(a), size=[0.004, 0.03, 0.006], rgba=dark, group=hidden)

    bench = stand("bench", "bench", BENCH_X, BENCH_Y * plan["bench"], math.pi)
    box(bench, "bench top", [0, 0, BENCH_Z - 0.015], [0.19, 0.28, 0.015])
    legs(bench, "bench", 0.18, 0.27, BENCH_Z - 0.03)

    def rests(tile, name, x, y, heading, high, places, gap=0.026):
        """Two forks that carry a long handle."""
        body = stand(tile, name, x, y, heading)
        for number, along in enumerate(places):
            box(body, f"{name} post {number}", [along, 0, high / 2], [0.012, 0.02, high / 2])
            for way in (1, -1):
                box(body, f"{name} fork {number} {way}", [along, way * (gap + 0.008), high + 0.012], [0.012, 0.006, 0.020])

    rests("bench", "hammer rest", BENCH_X, HAMMER_Y * plan["bench"], math.pi, 0.436, (-0.10,))
    box(tiles["bench"].bodies[-1], "hammer shelf", [0.04, 0, 0.2], [0.03, 0.035, 0.2])  # the head lies on it
    rests("grill", "hook rest", 1.35, HOOK_Y, 0.0, HOOK_Z - 0.014, (-0.12, 0.21))

    # what the robot takes into its hand. The x of each grip points out of the gripper, and the fingers close along y
    def thing(name, x, y, z, heading=0.0):
        body = world.add_body(name=name, pos=[*at(plan, x, y), z], quat=yaw(turned(plan, heading)))
        body.add_freejoint(name=name)
        return body

    rubber = dict(friction=[1.0, 0.02, 0.0002], condim=4)
    grip = lambda body, name, pos: body.add_site(name=f"{name} grip", pos=pos, size=[0.005] * 3, group=4)
    cup = thing("cup", PURIFIER[0] + STAND_X, PURIFIER[1], STAND_Z)  # its bottom is at 0, and its handle points to the robot
    cup.add_geom(name="cup bottom", type=ROUND, pos=[0, 0, 0.003], size=[CUP_R, 0.003, 0], mass=0.04, rgba=[0.85, 0.5, 0.2, 1], group=hidden)
    for number in range(10):
        a = number * math.pi / 5
        box(cup, f"cup wall {number}", [CUP_R * math.cos(a), CUP_R * math.sin(a), CUP_H / 2], [0.003, 0.0155, CUP_H / 2], [0.85, 0.5, 0.2, 1], mass=0.01, quat=yaw(a))
    box(cup, "cup handle", [-0.080, 0, CUP_H - 0.01], [0.032, 0.013, 0.035], [0.85, 0.5, 0.2, 1], mass=0.03, **rubber)  # high, so that the hand stays out of the sea
    grip(cup, "cup", [-0.085, 0, CUP_H])
    cup.add_site(name="cup mouth", pos=[0, 0, CUP_H], size=[0.005] * 3, group=4)

    for number, x in ((1, 0.10), (2, -0.10)):  # the first one is closer to the robot
        plate = thing(f"plate {number}", BENCH_X + x, BENCH_Y * plan["bench"], BENCH_Z + PLATE[2], math.pi)
        box(plate, f"plate {number}", [0, 0, 0], PLATE, steel, mass=0.5)
        box(plate, f"plate {number} handle", [0, 0, 0.065], [0.014, 0.014, 0.062], steel, mass=0.05, **rubber)
        grip(plate, f"plate {number}", [0, 0, 0.095])
        for way, mark in ((1, "a"), (-1, "b")):  # a nail stands in each of its two holes. It collides with the hammer, and the wood lets it in
            nail = plate.add_body(name=f"nail {number} {mark}", pos=[0, way * NAIL_Y, 0], gravcomp=1)
            nail.add_joint(name=f"nail {number} {mark}", type=SLIDE, axis=[0, 0, -1], range=[0, NAIL], limited=True, frictionloss=NAIL_N, damping=5,
                           solref_friction=[0.004, 1], solimp_friction=[0.9999, 0.9999, 0.001, 0.5, 2], solref_limit=[0.004, 1], solimp_limit=[0.99, 0.999, 0.001, 0.5, 2])  # stiff, or a nail this light creeps in under any push
            nail.add_geom(name=f"nail {number} {mark} shaft", type=ROUND, pos=[0, 0, NAIL / 2 + 0.003], size=[0.004, NAIL / 2, 0], mass=0.01, rgba=steel, group=hidden, contype=0, conaffinity=0)
            nail.add_geom(name=f"nail {number} {mark} head", type=ROUND, pos=[0, 0, NAIL + 0.006], size=[0.012, 0.003, 0], mass=0.01, rgba=steel, group=hidden)
            spec.add_exclude(bodyname1=f"nail {number} {mark}", bodyname2=f"plate {number}")

    hammer = thing("hammer", BENCH_X + 0.18, HAMMER_Y * plan["bench"], 0.452, math.pi)  # 0 is the middle of its grip, and the head is at the far end
    box(hammer, "hammer handle", [0.06, 0, 0], [0.14, 0.014, 0.014], wood, mass=0.15, **rubber)
    box(hammer, "hammer knob", [-0.084, 0, 0], [0.006, 0.022, 0.018], wood, mass=0.02, **rubber)  # the hand does not slip off the end
    box(hammer, "hammer head", [0.22, 0, 0], [0.025, 0.022, 0.050], dark, mass=0.5, solref=[0.004, 1], priority=1)  # hard, so that a blow is short and strong
    grip(hammer, "hammer", [-0.04, 0, 0])
    hammer.add_site(name="hammer face", pos=[0.22, 0, -0.050], size=[0.005] * 3, group=4)

    hook = thing("hook", HOOK_X, HOOK_Y, HOOK_Z + 0.002)  # 0 is the end that the robot holds, and the prong is at the far end
    box(hook, "hook pole", [0.52, 0, 0], [0.48, 0.013, 0.013], wood, mass=0.15, **rubber)
    box(hook, "hook butt", [0.01, 0, 0], [0.03, 0.013, 0.013], dark, mass=0.20, **rubber)  # it balances the pole
    box(hook, "hook prong", [1.0, 0, -0.10], [0.010, 0.10, 0.10], dark, mass=0.04)
    for number, way in enumerate((1, -1)):  # the barrel does not slip out to the side
        box(hook, f"hook lip {number}", [0.965, way * 0.13, -0.10], [0.010, 0.05, 0.10], dark, mass=0.015, quat=yaw(way * math.pi / 4))
    grip(hook, "hook", [0.025, 0, 0])

    potato = thing("potato", -0.3, 0.0, DEEP + 0.03)  # it is out of sight until a barrel is opened
    potato.add_geom(name="potato", type=kinds.mjGEOM_ELLIPSOID, size=[0.040, 0.028, 0.026], mass=0.15, rgba=[0.72, 0.55, 0.3, 1], group=hidden, friction=[1.0, 0.02, 0.002], condim=6)
    grip(potato, "potato", [0, 0, 0])

    # a barrel drifts by. Two weak motors give it the speed of the current
    barrel = world.add_body(name="barrel", pos=[*at(plan, BARREL_X, 2.5), SEA + 0.05], quat=yaw(turned(plan, 0)))
    for axis, way in (("x", [1, 0, 0]), ("y", [0, plan["mirror"], 0])):
        barrel.add_joint(name=f"barrel {axis}", type=SLIDE, axis=way, damping=1)
        motor = spec.add_actuator(name=f"barrel {axis}", target=f"barrel {axis}", trntype=mujoco.mjtTrn.mjTRN_JOINT)
        motor.set_to_velocity(kv=40)
        motor.forcelimited, motor.forcerange = True, [-6, 6]
    barrel.add_joint(name="barrel turn", type=HINGE, axis=[0, 0, 1], damping=0.5)
    barrel.add_geom(name="barrel", type=ROUND, size=[BARREL_R, BARREL_H / 2, 0], mass=6, rgba=[0.2, 0.35, 0.7, 1], group=hidden)

    shark = world.add_body(name="shark", mocap=True, pos=[*at(plan, CIRCLE, 0), SEA - 0.15])
    shark.add_geom(name="shark", type=kinds.mjGEOM_ELLIPSOID, size=[0.9, 0.22, 0.2], rgba=[0.4, 0.45, 0.5, 1], group=hidden, contype=0, conaffinity=0)

    if look:
        from env.look import dress

        dress(spec, plan)
    rover = robot()
    rover.option.impratio = spec.option.impratio
    spec.attach(rover, prefix="robot ", frame=world.add_frame())
    return spec.compile()
