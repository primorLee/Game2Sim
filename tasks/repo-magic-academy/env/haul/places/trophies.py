"""What the school is proud of, in its hall of fame: prizes of silver and brass, the skull of a dragon, a griffin of bronze and a cushion for a crown.

All of it is only seen, never felt. A body is a field (see haul.places.museum_goods): how far places are from its surface, below zero
inside. Metres everywhere.
"""

from __future__ import annotations

import math
from functools import cache

import numpy as np

from haul.fine import humps, lathe, net
from haul.forms import curve
from haul.joinery import cushion, edging
from haul.paint import Paint, paint
from haul.places.academy_art import BRONZE, _claw, _scales, in_tones, on_all_sides
from haul.places.crypt import roman
from haul.places.museum_art import aged, carved, grime, swell
from haul.places.museum_goods import Field, chain, egg, limb, soft, without
from haul.shapes import Mesh, Model, Part, Skin, block, cylinder, ellipsoid, join, moved, placed, tube, upright
from haul.stuff import real, scan

UP = math.pi / 2


def _metal(name: str, *codes: str) -> list[Paint]:
    """One metal, from where it is rubbed to what lies in its corners."""
    return [real(name, code, rough=rough, metal=1.0, wide=0.35) for code, rough in zip(codes, (0.26, 0.38, 0.58))]


METALS = _metal("Metal049A", "b4b2ab", "86837d", "48453f"), _metal("Metal048C", "ab8744", "7a5e2e", "3e2e18"), _metal("Metal007", "a07c42", "6d532d", "372917"), _metal("Metal035", "985f45", "66402e", "35241b")
BRASS, NAIL = real("Metal007", "8d6c3b", rough=0.42), real("Metal038", "2f2b27", rough=0.6)
EBONY, OAK, OAK_EDGE = real("dark_wood", "211a16", rough=0.38, coat=0.35, wide=0.5), real("dark_wood", "4a3322", rough=0.5, coat=0.15, wide=0.8), real("dark_wood", "35251a", rough=0.5, coat=0.2, wide=0.8)
BONES = [real("plastered_wall", code, rough=rough, wide=0.5) for code, rough in (("ab9a78", 0.60), ("8a7655", 0.72), ("5a4931", 0.85), ("2a2117", 0.95))]
HORN = [real("plastered_wall", code, rough=rough, wide=0.35) for code, rough in (("7a6a50", 0.45), ("453829", 0.50), ("1f1914", 0.55))]


# ---------------------------------------------------------------- prizes

# (radius, height) of each, as if it were 1 m high
FORMS = {
    "loving cup": [(0.0, 0.0), (0.200, 0.0), (0.205, 0.010), (0.200, 0.022), (0.170, 0.032), (0.150, 0.050), (0.110, 0.075), (0.060, 0.105), (0.040, 0.135), (0.036, 0.165), (0.052, 0.185), (0.060, 0.200), (0.052, 0.215), (0.036, 0.235), (0.040, 0.265), (0.075, 0.300), (0.130, 0.335), (0.185, 0.390), (0.222, 0.470), (0.236, 0.560), (0.240, 0.640), (0.250, 0.652), (0.254, 0.664), (0.248, 0.676), (0.239, 0.690), (0.243, 0.780), (0.262, 0.900), (0.282, 0.975), (0.292, 0.988), (0.290, 1.0), (0.280, 0.998), (0.252, 0.900), (0.230, 0.700), (0.207, 0.520), (0.150, 0.430), (0.0, 0.400)],
    "covered cup": [(0.0, 0.0), (0.165, 0.0), (0.170, 0.012), (0.160, 0.022), (0.120, 0.035), (0.085, 0.060), (0.045, 0.085), (0.030, 0.120), (0.044, 0.140), (0.050, 0.155), (0.044, 0.170), (0.028, 0.190), (0.026, 0.250), (0.045, 0.268), (0.050, 0.280), (0.045, 0.292), (0.060, 0.310), (0.115, 0.345), (0.150, 0.400), (0.165, 0.480), (0.168, 0.600), (0.175, 0.680), (0.182, 0.690), (0.180, 0.700), (0.190, 0.706), (0.191, 0.716), (0.180, 0.724), (0.162, 0.732), (0.140, 0.762), (0.100, 0.800), (0.055, 0.825), (0.030, 0.840), (0.022, 0.860), (0.034, 0.880), (0.040, 0.900), (0.034, 0.920), (0.016, 0.935), (0.012, 0.950), (0.021, 0.965), (0.018, 0.985), (0.0, 1.0)],
    "goblet": [(0.0, 0.0), (0.210, 0.0), (0.215, 0.012), (0.205, 0.024), (0.150, 0.040), (0.085, 0.065), (0.042, 0.105), (0.030, 0.160), (0.030, 0.230), (0.052, 0.255), (0.060, 0.275), (0.052, 0.295), (0.030, 0.320), (0.032, 0.380), (0.060, 0.415), (0.130, 0.450), (0.190, 0.520), (0.218, 0.620), (0.226, 0.760), (0.234, 0.900), (0.250, 0.990), (0.247, 1.0), (0.240, 0.995), (0.224, 0.900), (0.214, 0.760), (0.205, 0.620), (0.170, 0.530), (0.0, 0.470)],
    "bowl": [(0.0, 0.0), (0.420, 0.0), (0.430, 0.020), (0.410, 0.050), (0.300, 0.090), (0.200, 0.150), (0.165, 0.220), (0.190, 0.270), (0.300, 0.320), (0.500, 0.420), (0.660, 0.580), (0.740, 0.760), (0.770, 0.900), (0.830, 0.965), (0.830, 0.990), (0.815, 1.0), (0.780, 0.970), (0.730, 0.900), (0.700, 0.760), (0.610, 0.590), (0.450, 0.460), (0.0, 0.380)],
}
FLUTED = {"loving cup": (0.33, 0.56), "bowl": (0.34, 0.66)}  # where their bodies are beaten out into ribs


def _tarnished(mesh: Mesh, metal: int, seed: int) -> Model:
    """Bright where a cloth gets to, dull in patches, and dark where polish has dried in the corners."""
    spots = np.random.default_rng(seed).uniform(-1, 1, 3)
    return in_tones(mesh, lambda p: 0.85 * humps(p + spots, 0.075, seed) + 0.30 * humps(p + spots, 0.016, seed + 5, 2), (0.10, 0.78), METALS[metal])


def _plate_of(text: str, high: float, at, metal: Paint = BRASS) -> Model:
    """A small plate with words, on something that looks along y."""
    words = roman(text, high, (at[0], at[1] + 0.0023, at[2] - high / 2))
    half = 0.5 * float(np.ptp(words[0][:, 0])) + 0.9 * high
    screws = [ellipsoid((0.0022, 0.0012, 0.0022), (at[0] + s * (half - 0.0055), at[1] + 0.002, at[2]), 6, 10) for s in (1, -1)]
    return [Part(block((half, 0.0015, 1.05 * high), (at[0], at[1] + 0.0005, at[2])), metal), Part(words, NAIL), Part(join(*screws), NAIL)]


@cache
def cup(form: str, high: float, metal: int, seed: int = 0) -> tuple[Part, ...]:
    """A prize of silver or brass, so high in all. Most stand on a foot of black wood that tells who won them."""
    foot = 0.0 if form == "bowl" else max(0.13 * high, 0.028)
    size, line = high - foot, np.array(FORMS[form])
    v, f = lathe(line, 44)
    if form in FLUTED:
        low, top = FLUTED[form]
        a = np.arctan2(v[:, 1], v[:, 0])
        v[:, :2] *= (1 + 0.040 * (swell(v[:, 2], low, low + 0.06) * (1 - swell(v[:, 2], top - 0.05, top)) * (np.abs(np.cos(9 * a)) ** 0.7 - 0.5)))[:, None]
    parts = [moved((v * size, f), (0, 0, foot))]
    for s in (1, -1):
        if form == "loving cup":
            line = curve([(0.246, 0, 0.905), (0.330, 0, 0.990), (0.430, 0, 0.965), (0.458, 0, 0.850), (0.410, 0, 0.700), (0.310, 0, 0.580), (0.205, 0, 0.480)], 40)
            t = np.linspace(0, 1, 40)
            turn = np.linspace(0, 5.0, 22)
            curl = np.column_stack([0.430 + (0.050 - 0.008 * turn) * np.sin(turn), 0 * turn, 0.965 + (0.050 - 0.008 * turn) * (1 - np.cos(turn)) * 0.9])
            parts += [tube((line * (s, 1, 1)) * size + (0, 0, foot), size * np.interp(t, (0, 0.5, 1), (0.013, 0.021, 0.012)), 10), tube((curl * (s, 1, 1)) * size + (0, 0, foot), size * np.linspace(0.016, 0.007, 22), 8)]
        elif form == "bowl":
            a = np.linspace(0, math.tau, 33)
            parts.append(moved(tube(np.column_stack([0 * a, 0.150 * size * np.cos(a), 0.150 * size * np.sin(a)]), 0.017 * size, 8), (s * 0.800 * size, 0, 0.700 * size), 0, -s * 0.12))
            parts.append(ellipsoid((0.050 * size, 0.075 * size, 0.075 * size), (s * 0.765 * size, 0, 0.840 * size), 8, 12))
    model = _tarnished(join(*parts), metal, seed)
    if foot:
        r = {"loving cup": 0.225, "covered cup": 0.190, "goblet": 0.232}[form] * size
        wood = lathe([(0.0, 0.0), (r, 0.0), (1.02 * r, 0.002), (1.02 * r, 0.10 * foot), (0.96 * r, 0.18 * foot), (0.95 * r, 0.80 * foot), (0.99 * r, 0.88 * foot), (0.97 * r, 0.985 * foot), (0.94 * r, foot), (0.0, foot)], 48)
        band = lathe([(0.952 * r, 0.30 * foot), (0.966 * r, 0.31 * foot), (0.966 * r, 0.69 * foot), (0.952 * r, 0.70 * foot)], 48)
        model = [*model, Part(wood, EBONY), Part(band, METALS[0][1])]
    return tuple(model)


@cache
def salver(radius: float, metal: int, seed: int = 0) -> tuple[Part, ...]:
    """A great plate, chased with a star and a wreath around it. It stands on its edge at y = 0 and leans back."""
    r, a = np.meshgrid(np.r_[1.0, 0.995, 0.985, 0.965, 0.94, np.linspace(0.92, 0.66, 9), 0.63, 0.60, np.linspace(0.56, 0.0, 13)], np.linspace(0, math.tau, 144, endpoint=False), indexing="ij")
    high = np.interp(r, (0.0, 0.56, 0.60, 0.66, 0.93, 0.965, 1.0), (0.0, 0.0, 0.020, 0.075, 0.095, 0.115, 0.100))
    leaf = np.abs((a * 24 / math.tau + 0.35 * np.sign(np.sin(12 * a)) * (r - 0.80) * 8) % 1 - 0.5) * 2
    high += 0.016 * np.exp(-(((r - 0.80) / 0.085) ** 4)) * leaf**0.8
    ray = 0.24 + 0.22 * np.abs(np.abs((a * 8 / math.tau) % 1 - 0.5) * 2) ** 1.6
    high += 0.022 * (1 - swell(r - ray, -0.03, 0.015)) + 0.012 * np.exp(-(((r - 0.505) / 0.020) ** 2))
    p = np.stack([r * np.cos(a), r * np.sin(a), high], axis=2) * radius
    lean = -UP + 0.20
    model = _tarnished(moved(net(p, True), roll=lean), metal, seed)
    model += [Part(moved(net(np.stack([r[::-1] * np.cos(a), r[::-1] * np.sin(a), high[::-1] - 0.025], axis=2) * radius, True), roll=lean), METALS[metal][2])]
    return tuple(placed(model, (0, 0.045 + radius * math.sin(0.20), radius * math.cos(0.20))))


@cache
def shield(high: float, seed: int = 0) -> tuple[Part, ...]:
    """A board shaped like a shield with a boss of silver, and around it a small plate for every year. It leans back."""
    right = curve([(0.0, -0.50), (0.150, -0.390), (0.290, -0.200), (0.360, 0.080), (0.372, 0.330), (0.330, 0.430), (0.180, 0.420), (0.0, 0.480)], 30)
    path = np.vstack([right, right[-2:0:-1] * (-1, 1)]) * high
    boss = lathe([(0.0, 0.0), (0.150 * high, 0.0), (0.155 * high, 0.010 * high), (0.140 * high, 0.022 * high), (0.120 * high, 0.018 * high), (0.110 * high, 0.024 * high), (0.050 * high, 0.052 * high), (0.0, 0.060 * high)], 40)
    small = lathe([(0.0, 0.0), (0.038 * high, 0.0), (0.036 * high, 0.008 * high), (0.0, 0.012 * high)], 20)
    around = [(0.235 * high * math.sin(k), 0.265 * high * math.cos(k) + 0.045 * high) for k in np.arange(9) * math.tau / 9]
    silver = [moved(boss, (0, 0.012, 0.055 * high), roll=-UP), *(moved(small, (x, 0.012, z), roll=-UP) for x, z in around)]
    model = [Part(upright(path, 0.008), OAK), Part(moved(edging(path, [(0.0, 0.0), (0.001, 0.006), (0.006, 0.010), (0.013, 0.009), (0.016, 0.004), (0.017, 0.0)], closed=True), (0, 0.004, 0)), OAK_EDGE), *_tarnished(join(*silver), 0, seed)]
    return tuple(placed(model, (0, 0.030 + 0.5 * high * math.sin(0.16), 0.5 * high * math.cos(0.16)), 0, 0, 0.16))


PRIZES = "loving cup", "covered cup", "goblet", "loving cup", "salver", "bowl", "horse", "shield", "vase", "covered cup"


@cache
def prize(kind: str, high: float, metal: int, seed: int) -> tuple[tuple[Part, ...], float]:
    """One of them, about so high, and how wide it is. It stands on z = 0 with its middle at x = y = 0."""
    if kind == "salver":
        return tuple(placed(salver(0.46 * high, metal, seed), (0, -0.115, 0))), 0.96 * high
    if kind == "shield":
        return tuple(placed(shield(high, seed), (0, -0.115, 0))), 0.80 * high
    if kind == "bowl":
        return cup("bowl", 0.52 * high, metal, seed), 0.98 * high
    if kind == "horse":
        horse, foot = scan("horse_statue_01", (None, None, 0.62 * high), back=False), 0.22 * high
        stand = lathe([(0.0, 0.0), (0.30 * high, 0.0), (0.30 * high, 0.10 * foot), (0.27 * high, 0.25 * foot), (0.26 * high, 0.85 * foot), (0.275 * high, 0.93 * foot), (0.27 * high, foot), (0.0, foot)], 48)
        return (*placed(horse, (0, 0, foot), 0.5 - seed % 2), Part(stand, EBONY)), 0.68 * high
    if kind == "vase":
        return tuple(scan("brass_vase_02", (None, None, high), back=False)), 0.42 * high
    return cup(kind, high, metal, seed), {"loving cup": 0.90, "covered cup": 0.40, "goblet": 0.50}[kind] * high


# ---------------------------------------------------------------- the dragon


def _dragon_bones() -> tuple[Field, Field]:
    """Its skull and its lower jaw. They look along y, and only x > 0 is asked for."""
    snout = [
        *chain([(0, 0.20, 0.060), (0, 0.33, 0.042), (0, 0.46, 0.010), (0, 0.548, -0.020)], [0.088, 0.066, 0.050, 0.034]),
        *chain([(0.058, 0.24, 0.010), (0.052, 0.36, -0.008), (0.042, 0.47, -0.030), (0.020, 0.552, -0.044)], [0.044, 0.037, 0.030, 0.023]),
    ]
    whole = soft(0.040, egg((0.098, 0.125, 0.086), (0, 0.130, 0.070)), *snout)
    ridges = [
        *chain([(0.024, 0.430, 0.052), (0.052, 0.350, 0.088), (0.092, 0.270, 0.118), (0.124, 0.185, 0.122), (0.130, 0.105, 0.100)], [0.007, 0.013, 0.019, 0.021, 0.014]),  # above its eyes
        *chain([(0, 0.26, 0.150), (0, 0.38, 0.108), (0, 0.49, 0.058)], [0.012, 0.011, 0.006]),  # a keel along its nose
        *chain([(0.078, 0.330, 0.000), (0.110, 0.250, -0.022), (0.130, 0.150, -0.024), (0.122, 0.050, 0.000)], [0.014, 0.014, 0.015, 0.020]),  # the arch of its cheek
        limb((0.124, 0.205, -0.020), (0.122, 0.180, 0.100), 0.012, 0.014),  # the bar behind its eye
        limb((0.116, 0.055, -0.005), (0.110, 0.040, -0.072), 0.020, 0.017),  # where the jaw hangs
        egg((0.046, 0.040, 0.036), (0.092, 0.080, 0.118)),  # where a horn grows
        egg((0.022, 0.032, 0.018), (0.028, 0.530, 0.010)),
    ]
    whole = soft(0.016, whole, *ridges)
    for hole, near in (
        (egg((0.044, 0.044, 0.038), (0.118, 0.262, 0.050)), 0.007),  # an eye
        (egg((0.034, 0.040, 0.034), (0.124, 0.125, 0.040)), 0.009),  # behind it
        (egg((0.028, 0.040, 0.016), (0.080, 0.372, 0.028), yaw=0.15), 0.007),  # and before it
        (egg((0.011, 0.022, 0.0095), (0.036, 0.540, 0.012)), 0.004),
        (egg((0.050, 0.230, 0.040), (0, 0.330, -0.080)), 0.012),
    ):
        whole = without(whole, hole, near)
    jaw = soft(0.018, *chain([(0.110, 0.045, -0.088), (0.112, 0.120, -0.150), (0.096, 0.260, -0.184), (0.070, 0.400, -0.194), (0.040, 0.500, -0.190), (0.010, 0.546, -0.184)], [0.019, 0.026, 0.020, 0.017, 0.016, 0.016]), limb((0.110, 0.130, -0.140), (0.108, 0.112, -0.080), 0.018, 0.010))

    def old(field: Field, seed: int) -> Field:
        def far(points):
            p = points.copy()
            p[:, 0] = np.abs(p[:, 0])
            d = field(p)
            near = np.abs(d) < 0.02
            q = points[near]
            d[near] += 0.0016 * humps(q, 0.040, seed) + 0.0007 * humps(q * (1.0, 0.35, 1.0), 0.009, seed + 3, 2) + 0.0016 * np.exp(-((humps(q, 0.090, seed + 6, 2) / 0.05) ** 2))
            return d

        return far

    return old(whole, 3), old(jaw, 9)


@cache
def dragon_skull() -> tuple[Part, ...]:
    """The skull of a dragon, brown with age, that comes out of a wall at y = 0. The middle of its eyes is a little above z = 0."""
    head, jaw = _dragon_bones()
    model = []
    for k, (field, low, high) in enumerate(((head, (-0.16, -0.01, -0.105), (0.16, 0.60, 0.185)), (jaw, (-0.15, 0.01, -0.225), (0.15, 0.58, -0.060)))):
        model += aged(carved(field, low, high, 0.0095, 1, 0.46, wide=0.45), grime(field, 5 + k, 0.12, 0.022, 0.0), BONES, (0.10, 0.36, 0.70))
    upper = np.array([(0.29, 0.066, -0.024), (0.38, 0.058, -0.036), (0.47, 0.046, -0.050), (0.525, 0.030, -0.058), (0.553, 0.012, -0.060)])
    lower = np.array([(0.24, 0.099, -0.168), (0.38, 0.074, -0.180), (0.48, 0.047, -0.177), (0.530, 0.022, -0.171), (0.546, 0.008, -0.170)])
    teeth, horns = [], []
    for s in (1, -1):
        for line, up, places in (
            (upper, -1, ((0.300, 0.018), (0.334, 0.024), (0.367, 0.029), (0.401, 0.026), (0.434, 0.022), (0.468, 0.034), (0.504, 0.052), (0.532, 0.030), (0.549, 0.022))),
            (lower, 1, ((0.262, 0.015), (0.295, 0.019), (0.328, 0.022), (0.361, 0.024), (0.394, 0.022), (0.427, 0.026), (0.460, 0.023), (0.494, 0.042), (0.524, 0.026), (0.541, 0.018))),
        ):
            for y, long in places:
                x, z = (np.interp(y, line[:, 0], line[:, k]) for k in (1, 2))
                teeth.append(_claw((s * x, y, z), (0.10 * s, 0.06, up), long, 0.16 * long + 0.0034))
        for line, thick in (([(0.092, 0.078, 0.128), (0.165, 0.052, 0.225), (0.275, 0.064, 0.305), (0.390, 0.130, 0.330), (0.480, 0.235, 0.300), (0.530, 0.335, 0.225)], 0.040), ([(0.118, 0.092, 0.085), (0.190, 0.080, 0.112), (0.265, 0.108, 0.120), (0.325, 0.178, 0.095)], 0.021)):
            p, t = curve(line, 110) * (s, 1, 1), np.linspace(0, 1, 110)
            rings = 1 + 0.075 * (1 - t) * np.abs(np.sin(24 * t**0.85 * math.pi)) ** 0.5
            v, f = tube(p, thick * (1 - t**1.8) ** 0.75 * rings + 0.0007, 24)
            horns.append((v + 0.0012 * humps(v, 0.020, 4)[:, None], f))
    model += [*on_all_sides(join(*teeth), BONES[0]), *in_tones(join(*horns), lambda p: 0.7 * humps(p, 0.05, 2) + 5.0 * (np.abs(p[:, 0]) - 0.33), (-0.45, 0.45), HORN)]
    right = curve([(0.0, -0.470), (0.140, -0.360), (0.255, -0.180), (0.315, 0.080), (0.330, 0.290), (0.292, 0.380), (0.155, 0.345), (0.0, 0.362)], 40)
    path = np.vstack([right, right[-2:0:-1] * (-1, 1)])
    wood = [Part(moved(upright(path, 0.011), (0, 0.011, 0)), OAK), Part(moved(edging(path, [(0.012, 0.0), (0.013, 0.007), (0.019, 0.011), (0.027, 0.010), (0.034, 0.005), (0.036, 0.0)], closed=True), (0, 0.022, 0)), OAK_EDGE)]
    iron = [tube(curve([(s * 0.050, 0.020, -0.105), (s * 0.052, 0.080, -0.085), (s * 0.050, 0.110, -0.040), (s * 0.048, 0.110, 0.010)], 14), 0.0055, 10) for s in (1, -1)]
    return tuple([*model, *wood, Part(join(*iron), NAIL), *_plate_of("DRACO", 0.024, (0, 0.022, -0.335))])


# ---------------------------------------------------------------- the griffin


def _griffin_field() -> Field:
    """How it sits, without its wings and its tail. It looks along y; what is asked for is x > 0."""
    body = soft(
        0.060,
        *chain([(0, -0.20, 0.170), (0, -0.09, 0.300), (0, 0.01, 0.420), (0, 0.045, 0.530)], [0.145, 0.145, 0.142, 0.120]),
        egg((0.132, 0.118, 0.165), (0, 0.075, 0.430)),
        egg((0.088, 0.168, 0.145), (0.132, -0.150, 0.165), roll=0.25),
        egg((0.066, 0.092, 0.118), (0.106, 0.060, 0.400)),
        *chain([(0, 0.050, 0.540), (0, 0.068, 0.680), (0, 0.090, 0.800)], [0.120, 0.094, 0.082]),
    )
    leg = chain([(0.102, 0.085, 0.360), (0.102, 0.128, 0.205), (0.100, 0.150, 0.060)], [0.062, 0.041, 0.033])
    foot = chain([(0.165, -0.120, 0.050), (0.168, 0.030, 0.038), (0.168, 0.080, 0.034)], [0.044, 0.035, 0.037])
    toes = [egg((0.0155, 0.030, 0.020), (x, y, 0.021)) for x, y in ((0.146, 0.112), (0.168, 0.120), (0.190, 0.112))]
    talons = [limb for u in (-0.034, 0.0, 0.034) for limb in chain([(0.100, 0.155, 0.048), (0.100 + u, 0.205, 0.038), (0.100 + 1.35 * u, 0.243, 0.016)], [0.023, 0.018, 0.012])]
    head = soft(
        0.022,
        egg((0.073, 0.098, 0.074), (0, 0.118, 0.865)), egg((0.038, 0.050, 0.044), (0.042, 0.150, 0.838)),
        *chain([(0, 0.180, 0.870), (0, 0.232, 0.864), (0, 0.262, 0.838), (0, 0.262, 0.800)], [0.046, 0.034, 0.020, 0.005]),
        limb((0, 0.170, 0.822), (0, 0.232, 0.816), 0.026, 0.010),
        *chain([(0.018, 0.222, 0.900), (0.050, 0.184, 0.916), (0.074, 0.112, 0.908)], [0.007, 0.013, 0.008]),
        *chain([(0.040, 0.076, 0.918), (0.052, 0.056, 0.968), (0.060, 0.036, 1.022)], [0.021, 0.015, 0.003]),
    )
    head = without(without(head, egg((0.020, 0.022, 0.0155), (0.066, 0.174, 0.884)), 0.006), egg((0.080, 0.080, 0.0042), (0, 0.240, 0.835), roll=-0.10), 0.004)
    whole = soft(0.030, soft(0.020, body, *leg, *foot), head)
    whole = soft(0.008, whole, *toes, *talons)

    def far(points):
        p = points.copy()
        p[:, 0] = np.abs(p[:, 0])
        d = whole(p)
        near = np.abs(d) < 0.03
        q = p[near]
        plumes = swell(q[:, 2] + 0.55 * q[:, 1], 0.36, 0.50) * (1 - swell(q[:, 1], 0.150, 0.200) * (q[:, 2] > 0.78)) * (1 - swell(q[:, 2], 0.90, 0.95))
        down = np.column_stack([points[near][:, 0], 1.2 - q[:, 2], q[:, 1] + 0.02])
        d[near] -= 0.0075 * plumes * _scales(down, np.where(q[:, 2] > 0.72, 0.030, 0.046))
        d[near] += 0.0022 * humps(points[near], 0.060, 5) - 0.0016 * (1 - plumes) * humps(points[near] * (1, 1, 0.35), 0.014, 7, 2)
        d[near] += 0.006 * np.exp(-(((q[:, 1] + 0.150 + 0.9 * (q[:, 2] - 0.29)) / 0.018) ** 2)) * (q[:, 0] > 0.10) * (q[:, 2] > 0.14)  # where the thigh begins
        return d

    return far


def _plume(root, way, long: float, half: float, out, bow: float) -> list[Mesh]:
    """A feather of bronze: front and back, that meet at its edges. `out` is where it looks, and `bow` bends it to its left."""
    root, way, out = (np.asarray(p, dtype=float) for p in (root, way, out))
    way = way / np.linalg.norm(way)
    side = np.cross(way, out)
    t, u = np.linspace(0, 1, 11)[:, None], np.linspace(-1, 1, 7)
    wide = half * np.minimum(1, (t / 0.16 + 0.25) ** 0.6) * np.clip(1 - t**5, 0, 1) ** 0.5
    middle = root + (long * t)[..., None] * way + (bow * long * t**2)[..., None] * side
    comb = 0.0011 * np.cos(2 * math.pi * (long * t / 0.016 - 1.3 * np.abs(u)))
    lift = 0.20 * wide * (1 - u**2) + 0.0038 * np.exp(-((u / 0.13) ** 2)) + comb * (1 - np.abs(u) ** 4)
    front = middle + (wide * u)[..., None] * side + lift[..., None] * out
    back = middle + (wide * u)[..., None] * side - (0.006 * (1 - u**4) * np.ones_like(t))[..., None] * out
    return [net(front), net(back[:, ::-1])]


@cache
def griffin() -> tuple[Part, ...]:
    """A griffin of old bronze that sits upright with raised wings, on z = 0. It looks along y."""
    field = _griffin_field()
    body = carved(field, (-0.25, -0.36, -0.004), (0.25, 0.30, 1.05), 0.0135, 1, 0.46, wide=0.6)
    model = aged(body, grime(field, 7, 0.20, 0.030, 0.06), BRONZE, (-0.02, 0.24, 0.56))
    feathers, claws, eyes = [], [], []
    for s in (1, -1):
        along, up, out = np.array([0.883 * s, -0.469, 0.0]), np.array([0, 0, 1.0]), np.array([0.469 * s, 0.883, 0.0])
        shoulder, wrist = np.array([s * 0.095, -0.075, 0.545]), np.array([s * 0.205, -0.170, 0.715])
        for layer, (share, half) in enumerate(((1.0, 0.030), (0.66, 0.027), (0.38, 0.025))):
            lift, shift = 0.004 + 0.013 * layer, 0.5 * (layer % 2)
            for k in range(10):  # those of the hand, spread out
                turn = math.radians(np.interp(k + shift, (0, 9.5), (87, 14)))
                long = share * np.interp(k + shift, (0, 4, 9.5), (0.335, 0.365, 0.305))
                root = wrist + 0.012 * (k % 2) * up + (lift + 0.0016 * (k % 2)) * out - 0.010 * layer * along
                feathers += _plume(root, math.cos(turn) * along + math.sin(turn) * up, long, half, out, -0.07 * s)
            for k in range(7):  # those of the arm
                part = (k + 0.6 + shift) / 7.6
                turn = math.radians(np.interp(part, (0, 1), (8, -34)))
                feathers += _plume(wrist + (shoulder - wrist) * part + (lift + 0.0016 * (k % 2)) * out, math.cos(turn) * along + math.sin(turn) * up, share * np.interp(part, (0, 1), (0.285, 0.155)), 0.92 * half, out, -0.07 * s)
        arm = curve([shoulder + (0, 0.03, -0.05), shoulder + 0.03 * out, (shoulder + wrist) / 2 + 0.036 * out + 0.018 * up, wrist + 0.034 * out + 0.012 * up, wrist + 0.030 * out + 0.105 * up - 0.004 * along, wrist + 0.018 * out + 0.200 * up], 40)
        v, f = tube(arm, np.interp(np.linspace(0, 1, 40), (0, 0.3, 0.6, 1), (0.052, 0.040, 0.030, 0.006)), 22)
        feathers.append((v + 0.0035 * humps(v, 0.020, 6, 2)[:, None] * out, f))
        for u in (-0.034, 0.0, 0.034):
            claws.append(_claw((s * 0.100 + 1.35 * u, 0.246, 0.016), (2.0 * u, 1.0, -0.30), 0.034, 0.0075))
        claws += [_claw((s * x, y, 0.018), (0, 1, -0.4), 0.018, 0.0045) for x, y in ((0.146, 0.140), (0.168, 0.148), (0.190, 0.140))]
        eyes.append(ellipsoid((0.0155, 0.0155, 0.0145), (s * 0.0545, 0.172, 0.883), 12, 18))
    line = curve([(0.02, -0.280, 0.085), (0.120, -0.325, 0.046), (0.225, -0.262, 0.040), (0.255, -0.120, 0.040), (0.240, -0.010, 0.046)], 60)
    tail = tube(line, np.interp(np.linspace(0, 1, 60), (0, 0.4, 1), (0.034, 0.024, 0.015)), 18)
    t = np.linspace(0, 1, 30)
    v, f = tube(curve([(0.241, -0.015, 0.046), (0.236, 0.045, 0.050), (0.215, 0.105, 0.052), (0.180, 0.150, 0.048)], 30), 0.004 + 0.030 * np.sin(math.pi * t**0.75) ** 0.8 * (1 - 0.5 * t), 40)
    a = np.tile(np.arange(40) * math.tau / 40, 30)
    middle = np.repeat(curve([(0.241, -0.015, 0.046), (0.236, 0.045, 0.050), (0.215, 0.105, 0.052), (0.180, 0.150, 0.048)], 30), 40, axis=0)
    v[:1200] = middle + (v[:1200] - middle) * (1 + 0.13 * np.cos(9 * a + 7 * np.repeat(t, 40)))[:, None]
    dirt = lambda p: 0.55 * humps(p, 0.09, 3) + 0.45 * humps(p, 0.024, 8, 2) + 1.5 * (0.13 - np.hypot(p[:, 0], 0.6 * (p[:, 2] - 0.60)))
    model += in_tones(join(*feathers), dirt, (-0.42, 0.26, 0.86), BRONZE)
    model += [*in_tones(join(tail, (v, f)), lambda p: humps(p, 0.05, 2), (-0.1, 0.6), BRONZE[:3]), *on_all_sides(join(*claws), BRONZE[0]), *on_all_sides(join(*eyes), BRONZE[2])]
    return tuple(model)


# ---------------------------------------------------------------- a column with a cushion


@cache
def marble_shaft(low: float, high: float) -> Mesh:
    """A column with twenty flutes between two heights, a little thinner at its top, with rounds and hollows at both ends."""
    foot = [(0.0, low), (0.128, low), (0.134, low + 0.006), (0.136, low + 0.016), (0.130, low + 0.026), (0.116, low + 0.031), (0.110, low + 0.040), (0.113, low + 0.048), (0.120, low + 0.053), (0.120, low + 0.063), (0.108, low + 0.070), (0.098, low + 0.082)]
    head = [(0.088, high - 0.078), (0.095, high - 0.070), (0.099, high - 0.062), (0.095, high - 0.054), (0.090, high - 0.048), (0.094, high - 0.036), (0.112, high - 0.020), (0.130, high - 0.008), (0.134, high), (0.0, high)]
    shaft = [(np.interp(t, (0, 0.35, 1), (0.096, 0.095, 0.086)), low + 0.090 + t * (high - low - 0.176)) for t in np.linspace(0, 1, 26)]
    v, f = lathe([*foot, *shaft, *head], 160)
    a = np.arctan2(v[:, 1], v[:, 0])
    deep = np.clip(np.minimum(v[:, 2] - low - 0.105, high - 0.100 - v[:, 2]) / 0.030, 0, 1) ** 0.5
    v[:, :2] *= (1 - 0.085 * deep * np.sqrt(np.clip(1 - ((a * 20 / math.tau) % 1 * 2.35 - 1.175) ** 2, 0, 1)))[:, None]
    return v, f


@cache
def velvet_cushion(half: float, thick: float, colour: Paint, cord: Paint) -> tuple[Part, ...]:
    """A cushion that lies on z = 0 and is flat where something stands on it, with a cord around it and a tassel at each corner."""
    v, f = cushion(half, half, 0.60 * thick, sides=96)
    r = np.hypot(v[:, 0], v[:, 1])
    v = v + np.column_stack([0 * r, 0 * r, 0.42 * thick + 0.0022 * humps(v, 0.050, 3) * swell(r, 0.085, 0.12)])
    v[:, 2] = np.clip(v[:, 2], 0.001, thick)
    a = np.linspace(0, math.tau, 121)
    corner = lambda c: np.sign(c) * np.abs(c) ** 0.28 * (half + 0.001)
    seam = np.column_stack([corner(np.cos(a)), corner(np.sin(a)), np.full(121, 0.42 * thick)])
    twist = np.column_stack([0 * a, 0 * a, 0.0011 * np.sin(170 * a)])
    strings = [tube(seam + twist, 0.0032, 8), tube(seam - twist, 0.0030, 8)]
    rng = np.random.default_rng(6)
    for x in (1, -1):
        for y in (1, -1):
            at = np.array([x * 0.965 * half, y * 0.965 * half, 0.42 * thick])
            out = np.array([x, y, 0]) * 0.7071
            end = at + 0.016 * out + (0, 0, -0.012)
            strings += [tube(curve([at, at + 0.012 * out, end], 8), 0.0026, 8), ellipsoid((0.0062, 0.0062, 0.0070), end, 10, 14), moved(cylinder(0.0052, 0.0022, sides=16), end - (0, 0, 0.0085))]
            for k in range(26):
                turn, wide = k * 2.4, 0.0050 * math.sqrt((k + 0.5) / 26)
                top = end + (wide * math.cos(turn), wide * math.sin(turn), -0.009)
                strings.append(tube([top, top + (0.25 * wide * math.cos(turn), 0.25 * wide * math.sin(turn), -0.014), top + (0.8 * wide * math.cos(turn), 0.8 * wide * math.sin(turn), -0.030 - rng.uniform(0, 0.004))], 0.0007, 4))
    return (Part((v, f), colour), Part(join(*strings), cord))
