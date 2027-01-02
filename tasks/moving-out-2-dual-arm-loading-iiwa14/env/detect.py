"""Positive contact forces, oriented envelopes and velocity. No policy inputs."""

from .layout import DECKS, ITEMS


def within(deck, x, y, dx, dy):
    a, b, w, h = DECKS[deck]
    return abs(x - a) + dx <= w * 0.5 and abs(y - b) + dy <= h * 0.5


def steady(supported, touched, v2, w2):
    return supported and not touched and v2 < 0.01**2 and w2 < 0.1**2


class Detector:
    def __init__(self, m):
        import numpy as np

        self.np = np
        self.ids = [m.body(i).id for i in ITEMS]
        self.names = []
        self.kind = []
        for j, b in enumerate(m.geom_bodyid):
            name = m.body(int(b)).name if b else (m.geom(j).name or f"static_{j}")
            self.names.append(name)
            if b in self.ids or (not b and name in DECKS):
                tag = name
            elif b and name.startswith(("L", "R")):
                tag = name[0] + ("pad" if name.endswith("finger") else "arm")
            else:
                tag = "scene"
            self.kind.append(tag)
        # Conservative local envelope includes both drawer pulls and lifting tabs.
        self.half = np.array([[0.386, 0.161, 0.14]] + [[0.108, 0.081, 0.131]] * 4)

    def sense(self, d, vel):
        np = self.np
        ext = np.einsum(
            "ijk,ik->ij", abs(d.xmat[self.ids, :6].reshape(-1, 2, 3)), self.half
        )
        inside = {}
        for item, (x, y, _), (dx, dy) in zip(ITEMS, d.xpos[self.ids], ext):
            if y < 1.40:
                continue
            deck = "target" if y > 2.8 else "shelf"
            if within(deck, x, y, dx, dy):
                inside[item] = deck
        supported = set()
        touch = set()
        pairs = set()
        self.fingers = set()
        self.lift = []
        self.cabinet_on_target = False
        con = d.contact
        for ci, ((g, h), addr) in enumerate(zip(con.geom, con.efc_address)):
            if addr < 0 or d.efc_force[addr] <= 1e-5:
                continue
            a, b = self.kind[g], self.kind[h]
            sign = -1
            if b in ITEMS:
                a, b, sign = b, a, 1
            if a in ITEMS:
                if b in DECKS:
                    if a == "cabinet" and b == "target":
                        self.cabinet_on_target = True
                    if inside.get(a) == b:
                        supported.add(a)
                    continue
                if b.endswith(("arm", "pad")):
                    touch.add(a)
                    if b.endswith("pad"):
                        pad = g if sign == 1 else h
                        self.fingers.add((a, self.names[pad]))
                        if a == "cabinet":
                            self.lift.append((ci, int(b[0] == "R"), sign))
                        continue
            pairs.add("/".join(sorted((self.names[g], self.names[h]))))
        v = vel[24:].reshape(-1, 6)
        sq = (v * v).reshape(-1, 2, 3).sum(axis=2)
        eligible = {
            a
            for a, (v2, w2) in zip(ITEMS, sq)
            if a in supported and steady(True, a in touch, v2, w2)
        }
        return inside, eligible, touch, pairs
