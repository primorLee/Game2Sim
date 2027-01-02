"""Observe both finger pairs and real supports in the same MuJoCo step."""

from math import hypot

from env.layout import LANE, PITCH
from env.rules import NUMBERS


class Detector:
    def __init__(self, m, sign, tray):
        self.sign, self.tray = sign, tray
        self.idx = m.body("wrench").id
        self.bygeom = m.geom_bodyid.tolist()
        self.fingers = [
            m.body(prefix + j + "_finger").id
            for prefix in ("", "B_")
            for j in ("left", "right")
        ]
        self.sills = {m.geom(n).id for n in ("sill", "bay1_sill", "bay2_sill")}
        self.pad = m.geom("tray").id
        self.handle = m.geom("grille_handle").id
        self.opened = False
        self.counts = {}
        self.held = ""

    def stable(self, key, value, n):
        self.counts[key] = self.counts.get(key, 0) + 1 if value else 0
        return self.counts[key] >= n

    def concealed(self, d):
        # A sightline from the aisle must hit the solid cistern before either
        # grip or either end of the tool. Intersect each segment with its front.
        x0, y0 = self.tray
        eye = (x0, y0 - 2 * PITCH - 0.67, 0.105)
        for name in ("west", "east", "ring_proxy", "fork1", "fork-1"):
            x, y, z = d.geom(name).xpos
            if y <= eye[1]:
                return False
            u = 0.518 / (y - eye[1])
            if not 0 < u < 1 or abs(u * (x - x0)) > 0.209:
                return False
            if (
                not 0
                <= eye[2]
                + u * (z + (0.023 if name in ("west", "east") else 0.006) - eye[2])
                <= 0.074
            ):
                return False
        return True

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
        bay = max(0, min(2, round(-float(y) / PITCH)))
        y += bay * PITCH
        drives = (d.qpos[0], d.qpos[10])
        docked = all(abs(q - bay * PITCH) < 0.015 for q in drives)
        lane = None
        if abs(x) < 0.024:
            if abs(abs(y) - LANE) > 0.102 or not 0.045 < z < 0.206:
                lane = "outside"
            else:
                lane = "vent" if y * self.sign > 0 else "scanner"
        on_target = (
            bay == 2
            and docked
            and self.pad in contact
            and self.concealed(d)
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
                and abs(cy + PITCH + self.sign * 0.26) < 0.035
                and abs(cz - 0.19) < 0.03
            )

        call = d.site("B_tcp").xpos
        diversion = (
            abs(call[0] - 0.335) < 0.035
            and abs(call[1] + self.sign * 0.26) < 0.035
            and abs(call[2] - 0.19) < 0.03
            and not any(f[2:])
        )
        return dict(
            diversion=self.stable("diversion", diversion, 25),
            bay=bay if docked else -1,
            left_free=self.stable(
                "left_free",
                bay == 1
                and docked
                and at_check("tcp", -1, any(f[:2]))
                and b
                and x > 0.155,
                25,
            ),
            right_free=self.stable(
                "right_free",
                bay == 1
                and docked
                and at_check("B_tcp", 1, any(f[2:]))
                and a
                and x < -0.155,
                25,
            ),
            back=self.stable(
                "back", a and not any(f[2:]) and x < -0.155 and z > 0.066, 8
            ),
            opened=self.opened,
            clear=d.joint("slide").qpos[0] > 0.190,
            raised=self.stable("lift", a and x < -0.15 and z > 0.065, 8),
            opening=lane,
            shared=self.stable(
                "shared",
                a
                and b
                and z > 0.076
                and not self.sills.intersection(contact)
                and lane in ("vent", "scanner"),
                round(NUMBERS["shared_s"] * 100),
            ),
            sole=self.stable(
                "sole", b and not any(f[:2]) and x > 0.155 and z > 0.066, 8
            ),
            rest=self.stable("rest", on_target, round(NUMBERS["rest_s"] * 100)),
            unattended=self.stable(
                "sill", self.sills.intersection(contact) and not any(f), 10
            ),
            lost=z < -0.05,
        )
