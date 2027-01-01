"""Builds the MuJoCo model of the table: a board with cells, loose pieces of track, three cars with motors, a lever, and a Franka Emika Panda."""

import math
from pathlib import Path

import mujoco

from env import layout as lay
from env.shape import rails

ROBOT = Path(__file__).resolve().parent.parent / "downloads" / "franka_emika_panda" / "panda.xml"
STEP_S = 0.002
GRIP_FORCE = 40.0  # N on both fingers together. The data sheet of the hand allows 70 N for as long as one likes
GRIP_STIFF = 6000.0
PIECE_MASS, CAR_MASS = 0.030, 0.056  # kg. Four balls of steel add 4 g to a car
BALL_R = 0.0032
ROLLERS = ((0.015, 0.0036), (0.015, -0.0036), (-0.015, 0.0036), (-0.015, -0.0036))  # where the balls sit under a car
PULL, EAGER = 0.15, 3.0  # N, the most a car pulls, and N per m/s, how hard its motor corrects its speed
BOARD = (0.215, 0.675, -0.625, 0.175)  # the edges of the board on the table
TRAY = (0.140, 0.525, 0.206, 0.594)
BEAD = (0.001, 0.0038)  # half the width and half the height of the strips between the cells. They end 0.4 mm below the track, so that a car rolls over the gap
LEVER_UP, LEVER_LONG, LEVER_ON, LEVER_END = 0.030, 0.085, math.radians(28), math.radians(36)  # the axis, the handle, and where it switches and stops
ENGINE = (0.040, 0.0115, 0.014)
BOX, BALL, ROD = mujoco.mjtGeom.mjGEOM_BOX, mujoco.mjtGeom.mjGEOM_SPHERE, mujoco.mjtGeom.mjGEOM_CYLINDER
WOOD, DARK, BRASS = (0.72, 0.54, 0.33, 1), (0.36, 0.25, 0.15, 1), (0.80, 0.62, 0.28, 1)
PAINT = {1: (0.70, 0.13, 0.10, 1), 2: (0.12, 0.30, 0.55, 1), 3: (0.85, 0.62, 0.10, 1)}
# who touches whom: rails are only for bogies and for the robot, so that the wheels of a car never catch on them
RAILS, BOGIES, HAND = {"contype": 2, "conaffinity": 0}, {"contype": 0, "conaffinity": 2}, {"contype": 1, "conaffinity": 3}


def robot_spec(seen):
    """The Panda. A trial needs only its contact shapes, so the 33 MB that are only seen are left out unless somebody looks."""
    robot = mujoco.MjSpec.from_file(str(ROBOT))
    for geom in list(robot.geoms):
        if not seen and geom.classname.name == "visual":
            robot.delete(geom)
            continue
        if geom.classname.name != "visual":
            geom.contype, geom.conaffinity = HAND["contype"], HAND["conaffinity"]
        if geom.type == BOX:  # the pads of the fingers
            geom.friction, geom.solref, geom.priority = [1.2, 0.01, 0.0005], [0.004, 1], 1
    if not seen:
        used = {geom.meshname for geom in robot.geoms if geom.meshname}
        for mesh in list(robot.meshes):
            if mesh.name not in used:
                robot.delete(mesh)
    for light in list(robot.lights):
        robot.delete(light)
    for body in robot.bodies:  # the controller of the real arm holds up its weight too
        if body.name != "world":
            body.gravcomp = 1.0
    grip = robot.actuator("actuator8")  # the model closes the hand with about 1 N on a thin thing, and the real hand with up to 70 N
    grip.gainprm[0], grip.biasprm[1], grip.biasprm[2] = GRIP_STIFF * 0.04 / 255, -GRIP_STIFF, -60.0
    grip.forcerange = [-GRIP_FORCE, GRIP_FORCE]
    hand = robot.body("hand")
    hand.add_geom(name="wrist camera", type=BOX, pos=[0.058, 0, 0.030], size=[0.012, 0.045, 0.012], mass=0.07, rgba=[0.2, 0.2, 0.22, 1])
    hand.add_camera(name="wrist", pos=[0.058, 0, 0.044], xyaxes=[0, -1, 0, -1, 0, 0], fovy=58)
    for key in list(robot.keys):
        robot.delete(key)
    return robot


def quat(angle):
    return [math.cos(angle / 2), 0, 0, math.sin(angle / 2)]


def add_track(body, piece, name, x=0.0, y=0.0, z=0.0, turn=0.0, slab=True):
    """A piece of track: a wooden slab and its rails. z is the height of the underside."""
    c, s = math.cos(turn), math.sin(turn)
    if slab:
        body.add_geom(name=name, type=BOX, pos=[x, y, z + lay.TILE[2]], quat=quat(turn), size=lay.TILE, rgba=WOOD, friction=[0.5, 0.005, 0.0001])
    half = lay.RAIL[1] / 2
    for k, (px, py, angle, far) in enumerate(rails(piece)):
        body.add_geom(name=f"{name} rail {k}", type=BOX, pos=[x + c * px - s * py, y + s * px + c * py, z + 2 * lay.TILE[2] + half], quat=quat(turn + angle),
                      size=[far, lay.RAIL[0], half], rgba=BRASS, mass=0.0, friction=[0.1, 0.005, 0.0001], **RAILS)


def build(plan, seen=False):
    spec = mujoco.MjSpec()
    spec.modelname = "table railway"
    spec.compiler.degree = False
    spec.option.timestep = STEP_S
    spec.option.integrator = mujoco.mjtIntegrator.mjINT_IMPLICITFAST
    spec.option.cone, spec.option.impratio = mujoco.mjtCone.mjCONE_ELLIPTIC, 10
    spec.visual.global_.offwidth, spec.visual.global_.offheight = 1280, 720
    world = spec.worldbody
    world.add_light(pos=[0.4, 0, 2], dir=[0, 0, -1], diffuse=[0.7] * 3)

    def box(name, low, high, rgba, body=world, **more):
        middle, half = [(a + b) / 2 for a, b in zip(low, high)], [(b - a) / 2 for a, b in zip(low, high)]
        return body.add_geom(name=name, type=BOX, pos=middle, size=half, rgba=rgba, **more)

    box("table", (-0.35, -0.95, -0.04), (1.00, 0.80, 0.0), (0.45, 0.31, 0.19, 1))
    box("board", (BOARD[0], BOARD[2], 0), (BOARD[1], BOARD[3], lay.BED), DARK, friction=[0.5, 0.005, 0.0001])
    box("tray", (TRAY[0], TRAY[2], 0), (TRAY[1], TRAY[3], lay.BED), DARK, friction=[0.5, 0.005, 0.0001])
    (x0, y0), p = lay.CORNER, lay.PITCH
    wide, long = lay.ROWS * p, lay.COLUMNS * p
    for k in range(lay.ROWS + 1):
        box(f"strip row {k}", (x0 + k * p - BEAD[0], y0 - long - BEAD[0], lay.BED), (x0 + k * p + BEAD[0], y0 + BEAD[0], lay.BED + 2 * BEAD[1]), DARK)
    for k in range(lay.COLUMNS + 1):
        for r in range(lay.ROWS):
            box(f"strip column {k} {r}", (x0 + r * p + BEAD[0], y0 - k * p - BEAD[0], lay.BED), (x0 + (r + 1) * p - BEAD[0], y0 - k * p + BEAD[0], lay.BED + 2 * BEAD[1]), DARK)

    # what is fixed: a pond or a grove, the track below each car, and the station
    for k, cell in enumerate(plan["rocks"]):
        x, y = lay.cell_at(*cell)
        box(f"rock {k}", (x - lay.TILE[0], y - lay.TILE[1], lay.BED), (x + lay.TILE[0], y + lay.TILE[1], lay.TOP), (0.33, 0.45, 0.20, 1))
    for k, start in enumerate(plan["starts"], 1):
        x, y, turn = lay.start_at(start)
        add_track(world, "straight", f"start {k}", x, y, lay.BED, turn)
        back = lay.TILE[0] - 0.003
        world.add_geom(name=f"buffer {k}", type=BOX, pos=[x - back * math.cos(turn), y - back * math.sin(turn), lay.TOP + 0.007], quat=quat(turn), size=[0.002, 0.010, 0.007], rgba=(0.55, 0.12, 0.10, 1))
    row_x, edge = lay.cell_at(0, plan["exit_row"])[0], y0 - long
    begin, end = edge - 0.002, edge - lay.ENGINE_FRONT - 2 * ENGINE[0] - 0.012
    box("station", (row_x - 0.038, end, lay.BED), (row_x + 0.038, begin, lay.TOP), WOOD)
    for side in (-1, 1):
        a, b = sorted((row_x + side * lay.GAUGE / 2, row_x + side * (lay.GAUGE / 2 + 2 * lay.RAIL[0])))
        box(f"station rail {side}", (a, end, lay.TOP), (b, begin - 0.006, lay.TOP + lay.RAIL[1]), BRASS, friction=[0.1, 0.005, 0.0001], **RAILS)
        world.add_geom(name=f"station mouth {side}", type=BOX, pos=[row_x + side * (lay.GAUGE / 2 + lay.RAIL[0] + 0.0005), begin - 0.003, lay.TOP + lay.RAIL[1] / 2], quat=quat(math.pi / 2 + side * -0.17),
                       size=[0.0032, lay.RAIL[0], lay.RAIL[1] / 2], rgba=BRASS, friction=[0.1, 0.005, 0.0001], **RAILS)
    at = edge - lay.ENGINE_FRONT - ENGINE[0]
    box("engine", (row_x - ENGINE[1], at - ENGINE[0], lay.TOP + 0.004), (row_x + ENGINE[1], at + ENGINE[0], lay.TOP + 0.004 + 2 * ENGINE[2]), (0.10, 0.25, 0.16, 1))

    for k, (piece, x, y, turn) in enumerate(plan["tray"]):
        body = world.add_body(name=f"piece {k}", pos=[x, y, lay.BED], quat=quat(turn))
        body.add_freejoint(name=f"piece {k}")
        body.explicitinertial, body.mass, body.ipos = True, PIECE_MASS, [0, 0, lay.TILE[2]]
        body.inertia = [PIECE_MASS * 0.076**2 / 12] * 2 + [PIECE_MASS * 0.076**2 / 6]
        add_track(body, piece, f"piece {k}")
        hx, hy = lay.HOUSES[piece]
        body.add_geom(name=f"house {k}", type=BOX, pos=[hx, hy, 2 * lay.TILE[2] + lay.HOUSE[2]], size=lay.HOUSE, rgba=(0.83, 0.78, 0.66, 1), friction=[1.0, 0.01, 0.0005])

    up = lay.CAR_UP + lay.CAR[2]
    for k, start in enumerate(plan["starts"], 1):
        x, y, turn = lay.start_at(start)
        car = world.add_body(name=f"car {k}", pos=[x, y, lay.TOP + up], quat=quat(turn))
        car.add_freejoint(name=f"car {k}")
        car.add_geom(name=f"car {k}", type=BOX, size=lay.CAR, mass=CAR_MASS, rgba=PAINT[k], friction=[0.6, 0.005, 0.0001])
        for side in (-1, 1):
            car.add_geom(name=f"bogie {k} {side}", type=ROD, pos=[side * lay.BOGIE, 0, -up + 0.0022], size=[0.0075, 0.0012, 0], mass=0.0, rgba=(0.15, 0.15, 0.16, 1), friction=[0.03, 0.001, 0.0001], priority=2, **BOGIES)
        for n, (px, py) in enumerate(ROLLERS):  # steel balls in sockets, as under a heavy table. They roll, and do not slide
            ball = car.add_body(name=f"ball {k} {n}", pos=[px, py, -up + BALL_R])
            ball.add_joint(name=f"ball {k} {n}", type=mujoco.mjtJoint.mjJNT_BALL, damping=2e-7, armature=2e-8)
            ball.add_geom(name=f"ball {k} {n}", type=BALL, size=[BALL_R, 0, 0], mass=0.0011, rgba=(0.62, 0.62, 0.64, 1), friction=[0.4, 0.001, 0.00002], priority=2)
        car.add_site(name=f"motor {k}", pos=[0, 0, -up + 0.006])
        motor = spec.add_actuator(name=f"motor {k}", trntype=mujoco.mjtTrn.mjTRN_SITE, target=f"motor {k}")
        motor.gear, motor.gainprm[0], motor.biastype = [1, 0, 0, 0, 0, 0], EAGER, mujoco.mjtBias.mjBIAS_AFFINE
        motor.biasprm[2], motor.forcerange, motor.forcelimited = -EAGER, [-PULL, PULL], True

    x, y = lay.LEVER
    box("lever foot", (x - 0.022, y - 0.022, lay.BED), (x + 0.022, y + 0.022, LEVER_UP - 0.004), (0.20, 0.20, 0.21, 1))
    lever = world.add_body(name="lever", pos=[x, y, LEVER_UP])
    lever.add_joint(name="lever", type=mujoco.mjtJoint.mjJNT_HINGE, axis=[0, -1, 0], range=[0, LEVER_END], limited=True, damping=0.02, frictionloss=0.03)
    box("lever rod", (-0.003, -0.003, 0), (0.003, 0.003, LEVER_LONG - 0.02), (0.60, 0.60, 0.62, 1), lever, mass=0.02)
    box("lever grip", (-0.007, -0.010, LEVER_LONG - 0.024), (0.007, 0.010, LEVER_LONG), (0.70, 0.10, 0.08, 1), lever, mass=0.02, friction=[1.0, 0.01, 0.0005])
    spec.add_exclude(bodyname1="world", bodyname2="lever")

    world.add_camera(name="above", pos=[0.44, -0.06, 1.35], xyaxes=[0, -1, 0, 1, 0, 0], fovy=46)  # under the ceiling. It looks straight down, as the player does
    spec.attach(robot_spec(seen), prefix="robot/", frame=world.add_frame())
    return spec
