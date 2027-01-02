"""Measure the faucet stroke and free, settled contents of the stockpot."""

import math

from env.layout import FLOOR, PARTS, POT, RADIUS


def arrivals(origin, rotation, speed, spin, gravity, pot, rim, radius):
    """Flight time and catch count for a metered dose at the lower lip.

    Seven equal parcels leave different points on the rim. The rigid guide
    gives each parcel its launch velocity. Count only downward crossings of
    the open disk, allowing 2 mm for the parcel radius.
    """
    caught = 0
    last = 0.0
    for j in range(-3, 4):
        angle = j * 0.11
        local = (-0.029 * math.cos(angle), 0.029 * math.sin(angle), 0.035)
        dx, dy, dz = rotation @ local
        x, y, z = origin + (dx, dy, dz)
        if z <= rim:
            continue
        vx, vz = -speed - spin * dz, spin * dx
        flight = (vz + math.sqrt(vz * vz + 2 * gravity * (z - rim))) / gravity
        last = max(last, flight)
        if math.hypot(x + vx * flight - pot[0], y - pot[1]) < radius - 0.002:
            caught += 1
    return float(last), caught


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
        self.plate_dwell = 0
        self.plate_limit = float(m.geom("plate").size[0] - math.hypot(0.020, 0.020))
        self.rim = float(m.geom("wall0").pos[2] + m.geom("wall0").size[2])
        self.inner = float(m.geom("floor").size[0] - m.geom("wall0").size[0])
        self.gravity = float(-m.opt.gravity[2])
        self.flight = None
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
                px, py, pz = d.geom_xpos[self.plate]
                stable = (
                    (self.bases[i], self.plate) in contacts
                    and idx not in fingers
                    and math.hypot(x - px, y - py) < self.plate_limit
                    and abs(z - pz - 0.002) < 0.001
                    and d.xmat[idx, 8] > 0.995
                )
                self.plate_dwell = self.plate_dwell + 1 if stable else 0
                on_plate = self.plate_dwell >= 15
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
        if self.dwell == 3 and self.flight is None:
            cup = d.body("cup")
            delay, count = arrivals(
                cup.xpos,
                cup.xmat.reshape(3, 3),
                d.joint("pour_slide").qvel[0],
                d.joint("pour_tilt").qvel[0],
                self.gravity,
                d.geom_xpos[self.floor],
                self.rim,
                self.inner,
            )
            self.flight = (d.time + delay, count)
        delivery = False
        if self.flight is not None and d.time >= self.flight[0]:
            delivery = "caught" if self.flight[1] >= 6 else "spilled"
            self.flight = None
        return (
            inside,
            raised,
            on_plate,
            overhead,
            delivery,
            press and slide < 0.009,
        )
