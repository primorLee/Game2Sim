"""How hard things are hit, from sudden changes of how fast they are. Needs no simulator.

As in the game, a hit is measured by how much faster or slower a thing gets within 0.02 s. Being
turned aside without losing speed is no hit. What an arm or a drive does on purpose takes far
longer. What gravity adds is left out, and so is everything while nothing touches the thing.
"""

from __future__ import annotations

import numpy as np

from haul.rules import BUMP_WITHIN_S

GRAVITY = np.array([0.0, 0.0, -9.81])


class Jolts:
    def __init__(self, count: int, step_s: float):
        self._step = step_s
        self._window = max(1, round(BUMP_WITHIN_S / step_s))
        self._past: list[tuple[np.ndarray, np.ndarray]] = []  # speeds and touches, oldest first
        self._strongest = np.zeros(count)

    def feel(self, speeds: np.ndarray, touched: np.ndarray) -> None:
        """Call after every step of physics, with the speeds of the middles of all things (a row of
        three each) and whether anything touched them during that step."""
        now, hit = np.array(speeds, dtype=float), np.array(touched, dtype=bool)
        fast = np.linalg.norm(now, axis=1)
        for steps, (before, touched_before) in enumerate(reversed(self._past), start=1):
            falling = before + GRAVITY * self._step * steps
            # A thing at rest does not fall, so gravity must not count as a jolt upwards.
            jolt = np.minimum(
                np.abs(fast - np.linalg.norm(before, axis=1)),
                np.abs(fast - np.linalg.norm(falling, axis=1)),
            )
            self._strongest = np.maximum(self._strongest, np.where(hit, jolt, 0.0))
            hit = hit | touched_before
        self._past = [*self._past, (now, np.array(touched, dtype=bool))][-self._window :]

    def take(self) -> np.ndarray:
        """The strongest jolt of each thing since the last call, in metres per second."""
        strongest, self._strongest = self._strongest, np.zeros(len(self._strongest))
        return strongest

    def forget(self, rows) -> None:
        """These were taken somewhere else, which is no jolt."""
        for speeds, touched in self._past:
            speeds[rows], touched[rows] = 0.0, False
