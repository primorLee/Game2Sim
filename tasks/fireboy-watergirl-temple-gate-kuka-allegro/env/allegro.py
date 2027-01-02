"""Fitted distal sleeves and joint-space synergies for the right Allegro Hand.

Angles (rad) use index, middle, ring, thumb order, proximal to distal.
The reference shape was fitted to the USD joint frames and BioTac meshes.
The hand never acquires a constraint to, or a pose from, a specimen.
"""

DIGITS = ("index", "middle", "ring", "thumb")
DIGIT_JOINTS = tuple(f"{digit}_joint_{j}" for digit in DIGITS for j in range(4))
PADS = tuple(f"{digit}_link_3" for digit in DIGITS)
PAD_COUNT = len(PADS)
HANDS = 2 * PAD_COUNT
BASES = slice(HANDS, HANDS + 2)
CRATE_COLUMN = HANDS + 2
FIRST_BED = CRATE_COLUMN + 1


def digits_of(index):
    return slice(PAD_COUNT * index, PAD_COUNT * (index + 1))


# In the local distal phalanx frame, metres and wxyz. A thin flat
# contact face over each rounded BioTac tip at the opposed grasp pose.
# The outer two pads reach inwards to the flat face of the octagonal
# quartz. Even after the edge round, 1.45 mm of each face overlaps it.
PAD_HALF = tuple((0.004, w, 0.008) for w in (0.0105, 0.006, 0.0105, 0.006))
PAD_BEVEL = 0.0007
# Normal compliance of the rubber, in N/m and N s/m. A 6 N load on
# one contact compresses the 8 mm pad by 0.30 mm in the static model.
PAD_SPRING = 20_000.0
PAD_DAMPING = 24.0
SLEEVES = (
    (
        (0.06077456, 0.00987462, 0.00153699),
        (0.04476912, 0.22046422, -0.73083391, -0.64441683),
    ),
    (
        (0.06110654, 0.00948139, 0.00000435),
        (0.11599818, 0.11601296, -0.69746345, -0.69758882),
    ),
    (
        (0.06077648, 0.00987493, -0.00152853),
        (0.22048612, 0.04481611, -0.64428664, -0.73093920),
    ),
    (
        (0.06975360, 0.01393123, -0.00185872),
        (0.46140543, -0.51323637, -0.39016402, 0.60947969),
    ),
)

# At contact the three fingers converge at +/-18.7 mm and 0 on the far
# facet. The thumb opposes them on the near facet. Both faces are 25 mm
# from the nominal tool centre. The BioTac sensor frames are fixed joints.
# fmt: off
CONTACT = (
    -0.26388623, 0.50086771, 1.04258599, 0.61787552,
     0.00025098, 0.45586330, 1.07338437, 0.67192277,
     0.26437814, 0.50092146, 1.04253806, 0.61776351,
     1.55530871, 0.40708034, 0.01597380, 0.57344433,
)
RETRACT = (
    0.042, -0.089, -0.060, -0.028,
    0.000, -0.089, -0.060, -0.028,
   -0.042, -0.089, -0.060, -0.028,
   -0.012, -0.015, -0.091, -0.060,
)
# J^T F in Nm at the contact centres. The requested inward loads are
# 1.97, 2.14, 1.89 and 6 N. Each side takes half the specimen weight.
# PhysX limits the actual motor efforts. No force is applied to a crystal.
LOAD = (
     0.03602013, 0.21743530, 0.13913708, 0.06425384,
     0.00000811, 0.22757767, 0.14131942, 0.06025844,
    -0.03415747, 0.21005037, 0.13546572, 0.06313115,
     0.15692753, -0.05997569, 0.63102357, 0.43682215,
)
# fmt: on
STIFFNESS = 20.0
DAMPING = 0.07
OPEN = tuple(q + dq for q, dq in zip(CONTACT, RETRACT))
CLOSE = tuple(q + tau / STIFFNESS for q, tau in zip(CONTACT, LOAD))


def flex(index, middle, ring, thumb):
    """Four independent fractions of travel between the open and loaded shapes."""
    values = (index, middle, ring, thumb)
    if not all(0 <= v <= 1 for v in values):
        raise ValueError("each closure must be in [0, 1]")
    return tuple(
        a + (b - a) * values[j // 4] for j, (a, b) in enumerate(zip(OPEN, CLOSE))
    )


# Model the V4 mass budget instead of the uniform placeholders in the
# USD. Each row gives mass (g), equivalent box size and COM (mm).
# The five rows are links 0 to 3 and the fixed tactile sensor. Link splits
# and inertias are estimates, digit totals come from the manufacturer.
FINGER = (
    (40, (20, 26, 21), (0, 0, 0)),
    (55, (57, 26, 27), (27, 0, 0)),
    (42, (43, 26, 27), (19, 0, 0)),
    (26, (58, 20, 21), (24, 0, 0)),
    (7, (14, 14, 14), (0, 0, 0)),
)
THUMB = (
    (55, (29, 40, 40), (10, -14, -12)),
    (55, (24, 24, 32), (0, 0, 43)),
    (45, (55, 27, 27), (25, 0, 0)),
    (28, (73, 26, 27), (32, 0, 0)),
    (7, (14, 14, 14), (0, 0, 0)),
)
LINK_MASS = {
    f"{digit}_{link}": row
    for digit in DIGITS
    for link, row in zip(
        ("link_0", "link_1", "link_2", "link_3", "biotac_tip"),
        THUMB if digit == "thumb" else FINGER,
    )
}
LINK_MASS["palm_link"] = (380, (90, 100, 99), (0, 8, -49))
