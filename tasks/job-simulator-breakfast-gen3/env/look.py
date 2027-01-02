"""What the cameras see. Nothing here touches anything or weighs anything.

Every object of the kitchen has two shapes. The boxes of env/kitchen.py touch, and they go into group 3,
which cameras leave out, as the collision shapes of the robot model do. The shapes here are drawn, in
group 2, with no contact and no mass. So the look can change while the trials stay the same, which
`run_trials.py --replay` shows. Drawn shapes stay within 3 mm of the boxes where fingers hold, and within
about 1 cm elsewhere.

The four scanned surfaces come from Poly Haven (CC0), see ASSETS.md and env/get_assets.py. Without them the
same surfaces get plain colours. Everything else, shapes and the other textures, is made here from code.
A fixed seed makes the textures, so every trial looks the same.
"""

from pathlib import Path

import mujoco
import numpy as np

TEXTURES = Path(__file__).resolve().parent.parent / "downloads" / "textures"
SEEN = dict(contype=0, conaffinity=0, group=2, mass=0)
TOUCHED = 3  # the group of the boxes that touch
MESH, BOX, CYL, SPHERE, ELLIPSOID, PLANE = (mujoco.mjtGeom.mjGEOM_MESH, mujoco.mjtGeom.mjGEOM_BOX, mujoco.mjtGeom.mjGEOM_CYLINDER,
                                            mujoco.mjtGeom.mjGEOM_SPHERE, mujoco.mjtGeom.mjGEOM_ELLIPSOID, mujoco.mjtGeom.mjGEOM_PLANE)
RGB = mujoco.mjtTextureRole.mjTEXROLE_RGB

# the food as the rules see it, as a tint of its material: drawn only. A raw egg out of its shell has shapes of its
# own, a thin clear puddle and a round yolk, see `show`
FOOD_LOOK = {
    "bacon": {"raw": (1.0, 1.0, 1.0, 1), "cooked": (0.78, 0.55, 0.42, 1), "burnt": (0.22, 0.15, 0.12, 1)},
    "white": {"cooked": (1.0, 0.99, 0.96, 1), "burnt": (0.55, 0.42, 0.28, 1)},
    "yolk": {"cooked": (1.0, 0.72, 0.22, 1), "burnt": (0.55, 0.32, 0.1, 1)},
}
RAW_EGG, FRIED_EGG = ("raw white look", "raw yolk look"), ("white look", "yolk look")


# shapes from code

def rounded_box(half, r, k=5, per_m=1.0, fit=False):
    """A box with rounded edges of radius r, with normals and texture coordinates in metres times per_m,
    or with fit, with the whole texture once on each face."""
    half = np.asarray(half, float)
    r = min(r, 0.99 * half.min())
    inner = half - r
    verts, normals, uvs, faces = [], [], [], []
    for axis in range(3):
        for sign in (1, -1):
            a, b = (axis + 1) % 3, (axis + 2) % 3  # a x b points along +axis
            if sign < 0:
                a, b = b, a  # and now along -axis: outward either way
            ca = np.concatenate([np.linspace(-half[a], -inner[a], k), np.linspace(inner[a], half[a], k)])
            cb = np.concatenate([np.linspace(-half[b], -inner[b], k), np.linspace(inner[b], half[b], k)])
            start = len(verts)
            for u in ca:
                for v in cb:
                    q = np.zeros(3)
                    q[axis], q[a], q[b] = sign * half[axis], u, v
                    c = np.clip(q, -inner, inner)
                    d = q - c
                    n = d / np.linalg.norm(d)
                    verts.append(c + r * n)
                    normals.append(n)
                    uvs.append([0.5 + u / half[a] / 2, 0.5 - v / half[b] / 2] if fit else [u * per_m, v * per_m])
            m = len(cb)
            for i in range(len(ca) - 1):
                for j in range(m - 1):
                    p = start + i * m + j
                    faces += [[p, p + m, p + m + 1], [p, p + m + 1, p + 1]]
    return np.array(verts), np.array(faces), np.array(uvs), np.array(normals)


def revolve(profile, n=48, footprint=None, per_m=None):
    """A surface of revolution. profile: (r, z) points along the surface, from the top middle outward, then down,
    then back in along the bottom, so that faces look outward. footprint(theta) gives (x, y) at r = 1, a circle
    unless given. Texture coordinates: the angle, and the distance along the profile times per_m."""
    footprint = footprint or (lambda th: (np.cos(th), np.sin(th)))
    profile = np.asarray(profile, float)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ring = np.array([footprint(t) for t in th])
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(profile, axis=0), axis=1))])
    verts, uvs, index = [], [], []
    for i, (r, z) in enumerate(profile):
        if r < 1e-9:
            index.append([len(verts)] * n)
            verts.append([0, 0, z])
            uvs.append([0.5, along[i] * (per_m or 1)])
        else:
            index.append(list(range(len(verts), len(verts) + n)))
            verts += [[r * x, r * y, z] for x, y in ring]
            uvs += [[j / n, along[i] * (per_m or 1)] for j in range(n)]
    verts = np.array(verts)
    faces = []
    for i in range(len(profile) - 1):
        dr, dz = profile[i + 1] - profile[i]
        out_rz = np.array([-dz, dr])  # outward in the (r, z) plane
        for j in range(n):
            a, b = index[i][j], index[i][(j + 1) % n]
            c, d = index[i + 1][j], index[i + 1][(j + 1) % n]
            for tri in ([a, c, d], [a, d, b]):
                if len(set(tri)) < 3:
                    continue
                p = verts[tri]
                normal = np.cross(p[1] - p[0], p[2] - p[0])
                radial = np.r_[np.mean(p[:, :2], axis=0), 0]
                radial = radial / (np.linalg.norm(radial) or 1)
                want = out_rz[0] * radial + np.array([0, 0, out_rz[1]])
                faces.append(tri if normal @ want >= 0 else tri[::-1])
    return verts, np.array(faces), np.array(uvs), None


def strip(width, length, thick, amp, waves, n=40, phase=0.0):
    """A wavy strip along y, as a slice of bacon, with texture coordinates u across and v along."""
    ys = np.linspace(-length / 2, length / 2, n)
    wave = amp * np.sin(2 * np.pi * waves * (ys / length + 0.5) + phase)
    verts, uvs, faces = [], [], []
    xs = np.linspace(-width / 2, width / 2, 5)
    for side, dz in (("top", thick / 2), ("bottom", -thick / 2)):
        base = len(verts)
        for i, y in enumerate(ys):
            for x in xs:
                verts.append([x, y, wave[i] + dz])
                uvs.append([(x / width + 0.5), i / (n - 1)])
        m = len(xs)
        for i in range(n - 1):
            for j in range(m - 1):
                p = base + i * m + j
                tri = [[p, p + 1, p + m + 1], [p, p + m + 1, p + m]]
                faces += tri if side == "top" else [t[::-1] for t in tri]
    top, bottom, m = 0, n * len(xs), len(xs)
    for i in range(n - 1):  # the long sides
        for j, flip in ((0, True), (m - 1, False)):
            a, b, c, d = top + i * m + j, top + (i + 1) * m + j, bottom + i * m + j, bottom + (i + 1) * m + j
            quad = [[a, c, d], [a, d, b]]
            faces += [t[::-1] for t in quad] if flip else quad
    for i, flip in ((0, False), (n - 1, True)):  # the two ends
        for j in range(m - 1):
            a, b, c, d = top + i * m + j, top + i * m + j + 1, bottom + i * m + j, bottom + i * m + j + 1
            quad = [[a, b, d], [a, d, c]]
            faces += [t[::-1] for t in quad] if flip else quad
    return np.array(verts), np.array(faces), np.array(uvs), None


# textures from code

def noise(h, w, rng, octaves=((4, 1.0), (12, 0.5), (40, 0.25), (120, 0.12))):
    """Smooth value noise from 0 to 1 that tiles."""
    out = np.zeros((h, w))
    for cells, amp in octaves:
        g = rng.random((cells + 1, cells + 1))
        g[-1], g[:, -1] = g[0], g[:, 0]
        y, x = np.linspace(0, cells, h, endpoint=False), np.linspace(0, cells, w, endpoint=False)
        y0, x0 = y.astype(int), x.astype(int)
        fy, fx = (y - y0)[:, None], (x - x0)[None, :]
        fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        out += amp * (g[y0][:, x0] * (1 - fx) * (1 - fy) + g[y0][:, x0 + 1] * fx * (1 - fy)
                      + g[y0 + 1][:, x0] * (1 - fx) * fy + g[y0 + 1][:, x0 + 1] * fx * fy)
    return (out - out.min()) / (out.max() - out.min())


def image(rgb):
    return np.clip(np.asarray(rgb) * 255, 0, 255).astype(np.uint8)


def made_textures(rng):
    """name: an image of h x w x 3 floats."""
    n = 256
    iron = noise(n, n, rng)
    fine = noise(n, n, rng, ((64, 1.0), (128, 0.6)))
    seasoned = 0.075 + 0.035 * iron[..., None] + 0.015 * fine[..., None]
    seasoned = seasoned * np.array([1.0, 0.92, 0.85])
    streaks = rng.random((n, 1)) * 0.6 + np.cumsum(rng.normal(0, 0.02, (n, n)), axis=1) % 0.15
    steel = (0.64 + 0.045 * (streaks - streaks.mean()) + 0.03 * fine)[..., None] * np.array([1.0, 1.0, 1.02])
    across = np.linspace(0, 1, 64)[None, :] + 0.06 * np.sin(np.linspace(0, 9, 256))[:, None]  # bands along the slice
    fat = (np.sin(across * np.pi * 7.0) + 0.6 * np.sin(across * np.pi * 17.0 + 1.3)) > 0.35
    lean = np.array([0.72, 0.24, 0.24]) * (0.85 + 0.3 * noise(256, 64, rng)[..., None])
    bacon = np.where(fat[..., None], np.array([0.96, 0.84, 0.76]), lean)
    paint = (0.9 + 0.05 * noise(n, n, rng)[..., None]) * np.array([0.93, 0.93, 0.9])
    face = np.full((n, n, 3), 0.86)  # the ring of marks around the dial: off, then the heat
    yy, xx = np.mgrid[:n, :n] - n / 2 + 0.5
    rad, ang = np.hypot(xx, yy) / (n / 2), np.degrees(np.arctan2(yy, xx)) % 360
    for deg in np.linspace(0, 100, 6):
        face[(abs(ang - deg) < 2.0) & (rad > 0.72) & (rad < 0.95)] = [0.15, 0.15, 0.15]
    face[(abs(ang) < 3) & (rad > 0.6) & (rad < 0.97)] = [0.1, 0.1, 0.1]
    face[(ang > 10) & (ang < 100) & (rad > 0.97 - (ang - 10) / 90 * 0.2) & (rad < 0.98)] = [0.8, 0.15, 0.1]
    face[rad > 1.0] = 0.86
    return {"iron": seasoned, "steel": steel, "bacon": bacon, "paint": paint, "dial face": face, "ticket": ticket()}


def ticket():
    """The order ticket: a header, a slice of bacon and a fried egg, lines of print. Columns run along the ticket,
    toward the robot; rows run across it."""
    h, w = 96, 128
    img = np.full((h, w, 3), [0.97, 0.96, 0.92])
    img[:, 100:118] = [0.2, 0.2, 0.22]  # the dark band of the header, at the end far from the robot
    img[30:66, 104:114] = [0.97, 0.96, 0.92]
    yy, xx = np.mgrid[:h, :w]
    img[(abs(yy - 30) < 14) & (abs(xx - 72) < 5)] = [0.75, 0.25, 0.22]  # the bacon
    img[(abs(yy - 30) < 14) & (abs(xx - 72) < 5) & ((yy // 4) % 2 == 0)] = [0.95, 0.82, 0.74]
    img[np.hypot(yy - 66, xx - 72) < 10] = [1, 1, 1]  # the egg
    img[np.hypot(yy - 66, xx - 72) < 4.5] = [1.0, 0.7, 0.12]
    for col in (50, 40, 30):  # lines of print of different lengths
        length = {50: 60, 40: 44, 30: 70}[col]
        img[14:14 + length, col:col + 3] = [0.3, 0.3, 0.32]
    img[14:82, 16:17] = [0.55, 0.55, 0.57]  # the tear line
    return img


# putting it together

class Dresser:
    def __init__(self, spec):
        self.spec, self.n = spec, 0
        rng = np.random.default_rng(2027)
        for name, rgb in made_textures(rng).items():
            self.texture(name, image(rgb))
        for name in ("kitchen_wood", "floor_tiles_06", "long_white_tiles", "plastered_wall_04"):
            if (TEXTURES / f"{name}.png").exists():
                spec.add_texture(name=name, type=mujoco.mjtTexture.mjTEXTURE_2D, file=str(TEXTURES / f"{name}.png"))

    def texture(self, name, data):
        t = self.spec.add_texture(name=name, type=mujoco.mjtTexture.mjTEXTURE_2D, width=data.shape[1], height=data.shape[0], nchannel=3)
        t.data = data.tobytes()

    def material(self, name, rgba=(1, 1, 1, 1), texture=None, repeat=(1, 1), uniform=False, specular=0.2, shininess=0.2, emission=0.0, reflectance=0.0):
        m = self.spec.add_material(name=name, rgba=list(rgba), specular=specular, shininess=shininess, emission=emission,
                                   reflectance=reflectance, texrepeat=list(repeat), texuniform=uniform)
        names = [t.name for t in self.spec.textures]
        if texture and texture in names:
            m.textures[RGB] = texture
        return name

    def mesh(self, shape):
        verts, faces, uvs, normals = shape
        self.n += 1
        name = f"look {self.n}"
        me = self.spec.add_mesh(name=name, uservert=np.ravel(verts).tolist(), userface=np.ravel(faces).astype(int).tolist())
        if uvs is not None:
            me.usertexcoord = np.ravel(uvs).tolist()
            me.userfacetexcoord = np.ravel(faces).astype(int).tolist()
        if normals is not None:
            me.usernormal = np.ravel(normals).tolist()
            me.userfacenormal = np.ravel(faces).astype(int).tolist()
        me.inertia = mujoco.mjtMeshInertia.mjMESH_INERTIA_SHELL
        return name

    def add(self, body, shape=None, material=None, **place):
        """A drawn shape on a body: a mesh from the builders above, or a primitive given by type and size."""
        if shape is not None:
            place.update(type=MESH, meshname=self.mesh(shape))
        return body.add_geom(material=material or "", **SEEN, **place)


def hide(spec, names=(), bodies=()):
    """Moves these boxes into the group that cameras leave out."""
    for name in names:
        spec.geom(name).group = TOUCHED
    for name in bodies:
        for g in spec.body(name).geoms:
            g.group = TOUCHED


def dress(spec, k):
    """Adds the look to the spec of Kitchen k: the room, the light, and the objects that have their look."""
    from env.kitchen import CABINET, GRILL, GRILL_TOP, PLATE_TOP

    look = Dresser(spec)
    w = spec.worldbody

    # light: no ambient light and no headlight, only a window and a lamp over the counter
    spec.visual.headlight.active = 0
    spec.visual.headlight.ambient = [0, 0, 0]
    spec.visual.quality.shadowsize = 4096
    spec.visual.quality.offsamples = 8
    spec.visual.map.znear = 0.01
    w.add_light(name="window", type=mujoco.mjtLightType.mjLIGHT_DIRECTIONAL, dir=[-0.6, -0.25, -0.75], diffuse=[0.42, 0.45, 0.5],
                specular=[0.15, 0.15, 0.15], ambient=[0.15, 0.15, 0.16], castshadow=False)
    w.add_light(name="lamp", type=mujoco.mjtLightType.mjLIGHT_SPOT, pos=[0.42, -0.05, 1.42], dir=[0, 0, -1], cutoff=60, exponent=5,
                diffuse=[0.7, 0.63, 0.52], specular=[0.25, 0.23, 0.2], castshadow=True)
    w.add_light(name="room", type=mujoco.mjtLightType.mjLIGHT_SPOT, pos=[-1.0, -0.6, 2.3], dir=[0.75, 0.25, -0.6], cutoff=75, exponent=1,
                diffuse=[0.5, 0.47, 0.43], specular=[0.05, 0.05, 0.05], castshadow=False)

    sky = look.material("window glass", rgba=(0.75, 0.85, 1.0, 1), emission=1.0, specular=0)
    frame = look.material("window frame", rgba=(0.92, 0.92, 0.9, 1), specular=0.2)
    look.add(w, type=BOX, size=[0.004, 0.45, 0.35], pos=[0.862, 0.15, 1.25], material=sky)
    for dy, dz, hy, hz in ((0, 0.35, 0.47, 0.02), (0, -0.35, 0.47, 0.02), (0.45, 0, 0.02, 0.37), (-0.45, 0, 0.02, 0.37), (0, 0, 0.012, 0.35)):
        look.add(w, type=BOX, size=[0.012, hy, hz], pos=[0.855, 0.15 + dy, 1.25 + dz], material=frame)
    shade = look.material("lamp shade", rgba=(0.15, 0.2, 0.18, 1), specular=0.5, shininess=0.6)
    bulb = look.material("bulb", rgba=(1.0, 0.92, 0.75, 1), emission=1.0, specular=0)
    look.add(w, revolve([(0.0, 1.62), (0.02, 1.62), (0.13, 1.47), (0.128, 1.465), (0.018, 1.612), (0.0, 1.612)], 48), shade, pos=[0.42, -0.05, 0])
    look.add(w, type=SPHERE, size=[0.03, 0, 0], pos=[0.42, -0.05, 1.5], material=bulb)
    look.add(w, type=CYL, size=[0.003, 0.4, 0], pos=[0.42, -0.05, 2.02], material=shade)

    # materials
    wood = look.material("counter wood", texture="kitchen_wood", rgba=(0.62, 0.5, 0.38, 1), specular=0.25, shininess=0.35)
    floor = look.material("floor", texture="floor_tiles_06", rgba=(0.55, 0.52, 0.5, 1), repeat=(0.9, 0.9), uniform=True, specular=0.3, shininess=0.5)
    tiles = look.material("wall tiles", texture="long_white_tiles", rgba=(0.92, 0.9, 0.86, 1), repeat=(1.6, 1.6), uniform=True, specular=0.4, shininess=0.6)
    plaster = look.material("plaster", texture="plastered_wall_04", rgba=(0.93, 0.9, 0.84, 1), repeat=(0.6, 0.6), uniform=True, specular=0.05)
    paint = look.material("cabinet paint", texture="paint", rgba=(0.56, 0.62, 0.6, 1), specular=0.25, shininess=0.4)
    steel = look.material("steel", texture="steel", rgba=(0.72, 0.72, 0.74, 1), specular=0.55, shininess=0.7, reflectance=0.04)
    dark = look.material("dark metal", rgba=(0.12, 0.12, 0.13, 1), specular=0.4, shininess=0.5)
    iron = look.material("griddle", texture="iron", specular=0.22, shininess=0.3)
    chrome = look.material("chrome", rgba=(0.82, 0.82, 0.84, 1), specular=1.0, shininess=0.95, reflectance=0.15)
    brass = look.material("brass", rgba=(0.55, 0.45, 0.28, 1), specular=0.6, shininess=0.7)
    bakelite = look.material("bakelite", rgba=(0.06, 0.06, 0.06, 1), specular=0.6, shininess=0.7)
    ceramic = look.material("ceramic", rgba=(0.8, 0.8, 0.78, 1), specular=0.45, shininess=0.8)
    walnut = look.material("bell wood", texture="kitchen_wood", rgba=(0.42, 0.28, 0.18, 1), specular=0.3, shininess=0.5)
    shell = look.material("egg shell", rgba=(0.93, 0.82, 0.68, 1), specular=0.15, shininess=0.2)
    look.material("bacon", texture="bacon", specular=0.35, shininess=0.4)
    look.material("egg white", rgba=FOOD_LOOK["white"]["cooked"], specular=0.3, shininess=0.4)
    look.material("yolk", rgba=FOOD_LOOK["yolk"]["cooked"], specular=0.4, shininess=0.5)
    look.material("raw white", rgba=(0.9, 0.88, 0.72, 0.38), specular=1.0, shininess=1.0)
    look.material("raw yolk", rgba=(1.0, 0.55, 0.03, 1), specular=1.0, shininess=1.0)
    face = look.material("dial face", texture="dial face", specular=0.2)
    mark = look.material("dial mark", rgba=(0.95, 0.95, 0.93, 1), specular=0.3)

    spec.site("allegro/tcp").group = TOUCHED  # the red dot between the finger tips marks where the arm aims, not something to see

    # the room: floor, a back wall of tiles and plaster, the counter with its cupboards
    hide(spec, names=("floor", "counter", "shelf"))
    look.add(w, type=PLANE, size=[4, 4, 0.05], pos=[0, 0, -0.9], material=floor)
    look.add(w, type=BOX, size=[0.01, 2.5, 0.3], pos=[0.87, 0, 0.3], material=tiles)
    look.add(w, type=BOX, size=[0.01, 2.5, 0.9], pos=[0.87, 0, 1.5], material=plaster)
    look.add(w, type=BOX, size=[2.5, 0.01, 1.65], pos=[-0.7, 1.4, 0.75], material=plaster)
    look.add(w, rounded_box([0.5, 0.75, 0.02], 0.006, per_m=1.2), wood, pos=[0.35, 0, -0.02])
    look.add(w, type=BOX, size=[0.47, 0.72, 0.42], pos=[0.37, 0, -0.46], material=paint)
    look.add(w, type=BOX, size=[0.45, 0.70, 0.04], pos=[0.39, 0, -0.86], material=dark)
    for y in np.linspace(-0.54, 0.54, 4):  # cupboard doors on the side the robot stands at, with handles
        look.add(w, rounded_box([0.01, 0.175, 0.19], 0.004), paint, pos=[-0.125, y, -0.24])
        look.add(w, rounded_box([0.01, 0.175, 0.17], 0.004), paint, pos=[-0.125, y, -0.62])
        look.add(w, type=CYL, size=[0.006, 0.05, 0], pos=[-0.145, y, -0.09], euler=[np.pi / 2, 0, 0], material=steel)
    look.add(w, rounded_box([0.47, 0.01, 0.42], 0.004), paint, pos=[0.37, -0.735, -0.46])

    # the griddle: a seasoned steel plate in a stainless frame. The top of the plate is the top of the box that touches
    hide(spec, names=("grill",))
    gx, gy = GRILL
    look.add(w, rounded_box([0.14, 0.18, 0.00975], 0.004, per_m=3), steel, pos=[gx, gy, 0.00975])
    look.add(w, rounded_box([0.134, 0.174, 0.0013], 0.001, per_m=3.5), iron, pos=[gx, gy, GRILL_TOP + 0.0001 - 0.0013], name="griddle")
    look.add(w, rounded_box([0.006, 0.17, 0.004], 0.003), steel, pos=[gx - 0.146, gy, 0.004])  # grease trough at the front

    # the dial: a chrome skirt and a black grip, on a ring of marks on the counter
    hide(spec, bodies=("dial",))
    dial = spec.body("dial")
    look.add(w, type=CYL, size=[0.042, 0.0006, 0], pos=[*k_dial_xy(spec), 0.0006], material=face)
    look.add(dial, revolve([(0, 0.02), (0.022, 0.02), (0.025, 0.018), (0.027, 0.004), (0.028, 0.0), (0, 0.0)], 40), chrome)
    look.add(dial, rounded_box([0.02, 0.0075, 0.015], 0.004), bakelite, pos=[0, 0, 0.035])
    look.add(dial, type=BOX, size=[0.008, 0.0012, 0.0006], pos=[0.011, 0, 0.0503], material=mark)

    # the plate: a flat dinner plate with a low rim
    hide(spec, names=("plate",))
    look.add(w, revolve([(0, PLATE_TOP - 0.0002), (0.07, PLATE_TOP - 0.0002), (0.088, PLATE_TOP + 0.0004), (0.097, PLATE_TOP + 0.0012),
                         (0.1, PLATE_TOP + 0.0006), (0.1, PLATE_TOP - 0.002), (0.085, 0.004), (0.065, 0.0), (0, 0.0)], 64),
             ceramic, pos=[*k.plate, 0])

    # the bell: a wooden base, a chrome dome, and a plunger on the button. It rises out of a brass ring in the counter
    hide(spec, bodies=("bell", "bell button"))
    bell_xy = spec.body("bell").pos[:2]
    look.add(w, revolve([(0.037, 0.0006), (0.042, 0.0006), (0.043, 0.0), (0.036, 0.0)], 48), brass, pos=[*bell_xy, 0])
    look.add(w, type=CYL, size=[0.037, 0.0003, 0], pos=[*bell_xy, 0.0003], material=dark)
    bell = spec.body("bell")
    look.add(bell, revolve([(0.0, 0.012), (0.033, 0.012), (0.035, 0.01), (0.035, 0.002), (0.033, 0.0), (0.0, 0.0)], 48), walnut)
    cap = [(0.031 * np.sin(a) / np.sin(1.24), 0.012 + 0.0328 * (np.cos(a) - np.cos(1.24))) for a in np.linspace(0, 1.24, 12)]
    look.add(bell, revolve(cap + [(0.0, 0.012)], 48), chrome)
    button = spec.body("bell button")
    look.add(button, type=CYL, size=[0.0028, 0.005, 0], pos=[0, 0, -0.001], material=chrome)
    look.add(button, revolve([(0, 0.01), (0.011, 0.01), (0.013, 0.008), (0.013, 0.005), (0.004, 0.004), (0, 0.004)], 32), chrome)

    # the food: a wavy slice of bacon, an egg, a fried egg with its yolk
    hide(spec, bodies=("bacon", "egg", "fried"))
    look.add(spec.body("bacon"), strip(0.03, 0.12, 0.010, 0.0024, 2.5, 48, phase=0.4), "bacon", name="bacon look")
    egg = [(0.022 * np.sqrt(max(0.0, 1 - t * t)) * (1 + 0.06 * t), 0.0285 * t) for t in np.linspace(1, -1, 24)]
    look.add(spec.body("egg"), revolve(egg, 40), shell)
    rng = np.random.default_rng(7)
    bumps = rng.normal(0, 0.05, 5)

    def blob(th):  # the outline of the white: between a circle and the box that touches
        c, s = np.cos(th), np.sin(th)
        r = 1 + sum(b * np.sin((i + 2) * th + i) for i, b in enumerate(bumps))
        return (r * 0.031 * np.sign(c) * abs(c) ** 0.7, r * 0.036 * np.sign(s) * abs(s) ** 0.7)
    white_profile = [(0, 0.0), (0.7, 0.0), (0.92, -0.0012), (1.0, -0.004), (0.98, -0.0068), (0.9, -0.0075), (0, -0.0075)]
    look.add(spec.body("fried"), revolve(white_profile, 64, footprint=blob), "egg white", name="white look")
    dome = [(0.014 * np.sin(a), -0.0015 + 0.009 * np.cos(a)) for a in np.linspace(0, np.pi / 2, 10)]
    look.add(spec.body("fried"), revolve(dome + [(0.0, -0.0015)], 40), "yolk", pos=[0.004, -0.004, 0], name="yolk look")
    runny = rng.normal(0, 0.09, 6)

    def puddle(th):  # raw, the white runs wider and thinner, at most about 1 cm past the box
        c, s = np.cos(th), np.sin(th)
        r = 1 + sum(b * np.sin((i + 2) * th + 2 * i) for i, b in enumerate(runny))
        return (r * 0.038 * np.sign(c) * abs(c) ** 0.85, r * 0.042 * np.sign(s) * abs(s) ** 0.85)
    raw_profile = [(0, -0.0047), (0.6, -0.0049), (0.88, -0.006), (1.0, -0.0073), (0.97, -0.0075), (0, -0.0075)]
    look.add(spec.body("fried"), revolve(raw_profile, 72, footprint=puddle), "raw white", name="raw white look")
    ball = [(0.0125 * np.sin(a), -0.0058 + 0.0105 * (1 + np.cos(a)) / 2 * 1.0) for a in np.linspace(0, 0.92 * np.pi, 14)]
    look.add(spec.body("fried"), revolve(ball + [(0.0, ball[-1][1])], 40), "raw yolk", pos=[0.004, -0.004, 0], name="raw yolk look")
    for name in FRIED_EGG:  # out of its shell, the egg is raw first
        spec.geom(name).group = TOUCHED

    # the cold drawer: a steel cabinet and a steel front on a white liner, with a ceramic cup for the egg
    hide(spec, names=("cabinet top", "cabinet back", "cabinet left", "cabinet right"), bodies=("drawer",))
    liner = look.material("liner", rgba=(0.86, 0.91, 0.95, 1), specular=0.35, shininess=0.5)
    gasket = look.material("gasket", rgba=(0.05, 0.05, 0.05, 1), specular=0.1)
    led = look.material("cold light", rgba=(0.3, 0.7, 1.0, 1), emission=1.0, specular=0)
    x0, x1, y0, y1, top = CABINET
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    look.add(w, rounded_box([(x1 - x0) / 2, (y1 - y0) / 2 - 0.0015, 0.005], 0.003, per_m=3), steel, pos=[cx, cy + 0.0015, top - 0.005])
    for x in (x0 + 0.005, x1 - 0.005):
        look.add(w, rounded_box([0.005, (y1 - y0) / 2 - 0.0015, top / 2 - 0.002], 0.003, per_m=3), steel, pos=[x, cy + 0.0015, top / 2 - 0.002])
    look.add(w, type=BOX, size=[(x1 - x0) / 2 - 0.01, 0.005, top / 2 - 0.005], pos=[cx, y1 - 0.005, top / 2], material=steel)
    look.add(w, type=BOX, size=[(x1 - x0) / 2 - 0.006, 0.001, 0.0035], pos=[cx, y0 + 0.002, top - 0.0045], material=gasket)
    look.add(w, type=CYL, size=[0.0025, 0.0006, 0], pos=[x1 - 0.025, y0 + 0.015, top + 0.0006], material=led)
    drawer = spec.body("drawer")
    dx, dy = (x1 - x0) / 2 - 0.012, (y1 - y0) / 2 - 0.012
    look.add(drawer, rounded_box([dx, dy, 0.0075], 0.002), liner, pos=[0, 0, 0.0075])
    look.add(drawer, rounded_box([dx, 0.004, 0.025], 0.002), liner, pos=[0, dy - 0.004, 0.04])
    for sx in (-1, 1):
        look.add(drawer, rounded_box([0.004, dy, 0.025], 0.002), liner, pos=[sx * (dx - 0.004), 0, 0.04])
    look.add(drawer, rounded_box([dx + 0.008, 0.006, top / 2 - 0.004], 0.004, per_m=3), steel, pos=[0, -dy - 0.006, top / 2])
    look.add(drawer, type=CYL, size=[0.008, 0.05, 0], pos=[0, -dy - 0.062, 0.06], euler=[0, np.pi / 2, 0], material=steel)
    for sx in (-0.045, 0.045):
        look.add(drawer, type=CYL, size=[0.0055, 0.025, 0], pos=[sx, -dy - 0.037, 0.06], euler=[np.pi / 2, 0, 0], material=steel)
    cup = k.cup_in_drawer - np.asarray(drawer.pos[:2])
    look.add(drawer, revolve([(0.0185, 0.027), (0.0215, 0.027), (0.025, 0.024), (0.0255, 0.016), (0.024, 0.015), (0.0185, 0.015)], 40),
             ceramic, pos=[*cup, 0])

    # the ticket printer: a dark body with rounded edges, a slot at the back under a cover, a light and a window in front.
    # The ticket lies on top with a red clip at the end toward the robot
    hide(spec, names=("printer",), bodies=("ticket",))
    body = look.material("printer plastic", rgba=(0.16, 0.17, 0.18, 1), specular=0.35, shininess=0.45)
    panel = look.material("printer top", rgba=(0.3, 0.31, 0.33, 1), specular=0.3, shininess=0.4)
    green = look.material("ready light", rgba=(0.2, 1.0, 0.35, 1), emission=1.0, specular=0)
    glass = look.material("display", rgba=(0.05, 0.12, 0.1, 1), specular=0.9, shininess=0.9, emission=0.15)
    px, py = k.printer
    look.add(w, rounded_box([0.07, 0.06, 0.09], 0.01), body, pos=[px, py, 0.09])
    look.add(w, rounded_box([0.062, 0.052, 0.0008], 0.0006), panel, pos=[px, py, 0.1795])
    look.add(w, rounded_box([0.012, 0.06, 0.006], 0.004), body, pos=[px + 0.058, py, 0.183])
    look.add(w, type=BOX, size=[0.0006, 0.04, 0.0018], pos=[px + 0.0455, py, 0.1818], material=gasket)
    look.add(w, type=CYL, size=[0.0015, 0.045, 0], pos=[px + 0.0442, py, 0.1835], euler=[np.pi / 2, 0, 0], material=steel)
    look.add(w, type=BOX, size=[0.0008, 0.035, 0.012], pos=[px - 0.0702, py + 0.008, 0.135], material=glass)
    look.add(w, type=CYL, size=[0.003, 0.0008, 0], pos=[px - 0.0702, py - 0.04, 0.135], euler=[0, np.pi / 2, 0], material=green)
    paper = look.material("ticket", texture="ticket", specular=0.05)
    clip = look.material("clip", rgba=(0.75, 0.12, 0.1, 1), specular=0.5, shininess=0.6)
    ticket = spec.body("ticket")
    look.add(ticket, rounded_box([0.05, 0.035, 0.0005], 0.0003, k=2, fit=True), paper, pos=[0.05, 0, 0.0006])
    look.add(ticket, rounded_box([0.02, 0.005, 0.015], 0.003), clip, pos=[0, 0, 0.017])

    # things on the far side of the counter and on the wall, out of the arm's reach, so they need nothing that touches
    crock = look.material("crock", rgba=(0.35, 0.45, 0.55, 1), specular=0.6, shininess=0.7)
    spoon = look.material("spoon wood", texture="kitchen_wood", rgba=(0.85, 0.7, 0.5, 1), specular=0.2)
    leaf = look.material("leaf", rgba=(0.22, 0.45, 0.18, 1), specular=0.25, shininess=0.3)
    pot = look.material("terracotta", rgba=(0.7, 0.38, 0.25, 1), specular=0.15)
    look.add(w, revolve([(0.0, 0.002), (0.045, 0.002), (0.048, 0.01), (0.05, 0.15), (0.047, 0.152), (0.0, 0.152)], 40), crock, pos=[0.78, 0.6, 0])
    for angle, lean in ((0.3, 0.2), (2.3, 0.25), (4.2, 0.15)):
        tip = [0.78 + 0.02 * np.cos(angle), 0.6 + 0.02 * np.sin(angle)]
        look.add(w, type=CYL, size=[0.005, 0.1, 0], pos=[*tip, 0.19], euler=[lean * np.sin(angle), -lean * np.cos(angle), 0], material=spoon)
        look.add(w, type=ELLIPSOID, size=[0.018, 0.012, 0.03], pos=[tip[0] + 0.06 * lean * np.cos(angle), tip[1] + 0.06 * lean * np.sin(angle), 0.3],
                 euler=[lean * np.sin(angle), -lean * np.cos(angle), 0], material=spoon)
    look.add(w, revolve([(0.0, 0.001), (0.04, 0.001), (0.05, 0.1), (0.054, 0.1), (0.054, 0.11), (0.0, 0.11)], 40), pot, pos=[0.78, -0.62, 0])
    rng = np.random.default_rng(11)
    for _ in range(14):
        a, r, z = rng.uniform(0, 2 * np.pi), rng.uniform(0, 0.04), rng.uniform(0.12, 0.2)
        look.add(w, type=ELLIPSOID, size=[0.022, 0.011, 0.004], pos=[0.78 + r * np.cos(a), -0.62 + r * np.sin(a), z],
                 euler=[rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), a], material=leaf)
    for i, (x, h) in enumerate(((0.72, 0.07), (0.66, 0.09))):  # salt and pepper
        look.add(w, revolve([(0.0, 0.0), (0.016, 0.0), (0.016, h * 0.75), (0.012, h), (0.0, h)], 28), ceramic if i == 0 else dark, pos=[x, 0.68, 0])
    return look


def k_dial_xy(spec):
    return spec.body("dial").pos[:2]


def show(model, food, hot):
    """Draws what the rules say: how done the food is, and whether the griddle is hot. Changes no physics."""
    bacon, egg = food.get("bacon", "raw"), food.get("egg", "whole")
    model.mat_rgba[model.material("bacon").id] = FOOD_LOOK["bacon"][bacon]
    fried = egg in ("cooked", "burnt")
    for names, seen in ((RAW_EGG, not fried), (FRIED_EGG, fried)):  # group 3 is left out of the cameras
        for name in names:
            model.geom_group[model.geom(name).id] = 2 if seen else TOUCHED
    if fried:
        model.mat_rgba[model.material("egg white").id] = FOOD_LOOK["white"][egg]
        model.mat_rgba[model.material("yolk").id] = FOOD_LOOK["yolk"][egg]
    griddle = model.material("griddle").id
    model.mat_emission[griddle] = 0.12 if hot else 0.0
    model.mat_rgba[griddle] = (1.0, 0.82, 0.72, 1) if hot else (1, 1, 1, 1)
