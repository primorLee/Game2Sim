"""Step 2 of the Skill: can the Gen3 with the Allegro Hand reach, hold, and carry every kind of object of this
task, in an empty scene?

    python -m env.robot_check        from the task folder, prints the tables for NOTES.md

The stations stand where the level puts them. The objects have the sizes and masses of RULES.md, and lie as in
the level, long side along y, so that the pinch of the plans (yaw 90 deg) closes across them. The hand pinches as
the skill `pick` of env/kitchen.py does: it closes to PICK_SQUEEZE less than the width of the food, no further.
Nothing here is a trial: there are no rules and no score.
"""

import time

import mujoco
import numpy as np

from env.arm import CONTROL_HZ, JOINT_NM, MAX_OPENING, OPEN, READY, Arm, down, hand_pose, load
from env.kitchen import CLEAR, PICK_SQUEEZE

# x forward, y left, z up. The counter top is at z = 0, the base of the arm 7 cm in front of where the Panda stands
GRILL = np.array([0.50, 0.00, 0.020])   # top of the griddle plate, 2 cm above the counter
PLATE = np.array([0.40, -0.36, 0.012])  # top of the plate
DRAWER = np.array([0.30, 0.42, 0.000])  # floor of the cold drawer when it is pulled out
STATIONS = {  # where the fingers have to be. The hand also has to reach 12 cm above each
    "grill, near edge": np.array([0.36, 0.00, 0.03]),
    "grill, far edge": np.array([0.64, 0.00, 0.03]),
    "grill, left end": np.array([0.50, 0.18, 0.03]),
    "grill, right end": np.array([0.50, -0.18, 0.03]),
    "dial": np.array([0.30, 0.24, 0.05]),
    "cold drawer, pulled out": np.array([0.30, 0.42, 0.04]),
    "cold drawer handle, closed": np.array([0.18, 0.40, 0.10]),
    "ticket tab": np.array([0.62, -0.18, 0.22]),
    "plate": np.array([0.40, -0.36, 0.03]),
    "bell": np.array([0.24, -0.44, 0.06]),
}
SIDE = np.pi / 2
BOX, ELLIPSOID = mujoco.mjtGeom.mjGEOM_BOX, mujoco.mjtGeom.mjGEOM_ELLIPSOID
FOOD = {  # name: geom type, half sizes, mass in kg, where it starts, where it goes
    # a thick-cut strip, 1.5 cm thick for the round tips (RULES.md). The fingers close across its 3 cm
    "bacon": (BOX, [0.015, 0.06, 0.0075], 0.020, "drawer", "grill"),
    # a large egg: 44 mm by 57 mm, 58 g. It stands in a cup in the drawer and is dropped onto the grill
    "whole egg": (ELLIPSOID, [0.022, 0.022, 0.0285], 0.058, "cup", "drop"),
    # what the cracked egg becomes. It is touched as a flat block, 6 by 7 by 1.5 cm, and drawn as a round egg
    "fried egg": (BOX, [0.03, 0.035, 0.0075], 0.045, "grill", "plate"),
}
DROP_HEIGHT = 0.08  # m above the grill, where the hand lets the egg go
TIPS = ("allegro/ff_tip", "allegro/mf_tip", "allegro/th_tip")


def hold(width):
    """The grip command of a pinch on a thing this wide, as the skill `pick` gives it."""
    return OPEN * max(0.0, width - PICK_SQUEEZE) / MAX_OPENING


def scene(food=None, block=None):
    """The arm over an empty counter, with one food, or with a block this wide fixed between the tips at READY."""
    spec = load()
    world = spec.worldbody
    world.add_geom(name="floor", type=mujoco.mjtGeom.mjGEOM_PLANE, size=[3, 3, 0.1], pos=[0, 0, -0.9])
    world.add_geom(name="counter", type=BOX, size=[0.45, 0.7, 0.45], pos=[0.35, 0, -0.45], rgba=[0.8, 0.7, 0.5, 1])
    world.add_geom(name="grill", type=BOX, size=[0.16, 0.22, 0.01], pos=GRILL - [0, 0, 0.01], rgba=[0.1, 0.1, 0.1, 1])
    world.add_geom(name="plate", type=mujoco.mjtGeom.mjGEOM_CYLINDER, size=[0.10, 0.006, 0], pos=PLATE - [0, 0, 0.006], rgba=[1, 1, 1, 1])
    if block is not None:
        m = spec.compile()
        d = mujoco.MjData(m)
        arm = Arm(m, d)
        d.qpos[arm.qadr] = READY
        mujoco.mj_forward(m, d)
        at, rot = arm.pose()
        q = np.zeros(4)
        mujoco.mju_mat2Quat(q, rot.flatten())
        # the pinch closes along y of the tcp. The block is 4 cm along the fingers, 2 cm across
        world.add_body(name="block", pos=at.tolist(), quat=q.tolist()).add_geom(
            name="food", type=BOX, size=[0.01, block / 2, 0.02], friction=[1.0, 0.005, 0.0001], condim=4)
    if food is not None:
        kind, size, mass, start, _ = FOOD[food]
        if start == "cup":  # a ring of eight blocks, 12 mm high, that the lower part of the egg rests in
            for k in range(8):
                a = k * np.pi / 4
                world.add_geom(type=BOX, size=[0.003, 0.008, 0.006], pos=DRAWER + [0.022 * np.cos(a), 0.022 * np.sin(a), 0.006],
                               euler=[0, 0, a], rgba=[0.9, 0.9, 0.8, 1])
            at = DRAWER + [0, 0, 0.0285 - 0.0105]
        else:
            at = (GRILL if start == "grill" else DRAWER) + [0, 0, size[2] + 0.001]
        body = world.add_body(name="food", pos=at)
        body.add_freejoint()
        body.add_geom(name="food", type=kind, size=size, mass=mass, friction=[1.0, 0.005, 0.0001], condim=4, rgba=[0.8, 0.4, 0.3, 1])
    m = spec.compile()
    d = mujoco.MjData(m)
    arm = Arm(m, d)
    d.qpos[arm.qadr] = READY
    d.qpos[arm.hand_qadr] = hand_pose(OPEN)
    arm.command(READY, OPEN)
    mujoco.mj_forward(m, d)
    return m, d, arm


def play(m, d, arm, targets, grip=None, settle=0.0, watch=None):
    steps = int(round(1 / (CONTROL_HZ * m.opt.timestep)))
    held = list(targets) + [targets[-1] if targets else arm.target] * int(settle * CONTROL_HZ)
    for q in held:
        arm.command(q, grip)
        for _ in range(steps):
            mujoco.mj_step(m, d)
            if watch:
                watch()
    return len(held) / CONTROL_HZ


def grip(m, d, arm, value, settle=0.6, watch=None):
    """Move the grip command to value over 0.4 s and wait, as the skill `grip` of env/kitchen.py does."""
    start, ticks = arm.grip, round(0.4 * CONTROL_HZ)
    sim = sum(play(m, d, arm, [arm.target], start + (value - start) * i / ticks, watch=watch) for i in range(1, ticks + 1))
    return sim + play(m, d, arm, [arm.target], value, settle=settle, watch=watch)


def move(m, d, arm, targets, watch=None, settle=0.0):
    if targets:
        arm.target = targets[-1]
    return play(m, d, arm, targets, None, settle=settle, watch=watch)


def squeeze(width):
    """Pinch a fixed block of this width at READY. Returns the normal force of each tip on it in N."""
    m, d, arm = scene(block=width)
    arm.target = READY.copy()
    play(m, d, arm, [READY], OPEN, settle=0.3)
    grip(m, d, arm, hold(width), settle=1.0)
    food = m.geom("food").id
    force = {name: 0.0 for name in TIPS}
    f6 = np.zeros(6)
    for i, c in enumerate(d.contact[:d.ncon]):
        if food not in (c.geom1, c.geom2):
            continue
        other = c.geom2 if c.geom1 == food else c.geom1
        body = m.body(m.geom_bodyid[other]).name
        if body in force:
            mujoco.mj_contactForce(m, d, i, f6)
            force[body] += abs(f6[0])
    return force


def reach_table():
    m, d, arm = scene()
    rows = []
    for name, p in STATIONS.items():
        yaws = []
        for yaw in (0.0, np.pi / 4, np.pi / 2, -np.pi / 4, -np.pi / 2, np.pi):
            ok = True
            for above in (0.12, 0.0):  # from 12 cm above down to the point, as the skills move
                q, ep, er = arm.solve(p + [0, 0, above], down(yaw), READY if above else q)
                ok = ok and ep < 2e-3 and er < 0.02
            if ok:
                yaws.append(round(np.degrees(yaw)))
        rows.append((name, p, float(np.hypot(*(p[:2] - d.xpos[m.body("base_link").id][:2]))), yaws))
    return rows


def carry(food, speed=0.25):
    """Pick it up where it starts, lift it, carry it, and put it down or drop it. Reports what happened."""
    m, d, arm = scene(food)
    arm.target = READY.copy()
    kind, size, mass, start, goal = FOOD[food]
    fid, gid = m.body("food").id, m.geom("food").id
    play(m, d, arm, [READY], OPEN, settle=0.5)
    at = d.xpos[fid].copy()
    support = GRILL[2] if start == "grill" else DRAWER[2]
    grasp_z = max(at[2], support + CLEAR)
    width = 2 * size[0]  # across x, the pinch of yaw 90 deg
    clock, sim = time.perf_counter(), 0.0
    sim += move(m, d, arm, arm.line(at + [0, 0, 0.12], SIDE, speed, arm.target))
    sim += move(m, d, arm, arm.line([at[0], at[1], grasp_z], SIDE, 0.1, arm.target), settle=0.2)
    sim += grip(m, d, arm, hold(width))
    gap = arm.finger_gap()
    sim += move(m, d, arm, arm.line([at[0], at[1], grasp_z + 0.01], SIDE, 0.05, arm.target))
    sim += move(m, d, arm, arm.line(at + [0, 0, 0.15], SIDE, speed, arm.target))
    lifted = d.xpos[fid][2] - at[2]
    target = {"grill": GRILL, "plate": PLATE, "drop": GRILL}[goal]
    worst = [0.0]

    def slip():
        worst[0] = max(worst[0], float(np.linalg.norm(d.xpos[fid] - d.site_xpos[arm.tcp])))

    start_off = float(np.linalg.norm(d.xpos[fid] - d.site_xpos[arm.tcp]))
    sim += move(m, d, arm, arm.line(target + [0, 0, 0.15], SIDE, speed, arm.target), watch=slip)
    moved_in_hand = worst[0] - start_off
    impact = [0.0]
    if goal == "drop":
        sim += move(m, d, arm, arm.line(target + [0, 0, DROP_HEIGHT + size[2]], SIDE, 0.1, arm.target), settle=0.3)
        grill = m.geom("grill").id

        def fall():  # the fastest downward speed before the egg first touches the grill
            if impact[0] >= 0 and any(grill in (c.geom1, c.geom2) and gid in (c.geom1, c.geom2) for c in d.contact[:d.ncon]):
                impact[0] = -abs(impact[0])  # freeze the value
            elif impact[0] >= 0:
                impact[0] = max(impact[0], -float(d.cvel[fid][5]))

        sim += grip(m, d, arm, OPEN, settle=0.8, watch=fall)
    else:
        sim += move(m, d, arm, arm.line(target + [0, 0, grasp_z - support + 0.004], SIDE, 0.1, arm.target), settle=0.2)
        sim += grip(m, d, arm, OPEN, settle=0.3)
    sim += move(m, d, arm, arm.line(target + [0, 0, 0.15], SIDE, speed, arm.target), settle=0.5)
    end = d.xpos[fid]
    return {
        "food": food, "mass g": mass * 1000, "finger gap mm": gap * 1000, "lifted mm": lifted * 1000,
        "moved in hand mm": moved_in_hand * 1000, "impact m/s": abs(impact[0]) if goal == "drop" else None,
        "ends from target mm": float(np.hypot(*(end[:2] - target[:2]))) * 1000,
        "ends above target mm": (end[2] - target[2]) * 1000, "sim s": sim, "wall s": time.perf_counter() - clock,
    }


if __name__ == "__main__":
    print(f"pinch: the hand closes to {PICK_SQUEEZE * 1000:.0f} mm less than the food is wide, joints at most {JOINT_NM} N m.")
    print("Measured on fixed blocks, normal force of each tip, and the safety factor against slipping of the food")
    print("(friction 1.0, index and middle against the thumb):")
    for food, (_, size, mass, _, _) in FOOD.items():
        width = 2 * size[0]
        f = squeeze(width)
        total = sum(f.values())
        print(f"  {food:10s} {width * 1000:3.0f} mm wide, {mass * 1000:3.0f} g: " + ", ".join(f"{k.split('/')[1][:2]} {v:.1f} N" for k, v in f.items())
              + f", factor {total * 1.0 / (mass * 9.81):.0f}")
    print("\nreach, fingers down, at the point and 12 cm above it (yaws that work, distance from the base):")
    for name, p, r, yaws in reach_table():
        print(f"  {name:28s} {np.round(p, 3).tolist()}  {r:.2f} m  " + (f"yaw {yaws} deg" if yaws else "NOT REACHED"))
    print("\npick up with yaw 90 deg, carry at 0.25 m/s, put down or drop:")
    for food in FOOD:
        r = carry(food)
        print("  " + ", ".join(f"{k} {v:.2f}" if isinstance(v, float) else f"{k} {v}" for k, v in r.items()))
