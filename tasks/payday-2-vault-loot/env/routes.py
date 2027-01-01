"""Tool calls over taught *floor* marks. No information is read from loose bodies.

A reference driver may call the public patrol and sweep timetable (Game2Sim
physics guide). Timetable-based routing does not read the live detector state.
"""

from __future__ import annotations

from math import ceil, pi

from env.fixtures import BAGS, LENGTH
from env.layout import DIVIDER, slot, walls
from env.robot import CONTROL_S, REACH, stand
from env.security import observers, pan, patrol
from env.skills import Driver, ramp


class Tools(Driver):
    def __init__(self, layout):
        super().__init__(layout["spawn"])
        self._map = {
            key: layout[key]
            for key in (
                "pick_stands",
                "pivot",
                "mirror",
                "escape",
                "van_y",
                "pillars",
                "camera",
                "cctv_phase",
                "patrol",
                "guard_period",
                "guard_phase",
            )
        }
        self._occluders = tuple(b for _, b in walls(layout))
        self._stops = [p[0] + 0.61 * (i - 1) for i, p in enumerate(layout["pillars"])]
        self._lane = layout["door_y"]
        self._bay = 3.03
        self._vault = 10.317
        self._turn = 12.88

    def _departure(self, goal, speed):
        """Find the first 100 ms departure with margin for the actual tracking errors."""
        start = self.q[0]
        duration, fraction = ramp(abs(goal - start), speed, 1.0)
        n = ceil(duration / CONTROL_S)
        path = [
            (i * CONTROL_S, (start + (goal - start) * fraction(i / n * duration), self._lane))
            for i in range(0, n, 4)
        ]
        l = self._map
        for delay in range(401):
            t0 = self.steps * CONTROL_S + delay * 0.1
            exposed = 0
            for offset, xy in path:
                t = t0 + offset
                sight = observers(l, xy, patrol(l, t), pan(l, t), self._occluders)
                exposed = exposed + 1 if any(sight) else 0
                if exposed >= 5:
                    break
            else:
                return delay * 0.1
        raise RuntimeError("no safe opening in the public patrol timetable")

    def drive(self, x, y, yaw=None, speed=0.72):
        self.action = "drive"
        yield from self.drive_to(x, y, self.q[2] if yaw is None else yaw, speed=speed)

    def cross(self, inbound, cautious=True, express=False):
        speed = 0.72 if inbound else 0.67
        start, end = (self._bay, self._vault) if inbound else (self._vault, self._bay)
        if not inbound:
            if express:
                # Stop short of the divider. The bag leads the base through
                # the side-step, so leave 10 cm beyond its forward edge.
                start = max(start, DIVIDER[3] + REACH + LENGTH / 2 + 0.10)
            yield from self.drive(start, self._lane, speed=speed)
        if express:
            y = -2.665 * self._map["mirror"]
            yield from self.drive(start, y, 0 if inbound else pi)
            yield from self.drive(end, y, speed=speed)
        else:
            if inbound:
                yield from self.drive(start, self._lane)
            for i, x in enumerate(self._stops if inbound else self._stops[::-1]):
                if cautious and i:
                    yield from self.wait(self._departure(x, speed), "wait_in_cover")
                yield from self.drive(x, self._lane, speed=speed)
            yield from self.drive(end, self._lane, speed=speed)

    def unlock(self):
        yield from self.pull(self._map["pivot"])
        yield from self.wait(1.50, "door_clearance")

    def collect(self, index):
        yield from self.drive(self._vault, self._lane)
        yield from self.drive(self._turn, self._lane)
        x, y, yaw = self._map["pick_stands"][index]
        yield from self.drive(self._turn, y)
        yield from self.drive(x, y, yaw)
        yield from self.grasp(BAGS[index])
        yield from self.drive(self._turn, y, speed=0.62)
        yield from self.drive(self._turn, self._lane, pi)

    def deliver(self, index, express=False):
        x, y, yaw = stand(*slot(self._map, index), pi)
        yield from self.drive(self._bay, y, speed=0.60)
        yield from self.drive(x, y, yaw, speed=0.45)
        yield from self.place(BAGS[index])
        yield from self.drive(self._bay, y)
        if index < 4 and not express:
            yield from self.drive(self._bay, self._lane, 0)

    def escape(self):
        yield from self.drive(*self._map["escape"])
        yield from self.wait(0.65, "escape")

    def obstruct(self):
        """Occupy the west end of the beat. The guard remains motor driven."""
        x = (self._map["pillars"][0][0] + self._map["pillars"][1][0]) / 2
        m = self._map["mirror"]
        yield from self.drive(x, self._lane)
        yield from self.drive(x, self._lane, m * pi / 2)
        yield from self.drive(x, 1.56 * m)
        yield from self.wait(28, "block_guard")

    def release_outside(self):
        self.action = "drop_outside_van"
        from env.robot import OPEN

        yield from self._fingers(OPEN)
        yield from self.wait(1.5)
