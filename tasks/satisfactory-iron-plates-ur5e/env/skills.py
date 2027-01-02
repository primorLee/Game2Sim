"""Shared actuator commands, also used to check planned motion without a simulator."""

import numpy as np

from env.geometry import BUTTONS, DT, PORT
from env.motion import segment


class Skills:
    def wait(self, seconds):
        for _ in range(round(seconds / DT)):
            if self.done:
                break
            self.advance()

    def move(self, xyz, duration):
        if not self.done:
            for q in segment(self.q, xyz, duration):
                if self.done:
                    break
                self.advance(q=q)
            self.wait(0.13)

    def grip(self, width):
        if not 0 <= width <= 0.08:
            raise ValueError("Panda opening outside 0 to 80 mm")
        for gap in np.linspace(self.opening, width / 2, round(0.38 / DT)):
            self.advance(opening=gap)
        self.wait(0.22)

    def slide(self, name):
        from env.gates import act

        if name not in ("feed", "power"):
            raise ValueError(name)
        act(self, name)

    def transfer(self, i, return_held=False):
        xy = self.pick_position(i)
        self.action = f"approach {i}"
        self.move((*xy, 0.15), 1.15)
        self.move((*xy, 0.024), 0.78)
        self.action = f"grasp {i}"
        self.grip(0.036)
        self.action = f"lift {i}"
        self.move((*xy, 0.15), 0.87)
        self.action = f"carry {i}"
        self.move((*PORT, 0.15), 1.52)
        if return_held:
            self.action = f"held crossing {i}"
            self.move((*PORT, -0.007), 0.72)
            self.move((*PORT, 0.15), 0.72)
            self.move((*xy, 0.15), 1.52)
            self.move((*xy, 0.026), 0.85)
        else:
            self.move((*PORT, 0.077), 0.52)
        self.action = f"release {i}"
        self.grip(0.08)
        self.move((*(xy if return_held else PORT), 0.15), 0.77)

    def press(self, name):
        xy = BUTTONS[name]
        self.action = "approach " + name
        self.move((*xy, 0.15), 1.05)
        self.grip(0.012)
        self.action = "press " + name
        self.move((*xy, 0.067), 0.58)
        self.move((*xy, 0.049), 0.34)
        self.wait(0.14)
        self.action = "withdraw " + name
        self.move((*xy, 0.15), 0.66)
