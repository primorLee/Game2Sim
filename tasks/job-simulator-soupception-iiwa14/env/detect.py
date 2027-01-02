"""Measure the faucet stroke and free, settled contents of the stockpot."""

import math

from env.layout import FLOOR, PARTS, POT, RADIUS


class Detector:
    def __init__(self, m):
        self.bodies = [m.body(n).id for n in PARTS]
        self.bases = [m.geom(n + "_base").id for n in PARTS]
        self.floor = m.geom("floor").id
        self.plate = m.geom("plate").id
        self.cap = m.body("button").id
        from env.controls import Controls

        self.controls = Controls(m)
        self.bygeom = m.geom_bodyid.tolist()
        self.jaws = [m.body(n + "_finger").id for n in ("left", "right")]
        self.timer = [0] * len(PARTS)
        self.stroke = 0
        self.ready = True
        self.carriage = m.body("carriage").id
        self.dwell = 0
        self.held = ""

    def sample(self, d):
        contacts = set()
        touched = [set(), set()]
        for c in d.contact:
            a, b = int(c.geom1), int(c.geom2)
            contacts.add((a, b))
            contacts.add((b, a))
            for j, jaw in enumerate(self.jaws):
                if self.bygeom[a] == jaw:
                    touched[j].add(self.bygeom[b])
                if self.bygeom[b] == jaw:
                    touched[j].add(self.bygeom[a])
        self.controls.read(d, touched)
        fingers = touched[0] | touched[1]
        self.held = ",".join(
            name
            for name, idx in zip(PARTS, self.bodies)
            if idx in touched[0] & touched[1]
        )
        inside = []
        for i, idx in enumerate(self.bodies):
            x, y, z = d.xpos[idx]
            dist = math.hypot(x - POT[0], y - POT[1])
            supported = (self.bases[i], self.floor) in contacts
            valid = (
                dist < RADIUS - 0.031
                and supported
                and idx not in fingers
                and abs(z - FLOOR) < 0.002
            )
            self.timer[i] = self.timer[i] + 1 if valid else 0
            if self.timer[i] >= 15:
                inside.append(i)
            if i == 3:
                raised = dist > RADIUS + 0.018 and z > -0.001
                on_plate = (
                    self.bases[i],
                    self.plate,
                ) in contacts and idx not in fingers
                overhead = dist < RADIUS - 0.031 and FLOOR + 0.045 < z < FLOOR + 0.20
        depth = d.joint("plunger").qpos[0]
        if depth < 0.002:
            self.ready = True
        self.stroke = self.stroke + 1 if self.cap in fingers and depth > 0.006 else 0
        press = self.ready and self.stroke >= 3
        if press:
            self.ready = False
        slide = d.joint("pour_slide").qpos[0]
        tilt = d.joint("pour_tilt").qpos[0]
        two_fingers = self.carriage in touched[0] & touched[1]
        self.dwell = (
            self.dwell + 1 if slide > 0.122 and tilt > 1.40 and two_fingers else 0
        )
        return (
            inside,
            raised,
            on_plate,
            overhead,
            self.dwell == 3,
            press and slide < 0.009,
        )
