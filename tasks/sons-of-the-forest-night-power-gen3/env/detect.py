"""Sample at 100 Hz. Seat only after sustained, supported, released contact."""

import math

from env.layout import DOCKS, PARTS, SOCKETS


class Detector:
    def __init__(self, m):
        self.body = [m.body(n).id for n in PARTS]
        self.bases = [m.geom(n + "_base").id for n in PARTS]
        self.pads = [m.geom(f"pad{i}").id for i in range(7)]
        self.cap = m.geom("switchcap").id
        from env.controls import Controls

        self.controls = Controls(m)
        self.bygeom = m.geom_bodyid.tolist()
        self.jaws = [m.body(n + "_finger").id for n in ("left", "right")]
        self.timer = [0] * 7
        self.stroke = 0
        self.held = ""

    def sample(self, d):
        touched = [set(), set()]
        contacts = set()
        for c in d.contact:
            a, b = int(c.geom1), int(c.geom2)
            contacts.add((a, b))
            contacts.add((b, a))
            for j, jaw in enumerate(self.jaws):
                if self.bygeom[a] == jaw:
                    touched[j].add(self.bygeom[b])
                if self.bygeom[b] == jaw:
                    touched[j].add(self.bygeom[a])
        self.held = ",".join(
            name for name, idx in zip(PARTS, self.body) if idx in touched[0] & touched[1]
        )
        self.controls.read(d, touched)
        fingers = touched[0] | touched[1]
        near = None
        for i, xy in enumerate(DOCKS + SOCKETS):
            part = max(0, i - 1)
            idx = self.body[part]
            x, y, z = d.xpos[idx]
            dist = math.hypot(x - xy[0], y - xy[1])
            if i < 2 and dist < 0.097 and abs(z) < 0.003 and idx not in fingers:
                near = i
            supported = (self.bases[part], self.pads[i]) in contacts
            ok = (
                dist < 0.006
                and abs(z - 0.0006) < 0.001
                and d.xmat[idx, 8] > 0.998
                and supported
                and idx not in fingers
            )
            self.timer[i] = self.timer[i] + 1 if ok else 0
        seated = [t >= 15 for t in self.timer]
        battery = next((i for i in range(2) if seated[i]), None)
        pushed = self.bygeom[self.cap] in fingers and d.joint("plunger").qpos[0] > 0.006
        self.stroke = self.stroke + 1 if pushed else 0
        return tuple(seated[2:]), battery, near, self.stroke >= 3
