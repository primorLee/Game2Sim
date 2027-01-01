"""Physical output fixtures. Recipe events put rigid parts into and out of stock."""

from env.arm import p

BINS = {"plate": (-0.245, 0.0083), "gear": (-0.048, 0.017), "belt": (0.151, 0.025)}
BRIGHT = (0.55, 0.64, 0.70, 1)


def build_bins(w):
    w.products = {k: [] for k in BINS}
    w.trays = {}
    for kind, (y, h) in BINS.items():
        w.trays[kind] = w.block((0.787, y, 0.0015), (0.149, 0.154, 0.003), (0.18, 0.23, 0.25, 1))
        for side in (-1, 1):
            w.block((0.787 + side * 0.071, y, 0.018), (0.007, 0.155, 0.036), BRIGHT)
            w.block((0.787, y + side * 0.074, 0.018), (0.148, 0.006, 0.036), BRIGHT)


def counts(g):
    return {"plate": g.plates, "gear": g.gears, "belt": g.belts}


def issue(w, kind, index):
    b = w.b
    y, h = BINS[kind]
    z = 0.003 + h * 0.5 + 0.002
    x = 0.787
    if kind == "belt":
        x += (index - 0.5) * 0.059
    elif index:
        z = max(b.getBasePositionAndOrientation(body)[0][2] for body in w.products[kind]) + h + 0.002
    if kind == "gear":
        col = b.createCollisionShape(p.GEOM_CYLINDER, radius=0.056, height=h)
        vis = b.createVisualShape(p.GEOM_CYLINDER, radius=0.056, length=h, rgbaColor=BRIGHT)
        body = b.createMultiBody(0.092, col, vis, (x, y, z))
    elif kind == "belt":
        body = w.block((x, y, z), (0.057, 0.124, h), BRIGHT, 0.095)
    else:
        body = w.block((x, y, z), (0.102, 0.098, h), BRIGHT, 0.076)
    b.changeDynamics(body, -1, restitution=0, lateralFriction=0.85)
    return body


def sync(w, g):
    for kind, n in counts(g).items():
        parts = w.products[kind]
        while len(parts) > n:
            w.b.removeBody(parts.pop())
        while len(parts) < n:
            parts.append(issue(w, kind, len(parts)))


def in_trays(w):
    for kind, parts in w.products.items():
        for body in parts:
            x, y, z = w.b.getBasePositionAndOrientation(body)[0]
            if abs(x - 0.787) > 0.046 or abs(y - BINS[kind][0]) > 0.041 or not 0.004 < z < 0.058:
                return False
    return True


def supported(w):
    b = w.b
    return len(w.products["belt"]) == 2 and all(
        any(c[9] > 0.01 for c in b.getContactPoints(body, w.trays["belt"]))
        and max(abs(v) for v in b.getBaseVelocity(body)[0]) < 0.01
        for body in w.products["belt"]
    )
