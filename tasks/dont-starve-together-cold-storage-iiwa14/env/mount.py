"""Floor-to-flange geometry in metres, shared by the contact and RTX stages."""

BASE_X = -0.09
# The Panda mounting shoe extends further behind the joint axis.
PLINTH_X = -0.090
FLOOR = -0.775
TOP = 0.0
PARTS = (
    ("foundation", 0.300, FLOOR, -0.739),
    ("column", 0.224, -0.739, -0.034),
    ("flange", 0.300, -0.034, TOP),
)


def solids():
    for name, width, bottom, top in PARTS:
        yield name, (PLINTH_X, 0.0, 0.5 * (bottom + top)), (width, width, top - bottom)
