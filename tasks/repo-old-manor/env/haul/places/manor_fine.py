"""How the goods of the manor look from close by. The sums go by the plain ones in haul.places.manor_goods; what is here
fills the same space, and only cameras see it.

All of them show their face along +y. The big ones are pushed to +x, where a harp has its pillar.
"""

from __future__ import annotations

import math

import numpy as np

from haul.cabinets import cut_out
from haul.fine import net
from haul.forms import blades, curve
from haul.hardware import bent, finer, folded, put, screw, sheet, swept
from haul.joinery import FIELDED, LEAFY, RAISED, box_of, cased, curtain, edging, even, foliage, framed, loft, moulding, tiled
from haul.paint import paint
from haul.parlour import flame, sawn
from haul.places.manor_rooms import ACROSS, BLACK, BRASS, BURGUNDY, GILT, IRON, IVORY, MAHOGANY, MAHOGANY_LIT, MIRROR, Making, _notes
from haul.places.mine_rooms import writing
from haul.shapes import Mesh, Model, Part, Skin, _round_rectangle, block, cylinder, ellipsoid, join, merged, moved, prism, ring, rounded_block, scaled, tube, upright
from haul.small_goods import BRAID, CLEAR, GARNET, JEWEL, PEARL, SATIN, _filled, aged, bow, cabochon, cast, circle, facets, laid, lumps, many, parted, polar, rope, scanned, skin, spun, strands, within
from haul.stuff import real, scan
from haul.things import full, smooth
from haul.wheels import BEECH, DECK, dolly

CASE = real("rosewood_veneer1", "45271a", rough=0.38, wide=1.1, coat=0.25)  # polished again and again, long ago
SPRUCE = real("teak_veneer", "9a774c", rough=0.7, wide=0.8)
INLAY = real("white_maple_veneer", "a88c60", rough=0.35, coat=0.5)
YELLOWED = real("Plastic010", "c9b88f", rough=0.32, coat=0.2)
EBONY = real("flamed_black_veneer", "1b1816", rough=0.35, wide=0.3)
WEBBING, GUARD = real("rough_linen", "74482c", rough=0.95, wide=0.12), real("Plastic012A", "1f1f21", rough=0.6)
VARNISHED, FLAMED = real("teak_veneer", "834821", rough=0.25, wide=0.22, coat=0.8), real("flamed_black_veneer", "6d3c1d", rough=0.25, wide=0.16, coat=0.8)
STEEL = real("Metal009", "8b8d8f", rough=0.38)
GUT, WOUND = paint("cbb78f", rough=0.35, coat=0.3), real("Metal035", "8a5b3a", rough=0.4)
GOLDEN = real("Metal048C", "96702f", rough=0.38)  # leaf of gold on bronze
GOLDS = [GOLDEN, real("Metal048C", "876125", rough=0.44), real("Metal048C", "a07a38", rough=0.34)]
COFFIN = real("rosewood_veneer1", "452a1f", rough=0.46, wide=1.1, coat=0.15)
ENGRAVED = paint("17110c", rough=0.8)
WITHERED, DRY_GREEN = [real("velour_velvet", c, rough=0.8, wide=0.2) for c in ("571519", "701f25")], [real("Leather026", c, rough=0.7, wide=0.12) for c in ("39422a", "4c4a2b")]  # roses that have dried
NERO = real("Marble006", "1f1d1c", rough=0.14, wide=0.8)
WINE_GLAZE = paint("561420", rough=0.10, coat=0.8)
OLD_BONE = [real("plastered_wall", c, rough=0.62, wide=0.2) for c in ("9a8358", "705935", "38291a")]
TOOTH, CANDLE_WAX = real("Plastic010", "b5a27a", rough=0.35), real("Plastic010", "d3c29a", rough=0.42)
RAVEN = [real("flamed_black_veneer", c, rough=r, wide=0.05) for c, r in (("131419", 0.55), ("181b26", 0.47), ("1b1821", 0.51))]
HORN_BLACK, EYE = real("Plastic010", "18181a", rough=0.30, coat=0.2), paint("120a06", rough=0.02, coat=1.0)
BARK = real("bark_brown_02", "5b4a39", rough=0.95, wide=0.10)
AMETHYST, SCENT, CUT_GLASS = paint("8a55bd", rough=0.02, clear=0.78), paint("b98d42", rough=0.02, clear=0.72), paint("d8c6ea", rough=0.02, clear=0.92)
POLISHED, TARNISHED = real("Metal049A", "bab6ab", rough=0.22), real("Metal049A", "4b473f", rough=0.5)  # silver
OLD_BRASS, ORMOLU, ANTIQUE = real("Metal007", "9a7540", rough=0.28), real("Metal048C", "b58d48", rough=0.27, wide=0.2), real("Metal035", "5b4028", rough=0.42)
TUSK, TUSK_DARK = real("white_maple_veneer", "a8946c", rough=0.28, wide=0.12, coat=0.4), paint("5e4424", rough=0.6)  # ivory has a grain
PETROL = real("Leather026", "21373c", rough=0.42, wide=0.10, coat=0.15)
VERDE, ROSSO, BELGIAN = real("Marble016", "1b3028", rough=0.12, wide=0.25, coat=0.4), real("Marble021", "521b1d", rough=0.15, wide=0.10, coat=0.4), real("Marble016", "1a1817", rough=0.12, wide=0.35, coat=0.4)
GROUND = paint("87938f", rough=0.35, clear=0.25)
BRANDY, CRYSTAL, VEIL = paint("e8962c", rough=0.01, clear=0.52), paint("e4dcf4", rough=0.01, clear=0.95), paint("d9d2ea", rough=0.3)
WALNUT = real("american_walnut_veneer", "4a2d1c", rough=0.3, wide=0.35, coat=0.5)
PETALS = [real("velour_velvet", c, rough=0.6, wide=0.15, glow=0.12) for c in ("a3182b", "8d1224", "690b18")]  # in place of the light that glass should let in
ROSE_GREEN, BAIZE, THORN = real("Leather026", "3f6636", rough=0.55, wide=0.10, glow=0.28), real("velour_velvet", "2b4636", rough=0.8, wide=0.15, glow=0.20), paint("5a3a26", rough=0.6)
ENAMEL, BLUED = paint("cfc8b6", rough=0.12, coat=0.8), paint("1d2740", rough=0.22, metal=1.0)


class Whole(Making):
    """Collects parts, but does not cut them at the height where walls are cut."""

    def add(self, colour, *meshes: Mesh, cap: bool = True) -> None:
        self.low += [Part(mesh, colour) for mesh in meshes]

    @property
    def parts(self) -> Model:
        return merged(self.low)


def _strapped(m: Whole, line, at: float, buckle: tuple[float, float] | None = None, wide=0.022) -> None:
    """Webbing with two woven lines over places (y, z), at x = `at`, its hooks under the rails, and the ratchet that
    keeps it tight."""
    ends = [(p, 1 if p[0] > 0 else -1) for p in (line[0], line[-1]) if p[1] < 0.1]
    m.add(IRON, *(folded(bent([(p[0] + s * 0.0016, p[1] + 0.045), (p[0] + s * 0.0016, 0.0880), (p[0] - s * 0.022, 0.0880)], 0.004), at - wide, at + wide, 0.0024) for p, s in ends))
    line = bent(line, 0.008, 5)
    m.add(WEBBING, folded(line, at - wide, at + wide, 0.0022))
    m.add(EBONY, *(folded(line, at + s * 0.72 * wide - 0.0012, at + s * 0.72 * wide + 0.0012, 0.0030) for s in (1, -1)))
    if buckle:
        y, z = buckle
        cheeks = [block((0.0016, 0.013, 0.052), (at + s * (wide + 0.004), y - 0.012, z)) for s in (1, -1)]
        bars = [moved(cylinder(r, wide + 0.006, sides=16), (at, y - 0.014, z + dz), lean=ACROSS) for r, dz in ((0.0085, 0.0), (0.0050, 0.044), (0.0050, -0.044))]
        grip = rounded_block((wide + 0.004, 0.0028, 0.026), 0.0025, (at, y - 0.028, z + 0.030))
        teeth = [moved(cylinder(0.0125, 0.0010, sides=12), (at + s * (wide + 0.001), y - 0.014, z), lean=ACROSS) for s in (1, -1)]
        m.add(STEEL, *cheeks, *bars, grip, *teeth)


def _belt(m: Whole, x, y0, y1, z, wide=0.021, corner=0.008) -> None:
    """The same webbing around something upright."""
    around = lambda out, up: [(*p, z + up) for p in _round_rectangle(x + out, (y1 - y0) / 2 + out, corner + out, 5) + (0, (y0 + y1) / 2)]
    m.add(WEBBING, loft([around(*row) for row in ((0.0, -wide), (0.0022, -wide), (0.0022, wide), (0.0, wide))]))
    m.add(EBONY, *(loft([around(0.0028, s * 0.72 * wide - 0.0012), around(0.0028, s * 0.72 * wide + 0.0012)]) for s in (1, -1)))


def _leaf(long, wide, deep=0.006, curl=0.35) -> Mesh:
    """A carved leaf that grows upwards from the origin and looks along y. Its tip comes forward."""
    t = np.linspace(0, 1, 8)
    v, f = edging(np.column_stack([0 * t, long * t]), LEAFY, wide * np.sin(math.pi * (0.16 + 0.80 * t)) ** 0.8, deep * (1.1 - 0.5 * t))
    return v + np.outer(curl * long * np.clip(v[:, 2] / long, 0, 1) ** 3, (0, 1, 0)), f


def _wreath(radius, z, count, long, wide, deep=0.006, curl=0.35, off=0.0) -> Mesh:
    """Such leaves around a pillar."""
    return join(*(moved(moved(_leaf(long, wide, deep, curl), (0, radius, z)), yaw=(i + off) * math.tau / count) for i in range(count)))


# ---------------------------------------------------------------- the piano


def piano() -> Model:
    """An upright one from about 1890, with candle arms, pleated silk behind carved panels, and an open back."""
    m, z, x = Whole(), DECK, 0.52
    m.low += dolly(1.10, 0.60)
    inner = x - 0.054  # where the keys end
    for s in (1, -1):  # the sides, with an arm beside the keys, a leg and its foot
        m.box(CASE, *sorted((s * x, s * (x - 0.030))), -0.264, 0.020, z + 0.050, z + 1.058)
        arm = [(0.010, z + 0.552), (0.280, z + 0.552), (0.285, z + 0.558), (0.285, z + 0.676), (0.281, z + 0.692), (0.270, z + 0.702), (0.254, z + 0.706), (0.100, z + 0.706), (0.070, z + 0.712), (0.010, z + 0.716)]
        m.add(CASE, moulding(arm, *sorted((s * x, s * inner))))
        leg = [(0.031, 0.050), (0.036, 0.056), (0.036, 0.074), (0.024, 0.086), (0.021, 0.098), (0.030, 0.118), (0.034, 0.150), (0.035, 0.195), (0.030, 0.255), (0.024, 0.330), (0.022, 0.395), (0.028, 0.418), (0.028, 0.428), (0.021, 0.438), (0.026, 0.452), (0.035, 0.485), (0.036, 0.512), (0.030, 0.524), (0.034, 0.532), (0.034, 0.553)]
        m.lathe(CASE, leg, s * (x - 0.050), 0.235, z, 36, False)
        m.add(CASE, moved(_wreath(0.026, 0.330, 8, 0.090, 0.0085, 0.004, 0.10), (s * (x - 0.050), 0.235, z)))
        m.add(CASE, cased(s * (x - 0.050) - 0.036, s * (x - 0.050) + 0.036, -0.012, 0.285, [(0.0, z), (0.0, z + 0.034), (-0.003, z + 0.042), (-0.010, z + 0.048), (-0.012, z + 0.052)], True))
    # The bottom, the lid with its hinge, and the board that carries the keys
    m.add(CASE, cased(-x - 0.008, x + 0.008, -0.272, 0.030, [(0.0, z + 0.001), (0.0, z + 0.034), (-0.004, z + 0.044), (-0.012, z + 0.050), (-0.014, z + 0.054)], True))
    m.add(CASE, cased(-x - 0.012, x + 0.012, -0.279, 0.043, [(-0.012, z + 1.056), (-0.006, z + 1.060), (-0.003, z + 1.068), (0.0, z + 1.071), (0.0, z + 1.079), (-0.003, z + 1.084), (-0.009, z + 1.0862)], True))
    m.add(BLACK, block((x + 0.006, 0.0006, 0.0004), (0, -0.040, z + 1.0863)))
    m.add(BRASS, tube([(-x + 0.01, -0.040, z + 1.0858), (x - 0.01, -0.040, z + 1.0858)], 0.0020, 8))
    m.box(CASE, -x + 0.028, x - 0.028, 0.010, 0.272, z + 0.552, z + 0.627)
    m.add(CASE, moulding([(0.262, z + 0.548), (0.281, z + 0.548), (0.286, z + 0.554), (0.286, z + 0.626), (0.282, z + 0.637), (0.273, z + 0.641), (0.262, z + 0.641)], -inner, inner))
    m.box(BURGUNDY, -inner, inner, 0.131, 0.139, z + 0.627, z + 0.6535)
    # 40 keys. Some are yellower than others, and two have sunk
    rng, step = np.random.default_rng(1890), 2 * inner / 40
    for k in range(40):
        a, down = inner - step * (k + 1), 0.0045 if k in (9, 27) else rng.uniform(0, 0.0006)  # the low notes are on the left of who plays
        m.add(YELLOWED if rng.random() < 0.4 else IVORY, rounded_block(((step - 0.0009) / 2, 0.0655, 0.0095), 0.0014, (a + step / 2, 0.2050, z + 0.6410 - down), 2))
        if k % 7 in (0, 1, 3, 4, 5) and k < 39:
            m.add(EBONY, loft([[(a + sx * w, b, z + up - 0.6 * down) for sx, b in ((-1, 0.139), (1, 0.139), (1, 0.139 + e), (-1, 0.139 + e))] for w, e, up in ((0.0060, 0.083, 0.646), (0.0056, 0.081, 0.660), (0.0046, 0.076, 0.6635))]))
    m.add(CASE, moved(rounded_block((inner, 0.0050, 0.050), 0.003), (0, 0.098, z + 0.690), roll=0.22))  # what closes over them
    m.add(GILT, moved(moved(foliage(0.170, 0.026, 0.0008), (0, 0.0050, -0.022)), (0, 0.098, z + 0.698), roll=0.22))
    # The upper front: silk behind carving on both sides, and inlaid wood in the middle
    for a, b, low, high in ((-0.490, 0.490, 0.735, 0.762), (-0.490, 0.490, 1.018, 1.058), (-0.490, -0.470, 0.762, 1.018), (0.470, 0.490, 0.762, 1.018), (-0.200, -0.170, 0.762, 1.018), (0.170, 0.200, 0.762, 1.018)):
        m.box(CASE, a, b, 0.006, 0.026, z + low, z + high)
    m.box(CASE, -0.480, 0.480, 0.0, 0.010, z + 0.700, z + 1.058)
    for s in (1, -1):
        a, b = sorted((s * 0.200, s * 0.470))
        m.add(CASE, framed([(0.0, 0.010), (0.003, 0.013), (0.009, 0.013), (0.013, 0.007), (0.016, 0.004), (0.016, -0.012)], a, b, z + 0.762, z + 1.018, 0.014))
        m.add(BURGUNDY, curtain(a + 0.012, b - 0.012, 0.0130, z + 0.772, z + 1.008, 21, 0.0022))
        m.add(MAHOGANY_LIT, moved(foliage(0.215, 0.118, 0.007), (s * 0.335, 0.0200, z + 0.832)))
    m.add(CASE, framed(RAISED, -0.170, 0.170, z + 0.762, z + 1.018, 0.012))
    m.add(INLAY, moved(foliage(0.150, 0.070, 0.0008), (0, 0.0240, z + 0.855)))
    # The lower front, with two pedals
    for a, b in ((-0.490, -0.462), (0.462, 0.490)):
        m.box(CASE, a, b, 0.004, 0.022, z + 0.052, z + 0.553)
    m.box(CASE, -0.480, 0.480, 0.0, 0.010, z + 0.052, z + 0.553)
    for low, high in ((0.052, 0.110), (0.525, 0.553)):
        m.box(CASE, -0.462, 0.462, 0.004, 0.022, z + low, z + high)
    m.add(MAHOGANY, *(framed(FIELDED, *sorted((s * 0.004, s * 0.462)), z + 0.110, z + 0.525, 0.010) for s in (1, -1)))
    for s in (1, -1):
        m.box(BLACK, s * 0.055 - 0.014, s * 0.055 + 0.014, 0.0205, 0.0225, z + 0.062, z + 0.100)
        m.add(BRASS, tube([(s * 0.055, 0.010, z + 0.084), (s * 0.055, 0.060, z + 0.082), (s * 0.055, 0.082, z + 0.076)], [0.0065, 0.0065, 0.0060], 12), rounded_block((0.0165, 0.026, 0.0042), 0.004, (s * 0.055, 0.100, z + 0.074)))
    # Candle arms, and the notes that were played last
    for s in (1, -1):
        m.add(BRASS, moved(full([(0.024, 0.0), (0.024, 0.002), (0.019, 0.005), (0.012, 0.006), (0.009, 0.010)], False, 28), (s * 0.485, 0.024, z + 0.800), roll=-ACROSS))
        m.add(BRASS, tube(curve([(s * 0.485, 0.030, z + 0.800), (s * 0.480, 0.055, z + 0.785), (s * 0.462, 0.078, z + 0.776), (s * 0.440, 0.096, z + 0.782), (s * 0.420, 0.110, z + 0.803)], 16), 0.0042, 10), tube(curve([(s * 0.462, 0.078, z + 0.776), (s * 0.470, 0.090, z + 0.792), (s * 0.458, 0.098, z + 0.800), (s * 0.450, 0.092, z + 0.792)], 10), [*np.linspace(0.0032, 0.0018, 10)], 8))
        m.lathe(BRASS, [(0.004, 0.0), (0.008, 0.002), (0.022, 0.006), (0.024, 0.009), (0.012, 0.010), (0.0115, 0.022), (0.0125, 0.024), (0.0100, 0.024)], s * 0.420, 0.110, z + 0.798, 24, False)
        m.candle(s * 0.420, 0.110, z + 0.812, 0.098, 0.0095, False)
        _notes(m, 0.150, 0.196, 8 + s, (s * 0.076, 0.060, z + 0.876), 0.05 * s, 0.17)
    m.add(CASE, moulding([(0.022, z + 0.764), (0.076, z + 0.764), (0.076, z + 0.784), (0.071, z + 0.784), (0.071, z + 0.772), (0.022, z + 0.774)], -0.190, 0.190))
    # The back: posts, and the board that sounds between them, with its ribs
    m.box(SPRUCE, -0.490, 0.490, -0.225, -0.216, z + 0.054, z + 1.056)
    for start in np.arange(-0.10, 1.0, 0.145):  # they slant, and end at the frame
        t = np.clip(np.array([(0.10 - start) / 0.42, (0.99 - start) / 0.42]), 0, 1)
        (a, b), (low, high) = -0.49 + 0.98 * t, start + 0.42 * t
        if b - a > 0.08:
            m.add(SPRUCE, moved(block((math.hypot(b - a, high - low) / 2, 0.007, 0.010)), ((a + b) / 2, -0.231, z + (low + high) / 2), lean=-math.atan2(high - low, b - a)))
    for at in np.linspace(-0.448, 0.448, 5):
        m.box(BEECH, at - 0.034, at + 0.034, -0.268, -0.222, z + 0.130, z + 0.975)
    for low, high in ((0.054, 0.130), (0.975, 1.056)):
        m.box(BEECH, -0.490, 0.490, -0.268, -0.222, z + low, z + high)
    over = [(-0.3025, 0.090), (-0.3025, 0.128), (-0.2835, z + 1.0905), (0.0480, z + 1.0905), (0.2895, z + 0.6400), (0.3025, 0.128), (0.3025, 0.090)]
    for s in (1, -1):
        for y, top, long in ((0.0455, 1.0878, -0.040), (-0.2807, 1.0878, 0.040), (0.2873, 0.6380, -0.034)):  # plastic under its bends
            m.add(GUARD, folded(bent([(y, z + top - 0.040), (y, z + top), (y + long, z + top)], 0.004), s * 0.270 - 0.034, s * 0.270 + 0.034, 0.0022))
        _strapped(m, over, s * 0.270, (-0.2925, z + 0.560))
    return m.parts


# ---------------------------------------------------------------- the harp


def _plinth(x, y, corner, line, at) -> Mesh:
    """Something with round corners and a moulding around it: how far out it reaches from x and y, and at what height."""
    return moved(loft([[(*p, z) for p in _round_rectangle(x + out, y + out, corner + out, 10)] for out, z in line]), at)


def concert_harp() -> Model:
    """A gilded one with pedals. Its pillar is fluted, and its neck carries brass plates with a disc for every string."""
    m, z = Whole(), DECK
    m.low += dolly(0.92, 0.50)
    # The foot, on four paws, with the pedals that come out behind
    m.add(GILT, _plinth(0.330, 0.170, 0.060, [(-0.014, z + 0.016), (-0.002, z + 0.018), (0.0, z + 0.022), (0.0, z + 0.034), (-0.006, z + 0.040), (-0.012, z + 0.044), (-0.012, z + 0.050), (-0.022, z + 0.056), (-0.024, z + 0.062)], (0.040, 0, 0)))
    m.add(GILT, _plinth(0.290, 0.140, 0.055, [(-0.006, z + 0.058), (0.0, z + 0.062), (0.0, z + 0.070), (-0.010, z + 0.076), (-0.026, z + 0.088), (-0.031, z + 0.104), (-0.028, z + 0.122), (-0.016, z + 0.132), (-0.010, z + 0.138), (-0.010, z + 0.147), (-0.020, z + 0.153), (-0.034, z + 0.155)], (0.050, 0, 0)))
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        toes = [ellipsoid((0.0165, 0.0075, 0.0125), (0.024 - 0.004 * abs(k), 0.0125 * k / 1.5, 0.0120), 8, 12) for k in (-1.5, -0.5, 0.5, 1.5)]
        paw = join(ellipsoid((0.030, 0.024, 0.0200), (0, 0, 0.0180), 10, 18), *toes)
        m.add(GILT, moved(paw, (0.040 + sx * 0.268, sy * 0.122, z), math.atan2(sy, sx)))
    m.add(GILT, *(moved(moved(foliage(wide, 0.034, 0.005), (0, far, z + 0.087)), (0.050, 0, 0), turn * ACROSS) for turn, wide, far in ((0, 0.400, 0.110), (2, 0.400, 0.110), (3, 0.130, 0.260))))
    for y in (-0.105, -0.070, -0.035, 0.035, 0.070, 0.105):
        m.box(BLACK, -0.2510, -0.2360, y - 0.008, y + 0.008, z + 0.066, z + 0.108)
        m.add(BRASS, tube([(-0.225, y, z + 0.088), (-0.275, y, z + 0.083), (-0.300, y, z + 0.076)], [0.0050, 0.0050, 0.0045], 10), rounded_block((0.020, 0.0095, 0.0036), 0.0034, (-0.314, y, z + 0.074)))
    # The pillar
    at = np.array([0.335, 0, z])
    m.lathe(GILT, [(0.050, 0.150), (0.052, 0.156), (0.052, 0.168), (0.045, 0.174), (0.043, 0.182), (0.049, 0.192), (0.050, 0.200), (0.044, 0.208), (0.036, 0.214), (0.034, 0.224)], *at, 44, False)
    a, rows = np.arange(144) * math.tau / 144, []
    for share in np.linspace(0, 1, 9):
        r = 0.0335 - 0.0035 * share - 0.0030 * np.maximum(np.sin(18 * a), 0) ** 0.7
        rows.append(np.column_stack([r * np.cos(a), r * np.sin(a), np.full(144, 0.220 + 1.140 * share)]))
    m.add(GILT, moved(loft(rows), at))
    m.lathe(GILT, [(0.030, 1.352), (0.036, 1.356), (0.037, 1.364), (0.031, 1.370), (0.030, 1.382), (0.035, 1.398), (0.043, 1.418), (0.050, 1.430), (0.052, 1.440), (0.047, 1.447), (0.048, 1.454), (0.057, 1.462), (0.059, 1.472), (0.053, 1.484), (0.036, 1.494), (0.014, 1.499), (0.012, 1.505), (0.004, 1.512)], *at, 44, False)
    m.add(GILT, moved(join(_wreath(0.033, 0.226, 9, 0.120, 0.0125, 0.006, 0.05), _wreath(0.033, 0.226, 9, 0.078, 0.0125, 0.008, 0.10, 0.5), _wreath(0.030, 1.374, 10, 0.066, 0.0125, 0.006, 0.42), _wreath(0.031, 1.374, 10, 0.044, 0.0110, 0.007, 0.50, 0.5)), at))
    # The body leans back from the foot to the shoulder: a round back of maple, and a board of spruce that the strings pull at
    low, high = np.array([0.120, 0.0, z + 0.140]), np.array([-0.365, 0.0, z + 1.250])
    along = (high - low) / np.linalg.norm(high - low)
    front, long = np.array([along[2], 0.0, -along[0]]), float(np.linalg.norm(high - low))
    turn = np.stack([np.cross(front, along), front, along])  # from something upright that looks along y to this board
    leaning = lambda mesh: (np.asarray(mesh[0]) @ turn + low, mesh[1])
    shares, wide, deep = np.linspace(0, 1, 15), (0.150, 0.148, 0.095, 0.050, 0.040), (0.085, 0.095, 0.072, 0.045, 0.034)
    half, back = (np.interp(shares, (0.0, 0.12, 0.6, 0.96, 1.0), column) for column in (wide, deep))
    a, rings = np.linspace(0, math.pi, 25), []
    for share, w, d in zip(shares, half, back):
        rounded = np.column_stack([w * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.85, -1.36 * d * np.sin(a) ** 0.9, np.full(25, long * share)])
        rings.append(np.vstack([rounded, [(-w, 0.24 * d, long * share), (w, 0.24 * d, long * share)]])[::-1])
    m.add(CASE, leaning(swept(rings)))
    board = np.stack([np.stack([s * (half - 0.005), 0.24 * back + 0.0010, long * shares], axis=1) for s in (1, -1)])
    m.add(SPRUCE, leaning(sheet(board, 0.0024)))
    m.add(GILT, *(leaning(tube(np.column_stack([s * (half - 0.003), 0.24 * back + 0.0010, long * shares]), 0.0030, 8)) for s in (1, -1)))
    m.add(INLAY, leaning(sheet(np.stack([np.stack([s * np.linspace(0.012, 0.006, 15), 0.24 * back + 0.0034, long * shares], axis=1) for s in (1, -1)]), 0.0030)))
    for s in (1, -1):  # painted flowers on both sides of the strings
        for share, w in ((0.10, 0.092), (0.34, 0.070)):
            v, f = moved(foliage(0.230, w, 0.0010), (0, 0, -w / 2), lean=ACROSS)
            v = v + (s * (0.018 + w / 2), 0.24 * np.interp(share, shares, back) + 0.0032, long * share)
            m.add(GILT, leaning((v, f)))
    for share in (0.24, 0.42, 0.60, 0.77):  # openings in the back
        d, w = np.interp(share, shares, back), 0.30 * np.interp(share, shares, half)
        m.add(BLACK, leaning(ellipsoid((w, 0.0035, 1.9 * w), (0, -1.36 * d + 0.0015, long * share), 8, 24)))
    # The neck, its brass plates, and 36 strings with their discs and pins
    line = curve([(0.335, z + 1.436), (0.290, z + 1.468), (0.235, z + 1.472), (0.130, z + 1.420), (0.000, z + 1.312), (-0.140, z + 1.238), (-0.270, z + 1.246), (-0.345, z + 1.284), (-0.378, z + 1.302)], 44)
    way = np.gradient(line, axis=0)
    out = np.column_stack([-way[:, 1], way[:, 0]]) / np.linalg.norm(way, axis=1, keepdims=True)
    if out[:, 1].mean() < 0:
        out = -out
    tall = np.interp(np.linspace(0, 1, 44), (0, 0.15, 0.85, 1), (0.030, 0.037, 0.036, 0.030))
    m.add(GILT, swept([[(p[0] + o[0] * u, v, p[1] + o[1] * u) for u, v in _round_rectangle(h, 0.019, 0.007, 4)] for p, o, h in zip(line, out, tall)]))
    rose = full([(0.030, -0.012), (0.031, 0.006), (0.024, 0.012), (0.017, 0.010), (0.013, 0.013), (0.004, 0.015)], False, 28)
    m.add(GILT, *(moved(rose, (-0.385, s * 0.012, z + 1.300), roll=-s * ACROSS) for s in (1, -1)))
    for s in (1, -1):
        m.add(BRASS, sheet([[(p[0] + u * o[0], s * 0.0205, p[1] + u * o[1]) for p, o in zip(line[4:38], out[4:38])] for u in (-0.028, 0.020)], 0.0016))
    count, strung = 36, {name: [] for name in ("gut", "red", "black", "wound", "brass", "steel")}
    for i in range(count):
        t = i / (count - 1)
        foot, top = -0.318 + 0.436 * t, -0.300 + 0.552 * t
        share = float(np.clip((low[0] - foot) / (low[0] - high[0]), 0, 1))
        start = low + share * (high - low) + front * (0.24 * np.interp(share, shares, back) + 0.0050)
        neck = np.interp(top, line[::-1, 0], line[::-1, 1])
        dye = "red" if i % 7 == 0 else "black" if i % 7 == 3 else "wound" if i > 26 else "gut"
        strung[dye].append(tube([tuple(start), (top, 0.0215, neck - 0.018), (top + 0.004, 0.0215, neck + 0.004)], 0.0005 + 0.0008 * t, 5))
        strung["steel"].append(ellipsoid((0.0030, 0.0030, 0.0018), tuple(start), 5, 10))
        for down in (0.016, 0.034 if t > 0.25 else 0.029):
            strung["brass"].append(moved(cylinder(0.0050, 0.0020, sides=14), (top, 0.0232, neck - down + 0.006), roll=ACROSS))
            strung["steel"] += [moved(cylinder(0.0009, 0.0030, sides=6), (top + dx, 0.0270, neck - down + 0.006 + dx), roll=ACROSS) for dx in (-0.0030, 0.0030)]
        strung["steel"] += [moved(cylinder(0.0024, 0.0290, sides=8), (top + 0.004, -0.0040, neck + 0.006), roll=ACROSS), moved(block((0.0022, 0.0050, 0.0022)), (top + 0.004, -0.0360, neck + 0.006), lean=0.4 * i)]
    for name, colour in (("gut", GUT), ("red", paint("7d2a24", rough=0.4)), ("black", paint("1e1c1b", rough=0.4)), ("wound", WOUND), ("brass", BRASS), ("steel", STEEL)):
        m.add(colour, join(*strung[name]))
    over = np.array([(-0.2525, 0.090), (-0.2525, 0.128), (-0.1735, z + 0.052), (-0.1425, z + 0.090), (-0.1300, z + 0.1585)])
    for x in (0.180, -0.120):
        _strapped(m, [*over, *(over[::-1] * (-1, 1))], x)
    return m.parts


# ---------------------------------------------------------------- the violin and the metronome


def violin() -> Model:
    """It lies on its back with its neck along +x."""
    m = Whole()
    lower = [(-0.1377, 0.0), (-0.1352, 0.0240), (-0.1200, 0.0470), (-0.1000, 0.0580), (-0.0800, 0.0617), (-0.0600, 0.0595), (-0.0500, 0.0554), (-0.0432, 0.0544), (-0.0385, 0.0557)]
    waist = [(-0.0385, 0.0557), (-0.0370, 0.0500), (-0.0312, 0.0415), (-0.0180, 0.0360), (0.0010, 0.0345), (0.0170, 0.0355), (0.0268, 0.0396), (0.0319, 0.0455), (0.0335, 0.0504)]
    upper = [(0.0335, 0.0504), (0.0385, 0.0490), (0.0450, 0.0488), (0.0660, 0.0510), (0.0860, 0.0480), (0.1030, 0.0355), (0.1115, 0.0180), (0.1135, 0.0)]
    side = np.vstack([curve(lower, 30)[:-1], curve(waist, 18)[:-1], curve(upper, 26)])
    around = np.vstack([side * (1, -1), side[-2:0:-1]])  # against the clock, seen from above
    way = np.roll(around, -1, axis=0) - np.roll(around, 1, axis=0)
    out = np.column_stack([way[:, 1], -way[:, 0]]) / np.linalg.norm(way, axis=1, keepdims=True)
    walls = lambda rows: loft([np.column_stack([around + grow * out, np.full(len(around), z)]) for grow, z in rows])

    def rise(x, y):  # of an arched plate over its edge, which stays flat
        far = np.minimum(np.interp(x, side[:, 0], side[:, 1]) - np.abs(y), np.minimum(x - side[0, 0], side[-1, 0] - x))
        t = np.clip((far - 0.0045) / 0.024, 0, 1)
        return t * t * (3 - 2 * t)

    across = np.sin(np.linspace(1, -1, 29) * ACROSS)
    x, y = np.repeat(side[:, :1], 29, axis=1), side[:, 1:] * across
    m.add(FLAMED, walls([(-0.0010, 0.0040), (0.0, 0.0050), (0.0, 0.0066), (-0.0010, 0.0076)]), net(np.dstack([x, -y, 0.0040 * (1 - rise(x, y))])), walls([(-0.0024, 0.0070), (-0.0024, 0.0332)]))
    m.add(VARNISHED, walls([(-0.0010, 0.0326), (0.0, 0.0336), (0.0, 0.0352), (-0.0010, 0.0362)]), net(np.dstack([x, y, 0.0362 + 0.0058 * rise(x, y)])))

    def inlaid(path, half) -> Mesh:  # something thin that follows the belly
        p = np.asarray(path, dtype=float)
        along = np.gradient(p, axis=0)
        left = np.column_stack([-along[:, 1], along[:, 0]]) / np.linalg.norm(along, axis=1, keepdims=True) * np.broadcast_to(half, len(p))[:, None]
        q = np.stack([p + left, p - left], axis=1)
        return net(np.dstack([q, 0.0365 + 0.0058 * rise(q[..., 0], q[..., 1])]))

    m.add(BLACK, inlaid(np.vstack([around, around[:2]]) - 0.0036 * np.vstack([out, out[:2]]), 0.00045))
    t = np.linspace(-1, 1, 9)
    for s in (1, -1):
        hole = curve([(-0.0385, 0.0268), (-0.0440, 0.0252), (-0.0445, 0.0215), (-0.0370, 0.0198), (-0.0230, 0.0192), (-0.0090, 0.0186), (-0.0005, 0.0170), (0.0010, 0.0132), (-0.0035, 0.0112)], 30) * (1, s)
        m.add(BLACK, inlaid(hole, np.interp(np.linspace(0, 1, 30), (0, 0.3, 0.55, 0.8, 1), (0.0006, 0.0011, 0.0013, 0.0011, 0.0006))))
        m.add(BLACK, *(inlaid([(cx + r * a, s * cy) for a in t], r * np.sqrt(1 - 0.995 * t**2)) for cx, cy, r in ((-0.0385, 0.0252, 0.0024), (-0.0035, 0.0126, 0.0019))))
    # Neck, fingerboard, the box with its pegs, and the scroll
    a = np.linspace(math.pi, math.tau, 11)
    m.add(FLAMED, swept([[(at, w * math.cos(k), 0.0452 + h * math.sin(k)) for k in a] for at, w, h in ((0.1090, 0.0115, 0.0405), (0.1125, 0.0112, 0.0340), (0.1190, 0.0100, 0.0200), (0.1300, 0.0095, 0.0152), (0.1700, 0.0091, 0.0140), (0.2140, 0.0086, 0.0132))]))
    m.add(EBONY, swept([[(at, -w, 0.0450), (at, w, 0.0450), (at, w, 0.0476), (at, 0.7 * w, 0.0494), (at, 0, 0.0503), (at, -0.7 * w, 0.0494), (at, -w, 0.0476)] for at, w in ((0.0300, 0.0116), (0.2180, 0.0086))]))
    m.add(FLAMED, swept([[(at, *p) for p in _round_rectangle(w, (high - low) / 2, 0.002, 3) + (0, (low + high) / 2)] for at, w, low, high in ((0.2125, 0.0086, 0.0318, 0.0466), (0.2270, 0.0078, 0.0296, 0.0446), (0.2440, 0.0062, 0.0330, 0.0452))]))
    m.box(BLACK, 0.2195, 0.2410, -0.0040, 0.0040, 0.0440, 0.04535)
    turns = np.linspace(0, 1, 44)
    a, r = math.radians(150) - turns * math.radians(660), 0.0112 * (1 - 0.80 * turns)
    volute = [[(0.2513 + q * math.cos(k), y, 0.0395 + q * math.sin(k)) for q, y in ((far, -w), (far, w), (far - 0.0030, w), (far - 0.0030, -w))] for k, far, w in zip(a, r, 0.0058 + 0.0034 * turns)]
    m.add(FLAMED, swept([ring[::-1] for ring in volute]), moved(cylinder(0.0030, 0.0094, sides=16), (0.2513, 0, 0.0395), roll=ACROSS))
    for i, (at, s) in enumerate(((0.2210, 1), (0.2272, -1), (0.2334, 1), (0.2392, -1))):
        m.add(EBONY, tube([(at, -s * 0.0100, 0.0400), (at, s * 0.0100, 0.0400), (at, s * 0.0150, 0.0400)], [0.0021, 0.0027, 0.0030], 10), moved(ellipsoid((0.0060, 0.0052, 0.0020), rings=8, sides=14), (at, s * 0.0195, 0.0400), lean=0.5 * i))
    # What carries the strings, and where the chin rests
    m.add(EBONY, swept([[(at, -w, low), (at, w, low), (at, w, low + 0.0016), (at, 0.6 * w, low + 0.0034), (at, 0, low + 0.0040), (at, -0.6 * w, low + 0.0034), (at, -w, low + 0.0016)] for at, w, low in ((-0.1300, 0.0062, 0.0392), (-0.1000, 0.0088, 0.0412), (-0.0725, 0.0122, 0.0424))]))
    m.add(EBONY, moved(scaled(full([(0.0150, 0.0), (0.0210, 0.0030), (0.0225, 0.0062), (0.0200, 0.0064), (0.0140, 0.0044), (0.0040, 0.0036)], False, 32), (1.0, 0.78, 1.0)), (-0.1130, 0.0345, 0.0385)))
    m.add(INLAY, loft([[(d - 0.022, -w, z), (d - 0.022, w, z), (-d - 0.022, w, z), (-d - 0.022, -w, z)] for w, d, z in ((0.0178, 0.0021, 0.0400), (0.0172, 0.0019, 0.0436), (0.0128, 0.0017, 0.0462), (0.0128, 0.0014, 0.0490), (0.0166, 0.0010, 0.0520), (0.0150, 0.0007, 0.0545))]))
    for y, r in ((-0.0066, 0.00030), (-0.0022, 0.00036), (0.0022, 0.00042), (0.0066, 0.00050)):
        m.add(STEEL, tube([(-0.0750, y, 0.0466), (-0.0220, 1.55 * y, 0.0549), (0.2180, 0.75 * y, 0.0510), (0.2290, 0.4 * y, 0.0440)], r, 6), cylinder(0.0016, 0.0016, (-0.0790, y, 0.0470), 10))
    return m.parts


def metronome() -> Model:
    """One in the shape of a pyramid, without its door. The pendulum has stopped on one side."""
    m = Whole()
    for x, y in ((0.044, 0.044), (0.044, -0.044), (-0.044, 0.044), (-0.044, -0.044)):
        m.lathe(BRASS, [(0.0040, -0.0015), (0.0076, 0.0010), (0.0080, 0.0045), (0.0060, 0.0072)], x, y, 0.0, 20)
    m.add(CASE, cased(-0.050, 0.050, -0.050, 0.050, [(0.003, 0.0065), (0.006, 0.0085), (0.006, 0.0140), (0.004, 0.0162), (0.001, 0.0180), (-0.001, 0.0215)], True))
    m.add(CASE, loft([[(*p, z) for p in _round_rectangle(w, w, 0.0020, 3)] for w, z in ((0.0480, 0.0200), (0.0225, 0.1850))]))
    m.add(CASE, cased(-0.0205, 0.0205, -0.0205, 0.0205, [(0.0, 0.1840), (0.0020, 0.1860), (0.0020, 0.2060), (0.0008, 0.2095), (-0.0030, 0.2125), (-0.0100, 0.2140)], True))
    lean = math.atan2(0.0255, 0.165)
    front = lambda mesh: moved(mesh, (0, 0.0356, 0.100), roll=lean)  # its middle at the origin, looking along y
    edge = [(-0.0330, -0.0700), (0.0330, -0.0700), (0.0150, 0.0740), (-0.0150, 0.0740)]
    m.add(MAHOGANY_LIT, front(edging(edge, [(-0.0030, 0.0), (-0.0030, 0.0022), (-0.0010, 0.0034), (0.0012, 0.0030), (0.0030, 0.0004)], closed=True)))
    m.add(YELLOWED, front(tiled([[(0.92 * x, z * 0.985) for x, z in edge]], depth=0.0006)))
    lines = [box_of(*sorted((s * 0.0032, s * (0.0125 - 0.0032 * (i % 2) - 0.085 * (z + 0.04) * 0.6))), z, z + 0.0005) for i, z in enumerate(np.arange(-0.046, 0.062, 0.0048)) for s in (1, -1)]
    m.add(BLACK, front(tiled(lines, depth=0.0009)), front(tiled([box_of(-0.0011, 0.0011, -0.060, 0.068)], depth=0.0010)))
    m.add(STEEL, front(moved(tube([(0, 0.0046, -0.062), (0, 0.0046, 0.078)], 0.0012, 10), lean=0.20)))
    m.add(BRASS, front(moved(loft([[(x, y + 0.0046, z) for x, y in ((-w, -0.0030), (w, -0.0030), (w - 0.0015, 0.0034), (0.0015 - w, 0.0034))] for w, z in ((0.0070, 0.0270), (0.0100, 0.0410), (0.0085, 0.0430))]), lean=0.20)))
    m.add(BRASS, tube([(0.036, 0, 0.060), (0.0535, 0, 0.060)], 0.0026, 12), moved(cylinder(0.0060, 0.0008, sides=20), (0.0425, 0, 0.060), lean=ACROSS), *(ellipsoid((0.0012, 0.0058, 0.0046), (0.0565, s * 0.0052, 0.060), 8, 14) for s in (1, -1)))
    return m.parts


# ---------------------------------------------------------------- the clock, the angel and the coffin


def _ratchet(wide=0.021) -> list[Mesh]:
    """What keeps a strap tight. It lies on something that looks along y, and the strap runs along z."""
    cheeks = [block((0.0016, 0.0115, 0.046), (s * (wide + 0.003), 0.0115, 0)) for s in (1, -1)]
    bars = [moved(cylinder(r, wide + 0.005, sides=16), (0, 0.0115, up), lean=ACROSS) for r, up in ((0.0080, 0.0), (0.0046, 0.038), (0.0046, -0.038))]
    return [*cheeks, *bars, rounded_block((wide + 0.003, 0.0026, 0.024), 0.0022, (0, 0.0225, 0.026))]


def _relief(outline, high, step: float) -> Mesh:
    """Something cast that lies on y = 0: its outline as (x, z), and how high it is at places so far from its edge."""
    edge = even(outline, step, True)
    low, top = edge.min(axis=0), edge.max(axis=0)
    p = np.stack(np.meshgrid(*(np.arange(a + step / 2, b, step) for a, b in zip(low, top)), indexing="ij"), axis=2).reshape(-1, 2)
    p = p[within(p, edge)]
    a, way = edge, np.roll(edge, -1, axis=0) - edge

    def far(q):
        t = np.clip(((q[:, None] - a) * way).sum(axis=2) / (way**2).sum(axis=1), 0, 1)
        return np.linalg.norm(q[:, None] - a - t[..., None] * way, axis=2).min(axis=1)

    d = far(p)
    p, d = p[d > 0.45 * step], d[d > 0.45 * step]
    q = np.vstack([edge, p])
    faces = _filled(q, edge)[:, ::-1]
    n, k = len(edge), np.arange(len(edge))
    v = np.column_stack([q[:, 0], np.concatenate([high(edge, np.zeros(n)), high(p, d)]), q[:, 1]])
    foot = np.column_stack([edge[:, 0], np.zeros(n), edge[:, 1]])
    m = len(v)
    walls = np.vstack([np.column_stack([k, np.roll(k, -1), m + k]), np.column_stack([np.roll(k, -1), m + np.roll(k, -1), m + k])])
    return np.vstack([v, foot]), np.vstack([faces, walls])


def _bat() -> Mesh:
    """With its wings spread, on y = 0."""
    arc = lambda a, b, up, n=9: [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + up * math.sin(math.pi * t)) for t in np.linspace(0, 1, n)[:-1]]
    half = [(0.0, -0.036), *arc((0.007, -0.028), (0.034, -0.018), 0.011), *arc((0.034, -0.018), (0.068, -0.029), 0.013), *arc((0.068, -0.029), (0.098, -0.010), 0.012), *arc((0.098, -0.010), (0.131, 0.004), 0.010), *arc((0.131, 0.004), (0.090, 0.049), 0.011), (0.088, 0.044), *arc((0.086, 0.040), (0.050, 0.030), -0.004), *arc((0.050, 0.030), (0.017, 0.018), -0.004), (0.0130, 0.0235), (0.0150, 0.0420), (0.0070, 0.0340), (0.0, 0.0330)]
    outline = np.array(half + [(-x, y) for x, y in half[-2:0:-1]])
    bones = [((0.088, 0.044), end) for end in ((0.034, -0.018), (0.068, -0.029), (0.098, -0.010), (0.131, 0.004))] + [((0.014, 0.014), (0.050, 0.026)), ((0.050, 0.026), (0.088, 0.044))]

    def high(p, d):
        q = np.abs(p) * (1, 0) + p * (0, 1)
        ribs = np.zeros(len(p))
        for a, b in bones:
            a, way = np.array(a), np.subtract(b, a)
            t = np.clip((q - a) @ way / (way @ way), 0, 1)
            ribs = np.maximum(ribs, np.exp(-((np.linalg.norm(q - a - t[:, None] * way, axis=1) / 0.0019) ** 2)))
        body = np.sqrt(np.maximum(1 - (q[:, 0] / 0.0115) ** 2 - ((p[:, 1] - 0.000) / 0.034) ** 2, 0)) * 0.0075 + np.sqrt(np.maximum(1 - (q[:, 0] / 0.0100) ** 2 - ((p[:, 1] - 0.026) / 0.0105) ** 2, 0)) * 0.0090
        eyes = 0.0020 * np.exp(-(np.linalg.norm(q - (0.0042, 0.0270), axis=1) / 0.0014) ** 2)
        return 0.0020 + 0.0022 * (1 - np.exp(-d / 0.0025)) + 0.0020 * ribs + np.maximum(body, 0) - eyes

    return _relief(outline, high, 0.0030)


def grandfather_clock() -> Model:
    """A scanned one, whose foot, waist and hood are each made as wide as ours."""
    m, z = Whole(), DECK
    found = scan("vintage_grandfather_clock_01", (None, None, 1.818), back=False, tint="472c1e", rough=0.62)
    if not scanned(found):
        return []
    m.low += dolly(0.62, 0.48)
    for mesh, colour in found:
        v, f = np.array(mesh[0]), mesh[1]
        x, y, up = v[f].mean(axis=1).T
        dial = ((np.abs(x) < 0.146) & (y > 0.055) & (y < 0.0985) & (up > 1.29) | (np.abs(y - 0.0769) < 0.0004) & (up > 1.26)) & ("glass" not in colour.stuff)
        v[:, 0] *= np.interp(v[:, 2], (0.3695, 0.3705, 1.191, 1.200), (0.955, 0.845, 0.845, 0.955))
        for some, shown in ((~dial, colour), (dial, colour._replace(red=0.62, green=0.50, blue=0.33))):  # its face keeps its silver
            if some.any():
                m.add(shown, Skin(v + (0, 0.0105, z), f[some], mesh.uv, mesh.normals))
    _belt(m, 0.1700, -0.1115, 0.1135, z + 0.620)
    for line in ([(0.2425, 0.090), (0.2425, 0.128), (0.1910, z + 0.040), (0.1690, z + 0.075), (0.1690, z + 0.385), (0.1165, z + 0.440), (0.1165, z + 0.645)], [(-0.2425, 0.090), (-0.2425, 0.128), (-0.1610, z + 0.045), (-0.1560, z + 0.075), (-0.1560, z + 0.385), (-0.1145, z + 0.440), (-0.1145, z + 0.645)]):
        _strapped(m, line, 0.0, (-0.1560, z + 0.240) if line[0][0] < 0 else None)
    return m.parts


def _plume(root, tip, wide, out=0.0, bow=0.0, deep=0.0030, tilt=0.0, steps=13) -> Mesh:
    """A carved feather from one place (x, z) to another, with a quill, whose edges bend back. It looks along y."""
    t, s = np.linspace(0, 1, steps)[:, None], np.linspace(-1, 1, 9)[None]
    way = np.subtract(tip, root)
    side = np.array([-way[1], way[0]]) / np.linalg.norm(way)
    half = wide / 2 * np.interp(t, (0, 0.10, 0.35, 0.78, 0.90, 0.97, 1), (0.45, 0.80, 1, 0.97, 0.76, 0.45, 0.06))
    off = s * half + bow * np.sin(math.pi * t)
    y = out + deep * (1 - s**2) * (1 - 0.4 * t) + 0.45 * deep * np.exp(-((s / 0.17) ** 2)) + tilt * s
    return net(np.dstack([root[0] + t * way[0] + off * side[0], np.broadcast_to(y, off.shape), root[1] + t * way[1] + off * side[1]]))


def _wing() -> list[list[Mesh]]:
    """Folded, at +x: a body that was cast, and on both sides of it long feathers that hang from its arm, with rows of
    shorter ones over these, for three kinds of gold."""
    arm = curve([(0.036, 0.790), (0.056, 0.930), (0.094, 1.050), (0.150, 1.136), (0.214, 1.158), (0.272, 1.108), (0.300, 0.990)], 60)
    ends = curve([(0.276, 0.214), (0.242, 0.256), (0.198, 0.328), (0.150, 0.410), (0.104, 0.484), (0.062, 0.540), (0.034, 0.572)], 60)
    at = lambda line, t: np.array([np.interp(t, np.linspace(0, 1, 60), line[:, k]) for k in (0, 1)])
    rng = np.random.default_rng(12)
    found = [[tube(np.column_stack([arm[:, 0], 0 * arm[:, 0], arm[:, 1]]), np.interp(np.linspace(0, 1, 60), (0, 0.4, 0.8, 1), (0.016, 0.0215, 0.0190, 0.010)), 16)], [], []]
    v, f = _relief(np.vstack([ends[::6][::-1] + (0, 0.050), arm[::4]])[::-1], lambda p, d: 0.0095 * (1 - np.exp(-d / 0.005)), 0.012)
    found[1] += [(v, f), (v * (1, -1, 1), f[:, ::-1])]
    for share, count, wide, out in ((1.0, 11, 0.056, 0.0085), (0.66, 12, 0.047, 0.0120), (0.42, 13, 0.042, 0.0150), (0.24, 15, 0.036, 0.0175), (0.12, 18, 0.028, 0.0195)):
        for i in range(count):
            t = (i + 0.5 * (count % 2)) / (count - 0.5)
            root, end = at(arm, 1 - 0.86 * t), at(ends, t) + rng.normal(0, 0.003, 2)
            tip, bow = root + share * (end - root), 0.030 * (1 - t) ** 2 * share
            for s in (1, -1):
                v, f = _plume(root, tip, wide * (1.06 - 0.25 * t), out, bow, 0.0044, 0.0032 + rng.normal(0, 0.0006))
                along = np.repeat(np.linspace(0, 1, 13), 9)
                v[:, 1] *= np.interp(along, (0, 0.72, 0.90, 1), (1, 1, 0.55, 0.15)) if share == 1 else np.interp(along, (0, 0.8, 1), (1, 1, 0.90))  # both sides meet at the tips
                found[rng.integers(3)].append((v * (1, s, 1), f[:, ::s]))
    return [[(v + np.outer(0.004 - 0.010 * (v[:, 0] / 0.3) ** 2, (0, 1, 0)), f) for v, f in some] for some in found]


def golden_angel() -> Model:
    """A veiled saint with a crown and a book, scanned, gilded, and given wings, a raised arm and a star."""
    m, z = Whole(), DECK
    found = scan("gothic_statue", (None, None, 1.085), back=False, tint="8f6b34", metal=1.0, rough=0.42)
    if not scanned(found):
        return []
    m.low += dolly(0.72, 0.58)
    foot = np.array([0, 0, z + 0.3235])
    points = np.concatenate([p.mesh[0] for p in found])
    crown = points[points[:, 2] > 0.98].mean(axis=0) * (1, 1, 0)

    def drawn_in(v, start, more):  # what lies further out is pushed together
        far = np.maximum(np.abs(v) - start, 0)
        return np.sign(v) * (np.minimum(np.abs(v), start) + more * (1 - np.exp(-far / more)))

    placed_ = [Part(Skin(p.mesh[0] - crown, p.mesh[1], p.mesh.uv, p.mesh.normals), p.colour) for p in found]
    placed_ = cut_out(cut_out(placed_, (0, 1, 0.125), (2, 1, 0.19), (2, -1, 0.87)), (2, -1, 0.25), (1, -1, -0.40))
    placed_ = cut_out(cut_out(placed_, (2, -1, 0.42), (0, 1, 0.140), (1, 1, -0.09)), (2, -1, 0.42), (0, -1, -0.140), (1, 1, -0.09))  # of her train only what lies behind her
    for mesh, colour in placed_:
        v = np.array(mesh[0])
        t = np.clip((-0.085 - v[:, 1]) / 0.075, 0, 1)
        v[:, 2] *= 1 - np.clip((np.abs(v[:, 0]) - 0.134) / 0.012, 0, 1) * (v[:, 2] < 0.25) * (v[:, 1] < -0.065) * (1 - t * t * (3 - 2 * t))  # its ends fall to the ground
        low = np.clip((0.38 - v[:, 2]) / 0.16, 0, 1)[:, None]
        v[:, :2] += low * (np.column_stack([drawn_in(v[:, 0], 0.13, 0.105), drawn_in(v[:, 1], 0.10, 0.10)]) - v[:, :2])
        m.add(colour, Skin(v + foot, mesh[1], mesh.uv, mesh.normals))
    # The arm that holds up the star, in a wide sleeve
    wrist, palm = (160, 104, 1040), (149, 122, 1110)
    fingers = [[(149 + 9 * k, 126, 1122), (150 + 10 * k, 142, 1138), (149 + 8 * k, 146, 1156), (148 + 5 * k, 137, 1168)] for k in (-1.5, -0.5, 0.5, 1.5)] + [[(140, 112, 1118), (132, 122, 1138), (142, 130, 1156)]]

    def hand(p):
        return lumps(p, [(palm, (18, 13, 20))], [((162, 88, 990), wrist, 24, 17), (wrist, palm, 17, 14), *((a, b, 6.4 - 0.7 * k, 5.7 - 0.7 * k) for line in fingers for k, (a, b) in enumerate(zip(line, line[1:])))], 2.6)

    m.low += [Part(Skin(p.mesh[0] + foot, p.mesh[1], p.mesh.uv, p.mesh.normals), p.colour) for p in laid(cast(hand, (110, 60, 940), (200, 165, 1185), 2.8), GOLDEN)]
    a, rings = np.arange(72) * math.tau / 72, []
    along = (1 - np.cos(a)) / 2  # from the shoulder to the opening at the wrist, and back on the other side
    over, hem = (np.column_stack([np.interp(along, (0, 0.45, 1), column) for column in np.transpose(line)]) for line in ([(0.082, -0.006, 0.838), (0.164, 0.036, 0.896), (0.163, 0.094, 1.012)], [(0.096, -0.010, 0.640), (0.142, 0.020, 0.560), (0.158, 0.066, 0.640)]))
    for t in np.linspace(0, 1, 34):
        wide = np.interp(t, (0, 0.03, 0.09, 0.20, 0.50, 1), (0.001, 0.020, 0.036, 0.042, 0.032, 0.016))
        wave = np.interp(t, (0, 0.12, 0.5, 1), (0, 0.001, 0.007, 0.012)) * (np.sin(17 * along + 1.6 * t + 0.6 * np.sign(np.sin(a))) + 0.4 * np.sin(31 * along - 2.0 * t))
        side = np.array([0.55, -0.83, 0.0])  # across the sleeve
        rings.append(over + (hem - over) * t**1.1 + np.outer(wide * np.sin(a) + wave, side) + np.outer(0.35 * wide * (1 - t) * np.cos(a), (0.4, 0.3, 0)))
    m.add(GOLDEN, moved(swept(rings), foot))
    m.add(GOLDEN, tube([(0.147, 0.133, z + 0.3235 + 1.100), (0.147, 0.136, z + 0.3235 + 1.170)], 0.0045, 12))
    tips = np.array([(r * math.cos(a), r * math.sin(a)) for a, r in zip(np.arange(10) * math.pi / 5 + ACROSS, [0.082, 0.033] * 5)])
    star = np.vstack([np.column_stack([tips[:, 0], 0 * tips[:, 0], tips[:, 1]]), [(0, 0.017, 0), (0, -0.017, 0)]])
    m.add(GOLDEN, moved((star, np.array([f for k in range(10) for f in ((k, 10, (k + 1) % 10), (k, (k + 1) % 10, 11))])), foot + (0.147, 0.136, 1.222)))
    for gold, feathers in zip(GOLDS, _wing()):
        v, f = join(*feathers)
        m.add(gold, *((v * (s, 1, 1) + foot + (0, -0.118, 0), f[:, ::s]) for s in (1, -1)))
    # Its halo, with rays between two rings
    rays = [moved(block((0.0012, 0.0012, 0.006 + 0.003 * (k % 2)), (0, 0, 0.101)), lean=k * math.tau / 48) for k in range(48)]
    rings = [moved(ring(r, t, sides=96, around=10), roll=ACROSS) for r, t in ((0.0930, 0.0032), (0.0845, 0.0016))]
    m.add(GOLDEN, *(moved(mesh, foot + (0, -0.055, 1.045), roll=0.12) for mesh in (*rings, *rays)))
    # Black marble, with a plate and a wreath of leaves
    m.add(NERO, cased(-0.255, 0.255, -0.215, 0.215, [(0.013, z + 0.001), (0.015, z + 0.004), (0.015, z + 0.046), (0.011, z + 0.056), (0.004, z + 0.062), (0.002, z + 0.068), (-0.006, z + 0.074), (-0.016, z + 0.082), (-0.020, z + 0.092)], True))
    m.add(NERO, cased(-0.235, 0.235, -0.195, 0.195, [(0.0, z + 0.088), (0.0, z + 0.268), (0.003, z + 0.274), (0.010, z + 0.280), (0.012, z + 0.286), (0.018, z + 0.290), (0.020, z + 0.294), (0.020, z + 0.315), (0.017, z + 0.321), (0.012, z + 0.3235)], True))
    m.add(BRASS, moved(foliage(0.250, 0.058, 0.0050), (0, 0.1950, z + 0.150)), cased(-0.226, 0.226, -0.186, 0.186, [(0.0085, z + 0.090), (0.0110, z + 0.092), (0.0110, z + 0.097), (0.0085, z + 0.099)], True))
    for turn, far, wide in ((1, 0.235, 0.24), (-1, 0.235, 0.24), (2, 0.195, 0.30)):
        m.add(BRASS, moved(moved(foliage(wide, 0.050, 0.0045), (0, far, z + 0.154)), yaw=turn * ACROSS))
    for at in (0.150, -0.150):
        for s in (1, -1):
            line = np.array([(0.2925, 0.090), (0.2925, 0.128), (0.2365, z + 0.030), (0.2325, z + 0.060), (0.2170, z + 0.2900), (0.2170, z + 0.3150)]) * (s, 1)
            _strapped(m, line, at, (-0.2290, z + 0.170) if s < 0 else None, 0.019)
            m.add(IRON, folded(bent([(s * 0.2185, z + 0.275), (s * 0.2185, z + 0.3265), (s * 0.175, z + 0.3265)], 0.004), at - 0.022, at + 0.022, 0.0026))
    return m.parts


def _both(mesh: Mesh, thick=0.0003) -> Mesh:
    """Something thin, such as a petal, with a surface on each of its sides."""
    v, f = np.asarray(mesh[0], dtype=float), np.asarray(mesh[1])
    out, across = np.zeros_like(v), np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3):
        np.add.at(out, f[:, k], across)
    return join((v, f), (v - thick * out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12), f[:, ::-1]))


def _rose(size: float, seed: int, colour_steps=2) -> list[Mesh]:
    """A rose that looks up, as heavy petals around a bud, in so many groups from the outside to the inside."""
    rng, found = np.random.default_rng([seed, 5]), [[] for _ in range(colour_steps)]
    t, s = np.linspace(0, 1, 8)[:, None], np.linspace(-1, 1, 9)[None]
    count = 17
    for k in range(count):
        far = (1 - k / count) ** 0.8  # 1 for the outermost
        wide, high = 0.62 + 0.25 * (1 - far) + 0.55 * (1 - far) ** 3, size * (0.62 + 0.42 * (1 - far))
        r = size * (0.10 + 0.24 * far + (0.62 * far + 0.05) * t ** (1.7 + 0.7 * (1 - far)) + 0.05 * far * np.maximum(t - 0.8, 0) * 5 * np.abs(s))
        a = 2.4 * k + rng.uniform(-0.15, 0.15) + wide * s * np.sin(math.pi * (0.12 + 0.70 * t)) ** 0.5
        z = high * (t ** (0.75 + 0.5 * far)) * (1 - 0.13 * s**2 * t) - size * 0.30 * far * np.maximum(t - 0.62, 0) ** 1.4 * 3 + 0.03 * size * np.sin(3 * s + k) * t**2
        found[min(int((1 - far) * colour_steps * 1.2), colour_steps - 1)].append(_both(net(np.dstack(np.broadcast_arrays(r * np.cos(a), r * np.sin(a), z)))))
    return [join(*some) for some in found]


def _green(long, wide, curl=0.25) -> Mesh:
    """A leaf of a rose that grows along x and lies on z = 0, with a fold along its middle and small teeth."""
    t, s = np.linspace(0, 1, 15)[:, None], np.linspace(-1, 1, 7)[None]
    half = wide / 2 * np.sin(math.pi * np.clip(t, 0.02, 1) ** 0.75) ** 0.8 * (1 + 0.10 * (np.arange(15)[:, None] % 2) * (np.abs(s) > 0.9))
    return _both(net(np.dstack(np.broadcast_arrays(long * t, half * s, 0.10 * wide + 0.22 * wide * np.abs(s) + long * curl * (t - 0.3) * (1 - t) - 0.16 * long * t**3))))


def standing_coffin() -> Model:
    """Of polished wood, with mouldings around its lid, swinging handles of brass, a plate, and roses that have dried."""
    m, z = Whole(), DECK
    m.low += dolly(0.80, 0.52)
    outline = lambda shrink: np.array([(-0.185 + shrink, 0.075 + shrink), (0.185 - shrink, 0.075 + shrink), (0.325 - shrink, 1.240), (0.195 - 0.6 * shrink, 1.780 - shrink), (-0.195 + 0.6 * shrink, 1.780 - shrink), (-0.325 + shrink, 1.240)])
    at = lambda mesh, y=0.0: moved(mesh, (0, y, z))
    edges = outline(0.0)
    for (x0, z0), (x1, z1) in zip(edges, np.roll(edges, -1, axis=0)):  # a board for each side, along which its grain runs
        long, a = math.hypot(x1 - x0, z1 - z0), math.atan2(z1 - z0, x1 - x0)
        inward = np.array([-math.sin(a), math.cos(a)]) * 0.0105
        m.add(COFFIN, moved(block((long / 2 - 0.0006, 0.147, 0.0100)), ((x0 + x1) / 2 + inward[0], -0.025, z + (z0 + z1) / 2 + inward[1]), lean=-a))
    m.add(COFFIN, at(edging(edges, [(0.010, 0.0), (-0.0070, 0.0), (-0.0085, 0.003), (-0.0085, 0.014), (-0.0060, 0.018), (-0.0020, 0.021), (-0.0010, 0.027), (0.010, 0.027)], closed=True), -0.176))
    m.add(COFFIN, at(edging(edges, [(0.012, 0.0), (-0.0010, 0.0), (-0.0030, 0.005), (-0.0070, 0.009), (-0.0075, 0.019), (-0.0050, 0.022), (0.012, 0.022)], closed=True), 0.103))
    m.add(MAHOGANY, at(tiled([outline(0.012)[::-1]]), -0.1755))
    m.add(BURGUNDY, *(at(tube(np.vstack([even_, even_[:2]]), 0.0062, 10), y) for y in (0.1310, 0.1415) for even_ in [np.column_stack([outline(0.010)[:, 0], np.zeros(6), outline(0.010)[:, 1]])]))
    # The lid: an edge, a slope with a bead, a flat frame, and a field in it
    m.add(COFFIN, at(edging(edges, [(0.030, 0.0), (-0.0020, 0.0), (-0.0060, 0.004), (-0.0065, 0.014), (-0.0030, 0.018), (0.0040, 0.0185), (0.0060, 0.0225), (0.0110, 0.0245), (0.0190, 0.0310), (0.0330, 0.0400), (0.0400, 0.0420), (0.0410, 0.0455), (0.0450, 0.0470)], closed=True), 0.1470))
    m.add(COFFIN, at(tiled([outline(0.0445)]), 0.1939))
    bead = [(-0.0060, 0.0), (-0.0060, 0.0030), (-0.0035, 0.0052), (0.0, 0.0056), (0.0035, 0.0050), (0.0060, 0.0022), (0.0100, 0.0010), (0.0160, 0.0004)]
    field = np.array([(-0.083, 0.222), (0.083, 0.222), (0.147, 1.082), (0.0, 1.168), (-0.147, 1.082)])
    m.add(COFFIN, at(edging(field, bead, closed=True), 0.1938))
    m.add(MAHOGANY_LIT, at(tiled([field * (0.93, 0.985) + (0, 0.010)]), 0.1946))
    m.add(COFFIN, *(at(edging(line, bead, closed=True), 0.1938) for line in (np.array([(-0.178, 1.232), (0.178, 1.232), (0.226, 1.250), (0.140, 1.668), (-0.140, 1.668), (-0.226, 1.250)]) * (0.97, 1),)))
    # Six handles, on roses that are screwed on, and eight big screws that a hand can turn
    grip = [(0.0048, -0.054), (0.0060, -0.050), (0.0062, -0.044), (0.0046, -0.041), (0.0058, -0.034), (0.0074, -0.018), (0.0080, 0.0), (0.0074, 0.018), (0.0058, 0.034), (0.0046, 0.041), (0.0062, 0.044), (0.0060, 0.050), (0.0048, 0.054)]
    for x, high, lean in ((0.255, 0.62, 0.1196), (0.3105, 1.10, 0.1196), (0.2650, 1.50, -0.2363)):
        rose = [(0.026, 0.0), (0.0265, 0.0025), (0.0225, 0.0045), (0.0210, 0.0038), (0.0150, 0.0062), (0.0090, 0.0085), (0.0070, 0.0120), (0.0078, 0.0150), (0.0050, 0.0175)]
        parts = [moved(full(rose, False, 30), (0, y, 0), lean=ACROSS) for y in (-0.070, 0.070)]
        parts += [moved(put(screw(0.0026, 0.0016), (0.0030, y + 0.0195 * math.cos(a), 0.0195 * math.sin(a)), (1, 0, 0))) for y in (-0.070, 0.070) for a in (0.8, 3.94)]
        parts += [tube(curve([(0.014, s * 0.070, 0.0), (0.021, s * 0.0725, -0.006), (0.026, s * 0.068, -0.016), (0.026, s * 0.056, -0.019)], 12), 0.0044, 10) for s in (1, -1)]
        parts.append(moved(full(grip, False, 24), (0.026, 0, -0.019), roll=ACROSS))
        for s in (1, -1):
            m.add(BRASS, *(moved(moved(mesh, yaw=0 if s > 0 else math.pi), (s * x, 0.0, z + high), lean=s * lean) for mesh in parts))
    knob = [(0.0095, 0.0), (0.0098, 0.0012), (0.0062, 0.0026), (0.0040, 0.0034)]
    for x, high in ((-0.150, 0.16), (0.150, 0.16), (-0.205, 0.55), (0.205, 0.55), (-0.262, 0.98), (0.262, 0.98), (-0.232, 1.46), (0.232, 1.46), (-0.150, 1.70), (0.150, 1.70)):
        m.add(BRASS, moved(full(knob, False, 24), (x * 0.985, 0.1895, z + high), roll=-ACROSS), moved(rounded_block((0.0095, 0.0030, 0.0050), 0.0025), (x * 0.985, 0.1950, z + high), lean=high * 7))
    # The plate, the bat that keeps watch over it, and a bunch of roses
    m.add(BRASS, at(moved(_plinth(0.086, 0.041, 0.012, [(0.0, 0.0), (0.0, 0.0022), (-0.0016, 0.0040), (-0.0050, 0.0040), (-0.0062, 0.0030)], (0, 0, 0)), (0, 0.1945, 1.300), roll=-ACROSS)))
    for words, tall, up in (("COUNT AUGUST", 0.0130, 1.3080), ("REST IN PEACE", 0.0080, 1.2910), ("MDCCXC TO MDCCCLV", 0.0075, 1.2740)):
        m.add(ENGRAVED, at(writing(words, tall, (0, 0.1977, up))))
    m.add(BRASS, *(put(screw(0.0026, 0.0016), (sx * 0.079, 0.1983, z + 1.300 + sz * 0.034), (0, 1, 0)) for sx in (1, -1) for sz in (1, -1)))
    m.add(BRASS, moved(_bat(), (0, 0.1940, z + 1.500)))
    for k in range(5):
        a = 0.4 + k * math.tau / 5
        outer, inner = _rose(0.0245, k)
        for colour, mesh in ((WITHERED[0], outer), (WITHERED[1], inner)):
            m.add(colour, moved(put(mesh, (0, 0, 0), (0.34 * math.cos(a), 1, 0.34 * math.sin(a))), (0.034 * math.cos(a), 0.1965, z + 0.760 + 0.033 * math.sin(a))))
    for k in range(13):
        a = 0.2 + k * 2.4
        m.add(DRY_GREEN[k % 2], moved(moved(_green(0.052 + 0.012 * (k % 3), 0.026, 0.2 + 0.1 * (k % 2)), roll=-ACROSS), (0.026 * math.cos(a), 0.1960, z + 0.760 + 0.026 * math.sin(a)), lean=-a))
    m.add(DRY_GREEN[0], *(tube(curve([(0.004 * k, 0.2000, z + 0.745), (0.007 * k, 0.2020, z + 0.690), (0.012 * k, 0.1990, z + 0.630 + 0.006 * abs(k))], 10), 0.0021, 7) for k in (-2, -1, 0, 1, 2)))
    m.add(BURGUNDY, moved(ring(0.0115, 0.0045, sides=24, around=8), (0, 0.1990, z + 0.700)), *(sheet([[(s * (0.004 + 0.016 * t) + 0.010 * u, 0.2035 + 0.0016 * math.sin(9 * t), z + 0.700 - 0.090 * t - 0.012 * abs(u) * (t > 0.95)) for t in np.linspace(0, 1, 9)] for u in (-0.5, 0, 0.5)], 0.0008) for s in (1, -1)))
    # What it stands in
    m.add(COFFIN, cased(-0.288, 0.288, -0.203, 0.203, [(0.012, z + 0.001), (0.013, z + 0.004), (0.013, z + 0.040), (0.010, z + 0.047), (0.004, z + 0.052), (0.002, z + 0.060), (-0.003, z + 0.066), (-0.012, z + 0.073), (-0.014, z + 0.076)], True))
    for s in (1, -1):
        cheek = [(-0.198, z + 0.072), (0.198, z + 0.072), (0.198, z + 0.100), (0.190, z + 0.112), (0.176, z + 0.118), (0.168, z + 0.130), (0.168, z + 0.150), (0.174, z + 0.166), (0.168, z + 0.184), (0.150, z + 0.196), (0.120, z + 0.200), (0.060, z + 0.206), (-0.060, z + 0.206), (-0.120, z + 0.200), (-0.150, z + 0.196), (-0.168, z + 0.184), (-0.174, z + 0.166), (-0.168, z + 0.150), (-0.168, z + 0.130), (-0.176, z + 0.118), (-0.190, z + 0.112), (-0.198, z + 0.100)]
        m.add(COFFIN, sawn(cheek, *sorted((s * 0.198, s * 0.252)), 0.004))
    for high, x in ((0.400, 0.2300), (0.900, 0.2900)):
        _belt(m, x, -0.1850, 0.2010, z + high)
        m.low += [Part(moved(mesh, (0.06, 0.2030, z + high), lean=ACROSS), STEEL) for mesh in _ratchet()]
    return m.parts


# ---------------------------------------------------------------- tiny


def _line(points, r=0.0008, step=0.0030) -> np.ndarray:
    """A cross section with its corners a little round, in steps, which must be small where something is cut into it."""
    return finer(bent(points, r, 3), step)


def _side(outline, s) -> Mesh:
    """What closes something at x = 0, from an outline (y, z), and looks to +x or to -x."""
    p = np.asarray(outline)
    return np.column_stack([np.zeros(len(p)), p]), _filled(p)[:, :: 1 if s > 0 else -1]


def perfume_bottle() -> Model:
    """Cut glass with some scent left in it, and a ball in a net of silk that one presses."""
    m, wall = Whole(), [(0.0, 0.0105), (0.0200, 0.0110), (0.0248, 0.0160), (0.0248, 0.0480), (0.0190, 0.0615), (0.0066, 0.0690), (0.0066, 0.0745)]
    outer = [(0.0, 0.0012), (0.0180, 0.0012), (0.0200, 0.0), (0.0228, 0.0004), (0.0318, 0.0095), (0.0322, 0.0500), (0.0250, 0.0655), (0.0112, 0.0708), (0.0100, 0.0745)]

    def cut(a, r, z):
        inside = r < np.interp(z, [p[1] for p in wall], [p[0] for p in wall]) + 0.0012
        u, w = a * 16 / math.tau, (z - 0.030) / 0.0125
        diamond = np.maximum(0, 1 - 2 * np.maximum(np.abs((u + w) % 1 - 0.5), np.abs((u - w) % 1 - 0.5)))
        band = np.clip((0.0165 - np.abs(z - 0.030)) / 0.0010, 0, 1)
        ray = np.abs((a * 16 / math.tau) % 1 - 0.5) * 2
        return np.where(inside, 0, 0.0016 * diamond * band - 0.0016 * band - 0.0014 * ray * (1 - band) * np.clip((r - 0.011) / 0.004, 0, 1))

    m.low += [spun(np.vstack([_line(outer[:5], 0.0010, 0.0030), _line([outer[4], outer[5]], 0, 0.00125), _line(outer[5:] + wall[::-1], 0.0010, 0.0030)]), AMETHYST, 160, cut)]
    m.low += [spun(_line([(0.0, 0.0108), (0.0198, 0.0113), (0.0245, 0.0163), (0.0245, 0.0370), (0.0, 0.0370)]), SCENT, 72)]
    ribs = lambda a, r, z: 0.0003 * np.cos(40 * a) * (np.abs(z - 0.0735) < 0.0016)
    m.low += [spun(_line([(0.0100, 0.0702), (0.0122, 0.0708), (0.0126, 0.0716), (0.0126, 0.0752), (0.0112, 0.0760), (0.0104, 0.0774), (0.0118, 0.0786), (0.0118, 0.0806), (0.0095, 0.0818), (0.0050, 0.0824), (0.0, 0.0825)], 0.0004, 0.0009), JEWEL, 160, ribs)]
    m.add(JEWEL, tube([(-0.008, 0, 0.0792), (-0.0128, 0, 0.0792), (-0.0150, 0, 0.0792)], [0.0026, 0.0020, 0.0014], 16))
    m.add(CUT_GLASS, facets(moved(ellipsoid((0.0115, 0.0115, 0.0095), rings=7, sides=10), (0, 0, 0.0902), 0.2)))
    path = curve([(0.0080, 0, 0.0792), (0.0160, 0, 0.0815), (0.0260, 0, 0.0815), (0.0350, 0.0008, 0.0770), (0.0415, 0.0004, 0.0680), (0.0448, 0, 0.0510)], 60)
    m.add(SATIN, tube(path, 0.0023, 12))
    along = np.gradient(path, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    up, t = np.cross(along, (0, 1.0, 0)), np.linspace(0, 1, 60)[:, None]
    m.add(BRAID, *(tube(path + 0.0023 * (np.cos(70 * t + p) * up + np.sin(70 * t + p) * (0, 1.0, 0)), 0.0005, 5) for p in (0, math.pi)))
    at, t = np.array([0.0450, 0, 0.0360]), np.linspace(-1.40, 1.40, 26)
    m.low += [Part(moved(tuple(spun([(0.0110 * math.cos(b), 0.0150 * math.sin(b)) for b in np.linspace(-ACROSS, ACROSS, 24)], SATIN, 48).mesh), at), SATIN)]
    net_ = [np.column_stack([0.0113 * np.cos(t) * np.cos(p + s * 1.5 * t), 0.0113 * np.cos(t) * np.sin(p + s * 1.5 * t), 0.0153 * np.sin(t)]) for p in np.arange(12) * math.tau / 12 for s in (1, -1)]
    m.add(BRAID, moved(strands(net_, 0.00028), at))
    m.add(JEWEL, moved(full([(0.0030, 0.0), (0.0044, 0.0012), (0.0044, 0.0030), (0.0030, 0.0040)], False, 24), (0.0450, 0, 0.0490)), moved(ellipsoid((0.0030, 0.0030, 0.0022), rings=8, sides=16), (0.0450, 0, 0.0208)))
    rng = np.random.default_rng(3)
    m.add(BRAID, strands([[(0.0450 + 0.0012 * math.cos(p), 0.0012 * math.sin(p), 0.0195), (0.0450 + 0.0026 * math.cos(p), 0.0026 * math.sin(p), 0.0165), (0.0450 + 0.0030 * math.cos(p) + rng.normal(0, 0.0005), 0.0030 * math.sin(p) + rng.normal(0, 0.0005), 0.0105)] for p in rng.uniform(0, math.tau, 46)], 0.00030))
    return m.parts


def hand_mirror() -> Model:
    """Of silver, on its back, with pearls around its glass and leaves where the handle begins."""
    m, a = Whole(), np.arange(160) * math.tau / 160
    oval = lambda x, y, z: np.column_stack([x * np.cos(a), y * np.sin(a), np.full(160, z)])
    rim = [(0.0100, 0.0080, 0.0004), (0.0400, 0.0320, 0.0002), (0.0480, 0.0390, 0.0008), (0.0535, 0.0438, 0.0030), (0.0562, 0.0464, 0.0070), (0.0562, 0.0464, 0.0098), (0.0545, 0.0447, 0.0120), (0.0525, 0.0427, 0.0130), (0.0505, 0.0407, 0.0128), (0.0495, 0.0397, 0.0136), (0.0480, 0.0382, 0.0140), (0.0465, 0.0367, 0.0136), (0.0458, 0.0360, 0.0124), (0.0100, 0.0080, 0.0122)]
    m.low += [skin([oval(*row) for row in rim], POLISHED)]
    m.add(POLISHED, many(ellipsoid((0.0017, 0.0017, 0.0014), rings=6, sides=10), even(oval(0.0517, 0.0419, 0.0136), 0.0040, True)))
    m.add(TARNISHED, tube(np.vstack([oval(0.0540, 0.0442, 0.0124), oval(0.0540, 0.0442, 0.0124)[:2]]), 0.0005, 6), tube(np.vstack([oval(0.0499, 0.0401, 0.0131), oval(0.0499, 0.0401, 0.0131)[:2]]), 0.0005, 6))
    m.add(MIRROR, loft([oval(0.0458, 0.0360, 0.0122), oval(0.0458, 0.0360, 0.0126), oval(0.0420, 0.0322, 0.0131)]))
    b, rows = np.arange(48) * math.tau / 48, []
    grip = curve([(0.0500, 0.0190, 0.0050), (0.0560, 0.0150, 0.0068), (0.0620, 0.0092, 0.0074), (0.0690, 0.0072, 0.0066), (0.0780, 0.0090, 0.0078), (0.0880, 0.0100, 0.0086), (0.0980, 0.0085, 0.0078), (0.1090, 0.0095, 0.0082), (0.1210, 0.0115, 0.0098), (0.1310, 0.0110, 0.0094), (0.1385, 0.0076, 0.0068), (0.1435, 0.0084, 0.0074), (0.1468, 0.0055, 0.0048), (0.1476, 0.0008, 0.0008)], 90)
    for x, w, h in grip:
        r = 1 + 0.055 * np.cos(8 * b) * np.interp(x, (0.070, 0.078, 0.128, 0.136), (0, 1, 1, 0)) + 0.03 * math.cos((x - 0.074) * 900) * (0.064 < x < 0.074 or 0.134 < x < 0.146)
        rows.append(np.column_stack([np.full(48, x), w * r * np.cos(b), 0.0115 + h * r * np.sin(b)]))
    m.low += [skin(rows, POLISHED)]
    on_top = lambda leaf, at, yaw: moved(moved(leaf, roll=ACROSS), at, yaw=yaw)
    for dy, turn, long in ((0.0, 0.0, 0.016), (0.0060, 0.55, 0.014), (-0.0060, -0.55, 0.014)):
        m.add(POLISHED, on_top(_leaf(long, 0.0078, 0.0024, -0.06), (0.0665, 0.4 * dy, 0.0160), -ACROSS + turn), on_top(_leaf(1.5 * long, 0.0058, 0.0018, -0.05), (0.0660, 0.4 * dy, 0.0172), ACROSS - 0.35 * turn))
    m.add(POLISHED, on_top(_leaf(0.013, 0.0054, 0.0018, -0.05), (0.1330, 0, 0.0200), -ACROSS), moved(ellipsoid((0.0042, 0.0058, 0.0030), rings=8, sides=20), (0.0660, 0, 0.0178)))
    return m.parts


def chess_queen() -> Model:
    """Turned and carved from ivory that has gone yellow, with three rings of gold."""
    m = Whole()
    foot = _line([(0.0, 0.0006), (0.0262, 0.0006), (0.0270, 0.0), (0.0286, 0.0004), (0.0290, 0.0022), (0.0290, 0.0068), (0.0282, 0.0084), (0.0268, 0.0092), (0.0262, 0.0104), (0.0262, 0.0146), (0.0240, 0.0156), (0.0222, 0.0166), (0.0226, 0.0180), (0.0205, 0.0205), (0.0165, 0.0238), (0.0142, 0.0262), (0.0150, 0.0276), (0.0142, 0.0290), (0.0122, 0.0340), (0.0104, 0.0440), (0.0094, 0.0560), (0.0088, 0.0700), (0.0088, 0.0840), (0.0096, 0.0870), (0.0088, 0.0884)], 0.0006, 0.0014)
    m.low += [spun(foot, TUSK, 96, lambda a, r, z: 0.0008 * (np.abs(np.cos(12 * a)) - 0.5) * np.interp(z, (0.0205, 0.0212, 0.0250, 0.0258), (0, 1, 1, 0)) - 0.0005 * np.maximum(np.cos(9 * a), 0) ** 4 * np.interp(z, (0.034, 0.040, 0.070, 0.082), (0, 1, 1, 0)))]
    m.low += [spun(_line([(0.0085, 0.0880), (0.0160, 0.0902), (0.0176, 0.0920), (0.0180, 0.0944), (0.0172, 0.0966), (0.0140, 0.0980), (0.0120, 0.0990), (0.0126, 0.1004), (0.0110, 0.1020), (0.0112, 0.1040), (0.0136, 0.1075), (0.0158, 0.1110)], 0.0006), TUSK, 96)]
    a = np.arange(192) * math.tau / 192
    point = np.abs(np.cos(4 * a)) ** 2.2  # eight points around the crown
    rows = [polar(np.full(192, r), a, np.full(192, z)) for r, z in ((0.0158, 0.1110), (0.0164, 0.1125), (0.0165, 0.1145), (0.0162, 0.1160))]
    rows += [polar(0.0162 + 0.0006 * t - 0.0012 * (1 - point) * t, a, 0.1160 + t * (0.0150 + 0.0085 * point)) for t in np.linspace(0.1, 1, 10)]
    rows += [polar(np.full(192, 0.0140) - 0.0008 * (1 - point), a, 0.1160 + t * (0.0150 + 0.0085 * point)) for t in (1.0, 0.7, 0.4)]
    m.low += [skin(rows, TUSK), spun([(0.0140 * math.cos(t), 0.1235 + 0.0130 * math.sin(t)) for t in np.linspace(0, ACROSS, 20)], TUSK, 64, lambda a, r, z: 0.0005 * np.cos(8 * a) * (r > 0.003))]
    m.add(TUSK, many(ellipsoid((0.0021, 0.0021, 0.0021), rings=8, sides=14), circle(0.0157, 8, 0.1402)), moved(full([(0.0030, 0.1355), (0.0036, 0.1372), (0.0022, 0.1386), (0.0040, 0.1402), (0.0052, 0.1428), (0.0044, 0.1458), (0.0016, 0.1476), (0.0, 0.1480)], True, 28), (0, 0, 0)))
    m.add(TUSK_DARK, *(ring(r, 0.0003, (0, 0, z), 64, 6) for r, z in ((0.0266, 0.0096), (0.0224, 0.0170), (0.0146, 0.0268), (0.0121, 0.0992), (0.0112, 0.1022), (0.0164, 0.1118))))  # dirt of two hundred years
    for r, thick, z in ((0.0264, 0.0014, 0.0125), (0.0165, 0.0009, 0.1140), (0.0095, 0.0010, 0.0870)):
        m.low += [rope(r, thick, round(r * 900), JEWEL, z)]
    m.add(GARNET, many(cabochon(0.0017, 0.0013), polar(0.0166, np.arange(8) * math.tau / 8, 0.1208), polar(1.0, np.arange(8) * math.tau / 8, 0.0)))
    return m.parts


def table_bell() -> Model:
    """Brass that has been polished thin, with a wreath cut into it, and a handle of ebony."""
    m = Whole()
    inside = [(0.0, 0.0500), (0.0110, 0.0503), (0.0205, 0.0445), (0.0230, 0.0395), (0.0249, 0.0295), (0.0275, 0.0195), (0.0312, 0.0100), (0.0342, 0.0026), (0.0346, 0.0004)]
    outside = [(0.0352, 0.0), (0.0360, 0.0006), (0.0361, 0.0022), (0.0350, 0.0044), (0.0342, 0.0056), (0.0350, 0.0066), (0.0348, 0.0080), (0.0332, 0.0090), (0.0310, 0.0150), (0.0288, 0.0205), (0.0268, 0.0290), (0.0256, 0.0340), (0.0262, 0.0350), (0.0262, 0.0364), (0.0252, 0.0374), (0.0244, 0.0402), (0.0218, 0.0462), (0.0170, 0.0510), (0.0100, 0.0545), (0.0082, 0.0556), (0.0, 0.0560)]

    def cut(a, r, z):
        out = (r > np.interp(z, [p[1] for p in inside[::-1]], [p[0] for p in inside[::-1]]) + 0.0006) & (z > 0.001)
        vine = np.exp(-(((z - 0.0205 - 0.0034 * np.sin(9 * a)) / 0.0008) ** 2))
        t = (9 * a / math.tau * 2) % 1 - 0.5
        up = np.where((9 * a / math.tau * 2) % 2 < 1, 1.0, -1.0)
        leaf = np.exp(-((np.hypot(t * 0.0130, z - 0.0205 + up * 0.0016) / np.where(np.abs(t) < 0.3, 0.0026, 0.0018)) ** 6))
        gadroon = 0.0006 * np.abs(np.sin(14 * a)) * np.interp(z, (0.0385, 0.0400, 0.0520, 0.0540), (0, 1, 1, 0))
        return np.where(out, gadroon - 0.0005 * np.maximum(vine, leaf) * np.interp(z, (0.010, 0.012, 0.031, 0.033), (0, 1, 1, 0)), 0)

    m.low += [spun(np.vstack([_line(inside, 0.0005, 0.0040), _line(outside, 0.0005, 0.0011)]), OLD_BRASS, 180, cut)]
    m.add(BRASS, tube([(0, 0, 0.050), (0.0015, 0, 0.030), (0.0040, 0, 0.0085)], 0.0011, 8), ellipsoid((0.0052, 0.0052, 0.0050), (0.0044, 0, 0.0070), 10, 18))
    grip = [(0.0058, 0.0598), (0.0072, 0.0606), (0.0076, 0.0622), (0.0066, 0.0634), (0.0070, 0.0642), (0.0088, 0.0665), (0.0095, 0.0690), (0.0092, 0.0740), (0.0086, 0.0800), (0.0084, 0.0850), (0.0088, 0.0920), (0.0094, 0.0985), (0.0092, 0.1010), (0.0080, 0.1024), (0.0088, 0.1036), (0.0108, 0.1056), (0.0115, 0.1082), (0.0110, 0.1115), (0.0088, 0.1150), (0.0058, 0.1168)]
    m.low += [spun(_line(grip, 0.0007, 0.0009), EBONY, 60, lambda a, r, z: -0.0003 * (np.abs(((z - 0.0780) * 1000) % 1.6 - 0.8) < 0.3) * (np.abs(z - 0.0780) < 0.0030))]
    m.low += [spun(_line([(0.0040, 0.0555), (0.0098, 0.0560), (0.0106, 0.0575), (0.0100, 0.0590), (0.0072, 0.0600), (0.0050, 0.0602)], 0.0004), JEWEL, 64), spun(_line([(0.0060, 0.1160), (0.0064, 0.1172), (0.0040, 0.1180), (0.0044, 0.1192), (0.0046, 0.1204), (0.0034, 0.1220), (0.0, 0.1226)], 0.0004), JEWEL, 40)]
    return m.parts


# ---------------------------------------------------------------- small


def jewellery_casket() -> Model:
    """Covered in tooled leather, with a round lid, bands of gilded brass, garnets and pearls."""
    m = Whole()
    case = lambda x, y, corner, levels: loft([[(*p, z) for p in _round_rectangle(x - i, y - i, max(corner - i, 0.0004), 5)] for i, z in levels])
    m.add(PETROL, case(0.0680, 0.0325, 0.0035, [(0.0010, 0.0085), (0, 0.0098), (0, 0.0452), (0.0006, 0.0458)]))
    m.add(BURGUNDY, case(0.0664, 0.0312, 0.0030, [(0, 0.0450), (0, 0.0482)]))
    a = np.linspace(0, math.pi, 41)
    bow = lambda out: np.column_stack([(0.0325 + out) * np.cos(a), 0.0490 + (0.0254 + out) * np.sin(a)])
    v = np.stack([np.column_stack([np.full(41, x), bow(out)]) for x, out in ((-0.0672, -0.0006), (-0.0664, 0.0), (0.0, 0.0), (0.0664, 0.0), (0.0672, -0.0006))])
    m.low += [skin(v, PETROL, False)]
    m.add(PETROL, *(moved(_side(np.vstack([bow(-0.0006), [(-0.0319, 0.0478), (0.0319, 0.0478)]]), s), (s * 0.0672, 0, 0)) for s in (1, -1)))
    m.add(PETROL, case(0.0672, 0.0325, 0.0020, [(0.0004, 0.0478), (0, 0.0482), (0, 0.0492)]))
    # Gilded lines pressed into the leather
    thin = [(-0.0003, 0.0), (0.0, 0.0002), (0.0003, 0.0)]
    frames = [np.array([(-x, low), (x, low), (x, high), (-x, high)]) for x, low, high in ((0.0385, 0.0135, 0.0420), (0.0370, 0.0150, 0.0405))]
    for turn in (0, math.pi):
        m.add(JEWEL, *(moved(moved(edging(even(line, 0.004, True), thin, closed=True), (0, 0.0325, 0)), yaw=turn) for line in frames))
    for s in (1, -1):
        m.add(JEWEL, moved(foliage(0.022, 0.011, 0.0005), (s * 0.0235, 0.0325, 0.0165)), moved(moved(foliage(0.048, 0.016, 0.0005), (0, 0.0680, 0.0190)), yaw=-s * ACROSS))
    # Bands all around it, corners and an edge between lid and case
    for x in (-0.046, 0.046):
        over = np.vstack([[(0.0334, 0.0090), (0.0334, 0.0480)], bow(0.0008)[1:-1], [(-0.0334, 0.0480), (-0.0334, 0.0090)]])
        m.add(JEWEL, folded(over, x - 0.0045, x + 0.0045, 0.0009))
        m.add(JEWEL, *(folded(np.asarray(over) * 1.0, x + s * 0.0038 - 0.0007, x + s * 0.0038 + 0.0007, 0.0018) for s in (1, -1)))
        rivets = np.array([(x, 0.0338, z) for z in (0.0135, 0.0245, 0.0355)] + [(x, -0.0338, z) for z in (0.0135, 0.0245, 0.0355)])
        m.add(OLD_BRASS, many(cabochon(0.0014, 0.0009), rivets, rivets * (0, 1, 0)))
        lid = np.array([(x, 0.0337 * math.cos(t), 0.0490 + 0.0266 * math.sin(t)) for t in (0.45, 1.0, ACROSS, math.pi - 1.0, math.pi - 0.45)])
        m.add(OLD_BRASS, many(cabochon(0.0014, 0.0009), lid, (lid - (x, 0, 0.0490)) * (0, 1, 1.6)))
    for s in (1, -1):
        m.add(JEWEL, tube(np.column_stack([np.full(41, s * 0.0672), bow(0.0002)]), 0.0011, 8))
    m.add(JEWEL, case(0.0690, 0.0334, 0.0030, [(0.0008, 0.0486), (0, 0.0490), (0, 0.0502), (0.0008, 0.0506)]), case(0.0690, 0.0334, 0.0030, [(0.0008, 0.0438), (0, 0.0442), (0, 0.0452), (0.0008, 0.0456)]), case(0.0692, 0.0336, 0.0035, [(0.0010, 0.0075), (0, 0.0080), (0, 0.0098), (0.0008, 0.0104)]))
    foot = _line([(0.0, 0.0), (0.0038, 0.0), (0.0058, 0.0012), (0.0066, 0.0034), (0.0058, 0.0056), (0.0040, 0.0064), (0.0046, 0.0074), (0.0, 0.0080)], 0.0006)
    m.add(JEWEL, many(full(foot, False, 28), [(x, y, 0) for x in (-0.058, 0.058) for y in (-0.0235, 0.0235)]))
    # The lock with its hasp, stones and pearls in small beads
    beads = lambda r, thick, count: [ellipsoid((thick, thick, thick), at, 5, 7) for at in circle(r, count, 0.4 * thick)]
    shield = curve([(0.0, 0.0330), (0.0070, 0.0360), (0.0098, 0.0420), (0.0088, 0.0476), (0.0, 0.0484), (-0.0088, 0.0476), (-0.0098, 0.0420), (-0.0070, 0.0360), (0.0, 0.0330)], 48)[:-1]
    m.add(JEWEL, moved(_relief(shield, lambda p, d: 0.0008 + 0.0007 * np.exp(-(((d - 0.0012) / 0.0005) ** 2)), 0.0008), (0, 0.0330, -0.0012)), rounded_block((0.0036, 0.0008, 0.0068), 0.0008, (0, 0.0349, 0.0490)), moved(full([(0.0020, 0.0), (0.0020, 0.0008), (0.0010, 0.0014)], False, 20), (0, 0.0355, 0.0468), roll=-ACROSS))
    m.add(BLACK, moved(cylinder(0.0011, 0.0003, sides=18), (0, 0.0341, 0.0390), roll=ACROSS), block((0.0005, 0.0003, 0.0017), (0, 0.0341, 0.0368)))
    tops = np.array([(x, 0, 0.0742) for x in (-0.024, 0.0, 0.024)])
    m.add(JEWEL, many(join(full([(0.0060, -0.0020), (0.0064, 0.0004), (0.0058, 0.0016), (0.0050, 0.0010)], False, 36), *beads(0.0068, 0.0007, 32)), tops, size=(0.92, 1.05, 0.92)))
    m.add(GARNET, many(cabochon(0.0052, 0.0034), tops, size=(0.92, 1.05, 0.92)))
    studs = np.array([(x, 0.0326, 0.0278) for x in (-0.0100, 0.0100)] + [(x, 0.0326, z) for x in (-0.0350, 0.0350) for z in (0.0172, 0.0384)])
    m.add(PEARL, many(ellipsoid((0.0020, 0.0020, 0.0019), (0, 0, 0.0012), 10, 18), studs, (0, 1.0, 0)))
    m.add(JEWEL, many(join(*beads(0.0024, 0.0006, 14)), studs, (0, 1.0, 0)))
    return m.parts


def burial_urn() -> Model:
    """Green marble in gilded mounts: gadroons, two scrolls to hold it by, a wreath, and a cone on its lid."""
    m = Whole()
    body = smooth([(0.034, 0.0), (0.035, 0.008), (0.017, 0.020), (0.014, 0.032), (0.036, 0.060), (0.051, 0.100), (0.052, 0.128), (0.034, 0.154), (0.031, 0.166)], 8)
    gadroons = lambda a, r, z: 0.0034 * (np.sqrt(np.abs(np.sin(9 * a))) - 1) * np.interp(z, (0.036, 0.044, 0.074, 0.088), (0, 1, 1, 0))
    m.low += [spun(np.vstack([[(0.0, 0.0008)], body, [(0.0, 0.1660)]]), VERDE, 144, gadroons), spun(smooth([(0.0352, 0.1672), (0.0350, 0.1715), (0.0300, 0.1790), (0.0200, 0.1860), (0.0095, 0.1900)], 8), VERDE, 96)]
    m.low += [spun(_line(row, 0.0004), ORMOLU, 96) for row in (
        [(0.0, 0.0), (0.0356, 0.0), (0.0362, 0.0012), (0.0362, 0.0050), (0.0350, 0.0070), (0.0340, 0.0084), (0.0315, 0.0090)],
        [(0.0150, 0.0225), (0.0172, 0.0235), (0.0180, 0.0255), (0.0172, 0.0275), (0.0150, 0.0290)],
        [(0.0505, 0.1080), (0.0528, 0.1084), (0.0536, 0.1094), (0.0528, 0.1106), (0.0528, 0.1180), (0.0538, 0.1190), (0.0530, 0.1202), (0.0508, 0.1206)],
        [(0.0300, 0.1610), (0.0330, 0.1620), (0.0362, 0.1655), (0.0372, 0.1672), (0.0366, 0.1690), (0.0345, 0.1705)],
        [(0.0, 0.1880), (0.0112, 0.1885), (0.0118, 0.1900), (0.0100, 0.1915), (0.0070, 0.1922), (0.0070, 0.1950)])]
    m.low += [rope(0.0370, 0.0011, 44, ORMOLU, 0.1703)]

    def scales(a, r, z):
        u, w = a * 9 / math.tau, (z - 0.193) / 0.0068
        return 0.0011 * (1 - 2 * np.maximum(np.abs((u + w) % 1 - 0.5), np.abs((u - w) % 1 - 0.5))) - 0.0005

    m.low += [spun(finer(smooth([(0.0070, 0.1940), (0.0108, 0.1985), (0.0117, 0.2055), (0.0104, 0.2130), (0.0058, 0.2190), (0.0, 0.2215)], 6), 0.0008), ORMOLU, 90, scales)]
    for s in (1, -1):
        path = curve([(s * 0.0440, 0, 0.1385), (s * 0.0560, 0, 0.1490), (s * 0.0690, 0, 0.1490), (s * 0.0755, 0, 0.1390), (s * 0.0735, 0, 0.1245), (s * 0.0640, 0, 0.1130), (s * 0.0500, 0, 0.1020)], 40)
        m.add(ORMOLU, tube(path, np.interp(np.linspace(0, 1, 40), (0, 0.15, 0.45, 0.8, 1), (0.0052, 0.0034, 0.0044, 0.0032, 0.0050)), 12))
        for end, turn in (((s * 0.0590, 0, 0.1465), 1), ((s * 0.0640, 0, 0.1165), -1)):  # both ends roll in
            t = np.linspace(0, 1.5 * math.tau, 30)
            r = np.linspace(0.0058, 0.0012, 30)
            m.add(ORMOLU, tube(np.column_stack([end[0] - s * r * np.sin(t), 0 * t, end[2] - turn * 0.0040 + turn * r * np.cos(t)]), np.linspace(0.0021, 0.0011, 30), 8))
        m.add(ORMOLU, moved(_leaf(0.024, 0.0105, 0.0034, 0.16), (s * 0.0740, 0, 0.1230), yaw=-s * ACROSS))
        for k in range(8):  # laurel, from the bow below upwards
            f = -1.30 + 0.335 * k
            for side in (1, -1):
                phi = f + ACROSS + side * 0.50
                x, up = s * 0.0165 * math.cos(f), 0.1140 + 0.0165 * math.sin(f)
                m.add(ORMOLU, moved(moved(_leaf(0.0112, 0.0052, 0.0017, 0.12), lean=s * (ACROSS - phi)), (x, math.sqrt(0.0532**2 - x * x) - 0.0004, up)))
    m.add(ORMOLU, moved(moved(bow(0.0105, ORMOLU).mesh, yaw=math.pi), (0, 0.0528, 0.0965), roll=-ACROSS))
    return m.parts


def decanter() -> Model:
    """Cut glass, more than half full, with a collar of silver and a label on a chain."""
    m = Whole()
    outer = smooth([(0.046, 0.0), (0.058, 0.010), (0.062, 0.045), (0.055, 0.085), (0.028, 0.122), (0.0160, 0.146), (0.0160, 0.190)], 9)
    inner = np.array([(max(r - 0.0036, 0.0040), max(z, 0.0080)) for r, z in outer])

    def cut(a, r, z):
        outside = r > np.interp(z, outer[:, 1], outer[:, 0]) - 0.0012
        u, w = a * 14 / math.tau, (z - 0.0440) / 0.0180
        diamond = 1 - 2 * np.maximum(np.abs((u + w) % 1 - 0.5), np.abs((u - w) % 1 - 0.5))
        band = np.interp(z, (0.0155, 0.0170, 0.0710, 0.0725), (0, 1, 1, 0))
        flute = np.sqrt(np.maximum(1 - (2 * ((a * 14 / math.tau) % 1) - 1) ** 2, 0))
        shoulder = np.interp(z, (0.0730, 0.0790, 0.1350, 0.1430), (0, 1, 1, 0)) * np.clip(r / 0.055, 0.35, 1)
        return np.where(outside, band * (0.0022 * diamond - 0.0022) - 0.0017 * flute * shoulder, 0) - 0.0012 * np.abs(np.cos(12 * a)) * (z < 0.0016) * np.clip(r / 0.03, 0, 1)

    m.low += [spun(np.vstack([[(0.0, 0.0022), (0.0200, 0.0016), (0.0410, 0.0010)], finer(outer, 0.0022), [(0.0152, 0.1912), (0.0134, 0.1912)], inner[::-1], [(0.0, 0.0080)]]), CLEAR, 140, cut)]
    w = np.linspace(-1.42, 1.42, 28)
    r = np.interp(0.0440 + 0.0180 * w, outer[:, 1], outer[:, 0]) - 0.0019
    m.add(GROUND, strands([polar(r, (k + s * w) * math.tau / 14, 0.0440 + 0.0180 * w) for k in range(14) for s in (1, -1)], 0.0003), *(tube(polar(np.full(97, np.interp(z, outer[:, 1], outer[:, 0]) - 0.0002), np.linspace(0, math.tau, 97), np.full(97, z)), 0.0004, 6) for z in (0.0160, 0.0720)))
    full_to = inner[(inner[:, 1] < 0.0860) & (inner[:, 1] > 0.0080)] + (0.0004, 0)
    m.low += [spun(np.vstack([[(0.0, 0.0076), (0.0480, 0.0076)], full_to, [(0.0515, 0.0860), (0.0500, 0.0854), (0.0, 0.0852)]]), BRANDY, 96)]
    stopper = [(0.0, 0.1730), (0.0095, 0.1735), (0.0112, 0.1880), (0.0118, 0.1920), (0.0195, 0.1955), (0.0214, 0.2015), (0.0180, 0.2085), (0.0105, 0.2142), (0.0, 0.2148)]
    m.add(CLEAR, facets(swept([polar(r + 1e-5, np.arange(10) * math.tau / 10 + 0.31 * (k % 2), z) for k, (r, z) in enumerate(stopper)])))
    for z in (0.1500, 0.1865):
        m.low += [spun(_line([(0.0158, z - 0.0042), (0.0172, z - 0.0040), (0.0178, z - 0.0028), (0.0172, z - 0.0016), (0.0172, z + 0.0016), (0.0178, z + 0.0028), (0.0172, z + 0.0040), (0.0158, z + 0.0042)], 0.0003), POLISHED, 72), rope(0.0174, 0.0010, 26, POLISHED, z)]
    label = curve([(0.0, -0.0088, 0), (0.0070, -0.0074, 0), (0.0148, -0.0080, 0), (0.0160, 0.0, 0), (0.0148, 0.0080, 0), (0.0070, 0.0074, 0), (0.0, 0.0088, 0), (-0.0070, 0.0074, 0), (-0.0148, 0.0080, 0), (-0.0160, 0.0, 0), (-0.0148, -0.0080, 0), (-0.0070, -0.0074, 0), (0.0, -0.0088, 0)], 60)[:-1, :2]
    tilted = lambda mesh: moved(mesh, (0, 0.0560, 0.0900), roll=0.38)
    m.add(POLISHED, tilted(_relief(label, lambda p, d: 0.0008 + 0.0006 * np.exp(-(((d - 0.0010) / 0.0005) ** 2)), 0.0010)))
    m.add(TARNISHED, tilted(writing("BRANDY", 0.0054, (0, 0.0010, -0.0027))))
    t = np.linspace(0, 1, 90)[:, None]
    for s in (1, -1):
        path = curve([(s * 0.0132, 0.0536, 0.0968), (s * 0.0146, 0.0440, 0.1095), (s * 0.0162, 0.0310, 0.1240), (s * 0.0180, 0.0150, 0.1385), (s * 0.0186, 0.0, 0.1455), (s * 0.0135, -0.0130, 0.1462), (0, -0.0187, 0.1462)], 90)
        m.add(POLISHED, *(tube(path + 0.0006 * np.hstack([np.cos(190 * t + p), np.sin(190 * t + p), np.sin(190 * t + p)]), 0.00042, 5) for p in (0, math.pi)), moved(ring(0.0017, 0.0004, sides=16, around=6), (s * 0.0132, 0.0536, 0.0966), yaw=ACROSS, roll=ACROSS))
    return m.parts


def crystal_ball() -> Model:
    """A flawless one would be of glass: this one is of crystal, with veils in it, on the claws of a bird."""
    m, at, rng = Whole(), np.array([0, 0, 0.084]), np.random.default_rng(84)
    m.low += [spun([(0.0365 * math.cos(b), 0.084 + 0.0365 * math.sin(b)) for b in np.linspace(-ACROSS, ACROSS, 72)], CRYSTAL, 128)]
    flake = (np.array([(0.8, 0, 0), (0.2, 0.55, 0), (-0.7, 0.3, 0.05), (-0.5, -0.5, 0), (0.3, -0.6, 0.03)]), np.array([[0, 1, 2], [0, 2, 3], [0, 3, 4]]))
    for turn, lean, count, bend in ((0.3, 0.9, 150, 9.0), (2.0, -0.7, 110, -13.0)):
        p = rng.uniform(-1, 1, (4 * count, 2))
        p = p[(p**2).sum(axis=1) < 1][:count] * (0.021, 0.013)
        p = np.column_stack([p, bend * p[:, 0] ** 2 + rng.normal(0, 0.0005, len(p))])
        veil = many(flake, p, np.column_stack([-2 * bend * p[:, 0], 0 * p[:, 0], np.ones(len(p))]) + rng.normal(0, 0.15, p.shape), rng.uniform(0, 6, len(p)), rng.uniform(0.0004, 0.0016, len(p)))
        m.add(VEIL, moved(moved(veil, lean=lean, yaw=turn), at + (0.002, 0, -0.004)))
    leaves = lambda a, r, z: 0.0016 * (np.abs(np.sin(6 * a)) - 0.5) * np.interp(z, (0.009, 0.011, 0.017, 0.023), (0, 1, 1, 0)) + 0.0012 * (np.abs(np.sin(6 * a)) - 0.5) * np.interp(z, (0.034, 0.040, 0.046), (0, 1, 1))
    foot = [(0.0, 0.0010), (0.0400, 0.0010), (0.0412, 0.0), (0.0436, 0.0004), (0.0442, 0.0024), (0.0436, 0.0050), (0.0412, 0.0066), (0.0406, 0.0084), (0.0330, 0.0112), (0.0220, 0.0160), (0.0142, 0.0235), (0.0128, 0.0262), (0.0150, 0.0280), (0.0162, 0.0300), (0.0150, 0.0322), (0.0140, 0.0340), (0.0180, 0.0385), (0.0245, 0.0440), (0.0262, 0.0462), (0.0250, 0.0470), (0.0150, 0.0466), (0.0, 0.0466)]
    m.low += [spun(_line(foot, 0.0008, 0.0014), ANTIQUE, 120, leaves)]
    for k in range(3):
        toe = curve([(0.0140, 0, 0.0330), (0.0232, 0, 0.0420), (0.0290, 0, 0.0530), (0.0356, 0, 0.0632), (0.0396, 0, 0.0735), (0.0374, 0, 0.0832)], 46)
        thick = np.interp(np.linspace(0, 1, 46), (0, 0.18, 0.24, 0.42, 0.49, 0.56, 0.70, 0.76, 0.82, 0.90, 1), (0.0052, 0.0046, 0.0056, 0.0042, 0.0053, 0.0040, 0.0037, 0.0047, 0.0036, 0.0022, 0.0006))
        thick = thick + 0.0002 * np.cos(np.arange(46) * 2.4) * (np.arange(46) < 34)  # rings in its skin
        m.add(ANTIQUE, moved(tube(toe, thick, 14), yaw=0.5 + k * math.tau / 3), moved(tube(curve([(0.0180, 0, 0.0300), (0.0255, 0, 0.0250), (0.0310, 0, 0.0190), (0.0325, 0, 0.0125)], 14), np.linspace(0.0044, 0.0018, 14), 12), yaw=0.5 + k * math.tau / 3 + 1.05))
    return m.parts


def rose_dome() -> Model:
    """A rose under glass that does not wither, though it has lost three leaves."""
    m = Whole()
    foot = [(0.0, 0.0008), (0.0575, 0.0008), (0.0585, 0.0), (0.0612, 0.0006), (0.0620, 0.0028), (0.0620, 0.0066), (0.0610, 0.0088), (0.0588, 0.0098), (0.0580, 0.0112), (0.0572, 0.0126), (0.0545, 0.0140), (0.0545, 0.0180), (0.0535, 0.0200), (0.0, 0.0200)]
    m.low += [spun(_line(foot, 0.0008), WALNUT, 128), spun(_line([(0.0, 0.0198), (0.0480, 0.0202), (0.0486, 0.0212), (0.0478, 0.0218), (0.0, 0.0220)], 0.0004, 0.0015), BAIZE, 72, lambda a, r, z: 0.0008 * np.sin(23 * a + 900 * r) * np.sin(700 * r) * (z > 0.0215))]
    m.low += [spun(_line([(0.0488, 0.0196), (0.0540, 0.0198), (0.0546, 0.0208), (0.0538, 0.0222), (0.0522, 0.0232), (0.0506, 0.0240), (0.0502, 0.0230)], 0.0003), ORMOLU, 128), rope(0.0530, 0.0010, 54, ORMOLU, 0.0232)]
    shell = smooth([(0.0500, 0.0205), (0.0500, 0.080), (0.0500, 0.140), (0.0470, 0.162), (0.0360, 0.182), (0.0180, 0.194), (0.0, 0.1975)], 9)
    inside = [(max(r - 0.0016, 0.0), z - 0.0016 * min(1, max(0, (z - 0.13) / 0.05))) for r, z in shell[::-1]]
    m.low += [spun(np.vstack([shell, inside]), CLEAR, 128)]
    m.low += [spun(_line([(0.0125, 0.1945), (0.0120, 0.1965), (0.0080, 0.1975), (0.0062, 0.1990), (0.0080, 0.2005), (0.0104, 0.2030), (0.0112, 0.2080), (0.0113, 0.2130), (0.0108, 0.2180), (0.0090, 0.2220), (0.0060, 0.2240), (0.0066, 0.2250), (0.0040, 0.2264), (0.0, 0.2268)], 0.0005, 0.0014), ORMOLU, 84, lambda a, r, z: 0.0006 * (np.abs(np.sin(7 * a)) - 0.6) * np.interp(z, (0.2005, 0.2030, 0.2190, 0.2225), (0, 1, 1, 0)))]
    # The rose
    stem = curve([(0.0060, 0.0010, 0.0205), (0.0030, 0.0020, 0.0400), (-0.0010, 0.0024, 0.0620), (-0.0036, 0.0010, 0.0840), (-0.0040, 0.0, 0.1050)], 40)
    m.add(ROSE_GREEN, tube(stem, np.interp(np.linspace(0, 1, 40), (0, 0.85, 0.97, 1), (0.0021, 0.0017, 0.0024, 0.0050)), 10))
    for k, i in enumerate((6, 13, 18, 25, 31)):
        a = 2.4 * k
        m.add(THORN, moved(put(cylinder(0.0014, 0.0016, (0, 0, 0.0016), 8, 0.0001), (0, 0, 0), (math.cos(a), math.sin(a), 0.35)), stem[i] + 0.0016 * np.array([math.cos(a), math.sin(a), 0])))
    head = lambda mesh: moved(moved(mesh, lean=-0.10, roll=-0.22), (-0.0040, 0.0010, 0.1062))
    for colour, mesh in zip(PETALS, _rose(0.0215, 7, 3)):
        m.add(colour, head(mesh))
    m.add(ROSE_GREEN, *(head(moved(moved(_green(0.0150, 0.0042, 0.5), (0.0015, 0, 0.0), lean=0.35), yaw=k * math.tau / 5 + 0.3)) for k in range(5)))
    for i, a, long in ((14, 0.5, 0.034), (20, 3.5, 0.032), (27, 2.0, 0.026), (23, 5.2, 0.026)):
        way = np.array([math.cos(a), math.sin(a), 0.0])
        m.add(ROSE_GREEN, tube(curve([stem[i], stem[i] + 0.006 * way + (0, 0, 0.0045), stem[i] + 0.013 * way + (0, 0, 0.0065)], 8), 0.0009, 7))
        for t, size, start in ((0.0, 1.0, 0.013), (0.95, 0.72, 0.010), (-0.95, 0.72, 0.010)):
            m.add(ROSE_GREEN, moved(moved(_green(size * 0.72 * long, size * 0.44 * long, 0.12), lean=-0.10), stem[i] + start * way + (0, 0, 0.0058), yaw=a + t))
    t, s = np.linspace(0, 1, 10)[:, None], np.linspace(-1, 1, 9)[None]
    for k, (x, y, a) in enumerate(((0.0270, 0.0190, 0.7), (-0.0250, 0.0240, 2.6), (-0.0120, -0.0300, 4.4), (0.0310, -0.0120, 5.6))):
        half = 0.0078 * np.sin(math.pi * np.clip(0.08 + 0.80 * t, 0, 1)) ** 0.6
        petal = net(np.dstack(np.broadcast_arrays(0.0165 * (t - 0.5), half * s, 0.0008 + 0.0042 * (s * s) * (1 - 0.4 * t) + 0.0040 * (t - 0.4) ** 2 * 4)))
        m.add(PETALS[k % 2], moved(_both(petal), (x, y, 0.0220), yaw=a))
    return m.parts


def mantel_clock() -> Model:
    """Black marble and red pillars, gilded mounts, white enamel, and a small sun that swings."""
    m = Whole()
    for x, y, line in ((0.100, 0.044, [(0.0010, 0.0), (0.0, 0.0010), (0.0, 0.0130), (0.0012, 0.0165), (0.0050, 0.0190), (0.0060, 0.0200)]), (0.088, 0.038, [(0.0, 0.0200), (0.0, 0.0285), (0.0014, 0.0310), (0.0050, 0.0320)])):
        m.add(BELGIAN, loft([[(*p, z) for p in _round_rectangle(x - i, y - i, 0.0015, 3)] for i, z in line]), block((x - line[-1][0], y - line[-1][0], 0.0010), (0, 0, line[-1][1] - 0.0010)))
    m.box(BELGIAN, -0.062, 0.062, -0.032, 0.032, 0.032, 0.136)
    a = np.linspace(0, math.pi, 49)
    arch = lambda r, y: np.column_stack([r * np.cos(a), np.full(49, y), 0.136 + r * np.sin(a)])
    m.low += [skin([arch(0.062, 0.032), arch(0.062, 0.0), arch(0.062, -0.032)], BELGIAN, False)]
    m.add(BELGIAN, moved(tiled([arch(0.062, 0)[:, [0, 2]]]), (0, 0.032, 0)), moved(tiled([arch(0.062, 0)[::-1, [0, 2]]]), (0, -0.032, 0)))
    m.add(ORMOLU, moved(edging(arch(0.0590, 0)[:, [0, 2]], [(-0.0016, 0.0), (-0.0016, 0.0012), (0.0, 0.0020), (0.0016, 0.0012), (0.0016, 0.0)]), (0, 0.0320, 0)))
    m.add(ORMOLU, *(loft([[(*p, z) for p in _round_rectangle(x + o, y + o, 0.002, 3)] for o, z in ((-0.001, z0), (0.0006, z0 + 0.0003), (0.0010, z0 + 0.0011), (0.0006, z0 + 0.0019), (-0.001, z0 + 0.0022))]) for x, y, z0 in ((0.0945, 0.0385, 0.0190), (0.0835, 0.0335, 0.0312), (0.0622, 0.0322, 0.1335))))
    # Pillars
    base = [(0.0, 0.0), (0.0112, 0.0), (0.0112, 0.0024), (0.0094, 0.0030), (0.0100, 0.0044), (0.0094, 0.0058), (0.0080, 0.0064), (0.0084, 0.0076), (0.0072, 0.0086)]
    top = [(0.0072, 0.0), (0.0084, 0.0006), (0.0076, 0.0016), (0.0082, 0.0050), (0.0104, 0.0078), (0.0104, 0.0090), (0.0112, 0.0094), (0.0112, 0.0112), (0.0, 0.0112)]
    urn = [(0.0040, 0.0), (0.0052, 0.0010), (0.0040, 0.0024), (0.0076, 0.0072), (0.0082, 0.0104), (0.0060, 0.0130), (0.0046, 0.0140), (0.0056, 0.0150), (0.0036, 0.0170), (0.0014, 0.0196), (0.0, 0.0200)]
    for s in (1, -1):
        at = (s * 0.074, 0.010, 0)
        m.add(ROSSO, moved(full([(0.0076, 0.0390), (0.0078, 0.0700), (0.0068, 0.1150)], True, 48), at))
        m.add(ORMOLU, *(moved(full(_line(line, 0.0003), False, 48), (at[0], at[1], z)) for line, z in ((base, 0.0320), (top, 0.1135), (urn, 0.1245))))
        m.add(ORMOLU, moved(_wreath(0.0078, 0.1165, 7, 0.0072, 0.0048, 0.0014, 0.30), at))
        m.add(ORMOLU, moved(foliage(0.030, 0.013, 0.0012), (s * 0.040, 0.0380, 0.0215)))
        m.add(ORMOLU, moved(foliage(0.030, 0.026, 0.0012), (s * 0.040, 0.0320, 0.0440)))
    # Its face: enamel, numbers, and hands of blued steel. Glass over it would keep the light away from them
    face = lambda mesh, y=0.0: moved(mesh, (0, y, 0.136), roll=-ACROSS)
    m.add(ENAMEL, face(full([(0.0440, 0.0), (0.0440, 0.0012), (0.0150, 0.0020), (0.0140, 0.0014)], False, 72), 0.0320))
    b = np.arange(60) * math.tau / 60
    m.add(ENGRAVED, *(moved(block((0.0009 if k % 5 == 0 else 0.0003, 0.0002, 0.0010)), (0.0412 * math.sin(t), 0.0336, 0.136 + 0.0412 * math.cos(t)), lean=t) for k, t in enumerate(b)))
    for k, word in enumerate(("XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI")):
        m.add(ENGRAVED, moved(scaled(writing(word, 0.0072, (0, 0, 0.0300)), (0.75, 1, 1)), (0, 0.0338, 0.136), lean=-k * math.tau / 12))
    m.add(ORMOLU, face(full(_line([(0.0, 0.0), (0.0148, 0.0), (0.0148, 0.0006), (0.0132, 0.0011), (0.0, 0.0011)], 0.0002), False, 60), 0.0334), face(tuple(rope(0.0142, 0.0005, 50, ORMOLU, 0.0010).mesh), 0.0334))
    m.low += [Part(face(p.mesh, 0.0318), p.colour) for p in (spun(_line([(0.0432, 0.0), (0.0480, 0.0), (0.0490, 0.0012), (0.0490, 0.0030), (0.0474, 0.0050), (0.0455, 0.0056), (0.0440, 0.0048), (0.0428, 0.0030)], 0.0004), ORMOLU, 96), rope(0.0474, 0.0009, 64, ORMOLU, 0.0050))]
    pointer = lambda long: [(-0.0006, -0.008), (0.0006, -0.008), (0.0009, 0.0), (0.0006, 0.45 * long), (0.0024, 0.58 * long), (0.0006, 0.72 * long), (0.0, long), (-0.0006, 0.72 * long), (-0.0024, 0.58 * long), (-0.0006, 0.45 * long), (-0.0009, 0.0)]
    for long, turn, y in ((0.0370, 0.92, 0.0368), (0.0250, -0.97, 0.0360)):  # nine minutes to two
        m.add(BLUED, moved(upright(pointer(long), 0.0002), (0, y, 0.136), lean=turn))
    m.add(ORMOLU, face(full([(0.0022, 0.0), (0.0022, 0.0008), (0.0012, 0.0014)], False, 24), 0.0366))
    # The lid over its works at the back, with holes for the key
    behind = lambda mesh: moved(mesh, (0, -0.0318, 0.136), roll=ACROSS)
    m.add(OLD_BRASS, behind(full(_line([(0.0, 0.0), (0.0425, 0.0), (0.0425, 0.0012), (0.0405, 0.0024), (0.0375, 0.0020), (0.0, 0.0020)], 0.0004), False, 72)), behind(moved(full([(0.0030, 0.0), (0.0034, 0.0012), (0.0022, 0.0020)], False, 20), (0.0340, 0, 0.0016))))
    m.add(BLACK, *(behind(cylinder(0.0024, 0.0002, (x, -0.0120, 0.0021), 20)) for x in (-0.0110, 0.0110)))
    m.add(ENGRAVED, moved(moved(writing("PARIS", 0.0060, (0, 0, 0)), (0, 0.0340, 0.1500)), yaw=math.pi))
    # The window for the pendulum
    low = lambda mesh, y=0.0: moved(mesh, (0, y, 0.0620), roll=-ACROSS)
    m.add(BLACK, low(cylinder(0.0170, 0.0003, sides=48), 0.0322))
    m.add(ORMOLU, *(low(p.mesh, 0.0318) for p in (spun(_line([(0.0160, 0.0004), (0.0192, 0.0004), (0.0198, 0.0016), (0.0186, 0.0032), (0.0172, 0.0034), (0.0160, 0.0020)], 0.0003), ORMOLU, 72), rope(0.0182, 0.0007, 36, ORMOLU, 0.0032))))
    m.add(JEWEL, moved(block((0.0004, 0.0003, 0.0120), (0.0020, 0.0330, 0.0680))), moved(full([(0.0078, 0.0), (0.0074, 0.0008), (0.0030, 0.0013)], False, 36), (0.0040, 0.0326, 0.0580), roll=-ACROSS))
    m.add(JEWEL, *(moved(prism([(-0.0010, 0.0072), (0.0010, 0.0072), (0.0, 0.0108)], 0.0, 0.0007), (0.0040, 0.0326, 0.0580), roll=-ACROSS, lean=k * math.tau / 12) for k in range(12)))
    # What it is carried by
    grip = curve([(-0.0300, 0, 0.1880), (-0.0318, 0, 0.2060), (-0.0290, 0, 0.2190), (-0.0200, 0, 0.2255), (0, 0, 0.2262), (0.0200, 0, 0.2255), (0.0290, 0, 0.2190), (0.0318, 0, 0.2060), (0.0300, 0, 0.1880)], 60)
    m.add(ORMOLU, tube(grip, np.interp(np.linspace(0, 1, 60), (0, 0.10, 0.26, 0.34, 0.37, 0.5, 0.63, 0.66, 0.74, 0.90, 1), (0.0070, 0.0048, 0.0056, 0.0052, 0.0072, 0.0078, 0.0072, 0.0052, 0.0056, 0.0048, 0.0070)), 16))
    m.add(ORMOLU, *(moved(_wreath(0.0040, 0.0, 5, 0.0150, 0.0070, 0.0022, 0.25), (s * 0.0300, 0, 0.1885)) for s in (1, -1)), *(moved(full(_line([(0.0, 0.0), (0.0105, 0.0), (0.0110, 0.0012), (0.0085, 0.0024), (0.0078, 0.0040), (0.0, 0.0044)], 0.0003), False, 36), (s * 0.0300, 0, 0.1860)) for s in (1, -1)))
    return m.parts


def chocolate_pot() -> Model:
    """China with a bunch of tulips on both sides, from the photograph of an old jug, and gilding that has worn a little."""
    jug = scan("jug_01", back=False, tint="cdc7b8")
    if not scanned(jug):
        return []
    m, (mesh, colour) = Whole(), jug[0]
    china = colour._replace(rough=0.10, coat=0.6)
    v, f = np.asarray(mesh[0]), np.asarray(mesh[1])
    white = mesh.uv[v[:, 0].argmax()]  # its handle has no painting

    def plain(part: Part) -> Part:
        return Part(Skin(part.mesh[0], part.mesh[1], np.broadcast_to(white, part.mesh.uv.shape), part.mesh.normals), china._replace(lay="own"))

    body = smooth([(0.030, 0.0), (0.033, 0.006), (0.041, 0.030), (0.043, 0.062), (0.035, 0.108), (0.0285, 0.138), (0.0285, 0.160)], 8)
    m.low += [plain(spun(np.vstack([[(0.0, 0.0022), (0.0262, 0.0020), (0.0270, 0.0002)], body, [(0.0272, 0.1606), (0.0262, 0.1600), (0.0258, 0.1500)]]), china, 96))]
    m.low += [plain(spun(smooth([(0.0305, 0.1604), (0.0300, 0.1630), (0.0275, 0.1672), (0.0190, 0.1712), (0.0100, 0.1742), (0.0060, 0.1775)], 6), china, 96))]
    for s in (1, -1):  # what has the painting on it, bent onto the pot
        near = f[(mesh.normals[f][:, :, 1] * s > 0.15).all(axis=1) & (v[f][:, :, 1] * s > 0.02).all(axis=1)]  # not the inside of its other wall
        corners, uv = v[near], mesh.uv[near]
        for _ in range(2):
            mid = lambda x: np.concatenate([np.stack(t, axis=1) for x0, x1, x2 in [x.transpose(1, 0, 2)] for a, b, c in [((x0 + x1) / 2, (x1 + x2) / 2, (x2 + x0) / 2)] for t in ((x0, a, c), (a, x1, b), (c, b, x2), (a, b, c))])
            corners, uv = mid(corners), mid(uv)
        p = np.column_stack([0.36 * (corners[..., 0].ravel() + 0.023), np.zeros(corners[..., 0].size), 0.060 + 0.36 * (corners[..., 2].ravel() - 0.088)])
        keep = ((np.abs(p[:, 0]) < 0.0240) & (np.abs(p[:, 2] - 0.0585) < 0.0310)).reshape(-1, 3).all(axis=1)
        r = np.interp(p[:, 2], body[:, 1], body[:, 0])
        p[:, 1] = s * np.sqrt(np.maximum(r**2 - p[:, 0] ** 2, 0))
        slope = np.gradient(body[:, 0], body[:, 1])
        out = np.column_stack([p[:, 0] / r, p[:, 1] / r, -np.interp(p[:, 2], body[:, 1], slope)])
        out /= np.linalg.norm(out, axis=1, keepdims=True)
        m.low += [Part(Skin(p + 0.00025 * out, np.arange(len(p)).reshape(-1, 3)[keep], uv.reshape(-1, 2), out), china._replace(lay="own"))]
    a = np.arange(28) * math.tau / 28
    path = curve([(0.0330, 0, 0.0640), (0.0480, 0, 0.0700), (0.0590, 0, 0.0840), (0.0655, 0, 0.1090), (0.0700, 0, 0.1240), (0.0800, 0, 0.1370)], 40)
    along = np.gradient(path, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    t = np.linspace(0, 1, 40)
    tall, wide = np.interp(t, (0, 0.25, 0.6, 0.9, 1), (0.0165, 0.0120, 0.0080, 0.0068, 0.0076)), np.interp(t, (0, 0.25, 0.6, 0.9, 1), (0.0120, 0.0095, 0.0070, 0.0060, 0.0064))
    rows = [p + h * np.cos(a)[:, None] * np.cross((0, 1.0, 0), w) + b * np.sin(a)[:, None] * (0, 1.0, 0) for p, w, h, b in zip(path, along, tall, wide)]
    rows += [path[-1] + 0.80 * (rows[-1] - path[-1]), path[-3] + 0.66 * (rows[-3] - path[-3])]
    m.low += [plain(skin(rows, china))]
    m.low += [skin([path[-3] + 1.03 * (rows[37] - path[-3]), path[-1] + 1.04 * (rows[39] - path[-1]), path[-1] + 0.84 * (rows[39] - path[-1])], JEWEL)]
    # Gilding, and a band of wine red
    m.low += [spun([(r + 0.0004, z) for r, z in body if 0.1055 < z < 0.1350], WINE_GLAZE, 96)]
    m.low += [spun(_line([(r - 0.001, z - 0.0009), (r + 0.0010, z - 0.0005), (r + 0.0011, z + 0.0004), (r - 0.001, z + 0.0009)], 0.0002), JEWEL, 96) for r, z in ((0.0330, 0.0056), (0.0355, 0.1056), (0.0343, 0.1086), (0.0290, 0.1348), (0.0286, 0.1590), (0.0300, 0.1628), (0.0191, 0.1712))]
    m.add(JEWEL, *(moved(moved(_leaf(0.0100, 0.0034, 0.0005, 0.0), (0, 0.0336, 0.1165), roll=0.27, lean=lean), yaw=(k + 0.5) * math.tau / 16) for k in range(16) for lean in (-0.5, 0.0, 0.5)))
    m.low += [spun(_line([(0.0052, 0.1770), (0.0074, 0.1788), (0.0088, 0.1822), (0.0084, 0.1856), (0.0060, 0.1884), (0.0030, 0.1900), (0.0, 0.1904)], 0.0004, 0.0009), JEWEL, 48, lambda a, r, z: 0.0005 * np.abs(np.sin(5 * a)) * np.clip((0.1895 - z) / 0.003, 0, 1))]
    ear = curve([(-0.0275, 0, 0.1420), (-0.0400, 0, 0.1470), (-0.0560, 0, 0.1440), (-0.0690, 0, 0.1290), (-0.0705, 0, 0.1060), (-0.0640, 0, 0.0830), (-0.0520, 0, 0.0680), (-0.0400, 0, 0.0610)], 48)
    m.add(JEWEL, tube(ear, np.interp(np.linspace(0, 1, 48), (0, 0.08, 0.3, 0.7, 0.93, 1), (0.0066, 0.0045, 0.0053, 0.0047, 0.0042, 0.0062)), 16))
    m.add(JEWEL, moved(moved(_leaf(0.0220, 0.0100, 0.0030, 0.25), roll=0.75), (-0.0520, 0, 0.1475), yaw=ACROSS), tube(curve([(-0.0620, 0, 0.0830), (-0.0700, 0, 0.0760), (-0.0740, 0, 0.0800), (-0.0715, 0, 0.0850)], 14), np.linspace(0.0034, 0.0016, 14), 10))
    return m.parts


def skull_candle() -> Model:
    """A small skull of old bone, on which one candle after another has burnt down."""
    m = Whole()

    def head(p, carved=True):
        q = np.abs(p) * np.float32((1, 0, 0)) + p * np.float32((0, 1, 1))
        balls = [((0, -9, 68), (42.5, 49, 40)), ((0, -24, 57), (36, 32, 32)), ((0, 25, 60), (33, 24, 23)), ((0, 33, 40), (19, 17, 17)), ((0, 31, 32), (19, 17, 7)), ((26.5, 29, 46), (9.5, 10, 7.5)), ((0, 34, 11), (15, 14, 9.5)), ((0, 31, 14), (17.5, 15.5, 6))]
        rods = [((27, 28, 46), (38.5, -6, 48), 3.6, 3.2), ((27, 10, 14), (33.5, -8, 42), 6.0, 5.0), ((8, 34, 11), (27, 10, 13), 7.5, 7.0), ((3, 45, 69), (24, 38, 71), 4.8, 3.4), ((24, 38, 71), (30, 29, 58), 3.4, 3.4), ((0, 46, 62), (0, 53, 53), 4.6, 3.0)]
        d = lumps(q, balls, rods, 3.2)
        d = d + 0.35 * np.sin(p[:, 0] / 5.1 + 1.0) * np.sin(p[:, 1] / 6.3) * np.sin(p[:, 2] / 4.7)
        if not carved:
            return d
        holes = [((16.6, 45, 57.5), (11.2, 17, 9.6)), ((3.1, 52, 43), (3.2, 13, 6.0)), ((0, 53, 48), (3.2, 12, 5.5)), ((49, 16, 60), (13, 21, 17)), ((36, 14, 30), (15, 16, 11))]
        return np.maximum(np.maximum(d, 1.8 - lumps(q, holes, (), 1.6)), 0.4 - p[:, 2])

    bone = cast(head, (-46, -60, 0), (46, 58, 110), 1.25)

    def deep(mesh, limit):  # how far a place in its eyes and its nose lies behind the rest of the face
        p = np.float32(1000 * np.asarray(mesh[0]))
        return np.where((np.abs(p[:, 0]) < 31) & (p[:, 1] > 12) & (p[:, 2] > 33), -head(p, False), 0) - limit

    outer, rest = parted(bone, deep(bone, 2.4))
    m.low += aged(outer, OLD_BONE, (0.035, 0.11))
    middle, inner = parted(rest, deep(rest, 6.0))
    m.low += [*laid(middle, OLD_BONE[1]), *laid(inner, OLD_BONE[2])]
    rng = np.random.default_rng(13)
    for low, high, count, tall in ((21.0, 28.8, 6, 7.6), (14.6, 21.2, 6, 6.6)):  # the upper teeth, and the lower ones
        for k in range(-count, count):
            if k == 3 and low > 20:  # one was lost
                continue
            f = (k + 0.5) * 0.232
            half, up = 1.85 if abs(k + 0.5) < 2 else 2.15, 1 if low > 20 else -1
            at = np.array([18.2 * math.sin(f), 29.0 + 18.2 * math.cos(f) + 0.7 * up, (low + high) / 2 + rng.normal(0, 0.35)]) + rng.normal(0, 0.2, 3)
            rows = [[(*p, z * up) for p in _round_rectangle(w * half, d, 0.75 * min(w * half, d), 4)] for w, d, z in ((0.62, 1.5, tall / 2 + 1), (0.80, 1.9, 0.22 * tall), (0.97, 2.0, -0.12 * tall), (1.0, 1.8, -0.34 * tall), (0.93, 1.3, -0.47 * tall), (0.70, 0.7, -0.5 * tall))]
            m.add(TOOTH, moved(scaled(swept(rows[::-1] if up > 0 else rows), 0.001), at / 1000, yaw=-1.05 * f + rng.normal(0, 0.06), roll=rng.normal(0, 0.05), lean=rng.normal(0, 0.03)))

    def on(way):
        """The place on the bone that lies that way from its middle."""
        way = np.asarray(way, dtype=np.float32)
        way = way / np.linalg.norm(way, axis=-1, keepdims=True)
        near, far = np.zeros(len(way)), np.full(len(way), 75.0)
        for _ in range(22):
            half = (near + far) / 2
            inside = head(np.float32((0, -6, 64)) + way * np.float32(half)[:, None]) < 0
            near, far = np.where(inside, half, near), np.where(inside, far, half)
        return np.array((0, -6, 64)) + way * near[:, None]

    t = np.linspace(-1, 1, 200)
    wild = lambda k: 0.016 * np.sin(67 * t + k) + 0.012 * np.sin(109 * t + 2 * k) + 0.014 * np.sin(23 * t + 3 * k)  # how the bones of a skull grow into each other
    seams = [np.column_stack([t * 1.05, 0.30 + wild(0.4), 0.95 - 0.45 * np.abs(t)]), np.column_stack([wild(1.7), -0.30 - 0.62 * t, 0.98 - 0.38 * np.abs(t + 0.1)])]
    m.add(OLD_BONE[1], *(strands([on(line) / 1000], 0.00028) for line in seams))
    m.add(OLD_BONE[2], strands([on(np.column_stack([0.42 + 0.10 * t + 0.03 * np.sin(9 * t) + 0.3 * wild(2.0), 0.72 - 0.10 * t, 0.42 + 0.26 * t])) / 1000], 0.00022))
    # Wax that ran down over it, and the candle that burns now
    runs, ends = [], []
    for a, long in ((0.35, 0.72), (1.02, 1.02), (1.62, 0.80), (2.20, 1.12), (2.95, 0.70), (3.70, 1.05), (4.45, 0.62), (5.05, 0.95), (5.75, 0.78)):
        t = np.linspace(0.26, long, 7)
        p = on(np.column_stack([np.sin(t) * np.cos(a + 0.12 * np.sin(5 * t)), np.sin(t) * np.sin(a + 0.12 * np.sin(5 * t)), np.cos(t)]))
        wide = rng.uniform(1.7, 2.5)
        runs += [(p[i], p[i + 1], wide * (1.35 - 0.10 * i), wide * (1.25 - 0.10 * i)) for i in range(6)]
        ends.append((p[-1] - (0, 0, 1.0), (1.35 * wide, 1.35 * wide, 1.9 * wide)))
    sides = [((12.9 * math.cos(a), -4 + 12.9 * math.sin(a), top), (14.2 * math.cos(a + 0.1), -4 + 14.2 * math.sin(a + 0.1), 107), 1.2, 2.3) for a, top in ((0.55, 149), (1.45, 131), (1.75, 150), (3.30, 148), (4.70, 139))]

    def wax(p):
        q = p - np.float32((0, -4, 0))
        round_ = np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2)
        candle = np.maximum(round_ - 13.6 - 0.25 * np.sin(p[:, 2] / 4), p[:, 2] - 151.5)
        candle = np.maximum(candle, 98 - p[:, 2])
        hollow = np.sqrt(round_**2 + (1.25 * (p[:, 2] - 159)) ** 2 + 1e-6) - 12.5  # where it has melted
        rest = lumps(p, [((0, -5, 105.5), (24, 25, 5.2)), *ends], [*runs, *sides], 1.8)
        return np.maximum(-np.log(np.exp(-candle / 1.2) + np.exp(-rest / 1.2)) * 1.2, -hollow)

    m.low += laid(cast(wax, (-50, -56, 40), (50, 56, 154), 1.2), CANDLE_WAX)
    m.add(BLACK, tube([(0, -0.004, 0.1475), (0.0004, -0.004, 0.1530), (0.0014, -0.0038, 0.1575)], [0.0010, 0.0010, 0.0007], 8))
    m.low += flame(0.0010, -0.004, 0.1555, 0.024)
    return m.parts


def porcelain_cat() -> Model:
    """A scanned cat of stone, glazed white, with the blue flowers of an old vase all over its coat."""
    cat, vase = scan("concrete_cat_statue", (None, None, 0.1715), back=False, tint="dbd7cd", rough=0.10, coat=0.9), scan("antique_ceramic_vase_01", back=False)
    if not scanned(cat) or not scanned(vase):
        return []
    m, mesh, china = Whole(), cat[0].mesh, vase[0].colour._replace(rough=0.08, lay="own")
    v, f = np.array(mesh[0], dtype=float), np.asarray(mesh[1])
    up = v[:, 2] / 0.136
    v = np.column_stack([v[:, 0] + 0.0065 * up, 0.70 * v[:, 1] - 0.027 * up, v[:, 2]])
    n = np.asarray(mesh.normals) * (1, 1 / 0.70, 1)
    n = n / np.linalg.norm(n, axis=1, keepdims=True)
    glazed = Skin(v, f, mesh.uv, n)
    collar = lambda w: w[:, 2] + 0.30 * w[:, 1] - 0.1110
    coat = parted(glazed, collar(v))[0]
    w, faces = np.asarray(coat[0]), np.asarray(coat[1])
    way = np.abs(coat.normals[faces].sum(axis=1))[:, :2].argmax(axis=1)
    for k in (0, 1):  # the photograph of the vase, laid on from four sides
        used, inner = np.unique(faces[way == k], return_inverse=True)
        uv = np.column_stack([0.115 + 1.7 * w[used][:, 2], (0.05, 0.40)[k] + 1.7 * (w[used][:, 1 - k] + 0.06)])
        m.low.append(Part(Skin(w[used], inner.reshape(-1, 3), uv, coat.normals[used]), china))
    own = f[collar(v[f].mean(axis=1)) > -0.002]  # its head keeps its own photograph, for the eyes
    m.add(cat[0].colour._replace(bump=0.35), Skin(v, own, mesh.uv, n))
    above = parted(glazed, collar(v) + 0.0016)[1]
    band = parted(above, collar(np.asarray(above[0])) - 0.0016)[0]
    ring_ = np.asarray(band[0]) + 0.0007 * band.normals
    m.low += laid(Skin(ring_, band[1], band.uv, band.normals), JEWEL)
    front = ring_[ring_[:, 1].argmax()]
    m.add(JEWEL, moved(full(_line([(0.0, -0.0050), (0.0030, -0.0045), (0.0047, -0.0020), (0.0050, 0.0), (0.0047, 0.0020), (0.0030, 0.0042), (0.0, 0.0050)], 0.0006), False, 32), front + (0, 0.0042, -0.0042)), moved(ring(0.0051, 0.0004, sides=32, around=8), front + (0, 0.0042, -0.0042)), moved(ring(0.0015, 0.0004, sides=14, around=6), front + (0, 0.0030, 0.0014), roll=ACROSS))
    m.add(BLACK, block((0.0003, 0.0040, 0.0008), front + (0, 0.0052, -0.0082)))
    return m.parts


def candelabrum() -> Model:
    """A scanned one, of silver, on a wider foot, with three candles of different length."""
    metal = [p for p in scan("brass_candleholders", (None, None, 0.34), only="brass_candleholder_02", back=False, tint="b7b3a8", rough=0.27, metal=1.0) if "candles" not in p.colour.stuff and "flame" not in p.colour.stuff]
    if not metal or not scanned(metal):
        return []
    m = Whole()
    for mesh, colour in metal:
        v = np.array(mesh[0], dtype=float)
        x, y, z = v.T
        wide = np.interp(z, (0.0, 0.012, 0.045), (1.355, 1.28, 1.0))
        v = np.column_stack([x * wide * np.where(z > 0.09, 0.898, 1), y * wide, np.where(np.abs(x) > 0.024, 0.945 * z, np.interp(z, (0, 0.17, 0.2205), (0, 0.1607, 0.2320)))])
        m.add(colour, Skin(v, mesh[1], mesh.uv, mesh.normals))
    for x, z, high in ((0.079, 0.1928, 0.0532), (-0.079, 0.1928, 0.0512), (0.0, 0.2306, 0.0754)):
        m.candle(x, 0, z, high, 0.0105, False)
    return m.parts


def stuffed_raven() -> Model:
    """Every feather by itself, eyes of glass, a branch with its bark, and a board with a little plate."""
    m, rng = Whole(), np.random.default_rng(1845)

    def flesh(p):
        q = np.abs(p) * np.float32((0, 1, 0)) + p * np.float32((1, 0, 1))
        return lumps(q, [((0, 0, 138), (38, 28.5, 31)), ((76, 0, 192), (22, 18.5, 18.5))], [((-46, 0, 112), (-8, 0, 134), 11, 24), ((-8, 0, 134), (30, 0, 158), 27, 26), ((30, 0, 158), (72, 0, 190), 24, 17.5), ((2, 12, 122), (5, 14, 98), 11, 4.5)], 5.0)

    body = cast(flesh, (-70, -40, 80), (105, 40, 220), 2.0)
    m.low += laid(body, RAVEN[0])
    v, n = np.asarray(body[0]), np.asarray(body.normals)

    def feathers(at, out, way, long, wide, colour, lift=0.16):
        """Many at once, lying down on a skin: their roots, how the skin looks there, where they point to."""
        out = out / np.linalg.norm(out, axis=1, keepdims=True)
        way = way - out * (way * out).sum(axis=1, keepdims=True)
        way = way / np.linalg.norm(way, axis=1, keepdims=True)
        side, t = np.cross(way, out), np.linspace(0, 1, 7)
        half = np.interp(t, (0, 0.15, 0.55, 0.85, 0.96, 1), (0.35, 0.75, 1.0, 0.80, 0.42, 0.08))
        s = np.linspace(-1, 1, 3)
        long, wide = (np.asarray(x)[:, None, None, None] for x in (long, wide))
        t, half, s = t[None, :, None, None], half[None, :, None, None], s[None, None, :, None]
        bend = lift * long * (t * 0.55 - 0.62 * t**2) + 0.10 * wide * (1 - s**2)
        p = at[:, None, None] + way[:, None, None] * long * t + side[:, None, None] * half * s * wide / 2 + out[:, None, None] * (bend + 0.0006)
        one = net(p[0])[1]
        m.add(colour, (p.reshape(-1, 3), (one[None] + 21 * np.arange(len(at))[:, None, None]).reshape(-1, 3)))

    back = np.array([-0.86, 0.0, -0.50])
    some = rng.permutation(len(v))
    some = some[v[some, 0] < 0.092][:2000]
    size = np.interp(v[some, 0], (-0.05, 0.02, 0.06, 0.09), (0.0200, 0.0165, 0.0095, 0.0050)) * rng.uniform(0.85, 1.15, len(some))
    for k, colour in enumerate(RAVEN):
        mine = some[k::3]
        way = back + rng.normal(0, 0.10, (len(mine), 3))
        feathers(v[mine], n[mine], way, size[k::3], 0.52 * size[k::3], colour)
    # Wings: long quills below, and rows of shorter ones over them
    for s in (1, -1):
        for row, (count, (x0, z0), (x1, z1), (tx0, tz0), (tx1, tz1), wide, out) in enumerate((
            (11, (0.026, 0.142), (0.000, 0.126), (-0.082, 0.098), (-0.044, 0.103), 0.0120, 0.0290),
            (10, (0.034, 0.156), (0.010, 0.128), (-0.058, 0.126), (-0.028, 0.104), 0.0125, 0.0305),
            (9, (0.038, 0.166), (0.022, 0.132), (-0.022, 0.146), (0.000, 0.113), 0.0120, 0.0312),
            (8, (0.042, 0.172), (0.034, 0.140), (0.006, 0.160), (0.018, 0.124), 0.0110, 0.0300))):
            for k in range(count):
                t = k / (count - 1)
                root = np.array([x0 + (x1 - x0) * t, z0 + (z1 - z0) * t])
                tip = np.array([tx0 + (tx1 - tx0) * t, tz0 + (tz1 - tz0) * t]) + rng.normal(0, 0.0012, 2)
                blade = _plume(root, tip, wide * rng.uniform(0.95, 1.05), out + 0.0009 * ((k * 7) % 3), 0.0025 * (1 - 2 * t), 0.0011, 0.0009, 11)
                y = blade[0][:, 1] - 0.10 * np.maximum(np.abs(blade[0][:, 0] - 0.004) - 0.020, 0) - 0.00012 * np.maximum(blade[0][:, 2] - 0.158, 0) * 1000
                blade = np.column_stack([blade[0][:, 0], s * y, blade[0][:, 2]]), blade[1][:, :: s]
                m.add(RAVEN[(k + row) % 3], blade)
    for k in range(9):  # the tail
        a = (k - 4) * 0.085
        quill = _plume((0.0, 0.0), (0.078 - 0.0016 * abs(k - 4) ** 1.6, 0.0), 0.0155, 0.0007 * ((k * 5) % 3), 0.0, 0.0012, 0.0, 11)
        quill = moved(moved(quill, roll=ACROSS, yaw=math.pi + a), lean=-0.42)
        m.add(RAVEN[k % 3], (quill[0] + (-0.044, 0.0012 * (k - 4), 0.1085), quill[1]))
        m.add(RAVEN[k % 3], (quill[0] + (-0.044, 0.0012 * (k - 4), 0.1075), quill[1][:, ::-1]))
    # Beak: both halves, with a hooked tip, and bristles over its root
    a = np.linspace(0, math.pi, 13)
    for top, low, sign in (((0.2000, 0.1995, 0.1975, 0.1935, 0.1860, 0.1810), (0.1872, 0.1870, 0.1862, 0.1850, 0.1822, 0.1805), 1), ((0.1868, 0.1866, 0.1858, 0.1846, 0.1828), (0.1790, 0.1792, 0.1800, 0.1815, 0.1826), -1)):
        x = np.array((0.088, 0.097, 0.108, 0.120, 0.131, 0.1355))[: len(top)] - (0.0 if sign > 0 else 0.0015)
        w = np.array((0.0095, 0.0085, 0.0068, 0.0046, 0.0022, 0.0004))[: len(top)] * (1.0 if sign > 0 else 0.86)
        g = np.linspace(0, len(x) - 1, 22)
        x, w, hi, lo = (np.interp(g, np.arange(len(c)), c) for c in (x, w, top, low))
        edge, far = (lo, hi) if sign > 0 else (hi, lo)
        rows = [np.vstack([np.column_stack([np.full(13, X), W * np.cos(a), E + (F - E) * np.sin(a) ** 0.75]), [(X, -0.6 * W, E), (X, 0.0, E), (X, 0.6 * W, E)]]) for X, W, E, F in zip(x, w, edge, far)]
        m.low += [skin(np.array(rows)[:, :: sign], HORN_BLACK)]
    hairs = 260
    b = rng.uniform(-1.7, 1.7, hairs)
    at = np.column_stack([rng.uniform(0.084, 0.092, hairs), 0.0103 * np.sin(b), 0.1874 + 0.0134 * np.cos(b)])
    m.add(RAVEN[0], blades(at, np.column_stack([np.ones(hairs), -0.14 * np.sin(b), -0.11 * np.cos(b)]) + rng.normal(0, 0.07, (hairs, 3)), rng.uniform(0.006, 0.016, hairs), rng, 0.00032))
    for s in (1, -1):
        eye = np.array([0.0840, s * 0.0168, 0.1965])
        look = (0.35, s * 1.0, 0.12)
        m.add(EYE, moved(ellipsoid((0.0034, 0.0034, 0.0034), rings=12, sides=20), eye))
        m.add(HORN_BLACK, put(ring(0.0033, 0.0007, sides=22, around=6), eye + 0.0011 * np.array(look), look))
        # Its legs, and toes that hold on to the branch
        m.add(HORN_BLACK, tube(curve([(0.0045, s * 0.0140, 0.1010), (0.0075, s * 0.0140, 0.0860), (0.0060, s * 0.0140, 0.0705)], 24), 0.0024 + 0.0003 * np.cos(np.arange(24) * 2.6), 10))
        for x, y, long in ((0.020, 0.0055, 1), (0.022, 0.0, 1), (0.020, -0.0055, 1), (-0.014, 0.0, -1)):
            toe = curve([(0.0060, s * 0.0140, 0.0720), (0.0060 + 0.5 * x, s * 0.0140 + 0.6 * y, 0.0745), (0.0060 + x, s * 0.0140 + y, 0.0690)], 16)
            m.add(HORN_BLACK, tube(toe, np.interp(np.linspace(0, 1, 16), (0, 0.3, 0.45, 0.6, 1), (0.0023, 0.0018, 0.0021, 0.0017, 0.0015)), 9))
            m.add(HORN_BLACK, tube(curve([toe[-1], toe[-1] + (0.0035 * long, 0, -0.0010), toe[-1] + (0.0048 * long, 0, -0.0056)], 8), np.linspace(0.0014, 0.0002, 8), 8))
    # The branch, the board and its plate
    way = curve([(-0.0370, 0.0040, 0.0165), (-0.0310, 0.0030, 0.0290), (-0.0200, 0.0, 0.0460), (0.0020, 0.0, 0.0605), (0.0340, -0.0040, 0.0650), (0.0580, -0.0020, 0.0790)], 60)
    along = np.gradient(way, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    b, r = np.arange(40) * math.tau / 40, np.interp(np.linspace(0, 1, 60), (0, 0.10, 0.5, 0.94, 1), (0.0150, 0.0118, 0.0092, 0.0056, 0.0050))
    knots = np.array([(0.35, 1.2, 0.35, 0.09), (0.62, 4.4, 0.30, 0.07), (0.80, 2.4, 0.25, 0.06)])
    rows = []
    for i, (p, w, q) in enumerate(zip(way, along, r)):
        one, two = np.array((0, 1.0, 0)), np.cross(w, (0, 1.0, 0))
        rough = 1 + 0.05 * np.sin(7 * b + 0.30 * i) + 0.05 * np.sin(13 * b - 0.17 * i) + 0.03 * np.sin(3 * b + 0.9 * i)
        for where, turn, high, wide in knots:
            rough = rough + high * np.exp(-(((i / 60 - where) / (0.5 * wide)) ** 2) - ((np.angle(np.exp(1j * (b - turn)))) / 0.45) ** 2)
        rows.append(p + (q * rough)[:, None] * (np.cos(b)[:, None] * one + np.sin(b)[:, None] * two))
    m.low += [skin(np.array(rows), BARK)]
    m.add(BEECH, put(cylinder(0.0048, 0.0004, sides=24), way[-1] + 0.0002 * along[-1], along[-1]))
    board = lambda i, z: [(-0.004 + (0.062 - i) * math.cos(t), (0.044 - i) * math.sin(t), z) for t in np.arange(96) * math.tau / 96]
    m.add(MAHOGANY, loft([board(*row) for row in ((0.0010, 0.0), (0.0, 0.0010), (0.0, 0.0065), (0.0012, 0.0080), (0.0030, 0.0086), (0.0034, 0.0098), (0.0030, 0.0125), (0.0046, 0.0152), (0.0074, 0.0170), (0.0110, 0.0180), (0.0430, 0.0181))]))
    m.add(MAHOGANY, moved(rounded_block((0.0200, 0.0016, 0.0062), 0.0012), (-0.004, 0.0428, 0.0090)))
    m.add(OLD_BRASS, moved(rounded_block((0.0180, 0.0006, 0.0048), 0.0006), (-0.004, 0.0446, 0.0090)), *(put(screw(0.0009, 0.0005), (-0.004 + s * 0.0162, 0.0452, 0.0090), (0, 1, 0)) for s in (1, -1)))
    m.add(ENGRAVED, writing("CORVUS CORAX", 0.0034, (-0.004, 0.0453, 0.0073)))
    return m.parts
