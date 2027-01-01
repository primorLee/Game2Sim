"""Shapes with soft edges, made in code. Each one is a list of corners with their normals and the place in the picture of the surface.

Lengths are in meters. The place in the picture counts in meters too, so a stone is as large on a pedestal as on a wall.
"""

import math

import numpy as np


class Shape:
    def __init__(self, wide):
        self.wide = wide  # how many meters the picture of the surface covers
        self.across = False  # turns the picture by a quarter, for planks that lie
        self.corners, self.normals, self.places, self.faces = [], [], [], []

    def face(self, points, normals=None, places=None, shift=(0.0, 0.0)):
        """Adds a flat face of three or four corners, counterclockwise as seen from outside."""
        points = [np.asarray(p, float) for p in points]
        flat = np.cross(points[1] - points[0], points[2] - points[0])
        size = np.linalg.norm(flat)
        if size < 1e-12:
            return
        flat = flat / size
        axis = int(np.argmax(np.abs(flat)))
        at = len(self.corners)
        for i, p in enumerate(points):
            self.corners.append(p)
            self.normals.append(flat if normals is None else normals[i])
            if places is None:  # the picture is laid on from the side that the face looks to. Up stays up on walls
                u, v = ((p[1], p[2]), (p[0], p[2]), (p[0], p[1]))[axis]
                u, v = (v, u) if self.across else (u, v)
                self.places.append(((u + shift[0]) / self.wide, (v + shift[1]) / self.wide))
            else:
                self.places.append((places[i][0] / self.wide, places[i][1] / self.wide))
        self.faces += [(at, at + i, at + i + 1) for i in range(1, len(points) - 1)]

    def block(self, middle, half, soft=0.008, shift=(0.0, 0.0), turn=0.0):
        """A box with its edges cut off."""
        half = np.asarray(half, float)
        soft = min(soft, 0.45 * half.min())
        c, s = math.cos(turn), math.sin(turn)
        put = lambda p: (middle[0] + c * p[0] - s * p[1], middle[1] + s * p[0] + c * p[1], middle[2] + p[2])
        inner = half - soft

        def corner(signs, axis):
            """The corner of the face that looks along `axis`, next to the corner of the box given by three signs."""
            return np.array([signs[k] * (half[k] if k == axis else inner[k]) for k in range(3)])

        for axis in range(3):
            a, b = (axis + 1) % 3, (axis + 2) % 3
            for sign in (-1, 1):
                ring = []
                for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    signs = [0, 0, 0]
                    signs[axis], signs[a], signs[b] = sign, p, q
                    ring.append(put(corner(signs, axis)))
                self.face(ring if sign > 0 else ring[::-1], shift=shift)
            for p in (-1, 1):  # the cut edge that runs along `axis`
                for q in (-1, 1):
                    low, high = [0, 0, 0], [0, 0, 0]
                    low[axis], high[axis] = -1, 1
                    low[a] = high[a] = p
                    low[b] = high[b] = q
                    ring = [put(corner(low, a)), put(corner(high, a)), put(corner(high, b)), put(corner(low, b))]
                    self.face(ring if p * q < 0 else ring[::-1], shift=shift)
        for signs in np.ndindex(2, 2, 2):
            signs = [2 * k - 1 for k in signs]
            ring = [put(corner(signs, axis)) for axis in range(3)]
            self.face(ring if np.prod(signs) > 0 else ring[::-1], shift=shift)

    def turned(self, middle, outline, sides=32, flutes=0, deep=0.0, lean=(0.0, 0.0)):
        """A turned body such as a column or a cap. `outline` holds radius and height from bottom to top."""
        rings = []
        for r, z in outline:
            ring = []
            for i in range(sides + 1):
                angle = 2 * math.pi * i / sides
                wave = 1.0 - deep * abs(math.sin(flutes * angle / 2)) if flutes else 1.0
                ring.append(np.array([middle[0] + lean[0] * z + r * wave * math.cos(angle), middle[1] + lean[1] * z + r * wave * math.sin(angle), middle[2] + z]))
            rings.append(ring)
        up = 0.0
        for (r0, z0), (r1, z1), low, high in zip(outline, outline[1:], rings, rings[1:]):
            step = math.hypot(r1 - r0, z1 - z0)
            around = 2 * math.pi * max(r0, r1)
            tilt = (r0 - r1) / step if step else 0.0
            for i in range(sides):
                normals = None
                if not flutes:
                    flat = math.sqrt(max(0.0, 1 - tilt**2)) * (1 if z1 >= z0 else -1)
                    both = [np.array([flat * math.cos(a), flat * math.sin(a), tilt]) for a in (2 * math.pi * i / sides, 2 * math.pi * (i + 1) / sides)]
                    normals = [both[0], both[1], both[1], both[0]]
                u0, u1 = around * i / sides, around * (i + 1) / sides
                points, places = [low[i], low[i + 1], high[i + 1], high[i]], [(u0, up), (u1, up), (u1, up + step), (u0, up + step)]
                if r0 < 1e-9:
                    points, places, normals = points[1:], places[1:], normals and normals[1:]
                elif r1 < 1e-9:
                    points, places, normals = points[:3], places[:3], normals and normals[:3]
                self.face(points, normals, places)
            up += step

    def stone(self, middle, size, dice):
        """A piece of rubble: a ball with flat sides that are knocked in by chance."""
        rows, sides = 5, 8
        bumps = dice.uniform(0.7, 1.05, (rows + 1, sides))
        stretch, turn = dice.uniform(0.6, 1.0, 3) * size, dice.uniform(0, 6.28)
        points = [[None] * sides for _ in range(rows + 1)]
        for row in range(rows + 1):
            for i in range(sides):
                a, b = math.pi * (row / rows - 0.5), 2 * math.pi * i / sides + turn
                far = bumps[row][0 if row in (0, rows) else i]
                points[row][i] = np.asarray(middle) + far * stretch * (math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a))
        for row in range(rows):
            for i in range(sides):
                j = (i + 1) % sides
                ring = [points[row][i], points[row][j], points[row + 1][j], points[row + 1][i]]
                self.face(ring[1:] if row == 0 else ring[:3] if row == rows - 1 else ring)

    def add_to(self, spec, name):
        """Hands the shape to MuJoCo as a mesh."""
        import mujoco

        mesh = spec.add_mesh(name=name)
        mesh.inertia = mujoco.mjtMeshInertia.mjMESH_INERTIA_SHELL
        mesh.uservert = np.asarray(self.corners).ravel()
        mesh.usernormal = np.asarray(self.normals).ravel()
        mesh.usertexcoord = np.asarray(self.places).ravel()
        faces = np.asarray(self.faces).ravel()
        mesh.userface = mesh.userfacenormal = mesh.userfacetexcoord = faces
        return mesh


def gem(half):
    """A cut stone that fills the box of its contact shape. The two sides for the fingers stay flat."""
    shape = Shape(1.0)
    x, y, z = half
    cut, table, girdle, foot = 0.006, 0.55, 0.45 * z, 0.35
    outline = lambda k, high: [(sx * (x * k - (cut * k if narrow else 0)), sy * (y * k - (0 if narrow else cut * k)), high)
                               for sx, sy, narrow in ((1, -1, False), (1, 1, False), (1, 1, True), (-1, 1, True), (-1, 1, False), (-1, -1, False), (-1, -1, True), (1, -1, True))]
    rings = [outline(foot, -z), outline(1.0, -girdle), outline(1.0, girdle), outline(table, z)]
    for low, high in zip(rings, rings[1:]):
        for i in range(8):
            j = (i + 1) % 8
            shape.face([low[i], low[j], high[j], high[i]])
    for ring, order in ((rings[-1], 1), (rings[0], -1)):
        shape.face([ring[0], ring[2], ring[4]][::order])
        shape.face([ring[0], ring[4], ring[6]][::order])
        for i in (0, 2, 4, 6):
            shape.face([ring[i], ring[i + 1], ring[(i + 2) % 8]][::order])
    return shape
