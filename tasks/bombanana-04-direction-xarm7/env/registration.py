"""Locate the leading edge of the closed cover from A's edge camera.

Two reference crops from the same 480x480 role camera contain the handle
and rim of the closed case. Neither contains any puzzle clue or score.
"""

from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

# Camera pose in calibrated robot coordinates, at the commissioning fixture.
POSE = np.array([0.0, -0.103, 0.288])


class LostTab(ValueError):
    pass


def energy(img):
    im = np.clip((np.asarray(img, dtype=float) - 8.0) / 55, 0.0, 1.0)
    # A compact separable smoothing kernel reduces raster edge variation.
    for axis in (0, 1):
        for _ in range(2):
            im = (np.roll(im, 1, axis) + 2 * im + np.roll(im, -1, axis)) * 0.25
    return im


@lru_cache(maxsize=2)
def template(fine):
    ref = energy(
        Image.open(
            Path(__file__).parent / ("decor/lift-edges.png" if fine else "decor/handle-edges.png")
        )
    )
    shape = reference_shape()
    return np.fft.rfft2(ref[::-1, ::-1], s=shape, axes=(0, 1)), (ref**2).sum()


def reference_shape():
    return (240, 512)


def sense(frame, fine=False):
    L, T, R, B, HX, HY = (101, 206, 313, 282, 40, 31) if fine else (172, 309, 339, 351, 26, 20)
    if frame.shape != (480, 480, 3) or not np.all(frame == frame[..., :1]):
        raise LostTab("A needs its own 480 by 480 contour image")
    image = energy(frame[T - HY : B + HY, L - HX : R + HX, 0])
    ref, ss = template(fine)
    n, m = B - T, R - L
    conv = np.fft.irfft2(
        np.fft.rfft2(image, s=reference_shape(), axes=(0, 1)) * ref,
        s=reference_shape(),
        axes=(0, 1),
    )
    ii = np.pad((image**2).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    denom = ii[n:, m:] - ii[:-n, m:] - ii[n:, :-m] + ii[:-n, :-m]
    score = conv[n - 1 : n + 2 * HY, m - 1 : m + 2 * HX] / np.sqrt(ss * np.maximum(denom, 1.0))
    y, x = np.unravel_index(int(score.argmax()), score.shape)
    if score[y, x] < 0.60 or x in (0, 2 * HX) or y in (0, 2 * HY):
        raise LostTab("rim occluded or off centre")

    def refine(left, center, right):
        return 0.5 * (left - right) / (left - 2 * center + right - 1.0e-9)

    a = refine(*score[y, x - 1 : x + 2])
    b = refine(*score[y - 1 : y + 2, x])
    return np.array([x - HX + a, y - HY + b]), float(score[y, x])


def correction(pixel_offset, fine=False):
    # Millimetres per pixel, estimated on a commissioning grid by moving A.
    gain = [[0.66, -0.02], [0.018, -0.626]] if fine else [[1.02117, -0.0049], [-0.00119, -0.95653]]
    return np.asarray(gain) @ pixel_offset
