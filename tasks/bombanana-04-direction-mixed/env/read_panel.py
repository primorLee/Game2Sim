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
    # Reject a partial view after a long return from a device. A centered
    # lamp covers most of the patch. A sliver at its edge must trigger a
    # physical re-approach, even if one extra rendered pixel is saturated.
    return _color(_check(rgb), (329, 263) if mobile else _LAMP, 0.50 if mobile else 0.60)


def _panel_shift(rgb):
    """Coarse visual relocalization from the four public stage lights.

    Their turquoise pixels form four horizontal runs, even when the private
    dot mask hides part of the lamp. The 480 px head calibration gives
    approximately 0.73 px/mm in the travel direction at this range.
    Reacquire the view before decoding a color. Never use robot world pose.
    """
    r,g,b = _check(rgb)[184:248,60:232].astype(float).transpose(2,0,1)
    cyan = (g>120)&(g>2*r)&(b>50)&(b>1.4*r)&(b<1.08*g)
    y,x = np.where(cyan)
    if len(x)<55:
        return None
    centre = float(np.median(x))+60
    bands = np.flatnonzero(cyan.sum(axis=1)>=3)
    runs = np.split(bands,np.flatnonzero(np.diff(bands)>1)+1)
    valid = [row for row in runs if len(row)>=2]
    if len(valid)!=4 or np.ptp(x)>32 or np.ptp(y)<35:
        return None
    return int(3*np.clip(round((180.-centre)/(0.73*3)), -36,36))


def _bezel_shift(rgb):
    """Match only the far right of the rigid bezel, outside any clue region.

    When the insert changes and the hand obscures the progress lamps, this
    edge remains visible. Calibrated head pose, 0.90 image px/mm near that
    edge. A new approach and a new color reading are still required.
    """
    from pathlib import Path
    from PIL import Image

    with Image.open(Path(__file__).parent/"decor/bezel.png") as tile:
        ref = np.asarray(tile, dtype=float).mean(axis=2)
    target = rgb[202:293,300:471].astype(float).mean(axis=2)
    grad = np.clip(np.diff(target,axis=1),-42,42)
    pattern = np.clip(np.diff(ref,axis=1),-42,42)
    windows = np.lib.stride_tricks.sliding_window_view(grad,pattern.shape)
    # Evaluate gradient correlation in strips so a lost exposure cannot
    # allocate an entire image pyramid.
    scores=[]
    energy=(pattern*pattern).sum()
    for strip in windows:
        norms=np.einsum('ijk,ijk->i',strip,strip)
        dots=np.einsum('ijk,jk->i',strip,pattern)
        scores.append(dots/np.sqrt(norms*energy+1.))
    score=np.asarray(scores)
    iy,ix=np.unravel_index(score.argmax(),score.shape)
    if score[iy,ix]<.50 or ix in (0,score.shape[1]-1):
        return None
    return int(3*np.clip(round((95-int(ix))/(.9*3)), -36, 36))


def _coarse(rgb):
    shift=_panel_shift(rgb)
    return _bezel_shift(rgb) if shift is None else shift


def bearing(rgb):
    """Estimate transverse misalignment in mm from the lamp in the head image.

    The surrounding black bezel isolates the chromatic patch. A missing light
    gives no estimate and the instrument is never read from the model.
    """
    # The wheels may slip while striking the spring plate. Include the
    # panel's full reacquisition corridor. A truncated red key at the left
    # edge is not a lamp. An intact lamp is always to its right.
    roi = _check(rgb)[250:280, 278:389].astype(float)
    bright = roi.max(axis=2)
    mask = (bright > 122) & ((bright - roi.min(axis=2)) > 0.58 * bright)
    # Ignore isolated saturated reflections on the bezel and case rim.
    occupied = np.flatnonzero(mask.sum(axis=0) >= 5)
    if not len(occupied):
        return _coarse(rgb)
    runs = np.split(occupied, np.flatnonzero(np.diff(occupied) > 1) + 1)
    good = [r for r in runs if 11 <= len(r) <= 24 and r[0] and r[-1]+1 < roi.shape[1]]
    if not good:
        return _coarse(rgb)
    offset = 329.0 - (278.0 + np.median(good[-1]))
    return int(3 * np.clip(round(offset / (0.72 * 3)), -20, 20))


def observer_view(rgb, mobile=False):
    """Hide the private dot glyph from B while retaining all panel controls."""
    frame = _check(rgb).copy()
    if mobile:
        frame[248:288, 232:277] = 0
    else:
        frame[270:317, 283:342] = 0
    return frame
