"""Pure-Python gardener patrol and hose-distraction state machine."""

import math
from typing import Tuple


class GardenerFSM:
    """Controls the gardener's target pose (x, y, yaw) and distraction timer."""

    def __init__(self, patrol_x: float, start_y: float, sprinkler_xy: Tuple[float, float], distract_s: float = 36.0):
        self.patrol_x = patrol_x
        self.patrol_low_y = 0.15
        self.patrol_high_y = 1.12
        self.sprinkler_xy = sprinkler_xy
        self.distract_s = distract_s

        self.x = patrol_x
        self.y = start_y
        self.yaw = 0.0  # facing +X across bench and gate
        self._dir = 1.0
        self.state = "patrol"  # "patrol" or "distracted"
        self.timer_s = 0.0
        self.speed_mps = 0.65

    def lure(self) -> None:
        self.state = "distracted"
        self.timer_s = self.distract_s

    def remaining_s(self) -> float:
        return self.timer_s if self.state == "distracted" else 0.0

    def step(self, dt: float) -> Tuple[float, float, float]:
        if self.state == "distracted":
            self.timer_s -= dt
            tx, ty = self.sprinkler_xy
            dx, dy = tx - self.x, ty - self.y
            dist = math.hypot(dx, dy)
            if dist > 0.04:
                move = min(dist, self.speed_mps * 1.45 * dt)
                self.x += (dx / dist) * move
                self.y += (dy / dist) * move
                self.yaw = math.atan2(dy, dx)
            else:
                self.yaw = -2.35  # facing southwest sprinkler, back turned to bench/gate
            if self.timer_s <= 0.0:
                self.state = "patrol"
                self.timer_s = 0.0
            return self.x, self.y, self.yaw

        # Patrol vertically inside the yard facing +X toward the bench and gate.
        dx, dy = self.patrol_x - self.x, self.patrol_high_y - self.y if self._dir > 0 else self.patrol_low_y - self.y
        if abs(self.x - self.patrol_x) > 0.05:
            dist = math.hypot(dx, dy)
            move = min(dist, self.speed_mps * 1.1 * dt)
            self.x += (dx / dist) * move
            self.y += (dy / dist) * move
            self.yaw = math.atan2(dy, dx)
            return self.x, self.y, self.yaw

        self.y += self._dir * self.speed_mps * 0.45 * dt
        if self.y >= self.patrol_high_y:
            self.y = self.patrol_high_y
            self._dir = -1.0
        elif self.y <= self.patrol_low_y:
            self.y = self.patrol_low_y
            self._dir = 1.0
        self.yaw = 0.0
        return self.x, self.y, self.yaw
