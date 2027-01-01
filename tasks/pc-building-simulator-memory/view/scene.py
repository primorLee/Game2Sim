"""An original electronics service bench. Chips and key caps follow Bullet joints."""

from .camera import Camera
from .geometry import DARK, STEEL, Scene, X, Y, Z, body_pose, pose, rot
from .panda_view import frame, panda, update

INK = "19242e"
COPPER = "b48848"
AQUA = "58e0ce"
PCB = "285d50"
TEXT = "e0e8e5"


def module(s, name, capacity, rate):
    s.group(name)
    shade = "9d442b" if name == "faulty" else "20624b"
    s.box((0, 0, 0), (0.132, 0.022, 0.070), shade, 0.0018)
    for sign in (-1, 1):
        for j in range(8):
            x = (j - 3.5) * 0.015
            s.box((x, 0.011 * sign, 0.0001), (0.012, 0.002, 0.022), "1d2427", 0.0005)
            for k in (-1, 1):
                s.box((x, 0.0114 * sign, k * 0.011), (0.009, 0.0006, 0.00055), STEEL)
        for j in range(40):
            if j == 16:
                continue
            s.box(
                ((j - 19.5) * 0.00306, 0.0111 * sign, -0.030),
                (0.00165, 0.0009, 0.0083),
                "e7b963",
                metal=0.7,
            )
    s.box((0, 0, 0.023), (0.131, 0.024, 0.023), shade, 0.001)
    for x in (-0.059, 0.059):
        s.box((x, 0, 0.033), (0.011, 0.023, 0.003), DARK, 0.001)
    word = "FAILED" if name == "faulty" else f"{capacity} GB  {rate}"
    s.tag((0, 0, 0.03525), 0.107, 0.021, word, ("f2ccb9" if name == "faulty" else "f0f8e8"), INK)
    s.tag((0, -0.01215, 0.023), 0.093, 0.016, word, shade, "fffff8", u=X, v=Z)
    s.tag((0, 0.01215, 0.023), 0.093, 0.016, word, shade, "fffff8", u=-X, v=Z)


def workbench(s, scene):
    s.box(
        (0.34, 0, -0.032),
        (1.4, 1.42, 0.064),
        (1.04, 1.06, 1.18),
        0.006,
        tex="oak_wood_planks",
        scale=1.63,
    )
    s.box((0.438, -0.017, 0.0001), (0.638, 0.721, 0.0002), "295461")
    for i in range(13):
        x = 0.163 + i * 0.047
        s.box((x, -0.328, 0.00035), (0.0005, 0.084, 0.0002), "63959a")
    for j in range(4):
        s.box((0.438, -0.289 - j * 0.024, 0.00035), (0.564, 0.0006, 0.0002), "63959a")
    s.tag((0.26, -0.327, 0.0006), 0.169, 0.029, "ESD   /   SERVICE", "295461", "96b5ae")
    s.box(
        (0.4, 0.817, 0.54), (4, 0.065, 2.74), (1.1, 1.17, 1.21), tex="painted_plaster_wall", scale=1.90
    )
    s.box(
        (-0.46, -0.32, 0.37),
        (0.056, 3.04, 2.89),
        (1.11, 1.12, 1.05),
        tex="painted_plaster_wall",
        scale=1.8,
    )
    s.box((0, 0, -0.80), (5, 5, 0.1), (0.82, 0.8, 0.83), tex="oak_wood_planks", scale=2.8)
    # Oscilloscope and a laminated order card at the back of the bench.
    s.box((0.489, 0.510, 0.047), (0.272, 0.146, 0.094), "4a535b", 0.008)
    for i in range(9):
        s.box((0.5 + i * 0.011, 0.435, 0.048), (0.005, 0.003, 0.054), DARK)
    s.box((0.48, 0.534, 0.199), (0.351, 0.038, 0.228), INK, 0.007)
    s.box((0.48, 0.512, 0.199), (0.329, 0.008, 0.207), "112432", 0.003)
    s.tag((0.48, 0.507, 0.260), 0.282, 0.041, "MEMORY  SERVICE", "112432", TEXT, u=X, v=Z)
    s.tag((0.48, 0.506, 0.189), 0.274, 0.067, f"MIN   {scene['order_gb']} GB", "112432", AQUA, u=X, v=Z)
    s.tag(
        (0.48, 0.506, 0.123),
        0.251,
        0.024,
        "REMOVE    /    FIT    /    POST",
        "112432",
        "aac5c2",
        u=X,
        v=Z,
    )
    s.tag((0.474, -0.312, 0.0009), 0.194, 0.046, f"ORDER     {scene['order_gb']} GB", "f9f1d2", INK)
    s.box((0.843, 0.481, 0.25), (0.051, 0.051, 0.50), "9aa4ad", 0.003, metal=0.7)
    s.box((0.843, 0.255, 0.487), (0.07, 0.479, 0.038), "303d48", 0.007)
    s.box((0.843, 0.244, 0.464), (0.052, 0.441, 0.009), "e6f5ff", 0.003, glow=2.0)
    for k in range(2):
        s.box((0.847, -0.103 + k * 0.068, 0.013), (0.136, 0.042, 0.026), ("cd7b39", DARK)[k], 0.011)
        s.cyl((0.762, -0.103 + k * 0.068, 0.013), 0.006, 0.073, STEEL, X, metal=0.7)
    for j in range(3):
        s.box((0.815, -0.325 + j * 0.053, 0.012), (0.129, 0.05, 0.024), DARK, 0.004)
        for k in range(5):
            s.fastener((0.768 + k * 0.023, -0.325 + j * 0.053, 0.025), 0.006)
    s.box((0.377, 0.724, 0.323), (1.26, 0.027, 0.58), "3d4e55", 0.006)
    for i in range(19):
        for j in range(7):
            s.cyl((-0.15 + i * 0.058, 0.709, 0.17 + 0.061 * j), 0.005, 0.003, "131d22", Y, 8)
    for i in range(6):
        x = 0.059 + i * 0.061
        s.cyl((x, 0.666, 0.404), 0.012, 0.177, STEEL, metal=0.7)
        s.cyl((x, 0.666, 0.297), 0.025, 0.139, ("d98536", "202c35", "3d7b76")[i % 3])
        s.pipe([(x, 0.709, 0.355), (x, 0.659, 0.355), (x, 0.659, 0.379)], 0.007, STEEL)
    for i in range(3):
        s.box((0.222, -0.482 + i * 0.055, 0.027), (0.234, 0.051, 0.054), "43525d", 0.003)
        for j in range(4):
            s.cyl((0.147 + j * 0.051, -0.482 + i * 0.055, 0.066), 0.012, 0.037, STEEL, metal=0.7)


def cooler(s, x, y, z, r):
    import math

    s.cyl((x, y, z), r, 0.008, INK, n=40)
    for j in range(11):
        a = j * math.tau / 11
        s.box(
            (x + r * 0.56 * math.cos(a), y + r * 0.56 * math.sin(a), z + 0.005),
            (r * 0.70, r * 0.169, 0.003),
            "51626c",
            0.001,
            R=rot(Z, a + 0.36),
            metal=0.3,
        )
    s.cyl((x, y, z + 0.007), r * 0.265, 0.006, "232934", n=32)
    s.cyl((x, y, z + 0.011), r * 0.19, 0.002, STEEL, n=24, metal=0.66)
    for i in (-1, 1):
        for j in (-1, 1):
            s.fastener((x + i * r * 0.927, y + j * r * 0.927, z + 0.005), 0.0035)


def circuit(s, scene):
    import math

    x, y = scene["socket"]
    case = "293039"
    trim = "555d65"
    # A horizontal desktop chassis, the side door removed for service.
    s.box((0.483, 0.032, -0.001), (0.508, 0.289, 0.0035), case, 0.001)
    s.box((0.437, 0.036, 0.00085), (0.382, 0.242, 0.0016), "1e403d", 0.0007)
    for xx in (0.235, 0.731):
        s.box((xx, 0.032, 0.038), (0.012, 0.28, 0.076), case, 0.002, metal=0.55)
        s.box((xx, 0.032, 0.076), (0.023, 0.278, 0.004), trim, 0.0015, metal=0.48)
        for j in range(9):
            s.fastener((xx, -0.092 + j * 0.03, 0.079), 0.0029)
    s.box((0.483, 0.17, 0.038), (0.508, 0.012, 0.076), case, 0.002)
    for xx, ll in ((0.408, 0.356), (0.686, 0.098)):
        s.box((xx, -0.107, 0.038), (ll, 0.039, 0.076), case, 0.003, metal=0.42)
        s.box((xx, -0.125, 0.075), (ll, 0.003, 0.003), STEEL, 0.0008, metal=0.55)
    for j in range(61):
        u = 0.265 + j * 0.004
        s.box((u, -0.1267, 0.037), (0.0023, 0.001, 0.046), "0e1419")
        s.box((u, -0.107, 0.0762), (0.0018, 0.024, 0.0008), INK)
    for j in range(2):
        s.box((0.531 + 0.029 * j, -0.107, 0.076), (0.021, 0.008, 0.002), STEEL, 0.001)
        s.box((0.531 + 0.029 * j, -0.107, 0.077), (0.017, 0.006, 0.0005), "273c4d")
    s.tag((0.683, -0.127, 0.039), 0.082, 0.018, "STUDIO   S4", case, TEXT, u=X, v=Z)
    # Routing, chip packages, headers, mounting holes, battery and power regulation.
    for j in range(38):
        u = 0.265 + 0.009 * j
        v = 0.115 - 0.0014 * j
        s.box((u, 0.051, 0.00175), (0.00047, 0.124, 0.00024), "487263")
        s.box((u - 0.009, v, 0.00186), (0.023, 0.0006, 0.00015), "799079")
        s.cyl((u, v, 0.002), 0.00105, 0.0007, COPPER, n=8)
    for t in (0.252, 0.386, 0.514, 0.607):
        for h in (-0.071, 0.145):
            s.fastener((t, h, 0.003), 0.0037)
    for j in range(12):
        u = 0.267 + 0.0103 * j
        s.box((u, 0.099, 0.008), (0.0085, 0.012, 0.011), "292d31", 0.001)
        s.cyl((u, 0.115, 0.0083), 0.0044, 0.013, "9aa6a9", n=12, metal=0.86)
        s.cyl((u, 0.115, 0.0152), 0.0038, 0.001, "4e5862", n=12)
    for j in range(16):
        u = 0.408 + 0.0082 * j
        for v in (0.080, 0.094):
            s.box((u, v, 0.005), (0.005, 0.007, 0.004), DARK, 0.0007)
            s.box((u, v - 0.003, 0.006), (0.005, 0.0015, 0.003), STEEL, metal=0.72)
    s.cyl((0.588, 0.099, 0.005), 0.019, 0.006, INK, n=32)
    s.cyl((0.588, 0.099, 0.009), 0.016, 0.004, STEEL, n=32, metal=0.85)
    s.tag((0.588, 0.099, 0.0112), 0.018, 0.008, "3V", "9a9fa2", INK)
    for j in range(2):
        q = -0.069 + j * 0.012
        s.box((0.476, q, 0.007), (0.161, 0.008, 0.011), INK, 0.001)
        for i in range(25):
            s.box((0.404 + i * 0.006, q, 0.0128), (0.003, 0.002, 0.0009), COPPER, metal=0.80)
    s.box((0.485, 0.127, 0.016), (0.183, 0.038, 0.032), INK, 0.0025)
    for i in range(15):
        s.box((0.405 + i * 0.0114, 0.127, 0.0325), (0.005, 0.032, 0.002), trim, metal=0.56)
    s.tag((0.486, 0.127, 0.034), 0.092, 0.018, "NVMe    /    1 TB", INK, TEXT)
    # Rear I/O, fan shroud, PSU, braided power leads and a second bank of sockets.
    for i in range(4):
        u = 0.277 + i * 0.028
        s.box((u, 0.143, 0.022), (0.025, 0.030, 0.04), STEEL, 0.002, metal=0.70)
        for j in range(2):
            s.box((u, 0.126, 0.014 + j * 0.016), (0.018, 0.005, 0.009), "193147")
    s.box((0.322, 0.023, 0.025), (0.114, 0.119, 0.050), DARK, 0.005)
    for j in range(21):
        s.box((0.272 + j * 0.005, 0.023, 0.047), (0.002, 0.105, 0.020), STEEL, metal=0.77)
    cooler(s, 0.322, 0.023, 0.059, 0.049)
    s.box((0.672, 0.041, 0.026), (0.078, 0.19, 0.052), "515963", 0.005, metal=0.51)
    cooler(s, 0.672, 0.088, 0.054, 0.036)
    for i in range(10):
        s.box((0.673, 0.088 + (i - 4.5) * 0.006, 0.067), (0.069, 0.0014, 0.0017), INK, 0.00067)
    s.tag((0.672, 0.015, 0.0525), 0.061, 0.022, "450 W", "222932", "e2c06d")
    for i, col in enumerate(("1c2027", "ab5936", "2c3039", "c39746", "24272a", "1c2027", "943c28")):
        dx = i * 0.004
        s.pipe(
            [
                (0.647 + dx, -0.054, 0.029),
                (0.643 + dx, -0.071, 0.038),
                (0.610 + dx, -0.073, 0.044),
                (0.573 + dx, -0.048, 0.014),
                (0.557 + dx, -0.041, 0.013),
            ],
            0.0024,
            col,
        )
    s.box((0.57, -0.043, 0.008), (0.037, 0.012, 0.015), INK, 0.0018)
    for sy in (0.039, 0.058):
        s.box((x, sy, 0.009), (0.151, 0.010, 0.016), "283236", 0.002)
        s.box((x, sy, 0.017), (0.134, 0.003, 0.001), "b18e4d")
        for side in (-1, 1):
            s.box((x + side * 0.073, sy, 0.019), (0.008, 0.012, 0.022), "e8e7de", 0.0015)
    for a, b in [scene["socket"], scene["return"], *(c["at"] for c in scene["spares"])]:
        for sign in (-1, 1):
            s.box((a + sign * 0.075, b, 0.012), (0.008, 0.052, 0.024), "314356", 0.002)
            s.box((a, b + sign * 0.019, 0.004), (0.139, 0.006, 0.008), DARK, 0.001)
    s.box((x - 0.075, y, 0.038), (0.012, 0.022, 0.052), "e0e3d8", 0.002)
    s.box((x + 0.075, y, 0.036), (0.012, 0.028, 0.045), "40474c", 0.001)
    s.tag((x, y - 0.042, 0.0024), 0.090, 0.012, "DIMM   A1", "1e403d", TEXT)
    a, b = scene["return"]
    s.tag((a, b - 0.046, 0.0012), 0.119, 0.019, "QUARANTINE", "be592d", TEXT)
    # The switch on the front rail is the case power control.
    a, b = scene["power"]
    s.box((a, b, 0.031), (0.052, 0.039, 0.062), case, 0.002)
    s.cyl((a, b, 0.068), 0.024, 0.013, "13191f", n=36, metal=0.75)
    s.cyl((a, b, 0.075), 0.018, 0.003, "72becc", n=36, glow=0.6)
    s.group("power")
    s.cyl((0, 0, 0), 0.014, 0.012, "36424b", n=36, metal=0.56)
    angles = [math.radians(123 + 294 * i / 18) for i in range(19)]
    s.pipe(
        [(0.007 * math.cos(t), 0.007 * math.sin(t), 0.0063) for t in angles], 0.0008, "91ead6", glow=0.68
    )
    s.box((0, 0.005, 0.0066), (0.0016, 0.009, 0.0008), "91ead6", glow=0.7)
    s.group("room")
    a, b = scene["unlatch"]
    s.box((a, b, 0.027), (0.026, 0.033, 0.054), "3a424a", 0.002)
    s.group("unlatch")
    s.box((0, 0, 0), (0.021, 0.032, 0.012), "ebe7d8", 0.0018)
    for k in range(3):
        s.box(((k - 1) * 0.004, 0, 0.0061), (0.0011, 0.023, 0.0005), STEEL)
    s.group("gate")
    s.box((0, 0, 0), (0.020, 0.032, 0.010), "e5e4db", 0.0015)
    s.box((0.010, 0, -0.032), (0.007, 0.022, 0.067), "999e9a", 0.0015)
    s.group("led")
    s.cyl((0.659, -0.107, 0.0776), 0.0032, 0.002, "63ffc1", glow=1.9)
    s.group("room")
    s.cyl((0.659, -0.107, 0.0766), 0.0042, 0.0014, "1a2024")


def make(w):
    s = Scene()
    workbench(s, w.scene)
    circuit(s, w.scene)
    module(s, "faulty", 0, 0)
    for i, c in enumerate(w.scene["spares"]):
        module(s, str(i), c["gb"], c["mhz"])
    panda(s)
    return Camera(
        s, (0.34, 0, 0.18), 1.09, (-0.21, -1.14, 1.65), (0.843, 0.24, 0.46), (0.42, 0.61, 0.75), 1.24
    )


def picture(w, g, width, height, view):
    if w.camera is None:
        w.camera = make(w)
    f = update(w)
    f["gate"] = body_pose(w.b, w.gate, 0)
    f["led"] = pose() if g.installed is not None else None
    views = {
        "station": ((1.12, -1.24, 1.00), (0.328, 0.015, 0.244), 36.5),
        "insert": ((0.783, -0.478, 0.521), (0.477, 0, 0.07), 30),
        "board": ((0.606, -0.453, 0.610), (0.482, 0.024, 0.018), 31),
        "power": ((0.845, -0.392, 0.335), (0.59, -0.081, 0.058), 35),
        "latch": ((0.686, -0.206, 0.232), (0.553, -0.009, 0.056), 30),
        "main": ((0.65, -0.88, 1.115), (0.426, 0.012, 0.078), 35),
    }
    return frame(w, view, views, width, height)
