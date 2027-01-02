"""Original industrial lettering for the bay, machine plates and panel.

Coordinates are in hundredths of the cap height, from the lower left. Each
space-separated token gives an endpoint or a quadratic control and endpoint.
A slash starts another contour, for example the open center of a zero.
"""

from functools import cache

_OVAL = (
    "0,30 0,70 0,100,30,100 60,100,60,70 60,30 60,0,30,0 0,0,0,30 / "
    "16,30 16,70 16,85,30,85 44,85,44,70 44,30 44,15,30,15 16,15,16,30"
)
_BOWL = (
    "0,0 0,100 31,100 60,100,60,71 60,66 60,42,35,40 "
    "{leg} 16,40 16,0 / 16,55 30,55 44,55,44,68 44,71 44,85,30,85 16,85"
)
_OUTLINES = {
    " ": "",
    "-": "5,43 55,43 55,57 5,57",
    "0": _OVAL,
    "1": "7,67 7,84 29,100 42,100 42,15 59,15 59,0 6,0 6,15 25,15 25,80",
    "2": (
        "0,0 0,14 37,60 44,68,44,74 44,86,31,86 17,86,16,71 0,71 "
        "1,100,31,100 60,100,60,74 60,62,49,49 21,15 60,15 60,0"
    ),
    "4": "0,27 33,100 50,100 50,38 60,38 60,24 50,24 50,0 35,0 35,24 0,24 / 17,38 35,38 35,79",
    "5": (
        "1,27 17,27 18,14,31,14 44,14,44,31 44,34 44,50,31,50 23,50,17,43 "
        "3,43 5,100 57,100 57,85 19,85 18,61 25,65,33,65 "
        "60,65,60,34 60,30 60,0,31,0 2,0,1,27"
    ),
    "9": (
        "9,0 32,36 0,34,0,67 0,70 0,100,30,100 60,100,60,70 "
        "60,53,49,35 27,0 / 16,68 16,85,30,85 44,85,44,68 "
        "44,51,30,51 16,51,16,68"
    ),
    "A": "0,0 21,100 39,100 60,0 44,0 40,21 20,21 16,0 / 22,35 30,78 38,35",
    "C": (
        "60,31 60,0,30,0 0,0,0,30 0,70 0,100,30,100 60,100,60,69 "
        "44,69 44,85,30,85 16,85,16,70 16,30 16,15,30,15 44,15,44,31"
    ),
    "D": (
        "0,0 0,100 27,100 60,100,60,67 60,33 60,0,27,0 / "
        "16,15 27,15 44,15,44,33 44,67 44,85,27,85 16,85"
    ),
    "E": "3,0 3,100 58,100 58,85 19,85 19,58 53,58 53,43 19,43 19,15 58,15 58,0",
    "F": "3,0 3,100 58,100 58,85 19,85 19,57 53,57 53,42 19,42 19,0",
    "G": (
        "60,54 60,30 60,0,30,0 0,0,0,30 0,70 0,100,30,100 59,100,60,71 "
        "44,71 43,85,30,85 16,85,16,70 16,30 16,15,30,15 44,15,44,30 "
        "44,40 30,40 30,54"
    ),
    "I": "8,0 8,14 22,14 22,86 8,86 8,100 52,100 52,86 38,86 38,14 52,14 52,0",
    "L": "3,0 3,100 19,100 19,15 58,15 58,0",
    "M": "0,0 0,100 15,100 30,55 45,100 60,100 60,0 46,0 46,61 35,29 25,29 14,61 14,0",
    "N": "0,0 0,100 15,100 45,36 45,100 60,100 60,0 45,0 15,64 15,0",
    "O": _OVAL,
    "P": _BOWL.format(leg=""),
    "R": _BOWL.replace("60,42,35,40", "60,49,43,42").format(leg="60,0 43,0 27,40"),
    "S": (
        "0,28 16,28 17,14,30,14 44,14,44,28 44,37,33,41 18,47 "
        "1,54,1,73 1,100,30,100 58,100,59,73 43,73 42,86,30,86 "
        "17,86,17,73 17,64,27,60 41,54 60,47,60,28 60,0,30,0 1,0,0,28"
    ),
    "T": "0,85 0,100 60,100 60,85 38,85 38,0 22,0 22,85",
    "U": "0,100 16,100 16,30 16,15,30,15 44,15,44,30 44,100 60,100 60,30 60,0,30,0 0,0,0,30",
    "W": "0,100 13,100 17,37 25,78 35,78 43,37 47,100 60,100 51,0 38,0 30,42 22,0 9,0",
}


def _outline(path):
    points = []
    for token in path.split():
        coords = [int(v) for v in token.split(",")]
        x, y = coords[-2:]
        if len(coords) == 4:
            ax, ay = points[-1]
            cx, cy = coords[:2]
            for i in range(1, 9):
                t = i / 9
                s = 1 - t
                points.append(
                    (
                        s * s * ax + 2 * s * t * cx + t * t * x,
                        round(s * s * ay + 2 * s * t * cy + t * t * y, 2),
                    )
                )
        points.append((x, y))
    return points


@cache
def _faces(char):
    # Slice at each vertex height. Pairing edges left-to-right leaves clean
    # holes and disjoint faces, without overlapping coplanar brush strokes.
    edges = []
    for path in _OUTLINES[char].split("/"):
        ring = _outline(path)
        edges.extend((p, q) for p, q in zip(ring, ring[1:] + ring[:1]) if p[1] != q[1])
    levels = sorted({p[1] for edge in edges for p in edge})
    faces = []
    for i, low in enumerate(levels[:-1]):
        high = levels[i + 1]
        spans = []
        for (x, y), (u, v) in edges:
            if min(y, v) <= low and max(y, v) >= high:
                slope = (u - x) / (v - y)
                spans.append((x + (low - y) * slope, x + (high - y) * slope))
        spans.sort(key=sum)
        for (a, b), (c, d) in zip(spans[::2], spans[1::2]):
            poly = [(a, low)]
            if c - a > 1e-8:
                poly.append((c, low))
            poly.append((d, high))
            if d - b > 1e-8:
                poly.append((b, high))
            faces.append(poly)
    return faces


def ink_faces(text, height):
    """Yield counterclockwise triangles and quads centered on the label."""
    scale = height / 100
    for k, char in enumerate(text):
        offset = 80 * (k - (len(text) - 1) / 2) - 30
        for poly in _faces(char):
            yield [((x + offset) * scale, (y - 50) * scale) for x, y in poly]
