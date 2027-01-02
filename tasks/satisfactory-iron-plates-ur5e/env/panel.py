"""Visual workcell parts in metres. Only the simulator owns contacts and scoring."""

import math
from collections import defaultdict

from pxr import Gf, Sdf, UsdGeom, UsdShade

from env.lettering import ink_faces

PANEL = "/World/Panel"
_READOUTS = (
    # Game field, label, horizontal center, units, values (first is default).
    ("capacity", "GRID", 0.424, "MW", (5, 9)),
    ("deadline_seconds", "LIMIT", 0.466, "S", (None, 29, 21)),
)

# Linear RGB, metalness, roughness, optional LED emission.
_FINISH = {
    "Graphite": ((0.039, 0.053, 0.062), 0.45, 0.52),
    "Rubber": ((0.009, 0.012, 0.015), 0.02, 0.73),
    "Steel": ((0.56, 0.60, 0.62), 0.90, 0.29),
    "Zinc": ((0.39, 0.43, 0.47), 0.81, 0.42),
    "ColdSteel": ((0.51, 0.57, 0.62), 0.82, 0.31),
    "Cast": ((0.35, 0.286, 0.243), 0.76, 0.53),
    "Enamel": ((0.068, 0.103, 0.128), 0.26, 0.38),
    "Porcelain": ((0.82, 0.81, 0.73), 0.01, 0.54),
    "Amber": ((0.91, 0.255, 0.021), 0.18, 0.38),
    "Blue": ((0.014, 0.27, 0.42), 0.22, 0.39),
    "On": ((0.19, 1, 0.33), 0.01, 0.28, (0.45, 4, 0.64)),
    "Trip": ((1, 0.017, 0.004), 0.02, 0.28, (5, 0.055, 0.01)),
    "Display": ((0.50, 0.92, 0.95), 0, 0.35, (0.4, 1.4, 1.6)),
}


def _finish(stage, name):
    path = f"/World/PanelLooks/{name}"
    material = UsdShade.Material.Get(stage, path)
    if not material:
        UsdGeom.Scope.Define(stage, "/World/PanelLooks")
        material = UsdShade.Material.Define(stage, path)
        shader = UsdShade.Shader.Define(stage, path + "/Surface")
        shader.CreateIdAttr("UsdPreviewSurface")
        rgb, metal, rough, *light = _FINISH[name]
        color = Sdf.ValueTypeNames.Color3f
        shader.CreateInput("diffuseColor", color).Set(Gf.Vec3f(*rgb))
        shader.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(metal)
        shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(rough)
        if light:
            shader.CreateInput("emissiveColor", color).Set(Gf.Vec3f(*light[0]))
        material.CreateSurfaceOutput().ConnectToSource(
            shader.ConnectableAPI(), "surface"
        )
    return material


class _Parts:
    """Batch static shapes by finish, keeping moving displays separate."""

    def __init__(self):
        self.groups = defaultdict(lambda: ([], [], []))

    def face(self, mat, points):
        verts, counts, indices = self.groups[mat]
        counts.append(len(points))
        indices.extend(range(len(verts), len(verts) + len(points)))
        verts.extend(points)

    def strip(self, mat, lower, upper):
        for j in range(len(lower)):
            self.face(mat, [lower[j - 1], lower[j], upper[j], upper[j - 1]])

    def bevel(self, mat, x, y, z, w, h, t, r=0.001, taper=0):
        # z is the bottom. Top chamfer and clipped corners catch task lighting.
        r = min(r, min(w, h) * 0.18, t * 0.44)

        def loop(a, b, c):
            d = min(a, b, r * 1.6)
            return [
                (x + i, y + j, c)
                for i, j in [
                    (-a + d, -b),
                    (a - d, -b),
                    (a, -b + d),
                    (a, b - d),
                    (a - d, b),
                    (-a + d, b),
                    (-a, b - d),
                    (-a, -b + d),
                ]
            ]

        bottom = loop(w / 2, h / 2, z)
        shoulder = loop(w / 2 - taper, h / 2 - taper, z + t - r)
        top = loop(w / 2 - taper - r, h / 2 - taper - r, z + t)
        self.face(mat, bottom[::-1])
        self.strip(mat, bottom, shoulder)
        self.strip(mat, shoulder, top)
        self.face(mat, top)

    def collar(self, mat, x, y, z, r, t, bore=0, n=48):
        def ring(radius, height):
            return [
                (
                    x + radius * math.cos(j * math.tau / n),
                    y + radius * math.sin(j * math.tau / n),
                    height,
                )
                for j in range(n)
            ]

        bottom, top = ring(r, z), ring(r, z + t)
        self.strip(mat, bottom, top)
        if bore:
            inner = ring(bore, z + t)
            self.strip(mat, top, inner)
            self.strip(mat, inner, ring(bore, z))
        else:
            self.face(mat, top)
            self.face(mat, bottom[::-1])

    def cable(self, mat, x, y0, y1, z, r):
        def ring(y):
            return [
                (
                    x + r * math.cos(a * math.tau / 20),
                    y,
                    z - r * math.sin(a * math.tau / 20),
                )
                for a in range(20)
            ]

        self.strip(mat, ring(y0), ring(y1))

    def stamp(self, text, x, y, z, height, mat="Porcelain"):
        for poly in ink_faces(text, height):
            self.face(mat, [(x + u, y + v, z) for u, v in poly])

    def write(self, stage, path):
        UsdGeom.Xform.Define(stage, path)
        for name, (verts, counts, indices) in self.groups.items():
            mesh = UsdGeom.Mesh.Define(stage, path + "/" + name)
            mesh.CreatePointsAttr(verts)
            mesh.CreateFaceVertexCountsAttr(counts)
            mesh.CreateFaceVertexIndicesAttr(indices)
            mesh.CreateSubdivisionSchemeAttr("none")
            mesh.CreateDoubleSidedAttr(True)
            mesh.CreateExtentAttr(UsdGeom.PointBased.ComputeExtent(verts))
            mesh.CreateDisplayColorAttr([Gf.Vec3f(*_FINISH[name][0])])
            UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(_finish(stage, name))


def _visible(stage, path, show):
    attr = UsdGeom.Imageable(stage.GetPrimAtPath(path)).GetVisibilityAttr()
    state = "inherited" if show else "invisible"
    if attr.Get() != state:
        attr.Set(state)


def build_panel(stage):
    """Create the console, the two readout trays, and their initial empty slots."""
    UsdGeom.Xform.Define(stage, PANEL)
    p = _Parts()
    for x, y, n, label, accent in [
        (0.226, 0.160, 6, "INGOTS", "Amber"),
        (0.681, 0.158, 4, "PLATES", "Blue"),
    ]:
        p.bevel("Zinc", x, y, 0, 0.166, 0.222, 0.004)
        p.bevel("Rubber", x, y, 0.004, 0.160, 0.216, 0.002)
        for sign in (-1, 1):
            p.bevel("Steel", x + sign * 0.0815, y, 0.003, 0.003, 0.222, 0.017)
            p.bevel("Steel", x, y + sign * 0.1095, 0.003, 0.161, 0.003, 0.017)
        p.bevel("Enamel", x, y + 0.125, 0, 0.139, 0.027, 0.021)
        p.bevel(accent, x - 0.058, y + 0.125, 0.021, 0.012, 0.025, 0.0003)
        p.stamp(label, x, y + 0.125, 0.0211, 0.012)
        for side in (-1, 1):
            p.collar("Zinc", x + 0.050 * side, y + 0.125, 0.021, 0.0025, 0.001, n=8)
        for i in range(n):
            cx = x + (0.038 if i % 2 else -0.038)
            cy = y + (i // 2 - (n // 2 - 1) / 2) * (0.066 if n == 6 else 0.098)
            for j in (-1, 0, 1):
                p.bevel("Graphite", cx + j * 0.018, cy, 0.006, 0.010, 0.052, 0.001)
            product = _Parts()
            if n == 6:
                product.bevel("Cast", cx, cy, 0.007, 0.061, 0.043, 0.024, 0.002, 0.005)
                product.stamp("FE", cx, cy, 0.0311, 0.008, "Graphite")
            else:
                product.bevel("ColdSteel", cx, cy, 0.007, 0.063, 0.087, 0.008, 0.0009)
                product.stamp("FE", cx - 0.017, cy - 0.033, 0.0151, 0.006, "Zinc")
            path = f"{PANEL}/{label}{i}"
            product.write(stage, path)
            _visible(stage, path, False)

    p.bevel("Graphite", 0.445, 0.28, 0, 0.272, 0.110, 0.022, 0.002)
    p.bevel("Enamel", 0.445, 0.28, 0.022, 0.270, 0.108, 0.002)
    for value in (0, 2, 4):
        count = _Parts()
        count.stamp(str(value), 0.734, 0.283, 0.0212, 0.016, "Display")
        counter = f"{PANEL}/Score{value}"
        count.write(stage, counter)
        _visible(stage, counter, value == 0)
    for x, label, accent in [(0.35, "SMELT", "Amber"), (0.54, "PRESS", "Blue")]:
        p.collar("Steel", x, 0.28, 0.024, 0.039, 0.003, 0.034)
        p.collar("Rubber", x, 0.28, 0.027, 0.038, 0.002, 0.034)
        p.collar(accent, x, 0.28, 0.029, 0.037, 0.0005, 0.035)
        p.stamp(label, x, 0.234, 0.0241, 0.009)
        p.cable("Rubber", x, 0.334, 0.536, 0.011, 0.008)
        for j in range(6):
            p.cable(
                "Zinc" if j == 0 else "Graphite",
                x,
                0.334 + j * 0.004,
                0.337 + j * 0.004,
                0.011,
                0.010,
            )
    for x in (0.315, 0.575):
        for y in (0.233, 0.327):
            p.collar("Steel", x, y, 0.024, 0.003, 0.001, n=8)
            p.collar("Rubber", x, y, 0.025, 0.0015, 0.0002, n=6)
    p.bevel("Rubber", 0.445, 0.281, 0.024, 0.089, 0.087, 0.002)
    p.stamp("LINE 01", 0.445, 0.311, 0.0261, 0.008)
    p.stamp("FAULT", 0.445, 0.246, 0.0261, 0.007)
    for field, label, x, unit, choices in _READOUTS:
        p.stamp(label, x, 0.294, 0.0261, 0.007)
        p.bevel("Graphite", x, 0.277, 0.026, 0.040, 0.021, 0.0006)
        for value in choices:
            screen = _Parts()
            digits = "--" if value is None else str(value)
            screen.stamp(f"{digits} {unit}", x, 0.277, 0.0267, 0.0115, "Display")
            path = f"{PANEL}/{field}_{value}"
            screen.write(stage, path)
            _visible(stage, path, value == choices[0])
    for i, name in enumerate(("smelter", "tripped", "constructor")):
        x = 0.445 + 0.028 * (i - 1)
        y = 0.311 if i != 1 else 0.259
        p.collar("Steel", x, y, 0.026, 0.0055, 0.001)
        p.collar("Graphite", x, y, 0.027, 0.004, 0.001)
        lamp = _Parts()
        lamp.collar("Trip" if i == 1 else "On", x, y, 0.028, 0.004, 0.0005)
        lamp.write(stage, PANEL + "/" + name)
        _visible(stage, PANEL + "/" + name, False)
    p.write(stage, PANEL + "/Station")


def update_panel(stage, game):
    """Reflect the state at observation or render time, never change physics."""
    for label, n, count in [("INGOTS", 6, game.ingots), ("PLATES", 4, game.plates)]:
        for i in range(n):
            _visible(stage, f"{PANEL}/{label}{i}", i < count)
    for value in (0, 2, 4):
        _visible(stage, f"{PANEL}/Score{value}", value == game.plates)
    fault = game.tripped or getattr(game, "expired", False)
    _visible(stage, PANEL + "/tripped", fault)
    for name in ("smelter", "constructor"):
        _visible(stage, PANEL + "/" + name, getattr(game, name) and not fault)
    for field, _, _, _, choices in _READOUTS:
        reading = getattr(game, field, choices[0])
        for value in choices:
            _visible(stage, f"{PANEL}/{field}_{value}", value == reading)
