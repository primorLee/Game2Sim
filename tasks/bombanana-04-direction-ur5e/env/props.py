"""Original, fixed lunch tray for the unused side of the van bench.

The bananas are continuous curved meshes with a slightly ridged cross-section.
This trim is outside all planned arm sweeps. It has no gameplay events.
"""

from math import cos, pi, sin, tau


def tray():
    assets = []
    world = []

    def vec(p):
        return " ".join(f"{v:.7g}" for v in p)

    def banana(n, length, curve, radius, hue):
        pts = []
        normals = []
        faces = []
        nseg, nside = 26, 14
        for i in range(nseg + 1):
            t = i / nseg
            x = (t - 0.5) * length
            z = curve * (2 * t - 1) ** 2
            rr = radius * (0.26 + 0.74 * min(1.0, (sin(t * pi) * 2.0) ** 0.64)) * (1 - 0.14 * t)
            for j in range(nside):
                a = tau * j / nside
                r = rr * (1.0 + 0.034 * cos(5 * a + 0.8 * t))
                pts.extend([x, r * cos(a), z + r * sin(a)])
                normals.extend([-4 * curve * (2 * t - 1) / length * sin(a), cos(a), sin(a)])
                if i:
                    k = (i - 1) * nside + j
                    h = (i - 1) * nside + (j + 1) % nside
                    faces.extend((k, h, h + nside, k, h + nside, k + nside))
        for j in range(1, nside - 1):
            k = nseg * nside
            faces.extend((0, j + 1, j, k, k + j, k + j + 1))
        assets.append(
            f'<mesh name="lunch_{n}" vertex="{vec(pts)}" normal="{vec(normals)}" face="{vec(faces)}" inertia="shell"/>'
        )
        tx, ty, tz, ang, roll = [
            (-0.554, -0.351, 0.033, -0.13, 0.18),
            (-0.567, -0.304, 0.034, -0.05, -0.26),
            (-0.543, -0.327, 0.071, -0.29, 0.12),
        ][n]
        world.append(f'<body pos="{tx} {ty} {tz}" euler="{roll} 0 {ang}">')

        def piece(tag):
            world.append(f'<geom {tag} group="2" contype="0" conaffinity="0" mass="0"/>')

        piece(f'type="mesh" mesh="lunch_{n}" rgba="{hue} 1"')
        piece(
            f'type="capsule" fromto="{length * 0.49} 0 {curve - 0.0025} {length * 0.55} 0 {curve + 0.015}" size=".006" rgba=".55 .47 .097 1"'
        )
        piece(
            f'type="sphere" pos="{length * 0.55} 0 {curve + 0.015}" size=".0059" rgba=".25 .148 .075 1"'
        )
        piece(f'type="sphere" pos="{-length * 0.5} 0 {curve}" size=".0067" rgba=".28 .154 .07 1"')
        world.append("</body>")

    for n, v in enumerate(
        [
            (0.223, 0.053, 0.023, "1 .682 .041"),
            (0.205, 0.041, 0.024, ".96 .54 .021"),
            (0.198, 0.038, 0.022, "1 .773 .075"),
        ]
    ):
        banana(n, *v)

    def add(x, y, z, w, h, d, mat):
        world.append(
            f'<geom type="box" pos="{x} {y} {z}" size="{w} {h} {d}" material="van_{mat}" contype="0" conaffinity="0" group="2"/>'
        )

    add(-0.558, -0.335, 0.004, 0.157, 0.099, 0.004, "rubber")
    add(-0.558, -0.335, 0.009, 0.154, 0.096, 0.002, "light")
    for k in (-1, 1):
        add(-0.558 + k * 0.153, -0.335, 0.022, 0.004, 0.1, 0.015, "steel")
        add(-0.558, -0.335 + k * 0.097, 0.022, 0.151, 0.003, 0.015, "steel")
        add(-0.558, -0.335 + k * 0.097, 0.037, 0.156, 0.004, 0.002, "nickel")
    return "".join(assets), "".join(world)
