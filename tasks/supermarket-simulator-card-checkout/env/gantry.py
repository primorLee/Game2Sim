"""Counter-mounted XYZ frame, guides and moving stages, in metres."""
from env.shop import geom

METAL = ".57 .63 .65"
BLACK = ".06 .085 .11"
BLUE = ".09 .28 .31"
ORANGE = ".99 .42 .09"


def frame():
    parts = []
    for s in [-1, 1]:
        y = s * .267
        for x in (-.218, .218):
            parts.append(geom(x, y, .010, (.023, .022, .010), BLACK))
            parts.append(geom(x, y, .231, (.012, .013, .214), "steel"))
            for f in (-1, 1):
                parts.append(geom(x + .006*f, y - .0132, .231, (.0014, .0005, .215), BLACK))
            parts.append(geom(x, y, .43, (.019, .02, .019), BLUE))
        parts.append(geom(0, y, .453, (.257, .016, .016), METAL))
        parts.append(geom(0, y, .470, (.253, .008, .002), BLACK))
        parts.append(geom(0, y - .0161, .454, (.256, .001, .003), BLACK))
        parts.append(geom(-.266, y, .45, (.020, .023, .024), BLUE))
        parts.append(geom(.259, y, .45, (.009, .017, .018), BLACK))
        for x in (-.218, .218):
            parts.append(geom(x, y - .018, .45, (.011, .002, .011), ORANGE))
    return "".join(parts)


def bridge():
    parts = [geom(0, 0, .490, (.018, .29, .014), "steel"),
             geom(0, 0, .506, (.009, .279, .002), BLACK),
             geom(0, -.301, .49, (.023, .019, .021), BLUE),
             geom(0, .292, .49, (.017, .005, .014), BLACK)]
    for s in (-1, 1):
        parts.append(geom(0, s*.267, .475, (.025, .024, .009), BLACK))
        parts.append(geom(0, s*.267, .50, (.023, .026, .006), ORANGE))
    return "".join(parts)


def sled():
    # A sliding Z column is offset toward the operator to clear the Y rail.
    return (geom(0, 0, .521, (.031, .034, .013), BLUE) +
            geom(0, -.049, .49, (.025, .022, .043), BLACK) +
            geom(0, -.049, .451, (.026, .023, .004), ORANGE) +
            geom(0, -.016, .530, (.03, .051, .009), METAL))


def column():
    return (geom(0, -.049, .300, (.012, .011, .149), "steel") +
            geom(0, -.0602, .300, (.004, .0005, .149), BLACK) +
            geom(0, -.025, .154, (.018, .043, .008), BLUE) +
            geom(0, -.049, .451, (.016, .017, .006), BLACK) +
            geom(0, 0, .152, (.024, .011), BLACK, "cylinder"))
