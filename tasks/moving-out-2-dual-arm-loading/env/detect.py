"""World-space footprints, support, robot contact and motion. No timing or scoring."""

from .layout import BAY, ITEMS


def within(x, y, dx, dy):
    return (
        BAY[0] <= x - dx and x + dx <= BAY[1] and BAY[2] <= y - dy and y + dy <= BAY[3]
    )


def steady(supported, touched, linear_sq, angular_sq):
    return supported and not touched and linear_sq < 0.010**2 and angular_sq < 0.10**2


class Detector:
    def __init__(self, m):
        import numpy as np

        self.np = np
        self.m = m
        self.ids = [m.body(i).id for i in ITEMS]
        self.geoms = [
            j
            for j, b in enumerate(m.geom_bodyid)
            if b in self.ids and m.geom_contype[j]
        ]
        self.size = m.geom_size[self.geoms]
        self.keys = [ITEMS[self.ids.index(m.geom_bodyid[j])] for j in self.geoms]
        self.deck = m.geom("deck").id
        self.names = [
            m.body(int(b)).name if b else m.geom(j).name
            for j, b in enumerate(m.geom_bodyid)
        ]
        self.kind = []
        for j, b in enumerate(m.geom_bodyid):
            name = m.body(int(b)).name
            if b in self.ids:
                self.kind.append(ITEMS[self.ids.index(b)])
            elif name.startswith(("L", "R")):
                self.kind.append(
                    name[0] + ("pad" if name.endswith("finger") else "arm")
                )
            elif j == self.deck:
                self.kind.append("deck")
            else:
                self.kind.append("scene")

    def sense(self, d, vel):
        np = self.np
        # Project each oriented collision box, including both raised handles.
        half = np.einsum(
            "ijk,ik->ij", abs(d.geom_xmat[self.geoms, :6].reshape(-1, 2, 3)), self.size
        )
        inside = set(ITEMS)
        for item, (x, y, _), (dx, dy) in zip(self.keys, d.geom_xpos[self.geoms], half):
            if not within(x, y, dx, dy):
                inside.discard(item)
        deck = set()
        touch = set()
        pairs = set()
        contacts = d.contact
        for (g, h), address in zip(contacts.geom, contacts.efc_address):
            if address < 0 or d.efc_force[address] <= 1e-5:
                continue
            a, b = self.kind[g], self.kind[h]
            if b in ITEMS:
                a, b = b, a
            if a in ITEMS:
                if b == "deck":
                    deck.add(a)
                    continue
                if b.endswith(("arm", "pad")):
                    touch.add(a)
                    if b.endswith("pad") and (a == "bar" or a[0] == b[0]):
                        continue
            pairs.add("/".join(sorted((self.names[g], self.names[h]))))
        speeds = vel[18:].reshape(-1, 6)
        sq = (speeds * speeds).reshape(-1, 2, 3).sum(axis=2)
        eligible = {
            name
            for name, (v, w) in zip(ITEMS, sq)
            if name in inside and steady(name in deck, name in touch, v, w)
        }
        return inside, eligible, deck, touch, pairs
