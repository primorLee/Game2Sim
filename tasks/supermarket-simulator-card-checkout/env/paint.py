"""Surface markings only. Zero mass, with no collision masks."""
from env.layout import ROWS, DROP_X

INK = ".044 .099 .15"
MILK = ".97 .95 .84"
AQUA = ".05 .66 .54"
MANGO = ".99 .49 .11"


def stripe(x, y, z, w, h, color, depth=.0003):
    return (f'<geom class="paint" pos="{x} {y} {z}" size="{w/2} {h/2} {depth/2}" '
            f'rgba="{color} 1"/>')


def terminal(key):
    # Seven-segment lettering, laid flat on the real moving keys.
    glyphs = dict(zip("0123456789C", ["abcdef", "bc", "abged", "abgcd", "fgbc", "afgcd",
                                     "afgecd", "abc", "abcdefg", "abfgcd", "afed"]))
    if key == "OK":
        return "".join(stripe((i - 4)*.002, (abs(i - 3) - 2)*.002, .0031, .003, .003, MILK)
                       for i in range(9))
    parts = [(0, 2), (1, 1), (1, -1), (0, -2), (-1, -1), (-1, 1), (0, 0)]
    return "".join(stripe(x*.0045, y*.0045, .0031, .002 if x else .010,
                          .010 if x else .002, INK if key != "C" else MILK)
                   for (x, y), segment in zip(parts, "abcdefg") if segment in glyphs[key])


def carton():
    result = stripe(0, 0, -.0241, .029, .032, MILK)
    result += stripe(0, .010, -.02435, .024, .006, INK)
    for k in (0, 2, 3, 5, 8, 10, 11, 13, 14, 16):
        result += stripe((k - 8)*.0014, -.0055, -.02434, .00085, .011, INK)
    return result


def workstation():
    result = '<geom class="paint" material="rubber" pos="0 0 .0002" size=".204 .206 .00015"/>'
    for sign, color in [(1, AQUA), (-1, MANGO)]:
        result += stripe(-.149, sign*.095, .00045, .095, .18, ".225 .292 .32")
        result += stripe(-.192, sign*.095, .00075, .005, .18, color)
        result += stripe(.192, sign*.095, .00075, .005, .18, color)
    for y in ROWS:
        result += stripe(DROP_X, y, .00045, .070, .056, ".29 .37 .40")
        result += stripe(DROP_X, y, .00070, .065, .051, ".16 .215 .25")
        result += stripe(DROP_X, y, .00090, .018, .002, ".47 .55 .59")
        result += stripe(DROP_X, y, .00090, .002, .018, ".47 .55 .59")
    result += stripe(0, .103, .0061, .077, .075, ".17 .30 .34")
    result += stripe(0, .103, .0063, .066, .062, ".033 .074 .102")
    result += stripe(0, .103, .0066, .060, .003, "1 .17 .14")
    for s in (-1, 1):
        for t in (-1, 1):
            result += stripe(s*.024, .103+t*.027, .0065, .013, .002, MILK)
            result += stripe(s*.030, .103+t*.021, .0065, .002, .013, MILK)
    return result


def housing():
    return "".join(f'<geom class="paint" type="cylinder" size="{radius} {h}" '
                   f'pos="0 0 {z}" rgba="{rgb} 1"/>'
                   for z, radius, h, rgb in [(.083, .0378, .037, ".79 .84 .83"),
                                             (.041, .0379, .004, MANGO),
                                             (.125, .0379, .004, INK),
                                             (.144, .028, .007, ".48 .54 .56")])
