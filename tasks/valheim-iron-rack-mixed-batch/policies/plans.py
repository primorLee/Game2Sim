"""Tend the fire and serve two waves. Only the first retrieval cue changes."""

from env.layout import BAYS, DRAWER, FIRE, GRATE, PLATE, PORTIONS, PRESS, SERVE
from env.pipeline.agent import Player
from env.pipeline.hardware import DECK
from env.pipeline.session import Controller

# Vertical shifts in metres relative to the approach for the wooden log.
# The narrow xArm7 pads catch the tapered crown at the log height, letting
# a free cut roll. Seat both faces lower for every cut and every layout.
PAD_SHIFT = {"stretch": -0.007, "xarm": -0.005, "panda": 0.0}


def prepare_pads(robot, key):
    robot.grip_hold = {"panda": 99.0, "xarm": 132.0, "stretch": 0.003}[key]
    if key == "stretch":
        robot.grip_open = 0.016


class Cook(Controller):
    def move(self, phase, *args, **kwargs):
        phase = phase.replace("the furnace", "the firebox").replace(
            "the rim", "the log"
        )
        super().move(phase, *args, **kwargs)

    def light(self):
        self.pull(DRAWER)
        self.transfer("wood", "feed", (FIRE, -0.406))
        self.push(FIRE)
        self.require(
            self.g.ready, "feed_missed", position=self.s.at("wood").round(4).tolist()
        )
        self.press(PRESS)
        self.require(self.g.fire, "cold")
        prepare_pads(self.r, self.key)

    def take(self, name, plate=False):
        slot = self.s.cfg["columns"][name]
        if plate:
            where = "platter"
            xy = SERVE[slot]
            h = PLATE
        else:
            where = "rack"
            xy = BAYS[slot]
            h = GRATE
        self.transfer(name, where, xy, DECK + h, offset=PAD_SHIFT[self.key])
        ready = (name in self.g.on_tray) if plate else self.g.active.get(name) == slot
        self.require(
            ready,
            "misplaced",
            item=name,
            goal=where,
            location=self.s.at(name).round(4).tolist(),
            contact=self.s.contact_names(name),
        )

    def wait_for(self, name):
        self.require(name in self.g.active, "not_on_grate", item=name)
        cmd = self.s.d.ctrl.copy()
        if self.key == "stretch":
            cmd[:2] = 0
        while self.g.state[name] == "raw":
            self.s.step(cmd, "Watch " + name)


def tend(sim, first, *, delay_before=0, delay_after=0):
    c = Cook(sim)
    c.light()
    c.take("B1")
    c.take("L1")
    c.wait_for(first)
    if delay_before:
        Player(sim).hold(delay_before)
    c.take("B1", True)
    if delay_after:
        Player(sim).hold(delay_after)
    c.wait_for("L1")
    c.take("L1", True)
    for n in ("L2", "B2", "L3"):
        c.take(n)
    for n in ("B2", "L2", "L3"):
        c.wait_for(n)
        c.take(n, True)


def win(sim):
    tend(sim, "B1")


def lose(sim):
    tend(sim, "L1")


def shortcut(sim):
    cook = Cook(sim)
    cook.light()
    for name in PORTIONS:
        cook.take(name, True)


def nothing(player):
    player.hold(360)
