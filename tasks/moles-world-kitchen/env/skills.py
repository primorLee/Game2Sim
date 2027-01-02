"""The skills that all plans share: drive, grasp, place, and press. Needs no simulator.

A skill only moves the places where the robot is told to go, `ref`, and calls `step()` once every 0.01 s. World in
world.py steps the physics there. Quick in quick.py only lets the clock run.
"""

import math

from env.hand import NEAR
from env.layout import (ACCEL, BACK, BAR, BAR_Y, BUTTON, CARRY, DOWN, DT, FORWARD, LINE, SLIDE, SPEED, STAND, TOP, TOUCH, TUCK, TURN, TURN_ACCEL)


class Over(Exception):
    """The round has ended, or our own limit is reached."""


class Skills:
    """Needs `lay`, `game`, and `step()`."""

    def ready(self):
        self.ref = {"x": 0.0, "y": 0.0, "yaw": math.pi / 2, "far": TUCK, "high": CARRY, "pitch": FORWARD, "fingers": False}
        self.stove_of, self.n = self.lay["stove_of"], len(self.lay["rack"])
        self.free = list(range(self.n))  # places in the serving window that are still empty
        self.job = ""  # what the robot does now, for the recording and the films

    # --- one movement -------------------------------------------------------
    def wait(self, seconds):
        for _ in range(round(seconds / DT)):
            self.step()

    def glide(self, goals, speed, accel, back=None):
        """Moves the base, with a steady speed between a start and a stop of constant acceleration.

        `back` is how far it stands back from its line at the end. It leaves the line early and comes back to it late,
        because the fridge stands at the end of the kitchen.
        """
        was = self.ref["y"]
        start = {n: self.ref[n] for n in goals}
        far = math.sqrt(sum((goals[n] - start[n]) ** 2 for n in goals))
        if far < 1e-6:
            return
        top = min(speed, math.sqrt(far * accel))
        ramp = top / accel
        total = 2 * ramp + (far - top * ramp) / top
        for k in range(1, math.ceil(total / DT) + 1):
            t = min(k * DT, total)
            s = .5 * accel * t * t if t < ramp else far - .5 * accel * (total - t) ** 2 if t > total - ramp else top * (t - ramp / 2)
            for n in goals:
                self.ref[n] = start[n] + (goals[n] - start[n]) * s / far
            if back is not None:
                u = s / far
                self.ref["y"] = was + (-back - was) * (min(1, u / .6) if back > -was else max(0, (u - .4) / .6))
            self.step()

    def reach(self, speed=0.5, **goals):
        """Moves the hand, smoothly from rest to rest."""
        start = {n: self.ref[n] for n in goals}
        far = math.sqrt(sum(((goals[n] - start[n]) * (.3 if n == "pitch" else 1)) ** 2 for n in goals))  # a turn of the gripper counts as the way of its tip
        if far < 1e-6:
            return
        accel = 1.6 * speed
        total = max(far / speed + speed / accel, 2 * math.sqrt(far / accel))
        for k in range(1, math.ceil(total / DT) + 1):
            s = min(k * DT / total, 1)
            s = s * s * s * (10 - 15 * s + 6 * s * s)
            for n in goals:
                self.ref[n] = start[n] + (goals[n] - start[n]) * s
            self.step()

    def x(self):
        return self.ref["x"] + self.lay["start"][0]

    def go(self, x, back=False):
        """The base drives sideways along the aisle. It faces the stoves, or with `back` the serving window."""
        self.job = "drive"
        heading = -math.pi / 2 if back else math.pi / 2
        turn = abs(self.ref["yaw"] - heading) > 1e-6
        if turn and not back:  # it turns in front of the serving window, where nothing is in the way
            self.glide({"yaw": heading}, TURN, TURN_ACCEL)
        self.glide({"x": x - self.lay["start"][0]}, SPEED, ACCEL, 0 if self.ref["y"] else None)
        if turn and back:
            self.glide({"yaw": heading}, TURN, TURN_ACCEL)
        self.wait(0.2)

    def grip(self, close):
        self.ref["fingers"] = close
        self.wait(0.5)

    # --- with a pot -----------------------------------------------------------
    # The hand holds the near end of the handle, before its middle, so that the palm stays clear of the pot.
    def lower(self, x, back=False):
        """Drives in front of a pot, and brings the open gripper down to the height of its handle."""
        self.go(x, back)
        self.job = "take"
        self.reach(high=TOP + BAR)

    def grasp(self, y=0.0):
        self.job = "take"
        self.reach(.3, far=abs(y - LINE) - NEAR)
        self.grip(True)
        self.reach(.3, high=CARRY)
        self.reach(far=TUCK)

    def lift(self, x):
        """Takes the pot that stands at x, on the side of the stoves, by its handle."""
        self.lower(x)
        self.grasp()

    def set_down(self, x, back=False):
        self.go(x, back)
        self.job = "put"
        self.reach(far=STAND - NEAR)
        self.reach(.3, high=TOP + BAR + .004)
        self.wait(0.2)
        self.grip(False)
        self.reach(.4, far=TUCK)
        self.reach(high=CARRY)

    def open_fridge(self):
        """Grips the upright handle of the glass door and slides the door open by driving to the side."""
        there = lambda x: {"x": x - self.lay["start"][0]}
        bar, away = self.lay["bar"], self.lay["away"]
        if self.ref["yaw"] < 0 or (self.lay["stoves"][0] - self.x()) * away > .01:
            self.go(self.lay["stoves"][0])  # first past the serving window, which leaves no room to stand back
        self.job = "open"
        self.glide(there(bar), SPEED, ACCEL, BACK)
        self.wait(0.2)
        self.reach(.3, far=BAR_Y - LINE + BACK)
        self.grip(True)
        self.glide(there(bar + away * SLIDE), .3, .4)
        self.grip(False)
        self.reach(.4, far=TUCK)
        self.slid()

    def slid(self):
        """The door is open now."""

    def before_fridge(self, x):
        """Stands back in front of the fridge."""
        if self.ref["yaw"] < 0 or not self.ref["y"]:
            self.go(self.lay["stoves"][0])
            self.glide({"x": x - self.lay["start"][0]}, SPEED, ACCEL, BACK)
        else:
            self.glide({"x": x - self.lay["start"][0]}, SPEED, ACCEL)

    def into_fridge(self, x):
        self.before_fridge(x)
        self.job = "take"
        self.glide({"y": 0.0}, SPEED, ACCEL)  # the hand goes in

    def out_of_fridge(self):
        self.glide({"y": -BACK}, .4, ACCEL)

    def fetch(self, i):
        """Takes pot i from where it waits. One waits in the fridge, which has to be open."""
        x = self.lay["rack"][i]
        if i not in self.lay["in_fridge"]:
            return self.lift(x)
        if not self.game.fridge_open:
            self.open_fridge()
        self.into_fridge(x)
        self.lower(x)
        self.grasp()
        self.out_of_fridge()

    def press(self, x):
        """Pushes the button in front of the stove at x with closed fingers."""
        self.go(x)
        self.job = "press"
        self.ref["fingers"] = True
        self.reach(far=STAND + BUTTON[0], high=TOP + BUTTON[1] + .07, pitch=DOWN)
        self.reach(.3, high=TOP + BUTTON[1] + TOUCH)
        self.push()
        self.reach(.4, high=TOP + BUTTON[1] + .07)
        self.ref["fingers"] = False
        self.reach(far=TUCK, high=CARRY, pitch=FORWARD)

    def push(self):
        """The button is down now."""
        self.wait(0.3)

    # --- the two jobs of the plans, which know where everything is ----------------
    def stove_free(self, s):
        return s not in self.on_stove

    def load(self, i):
        """Sets pot i on its stove and starts it."""
        x = self.lay["stoves"][self.stove_of[i]]
        self.fetch(i)
        self.set_down(x)
        self.press(x)

    def serve(self, i):
        """Carries pot i from its stove to the next free place in the serving window."""
        self.lift(self.lay["stoves"][self.stove_of[i]])
        self.set_down(self.lay["counter"][self.free.pop(0)], back=True)
