"""What is worth something in the old manor: small things for the cart, and five that nobody can lift.

Every thing stands on z = 0 and shows its face along +y. The big ones stand on a movers' frame (see
haul.wheels): they look along +x, where they are pushed to, and have their bar behind them.
"""

from __future__ import annotations

import math

import numpy as np

from haul.paint import paint
from haul.places import manor_fine as fine
from haul.rules import DELICATE, GLASS, NORMAL, STURDY, Toughness
from haul.shapes import Box, Mesh, Part, block, cylinder, ellipsoid, join, merged, moved, prism, ring, rounded_block, scaled, tube, turned, upright
from haul.things import BRASS, CREAM, DARK, GOLD, SILVER, Hold, Kind, _handle, ball, full, smooth, stack
from haul.wheels import DECK, trolley

ACROSS = math.pi / 2  # the fingers close along y
MAHOGANY, MAHOGANY_LIT = paint("4b1d14", rough=0.22), paint("6d2f1f", rough=0.25)
EBONY = paint("191416", rough=0.2)
WAX, WICK = paint("eadfc6", rough=0.55), paint("201a18")
FLAME = paint("ffc766", glow=7.0)
IVORY = paint("eadcbc", rough=0.35)
BONE, SOCKET = paint("d9cdb0", rough=0.7), paint("1b1512", rough=0.9)
ROSE, ROSE_DARK = paint("b3202f", rough=0.6), paint("7d1420", rough=0.6)
STEM = paint("37603a", rough=0.7)
STRAP = paint("c9772c", rough=0.85)  # what holds a big thing on its frame


def _spun(points, sides=28, curved=True) -> Mesh:
    return full(points, curved, sides)


def _on_face(mesh: Mesh, at) -> Mesh:
    """Something that lies flat, set upright so that its upper side looks along +y."""
    return moved(mesh, at, 0, 0, -math.pi / 2)


# ---------------------------------------------------------------- tiny


def perfume_bottle():
    glass, silk = paint("8d49b8", rough=0.05), paint("7c2233", rough=0.8)
    body = [(0.022, 0.0), (0.031, 0.010), (0.0315, 0.050), (0.024, 0.066), (0.010, 0.072)]
    cuts = [moved(block((0.0016, 0.0045, 0.018), (0.0312, 0, 0.031)), yaw=a) for a in np.arange(9) * math.tau / 9]
    collar = _spun([(0.011, 0.070), (0.012, 0.074), (0.009, 0.082)], 20, False)
    stopper = ball((0.0115, 0.0115, 0.0095), (0, 0, 0.090), 8)
    hose = tube([(0.008, 0, 0.078), (0.026, 0, 0.082), (0.040, 0, 0.070), (0.044, 0, 0.050)], 0.0028, 8)
    bulb = ball((0.011, 0.011, 0.015), (0.045, 0, 0.036), 12)
    model = [
        Part(join(_spun(body, 18, False), stopper), glass),
        Part(join(*cuts), paint("c08be0", rough=0.05)),
        Part(collar, GOLD),
        Part(join(hose, bulb), silk),
    ]
    solids = [*stack([(0.022, 0.0), (0.0315, 0.010), (0.0315, 0.050), (0.011, 0.072), (0.010, 0.099)]), Box((0.011, 0.010, 0.025), (0.044, 0, 0.046))]
    return model, solids, Hold((0, 0, 0.054), 0.063, ACROSS), fine.perfume_bottle()


def hand_mirror():
    glass = paint("d5e6ec", rough=0.03, metal=0.55)
    oval = [(0.050 * math.cos(a), 0.040 * math.sin(a)) for a in np.arange(36) * math.tau / 36]
    rim = scaled(ring(0.050, 0.0075, sides=36, around=8), (1.0, 0.82, 1.0))
    beads = [ball(0.0042, (0.050 * math.cos(a), 0.041 * math.sin(a), 0.0140), 6) for a in np.arange(14) * math.tau / 14]
    grip = moved(_spun([(0.007, 0.0), (0.0115, 0.012), (0.0085, 0.035), (0.0115, 0.062), (0.0115, 0.082), (0.005, 0.094)], 16), (0.052, 0, 0.0115), 0, math.pi / 2)
    shell = ball((0.014, 0.018, 0.008), (0.055, 0, 0.0105), 12)
    model = [Part(prism(oval, 0.003, 0.0125), glass), Part(join(moved(rim, (0, 0, 0.0085)), *beads, grip, shell), SILVER)]
    solids = [prism([(1.13 * x, 1.17 * y) for x, y in oval[::3]], 0.0, 0.0165), Box((0.047, 0.0112, 0.0112), (0.099, 0, 0.0114))]
    return model, solids, Hold((0.074, 0, 0.0125), 0.023, ACROSS), fine.hand_mirror()


def chess_queen():
    outline = [(0.029, 0.0), (0.029, 0.008), (0.022, 0.017), (0.014, 0.026), (0.0095, 0.055), (0.009, 0.088)]
    collar = [(0.017, 0.092), (0.018, 0.097), (0.012, 0.102)]
    head = [(0.011, 0.102), (0.0165, 0.112), (0.0165, 0.133), (0.013, 0.137)]
    points = [ball(0.0040, (0.0145 * math.cos(a), 0.0145 * math.sin(a), 0.138), 8) for a in np.arange(8) * math.tau / 8]
    model = [
        Part(join(_spun(outline), _spun(collar, 28), _spun(head, 28, False), *points, ball(0.0062, (0, 0, 0.142), 12)), IVORY),
        Part(join(ring(0.0265, 0.0018, (0, 0, 0.0125)), ring(0.0168, 0.0014, (0, 0, 0.115)), ring(0.0168, 0.0014, (0, 0, 0.130))), GOLD),
    ]
    return model, stack([(0.029, 0.0), (0.029, 0.008), (0.012, 0.028), (0.010, 0.090), (0.0165, 0.108), (0.0165, 0.146)]), Hold((0, 0, 0.123), 0.033), fine.chess_queen()


def table_bell():
    bell = [(0.036, 0.0), (0.0355, 0.004), (0.029, 0.020), (0.0245, 0.040), (0.013, 0.054), (0.006, 0.057)]
    grip = [(0.006, 0.056), (0.0095, 0.066), (0.0085, 0.082), (0.0095, 0.100), (0.0115, 0.108), (0.006, 0.117)]
    model = [
        Part(join(_spun(bell), ring(0.0335, 0.0022, (0, 0, 0.007)), ring(0.0255, 0.0014, (0, 0, 0.036))), BRASS),
        Part(_spun(grip, 18), EBONY),
        Part(join(ring(0.0085, 0.0022, (0, 0, 0.0585), 20, 8), ball(0.0045, (0, 0, 0.118), 8)), GOLD),
    ]
    return model, stack([(0.036, 0.0), (0.035, 0.005), (0.0245, 0.040), (0.009, 0.057), (0.0095, 0.110), (0.006, 0.120)]), Hold((0, 0, 0.090), 0.019), fine.table_bell()


# ---------------------------------------------------------------- small


def chocolate_pot():
    china, wine = paint("f3ead9", rough=0.12), paint("7a1f2f", rough=0.18)
    body = [(0.030, 0.0), (0.033, 0.006), (0.041, 0.030), (0.043, 0.062), (0.035, 0.108), (0.0285, 0.138), (0.0285, 0.160)]
    lid = [(0.031, 0.160), (0.028, 0.167), (0.010, 0.174), (0.0055, 0.178), (0.0085, 0.185), (0.004, 0.190)]
    spout = tube([(0.034, 0, 0.066), (0.058, 0, 0.082), (0.066, 0, 0.112), (0.078, 0, 0.136)], [0.013, 0.010, 0.0075, 0.0065], 12)
    ear = tube([(-0.028, 0, 0.140), (-0.056, 0, 0.142), (-0.070, 0, 0.118), (-0.064, 0, 0.082), (-0.040, 0, 0.058)], 0.0052, 10)
    petals = [_on_face(ball((0.0085, 0.0085, 0.002), sides=8), (0.0095 * math.cos(a), 0.0425 - 0.0012 * abs(math.cos(a)), 0.066 + 0.0095 * math.sin(a))) for a in np.arange(5) * math.tau / 5]
    leaves = [_on_face(ball((0.010, 0.0038, 0.0015), sides=8), (s * 0.021, 0.0375, 0.060)) for s in (1, -1)]
    model = [
        Part(join(_spun(body), _spun(lid), spout), china),
        Part(join(turned([(0.0345, 0.106), (0.0358, 0.106), (0.0298, 0.134), (0.0285, 0.134)], 28), *petals), wine),
        Part(join(*leaves), STEM),
        Part(join(ear, ring(0.0335, 0.0018, (0, 0, 0.005)), ring(0.0355, 0.0016, (0, 0, 0.105)), ring(0.0295, 0.0018, (0, 0, 0.158))), GOLD),
    ]
    solids = [
        *stack([(0.033, 0.0), (0.043, 0.045), (0.042, 0.075), (0.0285, 0.138), (0.0290, 0.166), (0.008, 0.188)]),
        Box((0.014, 0.008, 0.032), (0.062, 0, 0.106)),
        Box((0.014, 0.005, 0.040), (-0.056, 0, 0.100)),
    ]
    return model, solids, Hold((0, 0, 0.150), 0.057, ACROSS), fine.chocolate_pot()


def skull_candle():
    head = ball((0.044, 0.055, 0.043), (0, -0.004, 0.066), 22)
    cheeks = rounded_block((0.032, 0.022, 0.020), 0.010, (0, 0.030, 0.040))
    jaw = rounded_block((0.026, 0.024, 0.012), 0.008, (0, 0.024, 0.013))
    sockets = [_on_face(ball((0.0125, 0.0115, 0.006), sides=12), (s * 0.017, 0.0475, 0.062)) for s in (1, -1)]
    nose = _on_face(prism([(-0.006, -0.005), (0.006, -0.005), (0.0, 0.008)], -0.004, 0.004), (0, 0.0535, 0.046))
    teeth = [block((0.0030, 0.0025, 0.0045), (x, 0.0505, 0.028)) for x in np.linspace(-0.020, 0.020, 7)]
    candle = cylinder(0.0140, 0.024, (0, -0.004, 0.128), 18)
    drips = [tube([(0.0135 * math.cos(a), -0.004 + 0.0135 * math.sin(a), 0.150), (0.0150 * math.cos(a), -0.004 + 0.015 * math.sin(a), 0.150 - long), (0.019 * math.cos(a), -0.004 + 0.022 * math.sin(a), 0.104 - 0.4 * long)], 0.0034, 6) for a, long in ((0.4, 0.020), (1.7, 0.030), (2.9, 0.016), (4.1, 0.028), (5.3, 0.022))]
    pool = ball((0.024, 0.026, 0.006), (0, -0.004, 0.105), 14)
    model = [
        Part(join(head, cheeks, jaw, *teeth), BONE),
        Part(join(*sockets, nose), SOCKET),
        Part(join(candle, pool, *drips), WAX),
        Part(cylinder(0.0012, 0.004, (0, -0.004, 0.155), 6), WICK),
        Part(ball((0.0045, 0.0045, 0.0095), (0, -0.004, 0.166), 10), FLAME),
    ]
    solids = [Box((0.040, 0.050, 0.040), (0, 0, 0.040)), ball((0.044, 0.055, 0.043), (0, -0.004, 0.066), 14), cylinder(0.0140, 0.028, (0, -0.004, 0.124), 14)]
    return model, solids, Hold((0, -0.004, 0.138), 0.028), fine.skull_candle()


def jewellery_casket():
    leather, velvet = paint("23434a", rough=0.35), paint("7a1730", rough=0.95)
    body = rounded_block((0.068, 0.0325, 0.020), 0.005, (0, 0, 0.027))
    lid = moved(scaled(cylinder(0.0325, 0.067, sides=28), (0.78, 1.0, 1.0)), (0, 0, 0.049), 0, math.pi / 2)
    bands = [block((0.0045, 0.0332, 0.020), (x, 0, 0.0272)) for x in (-0.046, 0.046)]
    hoops = [moved(scaled(cylinder(0.0334, 0.0045, sides=28), (0.78, 1.0, 1.0)), (x, 0, 0.049), 0, math.pi / 2) for x in (-0.046, 0.046)]
    edge = block((0.0690, 0.0334, 0.0018), (0, 0, 0.0485))
    feet = [ball(0.0070, (x, y, 0.006), 10) for x in (-0.058, 0.058) for y in (-0.023, 0.023)]
    lock = rounded_block((0.010, 0.002, 0.009), 0.002, (0, 0.0335, 0.044))
    stones = [ball((0.006, 0.005, 0.0045), (x, 0, 0.0745), 8) for x in (-0.024, 0.0, 0.024)]
    pearls = [ball(0.0038, (x, 0.0338, 0.029), 8) for x in (-0.028, -0.019, 0.019, 0.028)]
    model = [
        Part(join(body, lid), leather),
        Part(join(*bands, *hoops, edge, *feet, lock), GOLD),
        Part(join(*stones), paint("d02a4a", rough=0.05, glow=0.25)),
        Part(join(*pearls), CREAM),
        Part(block((0.066, 0.0329, 0.0012), (0, 0, 0.0461)), velvet),
    ]
    solids = [Box((0.0685, 0.0332, 0.0245), (0, 0, 0.0245)), moved(scaled(cylinder(0.0332, 0.068, sides=14), (0.78, 1.0, 1.0)), (0, 0, 0.049), 0, math.pi / 2)]
    return model, solids, Hold((0, 0, 0.036), 0.0668, ACROSS), fine.jewellery_casket()


def metronome():
    wood, face = paint("7b3f1d", rough=0.25), paint("e8d6a8", rough=0.5)

    def pyramid(x0, x1, z0, z1, y=0.0):
        low, high = [(-x0, -x0), (x0, -x0), (x0, x0), (-x0, x0)], [(-x1, -x1), (x1, -x1), (x1, x1), (-x1, x1)]
        v, f = prism(low, z0, z1)
        v = v.copy()
        v[4:8, :2] = high
        return v + (0, y, 0), f

    lean = math.atan2(0.048 - 0.0225, 0.165)
    front = moved(prism([(-0.030, -0.075), (0.030, -0.075), (0.014, 0.070), (-0.014, 0.070)], -0.001, 0.001), (0, 0.0365, 0.100), 0, 0, math.pi / 2 + lean)
    marks = [moved(block((0.010 - 0.0009 * i, 0.0008, 0.0008), (0, 0.0012, -0.052 + 0.014 * i)), (0, 0.0365, 0.100), 0, 0, lean) for i in range(8)]
    rod = moved(tube([(0, 0, -0.062), (0, 0, 0.074)], 0.0016, 8), (0, 0.0405, 0.100), 0, 0.20, lean)
    weight = moved(prism([(-0.010, -0.007), (0.010, -0.007), (0.007, 0.008), (-0.007, 0.008)], -0.0035, 0.0035), (0.0065, 0.0365, 0.134), 0, 0.20, math.pi / 2 + lean)
    model = [
        Part(join(rounded_block((0.056, 0.056, 0.008), 0.004, (0, 0, 0.014)), pyramid(0.048, 0.0225, 0.020, 0.185), rounded_block((0.0225, 0.0225, 0.015), 0.003, (0, 0, 0.199))), wood),
        Part(front, face),
        Part(join(*marks), DARK),
        Part(join(rod, weight, *(ball(0.0075, (x, y, 0.006), 8) for x in (-0.044, 0.044) for y in (-0.044, 0.044)), tube([(0.036, 0, 0.060), (0.056, 0, 0.060)], 0.003, 8), block((0.0015, 0.009, 0.006), (0.057, 0, 0.060))), BRASS),
    ]
    solids = [Box((0.056, 0.056, 0.010), (0, 0, 0.010)), pyramid(0.048, 0.0225, 0.020, 0.185), Box((0.0225, 0.0225, 0.0145), (0, 0, 0.1995))]
    return model, solids, Hold((0, 0, 0.200), 0.045, ACROSS), fine.metronome()


def crystal_ball():
    glass, mist = paint("b69cf0", rough=0.03, glow=0.45), paint("efe6ff", rough=0.2, glow=1.0)
    foot = [(0.044, 0.0), (0.043, 0.007), (0.026, 0.014), (0.013, 0.026), (0.015, 0.036), (0.026, 0.046)]
    claws = [moved(tube([(0.018, 0, 0.040), (0.034, 0, 0.050), (0.0385, 0, 0.070), (0.0345, 0, 0.082)], [0.005, 0.0045, 0.0035, 0.0025], 8), yaw=a) for a in np.arange(3) * math.tau / 3 + 0.5]
    wisps = [_on_face(ball((0.014, 0.005, 0.0015), sides=8), (x, 0.0355, z)) for x, z in ((-0.006, 0.090), (0.008, 0.080))]
    model = [Part(ball(0.0365, (0, 0, 0.084), 28), glass), Part(join(*wisps), mist), Part(join(_spun(foot), *claws), paint("8a5a35", rough=0.35, metal=0.5))]
    return model, [*stack([(0.044, 0.0), (0.043, 0.008), (0.015, 0.026), (0.030, 0.050)]), ball(0.0365, (0, 0, 0.084), 16)], Hold((0, 0, 0.0855), 0.073), fine.crystal_ball()


def porcelain_cat():
    china, blue = paint("f4f2ec", rough=0.08), paint("28479a", rough=0.12)
    body = moved(scaled(_spun([(0.036, 0.0), (0.042, 0.014), (0.040, 0.045), (0.029, 0.085), (0.017, 0.112), (0.012, 0.120)]), (0.92, 1.08, 1.0)), (0, -0.006, 0))
    head = ball((0.0275, 0.025, 0.0235), (0, 0.004, 0.136), 20)
    ears = [moved(cylinder(0.0105, 0.0095, sides=10, top_radius=0.0015), (s * 0.0165, 0.002, 0.161), 0, s * 0.28) for s in (1, -1)]
    paws = [ball((0.0105, 0.018, 0.0085), (s * 0.014, 0.036, 0.0085), 12) for s in (1, -1)]
    legs = [tube([(s * 0.014, 0.018, 0.078), (s * 0.014, 0.032, 0.040), (s * 0.014, 0.034, 0.010)], 0.0095, 10) for s in (1, -1)]
    muzzle = ball((0.0125, 0.0085, 0.0085), (0, 0.0265, 0.129), 12)
    tail = tube([(0.020, -0.040, 0.010), (0.044, -0.024, 0.010), (0.050, 0.008, 0.010), (0.036, 0.034, 0.010), (0.024, 0.044, 0.010)], [0.010, 0.0095, 0.009, 0.008, 0.006], 10)
    eyes = [_on_face(ball((0.0042, 0.0058, 0.0016), sides=8), (s * 0.0105, 0.0262, 0.141)) for s in (1, -1)]
    dots = [ball((0.0085, 0.003, 0.0085), (s * 0.026, 0.0165, 0.052), 8) for s in (1, -1)]
    model = [
        Part(join(body, head, *ears, *paws, *legs, muzzle, tail), china),
        Part(join(*eyes, *dots, ball((0.004, 0.003, 0.003), (0, 0.0350, 0.131), 8), *(moved(ring(0.0098, 0.0014, sides=16, around=6), (s * 0.014, 0.033, 0.026)) for s in (1, -1))), blue),
        Part(join(ring(0.0175, 0.0030, (0, 0.000, 0.1135), 24), ball(0.0055, (0, 0.0205, 0.1105), 10)), GOLD),
    ]
    solids = [*(moved(m, (0, -0.002, 0)) for m in stack([(0.044, 0.0), (0.043, 0.040), (0.018, 0.114)])), ball((0.0275, 0.026, 0.0245), (0, 0.004, 0.137), 14), Box((0.024, 0.014, 0.008), (0, 0.040, 0.008))]
    return model, solids, Hold((0, 0.003, 0.138), 0.055, across=0.0), fine.porcelain_cat()


# ---------------------------------------------------------------- medium


def candelabrum():
    foot = [(0.056, 0.0), (0.055, 0.007), (0.040, 0.013), (0.017, 0.028), (0.010, 0.052), (0.015, 0.074), (0.009, 0.096), (0.0125, 0.140), (0.010, 0.205)]
    arms = [tube([(s * 0.008, 0, 0.140), (s * 0.036, 0, 0.122), (s * 0.066, 0, 0.132), (s * 0.079, 0, 0.166)], 0.0050, 10) for s in (1, -1)]
    curls = [moved(ring(0.011, 0.0032, sides=16, around=6), (s * 0.030, 0, 0.152), 0, 0, math.pi / 2) for s in (1, -1)]
    cup = _spun([(0.006, 0.0), (0.018, 0.008), (0.0185, 0.013), (0.0125, 0.017), (0.0135, 0.030)], 20, False)
    at = ((0.079, 0.164, 0.056), (-0.079, 0.164, 0.056), (0.0, 0.202, 0.078))  # where a cup stands, and how high its candle is
    candles = [cylinder(0.0105, high / 2, (x, 0, z + 0.026 + high / 2), 14) for x, z, high in at]
    drips = [ball((0.0035, 0.0035, 0.009), (x + 0.0098, 0, z + 0.022 + high), 6) for x, z, high in at]
    wicks = [cylinder(0.0012, 0.004, (x, 0, z + 0.030 + high), 6) for x, z, high in at]
    model = [Part(join(_spun(foot), *arms, *curls, *(moved(cup, (x, 0, z)) for x, z, _ in at)), SILVER), Part(join(*candles, *drips), WAX), Part(join(*wicks), WICK)]
    solids = [
        *stack([(0.056, 0.0), (0.054, 0.008), (0.015, 0.030), (0.0135, 0.205), (0.0185, 0.216)]),
        Box((0.080, 0.005, 0.014), (0, 0, 0.138)),
        *(cylinder(0.0170, 0.016, (x, 0, z + 0.014), 12) for x, z, _ in at[:2]),
        *(cylinder(0.0105, high / 2, (x, 0, z + 0.026 + high / 2), 12) for x, z, high in at),
    ]
    return model, solids, Hold((0, 0, 0.284), 0.021, ACROSS), fine.candelabrum()


def mantel_clock():
    stone, wine = paint("26211f", rough=0.18), paint("6b2430", rough=0.2)
    steps = [rounded_block((0.100, 0.044, 0.010), 0.004, (0, 0, 0.010)), rounded_block((0.088, 0.038, 0.006), 0.004, (0, 0, 0.026))]
    body = block((0.062, 0.032, 0.052), (0, 0, 0.084))
    arch = _on_face(cylinder(0.062, 0.032, sides=40), (0, 0, 0.136))
    pillars = [cylinder(0.0075, 0.046, (s * 0.074, 0.010, 0.078), 16) for s in (1, -1)]
    knobs = [ball((0.009, 0.009, 0.011), (s * 0.074, 0.010, 0.133), 12) for s in (1, -1)]
    feet = [cylinder(0.0105, 0.003, (s * 0.074, 0.010, z), 16) for s in (1, -1) for z in (0.034, 0.124)]
    dial = _on_face(cylinder(0.045, 0.002, sides=36), (0, 0.0335, 0.136))
    rim = _on_face(ring(0.0455, 0.0038, sides=36), (0, 0.0345, 0.136))
    marks = [moved(block((0.0016, 0.0008, 0.0052), (0, 0, 0.0375)), (0, 0.0360, 0.136), 0, a) for a in np.arange(12) * math.tau / 12]
    hands = [moved(block((0.0014, 0.0007, long / 2), (0, 0, long / 2 - 0.004)), (0, 0.0372, 0.136), 0, a) for long, a in ((0.034, 0.9), (0.024, -1.1))]
    window = _on_face(cylinder(0.017, 0.0015, sides=24), (0, 0.0330, 0.062))
    bob = _on_face(cylinder(0.0085, 0.0015, sides=16), (0.004, 0.0350, 0.058))
    bar, bars = _handle(0.030, 0.196, 0.226)
    model = [
        Part(join(*steps, body, arch), stone),
        Part(join(*pillars), wine),
        Part(join(*knobs, *feet, rim, bob, _on_face(ring(0.0175, 0.0018, sides=24, around=6), (0, 0.0338, 0.062)), bar), GOLD),
        Part(dial, CREAM),
        Part(join(*marks, *hands, window), DARK),
    ]
    solids = [Box((0.099, 0.043, 0.016), (0, 0, 0.016)), Box((0.082, 0.034, 0.053), (0, 0, 0.084)), _on_face(cylinder(0.062, 0.034, sides=18), (0, 0, 0.136)), *bars]
    return model, solids, Hold((0, 0, 0.226), 0.016, ACROSS), fine.mantel_clock()


def decanter():
    glass, brandy = paint("d9ecec", rough=0.03, clear=0.62), paint("b2601c", rough=0.06, glow=0.12)
    outline = [(0.046, 0.0), (0.058, 0.010), (0.062, 0.045), (0.055, 0.085), (0.028, 0.122), (0.0160, 0.146), (0.0160, 0.190)]
    skin = np.asarray(smooth(outline, 4))
    wall = [(max(r - 0.003, 0.004), max(z, 0.006)) for r, z in skin[::-1]]
    fill = [(0.042, 0.005), (0.0540, 0.012), (0.0585, 0.045), (0.0535, 0.078), (0.0500, 0.086)]
    cuts = [moved(block((0.0018, 0.0060, 0.017), (0.0612, 0, 0.040)), yaw=a) for a in np.arange(12) * math.tau / 12]
    stopper = _spun([(0.012, 0.186), (0.0200, 0.192), (0.0215, 0.202), (0.010, 0.215)], 8, False)
    model = [
        Part(_spun(fill, 28, False), brandy),
        Part(join(*cuts, stopper), paint("eef6f6", rough=0.04)),
        Part(join(ring(0.0170, 0.0024, (0, 0, 0.150), 24, 8), ring(0.0172, 0.0026, (0, 0, 0.188), 24, 8)), SILVER),
        Part(moved(block((0.0010, 0.0140, 0.0085), (0.0575, 0, 0.090)), yaw=math.pi / 2), SILVER),
        Part(turned([*map(tuple, skin), *wall], 28), glass),
    ]
    return model, stack([(0.046, 0.0), (0.0625, 0.014), (0.0625, 0.050), (0.0165, 0.146), (0.0165, 0.190), (0.0210, 0.214)]), Hold((0, 0, 0.170), 0.033), fine.decanter()


def stuffed_raven():
    feather, sheen = paint("15161c", rough=0.35), paint("2a3350", rough=0.3)
    body = moved(ellipsoid((0.064, 0.0310, 0.038), rings=9, sides=18), (0, 0, 0.138), 0, -0.55)
    neck = moved(ellipsoid((0.034, 0.022, 0.024), rings=7, sides=14), (0.052, 0, 0.174), 0, -0.8)
    head = ball((0.027, 0.021, 0.021), (0.075, 0, 0.192), 16)
    beak = [moved(cylinder(0.0095, 0.021, sides=10, top_radius=0.001), (0.115, 0, 0.188 - 0.004 * i), 0, math.pi / 2 + 0.14) for i in range(2)]
    wings = [moved(ellipsoid((0.066, 0.0075, 0.026), rings=7, sides=12), (-0.016, s * 0.0285, 0.136), s * 0.05, -0.50) for s in (1, -1)]
    plumes = [moved(block((0.040, 0.0016, 0.0050), (-0.050, 0, 0)), (-0.018, s * 0.0315, 0.128 - 0.011 * i), s * 0.05, -0.56 - 0.06 * i) for s in (1, -1) for i in range(3)]
    tail = [moved(block((0.040, 0.0075, 0.0018), (-0.040, 0, 0)), (-0.044, y, 0.108), -3.0 * y, -0.42) for y in (-0.014, 0.0, 0.014)]
    eyes = [ball(0.0038, (0.083, s * 0.0180, 0.198), 8) for s in (1, -1)]
    legs = [tube([(0.004, s * 0.014, 0.108), (0.006, s * 0.014, 0.070)], 0.0032, 8) for s in (1, -1)]
    toes = [tube([(0.006 + 0.016 * d, s * 0.014, 0.066), (0.006 + 0.004 * d, s * 0.014, 0.072)], 0.0030, 6) for s in (1, -1) for d in (1, -1)]
    branch = tube([(-0.036, 0.004, 0.018), (-0.022, 0, 0.045), (0.002, 0, 0.060), (0.034, -0.004, 0.064), (0.056, -0.002, 0.078)], [0.013, 0.011, 0.0095, 0.008, 0.005], 10)
    foot = prism([(0.062 * math.cos(a) - 0.004, 0.044 * math.sin(a)) for a in np.arange(26) * math.tau / 26], 0.0, 0.018)
    model = [
        Part(join(body, neck, head, *tail), feather),
        Part(join(*wings, *plumes), sheen),
        Part(join(*beak, *legs, *toes), DARK),
        Part(join(*eyes, block((0.018, 0.0008, 0.005), (-0.004, 0.0442, 0.009))), GOLD),
        Part(foot, MAHOGANY),
        Part(branch, paint("5b4632", rough=0.9)),
    ]
    solids = [
        Box((0.058, 0.042, 0.009), (-0.004, 0, 0.009)),
        moved(ellipsoid((0.064, 0.0310, 0.038), rings=6, sides=12), (0, 0, 0.138), 0, -0.55),
        ball((0.032, 0.021, 0.024), (0.074, 0, 0.190), 12),
        Box((0.012, 0.010, 0.046), (0.002, 0, 0.064)),
        moved(block((0.040, 0.020, 0.004), (-0.040, 0, 0)), (-0.044, 0, 0.108), 0, -0.42),
    ]
    return model, solids, Hold((-0.008, 0, 0.136), 0.064, ACROSS), fine.stuffed_raven()


def rose_dome():
    glass = paint("dcecf0", rough=0.02, clear=0.84)
    foot = [(0.062, 0.0), (0.062, 0.010), (0.056, 0.014), (0.055, 0.020)]
    shell = [(0.0500, 0.020), (0.0500, 0.140), (0.0470, 0.162), (0.0360, 0.182), (0.0180, 0.194), (0.0060, 0.197)]
    inside = [(max(r - 0.0018, 0.003), z - 0.0012 * (i > 0)) for i, (r, z) in enumerate(shell)][::-1]
    stem = tube([(0.004, 0, 0.020), (0.000, 0.002, 0.060), (-0.004, 0, 0.104)], 0.0024, 8)
    leaves = [moved(ball((0.0150, 0.0065, 0.0014), (0.014, 0, 0), 10), (0.001, 0, z), a, -0.5) for z, a in ((0.052, 0.6), (0.066, 3.6), (0.080, 2.0))]
    outer = [moved(ball((0.0035, 0.0125, 0.0140), (0.0115, 0, 0), 10), (-0.004, 0, 0.118), a, 0.30) for a in np.arange(5) * math.tau / 5]
    inner = [moved(ball((0.0030, 0.0085, 0.0125), (0.0055, 0, 0), 8), (-0.004, 0, 0.122), a + 0.6, 0.12) for a in np.arange(4) * math.tau / 4]
    fallen = [moved(ball((0.0085, 0.0060, 0.0012), sides=8), (0.030 * math.cos(a), 0.030 * math.sin(a), 0.0222), a) for a in (0.7, 2.6, 4.4)]
    knob = _spun([(0.006, 0.195), (0.0110, 0.201), (0.0110, 0.222), (0.007, 0.226)], 18, False)
    model = [
        Part(_spun(foot, 32, False), MAHOGANY_LIT),
        Part(join(stem, *leaves), STEM),
        Part(join(*outer, *fallen), ROSE),
        Part(join(*inner), ROSE_DARK),
        Part(join(knob, ring(0.0515, 0.0022, (0, 0, 0.0215), 36, 8)), GOLD),
        Part(turned([*shell, *inside], 32), glass),
    ]
    return model, [*stack([(0.062, 0.0), (0.062, 0.011), (0.0505, 0.022), (0.0505, 0.142), (0.0360, 0.184), (0.0110, 0.198), (0.0110, 0.224)])], Hold((0, 0, 0.211), 0.022), fine.rose_dome()


def violin():
    varnish, edge = paint("a24c1b", rough=0.12), paint("5a2510", rough=0.2)

    def lobe(x, r, z0, z1, wide=1.0):
        return prism([(x + 0.93 * r * math.cos(a), wide * r * math.sin(a)) for a in np.arange(30) * math.tau / 30], z0, z1)

    def trunk(grow, z0, z1):
        waist = prism([(-0.062, -0.040 - grow), (-0.020, -0.0345 - grow), (0.022, -0.0345 - grow), (0.052, -0.038 - grow), (0.052, 0.038 + grow), (0.022, 0.0345 + grow), (-0.020, 0.0345 + grow), (-0.062, 0.040 + grow)], z0, z1)
        return join(lobe(-0.080, 0.062 + grow, z0, z1), lobe(0.066, 0.051 + grow, z0, z1), waist)

    holes = [moved(tube([(-0.036, s * 0.021, 0.0378), (-0.024, s * 0.018, 0.0384), (-0.010, s * 0.0215, 0.0384), (0.002, s * 0.0185, 0.0378)], 0.0016, 6)) for s in (1, -1)]
    strings = [tube([(-0.105, y, 0.0440), (-0.022, 1.15 * y, 0.0545), (0.225, 0.8 * y, 0.0505)], 0.0006, 4) for y in (-0.0066, -0.0022, 0.0022, 0.0066)]
    scroll = [_on_face(cylinder(0.0105 - 0.003 * i, 0.0070 + 0.0012 * i, sides=16), (0.252, 0, 0.038)) for i in range(2)]
    pegs = [_on_face(cylinder(0.0032, 0.0220, sides=8), (0.218 + 0.012 * i, 0.004 * (-1) ** i, 0.0385)) for i in range(3)]
    model = [
        Part(join(trunk(-0.0015, 0.0045, 0.0370), block((0.062, 0.0095, 0.0075), (0.166, 0, 0.0370)), *scroll, block((0.022, 0.0065, 0.007), (0.232, 0, 0.0365))), varnish),
        Part(join(trunk(0.0, 0.0, 0.0050), trunk(0.0, 0.0325, 0.0360)), edge),
        Part(join(block((0.094, 0.0105, 0.0028), (0.124, 0, 0.0480)), prism([(-0.128, -0.006), (-0.072, -0.0125), (-0.072, 0.0125), (-0.128, 0.006)], 0.0385, 0.0445), *holes, *pegs, ball((0.020, 0.016, 0.006), (-0.118, 0.026, 0.040), 12)), EBONY),
        Part(upright([(-0.0022, 0.0), (0.0022, 0.0), (0.0012, 0.0175), (-0.0012, 0.0175)], 0.0180), CREAM),
        Part(join(*strings), SILVER),
    ]
    bridge = model[3]
    model[3] = Part(moved(bridge.mesh, (-0.022, 0, 0.0365)), bridge.colour)
    solids = [
        cylinder(0.0600, 0.0190, (-0.080, 0, 0.0190), 20),
        cylinder(0.0490, 0.0190, (0.066, 0, 0.0190), 20),
        Box((0.050, 0.0345, 0.0190), (-0.005, 0, 0.0190)),
        Box((0.075, 0.0105, 0.0100), (0.185, 0, 0.0400)),
    ]
    return model, solids, Hold((0.001, 0, 0.0240), 0.069, ACROSS), fine.violin()


def burial_urn():
    marble, vein = paint("22382f", rough=0.15), paint("4f6b5c", rough=0.2)
    body = [(0.034, 0.0), (0.035, 0.008), (0.017, 0.020), (0.014, 0.032), (0.036, 0.060), (0.051, 0.100), (0.052, 0.128), (0.034, 0.154), (0.031, 0.166)]
    lid = [(0.036, 0.166), (0.035, 0.172), (0.024, 0.184), (0.009, 0.190), (0.0115, 0.196), (0.0115, 0.216), (0.006, 0.221)]
    ears = [tube([(s * 0.048, 0, 0.138), (s * 0.072, 0, 0.150), (s * 0.076, 0, 0.122), (s * 0.052, 0, 0.098)], 0.0046, 10) for s in (1, -1)]
    bands = [ring(r, 0.0022, (0, 0, z), 32, 8) for r, z in ((0.0345, 0.006), (0.0525, 0.114), (0.0355, 0.168), (0.0155, 0.026))]
    wreath = [_on_face(ball((0.0075, 0.0028, 0.0014), sides=8), (0.0165 * math.cos(a), 0.0515, 0.114 + 0.0165 * math.sin(a))) for a in np.arange(10) * math.tau / 10]
    veins = [moved(tube([(0.0525, 0, 0.082), (0.0532, 0.010, 0.100), (0.0515, 0.006, 0.134)], 0.0011, 5), yaw=a) for a in (0.7, 2.4, 3.7, 5.2)]
    model = [Part(join(_spun(body, 32), _spun(lid[:4], 32)), marble), Part(join(*ears, *bands, *wreath, _spun(lid[3:], 20, False)), GOLD), Part(join(*veins), vein)]
    solids = [
        *stack([(0.035, 0.0), (0.035, 0.009), (0.017, 0.030), (0.052, 0.100), (0.052, 0.130), (0.036, 0.158), (0.036, 0.172), (0.0115, 0.192), (0.0115, 0.219)]),
        *(Box((0.012, 0.005, 0.026), (s * 0.063, 0, 0.124)) for s in (1, -1)),
    ]
    return model, solids, Hold((0, 0, 0.207), 0.023), fine.burial_urn()


# ---------------------------------------------------------------- big ones, on wheels


def _strap(points, at: float, wide=0.022, thick=0.0025) -> list[Mesh]:
    """A band across the way it goes, over places (y, z) seen from behind, at x = `at`."""
    bands = []
    for (y0, z0), (y1, z1) in zip(points, points[1:]):
        long = math.hypot(y1 - y0, z1 - z0)
        bands.append(moved(block((wide, long / 2 + 0.002, thick)), (at, (y0 + y1) / 2, (z0 + z1) / 2), 0, 0, math.atan2(z1 - z0, y1 - y0)))
    return bands


def piano():
    """An upright piano that shows its keys to the left."""
    frame, solids, castors, bar = trolley(1.10, 0.60)
    silk, page = paint("8c2331", rough=0.9), paint("efe6cf", rough=0.9)
    z, x = DECK, 0.52
    case = [block((x, 0.145, 0.530), (0, -0.125, z + 0.530)), rounded_block((x + 0.012, 0.162, 0.014), 0.008, (0, -0.118, z + 1.072)), rounded_block((x + 0.008, 0.160, 0.026), 0.006, (0, -0.122, z + 0.026))]
    bed = [rounded_block((x, 0.135, 0.040), 0.010, (0, 0.150, z + 0.590))]
    ends = [rounded_block((0.026, 0.130, 0.040), 0.012, (s * (x - 0.026), 0.150, z + 0.660)) for s in (1, -1)]
    legs = []
    for s in (1, -1):
        turned_leg = _spun([(0.034, 0.05), (0.036, 0.08), (0.022, 0.12), (0.034, 0.24), (0.026, 0.40), (0.038, 0.50), (0.036, 0.555)], 16)
        legs += [moved(turned_leg, (s * (x - 0.050), 0.235, z)), rounded_block((0.036, 0.150, 0.026), 0.010, (s * (x - 0.050), 0.135, z + 0.026))]
    fields = [rounded_block((0.150, 0.008, 0.140), 0.006, (dx, 0.022, z + 0.880)) for dx in (-0.335, 0.335)]
    fields += [rounded_block((0.150, 0.008, 0.140), 0.006, (0, 0.022, z + 0.880))]
    fields += [rounded_block((0.215, 0.008, 0.185), 0.008, (dx, 0.022, z + 0.300)) for dx in (-0.245, 0.245)]
    cloths = [rounded_block((0.118, 0.006, 0.108), 0.004, (dx, 0.029, z + 0.880)) for dx in (-0.335, 0.335)]
    fret = [moved(ring(0.040, 0.0045, sides=20, around=6), (dx + k * 0.052, 0.037, z + 0.880), 0, 0, math.pi / 2) for dx in (-0.335, 0.335) for k in (-1, 0, 1)]
    keys = block((x - 0.056, 0.066, 0.011), (0, 0.206, z + 0.641))
    gaps_ = [block((0.0011, 0.0665, 0.0115), (at, 0.2062, z + 0.6412)) for at in np.arange(-x + 0.075, x - 0.06, 0.0235)]
    sharps = [block((0.0062, 0.040, 0.009), (at, 0.178, z + 0.658)) for i, at in enumerate(np.arange(-x + 0.075, x - 0.06, 0.0235)) if i % 7 not in (2, 6)]
    flap = moved(block((x - 0.054, 0.004, 0.052)), (0, 0.098, z + 0.690), 0, 0, 0.22)
    desk = [moved(block((0.180, 0.005, 0.008)), (0, 0.066, z + 0.772)), *(moved(block((0.075, 0.0018, 0.098)), (s * 0.077, 0.056, z + 0.872), 0, 0, 0.17 + 0.03 * s) for s in (1, -1))]
    lines = [moved(block((0.060, 0.0008, 0.0009)), (s * 0.077, 0.0590 - 0.17 * (dz - 0.0), z + 0.872 + dz), 0, 0, 0.17) for s in (1, -1) for dz in np.linspace(-0.070, 0.070, 9)]
    arms = [tube([(s * 0.455, 0.030, z + 0.800), (s * 0.440, 0.085, z + 0.780), (s * 0.420, 0.110, z + 0.805)], 0.0052, 8) for s in (1, -1)]
    dishes = [cylinder(0.021, 0.0035, (s * 0.420, 0.110, z + 0.808), 16) for s in (1, -1)]
    candles = [cylinder(0.0095, 0.050, (s * 0.420, 0.110, z + 0.861), 12) for s in (1, -1)]
    letters = [ball((0.030, 0.002, 0.011), (dx, 0.100, z + 0.698), 10) for dx in (-0.05, 0.0, 0.05)]
    over = [(-0.275, z + 0.02), (-0.275, z + 1.088), (0.042, z + 1.088), (0.292, z + 0.634), (0.292, z + 0.01)]
    model = [
        *frame,
        Part(join(*case, *bed, *ends, *legs, flap), MAHOGANY),
        Part(join(*fields), MAHOGANY_LIT),
        Part(join(*cloths), silk),
        Part(keys, IVORY),
        Part(join(*sharps, *gaps_, *lines), EBONY),
        Part(join(desk[0], *desk[1:]), page),
        Part(join(*fret, *arms, *dishes, *letters), BRASS),
        Part(join(*candles), WAX),
        Part(join(*_strap(over, -0.270), *_strap(over, 0.270)), STRAP),
    ]
    solids = (
        *solids,
        Box((x, 0.150, 0.540), (0, -0.120, z + 0.540)),
        Box((x, 0.130, 0.055), (0, 0.155, z + 0.605)),
        *(Box((0.038, 0.130, 0.277), (s * (x - 0.050), 0.155, z + 0.277)) for s in (1, -1)),
    )
    return model, solids, Hold((0, 0, z + 1.0), 0.06), castors, bar, fine.piano()


def grandfather_clock():
    """A longcase clock. It is as tall as a doorway, on wheels that stand close together."""
    frame, solids, castors, bar = trolley(0.62, 0.48)
    glass = paint("20160f", rough=0.05)
    z = DECK
    foot = [rounded_block((0.245, 0.165, 0.030), 0.008, (0, 0, z + 0.030)), rounded_block((0.225, 0.148, 0.150), 0.008, (0, 0, z + 0.205)), rounded_block((0.240, 0.160, 0.014), 0.008, (0, 0, z + 0.366))]
    waist = [block((0.165, 0.115, 0.460), (0, 0, z + 0.830))]
    hood = [rounded_block((0.240, 0.160, 0.018), 0.008, (0, 0, z + 1.300)), block((0.205, 0.140, 0.190), (0, -0.005, z + 1.500)), rounded_block((0.245, 0.165, 0.016), 0.008, (0, 0, z + 1.700))]
    horns = [tube([(s * 0.215, 0.120, z + 1.715), (s * 0.150, 0.120, z + 1.738), (s * 0.085, 0.120, z + 1.785), (s * 0.045, 0.120, z + 1.775)], [0.016, 0.015, 0.013, 0.011], 8) for s in (1, -1)]
    gable = moved(upright([(-0.215, 0.0), (0.215, 0.0), (0.150, 0.026), (0.080, 0.062), (-0.080, 0.062), (-0.150, 0.026)], 0.012), (0, 0.120, z + 1.714))
    balls = [ball((0.020, 0.020, 0.026), (dx, 0.120, z + 1.714 + dz), 12) for dx, dz in ((-0.215, 0.036), (0.215, 0.036), (0.0, 0.082))]
    pillars = [cylinder(0.0125, 0.182, (s * 0.212, 0.140, z + 1.500), 14) for s in (1, -1)]
    pillars += [cylinder(0.0110, 0.440, (s * 0.158, 0.108, z + 0.830), 12) for s in (1, -1)]
    panel = [rounded_block((0.165, 0.010, 0.105), 0.008, (0, 0.150, z + 0.205)), *(rounded_block((0.010, 0.100, 0.105), 0.006, (s * 0.224, 0, z + 0.205)) for s in (1, -1)), *(rounded_block((0.008, 0.075, 0.380), 0.006, (s * 0.165, 0, z + 0.830)) for s in (1, -1))]
    door = rounded_block((0.112, 0.008, 0.400), 0.006, (0, 0.118, z + 0.830))
    pane = rounded_block((0.082, 0.005, 0.360), 0.004, (0, 0.124, z + 0.830))
    rod = block((0.0035, 0.002, 0.250), (0.012, 0.131, z + 0.860))
    bob = moved(_on_face(cylinder(0.046, 0.005, sides=26), (0, 0, 0)), (0.012, 0.133, z + 0.600))
    weights = [cylinder(0.017, 0.055, (s * 0.048, 0.124, z + 0.930 + 0.05 * s), 14) for s in (1, -1)]
    square = rounded_block((0.150, 0.006, 0.150), 0.006, (0, 0.139, z + 1.500))
    dial = _on_face(cylinder(0.120, 0.003, sides=40), (0, 0.147, z + 1.500))
    rim = _on_face(ring(0.122, 0.0065, sides=40, around=8), (0, 0.149, z + 1.500))
    marks = [moved(block((0.0038, 0.0012, 0.013), (0, 0, 0.099)), (0, 0.1505, z + 1.500), 0, a) for a in np.arange(12) * math.tau / 12]
    hands = [moved(block((0.0042, 0.0012, long / 2), (0, 0, long / 2 - 0.012)), (0, 0.153, z + 1.500), 0, a) for long, a in ((0.100, 0.35), (0.068, -0.25))]
    corners = [ball((0.020, 0.003, 0.020), (sx * 0.122, 0.146, z + 1.500 + sz * 0.122), 10) for sx in (1, -1) for sz in (1, -1)]
    moon = [_on_face(cylinder(0.030, 0.0015, sides=20), (0, 0.1505, z + 1.555))]
    over = [(-0.122, z + 0.02), (-0.170, z + 0.375), (-0.122, z + 0.62), (0.130, z + 0.62), (0.172, z + 0.375), (0.172, z + 0.02)]
    model = [
        *frame,
        Part(join(*foot, *waist, *hood, *horns, gable, door), MAHOGANY),
        Part(join(*panel), MAHOGANY_LIT),
        Part(join(*pillars, *balls, rod, bob, *weights, rim, *corners), GOLD),
        Part(pane, glass),
        Part(square, paint("8d7b4a", rough=0.4, metal=0.4)),
        Part(dial, CREAM),
        Part(join(*marks, *hands), DARK),
        Part(join(*moon), paint("3a5c8c", rough=0.4)),
        Part(join(*_strap(over, 0.0)), STRAP),
    ]
    solids = (
        *solids,
        Box((0.240, 0.160, 0.190), (0, 0, z + 0.190)),
        Box((0.168, 0.122, 0.452), (0, 0, z + 0.832)),
        Box((0.235, 0.155, 0.216), (0, 0, z + 1.500)),
        Box((0.200, 0.030, 0.035), (0, 0.120, z + 1.751)),
    )
    return model, solids, Hold((0, 0, z + 1.6), 0.06), castors, bar, fine.grandfather_clock()


def concert_harp():
    """A gilded pedal harp, with its pillar in front and its sound box behind."""
    frame, solids, castors, bar = trolley(0.92, 0.50)
    gilt, board = paint("d9a441", rough=0.28, metal=0.45), paint("8a4a22", rough=0.2)
    gut, red, blue = paint("efe7d2", rough=0.5), paint("c23a3a", rough=0.5), paint("2f3f78", rough=0.5)
    z = DECK
    foot = [rounded_block((0.330, 0.170, 0.030), 0.012, (0.040, 0, z + 0.030)), rounded_block((0.290, 0.140, 0.050), 0.012, (0.050, 0, z + 0.105))]
    lions = [ball((0.045, 0.035, 0.030), (dx, dy, z + 0.018), 10) for dx in (-0.250, 0.330) for dy in (-0.140, 0.140)]
    pedals = [block((0.035, 0.010, 0.006), (-0.300, dy, z + 0.075)) for dy in (-0.105, -0.070, -0.035, 0.035, 0.070, 0.105)]
    top = z + 1.500
    pillar = moved(_spun([(0.050, 0.14), (0.052, 0.18), (0.034, 0.24), (0.031, 0.70), (0.029, 1.30), (0.046, 1.38), (0.050, 1.42)], 20), (0.335, 0, z))
    flutes = [moved(cylinder(0.0042, 0.500, sides=5), (0.335 + 0.0315 * math.cos(a), 0.0315 * math.sin(a), z + 0.780)) for a in np.arange(9) * math.tau / 9]
    crown = [moved(_spun([(0.050, 0.0), (0.060, 0.030), (0.052, 0.062), (0.026, 0.080)], 20), (0.335, 0, z + 1.415))]
    crown += [moved(ball((0.010, 0.016, 0.034), (0.054, 0, 0), 8), (0.335, 0, z + 1.455), a) for a in np.arange(8) * math.tau / 8]
    # The sound box leans back from the foot to the shoulder, and gets narrower on the way.
    low, high = np.array([0.120, 0.0, z + 0.140]), np.array([-0.365, 0.0, z + 1.250])
    rows = []
    for share, wide, deep in ((0.0, 0.150, 0.085), (0.12, 0.148, 0.095), (0.6, 0.095, 0.072), (0.96, 0.050, 0.045), (1.0, 0.040, 0.034)):
        middle = low + share * (high - low)
        along = (high - low) / np.linalg.norm(high - low)
        back = np.array([-along[2], 0.0, along[0]])
        rows.append([middle + deep * (math.sin(a) + 0.15) * back * (1.25 if math.sin(a) > 0 else 0.35) + np.array([0.0, wide * math.cos(a), 0.0]) for a in np.arange(18) * math.tau / 18])
    from haul.shapes import _skin

    v = np.array(rows).reshape(-1, 3)
    box = _skin(v, len(rows), 18)
    if np.einsum("ij,ij->i", np.cross(v[box[1][0][1]] - v[box[1][0][0]], v[box[1][0][2]] - v[box[1][0][0]])[None], (v[box[1][0][0]] - v[:18].mean(axis=0))[None])[0] < 0:
        box = box[0], box[1][:, ::-1]
    neck_line = [(0.335, 0, z + 1.440), (0.250, 0, z + 1.475), (0.130, 0, z + 1.420), (0.000, 0, z + 1.310), (-0.140, 0, z + 1.235), (-0.270, 0, z + 1.250), (-0.365, 0, z + 1.290)]
    neck = scaled(tube(neck_line, [0.036, 0.040, 0.042, 0.040, 0.040, 0.038, 0.034], 12), (1.0, 0.62, 1.0))
    curl = moved(ring(0.030, 0.014, sides=18, around=8), (-0.385, 0, z + 1.300), 0, 0, math.pi / 2)
    where = np.linspace(-0.310, 0.255, 25)
    neck_at = np.interp(where, [p[0] for p in neck_line[::-1]], [p[2] for p in neck_line[::-1]]) - 0.030
    board_at = np.interp(where, [high[0], low[0], 0.30], [high[2], low[2], z + 0.150]) + 0.012
    strings = [tube([(x, 0, a), (x + 0.012, 0, b)], 0.0014, 4) for x, a, b in zip(where, board_at, neck_at)]
    pins = [moved(cylinder(0.004, 0.030, sides=6), (x + 0.012, 0, b + 0.020), 0, 0, math.pi / 2) for x, b in zip(where, neck_at)]
    leaves = [moved(ball((0.024, 0.010, 0.006), sides=8), (0.335 + 0.036 * math.cos(a), 0.036 * math.sin(a), z + 0.300 + 0.03 * i), a, -1.1) for i, a in enumerate(np.arange(6) * math.tau / 6)]
    over = [(-0.180, z + 0.01), (-0.145, z + 0.160), (0.145, z + 0.160), (0.180, z + 0.01)]
    model = [
        *frame,
        Part(join(*foot, *lions, *pedals, pillar, *flutes, *crown, neck, curl, *leaves), gilt),
        Part(box, board),
        Part(join(*(s for i, s in enumerate(strings) if i % 7 not in (0, 3))), gut),
        Part(join(*strings[::7]), red),
        Part(join(*strings[3::7]), blue),
        Part(join(*pins), SILVER),
        Part(join(*_strap(over, 0.180), *_strap(over, -0.120)), STRAP),
    ]
    solids = (
        *solids,
        Box((0.330, 0.170, 0.078), (0.040, 0, z + 0.078)),
        cylinder(0.050, 0.700, (0.335, 0, z + 0.800), 12),
        box,
        upright([(0.335, z + 1.400), (0.335, z + 1.500), (0.180, z + 1.500), (-0.040, z + 1.330), (-0.040, z + 1.250), (0.060, z + 1.290)], 0.030),
        upright([(-0.040, z + 1.200), (-0.040, z + 1.340), (-0.410, z + 1.330), (-0.410, z + 1.240), (-0.200, z + 1.190)], 0.030),
        upright([(0.285, z + 0.150), (0.285, z + 1.420), (-0.320, z + 1.200), (0.130, z + 0.160)], 0.008),
    )
    return model, solids, Hold((0, 0, top), 0.06), castors, bar, fine.concert_harp()


def golden_angel():
    """A statue on a plinth of black marble."""
    frame, solids, castors, bar = trolley(0.72, 0.58)
    gilt, shade = paint("f2b43f", rough=0.24, metal=0.5), paint("b8812a", rough=0.35, metal=0.5)
    stone = paint("1f1d22", rough=0.12)
    z = DECK
    plinth = [rounded_block((0.270, 0.230, 0.035), 0.010, (0, 0, z + 0.035)), rounded_block((0.235, 0.195, 0.105), 0.008, (0, 0, z + 0.175)), rounded_block((0.255, 0.215, 0.022), 0.010, (0, 0, z + 0.302))]
    foot = z + 0.324
    robe = scaled(_spun([(0.175, 0.0), (0.170, 0.030), (0.135, 0.220), (0.105, 0.430), (0.088, 0.560), (0.098, 0.650), (0.112, 0.760), (0.085, 0.840), (0.040, 0.880)], 30), (1.0, 0.80, 1.0))
    folds = [moved(tube([(0.172, 0, 0.012), (0.150, 0, 0.150), (0.118, 0, 0.340), (0.090, 0, 0.540)], [0.016, 0.013, 0.010, 0.004], 8), yaw=a) for a in np.arange(11) * math.tau / 11]
    sash = scaled(ring(0.093, 0.012, (0, 0, 0.565), 28, 8), (1.0, 0.82, 1.0))
    head = ball((0.062, 0.068, 0.078), (0, 0.006, 0.968), 20)
    neck = cylinder(0.030, 0.045, (0, 0, 0.890), 14)
    hair = [ball((0.071, 0.070, 0.074), (0, -0.016, 0.988), 18), ball((0.060, 0.034, 0.090), (0, -0.056, 0.915), 14), ball((0.026, 0.026, 0.024), (0, -0.050, 1.060), 12)]
    nose = ball((0.008, 0.012, 0.013), (0, 0.073, 0.964), 8)
    lids = [ball((0.012, 0.004, 0.004), (s * 0.024, 0.066, 0.977), 8) for s in (1, -1)]
    lips = ball((0.013, 0.005, 0.004), (0, 0.070, 0.936), 8)
    arms = [tube([(0.098, 0.004, 0.800), (0.176, 0.050, 0.870), (0.168, 0.105, 1.020), (0.150, 0.125, 1.110)], [0.038, 0.031, 0.026, 0.018], 12), tube([(-0.098, 0.004, 0.800), (-0.158, 0.060, 0.670), (-0.080, 0.128, 0.640), (0.010, 0.122, 0.690)], [0.038, 0.032, 0.026, 0.018], 12)]
    sleeves = [ball((0.050, 0.044, 0.060), (s * 0.112, 0.010, 0.790), 12) for s in (1, -1)]
    hands = [ball((0.020, 0.016, 0.026), (0.147, 0.130, 1.132), 10), ball((0.026, 0.014, 0.018), (0.020, 0.122, 0.698), 10)]
    star = moved(upright([(r * math.cos(a), r * math.sin(a)) for a, r in zip(np.arange(10) * math.pi / 5 + math.pi / 2, [0.082, 0.034] * 5)], 0.014), (0.147, 0.136, 1.222))
    wing = [(0.030, 0.560), (0.120, 0.470), (0.210, 0.300), (0.262, 0.210), (0.300, 0.330), (0.320, 0.560), (0.326, 0.820), (0.300, 1.040), (0.232, 1.180), (0.150, 1.160), (0.070, 1.000), (0.030, 0.820)]
    wings = [moved(upright(wing, 0.018), (0, -0.118, 0)), moved(upright([(-x, y) for x, y in wing[::-1]], 0.018), (0, -0.118, 0))]
    quills = [tube([(s * (0.070 + 0.030 * i), -0.098, 0.930 - 0.012 * i), (s * (0.110 + 0.034 * i), -0.094, 0.700 - 0.035 * i), (s * (0.150 + 0.026 * i), -0.098, 0.480 - 0.030 * i + 0.055 * (i > 3) * (i - 3))], [0.016, 0.014, 0.006], 6) for s in (1, -1) for i in range(6)]
    brow = [tube([(s * 0.060, -0.096, 0.990), (s * 0.150, -0.096, 1.135), (s * 0.230, -0.096, 1.155), (s * 0.298, -0.096, 1.030)], [0.020, 0.024, 0.022, 0.014], 8) for s in (1, -1)]
    halo = moved(ring(0.092, 0.0055, sides=30, around=8), (0, -0.040, 1.075), 0, 0, 0.5)
    plate = block((0.110, 0.003, 0.034), (0, 0.1965, z + 0.185))
    body = [moved(mesh, (0, 0, foot)) for mesh in (robe, sash, head, neck, nose, lids[0], lids[1], lips, *arms, *sleeves, *hands, star, *wings, *brow, halo)]
    dark = [moved(mesh, (0, 0, foot)) for mesh in (*folds, *hair, *quills)]
    over = [(-0.236, z + 0.01), (-0.222, z + 0.328), (-0.150, z + 0.336)]
    also = [(0.150, z + 0.336), (0.222, z + 0.328), (0.236, z + 0.01)]
    model = [
        *frame,
        Part(join(*plinth), stone),
        Part(join(*body, plate), gilt),
        Part(join(*dark), shade),
        Part(join(*_strap(over, 0.120), *_strap(over, -0.120), *_strap(also, 0.120), *_strap(also, -0.120)), STRAP),
    ]
    solids = (
        *solids,
        Box((0.268, 0.228, 0.035), (0, 0, z + 0.035)),
        Box((0.245, 0.205, 0.127), (0, 0, z + 0.197)),
        *(moved(scaled(m, (1.0, 0.80, 1.0)), (0, 0, foot)) for m in stack([(0.182, 0.0), (0.140, 0.220), (0.096, 0.560), (0.118, 0.760), (0.060, 0.880)])),
        moved(ball((0.070, 0.080, 0.092), (0, -0.006, 0.980), 14), (0, 0, foot)),
        moved(upright([(0.030, 0.560), (0.262, 0.210), (0.326, 0.560), (0.326, 0.820), (0.300, 1.040), (0.232, 1.180), (0.150, 1.160)], 0.022), (0, -0.112, foot)),
        moved(upright([(-0.150, 1.160), (-0.232, 1.180), (-0.300, 1.040), (-0.326, 0.820), (-0.326, 0.560), (-0.262, 0.210), (-0.030, 0.560)], 0.022), (0, -0.112, foot)),
        Box((0.045, 0.060, 0.190), (0.160, 0.085, foot + 1.000)),
        Box((0.080, 0.030, 0.040), (-0.070, 0.110, foot + 0.670)),
    )
    return model, solids, Hold((0, 0, foot + 1.0), 0.06), castors, bar, fine.golden_angel()


def standing_coffin():
    """A coffin that leans on nothing: it stands upright on its frame, broad at the shoulders."""
    frame, solids, castors, bar = trolley(0.80, 0.52)
    wood, lit, velvet = paint("2c1712", rough=0.2), paint("4a2419", rough=0.22), paint("7d1628", rough=0.95)
    z = DECK

    def outline(shrink: float):
        return [(-0.185 + shrink, 0.075 + shrink), (0.185 - shrink, 0.075 + shrink), (0.325 - shrink, 1.240), (0.195 - 0.6 * shrink, 1.780 - shrink), (-0.195 + 0.6 * shrink, 1.780 - shrink), (-0.325 + shrink, 1.240)]

    def slab(shrink, y0, y1):
        return moved(upright(outline(shrink), (y1 - y0) / 2), (0, (y0 + y1) / 2, z))

    foot = [rounded_block((0.300, 0.215, 0.038), 0.010, (0, 0, z + 0.038)), *(rounded_block((0.030, 0.200, 0.080), 0.008, (s * 0.225, 0, z + 0.150)) for s in (1, -1))]
    sides = [(0.262, 0.62), (0.312, 1.10), (0.262, 1.50)]  # where a handle is, on the slanting sides
    handles = []
    for x, h in sides:
        for s in (1, -1):
            handles += [tube([(s * (x - 0.012), -0.070, z + h), (s * (x + 0.030), -0.070, z + h), (s * (x + 0.030), 0.070, z + h), (s * (x - 0.012), 0.070, z + h)], 0.0075, 8), *(ball((0.010, 0.018, 0.024), (s * (x - 0.004), dy, z + h), 8) for dy in (-0.070, 0.070))]
    nails = [ball(0.0065, (x, 0.186, z + h), 6) for x, h in ((-0.150, 0.16), (0.150, 0.16), (-0.205, 0.55), (0.205, 0.55), (-0.262, 0.98), (0.262, 0.98), (-0.232, 1.46), (0.232, 1.46), (-0.150, 1.70), (0.150, 1.70))]
    plate = [rounded_block((0.090, 0.004, 0.045), 0.010, (0, 0.200, z + 1.300))]
    words = [block((0.055 - 0.012 * i, 0.001, 0.0035), (0, 0.2045, z + 1.314 - 0.016 * i)) for i in range(3)]
    # A bat over the plate, and a long narrow field below it.
    bat = moved(upright([(0.0, -0.030), (0.035, -0.012), (0.070, -0.026), (0.092, 0.000), (0.130, 0.004), (0.090, 0.050), (0.040, 0.026), (0.018, 0.040), (-0.018, 0.040), (-0.040, 0.026), (-0.090, 0.050), (-0.130, 0.004), (-0.092, 0.000), (-0.070, -0.026), (-0.035, -0.012)], 0.005), (0, 0.200, z + 1.500))
    field = moved(upright([(-0.085, 0.220), (0.085, 0.220), (0.150, 1.080), (0.0, 1.170), (-0.150, 1.080)], 0.006), (0, 0.197, z))
    roses = [ball((0.022, 0.014, 0.020), (0.030 * math.cos(a), 0.207, z + 0.760 + 0.030 * math.sin(a)), 8) for a in np.arange(5) * math.tau / 5]
    leaves = [moved(ball((0.030, 0.006, 0.010), sides=8), (0.070 * math.cos(a), 0.204, z + 0.760 + 0.060 * math.sin(a)), 0, -a) for a in (0.2, 1.2, 2.0, 3.0, 4.0, 5.3)]
    over = [(-0.182, z + 0.45), (0.194, z + 0.45)]
    model = [
        *frame,
        Part(join(*foot, slab(0.0, -0.175, 0.125), slab(0.004, 0.145, 0.178)), wood),
        Part(join(slab(0.045, 0.178, 0.194), field), lit),
        Part(slab(0.008, 0.125, 0.145), velvet),
        Part(join(*handles, *nails, *plate, bat), BRASS),
        Part(join(*words), DARK),
        Part(join(*roses), ROSE_DARK),
        Part(join(*leaves), STEM),
        Part(join(*(m for h, x in ((0.40, 0.232), (0.90, 0.288)) for m in _band(x, h + z))), STRAP),
    ]
    solids = (*solids, Box((0.298, 0.212, 0.038), (0, 0, z + 0.038)), Box((0.255, 0.195, 0.080), (0, 0, z + 0.150)), moved(upright(outline(0.0), 0.184), (0, 0.009, z)))
    return model, solids, Hold((0, 0, z + 1.6), 0.06), castors, bar, fine.standing_coffin()


def _band(x: float, z: float) -> list[Mesh]:
    """A strap around something upright that is so wide there."""
    return [block((x, 0.0025, 0.020), (0, 0.2005, z)), block((x, 0.0025, 0.020), (0, -0.1785, z)), *(block((0.0025, 0.190, 0.020), (s * x, 0.011, z)) for s in (1, -1))]


# ---------------------------------------------------------------- all of them

# Sizes and dollars of the big ones are those of the original. Their masses are not: there four players lift
# such things together. Nor is their toughness: on wheels they are never dropped, and when a corner of them
# hits a door frame at a run their middle gets slower by less than 1 m/s. That has to cost something.
# The small ones are our own, within what things of their size are worth there.
STRUNG, GILDED = Toughness(70, 100), Toughness(60, 100)
SMALL = [
    (perfume_bottle, "tiny", (1000, 1800), 0.4, GLASS),
    (hand_mirror, "tiny", (700, 1200), 0.4, DELICATE),
    (chess_queen, "tiny", (700, 1200), 0.4, NORMAL),
    (table_bell, "tiny", (400, 800), 0.5, STURDY),
    (chocolate_pot, "small", (1300, 2200), 0.7, GLASS),
    (skull_candle, "small", (900, 1500), 0.8, NORMAL),
    (jewellery_casket, "small", (2600, 3800), 1.0, NORMAL),
    (metronome, "small", (700, 1200), 0.7, NORMAL),
    (crystal_ball, "small", (1900, 2900), 1.0, GLASS),
    (porcelain_cat, "small", (1000, 1700), 0.6, GLASS),
    (candelabrum, "medium", (2000, 3000), 1.6, NORMAL),
    (mantel_clock, "medium", (2500, 3700), 2.2, NORMAL),
    (decanter, "medium", (1600, 2600), 1.1, GLASS),
    (stuffed_raven, "medium", (1400, 2300), 0.9, STURDY),
    (rose_dome, "medium", (2000, 3000), 0.8, GLASS),
    (violin, "medium", (3000, 4500), 0.6, DELICATE),
    (burial_urn, "medium", (1700, 2700), 1.6, NORMAL),
]
BIG = [
    (piano, (30000, 45000), 40.0, STRUNG),
    (grandfather_clock, (18000, 25000), 26.0, GILDED),
    (concert_harp, (18000, 25000), 26.0, STRUNG),
    (golden_angel, (18000, 25000), 34.0, GILDED),
    (standing_coffin, (18000, 25000), 36.0, NORMAL),
]


def _kinds() -> dict[str, Kind]:
    kinds = {}
    for build, size, worth, mass, tough in SMALL:
        model, solids, hold, *looks = build()
        name = build.__name__.replace("_", " ")
        kinds[name] = Kind(name, size, worth, mass, tough, hold, merged(model), tuple(solids), looks=merged(*looks))
    for build, worth, mass, tough in BIG:
        model, solids, hold, castors, bar, *looks = build()
        name = build.__name__.replace("_", " ")
        kinds[name] = Kind(name, "big", worth, mass, tough, hold, merged(model), tuple(solids), castors=castors, bar=bar, looks=merged(*looks))
    return kinds


KINDS = _kinds()
