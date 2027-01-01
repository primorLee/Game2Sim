"""What a camera has seen, and where in the house that is. Needs no simulator."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from haul.turns import Pose

Pixel = Sequence[float]  # column from the left, row from the top


@dataclass(frozen=True)
class View:
    """One picture, with what is needed to find a pixel's place in the house."""

    picture: np.ndarray  # height x width x 3, uint8
    depth: np.ndarray  # metres along the viewing direction, infinite where nothing is
    camera: Pose  # in the house; its axes are right, up and backwards
    angle: float  # degrees, from the upper to the lower edge

    @property
    def size(self) -> tuple[int, int]:
        height, width = self.depth.shape
        return width, height

    @property
    def _scale(self) -> float:
        """The size of a pixel at a distance of one metre."""
        return 2 * math.tan(math.radians(self.angle) / 2) / self.depth.shape[0]

    def shows(self, pixel: Pixel | None) -> bool:
        width, height = self.size
        return pixel is not None and 0 <= pixel[0] < width and 0 <= pixel[1] < height

    def point(self, pixel: Pixel) -> np.ndarray | None:
        """The place that a pixel shows, or None if nothing is there."""
        far = float(self.depth[int(pixel[1]), int(pixel[0])])
        return self.camera.at + self._ray(pixel) * far if math.isfinite(far) else None

    def points(self) -> np.ndarray:
        """The places that all pixels show, by row and column. Not a number for nothing."""
        width, height = self.size
        rows, columns = np.mgrid[:height, :width]
        sideways = (columns + 0.5 - width / 2) * self._scale
        upwards = (height / 2 - rows - 0.5) * self._scale
        rays = np.dstack([sideways, upwards, np.full((height, width), -1.0)]) @ self.camera.turn.T
        far = np.where(np.isfinite(self.depth), self.depth, np.nan)
        return self.camera.at + rays * far[..., None]

    def pixel(self, place) -> list[int] | None:
        """Where a place is in the picture, even if that is beyond its edges. None if the place is
        behind the camera."""
        width, height = self.size
        right, up, back = self.camera.turn.T @ (np.asarray(place, dtype=float) - self.camera.at)
        if back > -1e-6:
            return None
        along = -back * self._scale
        return [math.floor(width / 2 + right / along), math.floor(height / 2 - up / along)]

    def line(self, start: Pixel, end: Pixel) -> np.ndarray:
        """The places that the pixels from one to another show, a row each."""
        steps = int(max(abs(end[0] - start[0]), abs(end[1] - start[1]), 1))
        found = []
        for share in np.linspace(0, 1, steps + 1):
            pixel = [round(a + (b - a) * share) for a, b in zip(start, end)]
            if (point := self.point(pixel)) is not None:
                found.append(point)
        return np.array(found).reshape(-1, 3)

    def at_height(self, pixel: Pixel, height: float) -> np.ndarray | None:
        """Where the line of sight through a pixel comes down to a height."""
        ray = self._ray(pixel)
        if ray[2] > -1e-6:
            return None
        far = (height - self.camera.at[2]) / ray[2]
        return self.camera.at + ray * far if far > 0 else None

    def _ray(self, pixel: Pixel) -> np.ndarray:
        """Towards a pixel, one metre along the viewing direction."""
        width, height = self.size
        right = (int(pixel[0]) + 0.5 - width / 2) * self._scale
        up = (height / 2 - int(pixel[1]) - 0.5) * self._scale
        return self.camera.turn @ np.array([right, up, -1.0])
