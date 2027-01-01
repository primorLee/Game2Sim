"""Two captures with arm clearance. Known fiducials, binding layout and length inventory."""

import numpy as np


def registration(image):
    """Find four magenta post tops, at the height of the book spines."""
    r, g, b = image.astype(float).transpose(2, 0, 1)
    h, w = r.shape
    pix = []
    for sy in (1, -1):
        for sx in (-1, 1):
            yy, xx = np.where((r > g * 2.3) & (b > g * 2.3) & (np.minimum(r, b) > 55))
            matches = ((xx - w / 2) * sx > 0) & ((h / 2 - yy) * sy > 0)
            if matches.sum() < 9:
                return None
            # The shafts are shaded. Estimate the center using the bright top disk.
            weights = np.minimum(r[yy, xx], b[yy, xx])
            keep = matches & (weights > 0.70 * np.percentile(weights[matches], 90))
            if keep.sum() < 8:
                return None
            pix.append((sx * 0.385, sy * 0.214, xx[keep].mean(), yy[keep].mean()))
    mat = []
    rhs = []
    for x, y, u, v in pix:
        mat.extend(
            ([x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y])
        )
        rhs.extend((u, v))
    if np.linalg.cond(mat) > 1e5:
        return None
    return np.r_[np.linalg.solve(mat, rhs), 1.0].reshape(3, 3)


def patch(image, H, center):
    x, y = np.meshgrid(np.arange(-38, 39), np.arange(-86, 87))
    uv = np.einsum(
        "ij,jk->ik",
        H,
        np.stack(
            [center + x.ravel() * 0.001, 0.115 + y.ravel() * 0.001, np.ones(x.size)]
        ),
    )
    u, v = uv[:2] / uv[2]
    i = u.astype(int)
    j = v.astype(int)
    a, b = (u - i)[:, None], (v - j)[:, None]
    if (
        i.min() < 0
        or j.min() < 0
        or i.max() + 1 >= image.shape[1]
        or j.max() + 1 >= image.shape[0]
    ):
        return None
    top = (1 - a) * image[j, i] + a * image[j, i + 1]
    bottom = (1 - a) * image[j + 1, i] + a * image[j + 1, i + 1]
    return ((1 - b) * top + b * bottom).reshape(*x.shape, 3)


def footprint(p):
    # Horizontal end bands and the short edges have a symmetric profile.
    # Search lengths on a 2 mm grid. The bands are 8 and 12 mm
    # from the edge. No ID or per-object size table enters the detector.
    v = np.median(p[:, 29:48], axis=1)
    half, cy = np.meshgrid(np.arange(42, 79), np.arange(-7, 8))
    lo = 86 + cy - half
    hi = 86 + cy + half

    # Score the same foil-to-cloth contrast at both ends, in either polarity.
    def band(loc, d):
        return v[loc + 8 * d] - (v[loc + 4 * d] + v[loc + 10 * d]) * 0.5

    a = band(lo, 1)
    b = band(hi, -1)

    def norm(arr):
        return np.linalg.norm(arr, axis=-1)

    edge = norm(v[lo - 1] - v[lo + 2]) + norm(v[hi + 1] - v[hi - 2])
    scores = (
        norm(a + b)
        - 0.6 * norm(a - b)
        + 0.16 * edge
        - 0.35 * norm(v[lo + 4] - v[hi - 4])
    )
    # One candidate per allowed stock size. This is a known collection, with
    # one volume per length, never an object-to-length lookup.
    bins = np.arange(45, 76, 6)
    candidates = []
    for radius in bins:
        local = np.where(abs(half - radius) <= 1, scores, -np.inf)
        best = np.unravel_index(local.argmax(), local.shape)
        candidates.append((float(local[best]), int(cy[best])))
    half = 45
    cy = 0
    # Long straight edges persist across many rows, unlike cover decoration.
    strip = p[86 + cy - half + 4 : 86 + cy + half - 3]
    edge = np.mean(np.linalg.norm(strip[:, 3:] - strip[:, :-3], axis=2), axis=0)
    left, right = np.meshgrid(np.arange(3, 26), np.arange(47, 71))
    c = (left + right) * 0.5 + 1.5 - 38
    width = right - left
    both = edge[left] + edge[right] + np.minimum(edge[left], edge[right])
    both[(abs(c) > 5) | (width < 30) | (width > 59)] = 0
    cx = c[np.unravel_index(np.argmax(both), c.shape)]
    return candidates, cx


def measure(image, second=None):
    from itertools import permutations

    H = registration(image)
    if H is None:
        return []
    observations = []
    for j in range(6):
        center = 0.12 * j - 0.30
        p = patch(image if j >= 3 or second is None else second, H, center)
        if p is None:
            return []
        observations.append(footprint(p))

    def value(assignment):
        return sum(obs[0][k][0] for obs, k in zip(observations, assignment))

    ranks = max(permutations(range(6)), key=value)
    return [
        (
            90 + 12 * k,
            float(0.12 * j - 0.30 + obs[1] / 1000),
            0.115 + obs[0][k][1] / 1000,
        )
        for j, (obs, k) in enumerate(zip(observations, ranks))
    ]


def decide(tools):
    tools.drive(-0.24, -0.13)
    first = tools.observe()["survey"]
    tools.drive(0.24, -0.13)
    second = tools.observe()["survey"]
    books = measure(first, second)
    for j, (_, x, y) in enumerate(sorted(books)):
        tools.transfer(x, y, 0.12 * j - 0.30, -0.115)
