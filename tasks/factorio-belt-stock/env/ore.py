"""Faceted iron ore. Both the contact hull and the camera use these vertices."""

from random import Random


def lump(index):
    random = Random(141 + index)
    # The two narrow flat patches midway along the sides admit a parallel grip.
    outline = [
        (-0.022, -0.005),
        (-0.015, -0.016),
        (-0.008, -0.021),
        (0.008, -0.021),
        (0.018, -0.013),
        (0.022, -0.002),
        (0.019, 0.013),
        (0.008, 0.021),
        (-0.008, 0.021),
        (-0.020, 0.012),
    ]
    pts = []
    for r, z in ((0.65, -0.0275), (1.0, -0.010), (1.0, 0.011), (0.74, 0.019), (0.40, 0.024)):
        for j, (x, y) in enumerate(outline):
            grip = j in [2, 3, 7, 8] and r == 1.0
            t = 1.0 if grip else random.uniform(0.86, 1.1)
            noise = 0 if z == -0.0275 or grip else random.uniform(-0.0037, 0.003)
            pts.append((x * r * t, y * r * t, z + noise))
    pts.append((random.uniform(-0.005, 0.005), random.uniform(-0.004, 0.004), 0.028))
    tris = []
    for j in range(10):
        n = (j + 1) % 10
        for k in range(0, 40, 10):
            a, b, c, d = k + j, k + n, k + n + 10, k + j + 10
            tris.extend([(a, b, c), (a, c, d)] if random.random() < 0.5 else [(a, b, d), (b, c, d)])
        tris.append((j + 40, n + 40, 50))
        if 0 < j < 9:
            tris.append((0, n, j))
    return pts, tris
