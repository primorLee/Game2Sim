"""Measure the other chassis' support and the crossing hand at every Gate A substep."""

import math

from analysis.audit import check
from env.fixtures import GEM_H, INDEX
from env.layout import RADIUS, WALL
from env.robot import BASE_START, pads
from env.rules import PLATES, ROBOTS, value


class Relay:
    """Read-only observer. The intervals include both the load and the wheelbase."""

    def __init__(self, layout):
        self.door = layout["doors"]["gate_a"]
        self.owners = (layout["holder"], 1 - layout["holder"])
        self.plates = tuple(INDEX[k] for k in PLATES[:2])
        self.gem_radius = math.hypot(GEM_H, value("gem_waist") / math.sqrt(2))
        self.crossings = []
        self.overlap = []

    def observe(self, w):
        x, y, width = self.door
        # After both first specimens have passed, neither comes back.
        if min(w.poses[:2, 0]) > x + 2 and self.crossings:
            return
        spring = [-value("plate_k") * float(w.poses[k, 2]) for k in self.plates]
        forces = [
            float(w.forces[k, BASE_START + j]) for k, j in zip(self.plates, self.owners)
        ]
        if min(spring) >= value("plate_force"):
            self.overlap.append((w.steps, *forces))
        for i in range(2):
            gx, gy, gz = w.poses[i, :3]
            # Skip expensive encoder reads when the carried object is far away.
            if abs(gx - x) > 2:
                continue
            bx, by = w.robots[i].base_xy()
            if abs(bx - x) >= WALL + RADIUS and abs(gx - x) >= WALL + self.gem_radius:
                continue
            k = int(i == self.owners[0])
            check(
                abs(by - y) + RADIUS < width / 2
                and abs(gy - y) + self.gem_radius < width / 2,
                "not in Gate A",
            )
            check(
                w.forces[self.plates[k], BASE_START + i] == 0,
                "traveller pressed own plate",
            )
            grip = float(min(w.forces[i, pads(i)]))
            headroom = float(w.poses[INDEX["gate_a"], 2] - gz - GEM_H)
            self.crossings.append((i, spring[k], forces[k], grip, headroom))

    def report(self):
        steps = self.overlap
        check({r[0] for r in self.crossings} == {0, 1}, "both robots must pass A")
        check(steps and len(steps) == 1 + steps[-1][0] - steps[0][0], "broken relay")
        minima = {
            name: round(min(row[col] for row in self.crossings), 6)
            for col, name in enumerate(
                ("spring_N", "reaction_N", "grip_N", "clearance_m"), 1
            )
        }
        check(
            minima["spring_N"] >= value("plate_force")
            and minima["reaction_N"] > 0
            and minima["grip_N"] > value("finger_contact")
            and minima["clearance_m"] > 0,
            "lost support or clearance while crossing",
        )
        stronger = min(max(row[1:]) for row in steps)
        check(stronger > 0, "no chassis in contact during switch exchange")
        return dict(
            holder=ROBOTS[self.owners[0]],
            transit_steps=len(self.crossings),
            **minima,
            overlap_steps=len(steps),
            single_contact_steps=sum(min(row[1:]) == 0 for row in steps),
            min_stronger_contact_N=round(stronger, 6),
        )
