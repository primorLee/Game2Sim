"""Read C's printed reference from a single RGB frame.

The reader camera is fixed normal to a 264 mm x 362 mm sheet. At 45 degrees
vertical field of view its focal plane is 460 mm from the printed surface.
Calibration is public; the symbols are unknown to this decoder. No simulator,
seed, puzzle state, text overlay, or asset pixels are consulted.
"""

from functools import lru_cache
from math import radians, tan

import numpy as np


class UnreadableCard(ValueError):
    """No reliable measurement. The caller may request another observation."""


# Recorded in the calibration of the reader camera, in card-relative units.
_NAMES = ("red", "blue", "green", "yellow")
_DIRECTIONS = ("up", "down", "left", "right")
_X = np.array([193.0, 335.0, 477.0, 619.0])
_Y = np.array([235.0] + [390.0 + 62.0 * i for i in range(9)])


@lru_cache(maxsize=4)
def _registration(height, width):
    # The principal point is at the optical centre. Raster coordinates refer
    # to pixel centres, hence the half-pixel offset after projection.
    scale = height / (2 * 0.460 * tan(radians(22.5)))
    sx, sy = 0.264 * scale / 730, 0.362 * scale / 1000

    def project(u, v):
        return (
            np.rint((v - 500.0) * sy + (height - 1) / 2).astype(int),
            np.rint((u - 365.0) * sx + (width - 1) / 2).astype(int),
        )

    if height < 360 or 0.264 * scale > width:
        raise UnreadableCard("The card needs a complete, high-resolution view.")
    # Verify both sets of colored headers, away from their printed letters.
    y0, x0 = project(_X[None, :] - 47.0, np.array([[194.0], [335.0]]))
    # Resample both sizes of glyph on one normalized raster.
    y, x = np.mgrid[-1.22:1.221:0.08, -1.22:1.221:0.08]
    y, x = y.ravel(), x.ravel()
    radius = np.array([17.0] + [22.0] * 9)[:, None, None]
    yi, xi = project(_X[None, :, None] + x * radius, _Y[:, None, None] + y * radius)
    # Contrast-normalized correlation of a stem and triangular head. Comparing
    # all orientations distinguishes the tip from the tail without OCR.
    atlas = []
    for fwd, side in ((-y, x), (y, x), (-x, y), (x, y)):
        head = (fwd >= 0) & (fwd + abs(side) <= 1.0)
        stem = (fwd >= -0.92) & (fwd < 0) & (abs(side) <= 0.40)
        shape = (head | stem).astype(float)
        shape -= shape.mean()
        atlas.append(shape / np.linalg.norm(shape))
    return y0, x0, yi, xi, np.array(atlas)


def read(rgb):
    """Decode a front-on reader RGB frame into two lookup tables.

    Pass the uint8 RGB camera output before adding the spectator HUD. The
    decoder raises UnreadableCard on obscured, mirrored or ambiguous input.
    """
    rgb = np.asarray(rgb)
    if rgb.ndim != 3 or rgb.shape[-1] != 3 or rgb.dtype != np.uint8:
        raise UnreadableCard("Expected an unsigned 8-bit RGB frame.")
    y0, x0, yi, xi, atlas = _registration(*rgb.shape[:2])
    r, g, b = np.moveaxis(rgb[y0, x0].astype(float), -1, 0)
    checks = np.stack(
        (
            r[:, 0] - np.maximum(g[:, 0], b[:, 0]),
            b[:, 1] - np.maximum(r[:, 1], g[:, 1]),
            g[:, 2] - np.maximum(r[:, 2], b[:, 2]),
            np.minimum(r[:, 3], g[:, 3]) - b[:, 3],
        )
    )
    if checks.min() < 8:
        raise UnreadableCard("Colored index is obscured or misaligned.")
    ink = -rgb[yi, xi].mean(axis=-1)
    ink -= ink.mean(axis=-1, keepdims=True)
    norms = np.linalg.norm(ink, axis=-1, keepdims=True)
    if (norms < 8 * np.sqrt(ink.shape[-1])).any():
        raise UnreadableCard("Insufficient contrast in a reference cell.")
    matches = (ink / norms) @ atlas.T
    best = matches.argmax(axis=-1)
    scores = np.sort(matches, axis=-1)
    if (scores[..., -1] < 0.76).any() or ((scores[..., -1] - scores[..., -2]) < 0.12).any():
        raise UnreadableCard("Ambiguous arrow in reference chart.")
    rows = [dict(zip(_NAMES, (_DIRECTIONS[k] for k in row))) for row in best]
    if not set(rows[0].values()).issubset({"up", "down"}):
        raise UnreadableCard("Unexpected slider symbol.")
    return {"manual_color": rows[0], "manual_dir": {str(i): r for i, r in enumerate(rows[1:], 1)}}
