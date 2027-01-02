"""Independent partner-load measurements at Gate A for the 200/400 Hz carry study."""

import hashlib
from math import hypot, sqrt

from analysis.audit import ROOT, check
from env.allegro import BASES, digits_of
from env.fixtures import GEM_H, INDEX
from env.layout import RADIUS, WALL
from env.recording import save
from env.rules import PLATES, ROBOTS, value


class Relay:
    def __init__(self, layout):
        self.gate = layout["doors"]["gate_a"]
        self.holder = layout["holder"]
        self.plates = tuple(INDEX[p] for p in PLATES[:2])
        self.radius = hypot(GEM_H, value("gem_waist") / sqrt(2))
        self.transit = []
        self.overlap = []

    def sample(self, world):
        """Observe after the detectors. Never affect either policy or a score."""
        if world.steps * world.dt > 49:
            return
        x, y, width = self.gate
        owners = self.holder, 1 - self.holder
        contact = [
            float(world.forces[p, BASES.start + j]) for p, j in zip(self.plates, owners)
        ]
        spring = [-value("plate_k") * float(world.poses[p, 2]) for p in self.plates]
        if min(spring) >= value("plate_force"):
            self.overlap.append((world.steps, *contact))
        for i, robot in enumerate(world.robots):
            bx, by = robot.base_xy()
            gx, gy, gz = world.poses[i, :3]
            depth = WALL + 0.036
            if abs(bx - x) > depth + RADIUS and abs(gx - x) > depth + self.radius:
                continue
            k = int(i == self.holder)
            check(
                max(abs(by - y) + RADIUS, abs(gy - y) + self.radius)
                < width / 2 - 0.022,
                "jamb overlap",
            )
            check(
                world.forces[self.plates[k], BASES.start + i] == 0,
                "self-supported crossing",
            )
            pads = float(min(world.forces[i, digits_of(i)]))
            headroom = float(world.poses[INDEX["gate_a"], 2] - gz - self.radius)
            self.transit.append((i, spring[k], contact[k], pads, headroom))

    def result(self, env, seed, hz):
        check({p[0] for p in self.transit} == {0, 1}, "both crossings required")
        shared = self.overlap
        check(
            shared and len(shared) == shared[-1][0] - shared[0][0] + 1,
            "interrupted spring overlap",
        )
        # Keep the instrumented run separate from the official replay.
        path = ROOT / "recordings" / "relay-probes" / f"win-{seed}-{hz}.json.gz"
        save(path, env.record("cooperate_and_hold", seed))
        return {
            "seed": seed,
            "hz": hz,
            "holder": ROBOTS[self.holder],
            "seconds": env.hud()["clock"],
            "transit_steps": len(self.transit),
            **{
                name: round(min(p[i] for p in self.transit), 6)
                for i, name in enumerate(
                    ("spring_N", "reaction_N", "grip_N", "clearance_m"), 1
                )
            },
            "overlap_steps": len(shared),
            "single_contact_steps": sum(min(p[1:]) == 0 for p in shared),
            "min_stronger_contact_N": round(min(max(p[1:]) for p in shared), 6),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
