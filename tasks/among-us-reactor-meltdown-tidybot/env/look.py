"""How the ship looks. Nothing in here can be touched: the contact shapes are in env/scene.py and stay the same.

Group 0 holds what is below the cut at 1.38 m, and group 4 what is above it, with the ceiling. The view from
above leaves out group 4, like a doll's house. The cameras of the robots see both.
"""

import math
from functools import lru_cache

import numpy as np

from env import surfaces

CUT, TOP = 1.38, 2.5  # the height where the view from above cuts the walls, and the ceiling
LOW, HIGH = 0, 4  # the groups below and above the cut
GLOW = {"cyan": (0.10, 0.72, 0.95), "white": (1.0, 0.95, 0.86), "amber": (1.0, 0.45, 0.08), "green": (0.10, 0.95, 0.30), "red": (1.0, 0.07, 0.04)}
# name: (the surface, meters that one picture covers)
SURFACES = {
    "wall": (lambda: surfaces.painted((0.50, 0.56, 0.58), 1), 1.25),
    "lower": (lambda: surfaces.painted((0.17, 0.27, 0.31), 11, wear=1.5), 1.25),
    "orange wall": (lambda: surfaces.painted((0.66, 0.27, 0.07), 21, rows=1, wear=1.4), 0.9),
    "cream wall": (lambda: surfaces.painted((0.66, 0.63, 0.55), 31), 1.25),
    "orange": (lambda: surfaces.painted((0.72, 0.28, 0.05), 22, wear=1.2, plates=False), 0.6),
    "cream": (lambda: surfaces.painted((0.68, 0.65, 0.57), 32, wear=0.8, plates=False), 0.6),
    "blue": (lambda: surfaces.painted((0.17, 0.27, 0.31), 12, plates=False), 0.6),
    "ceiling": (lambda: surfaces.painted((0.34, 0.37, 0.39), 41), 1.25),
    "steel": (lambda: surfaces.metal(2), 0.5),
    "dark": (lambda: surfaces.metal(4, (0.17, 0.175, 0.185), 0.42), 0.5),
    "copper": (lambda: surfaces.metal(6, (0.72, 0.38, 0.22), 0.3), 0.5),
    "rubber": (lambda: surfaces.rubber(8), 0.4),
    "stripes": (lambda: surfaces.stripes(9), 0.45),
}


def turn_to(out):
    """Right, up, and out of a wall that looks along `out`, as somebody who faces this wall sees it."""
    out = np.array(out, float)
    up = np.array([0, 0, 1.0])
    return np.column_stack([np.cross(up, out), up, out])


class Frame:
    """A place on a wall. Its coordinates are meters to the right, up, and out of the wall."""

    def __init__(self, origin, out):
        self.origin, self.turn = np.array(origin, float), turn_to(out)

    def point(self, p):
        return self.origin + np.asarray(p, float) @ self.turn.T

    def direction(self, d):
        return np.asarray(d, float) @ self.turn.T


class Plain(Frame):
    def __init__(self, origin=(0, 0, 0)):
        self.origin, self.turn = np.array(origin, float), np.eye(3)


class Kit:
    """Collects triangles, and makes one mesh for each material, group, and body."""

    def __init__(self, spec, prefix=""):
        self.spec, self.parts, self.prefix = spec, {}, prefix

    def add(self, material, points, directions, uv, faces, group=LOW, body="world"):
        part = self.parts.setdefault((body, group, material), [[], [], [], [], 0])
        for store, value in zip(part, (points, directions, uv, np.asarray(faces) + part[4])):
            store.append(np.asarray(value))
        part[4] += len(points)

    def scale(self, material):
        return SURFACES[material][1] if material in SURFACES else 1.0

    def block(self, material, frame, low, high, soft=0.006, **where):
        """A box with soft edges, from one corner to the opposite one, in the coordinates of the frame."""
        low, high = np.minimum(low, high).astype(float), np.maximum(low, high).astype(float)
        soft = min(soft, 0.45 * (high - low).min())
        points, directions, uv, index = [], [], [], {}
        for axis in range(3):
            for end in (0, 1):
                for corner in range(8):
                    bits = [corner >> k & 1 for k in range(3)]
                    if bits[axis] != end:
                        continue
                    p = np.where(bits, high, low)
                    for k in range(3):
                        if k != axis:
                            p[k] += soft if bits[k] == 0 else -soft
                    index[axis, corner] = len(points)
                    points.append(p)
                    directions.append(np.eye(3)[axis] * (1 if end else -1))
                    a, b = [k for k in range(3) if k != axis]
                    uv.append([p[a] / self.scale(material), p[b] / self.scale(material)])
        faces = []
        center = (low + high) / 2

        def face(*corners):  # the order of the corners follows from which side is outside
            p = [points[c] for c in corners]
            if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), (p[0] + p[1] + p[2]) / 3 - center) < 0:
                corners = corners[::-1]
            faces.append(corners)

        for axis in range(3):
            a, b = [k for k in range(3) if k != axis]
            for end in (0, 1):
                c = [index[axis, end << axis | i << a | j << b] for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]
                face(c[0], c[1], c[2])
                face(c[0], c[2], c[3])
            for i in (0, 1):  # the soft edges along this axis
                for j in (0, 1):
                    e = i << a | j << b
                    c = [index[a, e], index[b, e], index[b, e | 1 << axis], index[a, e | 1 << axis]]
                    face(c[0], c[1], c[2])
                    face(c[0], c[2], c[3])
        for corner in range(8):
            face(*(index[axis, corner] for axis in range(3)))
        self.add(material, frame.point(points), frame.direction(directions), uv, faces, **where)

    def sheet(self, material, frame, low, high, out=0.0, picture=None, **where):
        """A flat rectangle that looks out of the frame. `picture` is its part of a sheet with signs or screens."""
        (x0, y0), (x1, y1) = low, high
        if picture is None:
            s = self.scale(material)
            uv = [[x0 / s, y0 / s], [x1 / s, y0 / s], [x1 / s, y1 / s], [x0 / s, y1 / s]]
        else:
            u0, v0, u1, v1 = (c / 2048 for c in picture)
            uv = [[u0, v1], [u1, v1], [u1, v0], [u0, v0]]
        self.add(material, frame.point([[x0, y0, out], [x1, y0, out], [x1, y1, out], [x0, y1, out]]), frame.direction([[0, 0, 1]] * 4), uv, [[0, 1, 2], [0, 2, 3]], **where)

    def tube(self, material, path, radius, sides=14, bend=0.06, **where):
        """A pipe or a cable along a path, with round bends."""
        path = [np.array(p, float) for p in path]
        line = [path[0]]
        for before, at, after in zip(path, path[1:], path[2:]):
            a, b = before - at, after - at
            reach = min(bend, 0.45 * np.linalg.norm(a), 0.45 * np.linalg.norm(b))
            p, q = at + a / np.linalg.norm(a) * reach, at + b / np.linalg.norm(b) * reach
            line += [(1 - t) ** 2 * p + 2 * t * (1 - t) * at + t * t * q for t in np.linspace(0, 1, 6)]
        line.append(path[-1])
        points, directions, uv, along, side = [], [], [], 0.0, None
        for k, p in enumerate(line):
            ahead = line[min(k + 1, len(line) - 1)] - line[max(k - 1, 0)]
            ahead = ahead / np.linalg.norm(ahead)
            if side is None:
                side = np.cross(ahead, [0, 0, 1.0] if abs(ahead[2]) < 0.9 else [1.0, 0, 0])
            side = side - ahead * np.dot(side, ahead)
            side /= np.linalg.norm(side)
            other = np.cross(ahead, side)
            along += np.linalg.norm(p - line[k - 1]) if k else 0
            for s in range(sides + 1):
                turn = 2 * math.pi * s / sides
                d = side * math.cos(turn) + other * math.sin(turn)
                points.append(p + radius * d)
                directions.append(d)
                uv.append([s / sides * 2 * math.pi * radius / self.scale(material), along / self.scale(material)])
        ring = sides + 1
        faces = [f for k in range(len(line) - 1) for s in range(sides) for a in [k * ring + s] for f in ([a, a + 1, a + ring + 1], [a, a + ring + 1, a + ring])]
        for k, way in ((0, -1), (len(line) - 1, 1)):  # the ends are closed
            first, out = len(points), np.cross(directions[k * ring], directions[k * ring + 1])
            out = out / np.linalg.norm(out) * way
            points += [line[k], *points[k * ring:(k + 1) * ring]]
            directions += [out] * (ring + 1)
            uv += [[0, 0]] * (ring + 1)
            faces += [[first, first + 1 + s, first + 2 + s][::way] for s in range(sides)]
        self.add(material, points, directions, uv, faces, **where)

    def turned(self, material, frame, profile, sides=40, axis=2, soft=40, **where):
        """A round part, turned around an axis of the frame from a list of (radius, height). Corners under `soft` degrees look round."""
        profile = np.array(profile, float)
        steps = np.diff(profile, axis=0)
        flat = np.column_stack([steps[:, 1], -steps[:, 0]])
        flat /= np.maximum(np.linalg.norm(flat, axis=1, keepdims=True), 1e-9)
        points, directions, uv, faces = [], [], [], []
        for k in range(len(steps)):
            ends = []
            for end, near in ((k, k - 1), (k + 1, k + 1)):
                n = flat[k]
                if 0 <= near < len(flat) and np.dot(flat[near], n) > math.cos(math.radians(soft)):
                    n = (n + flat[near]) / np.linalg.norm(n + flat[near])
                ends.append((profile[end], n))
            first = len(points)
            for (r, h), n in ends:
                for s in range(sides + 1):
                    turn = 2 * math.pi * s / sides
                    c, q = math.cos(turn), math.sin(turn)
                    points.append([r * c, r * q, h])
                    directions.append([n[0] * c, n[0] * q, n[1]])
                    uv.append([s / sides * 2 * math.pi * max(r, 0.02) / self.scale(material), (h + r) / self.scale(material)])
            for s in range(sides):
                a, b = first + s, first + sides + 1 + s
                faces += [[a, a + 1, b + 1], [a, b + 1, b]]
        order = {2: [0, 1, 2], 0: [2, 0, 1], 1: [1, 2, 0]}[axis]  # turns the part without a mirror image
        points, directions = np.array(points)[:, order], np.array(directions)[:, order]
        self.add(material, frame.point(points), frame.direction(directions), uv, faces, **where)

    def ring(self, material, frame, radius, thick, height, sides=48, **where):
        """A ring that lies around the third axis of the frame."""
        profile = [(radius + thick * math.cos(t), height + thick * math.sin(t)) for t in np.linspace(-math.pi, math.pi, 13)]
        self.turned(material, frame, profile, sides, soft=60, **where)

    def done(self):
        import mujoco

        for number, ((body, group, material), (points, directions, uv, faces, _)) in enumerate(self.parts.items()):
            points, faces, directions = np.concatenate(points), np.concatenate(faces), np.concatenate(directions)
            at = points.mean(0)  # only keeps the numbers small
            mesh = self.spec.add_mesh(name=f"{self.prefix}look {number}", inertia=mujoco.mjtMeshInertia.mjMESH_INERTIA_SHELL)
            mesh.uservert, mesh.usernormal = (points - at).ravel(), directions.ravel()
            mesh.usertexcoord, mesh.userface = np.concatenate(uv).ravel(), faces.ravel()
            mesh.userfacenormal, mesh.userfacetexcoord = faces.ravel(), faces.ravel()
            owner = self.spec.worldbody if body == "world" else self.spec.body(body)
            owner.add_geom(name=f"{self.prefix}look {number}", type=mujoco.mjtGeom.mjGEOM_MESH, meshname=f"{self.prefix}look {number}", pos=at, material=material, group=group, contype=0, conaffinity=0, mass=0)


@lru_cache(None)
def _painted(name):
    """Painting takes some seconds, so each surface is made once for each process."""
    from env.scene import LEFT, RIGHT, ROOMS, WALL_Y

    halls = {"deck": lambda: surfaces.deck(ROOMS[0] - LEFT, 2 * WALL_Y, 4, core=(0.45, WALL_Y)),
             "control floor": lambda: surfaces.tiles(ROOMS[1] - ROOMS[0], WALL_Y, 5, ((0.36, 0.43, 0.46), (0.32, 0.39, 0.42)), studs=True, gloss=0.5),
             "power floor": lambda: surfaces.tiles(ROOMS[1] - ROOMS[0], WALL_Y, 7, ((0.40, 0.37, 0.31), (0.37, 0.34, 0.29)), size=1.0, gloss=0.38),
             "mess floor": lambda: surfaces.tiles(RIGHT - ROOMS[1], 2 * WALL_Y, 6, ((0.60, 0.57, 0.50), (0.36, 0.35, 0.33)), size=0.4, gloss=0.34),
             "signs": surfaces.signs}
    return (halls.get(name) or SURFACES[name][0])()


def materials(spec):
    import mujoco

    role, kind = mujoco.mjtTextureRole, mujoco.mjtTexture.mjTEXTURE_2D
    linear, srgb = mujoco.mjtColorSpace.mjCOLORSPACE_LINEAR, mujoco.mjtColorSpace.mjCOLORSPACE_SRGB

    def picture(name, pixels, space):
        texture = spec.add_texture(name=name, type=kind, width=pixels.shape[1], height=pixels.shape[0], nchannel=3, colorspace=space)
        texture.data = pixels.tobytes()
        return name

    for name in (*SURFACES, "deck", "control floor", "power floor", "mess floor", "signs"):
        color, bumps, rest = _painted(name)
        material = spec.add_material(name=name, metallic=1, roughness=1)
        material.textures[role.mjTEXROLE_RGB] = picture(f"{name} color", color, srgb)
        material.textures[role.mjTEXROLE_NORMAL] = picture(f"{name} bumps", bumps, linear)
        material.textures[role.mjTEXROLE_ORM] = picture(f"{name} rest", rest, linear)
    shine = picture("screens", surfaces.screens(), srgb)
    for name, strength in (("screens", 1.6), ("window", 0.9)):
        material = spec.add_material(name=name, rgba=[0.02, 0.02, 0.02, 1], metallic=0, roughness=0.12 if name == "screens" else 0.05, emission=strength)
        material.textures[role.mjTEXROLE_RGB] = shine
        material.textures[role.mjTEXROLE_EMISSIVE] = shine
    for name, color in GLOW.items():  # strips and tubes, and the small lamps of the panels
        spec.add_material(name=f"glow {name}", rgba=[*color, 1], metallic=0, roughness=0.5, emission=0.45 if name == "amber" else 0.9)
        spec.add_material(name=f"lamp {name}", rgba=[*color, 1], metallic=0, roughness=0.25, emission=0.22)
    spec.add_material(name="plasma", rgba=[0.05, 0.50, 0.72, 1], metallic=0, roughness=0.6, emission=0.55)
    lit = spec.add_material(name="lit signs", rgba=[0.1, 0.1, 0.1, 1], metallic=0, roughness=0.3, emission=0.55)
    lit.textures[role.mjTEXROLE_RGB] = lit.textures[role.mjTEXROLE_EMISSIVE] = "signs color"
    for name in ("hand lamps upper", "hand lamps lower"):  # env/picture.py turns them green
        spec.add_material(name=name, rgba=[*GLOW["amber"], 1], metallic=0, roughness=0.25, emission=0.3)
    spec.add_material(name="glass", rgba=[0.55, 0.85, 0.9, 0.16], metallic=0, roughness=0.04)
    spec.add_material(name="white", rgba=[0.80, 0.80, 0.77, 1], metallic=0, roughness=0.35)
    spec.add_material(name="black", rgba=[0.022, 0.022, 0.025, 1], metallic=0, roughness=0.38)
    spec.add_material(name="void", rgba=[0.012, 0.013, 0.015, 1], metallic=0, roughness=0.9)
