"""From contact measurements to recipes. No actions are inferred from plan names."""

import mujoco as mj

from .layout import (
    BARS,
    DRAWER,
    FIRE,
    FORM,
    HALF,
    ITEMS,
    MASS,
    ORE,
    PRESS,
    layout,
    park,
)
from .pipeline.hardware import DECK
from .pipeline.session import Simulation
from .pipeline.stage import Bench
from .rules import STABLE


def scene(key, cfg):
    s = Bench(key, cfg["base"])
    s.drawer(DRAWER)
    s.plunger(PRESS)
    s.box("kiln", (FIRE, -0.815, DECK + 0.086), (0.130, 0.258, 0.172))
    s.box("brick arch", (FIRE, -0.855, DECK + 0.353), (0.348, 0.271, 0.423))
    s.box("flue", (FIRE, -0.929, DECK + 0.828), (0.268, 0.242, 0.533))
    s.box("hearth", (FIRE, -0.865, DECK + 0.081), (0.310, 0.144, 0.162))
    s.box("tools", (0.282, -0.892, DECK + 0.216), (0.455, 0.152, 0.228))
    s.box("rock ledge", (0, -1.103, 0.413), (3.4, 0.275, 0.826))
    for i in (-1, 1):
        s.cylinder("lantern" + str(i), (i * 0.548, -0.77, DECK + 0.102), 0.052, 0.204)
        s.cylinder("cup" + str(i), (i * 0.597, -0.898, 0.839), 0.047, 0.251)
    for i, x in enumerate((0.055, 0.152, 0.233, 0.333, 0.430)):
        s.cylinder(
            "jar" + str(i),
            (x, -0.761 - 0.033 * (i % 2), DECK + 0.037),
            0.029 + 0.003 * i,
            0.074,
        )
    for name in ITEMS:
        active = name in cfg["initial"]
        body = s.stock(
            name,
            cfg["initial"][name] if active else park(name),
            HALF[name],
            MASS[name],
            active,
            base=DECK + (0.016 if name == "ore1" else 0),
        )
        if name in ORE:
            body.find("geom").attrib.update(priority="1", friction=".31 .003 .0005")
        if name == "anvil":
            body.remove(body.find("geom"))
            for tag, size, z, mass in (
                ("foot", (0.05, 0.068, 0.012), -0.024, 0.061),
                ("waist", (0.031, 0.048, 0.020), -0.008, 0.046),
                ("face", (0.050, 0.084, 0.028), 0.016, 0.083),
            ):
                s.box("anvil_" + tag, (0, 0, z), size, body, mass=mass)
    return s


class Forge(Simulation):
    instruction = (
        "Smelt three bars, then craft a chest and an anvil, in that order. "
        "Use the ore drawer, furnace feed and bench press. "
        "Deliver both products to the teal strip at the back of the workbench."
    )

    def __init__(self, key, seed, game):
        cfg = layout(seed)
        super().__init__(key, seed, game, cfg, scene(key, cfg))
        self.bodies = {n: self.d.body(n) for n in ITEMS}
        self.owners = {
            j: n
            for n, b in self.bodies.items()
            for j in range(
                self.m.body_geomadr[b.id], self.m.body_geomadr[b.id] + self.m.body_geomnum[b.id]
            )
        }
        self.contacts = {n: set() for n in ITEMS}
        self.bench = self.m.geom("bench").id
        self.still = {n: 0 for n in ITEMS}
        self.desk = set()
        self.pushed = set()
        self.feeding = None
        self.travel = 0.0
        self.trace_y = None

    def at(self, n):
        return self.bodies[n].xpos.copy()

    def half_height(self, n):
        return HALF[n][2]

    def holding(self, n):
        c = self.contacts[n]
        return self.robot.has_both(c) and c <= self.fingers

    def contact_names(self, n):
        return sorted(
            self.m.geom(j).name or self.m.body(self.m.geom_bodyid[j]).name
            for j in self.contacts[n]
        )

    def materialize(self, n, xyz, active):
        # Only called at an inventory transition. Inactive stock is under the floor.
        body = self.bodies[n].id
        self.m.body_gravcomp[body] = 0 if active else 1
        joint = self.d.joint(n + "_joint")
        joint.qpos[:] = [*xyz, 1, 0, 0, 0]
        joint.qvel[:] = 0
        self.still[n] = 0
        self.desk.discard(n)

    def recipe(self, inputs, result):
        where = (FIRE, -0.581) if result in BARS else FORM
        for n in sorted(inputs):
            self.materialize(n, park(n), False)
        xyz = (*where, DECK + HALF[result][2] + 0.0004)
        self.materialize(result, xyz, True)
        mj.mj_forward(self.m, self.d)
        self.game.tell("created", item=result, position=xyz)

    def observe(self, pairs, finger_contacts, stroke):
        g = self.game
        for c in self.contacts.values():
            c.clear()
        for a, b in pairs:
            if a in self.owners:
                self.contacts[self.owners[a]].add(b)
            if b in self.owners:
                self.contacts[self.owners[b]].add(a)
        if self.in_transit and not self.holding(self.in_transit):
            g.tell(
                "lost_grip", item=self.in_transit, contacts=self.contact_names(self.in_transit)
            )
            g.end("transport_failed")
            return
        forge = set()
        desk = set()
        output = set()
        for n in ITEMS:
            if n not in g.live:
                continue
            body = self.bodies[n]
            x, y, z = body.xpos
            c = self.contacts[n]
            if z > 0.812 and self.holding(n):
                g.carry(n)
            if n in ORE and n in g.lifted and self.bench in c and abs(x - FIRE) < 0.040:
                if y > -0.448 and len(c) == 1 and self.feeding != n:
                    self.feeding = n
                    self.travel = 0.0
                    self.trace_y = None
                if self.feeding == n and self.fingers.intersection(c):
                    if self.trace_y is None:
                        self.trace_y = float(y)
                    self.travel = self.trace_y - float(y)
                    if self.travel > 0.093 and n not in self.pushed:
                        self.pushed.add(n)
                        g.tell("push", item=n, travel=round(self.travel, 5))
            if (
                self.bench not in c
                or len(c) != 1
                or abs(z - DECK - HALF[n][2]) > 0.004
                or body.xmat[8] < 0.995
                or body.cvel @ body.cvel > 0.0025
            ):
                self.still[n] = 0
                continue
            self.still[n] += 1
            if self.still[n] < STABLE:
                continue
            if n in self.pushed and abs(x - FIRE) < 0.037 and abs(y + 0.581) < 0.042:
                forge.add(n)
            if abs(x) < 0.185 and -0.550 < y < -0.345:
                desk.add(n)
            if abs(x) < 0.177 and abs(y + 0.613) < 0.039:
                output.add(n)
        self.desk = desk
        if g.ticks % 5 == 0 or stroke:
            clear = self.robot.center()[2] > 0.808
            if not self.opened:
                return
            action = g.evaluate(desk, forge, output, clear, stroke)
            if action:
                self.recipe(*action)
            elif stroke and not g.over:
                g.tell("incomplete", ready=sorted(desk))
                if g.score == 4 and len(desk) == 4 and len(g.placements) >= 5:
                    g.end("four_distinct")

    def hud(self):
        g = self.game
        return dict(
            clock=round(g.ticks * 0.01, 2),
            remaining=(g.limit - g.ticks) / 100,
            score=g.score,
            benchmark=g.benchmark,
            ingots=min(3, g.score),
            stock=[sum(n.startswith(a) for n in g.live) for a in ("Fe", "Pb")],
            chest=list(g.chest_metals),
            anvil=list(g.anvil_metals),
            workbench={
                "wood": 4 * sum(name.startswith("wood") for name in self.desk),
                "Fe": sum(name.startswith("Fe") for name in self.desk),
                "Pb": sum(name.startswith("Pb") for name in self.desk),
            },
            delivered=sorted(g.delivered),
            drawer=self.opened,
            reason=g.reason,
        )
