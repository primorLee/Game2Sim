"""Role B: recognize visible controls in an RGB frame of the fixed station camera.

The calibration uses frame pixels only. Slider caps are sampled once at their
initial neutral detents. The direction lamp must be observed again each stage.
Read after the operator has withdrawn, never through the operator's wrist.
"""

import numpy as np


class ObscuredPanel(ValueError):
    """No reliable visual reading. Clear the view before taking a fresh frame."""


# Pixel centres in the station calibration image, ordered in A's panel frame.
_CAPS = ((147, 119), (173, 144), (201, 170), (231, 199))
_LAMP = (382, 242)


def _check(rgb):
    frame = np.asarray(rgb)
    if frame.shape != (480, 480, 3) or frame.dtype != np.uint8:
        raise ObscuredPanel("Expected the unscaled 480 x 480 station RGB frame.")
    return frame


def _color(frame, center, min_share):
    x, y = center
    r, g, b = np.moveaxis(frame[y - 6 : y + 7, x - 6 : x + 7].astype(float), -1, 0)
    # The ribs on the grip are light neutral material and should not vote.
    masks = {
        "red": (r > 68) & (r > 1.8 * g) & (r > 1.8 * b),
        "green": (g > 60) & (g > 1.7 * r) & (g > 1.4 * b),
        "blue": (b > 64) & (b > 1.6 * r) & (b > 1.30 * g),
        "yellow": (g > 60)
        & (r > 68)
        & (g > 0.56 * r)
        & (r > 0.75 * g)
        & (np.minimum(r, g) > 1.7 * b),
    }
    votes = sorted((float(mask.mean()), color) for color, mask in masks.items())
    share, winner = votes[-1]
    if share < min_share or votes[-2][0] > share * 0.22:
        raise ObscuredPanel("Missing or ambiguous color at station pixel {}.".format(center))
    return winner


def read_insert(rgb, mobile=False):
    """Inspect neutral cap locations. One of two mountings fits four distinct hues."""
    frame = _check(rgb)
    templates = (
        (
            ((216, 173), (222, 185), (228, 198), (236, 212)),
            ((208, 157), (213, 167), (219, 179), (225, 191)),
        )
        if mobile
        else (_CAPS, ((112, 86), (135, 108), (160, 132), (187, 158)))
    )
    possible = []
    for swapped, centres in enumerate(templates):
        try:
            colors = [_color(frame, p, 0.095 if mobile else 0.23) for p in centres]
        except ObscuredPanel:
            continue
        if len(set(colors)) == 4:
            possible.append((bool(swapped), colors))
    if len(possible) != 1:
        raise ObscuredPanel("Ambiguous insert. Turn to the neutral bank again.")
    return possible[0]


def read_colors(rgb, mobile=False):
    return read_insert(rgb, mobile)[1]


def read_light(rgb, mobile=False):
    """Color of the direction clue, sampled after the previous press released."""
    return _color(_check(rgb), (329, 263) if mobile else _LAMP, 0.24 if mobile else 0.60)


def observer_view(rgb, mobile=False):
    """Hide the private dot glyph from B while retaining all panel controls."""
    frame = _check(rgb).copy()
    if mobile:
        frame[248:288, 232:277] = 0
    else:
        frame[270:317, 283:342] = 0
    return frame
