"""Optional one-image baseline. The nominal jig points are public and never use the seed."""

from env.rules import select

# 20x20 crops in a 1280x720 frame, projected from the nominal lid centres.
CENTERS = [
    (266, 248),
    (370, 249),
    (474, 250),
    (579, 252),
    (243, 344),
    (353, 345),
    (463, 347),
    (574, 348),
    (218, 451),
    (334, 453),
    (451, 454),
    (568, 456),
]
# Median RGB values on development layouts 2, 3, 6, 8 and 11.
INK = {
    "milk": (216, 226, 226),
    "melon": (188, 200, 102),
    "pumpkin pickles": (214, 222, 210),
    "melon jelly": (229, 172, 170),
    "starfruit jelly": (233, 211, 89),
    "pumpkin": (218, 113, 43),
}
SOURCES = [(0.33 + 0.10 * r, -0.359 + 0.095 * c, 0.012) for r in range(3) for c in range(4)]
DESTINATIONS = [
    (0.43 + 0.096 * (r - 1), 0.184 + 0.096 * (c - 1), 0.025) for r in range(3) for c in range(3)
]


def read(rgb):
    import numpy as np

    classes = []
    for x, y in CENTERS:
        feature = np.median(rgb[y - 10 : y + 10, x - 10 : x + 10].reshape(-1, 3), axis=0)
        classes.append(min(INK, key=lambda label: np.linalg.norm(feature - INK[label])))
    return classes


def play(tools):
    labels = read(tools.observe("robot", (1280, 720))["rgb"])
    for i, dst in zip(select(labels), DESTINATIONS):
        tools.transfer(SOURCES[i], dst)
    tools.press((0.217, 0.30, 0.077))
