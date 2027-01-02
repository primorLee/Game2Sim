"""Seeded visual terrain around the measured trail. Coordinates are in meters."""

import numpy as np


def grid(x, y, z):
    vertices = np.stack([x, y, z], -1).reshape(-1, 3)
    indices = np.arange(z.size).reshape(z.shape)[:-1, :-1].ravel()
    w = z.shape[1]
    faces = indices[:, None] + [0, 1, w + 1, 0, w + 1, w]
    return vertices, faces.reshape(-1, 3)


def valley(batch, mid):
    rng = np.random.default_rng(430)
    rand = rng.uniform

    def bank(x, y):
        reach = np.maximum(abs(y) - 1.94, 0)
        cut = (
            abs(x - mid - np.sin(y * 0.38) * np.minimum(1.1, reach * 0.32))
            - 1.31
            - np.minimum(1.68, reach * 0.45)
        )
        noise = (
            np.sin(0.7 * x + 0.8 * y) * 0.35
            + np.cos(x * 1.7 - y * 1.13) * 0.18
            + np.sin(4 * x + y * 2.4) * 0.063
        )
        height = (0.15 * reach + noise) * np.minimum(reach, 1)
        # A tributary runs parallel to the approach and joins the broad crossing.
        ravine = np.minimum.reduce(
            [(-y - 2.05) * 1.1, y + 7.6, (x - 3) * 0.55, (mid + 1 - x) * 0.5]
        )
        return np.minimum(
            height * np.clip(cut * 0.7, 0, 1) - np.clip(-cut * 3, 0, 1) - 0.035,
            0.1 - np.clip(ravine, 0, 1.5),
        )

    x, y = np.meshgrid(np.linspace(-12, 64, 440), np.linspace(-24, 24, 209))
    z = bank(x, y)
    vertices, faces = grid(x, y, z)
    batch.add(vertices, faces, (1.12, 1.04, 1.12), 3)
    x, y = np.meshgrid(np.linspace(-4.4, 4.4, 96), np.linspace(-23, 23, 324))
    wave = (
        0.011 * np.sin(x * 7 + y * 4 + np.cos(x * 2.2 + y))
        + 0.006 * np.cos(y * 8 - x * 4 + np.sin(y * 3.2))
        + rand(-0.004, 0.004, x.shape)
    )
    batch.add(*grid(x + mid, y, wave - 0.59), (1, 1, 1), 6)

    x, y = np.meshgrid(np.linspace(2, mid, 234), np.linspace(-8, -2, 67))
    wave = 0.023 * np.sin(9 * x + y) + 0.009 * np.cos(16 * y + 3 * x)
    batch.add(*grid(x, y, wave - 0.59), (1, 1, 1), 6)

    # Weathered rock shelves and smaller talus at the waterline.
    for count, low, high in [(720, 0.22, 1.48), (1150, 0.045, 0.33)]:
        x = rand(-7, 58, count)
        y = rng.choice([-1, 1], count) * rand(2.24, 9 if low > 0.1 else 4.3, count)
        r = np.minimum(rand(low, high, count), (abs(y) - 2.02) * 1.15)
        pts = np.stack([x, y, bank(x, y)], -1)
        a, b = np.meshgrid(np.linspace(0, 2 * np.pi, 10), np.linspace(-1.57, 1.57, 7))
        rock, faces = grid(
            np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), np.minimum(0.7, np.sin(b))
        )
        shape = rock[None, :, :] * rand(0.85, 1.15, (count, len(rock), 1))
        shape[:, :, 2] += shape[:, :, 0] * rand(-0.35, 0.35, (count, 1))
        shape *= rand([0.95, 0.65, 0.43], [1.58, 0.91, 0.97], (count, 1, 3))
        xyz = pts[:, None, :] + shape * r[:, None, None]
        colors = rand(0.69, 1.15, (count, 1, 1)) * [0.84, 0.93, 1.03]
        distant = np.min(abs(xyz[:, :, 1]), axis=1) > 3.25
        batch.instances(xyz[distant], faces, colors[distant], 2)

    # Tussocks grow in clumps with a deep olive root and straw-colored tips.
    n = 3200
    x = rand(-6, 58, n)
    y = rng.choice([-1, 1], n) * rand(1.96, 5.3, n)
    root = np.stack([x, y, bank(x, y) - 0.02], -1)
    root = root[root[:, 2] > -0.17]
    roots = np.repeat(root, 26, axis=0)
    size = rand(0.10, 0.34, len(root)).repeat(26) * rand(0.46, 1.12, len(roots))
    angle = rand(0, 6.28, len(roots))
    dx, dy = np.cos(angle), np.sin(angle)
    wide = rand(0.003, 0.012, len(roots))[:, None] * np.stack([dy, -dx, dx * 0], -1)
    scale = size[:, None]
    run = np.stack([dx, dy, dx * 0], -1) * scale
    base = roots + run * 0.22
    knee = base + run * 0.31 + scale * [0, 0, 0.67]
    blade = np.stack(
        [
            base - wide,
            base + wide,
            knee + wide * 0.63,
            knee - wide * 0.63,
            base + run * 0.88 + scale * [0, 0, 0.91],
        ],
        1,
    )
    color = rand(0.67, 1.25, (len(roots), 1, 1)) * [0.49, 0.47, 0.19]
    levels = np.array([0.25, 0.25, 0.89, 0.89, 1.23])[None, :, None]
    batch.instances(blade, [[0, 1, 2], [2, 3, 0], [3, 2, 4]], color * levels, 7)

    # Fir silhouettes use tapered branches and smaller shoots, with open sky between them.
    x = rand(-9, 62, 118)
    y = rng.choice([-1, 1], 118) * rand(4.15, 18, 118)
    keep = (abs(x - mid) > 3.7) & (bank(x, y) > -0.24)
    trunks = np.stack([x, y, bank(x, y) - 0.36], -1)[keep]
    heights = rand(2.6, 7.6, len(trunks))[:, None, None]
    a, b = np.meshgrid(np.linspace(0, 2 * np.pi, 8), [0, 1])
    trunk, faces = grid(0.013 * np.cos(a) * (1 - b), 0.013 * np.sin(a) * (1 - b), b)
    batch.instances(trunks[:, None, :] + trunk * heights, faces, [0.19, 0.14, 0.09], 8)
    count = len(trunks) * 55
    origin = np.repeat(trunks, 55, axis=0)
    h = heights.ravel().repeat(55)
    t = rand(0.12, 0.998, count)
    a = rand(0, 6.28, count)
    length = h * (1.06 - t) ** 0.74 * rand(0.13, 0.26, count)
    root = origin + np.stack([t * 0, t * 0, h * t], -1)
    direction = np.stack([np.cos(a), np.sin(a), rand(-0.25, 0.12, count)], -1)

    def shoot(base, tip, r):
        width = r[:, None]
        sticks = np.stack(
            [
                base - width * [1, 0, 0],
                base + width * [1, 0, 0],
                base - width * [0, 1, 0],
                base + width * [0, 1, 0],
                tip,
            ],
            1,
        )
        tint = rand(0.46, 1.31, (len(base), 1, 1)) * [0.113, 0.195, 0.16]
        batch.instances(sticks, [[0, 1, 4], [2, 3, 4]], tint, 8)

    shoot(root, root + direction * length[:, None], h * 0.017)
    n = 9
    u = rand(0, 1, (count, n))
    base = root[:, None, :] + direction[:, None, :] * (u * length[:, None])[:, :, None]
    a = a[:, None] + rand(-1.5, 1.5, u.shape)
    extent = (1.23 - u) * 0.32 * length[:, None] + h[:, None] * 0.021
    tip = base + extent[:, :, None] * np.stack(
        [np.cos(a), np.sin(a), rand(-0.87, 0.76, u.shape)], -1
    )
    shoot(base.reshape(-1, 3), tip.reshape(-1, 3), extent.ravel() * 0.24)

    # Continue the far river and forest floor to the horizon.
    x, y = np.meshgrid(np.linspace(-112, 162, 264), np.linspace(-112, 112, 210))
    z = -1.28 + np.clip((np.maximum(abs(x - 25) - 37, abs(y) - 23)) / 12, 0, 1) * (
        5.2 + 2 * np.sin(x * 0.32) + 1.5 * np.sin(y * 0.27)
    )
    batch.add(*grid(x, y, z), (0.26, 0.33, 0.28), 3)

    # Broken volcanic skyline, with snow settling only above the tree line.
    a, r = np.meshgrid(np.linspace(0, 2 * np.pi, 620), np.linspace(0, 1, 54))
    radius = (60 + 12 * np.sin(a * 5) + 4 * np.sin(a * 13)) + r * 64
    z = (
        r
        * (
            18
            + 9 * np.cos(8 * a)
            + 3 * np.sin(29 * a)
            + 2 * np.sin(76 * a + 4 * r)
            + rand(-1, 1, r.shape)
        )
        - 2.5
    )
    v, f = grid(25 + radius * np.cos(a), radius * np.sin(a), z)
    snow = np.clip((v[:, 2] - 13) / 3, 0, 1)[:, None]
    batch.add(v, f, [0.34, 0.41, 0.47] + snow * [0.57, 0.52, 0.48], 0)
