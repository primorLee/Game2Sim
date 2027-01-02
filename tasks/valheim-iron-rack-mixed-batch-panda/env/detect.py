"""Measure fire, grip, flex contact, exposure and collection in the same solve."""

import mujoco as mj

from .cuts import SIZES, configure, flex
from .layout import (
    BOARD,
    DRAWER,
    FIRE,
    GRATE,
    ITEMS,
    PLATE,
    PORTIONS,
    PREP_Y,
    PRESS,
    RACK_Y,
    SERVE_Y,
    X,
    layout,
)
from .pipeline.hardware import DECK
from .pipeline.session import Simulation
from .pipeline.stage import Bench
from .rules import STABLE


def scene(key, cfg):
    bench = Bench(key, cfg["base"])
    configure(bench)
    bench.drawer(DRAWER)
    bench.plunger(PRESS)
    bench.stock(
        "wood",
        cfg["initial"]["wood"],
        (0.026, 0.035, 0.024),
        0.128,
        friction=0.31,
        base=DECK + 0.016,
    )
    for name in PORTIONS:
        flex(
            bench.world,
            name,
            (*cfg["initial"][name], DECK + BOARD + SIZES[name[0]][2] / 2 + 0.00025),
        )
    bench.box("board", (X[2], PREP_Y, DECK + BOARD / 2), (0.568, 0.111, BOARD))
    bench.box("pan", (X[2], SERVE_Y, DECK + PLATE / 2), (0.568, 0.101, PLATE))
    for i, x in enumerate(X):
        bench.box("grill" + str(i), (x, RACK_Y, DECK + GRATE - 0.0035), (0.101, 0.096, 0.007))
    bench.box("firebed", (X[2], RACK_Y, DECK + 0.006), (0.564, 0.101, 0.012))
    bench.box("firewall", (X[2], -0.694, DECK + 0.048), (0.61, 0.052, 0.096))
    bench.box("fire_back", (X[2], -0.855, DECK + 0.34), (0.827, 0.258, 0.68))
    bench.box("chimney", (X[2], -0.892, DECK + 0.945), (0.546, 0.23, 0.53))
    bench.box("stone sill", (0, -1.106, 0.416), (3.4, 0.268, 0.832))
    for sign in (-1, 1):
        bench.cylinder(
            "lantern" + str(sign), (sign * 0.579, -0.744, DECK + 0.126), 0.064, 0.252
        )
        bench.cylinder(
            "pitcher" + str(sign), (sign * 0.593, -0.578, DECK + 0.128), 0.063, 0.256
        )
    bench.box("crossbar", (X[2], -0.705, DECK + 0.342), (0.69, 0.025, 0.025))
    for i in (-1, 1):
        bench.box(
            "iron_leg" + str(i), (X[2] + 0.301 * i, -0.705, DECK + 0.19), (0.031, 0.035, 0.38)
        )
    for i, x in enumerate(X):
        bench.box("hook" + str(i), (x - 0.013, -0.705, DECK + 0.282), (0.036, 0.014, 0.118))
    bench.box("air pipe", (0.406, -0.539, DECK + 0.011), (0.020, 0.105, 0.018))
    for i in (-1, 1):
        bench.cylinder("bowl" + str(i), (i * 0.572, -0.403, DECK + 0.035), 0.075, 0.07)
        bench.box("side_chest" + str(i), (i * 1.475, -0.25, 0.32), (0.45, 1.207, 0.64))
        bench.box("woodpile" + str(i), (i * 1.49, -0.315, 0.783), (0.326, 0.741, 0.257))
    return bench


class Hearth(Simulation):
    instruction = (
        "Pull the log drawer, push one log into the firebox and press the bellows. "
        "Cook two boar and three lox portions on the five-bay iron rack. "
        "Serve all five together on the long platter. Do not let them turn to coal."
    )

    def __init__(self, key, seed, game):
        cfg = layout(seed)
        super().__init__(key, seed, game, cfg, scene(key, cfg))
        self.bodies = dict.fromkeys(ITEMS)
        self.bodies["wood"] = self.d.body("wood")
        self.log = self.m.geom("wood").id
        self.feed = self.m.geom("bench").id
        self.pan = self.m.geom("pan").id
        self.grills = {self.m.geom("grill" + str(i)).id: i for i in range(5)}
        self.contacts = {n: set() for n in ITEMS}
        self.still = dict.fromkeys(PORTIONS, 0)
        self.at_mouth = False
        self.push_start = None
        self.last_push_y = None
        self.push_samples = 0
        self.pushed = False
        self.flanks = {}
        self.flex_id = {}
        for i, name in enumerate(PORTIONS):
            j = mj.mj_name2id(self.m, mj.mjtObj.mjOBJ_FLEX, name)
            assert j == i
            self.flex_id[j] = name
            start = self.m.flex_vertadr[j]
            self.flanks[name] = self.d.flexvert_xpos[start : start + self.m.flex_vertnum[j]]
        self.positions = lambda: self.d.flexvert_xpos.reshape(5, -1, 3).mean(axis=1)
        self.previous = self.positions()

    def at(self, n):
        if n == "wood":
            return self.bodies[n].xpos.copy()
        return self.flanks[n].mean(axis=0)

    def half_height(self, n):
        return 0.024 if n == "wood" else SIZES[n[0]][2] / 2

    def holding(self, n):
        c = self.contacts[n]
        return self.robot.has_both(c) and c <= self.fingers

    def contact_names(self, n):
        return sorted(
            self.m.geom(j).name or self.m.body(self.m.geom_bodyid[j]).name
            if j >= 0
            else "other portion"
            for j in self.contacts[n]
        )

    def feed_status(self):
        c = self.contacts["wood"]
        x, y, z = self.bodies["wood"].xpos
        # Impacts occasionally lift the log a fraction of a millimetre.
        # Keep the travel history only inside a 2 mm layer on the feed.
        supported = self.feed in c
        upright = self.bodies["wood"].xmat[8] > 0.994
        in_lane = abs(x - FIRE) < 0.040 and abs(z - DECK - 0.024) < 0.002
        jumped = self.last_push_y is not None and abs(self.last_push_y - y) > 0.005
        self.last_push_y = float(y)
        if not in_lane or not upright or jumped:
            self.at_mouth = False
            self.push_start = None
            self.push_samples = 0
            self.pushed = False
            return False
        if (
            "wood" in self.game.lifted
            and y > -0.447
            and supported
            and len(c) == 1
            and not self.at_mouth
        ):
            self.at_mouth = True
        if self.at_mouth and self.fingers.intersection(c) and not self.pushed:
            if self.push_start is None and y > -0.448 and supported:
                self.push_start = float(y)
            if self.push_start is not None:
                self.push_samples += 1
                if self.push_start - y > 0.093 and self.push_samples >= 5 and supported:
                    self.pushed = True
                    self.game.tell(
                        "push",
                        item="wood",
                        travel=round(self.push_start - float(y), 5),
                        samples=self.push_samples,
                    )
        return bool(
            self.pushed
            and supported
            and len(c) == 1
            and abs(y + 0.581) < 0.042
            and self.bodies["wood"].cvel @ self.bodies["wood"].cvel < 0.0025
        )

    def observe(self, pairs, finger_contacts, stroke):
        for c in self.contacts.values():
            c.clear()
        for (a, b), (i, j) in zip(pairs, self.d.contact.flex):
            if i >= 0:
                self.contacts[self.flex_id[i]].add(int(b))
            if j >= 0:
                self.contacts[self.flex_id[j]].add(int(a))
            if a == self.log:
                self.contacts["wood"].add(int(b))
            if b == self.log:
                self.contacts["wood"].add(int(a))
        g = self.game
        if self.in_transit and not self.holding(self.in_transit):
            g.tell(
                "lost_grip", item=self.in_transit, contacts=self.contact_names(self.in_transit)
            )
            g.end("transport_failed")
            return
        if (
            "wood" not in g.lifted
            and self.holding("wood")
            and self.bodies["wood"].xpos[2] > 0.812
        ):
            g.carry("wood")
        g.stoke(self.feed_status(), self.opened, stroke)
        contacts = {}
        tray = set()
        p = self.positions()
        for index, n in enumerate(PORTIONS):
            x, y, z = p[index]
            c = self.contacts[n]
            if z > 0.812 and self.holding(n):
                g.carry(n)
            hot = [self.grills[o] for o in c if o in self.grills]
            if len(hot) == 1 and abs(x - X[hot[0]]) < 0.052 and abs(y - RACK_Y) < 0.049:
                contacts[n] = hot[0]
            if (
                self.pan in c
                and len(c) == 1
                and abs(x - X[2]) < 0.269
                and abs(y - SERVE_Y) < 0.043
                and abs(z - DECK - PLATE - self.half_height(n)) < 0.005
                and max(abs(p[index] - self.previous[index])) < 0.00038
            ):
                self.still[n] += 1
            else:
                self.still[n] = 0
            if self.still[n] >= STABLE:
                tray.add(n)
        self.previous = p
        g.tick(contacts)
        if tray or g.on_tray:
            g.plate(tray, len(tray) == 5 and self.robot.center()[2] > 0.812)

    def hud(self):
        g = self.game
        return dict(
            clock=round(g.ticks * 0.01, 2),
            remaining=(g.limit - g.ticks) / 100,
            score=g.score,
            benchmark=g.benchmark,
            drawer=self.opened,
            fuel=g.ready,
            fire=g.fire,
            heat={n: v / 100 for n, v in g.heat.items()},
            state=g.state.copy(),
            bays=g.active.copy(),
            plated=sorted(g.on_tray),
            delivered=sorted(g.served),
            reason=g.reason,
        )
