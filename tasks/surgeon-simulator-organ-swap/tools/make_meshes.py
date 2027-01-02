"""Small original shape generators used by the task's visual-only MuJoCo scene.

    python tools/make_meshes.py --out render/assets/visual

All outputs are original geometry generated from parametric equations. They
carry no texture coordinates; MuJoCo materials shade the smooth surfaces.
"""
import argparse
import math
from pathlib import Path
import numpy as np


def write_obj(path, vertices, faces):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="ascii", newline="\n") as f:
        f.write("# original parametric Game2Sim surgical bench visual mesh\n")
        for x, y, z in vertices:
            f.write(f"v {x:.7f} {y:.7f} {z:.7f}\n")
        for face in faces:
            f.write("f " + " ".join(str(int(i) + 1) for i in face) + "\n")


def grid_faces(nu, nv, wrap_u=False):
    """Triangles for a (nu+1) x (nv+1) parameter grid with optional u wrap."""
    cols = nu if wrap_u else nu + 1
    faces = []
    for i in range(nv):
        for j in range(nu):
            j2 = (j + 1) % cols if wrap_u else j + 1
            a = i * cols + j; b = (i + 1) * cols + j; c = (i + 1) * cols + j2; d = i * cols + j2
            if wrap_u and j == nu - 1:
                # wrap_u expects exactly nu columns, not nu+1
                raise ValueError("wrapped grid stores nu columns")
            faces.append((a, b, c)); faces.append((a, c, d))
    return faces


def ellipsoid(rx, ry, rz, nu=48, nv=24):
    """Smooth UV ellipsoid with poles along z."""
    v = [(0.0, 0.0, rz)]
    for i in range(1, nv):
        th = math.pi * i / nv
        for j in range(nu):
            ph = 2 * math.pi * j / nu
            v.append((rx * math.sin(th) * math.cos(ph), ry * math.sin(th) * math.sin(ph), rz * math.cos(th)))
    v.append((0.0, 0.0, -rz)); last = len(v) - 1
    faces = []
    for j in range(nu):
        j2 = (j + 1) % nu
        faces.append((0, 1 + j, 1 + j2))
    for i in range(nv - 2):
        a = 1 + i * nu; b = a + nu
        for j in range(nu):
            j2 = (j + 1) % nu
            faces.append((a + j, b + j, b + j2)); faces.append((a + j, b + j2, a + j2))
    a = 1 + (nv - 2) * nu
    for j in range(nu):
        j2 = (j + 1) % nu
        faces.append((last, a + j2, a + j))
    return v, faces


def torus(R, r, nu=64, nv=20, rx=1.0, ry=1.0, rz=1.0):
    v = []
    for i in range(nu):
        th = 2 * math.pi * i / nu
        for j in range(nv):
            ph = 2 * math.pi * j / nv
            rr = R + rx * r * math.cos(ph)
            v.append((rr * math.cos(th), ry * rr * math.sin(th), rz * r * math.sin(ph)))
    faces = []
    for i in range(nu):
        i2 = (i + 1) % nu
        for j in range(nv):
            j2 = (j + 1) % nv
            a = i * nv + j; b = i2 * nv + j; c = i2 * nv + j2; d = i * nv + j2
            faces.append((a, b, c)); faces.append((a, c, d))
    return v, faces


def lathe(profile, n=64, cap_bottom=True, cap_top=True):
    """Revolve a list of (radius,z) points about z."""
    v, faces = [], []
    rings = []
    for radius, z in profile:
        if abs(radius) < 1e-12:
            rings.append([len(v)]); v.append((0.0, 0.0, z))
        else:
            ring = []
            for j in range(n):
                th = 2 * math.pi * j / n; ring.append(len(v)); v.append((radius * math.cos(th), radius * math.sin(th), z))
            rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        for j in range(n):
            j2 = (j + 1) % n
            if len(a) == 1:
                faces.append((a[0], b[j2], b[j]))
            elif len(b) == 1:
                faces.append((a[j], a[j2], b[0]))
            else:
                faces.append((a[j], b[j], b[j2])); faces.append((a[j], b[j2], a[j2]))
    if cap_bottom and len(rings[0]) > 1:
        c = len(v); v.append((0.0, 0.0, profile[0][1]))
        for j in range(n):
            faces.append((c, rings[0][(j + 1) % n], rings[0][j]))
    if cap_top and len(rings[-1]) > 1:
        c = len(v); v.append((0.0, 0.0, profile[-1][1]))
        for j in range(n):
            faces.append((c, rings[-1][j], rings[-1][(j + 1) % n]))
    return v, faces


def tube(points, radius, sides=12, caps=True):
    """Sweep a circular section along a polyline, using a stable projected frame."""
    pts = [np.asarray(p, dtype=float) for p in points]
    v, rings = [], []
    prev_n = None
    for i, p in enumerate(pts):
        if i == 0: t = pts[1] - pts[0]
        elif i == len(pts) - 1: t = pts[-1] - pts[-2]
        else: t = pts[i + 1] - pts[i - 1]
        t /= np.linalg.norm(t)
        if prev_n is None:
            ref = np.array([0.0, 0.0, 1.0]) if abs(t[2]) < .9 else np.array([1.0, 0.0, 0.0])
            n = np.cross(t, ref)
        else:
            n = prev_n - np.dot(prev_n, t) * t
        n /= np.linalg.norm(n); b = np.cross(t, n); prev_n = n
        ring = []
        for j in range(sides):
            a = 2 * math.pi * j / sides
            ring.append(len(v)); v.append(tuple(p + radius * (math.cos(a) * n + math.sin(a) * b)))
        rings.append(ring)
    faces = []
    for a, b in zip(rings, rings[1:]):
        for j in range(sides):
            j2 = (j + 1) % sides
            faces.append((a[j], b[j], b[j2])); faces.append((a[j], b[j2], a[j2]))
    if caps:
        for ring, p, flip in ((rings[0], pts[0], True), (rings[-1], pts[-1], False)):
            c = len(v); v.append(tuple(p))
            for j in range(sides):
                j2 = (j + 1) % sides
                faces.append((c, ring[j2], ring[j]) if flip else (c, ring[j], ring[j2]))
    return v, faces


def rounded_rect_path(w, d, r, z=0.0, n_corner=8):
    pts = []
    for cx, cy, a0 in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180), (w / 2 - r, -d / 2 + r, 270)):
        for i in range(n_corner + 1):
            a = math.radians(a0 + 90 * i / n_corner)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    pts.append(pts[0])
    return pts


def save(name, data, out):
    write_obj(Path(out) / (name + ".obj"), *data)


def make(out):
    out = Path(out)
    # Soft operating-table cushions and a draped torso/leg silhouette.
    save("cushion", ellipsoid(0.205, 0.303, 0.034, 56, 20), out)
    save("drape_torso", ellipsoid(0.215, 0.205, 0.083, 64, 28), out)
    save("drape_chest", ellipsoid(0.205, 0.145, 0.076, 64, 24), out)
    save("drape_hips", ellipsoid(0.192, 0.150, 0.066, 64, 24), out)
    save("drape_shoulder", ellipsoid(0.075, 0.105, 0.080, 40, 20), out)
    save("screen_dome", ellipsoid(0.179, 0.179, 0.067, 56, 22), out)
    # Lamps, wall clock, dial rims, and the waste bowl.
    save("lamp_bezel", lathe([(0.250, 0.000), (0.274, 0.006), (0.278, 0.026), (0.259, 0.073), (0.242, 0.083), (0.232, 0.072), (0.237, 0.035), (0.250, 0.000)], 72, cap_bottom=False, cap_top=False), out)
    save("lamp_od", [(0.0,0)], out) if False else None
    # simpler closed lamp housing body (ellipsoid flattened)
    save("lamp_body", ellipsoid(0.273, 0.273, 0.052, 64, 22), out)
    save("lamp_diffuser", ellipsoid(0.193, 0.193, 0.012, 56, 14), out)
    save("clock_rim", torus(0.137, 0.012, 64, 16, 1, 1, 1), out)
    save("round_tray", lathe([(0.0, 0.0), (0.075, 0.0), (0.111, 0.005), (0.125, 0.019), (0.127, 0.026), (0.120, 0.028), (0.110, 0.016), (0.099, 0.010), (0.0, 0.009)], 64, False, False), out)
    # Curved headline boom and equipment handles.
    save("boom_elbow", torus(0.34, 0.050, 56, 18, 1.0, 1.0, .66), out)
    # Monitor shells and IV bag.
    save("monitor_back", ellipsoid(0.173, 0.044, 0.113, 40, 14), out)
    save("iv_bag", ellipsoid(0.058, 0.032, 0.098, 36, 18), out)
    # Control knobs, dial caps, bottle shoulders, and small rounded accessories.
    save("knob", ellipsoid(0.032, 0.032, 0.021, 32, 14), out)
    save("cap", lathe([(0.0,0.0),(0.021,0.0),(0.027,0.006),(0.026,0.014),(0.017,0.021),(0.0,0.022)], 32), out)
    save("bottle_shoulder", lathe([(0.032,0.0),(0.037,0.025),(0.030,0.052),(0.019,0.071),(0.017,0.081),(0.017,0.091)], 40, False, False), out)
    save("stethoscope_ring", torus(0.055, 0.009, 48, 14), out)
    save("bulb", ellipsoid(0.028, 0.028, 0.045, 32, 16), out)
    # Perforations or seams on sterile mats via small beads (reuse ellipsoid).
    save("eye_rim", torus(0.021, 0.006, 32, 12), out)
    # Receiver rim, IV-bag hanger, hosed loop, and organic phantom shells.
    save("waste_rim", torus(0.066, 0.006, 64, 16), out)
    save("iv_ring", torus(0.034, 0.008, 48, 14, 1, 1, .8), out)
    save("tubing_coil", torus(0.085, 0.012, 56, 14, 1, 1, 1), out)
    v, f = ellipsoid(.033, .041, .017, 56, 28); vv = []
    for x, y, z in v:
        t = .5 + .5 * y / .041
        xx = x * (.76 + .24 * t) * (1 - .10 * math.exp(-((y + .018) / .018) ** 2))
        zz = z * (.82 + .18 * t)
        vv.append((xx, y, zz + .003 * xx / .033))
    save("liver_phantom", (vv, f), out)
    v, f = ellipsoid(.030, .036, .015, 56, 28); vv = []
    for x, y, z in v:
        notch = math.exp(-(y / .012) ** 2 - (z / .010) ** 2)
        xx = x * (1 - .42 * notch) if x > 0 else x
        vv.append((xx + .003 * math.exp(-(y / .020) ** 2), y, z))
    save("kidney_phantom", (vv, f), out)
    print("wrote", len(list(out.glob("*.obj"))), "original visual meshes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="render/assets/visual", type=Path)
    args = parser.parse_args(); make(args.out)
