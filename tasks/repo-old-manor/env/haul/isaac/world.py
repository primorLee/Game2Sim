"""A whole house in the simulator, with its valuables, the cart, the buttons and the robot."""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np

from haul.house import BUTTON_DEEP, House
from haul.isaac.robot import draw_robot
from haul.isaac.sim import AT_FIRST, FRAMES_PER_PICTURE, Lens, Sim, new_simulation
from haul.isaac.stage import Stage
from haul.scene import FROM_OUTSIDE, LENSES, OUT_THERE, Scene
from haul.turns import Pose


class World(Scene):
    """There can be only one per process. `sizes` says which cameras there are, and the width and
    height of their pictures."""

    def __init__(self, house: House, sizes: Mapping[str, tuple[int, int]] = {}, perils=()):
        self._simulation = new_simulation()
        super().__init__(Stage(self._simulation.stage), house, sizes, perils)
        lenses = {n: Lens(LENSES[n], *size, depth=n in ("head", "wrist")) for n, size in sizes.items()}
        self.sim = Sim(self._simulation, self.things, self.others, lenses)
        x, y, turn = house.robot
        self.at_first = np.array([x, y, turn, *AT_FIRST[3:]])
        self.sim.robot.put(self.at_first)

    def _robot(self) -> None:
        draw_robot(self._draw)

    # ---------------------------------------------------------------- while playing

    def cart(self) -> Pose:
        return Pose.of(self.sim.poses()[self.cart_row])

    def pressed(self) -> np.ndarray:
        """Whether each button is down."""
        return self._down_by(self.button_rows, self.house.buttons)

    def switched(self) -> np.ndarray:
        """The same for the switches."""
        return self._down_by(self.switch_rows, self.house.switches)

    def _down_by(self, rows, buttons) -> np.ndarray:
        height = self.sim.poses()[rows, 2]
        return height < np.array([b.at[2] for b in buttons]) - 0.5 * BUTTON_DEEP

    def take_away(self, rows) -> None:
        """These are broken or delivered."""
        for row in rows:
            self.sim.put([row], [[OUT_THERE + row % 10, OUT_THERE + row // 10, 0.0, 1, 0, 0, 0]])

    # ---------------------------------------------------------------- pictures

    def show(self, poses: np.ndarray, robot: np.ndarray, head: np.ndarray, stages, press=(0, 0.0), view=None, now={}) -> None:
        """Put everything where it was at some moment."""
        self.sim.put(range(len(poses)), poses)
        self.sim.robot.put(robot)
        self.dress(robot, head, stages, press, view, now)

    def pictures(self, *names: str, frames: int = FRAMES_PER_PICTURE) -> dict[str, np.ndarray]:
        """What the cameras see now. The two from outside look into a house without upper walls."""
        found = {}
        for high in (True, False):
            wanted = [n for n in names if (n not in FROM_OUTSIDE) == high]
            if not wanted:
                continue
            self._roofs(high)
            self.sim.render(frames)
            found |= {name: self.sim.picture(name) for name in wanted}
        return found
