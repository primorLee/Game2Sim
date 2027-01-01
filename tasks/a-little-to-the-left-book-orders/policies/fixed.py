"""Frozen earlier threshold baseline for offline perception comparisons."""


def measure(image):
    import numpy as np

    height, width, _ = image.shape
    scale = height / 0.66
    # The felt stays green in cast shadows. Bindings and end papers have a
    # higher red/green ratio or a stronger blue channel.
    r, g, b = image.astype(float).transpose(2, 0, 1)
    mask = (r > 0.59 * g) | (b > g + 2)
    top = round(height / 2 - 0.199 * scale)
    bottom = round(height / 2 - 0.031 * scale)
    measured = []
    for j in range(6):
        center = width / 2 + (0.12 * j - 0.30) * scale
        left, right = round(center - 0.040 * scale), round(center + 0.040 * scale)
        patch = mask[top:bottom, left:right]
        ys = np.where(patch.sum(axis=1) > 0.010 * scale)[0]
        xs = np.where(patch.sum(axis=0) > 0.032 * scale)[0]
        if len(xs) == 0 or len(ys) == 0:
            return []
        x = (left + (xs[0] + xs[-1] + 1) / 2 - width / 2) / scale
        y = (height / 2 - top - (ys[0] + ys[-1] + 1) / 2) / scale
        measured.append((int(ys[-1] - ys[0] + 1), float(x), float(y)))
    return measured
