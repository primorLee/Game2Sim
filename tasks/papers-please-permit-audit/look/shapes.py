"""Shapes with soft edges, made in code. Each one is a list of corners with their normals and the place in the picture of the surface.

Lengths are in meters. The place in the picture counts in meters too, so a stone is as large on a pedestal as on a wall.
"""

import math

import numpy as np


class Shape:
    def __init__(self, wide):
        self.wide = wide  # how many meters the picture of the surface covers
        self.across = False  # turns the picture by a quarter, for planks that lie
        self.corners, self.normals, self.places, self.faces, self.count = [], [], [], [], 0  # pieces of the lists, as arrays, and the number of corners

    def face(self, points, normals=None, places=None, shift=(0.0, 0.0)):
        """Adds a flat face of three or four corners, counterclockwise as seen from outside."""
        points = [np.asarray(p, float) for p in points]
        flat = np.cross(points[1] - points[0], points[2] - points[0])
        size = np.linalg.norm(flat)
        if size < 1e-12:
            return
        flat = flat / size
        axis = int(np.argmax(np.abs(flat)))
        spots = []
        for i, p in enumerate(points):
            if places is None:  # the picture is laid on from the side that the face looks to. Up stays up on walls
                u, v = ((p[1], p[2]), (p[0], p[2]), (p[0], p[1]))[axis]
                u, v = (v, u) if self.across else (u, v)
                spots.append(((u + shift[0]) / self.wide, (v + shift[1]) / self.wide))
            else:
                spots.append((places[i][0] / self.wide, places[i][1] / self.wide))
        self.add(points, [flat] * len(points) if normals is None else normals, spots, [(0, i, i + 1) for i in range(1, len(points) - 1)])

    def add(self, corners, normals, places, faces):
        self.faces.append(np.asarray(faces, np.int32) + self.count)
        for known, more in ((self.corners, corners), (self.normals, normals), (self.places, places)):
            known.append(np.asarray(more, np.float32))
        self.count += len(corners)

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

    def skin(self, points, places=None, closed=False, flip=False):
        """A smooth surface through a grid of points, rows x columns x 3. `closed` joins the last column to the first. `places` gives the place in the picture of every point, in meters, and without it they follow the surface."""
        p = np.asarray(points, float)
        if closed:
            p = np.concatenate([p, p[:, :1]], axis=1)
        down, along = np.gradient(p, axis=0), np.gradient(p, axis=1)
        if closed:
            along[:, 0] = along[:, -1] = p[:, 1] - p[:, -2]
        normal = np.cross(along, down) * (-1 if flip else 1)
        normal /= np.maximum(np.linalg.norm(normal, axis=2, keepdims=True), 1e-12)
        if places is None:
            wide = np.linalg.norm(np.diff(p, axis=1), axis=2).max(axis=0)
            long = np.linalg.norm(np.diff(p, axis=0), axis=2).max(axis=1)
            u, v = np.concatenate([[0], np.cumsum(wide)]), np.concatenate([[0], np.cumsum(long)])
            places = np.stack(np.broadcast_arrays(u[None, :], v[:, None]), axis=2)
        rows, columns = p.shape[:2]
        i, j = (k.ravel() for k in np.meshgrid(np.arange(rows - 1), np.arange(columns - 1), indexing="ij"))
        a = i * columns + j
        b, c, d = a + 1, a + columns + 1, a + columns
        faces = np.concatenate([np.stack([a, c, b] if flip else [a, b, c], 1), np.stack([a, d, c] if flip else [a, c, d], 1)])
        self.add(p.reshape(-1, 3), normal.reshape(-1, 3), np.asarray(places, float).reshape(-1, 2) / self.wide, faces)

    def tube(self, path, radii, sides=14):
        """A limb or a cable: a round body along a path. `radii` has one number, or two for an oval, for each point."""
        path, rows = np.asarray(path, float), []
        ways = np.gradient(path, axis=0)
        side = None
        for at, way, r in zip(path, ways, radii):
            way = way / np.linalg.norm(way)
            if side is None:
                side = np.cross(way, (1.0, 0.05, 0.02) if abs(way[0]) < 0.9 else (0, 1.0, 0))
            side = side - (side @ way) * way  # carried along the path, so that the body does not twist where the path turns
            side /= np.linalg.norm(side)
            other = np.cross(way, side)
            a, b = (r, r) if np.ndim(r) == 0 else r
            rows.append([at + a * math.cos(t) * side + b * math.sin(t) * other for t in 2 * math.pi * np.arange(sides) / sides])
        self.skin(rows, closed=True)

    def add_to(self, spec, name):
        """Hands the shape to MuJoCo as a mesh."""
        import mujoco

        mesh = spec.add_mesh(name=name)
        mesh.inertia = mujoco.mjtMeshInertia.mjMESH_INERTIA_SHELL
        mesh.uservert, mesh.usernormal, mesh.usertexcoord = (np.concatenate(known).ravel() for known in (self.corners, self.normals, self.places))
        faces = np.concatenate(self.faces).ravel()
        mesh.userface = mesh.userfacenormal = mesh.userfacetexcoord = faces
        return mesh
