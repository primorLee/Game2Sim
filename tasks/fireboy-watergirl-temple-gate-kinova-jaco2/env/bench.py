"""An empty floor with two plinths, an isolated lever and a free 7 kg crate.

Only env.calibrate_robot uses this stand. No gates, level geometry, game,
reward or state resets between measurements. Use the normal drives and contacts.
"""

from math import dist

from env.fixtures import CRATE_H, GEM_H, GRIP_Z, PLINTH_Z
from env.layout import CRATE, PLINTH, REACH, build
from env.robot import (
    ARM_TORQUE,
    BASE_START,
    CARRY_Z,
    CONTROL_S,
    CRATE_COLUMN,
    DRIVE_SPEED,
    FINGER_SPEED,
    FINGER_TORQUE,
    JOINTS,
    MAX_FORCE,
    OPEN,
    root,
)
from env.rules import GEMS, ROBOTS, value
from env.skills import ZERO, Command, Jaco


def instruments(draw, layout):
    from env.shapes import Box
    from env.temple_scene import lever

    s = layout["stations"]
    draw.frame("/World/Joints")
    draw.solid("/World/Floor", Box((5, 5, 0.1), (3, 0, -0.1)))
    r = value("gem_waist") / 2
    for name in GEMS[:2]:
        x, y = s[name]
        draw.solid(
            f"/World/stand_{name}",
            Box((PLINTH, PLINTH, PLINTH_Z / 2), (x, y, PLINTH_Z / 2)),
        )
        path = "/World/" + name
        draw.body(path, value("gem_mass"), [Box((r, r, GEM_H / 2), (0, 0, GEM_H / 2))])
        draw.place(path, (x, y, PLINTH_Z + 0.0001))
    draw.body(
        "/World/stone_crate",
        value("crate_mass"),
        [Box((CRATE, CRATE, CRATE_H / 2), (0, 0, CRATE_H / 2))],
        surface="runner",
    )
    draw.place("/World/stone_crate", (*s["stone_crate"], 0.0002))
    return {}, lever(draw, s["temple_lever"])


class Stand:
    def __init__(self, seed, dt):
        from env.isaac.app import launch

        launch()
        from env.isaac.sim import World

        class Room(World):
            fixture = staticmethod(instruments)
            paths = [
                "/World/" + k
                for k in (*GEMS[:2], "stone_crate", "temple_lever", "handle")
            ]
            beds = ()

        layout = build(seed)
        layout["robots"] = [[0, -2.0], [0, 2.0]]
        layout["stations"].update(
            {
                GEMS[0]: [2.97, -2.0],
                GEMS[1]: [2.97, 2.0],
                "temple_lever": [4.3, -0.95],
                "stone_crate": [4.0, 0.95],
                "plate_c": [5.15, 0.95],
            }
        )
        w = self._world = Room(layout, dt=dt)
        self.arms = [Jaco(layout, i, r.state) for i, r in enumerate(w.robots)]
        self._monitor = None
        self.peak_angle = self.angle()
        self.ticks = 0

    def angle(self):
        from env.detect import angle

        return angle(*self._world.poses[3:5])

    def run(self, *routes):
        w = self._world
        streams = [iter(r or ()) for r in routes]
        while True:
            pair = [next(stream, None) for stream in streams]
            if not any(pair):
                return
            for arm, robot, target in zip(self.arms, w.robots, pair):
                cmd = target or Command(arm.q, ZERO, "idle")
                robot.drive(cmd.q, cmd.dq)
            w.step(self.substep)
            self.ticks += 1
            if self._monitor:
                self._monitor(self)
            if self.ticks > 15000:
                raise RuntimeError("blocked calibration motion")

    def substep(self, w):
        angle = self.angle()
        self.peak_angle = max(self.peak_angle, angle)
        if angle >= value("lever_angle") and not w.latched:
            w.latch.Set(56.0)
            w.latched = True
        return False


def installed(world):
    """Read back both assembled drives from PhysX after reset, in command order."""
    from pxr import PhysxSchema

    result = {}
    for name, robot in zip(ROBOTS, world.robots):
        view = robot.arm.root_physx_view
        ids = robot.order[4:]
        velocity = view.get_dof_max_velocities()[0, ids].tolist()
        torque = view.get_dof_max_forces()[0, ids].tolist()
        collisions = PhysxSchema.PhysxArticulationAPI(world.draw.prim(root(name)))
        if not (
            collisions.GetEnabledSelfCollisionsAttr().Get()
            and len(robot.arm.joint_names) == len(JOINTS)
            and dist(velocity, DRIVE_SPEED + (FINGER_SPEED,) * 6) < 1e-5
            and dist(torque, ARM_TORQUE + FINGER_TORQUE) < 1e-5
        ):
            raise RuntimeError(f"unexpected {name} installation: {velocity}, {torque}")
        result[name] = dict(
            self_collisions=True,
            joints=[robot.arm.joint_names[i] for i in ids],
            max_rad_s=velocity,
            max_Nm=torque,
        )
    return result


def bench(seed, dt, stress):
    stand = Stand(seed, dt)
    w = stand._world
    start = stand.angle()
    crate = w.poses[2, :2].copy()
    result = {"case": "bench", "seed": seed, "dt": dt, "drives": installed(w)}
    reaches = []
    # Probe the actual task's working range at multiple heights with both
    # columns stopped. Keep clear of the plinths and the floor throughout.
    for z, radius in [
        (1.073, REACH),
        (0.863, 0.59),
        (0.786, 0.50),
        (0.089, REACH),
        (0.089, 0.60),
        (0.863, REACH),
        (CARRY_Z, REACH),
    ]:
        stand.run(*(arm._tool(z, radius) for arm in stand.arms))
        stand.run(*(arm.wait(0.5) for arm in stand.arms))
        actual = []
        for robot in w.robots:
            x, y = robot.base_xy()
            tool = robot.grip().at
            actual.append([round(dist(tool[:2], (x, y)), 6), round(float(tool[2]), 6)])
        reaches.append({"requested_m": [radius, z], "measured_m": actual})
    grip = stress(stand, result)
    stand._monitor = None

    def park(arm):
        yield from arm._tool(PLINTH_Z + GRIP_Z + 0.003)
        yield from arm._fingers(OPEN)
        yield from arm._tool(CARRY_Z)
        yield from arm.drive_to(1.70, arm.q[1])
        yield from arm.drive_to(1.70, 0.95 if arm.index else -0.95)
        if arm.index:
            yield from arm.push()
        else:
            yield from arm.pull()

    stand.run(*(park(arm) for arm in stand.arms))
    error = max(
        dist(sample["requested_m"], p)
        for sample in reaches
        for p in sample["measured_m"]
    )
    result.update(
        reach_samples=reaches,
        max_reach_error_mm=error * 1000,
        start_deg=start,
        peak_deg=stand.peak_angle,
        end_deg=stand.angle(),
        peak_handle_N=float(w.peak_contact[4, :BASE_START].max()),
        push_m=dist(crate, w.poses[2, :2]),
        crate_mass_kg=value("crate_mass"),
        peak_bumper_N=float(w.peak_contact[2, BASE_START:CRATE_COLUMN].max()),
        seconds=round(stand.ticks * CONTROL_S, 3),
    )
    result["passed"] = bool(
        grip
        and error < 0.003
        and abs(start + 45) < 1
        and stand.angle() > 45
        and 1 < result["peak_handle_N"] < 40
        and result["push_m"] > 1
        and 1 < result["peak_bumper_N"] < MAX_FORCE
    )
    return result
