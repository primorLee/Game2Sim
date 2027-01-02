"""Step 2 of the Skill: can the Panda reach, hold, and carry every kind of object of this task, in an empty scene?

    python -m env.robot_check        from the task folder, prints the tables for NOTES.md

The stations stand where the level will put them (own choice, see NOTES.md). The objects have the sizes and
masses of RULES.md. Nothing here is a trial: there are no rules and no score.
"""

import time

import mujoco
import numpy as np

from env.arm import CLOSED, CONTROL_HZ, GRIP_N, OPEN, READY, Arm, down, load

# x forward, y left, z up. The base of the arm stands on the counter top at z = 0.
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
BOX, ELLIPSOID = mujoco.mjtGeom.mjGEOM_BOX, mujoco.mjtGeom.mjGEOM_ELLIPSOID
FOOD = {  # name: geom type, half sizes, mass in kg, where it starts, where it goes
    # a thick-cut strip. Its long side lies along x, the fingers close across its 3 cm
    "bacon": (BOX, [0.06, 0.015, 0.005], 0.020, "drawer", "grill"),
    # a large egg: 44 mm by 57 mm, 58 g. It stands in a cup in the drawer and is dropped onto the grill
    "whole egg": (ELLIPSOID, [0.022, 0.022, 0.0285], 0.058, "cup", "drop"),
    # what the cracked egg becomes. It is touched as a flat block, 7 by 6 by 1.5 cm, and drawn as a round egg
    "fried egg": (BOX, [0.035, 0.03, 0.0075], 0.045, "grill", "plate"),
}
DROP_HEIGHT = 0.08  # m above the grill, where the hand lets the egg go
# the fingers end 8.5 mm below the tcp, and the arm sags about 1.5 mm. A finger that drags on the support
# cannot close (measured), so the tcp stays this high above it
CLEAR = 0.0085 + 0.0015 + 0.003


def scene(food):
    spec = load()
    world = spec.worldbody
    world.add_geom(name="floor", type=mujoco.mjtGeom.mjGEOM_PLANE, size=[3, 3, 0.1], pos=[0, 0, -0.9])
    world.add_geom(name="counter", type=BOX, size=[0.45, 0.7, 0.45], pos=[0.35, 0, -0.45], rgba=[0.8, 0.7, 0.5, 1])
    world.add_geom(name="grill", type=BOX, size=[0.16, 0.22, 0.01], pos=GRILL - [0, 0, 0.01], rgba=[0.1, 0.1, 0.1, 1])
    world.add_geom(name="plate", type=mujoco.mjtGeom.mjGEOM_CYLINDER, size=[0.10, 0.006, 0], pos=PLATE - [0, 0, 0.006], rgba=[1, 1, 1, 1])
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
    return m, mujoco.MjData(m)


def play(m, d, arm, targets, grip=None, settle=0.0, watch=None):
    steps = int(round(1 / (CONTROL_HZ * m.opt.timestep)))
    held = list(targets) + [targets[-1] if targets else arm.q()] * int(settle * CONTROL_HZ)
    for q in held:
        arm.command(q, grip)
        for _ in range(steps):
            mujoco.mj_step(m, d)
            if watch:
                watch()
    return len(held) / CONTROL_HZ


def reach_table():
    m, d = scene("bacon")
    arm = Arm(m, d)
    rows = []
    for name, p in STATIONS.items():
        yaws = []
        for yaw in (0.0, np.pi / 4, np.pi / 2, -np.pi / 4, -np.pi / 2):
            both = [arm.solve(p + [0, 0, above], down(yaw), READY) for above in (0.0, 0.12)]
            if all(ep < 2e-3 and er < 0.02 for _, ep, er in both):
                yaws.append(round(np.degrees(yaw)))
        rows.append((name, p, float(np.hypot(*p[:2])), yaws))
    return rows


def carry(food, speed=0.25):
    """Pick it up where it starts, lift it, carry it, and put it down or drop it. Reports what happened."""
    m, d = scene(food)
    arm = Arm(m, d)
    mujoco.mj_resetData(m, d)
    d.qpos[arm.qadr] = READY
    for n in ("finger_joint1", "finger_joint2"):
        d.qpos[m.jnt_qposadr[m.joint(n).id]] = 0.04
    mujoco.mj_forward(m, d)
    kind, size, mass, start, goal = FOOD[food]
    fid = m.body("food").id
    play(m, d, arm, [READY], OPEN, settle=0.5)
    at = d.xpos[fid].copy()
    support = GRILL[2] if start == "grill" else DRAWER[2]
    grasp_z = max(at[2], support + CLEAR)
    clock, sim = time.perf_counter(), 0.0
    sim += play(m, d, arm, arm.line(at + [0, 0, 0.12], 0.0, speed), OPEN)
    sim += play(m, d, arm, arm.line([at[0], at[1], grasp_z], 0.0, 0.1), OPEN, settle=0.2)
    sim += play(m, d, arm, [arm.q()], CLOSED, settle=0.5)
    gap = arm.finger_gap()
    sim += play(m, d, arm, arm.line(at + [0, 0, 0.15], 0.0, speed), CLOSED)
    lifted = d.xpos[fid][2] - at[2]
    target = {"grill": GRILL, "plate": PLATE, "drop": GRILL}[goal]
    worst = [0.0]

    def slip():
        worst[0] = max(worst[0], float(np.linalg.norm(d.xpos[fid] - d.site_xpos[arm.tcp])))

    start_off = float(np.linalg.norm(d.xpos[fid] - d.site_xpos[arm.tcp]))
    sim += play(m, d, arm, arm.line(target + [0, 0, 0.15], 0.0, speed), CLOSED, watch=slip)
    moved_in_hand = worst[0] - start_off
    impact = [0.0]
    if goal == "drop":
        sim += play(m, d, arm, arm.line(target + [0, 0, DROP_HEIGHT + size[2]], 0.0, 0.1), CLOSED, settle=0.3)

        def fall():  # the fastest downward speed before the egg first touches the grill
            if impact[0] >= 0 and d.ncon and any(m.geom(c.geom1).name == "grill" or m.geom(c.geom2).name == "grill" for c in d.contact[:d.ncon]):
                impact[0] = -abs(impact[0])  # freeze the value
            elif impact[0] >= 0:
                impact[0] = max(impact[0], -float(d.cvel[fid][5]))

        sim += play(m, d, arm, [arm.q()], OPEN, settle=0.8, watch=fall)
    else:
        sim += play(m, d, arm, arm.line(target + [0, 0, grasp_z - support + 0.004], 0.0, 0.1), CLOSED, settle=0.2)
        sim += play(m, d, arm, [arm.q()], OPEN, settle=0.5)
    sim += play(m, d, arm, arm.line(target + [0, 0, 0.15], 0.0, speed), OPEN, settle=0.5)
    end = d.xpos[fid]
    return {
        "food": food, "mass g": mass * 1000, "finger gap mm": gap * 1000, "lifted mm": lifted * 1000,
        "moved in hand mm": moved_in_hand * 1000, "impact m/s": abs(impact[0]) if goal == "drop" else None,
        "ends from target mm": float(np.hypot(*(end[:2] - target[:2]))) * 1000,
        "ends above target mm": (end[2] - target[2]) * 1000, "sim s": sim, "wall s": time.perf_counter() - clock,
    }


if __name__ == "__main__":
    print(f"grip: {GRIP_N:.0f} N squeeze, pad friction 2.0. Safety factor against slipping, two pads:")
    for food, (_, _, mass, _, _) in FOOD.items():
        print(f"  {food:10s} {mass * 1000:4.0f} g  weight {mass * 9.81:.2f} N   factor {2 * GRIP_N * 1.0 / (mass * 9.81):.0f} (with the food's friction 1.0)")
    print("\nreach, fingers down, at the point and 12 cm above it (yaws that work, distance from the base):")
    for name, p, r, yaws in reach_table():
        print(f"  {name:28s} {np.round(p, 3).tolist()}  {r:.2f} m  " + (f"yaw {yaws} deg" if yaws else "NOT REACHED"))
    print("\npick up, carry at 0.25 m/s, put down or drop:")
    for food in FOOD:
        r = carry(food)
        print("  " + ", ".join(f"{k} {v:.2f}" if isinstance(v, float) else f"{k} {v}" for k, v in r.items()))
