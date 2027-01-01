"""What big things stand on that nobody can lift: a low frame on four castors, as movers use it. Behind
it is a bar like that of the cart (see haul.cart), and a hand holds, pushes, pulls and turns it the
same way.

The frame is seen from the floor below its middle, with x to the front.
"""

from __future__ import annotations

import math

import numpy as np

from haul.cart import BAR, CHEEK_IN, CHEEK_OUT, FRAME, HUB, RUBBER, TYRE, YELLOW, ZINC, _flare, cradle
from haul.hardware import castor, pipe, put, screw
from haul.shapes import Box, Mesh, Model, Part, block, cylinder, ellipsoid, join, moved, placed, rounded_block, tube
from haul.stuff import real
from haul.things import full

CASTOR = 0.045
DECK = 0.125  # height of its upper side
GAP = 0.185  # from what stands on the frame back to the bar. The hand in there reaches 13 cm ahead of it
BEECH = real("oak_veneer_01", "7d6145", rough=0.75, wide=0.9)


def trolley(length: float, width: float, gap: float = GAP) -> tuple[Model, tuple[Box | Mesh, ...], tuple, tuple[float, float, float]]:
    """A frame for something so long and wide: its model, what of it is solid, its castors and its
    bar, as a Kind wants them. Whatever stands on it has its foot at z = DECK."""
    x, y, bar = length / 2, width / 2, (-length / 2 - gap, 0.0, float(BAR[2]))
    post, half = bar[0] + 0.13, (DECK - 0.09) / 2
    middle = (CHEEK_IN + CHEEK_OUT) / 2
    tongue = Box(((-x + 0.05 - post + 0.012) / 2, 0.115, half), ((-x + 0.05 + post - 0.012) / 2, 0, DECK - half))
    solids: list[Box | Mesh] = [
        Box((x, y, half), (0, 0, DECK - half)),
        tongue,
        moved(cylinder(0.012, CHEEK_IN, sides=12), bar, 0, 0, math.pi / 2),
    ]
    cheeks, posts = [], []
    for side in (1, -1):
        flare = _flare(side)
        flare = flare[0] + (bar[0] - BAR[0], 0, 0), flare[1]
        plate = Box((0.115, 0.004, 0.049), (bar[0], side * middle, bar[2] + 0.019))
        upright = Box((0.010, 0.010, (0.72 - DECK) / 2 + 0.01), (post, side * 0.10, (0.72 + DECK) / 2))
        link = Box((0.010, 0.055, 0.010), (post - 0.015, side * 0.075, 0.745))
        solids += [plate, flare, upright, link]
        cheeks += [block(plate.half, plate.center), flare]
        posts.append(tube([(post, side * 0.10, DECK - 0.01), (post, side * 0.10, 0.64), (post - 0.015, side * 0.10, 0.73), (post - 0.015, side * 0.05, 0.75)], 0.011))
    spots = [(sx * max(x - 0.07, 0.05), sy * max(y - 0.06, 0.05), CASTOR) for sx in (1, -1) for sy in (1, -1)]
    beams = [rounded_block((x, 0.035, half), 0.008, (0, sy * (y - 0.035), DECK - half)) for sy in (1, -1)]
    beams += [rounded_block((0.035, y, half), 0.008, (sx * (x - 0.035), 0, DECK - half)) for sx in (1, 0, -1)]
    wheels = [ellipsoid((CASTOR, 0.017, CASTOR), at, 10, 18) for at in spots]
    grip = moved(cylinder(0.012, CHEEK_IN + 0.004, sides=20), bar, 0, 0, math.pi / 2)
    model = [
        Part(join(*beams, rounded_block(tongue.half, 0.008, tongue.center), *posts), FRAME),
        Part(join(*wheels, grip), RUBBER),
        Part(join(*cheeks), YELLOW),
    ]
    return model, tuple(solids), tuple((CASTOR, at) for at in spots), bar


def dolly(length: float, width: float, gap: float = GAP) -> Model:
    """The same frame as cameras see it: rails of beech with rubber on them, bolted together, on castors, and a bent tube
    that carries the bar."""
    x, y, bar = length / 2, width / 2, (-length / 2 - gap, 0.0, float(BAR[2]))
    post, low, high = bar[0] + 0.13, 0.090, DECK - 0.003
    half = (high - low) / 2
    rails = [block((x, 0.035, half), (0, s * (y - 0.035), low + half)) for s in (1, -1)]
    rails += [block((0.035, y - 0.0708, half), (at, 0, low + half)) for at in (x - 0.035, 0, 0.035 - x)]
    pads = [rounded_block((x - 0.02, 0.022, 0.0015), 0.0014, (0, s * (y - 0.035), DECK - 0.0015)) for s in (1, -1)]
    bolts = [put(screw(0.0070, 0.0035), (at, s * y, low + half), (0, s, 0)) for at in (x - 0.035, 0, 0.035 - x) for s in (1, -1)]
    bolts += [put(screw(0.0065, 0.0030), (0.030 - x, at, DECK), (0, 0, 1)) for at in (-0.085, 0, 0.085)]
    back = (post - 0.012, 0.050 - x)  # a steel plate that reaches out to the tube, with edges bent down
    steel = [block(((back[1] - back[0]) / 2, 0.114, 0.0015), (sum(back) / 2, 0, DECK - 0.0015))]
    steel += [block(((-x - back[0]) / 2 - 0.0005, 0.0015, 0.0155), ((back[0] - x) / 2, s * 0.1125, DECK - 0.0170)) for s in (1, -1)]
    leg = [(post, 0.10, DECK - 0.002), (post, 0.10, 0.60), (post - 0.015, 0.10, 0.7475)]
    steel.append(pipe([*leg, *(np.array(leg[::-1]) * (1, -1, 1))], 0.0105, (0.3, 0.035, 0.035, 0.3), 16, 6))
    steel += [moved(full([(0.021, 0.0), (0.021, 0.0025), (0.0135, 0.0045), (0.0125, 0.010)], False, 24), (post, s * 0.10, DECK)) for s in (1, -1)]
    model = [Part(join(*rails), BEECH), Part(join(*pads), RUBBER), Part(join(*bolts), ZINC), Part(join(*steel), FRAME), *cradle(bar)]
    for i, (sx, sy, turn) in enumerate(((1, 1, 0.12), (1, -1, -0.25), (-1, 1, 0.31), (-1, -1, 0.05))):
        at = np.array([sx * max(x - 0.07, 0.05), sy * max(y - 0.06, 0.05), 0.0])
        model += placed(castor(0.033, low, TYRE, HUB, ZINC), at - 0.025 * np.array([math.cos(turn), math.sin(turn), 0.0]), turn)
    return model


def rear_end(bar) -> float:
    """How far back a thing with such a bar reaches, seen from its middle."""
    return float(np.asarray(bar)[0]) - 0.115
