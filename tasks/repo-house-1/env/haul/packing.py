"""Finds room in the cart for one more thing. Needs no simulator."""

from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np

from haul.cart import FLOOR, LENGTH, RIM, WIDTH
from haul.shapes import Box
from haul.things import Kind

# Half the size of the hand and of its open fingers, when the hand's yaw is zero: they close along y.
HAND = np.array([0.040, 0.108])
FINGERS = np.array([0.014, 0.062])
PALM = 0.045  # the hand is so far above the point where it holds things
GAP = 0.010


class Block(NamedTuple):
    """Something that is in the cart already: its outline there and how high it reaches."""

    x0: float
    x1: float
    y0: float
    y1: float
    top: float

    @property
    def box(self) -> Box:
        """The same as something solid."""
        half, middle = (self.top - FLOOR) / 2, (self.top + FLOOR) / 2
        return Box(((self.x1 - self.x0) / 2, (self.y1 - self.y0) / 2, half), ((self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2, middle))


class Slot(NamedTuple):
    at: np.ndarray  # where the hand has to be in the cart when it lets go
    yaw: float  # of the hand, seen from the cart


def outline(kind: Kind, yaw: float, lean: np.ndarray = np.eye(3)) -> np.ndarray:
    """Lowest and highest x and y of a thing that is turned by `yaw`, and by `lean` before that."""
    points = np.concatenate([part.mesh[0] for part in kind.model]) @ lean.T
    c, s = math.cos(yaw), math.sin(yaw)
    turned = points[:, :2] @ np.array([[c, s], [-s, c]])
    return np.array([turned.min(axis=0), turned.max(axis=0)])


def block_of(kind: Kind, at, yaw: float) -> Block:
    """A thing that stands in the cart."""
    low, high = outline(kind, yaw) + np.asarray(at[:2])
    return Block(low[0], high[0], low[1], high[1], float(at[2]) + kind.height)


def find_slots(kind: Kind, hold, thing_yaw: float, blocks: list[Block], lean: np.ndarray = np.eye(3)) -> list[Slot]:
    """Places for a thing that hangs in the hand, the best one first. `hold` is where the hand has
    it, seen from the thing, and `thing_yaw` how it is turned, seen from the hand. If it hangs
    askew, by `lean`, there is room for it as it hangs and as it will stand."""
    found = []
    x, y, above = (float(v) for v in lean @ hold)
    for hand_yaw in np.arange(4) * math.pi / 2:
        yaw = hand_yaw + thing_yaw
        c, s = math.cos(yaw), math.sin(yaw)
        foot = -np.array([c * x - s * y, s * x + c * y])  # of the thing, seen from the hand
        lows, highs = zip(outline(kind, yaw) + foot, outline(kind, yaw, lean) + foot)
        low, high = np.min(lows, axis=0), np.max(highs, axis=0)
        sideways = round(hand_yaw / (math.pi / 2)) % 2 == 1
        hand, fingers = (HAND[::-1], FINGERS[::-1]) if sideways else (HAND, FINGERS)
        for u in np.arange(-LENGTH / 2, LENGTH / 2 + 1e-9, 0.01):
            for v in np.arange(-WIDTH / 2, WIDTH / 2 + 1e-9, 0.01):
                at = np.array([u, v])
                if (
                    _fits(at + low, at + high, 0.0, blocks)
                    and _fits(at - fingers, at + fingers, above - 0.012, blocks)
                    and _fits(at - hand, at + hand, above + PALM, blocks)
                ):
                    # Fill it from the front, and from the sides inwards.
                    middle = v + (low[1] + high[1]) / 2
                    rank = -(u + high[0]) - 0.6 * abs(middle)
                    found.append((rank, Slot(np.array([u, v, FLOOR + above]), float(hand_yaw))))
    return [slot for _, slot in sorted(found, key=lambda item: item[0])]


def _fits(low: np.ndarray, high: np.ndarray, start: float, blocks: list[Block]) -> bool:
    """Whether a box that begins so far above the bottom of the cart touches nothing."""
    if FLOOR + start < RIM + 0.01:
        if low[0] < GAP - LENGTH / 2 or high[0] > LENGTH / 2 - GAP:
            return False
        if low[1] < GAP - WIDTH / 2 or high[1] > WIDTH / 2 - GAP:
            return False
    return all(
        FLOOR + start >= top
        or high[0] <= x0 - GAP
        or low[0] >= x1 + GAP
        or high[1] <= y0 - GAP
        or low[1] >= y1 + GAP
        for x0, x1, y0, y1, top in blocks
    )
