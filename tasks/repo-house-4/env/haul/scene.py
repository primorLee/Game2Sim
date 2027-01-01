"""Everything there is in a house, drawn on the stage of the simulator, see haul.isaac."""

from __future__ import annotations

import math
from collections.abc import Mapping

import numpy as np

from haul import cart
from haul.arm import joint_frames
from haul.head import EYE, HEAD_VIEW, WRIST_EYE, WRIST_TURN, WRIST_VIEW
from haul.house import (
    BUTTON_SOLID,
    House,
    floors,
    lamps,
    platform_model,
    post_model,
    press_model,
    shell,
    solids,
    truck_parts,
)
from haul.paint import paint
from haul.robot import ARM_CAPSULES
from haul.turns import quat_of, turn_z
from haul.views import ABOVE_ANGLE, FOLLOW_ANGLE, FREE_ANGLE, above_view, follow_view

HOUSE, LOOSE, SHARDS, LAMPS = "/World/House", "/World/Loose", "/World/Shards", "/World/Lamps"
ROBOT = "/World/robot"
BASE = f"{ROBOT}/base"
HEAD, NECK = f"{BASE}/head", f"{BASE}/neck"
COLUMN = f"{ROBOT}/column"
ARM = f"{ROBOT}/arm"
HAND = f"{ARM}/panda_hand"
FOLLOW, ABOVE, FREE = "/World/Cameras/follow", "/World/Cameras/above", "/World/Cameras/free"
LENSES = {
    "head": f"{HEAD}/lens",
    "wrist": f"{HAND}/lens",
    "follow": FOLLOW,
    "above": ABOVE,
    "free": FREE,  # anywhere in the house, as if somebody walked through it
}
FROM_OUTSIDE = "follow", "above"  # these look over the walls
RED, BLUE = paint("ff4b3e", glow=2.5), paint("3aa8ff", glow=3.0)
AMBER, GREEN = paint("ffb52e", glow=3.5), paint("43e07a", glow=2.5)
LIT = {"waiting": RED, "active": BLUE, "settling": BLUE, "closing": AMBER, "done": GREEN}
OUT_THERE = 45.0  # what is gone is kept so far away
PRESS_DROP = 2.38  # metres
NIGHT = (0.55, 0.66, 1.0)
TORCH = (1.0, 0.94, 0.82)


def _aimed(up: float, left: float) -> np.ndarray:
    """The orientation of a lamp on the head that shines so many degrees above and to the left of where the camera looks."""
    a, b = math.radians(up), math.radians(left)
    back = np.array([math.sin(b) * math.cos(a), -math.sin(a), math.cos(b) * math.cos(a)])
    right = np.cross((0, 1, 0), back)
    right /= np.linalg.norm(right)
    return np.column_stack([right, np.cross(back, right), back])


# The robot's own lamps, for where it is dark. Two are beside the camera on its mast: a strong one with a narrow cone, which shines a little past
# the robot's own arm, and a weak wide one, which is what falls on that arm and on what it holds: ten times more, and both are white patches. One
# is on its hand. For each: where, how strong, half the angle of its cone, how soft the edge of that is, and how strong it is in a sketch.
TORCHES = {
    f"{HEAD}/torch": ((0, 0.055, 0.0), _aimed(4.0, 6.0), 3.0e7, 30.0, 0.9, 330000.0),
    f"{HEAD}/flood": ((0, 0.055, 0.0), _aimed(4.0, 6.0), 2.6e5, 55.0, 0.7, 6000.0),
    f"{HAND}/torch": (WRIST_EYE + (0.03, 0, 0), WRIST_TURN, 60000.0, 40.0, 0.4, 6000.0),
}
NEAR = 1.0  # metres. Where something of the robot's own is nearer in the light of its head lamp, that one is so much weaker
DAY = 420.0  # as bright as the sky is for a map


class Scene:
    """`sizes` says which cameras there are, and the width and height of their pictures. `perils`
    are those of the house, see haul.perils."""

    def __init__(self, draw, house: House, sizes: Mapping[str, tuple[int, int]] = {}, perils=()):
        self.house, self.perils = house, list(perils)
        self._draw = draw
        self._lit, self._torches = True, False
        self._parts: dict[str, bool] = {}  # what perils have added, and whether it is shown
        self._build()
        self.things = [f"{LOOSE}/thing_{i:02d}" for i in range(len(house.valuables))]
        self.cart_row = len(self.things)
        self.button_rows = [self.cart_row + 1 + i for i in range(len(house.buttons))]
        self.others = [f"{LOOSE}/cart", *(f"{LOOSE}/button_{i}" for i in range(len(house.buttons)))]
        self.switch_rows = [self.button_rows[-1] + 1 + i for i in range(len(house.switches))]
        self.others += [f"{LOOSE}/switch_{i}" for i in range(len(house.switches))]
        first = len(self.things) + len(self.others)
        self.loose_rows = {loose.name: first + i for i, loose in enumerate(house.loose)}
        self.others += [f"{LOOSE}/{loose.name}" for loose in house.loose]
        for name in sizes:
            self._camera(name, *sizes[name])
        self._outside = [LENSES[name] for name in ("follow", "free") if name in sizes]
        self._stages = ["waiting"] * len(house.exits)
        self._down = [False] * len(house.exits)
        self._high = True
        self._scattered: set[int] | None = None

    # ---------------------------------------------------------------- what perils add to the looks

    def attach(self, name: str, part: str, model, shown: bool = True) -> None:
        """Something that is only seen and goes along with a loose body of that name. A valuable has
        the name of its row: thing_07."""
        path = f"{LOOSE}/{name}/{part}"
        self._draw.model(path, model)
        self._draw.show(path, shown)
        self._parts[path] = shown

    def show_part(self, name: str, part: str, shown: bool) -> None:
        self._show(f"{LOOSE}/{name}/{part}", shown)

    def add(self, name: str, model, at=(0, 0, 0), quat=(1, 0, 0, 0), shown: bool = True) -> None:
        """Something that is only seen and stays where it is, such as a beam of light."""
        path = f"{HOUSE}/{name}"
        self._draw.model(path, model, at, quat)
        self._draw.show(path, shown)
        self._parts[path] = shown

    def show_added(self, name: str, shown: bool) -> None:
        self._show(f"{HOUSE}/{name}", shown)

    def move_added(self, name: str, at, quat=(1, 0, 0, 0)) -> None:
        self._draw.place(f"{HOUSE}/{name}", at, quat)

    def _show(self, path: str, shown: bool) -> None:
        if self._parts[path] != shown:
            self._draw.show(path, bool(shown))
            self._parts[path] = shown

    def light(self, on: bool) -> None:
        """All lamps of the house."""
        if on != self._lit:
            self._lit = on
            for path in self._lamps:
                self._draw.show(path, on)
            self._draw.brightness(f"{LAMPS}/night", self.house.night if on else 0.12 * self.house.night)

    def daylight(self) -> None:
        """For a map: so much light from above that all of a dark house can be seen."""
        if self.house.sky:
            self._draw.show(f"{LAMPS}/night", False)
            self._draw.show(f"{LAMPS}/day", True)
        else:
            self._draw.brightness(f"{LAMPS}/night", max(self.house.night, DAY))

    def torches(self, share: float = 1.0) -> None:
        """Puts the robot's own lamps on it. Where a house has many lamps, a share of their strength is enough."""
        self._torches = True
        for path, (at, turn, strength, half_angle, soft, sketched) in TORCHES.items():
            self._draw.torch(path, at, quat_of(turn), TORCH, share * strength, half_angle, soft, share * sketched)

    def _dimmed(self, robot: np.ndarray, head: np.ndarray, at, turn, half_angle: float) -> float:
        """What share of its strength a lamp on the head gives. Like a head lamp that measures how far it is to what it shines at, it does
        not make a white patch of the robot's own arm."""
        lamp, ahead = EYE + head @ np.asarray(at), -(head @ turn)[:, 2]
        frames = joint_frames(np.asarray(robot[4:11], dtype=float))
        points, thick = zip(*((np.linspace(a, b, 5) @ frames[k, :3, :3].T + frames[k, :3, 3], np.full(5, r)) for k, a, b, r in ARM_CAPSULES))
        way = np.concatenate(points) + (0, 0, float(robot[3])) - lamp
        far = np.linalg.norm(way, axis=1)
        angle = np.degrees(np.arccos(np.clip(way @ ahead / far, -1, 1)))
        t = np.clip((half_angle - angle) / (0.7 * half_angle), 0, 1)  # how much of its light goes there
        lit = float((t * t * (3 - 2 * t) / np.maximum(far - np.concatenate(thick), 0.05) ** 2).max())
        return 1.0 / max(1.0, NEAR**2 * lit)

    def add_lamp(self, name: str, at, radius: float, colour, strength: float, shown: bool = True) -> None:
        """A lamp of its own, which a peril can switch with `show_lamp`."""
        path = f"{LAMPS}/{name}"
        self._draw.lamp(path, at, radius, colour, strength)
        self._draw.show(path, shown)
        self._parts[path] = shown

    def show_lamp(self, name: str, shown: bool) -> None:
        self._show(f"{LAMPS}/{name}", shown)

    # ---------------------------------------------------------------- what changes in a game

    def dress(self, robot: np.ndarray, head: np.ndarray, stages, press=(0, 0.0), view=None, now={}) -> None:
        """Whatever is only seen. `press` says at which exit it is and how far down, from 0 to 1.
        `view` is the eye and orientation of the camera that else follows the robot, and `now` what
        the perils have told, by their names."""
        for peril in self.perils:
            if peril.name in now:
                peril.dress(self, now[peril.name])
        exit_, pressing = press
        self._draw.place(HEAD, EYE, quat_of(head))
        left = -head[:, 0]  # what holds the head turns to the side with it, but does not lean
        self._draw.place(NECK, EYE, quat_of(np.column_stack([np.cross(left, (0, 0, 1)), left, (0, 0, 1)])))
        for path, (at, turn, _, half_angle, *_) in TORCHES.items() if self._torches else ():
            if path.startswith(HEAD):
                self._draw.dim(path, self._dimmed(robot, head, at, turn, half_angle))
        for path in self._outside:
            eye, turn = view or follow_view(robot[:3])
            self._draw.place(path, eye, quat_of(turn))
        for i, (old, new) in enumerate(zip(self._stages, stages)):
            if LIT[old] != LIT[new]:
                self._draw.show(f"{HOUSE}/platform_{i}/{_shown(old)}", False)
                self._draw.show(f"{HOUSE}/platform_{i}/{_shown(new)}", True)
            down = pressing if i == exit_ else 0.0
            self._draw.place(f"{HOUSE}/press_{i}", (*self._exit(i), -PRESS_DROP * down))
            self._down[i] = down > 0
        self._stages = list(stages)

    def add_shards(self, number: int, pieces) -> None:
        """The pieces of a thing that will break. They are only seen."""
        if self._scattered is None:
            self._draw.frame(SHARDS)
            self._scattered = set()
        self._draw.frame(f"{SHARDS}/thing_{number}")
        for k, piece in enumerate(pieces):
            self._draw.model(f"{SHARDS}/thing_{number}/piece_{k}", piece.model)
        self._draw.show(f"{SHARDS}/thing_{number}", False)

    def scatter(self, number: int, poses: np.ndarray | None) -> None:
        """Put the pieces of a broken thing somewhere, a row for each. None hides them."""
        if poses is not None:
            for k, row in enumerate(poses):
                self._draw.place(f"{SHARDS}/thing_{number}/piece_{k}", row[:3], row[3:])
        if (poses is not None) != (number in self._scattered):
            self._draw.show(f"{SHARDS}/thing_{number}", poses is not None)
            self._scattered ^= {number}

    def _roofs(self, high: bool) -> None:
        """Show or hide the upper walls, and with them what hangs above the platforms. The cameras
        from outside look into a house without them."""
        if self._high != high:
            self._draw.show(f"{HOUSE}/high", high)
            self._high = high
        for i, down in enumerate(self._down):  # a press that hangs would be in the way
            self._draw.show(f"{HOUSE}/press_{i}", high or down)

    # ---------------------------------------------------------------- building

    def _exit(self, number: int) -> np.ndarray:
        return self.house.rooms[self.house.exits[number]].middle

    def _camera(self, name: str, width: int, height: int) -> None:
        draw, shape = self._draw, width / height
        if name == "head":
            draw.camera(LENSES[name], (0, 0, 0), np.eye(3), HEAD_VIEW, shape)
        elif name == "wrist":
            draw.camera(LENSES[name], WRIST_EYE, WRIST_TURN, WRIST_VIEW, shape)
        elif name in ("follow", "free"):
            draw.camera(LENSES[name], (0, 0, 3), np.eye(3), FOLLOW_ANGLE if name == "follow" else FREE_ANGLE, shape)
        else:
            middle, half = above_view(self.house, shape)
            up = half / math.tan(math.radians(ABOVE_ANGLE / 2))
            draw.camera(LENSES[name], (*middle, up), np.eye(3), ABOVE_ANGLE, shape)

    def _build(self) -> None:
        house, draw = self.house, self._draw
        for path in (HOUSE, f"{HOUSE}/high", f"{HOUSE}/solids", LOOSE, "/World/Cameras", LAMPS):
            draw.frame(path)
        # What stands still
        for i, slab in enumerate(floors(house)):
            draw.solid(f"{HOUSE}/solids/floor" + (f"_{i}" if i else ""), slab)
        for i, box in enumerate(solids(house)):
            draw.solid(f"{HOUSE}/solids/part_{i}", box)
        low, high = shell(house)
        draw.model(f"{HOUSE}/low", low)
        draw.model(f"{HOUSE}/high/walls", high)
        for i, room in enumerate(house.rooms.values()):
            for j, (piece, at, yaw) in enumerate(room.pieces):
                draw.model(f"{HOUSE}/piece_{i}_{j}", piece.model, (*at, 0), quat_of(turn_z(yaw)))
                if piece.high:
                    draw.model(f"{HOUSE}/high/piece_{i}_{j}", piece.high, (*at, 0), quat_of(turn_z(yaw)))
        low, high, _ = truck_parts()
        draw.model(f"{HOUSE}/truck", low, (*house.truck, 0))
        draw.model(f"{HOUSE}/high/truck", high, (*house.truck, 0))
        for i in range(len(house.exits)):
            draw.frame(f"{HOUSE}/platform_{i}", (*self._exit(i), 0))
            for stage in ("waiting", "active", "closing", "done"):
                draw.model(f"{HOUSE}/platform_{i}/{stage}", platform_model(LIT[stage]))
                draw.show(f"{HOUSE}/platform_{i}/{stage}", stage == "waiting")
            draw.model(f"{HOUSE}/press_{i}", press_model(), (*self._exit(i), 0))
        # Light
        draw.dome(f"{LAMPS}/night", NIGHT, house.night, house.sky)
        if house.sky:
            draw.dome(f"{LAMPS}/day", NIGHT, max(house.night, DAY))
            draw.show(f"{LAMPS}/day", False)
        self._lamps = []
        for i, (_, glow) in enumerate(lamps(house)):
            self._lamps.append(f"{LAMPS}/lamp_{i}")
            draw.lamp(self._lamps[-1], glow.at, glow.radius, glow.colour, glow.strength)
        # What can be moved
        for i, thing in enumerate(house.valuables):
            path = f"{LOOSE}/thing_{i:02d}"
            draw.body(path, thing.kind.mass, thing.kind.solids, surface=thing.kind.surface, drag=0.4 if thing.kind.castors else 0.05)
            for j, (radius, at) in enumerate(thing.kind.castors):
                draw.ball(f"{path}/castor_{j}", radius, at, "castor")
            draw.model(f"{path}/looks", thing.kind.seen)
            x, y, z = thing.at
            draw.place(path, (x, y, z + 0.002), quat_of(turn_z(thing.yaw)))
        path = f"{LOOSE}/cart"
        draw.body(path, cart.MASS, cart.cart_solids(), drag=0.8)
        for i, at in enumerate(cart.CASTORS):
            draw.ball(f"{path}/castor_{i}", cart.CASTOR, at, "castor")
        draw.model(f"{path}/looks", cart.cart_model())
        x, y, turn = house.cart
        draw.place(path, (x, y, 0.001), quat_of(turn_z(turn)))
        for i, button in enumerate(house.buttons):
            self._button(f"button_{i}", button, GREEN if i == len(house.buttons) - 1 else RED)
        for i, button in enumerate(house.switches):
            self._button(f"switch_{i}", button, AMBER)
        for loose in house.loose:
            path = f"{LOOSE}/{loose.name}"
            gravity = "z" not in loose.fixed.split()
            draw.body(path, loose.mass, loose.solids, gravity, loose.drag, loose.fixed, loose.surface)
            for i, (radius, at) in enumerate(loose.castors):
                draw.ball(f"{path}/castor_{i}", radius, at, "castor")
            draw.model(f"{path}/looks", loose.model)
            draw.place(path, loose.at, quat_of(turn_z(loose.yaw)))
        self._robot()
        if house.torch:
            self.torches(float(house.torch))
        for peril in self.perils:
            peril.draw(self)

    def _robot(self) -> None:
        raise NotImplementedError

    def _button(self, name: str, button, colour) -> None:
        draw = self._draw
        post, cap, _ = post_model(colour)
        turn = quat_of(turn_z(button.yaw))
        draw.model(f"{HOUSE}/post_{name}", post, (*button.at[:2], 0), turn)
        path = f"{LOOSE}/{name}"
        draw.body(path, 0.15, [BUTTON_SOLID], gravity=False, drag=1.0)
        draw.model(f"{path}/looks", cap)
        draw.place(path, button.at, turn)
        draw.button(f"{HOUSE}/joint_{name}", path, button.at, turn)


def _shown(stage: str) -> str:
    return "active" if stage == "settling" else stage
