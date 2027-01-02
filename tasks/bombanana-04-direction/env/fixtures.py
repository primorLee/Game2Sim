"""A side lamp switch and a noisy radio. Only the loose props can trip a repair."""


def vec(a):
    return " ".join(f"{x:.7f}" for x in a)


def accessories():
    out = []

    def add(pos, sz, mat="blue", typ="box", name="", attrs="", solid=False, mass=0.0):
        name = f'name="{name}"' if name else ""
        mat = ('material="van_' + mat + '"') if mat else ""
        contact = 'contype="0" conaffinity="0" group="2"' if not solid else ""
        out.append(
            f'<geom {name} type="{typ}" pos="{vec(pos)}" size="{vec(sz)}" mass="{mass}" {mat} {attrs} {contact}/>'
        )

    def ball_lane(sig, kind):
        x = 0.390
        y = sig * 0.255
        # Rigid practice balls leave the edge and travel freely to each spring pad.
        add(
            (x, sig * 0.271, 0.031), (0.056, 0.080, 0.031), "sage", name=kind + "_ledge", solid=True
        )
        add((x, sig * 0.271, 0.0623), (0.047, 0.079, 0.0005), "shadow")
        for dx in [-0.045, 0.045]:
            add((x + dx, sig * 0.280, 0.076), (0.003, 0.071, 0.014), "nickel", solid=True)
            add((x + dx, sig * 0.280, 0.090), (0.003, 0.071, 0.002), "yellow")
        add((x, sig * 0.199, 0.066), (0.046, 0.004, 0.004), "steel", solid=True)
        out.append(f'<body name="{kind}_ball" pos="{x} {y} .0942"><freejoint name="{kind}_free"/>')
        add(
            (0, 0, 0),
            (0.032,),
            "aqua" if sig > 0 else "yellow",
            "sphere",
            kind + "_pellet",
            'friction=".78 .002 .00003" condim="4" solref=".006 .85"',
            True,
            0.072,
        )
        add((0.0, 0.0, 0.0), (0.03225, 0.0028), "light", "cylinder")
        add((0.0, 0.0, 0.0), (0.03212, 0.0013), "blue", "cylinder", attrs='euler="1.570796 0 0"')
        out.append("</body>")
        # The rebound face itself is a sprung joint. Hits by the hand alone do not count.
        out.append(
            f'<body name="{kind}_head" pos="{x} {sig * 0.46} .063"><joint name="{kind}_trip" axis="0 {sig} 0" type="slide" range="0 .018" stiffness="65" damping="1.4" solreflimit=".007 1"/>'
        )
        add((0, 0, 0), (0.049, 0.004, 0.057), "blue", name=kind + "_target", solid=True, mass=0.031)
        add((0, -sig * 0.005, 0), (0.028, 0.002), "steel", "cylinder", attrs='euler="1.570796 0 0"')
        add(
            (0, -sig * 0.0078, 0),
            (0.021, 0.0016),
            None,
            "cylinder",
            kind + "_led",
            'euler="1.570796 0 0" material="led" rgba=".12 .24 .19 1"',
        )
        out.append("</body>")
        # The moving strike pad rests on a visible spring sleeve.
        add(
            (x, sig * 0.481, 0.054),
            (0.016, 0.019),
            "steel",
            "cylinder",
            attrs='euler="1.570796 0 0"',
        )
        for q in range(4):
            add(
                (x, sig * (0.467 + 0.005 * q), 0.054),
                (0.018, 0.0014),
                "nickel",
                "cylinder",
                attrs='euler="1.570796 0 0"',
            )
        yy = sig * 0.516
        if sig < 0:
            add((x, yy, 0.115), (0.083, 0.033, 0.114), "wood", name="receiver", solid=True)
            add((x, yy - 0.034, 0.121), (0.075, 0.002, 0.094), "weather")
            for off in range(10):
                add((x - 0.044 + off * 0.0096, yy - 0.037, 0.134), (0.002, 0.001, 0.039), "shadow")
            add((x, yy - 0.038, 0.069), (0.046, 0.002, 0.014), "light")
            for dx in (-0.064, 0.064):
                for z in (0.043, 0.196):
                    add(
                        (x + dx, yy - 0.037, z),
                        (0.0035, 0.001),
                        "steel",
                        "cylinder",
                        attrs='euler="1.570796 0 0"',
                    )
            add((x, yy + 0.034, 0.125), (0.078, 0.003, 0.094), "blue")
            for n in range(10):
                add((x - 0.031, yy + 0.038, 0.070 + 0.010 * n), (0.029, 0.002, 0.002), "steel")
            add((x, yy + 0.037, 0.191), (0.068, 0.002, 0.013), "shadow")
            add(
                (x, yy + 0.04, 0.194),
                (0.057, 0.002, 0.004),
                None,
                name="tuner",
                attrs='rgba=".3 .72 .51 1" material="led"',
            )
            for n in range(7):
                add((x - 0.051 + n * 0.017, yy + 0.042, 0.194), (0.0009, 0.001, 0.006), "brass")
            for z in [0.116, 0.155]:
                add(
                    (x + 0.038, yy + 0.04, z),
                    (0.017, 0.007),
                    "steel",
                    "cylinder",
                    attrs='euler="1.570796 0 0"',
                )
                add(
                    (x + 0.038, yy + 0.049, z),
                    (0.013, 0.006),
                    "rubber",
                    "cylinder",
                    attrs='euler="1.570796 0 0"',
                )
            add(
                (x + 0.053, yy, 0.316),
                (0.002, 0.112),
                "nickel",
                "cylinder",
                attrs='euler="0 -.147 0"',
            )
            add((x + 0.0365, yy, 0.428), (0.004,), "brass", "sphere")
        else:
            add((x, yy, 0.043), (0.056, 0.025, 0.043), "blue", solid=True)
            add((x, yy, 0.201), (0.011, 0.136), "nickel", "cylinder")
            add((x, yy, 0.312), (0.029, 0.023), "brass", "cylinder")
            add((x, yy, 0.318), (0.048, 0.004), "steel", "cylinder")
            add((x, yy, 0.334), (0.019, 0.012), "blue", "cylinder")
            add((x, yy, 0.35), (0.009, 0.005), "brass", "cylinder")
            add((x, yy, 0.249), (0.045, 0.003), "blue", "cylinder")
            for dx in (-1, 1):
                add((x + dx * 0.024, yy + 0.029, 0.274), (0.002, 0.027), "nickel", "cylinder")
            add((x, yy, 0.308), (0.047, 0.016), "yellow", "cylinder")
            add(
                (x, yy, 0.297),
                (0.032,),
                None,
                "sphere",
                "work_globe",
                'material="led" rgba="1 .9 .5 1"',
            )
            for k in (-1, 1):
                add((x + 0.028 * k, yy - 0.022, 0.30), (0.002, 0.055), "blue", "cylinder")

    ball_lane(1, "lamp")
    ball_lane(-1, "radio")
    return "".join(out)


def trim():
    """Strain reliefs, trunk latches, rounded rails and colored cable sheaths."""
    out = []

    def pipe(a, b, r, mat):
        out.append(
            f'<geom type="capsule" fromto="{vec((*a, *b))}" size="{r}" material="van_{mat}" mass="0" contype="0" conaffinity="0" group="2"/>'
        )

    for q in (-1, 1):
        pipe((-0.238, 0.148 * q, 0.017), (0.238, 0.148 * q, 0.017), 0.012, "rubber")
        pipe((0.242 * q, -0.145, 0.021), (0.242 * q, 0.139, 0.021), 0.009, "rubber")
        for x in (-0.218, 0.216):
            pipe((x, q * 0.151, 0.016), (x, q * 0.151, 0.052), 0.008, "steel")
    return "".join(out)


def wiring():
    # Three strain-relieved loom jackets fixed inside the lid, outside the display.
    import numpy as np

    out = []
    for j, col in enumerate(["red", "yellow", "aqua"]):
        y = -0.21 + j * 0.042
        t = np.linspace(0, 1, 11)
        pts = np.stack(
            [
                -0.226 + 0.078 * t,
                y + 0.027 * t - 0.012 * np.sin(t * np.pi),
                -0.021 - 0.014 * np.sin(t * np.pi),
            ],
            axis=-1,
        )
        for a, b in zip(pts, pts[1:]):
            out.append(
                f'<geom type="capsule" fromto="{vec((*a, *b))}" size=".0065" material="van_{col}" mass="0" contype="0" conaffinity="0" group="2"/>'
            )
        for q in pts[[0, -1]]:
            out.append(
                f'<geom type="cylinder" pos="{vec(q)}" size=".009 .004" material="van_rubber" mass="0" contype="0" conaffinity="0" group="2"/>'
            )
    return "".join(out)
