"""From motion to events. Needs no simulator, so it can be tested on its own.

Feed these after every step of physics. They say that something happened. What it costs or earns is
decided in rules.py. All of them follow one object, so make one for each.
"""

import math
from typing import Dict, List, Optional, Tuple


class Held:
    """A condition begins to count once it has been true for `start_s`, and stops once it has been false for `end_s`.

    Placed      inside the area, let go of, and slower than 0.05 m/s
    Picked up   off its support and in contact with the gripper
    Pressed     the button is in by most of its travel
    Noticed     seen() below, for as long as the character needs
    """

    def __init__(self, start_s=0.0, end_s=0.0):
        self.start_s, self.end_s = start_s, end_s
        self.on, self._since = False, 0.0

    def step(self, dt, true):
        """Returns "began" or "ended" once, when it happens, and otherwise None."""
        if bool(true) == self.on:
            self._since = 0.0
            return None
        self._since += dt
        if self._since + 1e-9 < (self.start_s if true else self.end_s):
            return None
        self.on, self._since = bool(true), 0.0
        return "began" if self.on else "ended"


class Hits:
    """How hard an object is hit, as the change of its speed within `window_s` while something touches it."""

    def __init__(self, step_s, least, window_s=0.02, turns=False, gravity=(0.0, 0.0, -9.81)):
        self.step_s, self.least, self.turns, self.gravity = step_s, least, turns, gravity
        self.window = max(1, round(window_s / step_s))
        self._past, self._peak, self._open = [], 0.0, 0

    def step(self, velocity, touched):
        jolt, contact = 0.0, bool(touched)
        for steps, (before, touched_before) in enumerate(reversed(self._past), start=1):
            falling = [v + g * self.step_s * steps for v, g in zip(before, self.gravity)]
            if contact:
                jolt = max(jolt, min(self._change(velocity, before), self._change(velocity, falling)))
            contact = contact or touched_before
        self._past = [*self._past, (tuple(velocity), bool(touched))][-self.window:]
        if jolt >= self.least or self._open:
            self._peak, self._open = max(self._peak, jolt), self._open + 1
            if self._open > self.window:
                peak, self._peak, self._open = self._peak, 0.0, 0
                return peak
        return 0.0

    def forget(self):
        self._past, self._peak, self._open = [], 0.0, 0

    def _change(self, now, before):
        return math.dist(now, before) if self.turns else abs(math.hypot(*now) - math.hypot(*before))


class Strikes:
    """Counts the blows of a tool, as in mining or chopping. The tool has to come off before the next blow counts."""

    def __init__(self, least_speed, apart_s=0.1):
        self.least_speed, self.apart_s = least_speed, apart_s
        self._free, self._before = math.inf, 0.0

    def step(self, dt, touching, closing_speed):
        blow = touching and self._free >= self.apart_s and max(self._before, closing_speed) >= self.least_speed
        self._free = 0.0 if touching else self._free + dt
        self._before = closing_speed
        return bool(blow)


class Coverage:
    """How much of a surface is done, as in washing, painting, or mowing. The surface is split into cells."""

    def __init__(self, cells, need_s=0.0):
        self.left, self.done, self.need_s = {cell: need_s for cell in cells}, set(), need_s

    def step(self, dt, reached):
        new = []
        for cell in dict.fromkeys(reached):
            if cell in self.left:
                self.left[cell] -= dt
                if self.left[cell] <= 1e-9:
                    del self.left[cell]
                    self.done.add(cell)
                    new.append(cell)
        return new

    def share(self):
        return len(self.done) / (len(self.done) + len(self.left))


def seen(eye, facing, target, reach, half_angle_deg, blocked=False):
    line = [t - e for t, e in zip(target, eye)]
    far = math.hypot(*line)
    if blocked or far > reach:
        return False
    if far == 0:
        return True
    turn = sum(a * b for a, b in zip(line, facing)) / (far * math.hypot(*facing))
    return turn >= math.cos(math.radians(half_angle_deg))


def inside(point, low, high):
    return all(a <= p <= b for p, a, b in zip(point, low, high))


def inside_xy(point, center_xy, half_xy):
    return (
        abs(point[0] - center_xy[0]) <= half_xy[0]
        and abs(point[1] - center_xy[1]) <= half_xy[1]
    )


class PattyCookTracker:
    """Integrates cooking time on face A (local +Z down or up) and face B while a patty sits on the grill."""

    def __init__(self, cook_min_s: float = 8.0, burn_s: float = 35.0):
        self.cook_min_s = cook_min_s
        self.burn_s = burn_s
        self.side_a_s = 0.0
        self.side_b_s = 0.0
        self.cooked = False
        self.burned = False

    def step(self, dt: float, on_grill: bool, up_z: float) -> Optional[str]:
        """`up_z` is the world Z component of the patty's local +Z axis.

        When up_z > 0.7, face B (-Z) rests on the grill.
        When up_z < -0.7, face A (+Z) rests on the grill.
        Returns "patty_cooked" or "patty_burned" once when the transition occurs, else None.
        """
        if not on_grill:
            return None
        if up_z > 0.7:
            self.side_b_s += dt
        elif up_z < -0.7:
            self.side_a_s += dt
        else:
            return None

        if not self.burned and (self.side_a_s + 1e-9 >= self.burn_s or self.side_b_s + 1e-9 >= self.burn_s):
            self.burned = True
            self.cooked = False
            return "patty_burned"
        if (
            not self.cooked
            and not self.burned
            and self.side_a_s + 1e-9 >= self.cook_min_s
            and self.side_b_s + 1e-9 >= self.cook_min_s
        ):
            self.cooked = True
            return "patty_cooked"
        return None

    def snapshot(self) -> Dict[str, object]:
        return {
            "side_a_s": round(self.side_a_s, 3),
            "side_b_s": round(self.side_b_s, 3),
            "cooked": self.cooked,
            "burned": self.burned,
        }


def check_tray_stack(
    tray_xy: Tuple[float, float],
    poses: Dict[str, Tuple[float, float, float]],
    expected_topping: str,
    xy_radius: float = 0.085,
) -> Tuple[bool, Optional[str], Optional[str]]:
    """Checks whether a valid 4-layer burger rests inside `tray_xy`.

    Order from bottom to top: bbun_* < patty_* < expected_topping < tbun_*.
    Returns (stack_ok, patty_name_or_none, topping_name_or_none).
    """
    in_tray: List[Tuple[str, float]] = []
    for name, pos in poses.items():
        if math.hypot(pos[0] - tray_xy[0], pos[1] - tray_xy[1]) <= xy_radius:
            in_tray.append((name, pos[2]))

    bbuns = sorted([(z, n) for n, z in in_tray if n.startswith("bbun_")])
    patties = sorted([(z, n) for n, z in in_tray if n.startswith("patty_")])
    toppings = sorted([(z, n) for n, z in in_tray if n in ("cheese", "tomato", "lettuce")])
    tbuns = sorted([(z, n) for n, z in in_tray if n.startswith("tbun_")])

    patty_name = patties[0][1] if patties else None
    top_name = toppings[0][1] if toppings else None

    if len(bbuns) != 1 or len(patties) != 1 or len(toppings) != 1 or len(tbuns) != 1:
        return False, patty_name, top_name

    z_b, z_p, z_t, z_u = bbuns[0][0], patties[0][0], toppings[0][0], tbuns[0][0]
    ordered = (z_b + 0.012 < z_p) and (z_p + 0.012 < z_t) and (z_t + 0.010 < z_u)
    if not ordered or top_name != expected_topping:
        return False, patty_name, top_name
    return True, patty_name, top_name
