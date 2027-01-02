"""Separate empty-room hardware acceptance rig. Never instantiated by a task trial."""

from math import dist

import numpy as np

from env.allegro import BASES, FIRST_BED, HANDS, LINK_MASS, OPEN, digits_of
from env.detect import angle
from env.fixtures import BASIN_Z, CRATE_H, GEM_H, GRIP_Z, PIVOT_Z, PLINTH_Z
from env.isaac.sim import World
from env.layout import BASIN, CRATE, PLINTH, REACH
from env.robot import ARM_SPEED, ARM_TORQUE, CARRY_Z, HAND_TO_GRIP, MAX_FORCE
from env.rules import BASINS, GEMS, value
from env.shapes import Box
from env.skills import ZERO, Command, KukaAllegro
from env.temple_scene import lever
from env.turns import matrix_of

# Run at the far end of the task's coordinate range to expose numerical
# contact noise in the single-precision solver. No walls, gates or score.
LANES = (2.0, -2.0)
STATIONS = {
    GEMS[0]: (18.95, LANES[0]),
    GEMS[1]: (18.96, LANES[1]),
    BASINS[0]: (23.56, LANES[0]),
    BASINS[1]: (23.57, LANES[1]),
    "temple_lever": (24.35, 4.0),
    "stone_crate": (24.35, -4.0),
    "plate_c": (25.55, -4.0),
}
ROOM = {"robots": [(16.1, y) for y in LANES], "stations": STATIONS}


class Bench(World):
    def fixtures(self, layout):
        d = self.draw
        self.drives = {}
        d.frame("/World/Masonry")
        d.frame("/World/Joints")
        d.solid("/World/Masonry/floor", Box((9, 7, 0.1), (21, 0, -0.1)))
        paths, beds = [], []
        for i in range(2):
            x, y = STATIONS[GEMS[i]]
            d.solid(
                f"/World/Masonry/plinth{i}",
                Box((PLINTH, PLINTH, PLINTH_Z / 2), (x, y, PLINTH_Z / 2)),
            )
            path = "/World/" + GEMS[i]
            r = value("gem_waist") / 2
            d.body(path, value("gem_mass"), [Box((r, r, GEM_H / 2), (0, 0, GEM_H / 2))])
            d.place(path, (x, y, PLINTH_Z + 0.0001))
            paths.append(path)
            bed = "/World/Masonry/" + BASINS[i]
            d.solid(
                bed,
                Box((BASIN, BASIN, BASIN_Z / 2), (*STATIONS[BASINS[i]], BASIN_Z / 2)),
            )
            beds.append(bed)
        pivot = STATIONS["temple_lever"]
        self.latch = lever(d, pivot)
        d.solid(
            "/World/Masonry/pivot",
            Box((0.067, 0.171, 0.312), (pivot[0] + 0.096, pivot[1], PIVOT_Z)),
        )
        crate = "/World/stone_crate"
        d.body(
            crate,
            value("crate_mass"),
            [Box((CRATE, CRATE, CRATE_H / 2), (0, 0, CRATE_H / 2))],
            surface="runner",
        )
        d.place(crate, (*STATIONS["stone_crate"], 0.0002))
        return [*paths, "/World/temple_lever", "/World/handle", crate], beds

    def __init__(self, dt):
        super().__init__(ROOM, dt=dt)
        self.arms = [KukaAllegro(ROOM, i, r.state) for i, r in enumerate(self.robots)]
        self.commands = [Command(a.q, ZERO, "idle") for a in self.arms]
        self.observe = None
        self.top_angle = self.start_angle = angle(self.poses[2], self.poses[3])

    def check_step(self, world):
        measured = angle(self.poses[2], self.poses[3])
        self.top_angle = max(self.top_angle, measured)
        if measured >= value("lever_angle") and not self.latched:
            self.latched = True
            self.latch.Set(56.0)
        if self.observe:
            self.observe()
        return False

    def play(self, *moves):
        first = self.steps
        while True:
            next_pair = [next(m, None) for m in moves]
            if not any(next_pair):
                return round((self.steps - first) * self.dt, 5)
            for i, cmd in enumerate(next_pair):
                if cmd is None:
                    cmd = Command(self.commands[i].q, ZERO, "idle")
                self.commands[i] = cmd
                self.robots[i].drive(cmd.q, cmd.dq)
            self.step(self.check_step)
            if (self.steps - first) * self.dt > 40.0:
                raise RuntimeError("bench motion blocked")

    def both(self, move):
        return self.play(*(move(a) for a in self.arms))

    def reached(self, height, radius):
        self.both(lambda a: a._tool(height, radius))
        self.both(lambda a: a.wait(0.35))
        positions = [r.grip().at for r in self.robots]
        error = max(
            dist(p, [x + radius, y, height])
            for p, (x, y) in zip(positions, ROOM["robots"])
        )
        return {"z_m": height, "reach_m": radius, "max_error_mm": 1000 * error}

    def limits(self):
        """Read back the actual PhysX articulation settings after initialization."""
        settings = []
        for robot in self.robots:
            view = robot.arm.root_physx_view
            force = view.get_dof_max_forces()[0, robot.order].numpy()
            speed = view.get_dof_max_velocities()[0, robot.order].numpy()
            mass = view.get_masses()[0].numpy().reshape(-1)
            total = sum(
                float(mass[robot.arm.body_names.index(link)]) for link in LINK_MASS
            )
            if not (
                np.allclose(force[4:11], ARM_TORQUE)
                and np.allclose(force[11:], 0.70)
                and np.allclose(speed[4:11], ARM_SPEED)
                and np.allclose(speed[11:], 6.28)
                and abs(total - 1.08) < 1e-5
            ):
                raise RuntimeError(
                    f"unexpected drive or hand mass: {force}, {speed}, {total}"
                )
            settings.append(
                {
                    "arm_Nm": force[4:11].tolist(),
                    "arm_rad_s": speed[4:11].tolist(),
                    "digit_Nm": float(force[11]),
                    "digit_rad_s": float(speed[11]),
                    "dofs": len(force),
                    "hand_kg": total,
                }
            )
        return settings

    def check_carry(self):
        forces, offsets, opposed = [], [], []

        def measure():
            forces.append([self.forces[i, digits_of(i)].copy() for i in range(2)])
            # The contact view reports normal forces on each specimen.
            # The thumb pushes along +X, the three fingers along -X.
            opposed.append(
                [self.contact_vectors[i, digits_of(i), 0].copy() for i in range(2)]
            )
            pair = []
            for i, robot in enumerate(self.robots):
                raw = (
                    robot.arm.root_physx_view.get_link_transforms()[0, robot.hand]
                    .numpy()
                    .astype(float)
                )
                pair.append(
                    matrix_of(raw[[6, 3, 4, 5]]).T @ (self.poses[i, :3] - raw[:3])
                    - HAND_TO_GRIP
                )
            offsets.append(pair)

        self.observe = measure
        self.both(lambda a: a.carry_to(18.95 - REACH, LANES[a.index] * 0.55))
        self.both(
            lambda a: a.carry_to(
                STATIONS[BASINS[a.index]][0] - REACH, LANES[a.index] * 0.55
            )
        )
        self.both(
            lambda a: a.carry_to(STATIONS[BASINS[a.index]][0] - REACH, LANES[a.index])
        )
        self.both(lambda a: a._tool(BASIN_Z + GRIP_Z + 0.003))
        self.observe = None
        loads = np.array(forces).astype(float)
        axial = np.asarray(opposed, dtype=float)
        slip = 1000 * np.linalg.norm(np.array(offsets) - offsets[0], axis=2)
        return {
            "substeps": len(forces),
            "min_pad_N": loads.min(axis=0).tolist(),
            "mean_pad_N": loads.mean(axis=0).tolist(),
            "max_pad_N": loads.max(axis=0).tolist(),
            "min_opposed_N": np.minimum(axial[:, :, 3], -axial[:, :, :3].sum(axis=2))
            .min(axis=0)
            .tolist(),
            "slip_mm": slip.max(axis=0).tolist(),
            "lost_steps": int(
                np.sum(loads.min(axis=(1, 2)) <= value("finger_contact"))
            ),
        }


def acceptance(dt, seed):
    room = Bench(dt)
    settings = room.limits()
    opening = [r.opening() for r in room.robots]
    reach = [
        room.reached(z, radius)
        for z in (GRIP_Z, BASIN_Z + GRIP_Z + 0.003, PLINTH_Z + GRIP_Z, CARRY_Z, 1.20)
        for radius in (REACH, 0.680)
    ]
    room.both(lambda a: a._tool(CARRY_Z))
    room.both(lambda a: a.grasp(GEMS[a.index]))
    lift = (room.poses[:2, 2] - PLINTH_Z).tolist()
    carry = room.check_carry()
    room.both(lambda a: a._fingers(OPEN))
    room.both(lambda a: a.wait(0.35))
    room.both(lambda a: a._tool(CARRY_Z))
    support = [float(room.forces[i, FIRST_BED + i]) for i in range(2)]
    error = [1000 * dist(room.poses[i, :2], STATIONS[BASINS[i]]) for i in range(2)]
    room.both(lambda a: a.drive_to(a.q[0], LANES[a.index] * 2))
    before = room.poses[4, :2].copy()
    start = room.steps * dt
    room.play(room.arms[0].pull(), room.arms[1].push())
    lever = float(room.peak_contact[3, :HANDS].max())
    fork = float(room.peak_contact[2, :HANDS].max())
    roller_peaks = room.peak_contact[3, :3].tolist()
    bumper = float(room.peak_contact[4, BASES].max())
    push = dist(before, room.poses[4, :2])
    passed = (
        min(opening) > value("gem_waist")
        and max(p["max_error_mm"] for p in reach) < 3
        and min(lift) > 0.12
        and carry["lost_steps"] == 0
        and min(carry["min_opposed_N"]) > 1
        and max(carry["slip_mm"]) < 3
        and min(support) >= value("support_N")
        and max(error) < 3
        and abs(room.start_angle + 45) < 1
        and room.top_angle > 45
        and min(roller_peaks) > 1
        and fork == 0
        and 1 < bumper < MAX_FORCE
        and abs(push - 1.2) < 0.08
    )
    return {
        "case": "bench",
        "seed": seed,
        "dt": dt,
        "seconds": round(dt * room.steps, 5),
        "settings": settings,
        "opening_m": opening,
        "reach": reach,
        "lift_m": lift,
        "carry": carry,
        "placement_mm": error,
        "support_N": support,
        "start_deg": room.start_angle,
        "peak_deg": room.top_angle,
        "peak_handle_pad_N": lever,
        "roller_peaks_N": roller_peaks,
        "peak_fork_N": fork,
        "peak_crate_bumper_N": bumper,
        "peak_at_s": room.peak_at[4, BASES.stop - 1] - start,
        "push_m": push,
        "crate_mass_kg": value("crate_mass"),
        "passed": bool(passed),
    }
