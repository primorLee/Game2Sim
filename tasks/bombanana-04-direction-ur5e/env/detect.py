"""Motion thresholds in metres or radians. An event needs a real contact."""

from .scene import PADS


class Edges:
    def __init__(self, m):
        self.names = (
            ["lid", "drift"] + ["slot" + str(i) for i in range(4)] + ["key_" + k for k in PADS]
        )
        self.q = [m.joint(n).qposadr[0] for n in self.names]
        self.touch = {}
        self.last = {}
        self.active = set()
        self.had_lid = False
        self.returning = False
        self.actors = {
            i: n[0] for i in range(m.ngeom) if (n := m.geom(i).name) and n[:2] in ("A_", "B_", "C_")
        }
        objs = (
            ["lid_plate", "drift_tab"]
            + ["knob" + str(i) for i in range(4)]
            + ["pad_" + k for k in PADS]
        )
        self.objects = {m.geom(n).id: i for i, n in enumerate(objs)}
        self.objects[m.geom("lift").id] = 0
        self.projectiles = {
            m.geom(n + "_pellet").id: (n, m.geom(n + "_target").id, m.joint(n + "_trip").qposadr[0])
            for n in ("lamp", "radio")
        }
        self.released = {}
        self.struck = set()
        self.peak = {}
        self.trips = {}

    def poll(self, d, game):
        contacts = {}
        if game.over:
            return
        if d.ncon:
            for a, b in d.contact.geom:
                for prop, other in ((a, b), (b, a)):
                    if prop not in self.projectiles:
                        continue
                    kind, plate, idx = self.projectiles[prop]
                    if other in self.actors and kind not in self.released:
                        self.released[kind] = self.actors[other]
                        game.tell("prop_contact", device=kind, actor=self.actors[other])
                    if other == plate and kind in self.released and kind not in self.struck:
                        self.trips[kind] = d.time
                # A helper cannot hold the service control below its stop.
                for arm, part in ((a, b), (b, a)):
                    if (
                        self.objects.get(part) == 1
                        and self.actors.get(arm) in ("B", "C")
                        and "operator_only" not in game.off
                    ):
                        game.happen("service_interference", actor=self.actors[arm])
                        return
                if a in self.actors and b in self.objects:
                    contacts[self.objects[b]] = self.actors[a]
                if b in self.actors and a in self.objects:
                    contacts[self.objects[a]] = self.actors[b]
        for kind, plate, idx in self.projectiles.values():
            if kind not in self.trips or kind in self.struck:
                continue
            if d.time - self.trips[kind] < 0.05 and d.qpos[idx] > 0.0007:
                self.struck.add(kind)
                game.happen(
                    "prop_hit",
                    device=kind,
                    actor=self.released[kind],
                    deflection_mm=round(float(1000 * d.qpos[idx]), 3),
                )
        self.touch.update(contacts)
        for i in contacts:
            self.last[i] = d.time
        q = d.qpos
        if 0 in contacts and q[self.q[0]] > 0.012:
            self.had_lid = True
        if not game.opened and self.had_lid and q[self.q[0]] > 1.38:
            game.happen("lid_open", actor=self.touch[0])
        if not game.opened or game.over:
            return
        if q[self.q[1]] >= 0.166:
            game.happen("drift_limit")
            return
        if 1 in contacts and q[self.q[1]] > 0.037:
            self.returning = True
        if self.returning and q[self.q[1]] < 0.029:
            game.tell("returned", actor=self.touch[1])
            self.returning = False
        for i in range(2, 10):
            value = q[self.q[i]]
            if i in self.active and abs(value) < (0.016 if i < 6 else 0.0016):
                self.active.remove(i)
            if i in self.active or d.time - self.last.get(i, -1.0) > 0.085:
                continue
            if i < 6 and abs(value) >= 0.026:
                self.active.add(i)
                game.happen(
                    "color_detent",
                    slot=i - 2,
                    direction="up" if value > 0 else "down",
                    actor=self.touch[i],
                )
            if i >= 6 and value >= 0.004:
                self.active.add(i)
                game.happen("pad_press", direction=self.names[i][4:], actor=self.touch[i])
