"""One frame from the calibrated kitchen camera, then open-loop motion."""

from policies.plans import partition

# Nominal cup tops projected into the 1280x720 camera image.
CENTERS = [(322, 240), (410, 241), (499, 243), (587, 244), (302, 345), (395, 346), (488, 348), (582, 349)]
# Component-wise colour medians from development seeds 2, 3, 6, 8 and 11.
INK = {"monster": (132, 53, 85), "morsel": (217, 104, 88), "berries": (46, 47, 72)}
SOURCES = [(0.365 + 0.123 * r, -0.354 + 0.093 * c, 0.015) for r in range(2) for c in range(4)]


def read(rgb):
    import numpy as np

    classes = []
    for x, y in CENTERS:
        feature = np.median(rgb[y - 10 : y + 10, x - 10 : x + 10].reshape(-1, 3), axis=0)
        classes.append(min(INK, key=lambda k: np.linalg.norm(feature - INK[k])))
    return classes


def locate(rgb, pot):
    """Local linear calibration of the yellow switch centroids in mm per pixel."""
    import numpy as np

    # Blueprints give the scale at each nominal switch. The visible side of each
    # cap displaces the colour centroid, so use the observed centre at zero offset.
    u, v = [(958.3, 195.0), (991.6, 411.2)][pot]
    inv = [((-0.0175, 1.221), (1.010, -0.156)), ((-0.0156, 0.976), (0.903, -0.140))][pot]
    x, y = round(u) - 32, round(v) - 32
    r, g, b = rgb[y : y + 64, x : x + 64].astype(float).transpose(2, 0, 1)
    rows, cols = np.where((r > 164) & (g > 119) & (r - b > 80) & (g - b > 55))
    if len(rows) < 200:
        return None
    delta = np.array([x + cols.mean() + 0.5 - u, y + rows.mean() + 0.5 - v])
    dx, dy = 0.001 * (np.asarray(inv) @ delta)
    return 0.332 + pot * 0.236 + dx, 0.304 + dy


def play(tools):
    rgb = tools.observe("robot", (1280, 720))["rgb"]
    labels = read(rgb)
    if sorted(labels) != ["berries"] * 5 + ["monster"] * 2 + ["morsel"]:
        return
    for pot, batch in enumerate(partition(labels)):
        button = locate(rgb, pot)
        if button is None:
            return
        x, y = button
        for well, idx in enumerate(batch):
            r, c = divmod(well, 2)
            tools.transfer(SOURCES[idx], (x + 0.094 * (r - 0.5), y - 0.157 + 0.094 * (c - 0.5), 0.08))
        tools.press((x, y, 0.114))
    tools.wait(16.0)
