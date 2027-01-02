"""How the raft looks. Nothing in here can be touched: the contact shapes are in env/scene.py and stay the same.

This file has the tools: surfaces, and a kit that builds shapes from triangles. The shapes are in env/things.py.
The sea and the sky are not part of the model, see env/sea.py and env/picture.py.
"""

import math
from functools import lru_cache

import numpy as np

from env import surfaces

SEEN = 0  # the group of everything that is made here
# name: (the surface, meters that one picture covers)
SURFACES = {
    "planks": (lambda: surfaces.wood(1), 1.0),
    "teal planks": (lambda: surfaces.wood(2, paint=(0.10, 0.33, 0.34), left=0.50), 1.0),
    "white planks": (lambda: surfaces.wood(3, paint=(0.66, 0.64, 0.56), left=0.52), 1.0),
    "coral planks": (lambda: surfaces.wood(4, paint=(0.56, 0.20, 0.12), left=0.44), 1.0),
    "fresh wood": (lambda: surfaces.wood(5, tone=(0.50, 0.35, 0.20), grey=0.12), 0.8),
    "bark": (lambda: surfaces.bark(5), 0.5),
    "rope": (lambda: surfaces.rope(6), 0.05),
    "blue rope": (lambda: surfaces.rope(26, (0.08, 0.30, 0.52)), 0.05),
    "steel": (lambda: surfaces.metal(7, rough=0.52, rust=0.24), 0.5),
    "rust": (lambda: surfaces.metal(8, rust=0.72), 0.6),
    "copper": (lambda: surfaces.metal(9, (0.70, 0.36, 0.21), 0.30), 0.5),
    "sooty": (lambda: surfaces.metal(10, rust=0.42, soot=0.72), 0.5),
    "iron": (lambda: surfaces.metal(19, (0.31, 0.30, 0.30), 0.46, rust=0.40), 0.4),
    "barrel": (lambda: surfaces.plastic(11, (0.03, 0.17, 0.42), band=(0.40, 0.60, (0.78, 0.42, 0.08))), 1.0),
    "yellow plastic": (lambda: surfaces.plastic(21, (0.72, 0.46, 0.05)), 0.5),
    "red enamel": (lambda: surfaces.enamel(22, (0.66, 0.16, 0.07)), 0.4),
    "enamel": (lambda: surfaces.enamel(12), 0.4),
    "canvas": (lambda: surfaces.cloth(13, (0.33, 0.37, 0.22)), 0.20),
    "straw": (lambda: surfaces.straw(14), 0.50),
    "leaf": (lambda: surfaces.leaf(16), 1.0),
    "potato": (lambda: surfaces.skin(17), 0.12),
    "cooked potato": (lambda: surfaces.skin(17, roasted=True), 0.12),
}


class Frame:
    """A place on a body, and how it is turned."""

    def __init__(self, origin=(0, 0, 0), turn=None):
        self.origin, self.turn = np.array(origin, float), np.eye(3) if turn is None else np.array(turn, float)

    def point(self, p):
        return self.origin + np.asarray(p, float) @ self.turn.T

    def direction(self, d):
        return np.asarray(d, float) @ self.turn.T


def spun(angle, axis=2):
    """The matrix that turns around one axis."""
    c, s = math.cos(angle), math.sin(angle)
    return np.roll(np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]), (axis + 1) % 3, (0, 1))


class Kit:
    """Collects triangles, and makes one mesh for each material and body."""

    def __init__(self, spec, seed=0):
        self.spec, self.parts, self.dice, self.body = spec, {}, np.random.default_rng(seed), "world"

    def add(self, material, points, directions, uv, faces, body=None):
        part = self.parts.setdefault((body or self.body, material), [[], [], [], [], 0])
        for store, value in zip(part, (points, directions, uv, np.asarray(faces) + part[4])):
            store.append(np.asarray(value))
        part[4] += len(points)

    def scale(self, material):
        return SURFACES[material][1] if material in SURFACES else 1.0

    def block(self, material, frame, low, high, soft=0.004, body=None):
        """A box with soft edges. The grain runs along its longest side, and each box shows another part of the surface."""
        low, high = np.minimum(low, high).astype(float), np.maximum(low, high).astype(float)
        soft, long = min(soft, 0.45 * (high - low).min()), int((high - low).argmax())
        shift, scale = self.dice.uniform(0, 1, 2), self.scale(material)
        points, directions, uv, index = [], [], [], {}
        for axis in range(3):
            a, b = [k for k in range(3) if k != axis]
            if b == long:
                a, b = b, a
            for end in (0, 1):
                for corner in range(8):
                    bits = np.array([corner >> k & 1 for k in range(3)])
                    if bits[axis] != end:
                        continue
                    p = np.where(bits, high - soft, low + soft)
                    p[axis] = high[axis] if end else low[axis]
                    index[axis, corner] = len(points)
                    points.append(p)
                    directions.append(np.eye(3)[axis] * (1 if end else -1))
                    uv.append([p[a] / scale + shift[0], (p[b] + 0.37 * p[axis]) / scale + shift[1]])
        faces, center = [], (low + high) / 2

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
        self.add(material, frame.point(points), frame.direction(directions), uv, faces, body)

    def like(self, material, prefix, soft=0.004, grow=0.0):
        """Draws the contact boxes whose names begin with `prefix` as they are, with soft edges."""
        for geom in self.spec.geoms:
            if geom.name.startswith(prefix) and "look" not in geom.name:
                w, x, y, z = geom.quat / np.linalg.norm(geom.quat)
                turn = [[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]]
                size = np.array(geom.size) + grow
                self.block(material, Frame(geom.pos, turn), -size, size, soft, geom.parent.name)

    def tube(self, material, path, radius, sides=12, bend=0.03, body=None):
        """A pipe, a bar, or a rope along a path, with round bends. `radius` may be a list with one number for each end of the path."""
        path = [np.array(p, float) for p in path]
        line = [path[0]]
        for before, at, after in zip(path, path[1:], path[2:]):
            a, b = before - at, after - at
            reach = min(bend, 0.45 * np.linalg.norm(a), 0.45 * np.linalg.norm(b))
            p, q = at + a / np.linalg.norm(a) * reach, at + b / np.linalg.norm(b) * reach
            line += [(1 - t) ** 2 * p + 2 * t * (1 - t) * at + t * t * q for t in np.linspace(0, 1, 5)]
        line.append(path[-1])
        wide = np.linspace(*radius, len(line)) if np.ndim(radius) else np.full(len(line), radius)
        points, directions, uv, along, side, scale = [], [], [], 0.0, None, self.scale(material)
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
                points.append(p + wide[k] * d)
                directions.append(d)
                uv.append([s / sides if "rope" in material else s / sides * 2 * math.pi * wide[k] / scale, along / scale])
        ring = sides + 1
        faces = [f for k in range(len(line) - 1) for s in range(sides) for a in [k * ring + s] for f in ([a, a + 1, a + ring + 1], [a, a + ring + 1, a + ring])]
        for k, way in ((0, -1), (len(line) - 1, 1)):  # the ends are closed
            first, out = len(points), np.cross(directions[k * ring], directions[k * ring + 1])
            points += [line[k], *points[k * ring:(k + 1) * ring]]
            directions += [out / np.linalg.norm(out) * way] * (ring + 1)
            uv += [[0.5, 0.5], *([0.5 + wide[k] / scale * math.cos(2 * math.pi * s / sides), 0.5 + wide[k] / scale * math.sin(2 * math.pi * s / sides)] for s in range(ring))]
            faces += [[first, first + 1 + s, first + 2 + s][::way] for s in range(sides)]
        self.add(material, points, directions, uv, faces, body)

    def turned(self, material, frame, profile, sides=36, soft=40, corner=2.0, picture=False, body=None):
        """A round part, turned around the z of the frame from a list of (radius, height). Corners under `soft` degrees look round.
        A larger `corner` makes it more square. With `picture`, the surface goes once around, and once from the lowest to the highest point."""
        profile = np.array(profile, float)
        steps = np.diff(profile, axis=0)
        flat = np.column_stack([steps[:, 1], -steps[:, 0]])
        flat /= np.maximum(np.linalg.norm(flat, axis=1, keepdims=True), 1e-9)
        turn = np.linspace(0, 2 * math.pi, sides + 1)
        c, s = np.cos(turn), np.sin(turn)
        far = (np.abs(c) ** corner + np.abs(s) ** corner) ** (-1 / corner)
        nx, ny = np.sign(c) * np.abs(c) ** (corner - 1), np.sign(s) * np.abs(s) ** (corner - 1)
        nx, ny = nx / np.hypot(nx, ny), ny / np.hypot(nx, ny)
        scale, low, high, way = self.scale(material), profile[:, 1].min(), np.ptp(profile[:, 1]), np.concatenate([[0], np.cumsum(np.linalg.norm(steps, axis=1))])
        points, directions, uv, faces, first = [], [], [], [], 0
        for k in range(len(steps)):
            for end, near in ((k, k - 1), (k + 1, k + 1)):
                n = flat[k]
                if 0 <= near < len(flat) and np.dot(flat[near], n) > math.cos(math.radians(soft)):
                    n = (n + flat[near]) / np.linalg.norm(n + flat[near])
                r, h = profile[end]
                points.append(np.column_stack([r * far * c, r * far * s, np.full_like(c, h)]))
                directions.append(np.column_stack([n[0] * nx, n[0] * ny, np.full_like(c, n[1])]))
                if picture:
                    uv.append(np.column_stack([turn / (2 * math.pi), np.full_like(c, (h - low) / high)]))
                elif abs(flat[k][1]) > 0.8:
                    uv.append(np.column_stack([r * far * c, r * far * s]) / scale)
                else:
                    uv.append(np.column_stack([turn * max(profile[:, 0]) / scale, np.full_like(c, way[end] / scale)]))
            a = first + np.arange(sides)
            b = a + sides + 1
            faces += [np.column_stack([a, a + 1, b + 1]), np.column_stack([a, b + 1, b])]
            first += 2 * (sides + 1)
        self.add(material, frame.point(np.concatenate(points)), frame.direction(np.concatenate(directions)), np.concatenate(uv), np.concatenate(faces), body)

    def net(self, material, points, uv, body=None, both=False):
        """A bent surface from a grid of points, with soft light. With `both`, it is seen from both sides."""
        points, uv = np.asarray(points, float), np.asarray(uv, float)
        rows, columns = points.shape[:2]
        n = np.cross(np.gradient(points, axis=1), np.gradient(points, axis=0))
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
        a = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)).ravel()
        faces = np.concatenate([np.column_stack([a, a + 1, a + columns + 1]), np.column_stack([a, a + columns + 1, a + columns])])
        self.add(material, points.reshape(-1, 3), n.reshape(-1, 3), uv.reshape(-1, 2), faces, body)
        if both:
            self.add(material, points.reshape(-1, 3) - 0.0008 * n.reshape(-1, 3), -n.reshape(-1, 3), uv.reshape(-1, 2), faces[:, ::-1], body)

    def done(self):
        import mujoco

        for number, ((body, material), (points, directions, uv, faces, _)) in enumerate(self.parts.items()):
            points, faces, directions = np.concatenate(points), np.concatenate(faces), np.concatenate(directions)
            at, name = points.mean(0), f"look {number} {material}"  # the middle only keeps the numbers small
            mesh = self.spec.add_mesh(name=name, inertia=mujoco.mjtMeshInertia.mjMESH_INERTIA_SHELL)
            mesh.uservert, mesh.usernormal = (points - at).ravel(), directions.ravel()
            mesh.usertexcoord, mesh.userface = np.concatenate(uv).ravel(), faces.ravel()
            mesh.userfacenormal, mesh.userfacetexcoord = faces.ravel(), faces.ravel()
            owner = self.spec.worldbody if body == "world" else self.spec.body(body)
            owner.add_geom(name=f"{name} {body}", type=mujoco.mjtGeom.mjGEOM_MESH, meshname=name, pos=at, material=material, group=SEEN, contype=0, conaffinity=0, mass=0)


@lru_cache(None)
def painted(name):
    """Painting takes some seconds, so each surface is made once for each process."""
    return surfaces.coals(15) if name == "coals" else surfaces.hide(18) if name == "hide" else SURFACES[name][0]()


def materials(spec):
    import mujoco

    role, kind = mujoco.mjtTextureRole, mujoco.mjtTexture.mjTEXTURE_2D
    linear, srgb = mujoco.mjtColorSpace.mjCOLORSPACE_LINEAR, mujoco.mjtColorSpace.mjCOLORSPACE_SRGB

    def picture(name, pixels, space):
        texture = spec.add_texture(name=name, type=kind, width=pixels.shape[1], height=pixels.shape[0], nchannel=3, colorspace=space)
        texture.data = pixels.tobytes()
        return name

    for name in (*SURFACES, "coals"):
        color, bumps, rest, *glow = painted(name)
        material = spec.add_material(name=name, metallic=1, roughness=1)
        material.textures[role.mjTEXROLE_RGB] = picture(f"{name} color", color, srgb)
        material.textures[role.mjTEXROLE_NORMAL] = picture(f"{name} bumps", bumps, linear)
        material.textures[role.mjTEXROLE_ORM] = picture(f"{name} rest", rest, linear)
        if glow:
            material.textures[role.mjTEXROLE_EMISSIVE], material.emission = picture(f"{name} glow", glow[0], srgb), 1.0
    spec.add_material(name="black", rgba=[0.02, 0.02, 0.022, 1], metallic=0, roughness=0.6)
    spec.add_material(name="bottle", rgba=[0.62, 0.84, 0.80, 0.45], metallic=0, roughness=0.12)


def dress(spec, plan):
    """Adds everything that can only be seen."""
    import mujoco

    from env import things

    materials(spec)
    kit = Kit(spec, plan["turn"] * 4 + (plan["bench"] > 0) * 2 + (plan["mirror"] > 0))
    things.raft(kit, plan)
    things.still(kit)
    things.grill(kit)
    things.table(kit, plan)
    things.bench(kit)
    things.tools(kit)
    things.drifting(kit)
    kit.done()
    spec.visual.global_.fovy = 56
    light = mujoco.mjtLightType
    spec.worldbody.add_light(name="sun", type=light.mjLIGHT_DIRECTIONAL, pos=[0, 0, 20], dir=[0, 0, -1], diffuse=[1, 1, 1], ambient=[0, 0, 0], intensity=110000, castshadow=True)  # env/picture.py moves it
    for body, pos in (("grill", [0, 0, 0.56]), ("purifier", [-0.24, 0, 0.14])):  # the two fires
        spec.body(body).add_light(name=f"{body} fire", type=light.mjLIGHT_POINT, pos=pos, diffuse=[1.0, 0.36, 0.08], ambient=[0, 0, 0], specular=[1, 1, 1], intensity=3200, range=2.0, castshadow=False, attenuation=[1, 0, 1])
    for name, value in {"bloom.enabled": 1, "bloom.strength": 0.10, "ao.enabled": 1, "cg.exposure": 0.72, "cg.contrast": 1.06}.items():
        spec.add_numeric(name=f"filament.{name}", data=[value], size=1)
    for name, value in {"shadows.type": "pcss", "cg.tone_mapping": "pbr_neutral"}.items():
        spec.add_text(name=f"filament.{name}", data=value)
