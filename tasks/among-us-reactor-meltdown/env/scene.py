"""One deck of the ship as it can be touched, and four Hello Robot Stretch 3. Every random choice comes from the seed.
The look lies over it, see env/ship.py.

The reactor is in the hall at the left end, and everybody starts in the hall at the right end. Two rooms
lie between the halls, one above the other. Each room has a door to each hall, and no door to the other
room. So nobody can see from one room into the other.
"""

import math
import os
import random
from pathlib import Path

WALL_Y, LEFT, RIGHT = 3.0, -3.0, 12.0
ROOMS = (4.0, 9.0)  # the two rooms lie between these x
DOOR = (0.5, 1.8)  # each door lies between these distances from the middle of the ship
THICK = 0.06  # half the thickness of an inner wall
# the inner walls: from x, to x, from y, to y
WALLS = [(ROOMS[0], ROOMS[1], -THICK, THICK)] + [
    (x - THICK, x + THICK, *sorted((side * low, side * high))) for x in ROOMS for side in (1, -1) for low, high in ((0, DOOR[0]), (DOOR[1], WALL_Y))]
CORE = (-2.55, 0.0, 0.4)  # the reactor: x, y, radius
WINDOW = RIGHT + 0.6  # a counter stands at the right end, and the window is behind it
# what stands on the floor, out of the way of the robots: from x, y, to x, y, and its height
FURNITURE = {name: (x0, min(side * y0, side * y1), x1, max(side * y0, side * y1), high) for name, side, x0, y0, x1, y1, high in (
    ("tank upper", 1, -2.95, 2.40, -2.41, 2.94, 1.25), ("tank lower", -1, -2.95, 2.40, -2.41, 2.94, 1.25),
    ("case upper", 1, 3.32, 2.42, 3.86, 2.94, 0.72), ("case lower", -1, 3.32, 2.42, 3.86, 2.94, 0.72),
    ("rack upper", 1, 5.96, 2.68, 6.54, 3.0, 1.26), ("rack lower", -1, 5.96, 2.68, 6.54, 3.0, 1.26),
    ("bench upper", 1, 9.5, 2.58, 11.6, 2.96, 0.46), ("bench lower", -1, 9.5, 2.58, 11.6, 2.96, 0.46))}
PLATE_Z, TRAVEL = 1.0, 0.02  # height of a hand scanner, and how far its plate and the buttons move
SWIPE = 0.30  # length of the card reader
BUTTONS = (0.82, 1.0, 1.18)  # heights of the three buttons
CREW = {"red": (0.85, 0.12, 0.12, 1), "blue": (0.12, 0.3, 0.9, 1)}
OTHERS = {"green": (0.1, 0.7, 0.25, 1), "yellow": (0.95, 0.85, 0.15, 1)}
ROBOTS = {**CREW, **OTHERS}
SIDE = {"upper": 1, "lower": -1}
TASKS = {"card": "upper", "buttons": "upper", "breaker": "lower", "garbage": "lower"}  # and the wall each one is on
MODEL = Path(os.environ.get("STRETCH_XML") or Path(__file__).parent.parent / "downloads/mujoco_menagerie/hello_robot_stretch_3/stretch.xml")


def layout(seed):
    """The start in plain numbers, rounded to 1 mm. Needs no simulator."""
    dice = random.Random(f"layout {seed}")
    at = lambda low, high: round(dice.uniform(low, high), 3)
    stations = {}
    for wall in SIDE:  # which task is closer to the reactor differs from seed to seed
        names = [name for name, side in TASKS.items() if side == wall]
        dice.shuffle(names)
        stations.update(zip(names, (at(4.7, 5.3), at(7.2, 7.9))))
    spots = [(10.0, 0.9), (10.0, -0.9), (11.2, 0.9), (11.2, -0.9)]
    order = list(CREW)
    dice.shuffle(order)
    others = list(OTHERS)
    dice.shuffle(others)
    return {
        "scanners": {wall: at(-1.4, 0.4) for wall in SIDE},
        "stations": {name: stations[name] for name in TASKS},
        "robots": {name: [round(x + dice.uniform(-0.1, 0.1), 3), round(y + dice.uniform(-0.15, 0.15), 3), at(2.9, 3.4)] for name, (x, y) in zip(order + others, spots)},
        "impostor": dice.choice(list(OTHERS)),
        "first_room": dice.choice(list(SIDE)),
        "sabotage_s": at(45.0, 70.0),
    }


def build(plan, look=False):
    """The model. With `look`, it also has everything that can only be seen, which the trials do not need."""
    import mujoco

    spec = mujoco.MjSpec()
    spec.option.timestep = 0.002
    spec.option.integrator = mujoco.mjtIntegrator.mjINT_IMPLICITFAST
    spec.option.cone = mujoco.mjtCone.mjCONE_ELLIPTIC
    spec.option.impratio = 10
    spec.visual.global_.offwidth, spec.visual.global_.offheight = 1920, 1080
    spec.visual.map.znear = 0.001  # times the size of the scene, so that a wrist camera sees what is 2 cm away
    world, box, slide, hinge = spec.worldbody, mujoco.mjtGeom.mjGEOM_BOX, mujoco.mjtJoint.mjJNT_SLIDE, mujoco.mjtJoint.mjJNT_HINGE
    hidden = 3 if look else 0  # the group of the contact shapes
    if not look:
        spec.visual.headlight.ambient = [0.35, 0.35, 0.38]
        world.add_light(pos=[4.5, 0, 6], dir=[0, 0, -1], diffuse=[0.8, 0.8, 0.8], type=mujoco.mjtLightType.mjLIGHT_DIRECTIONAL)
    grey, middle, tall = [0.5, 0.53, 0.58, 1], (LEFT + WINDOW) / 2, 1.25

    def solid(name, low, high, colour=grey):
        low, high = [(a + b) / 2 for a, b in zip(low, high)], [(b - a) / 2 for a, b in zip(low, high)]
        world.add_geom(name=name, type=box, pos=low, size=high, rgba=colour, group=hidden)

    world.add_geom(name="floor", type=mujoco.mjtGeom.mjGEOM_PLANE, size=[10, 6, 0.1], pos=[middle, 0, 0], rgba=[0.32, 0.34, 0.38, 1], group=hidden)
    for number, (x0, x1, y0, y1) in enumerate(WALLS):
        solid(f"inner wall {number}", (x0, y0, 0), (x1, y1, 2 * tall))
    solid("wall left", (LEFT - 0.5, -WALL_Y, 0), (LEFT, WALL_Y, 2 * tall))
    solid("wall right", (WINDOW, -WALL_Y, 0), (WINDOW + 0.5, WALL_Y, 2 * tall))
    solid("counter", (RIGHT, -WALL_Y, 0), (WINDOW, WALL_Y, 1.0))
    for name, (x0, y0, x1, y1, high) in FURNITURE.items():
        if name.startswith("tank"):
            world.add_geom(name=name, type=mujoco.mjtGeom.mjGEOM_CYLINDER, size=[(x1 - x0) / 2, high / 2, 0], pos=[(x0 + x1) / 2, (y0 + y1) / 2, high / 2], rgba=grey, group=hidden)
        else:
            solid(name, (x0, y0, 0), (x1, y1, high))
    world.add_geom(name="core", type=mujoco.mjtGeom.mjGEOM_CYLINDER, size=[CORE[2], 0.68, 0], pos=[*CORE[:2], 0.68], rgba=[0.2, 0.75, 0.85, 1], group=hidden)

    def thing(name, x, side, z, out, joint, size, colour, at=(0, 0, 0), mass=0.2):
        """A part of a wall panel that moves on one joint. `out` is how far its joint sits in front of the wall."""
        body = world.add_body(name=name, pos=[x, side * (WALL_Y - out), z], gravcomp=1)  # so that no lever falls by itself
        body.add_joint(name=name, limited=True, **joint)
        body.add_geom(name=name, type=box, size=size, pos=at, mass=mass, rgba=colour, group=hidden)

    for wall, side in SIDE.items():
        solid(f"wall {wall}", (LEFT, min(side * WALL_Y, side * (WALL_Y + 0.5)), 0), (WINDOW, max(side * WALL_Y, side * (WALL_Y + 0.5)), 2 * tall), [*grey[:3], 1 if side > 0 else 0.25])
        thing(f"plate {wall}", plan["scanners"][wall], side, PLATE_Z, 0.035, dict(type=slide, axis=[0, side, 0], range=[0, TRAVEL], stiffness=400, damping=20),
              [0.11, 0.012, 0.14], [0.95, 0.75, 0.1, 1], mass=0.3)
    for name, wall in TASKS.items():
        x, side = plan["stations"][name], SIDE[wall]
        ahead = -side  # the way a robot faces at this wall, along x
        if name == "card":  # the card runs in the slot of the reader and slides back by a weak spring
            thing("card", x - ahead * SWIPE / 2, side, 1.0, 0.06, dict(type=slide, axis=[ahead, 0, 0], range=[0, SWIPE], stiffness=4, damping=8, frictionloss=0.3),
                  [0.008, 0.045, 0.05], [0.95, 0.95, 0.95, 1], mass=0.05)
        elif name == "buttons":
            for number, z in enumerate(BUTTONS, 1):
                thing(f"button {number}", x, side, z, 0.035, dict(type=slide, axis=[0, side, 0], range=[0, TRAVEL], stiffness=300, damping=15),
                      [0.055, 0.012, 0.055], [0.2, 0.55, 0.95, 1], mass=0.05)
        else:  # a lever that points into the room and is pulled down. The one of the garbage chute comes up again
            stay = dict(stiffness=0, damping=0.3, frictionloss=0.4) if name == "breaker" else dict(stiffness=0.3, springref=-60, damping=0.15, frictionloss=0.05)
            thing(name, x, side, 1.05, 0.02, dict(type=hinge, axis=[side, 0, 0], range=[0, 70], **stay),
                  [0.05, 0.11, 0.01], [0.9, 0.45, 0.1, 1], at=(0, -side * 0.11, 0), mass=0.05)
    if look:
        from env.ship import dress

        dress(spec, plan)
    for name, colour in ROBOTS.items():
        robot = mujoco.MjSpec.from_file(str(MODEL))
        robot.option.noslip_iterations = 0  # only a grasp needs them, and nothing is grasped here
        for key in list(robot.keys):
            robot.delete(key)
        for side in ("left", "right"):  # the model stops at 0.1 m/s. Hello Robot allows 0.3 m/s, see RULES.md
            robot.actuator(f"{side}_wheel_vel").ctrlrange = [-18, 18]
        if not look:
            robot.body("base_link").add_geom(type=box, size=[0.14, 0.14, 0.05], pos=[-0.07, 0, 1.5], rgba=colour, contype=0, conaffinity=0, mass=0)
        x, y, turn = plan["robots"][name]
        frame = world.add_frame(pos=[x, y, 0], quat=[math.cos(turn / 2), 0, 0, math.sin(turn / 2)])
        spec.attach(robot, prefix=f"{name} ", frame=frame)
        if look:
            from env.ship import hat

            hat(spec, f"{name} base_link", name)
    return spec.compile()
