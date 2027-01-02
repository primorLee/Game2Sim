"""Observe both finger pairs and real supports in the same MuJoCo step."""

from math import hypot

from env.layout import LANE
from env.rules import NUMBERS


class Detector:
    def __init__(self, m, sign, tray):
        self.sign, self.tray = sign, tray
        self.idx = m.body("wrench").id
        self.bygeom = m.geom_bodyid.tolist()
        self.fingers = [
            m.body(prefix + j + "_finger").id for prefix in ("", "B_") for j in ("left", "right")
        ]
        self.sill, self.pad = [m.geom(name).id for name in ("sill", "tray")]
        self.handle = m.geom("grille_handle").id
        self.opened = False
        self.counts = {}
        self.held = ""

    def stable(self, key, value, n):
        self.counts[key] = self.counts.get(key, 0) + 1 if value else 0
        return self.counts[key] >= n

    def sample(self, d):
        contact = set()
        touching = set()
        for c in d.contact:
            a, b = int(c.geom1), int(c.geom2)
            if a == self.handle:
                touching.add(self.bygeom[b])
            if b == self.handle:
                touching.add(self.bygeom[a])
            if self.bygeom[a] == self.idx:
                contact.add(b)
            if self.bygeom[b] == self.idx:
                contact.add(a)
        bodies = {self.bygeom[i] for i in contact}
        f = [j in bodies for j in self.fingers]
        a, b = all(f[:2]), all(f[2:])
        self.held = ("A" if a else "") + ("B" if b else "")
        x, y, z = d.xpos[self.idx]
        lane = None
        if abs(x) < 0.024:
            if abs(abs(y) - LANE) > 0.102 or not 0.045 < z < 0.206:
                lane = "outside"
            else:
                lane = "vent" if y * self.sign > 0 else "scanner"
        on_target = (
            self.pad in contact
            and not any(f)
            and hypot(x - self.tray[0], y - self.tray[1]) < 0.022
            and abs(z - 0.004) < 0.002
            and d.xmat[self.idx, 8] > 0.995
        )
        opened = d.joint("shutter").qpos[0] > 0.235
        engaged = self.stable("open", opened and set(self.fingers[:2]) <= touching, 3)
        self.opened = bool(opened and (self.opened or engaged))

        def at_check(site, side, held):
            cx, cy, cz = d.site(site).xpos
            return (
                not held
                and abs(cx - side * 0.335) < 0.035
                and abs(cy + self.sign * 0.26) < 0.035
                and abs(cz - 0.19) < 0.03
            )

        return dict(
            left_free=self.stable(
                "left_free", at_check("tcp", -1, any(f[:2])) and b and x > 0.155, 25
            ),
            right_free=self.stable(
                "right_free", at_check("B_tcp", 1, any(f[2:])) and a and x < -0.155, 25
            ),
            back=self.stable("back", a and not any(f[2:]) and x < -0.155 and z > 0.066, 8),
            opened=self.opened,
            clear=d.joint("slide").qpos[0] > 0.190,
            raised=self.stable("lift", a and x < -0.15 and z > 0.065, 8),
            opening=lane,
            shared=self.stable(
                "shared",
                a and b and z > 0.076 and self.sill not in contact and lane in ("vent", "scanner"),
                round(NUMBERS["shared_s"] * 100),
            ),
            sole=self.stable("sole", b and not any(f[:2]) and x > 0.155 and z > 0.066, 8),
            rest=self.stable("rest", on_target, round(NUMBERS["rest_s"] * 100)),
            unattended=self.stable("sill", self.sill in contact and not any(f), 10),
            lost=z < -0.05,
        )
