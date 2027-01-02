"""A side lamp switch and a noisy radio. Only the loose props can trip a repair."""


def vec(a):
    return " ".join(f"{x:.7f}" for x in a)


def accessories():
    out = []

    def add(pos, sz, mat="blue", typ="box", name="", attrs="", solid=True, mass=0.0):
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
        add((x, sig * 0.271, 0.0623), (0.047, 0.079, 0.0005), "shadow", solid=False)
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
        add((0.0, 0.0, 0.0), (0.03225, 0.0028), "light", "cylinder", solid=False)
        add(
            (0.0, 0.0, 0.0),
            (0.03212, 0.0013),
            "blue",
            "cylinder",
            attrs='euler="1.570796 0 0"',
            solid=False,
        )
        out.append("</body>")
        # The rebound face itself is a sprung joint. Hits by the hand alone do not count.
        out.append(
            f'<body name="{kind}_head" pos="{x} {sig * 0.46} .063"><joint name="{kind}_trip" axis="0 {sig} 0" type="slide" range="0 .018" stiffness="65" damping="1.4" solreflimit=".007 1"/>'
        )
        add((0, 0, 0), (0.049, 0.004, 0.057), "blue", name=kind + "_target", solid=True, mass=0.031)
        # The LED and paint are flush with the moving paddle. Extending
        # this collar into the rear sleeve gives a real telescoping guide.
        add(
            (0, -sig * 0.0036, 0),
            (0.028, 0.0006),
            "steel",
            "cylinder",
            attrs='euler="1.570796 0 0"',
            solid=False,
        )
        add(
            (0, sig * 0.015, 0),
            (0.007, 0.012),
            "steel",
            "cylinder",
            kind + "_piston",
            attrs='euler="1.570796 0 0"',
        )
        add(
            (0, -sig * 0.0043, 0),
            (0.021, 0.00025),
            None,
            "cylinder",
            kind + "_led",
            'euler="1.570796 0 0" material="led" rgba=".12 .24 .19 1"',
            solid=False,
        )
        out.append("</body>")
        # The piston telescopes inside its own mounting and cannot
        # collide with the fixed guide's interior or the receiver casing.
        out.append(f'<body name="{kind}_housing">')
        add(
            (x, sig * 0.495, 0.063),
            (0.016, 0.012),
            "steel",
            "cylinder",
            kind + "_sleeve",
            attrs='euler="1.570796 0 0"',
        )
        for q in range(4):
            add(
                (x, sig * (0.485 + 0.005 * q), 0.063),
                (0.018, 0.0014),
                "nickel",
                "cylinder",
                attrs='euler="1.570796 0 0"',
                solid=False,
            )
        yy = 0.516 if sig > 0 else -0.540
        if sig < 0:
            add((x, yy, 0.115), (0.083, 0.033, 0.115), "wood", name="receiver", solid=True)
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

        out.append("</body>")

    ball_lane(1, "lamp")
    ball_lane(-1, "radio")
    return "".join(out)


def trim():
    """Strain reliefs, trunk latches, rounded rails and colored cable sheaths."""
    out = []

    def pipe(a, b, r, mat):
        out.append(
            f'<geom type="capsule" fromto="{vec((*a, *b))}" size="{r}" material="van_{mat}" mass="0"/>'
        )

    for q in (-1, 1):
        pipe((-0.238, 0.148 * q, 0.017), (0.238, 0.148 * q, 0.017), 0.012, "rubber")
        pipe((0.242 * q, -0.145, 0.021), (0.242 * q, 0.139, 0.021), 0.009, "rubber")
        for x in (-0.218, 0.216):
            pipe((x, q * 0.151, 0.016), (x, q * 0.151, 0.052), 0.008, "steel")
    return "".join(out)


def deck():
    """Collision slab beneath the face printing, with recessed key and pin wells."""
    rows = [
        (-0.162, -0.073, ((-0.249, 0.249),)),
        (-0.073, -0.033, ((-0.249, 0.119), (0.161, 0.249))),
        (-0.033, -0.022, ((-0.249, 0.249),)),
        (-0.022, 0.022, ((-0.249, 0.058), (0.100, 0.122), (0.158, 0.180), (0.222, 0.249))),
        (0.022, 0.033, ((-0.249, 0.249),)),
        (0.033, 0.073, ((-0.249, 0.119), (0.161, 0.249))),
        (0.073, 0.148, ((-0.249, 0.249),)),
    ]
    out = []
    for y0, y1, intervals in rows:
        for x0, x1 in intervals:
            pos = ((x0 + x1) / 2, (y0 + y1) / 2, 0.057)
            sz = ((x1 - x0) / 2, (y1 - y0) / 2, 0.005)
            out.append(
                f'<geom type="box" name="deck{len(out)}" pos="{vec(pos)}" size="{vec(sz)}" rgba="0 0 0 0"/>'
            )
    return "".join(out)


LINKS = 6


def loom(j):
    """Positions in the lid's local frame, in the void above the controls."""
    from math import pi, sin

    return [
        (
            -0.116 + 0.076 * i / LINKS,
            (-0.241, -0.283, -0.299)[j],
            -0.017 - 0.014 * sin(pi * i / LINKS),
        )
        for i in range(LINKS + 1)
    ]


def wiring():
    """Three pre-bent wire jackets. Each link bends about the cable tray axis.

    Both terminals are seated in the cover. Adjacent links overlap only at
    their common pivot. Contact can flatten the loop or pull it away.
    """
    out = []
    for j, col in enumerate(("red", "yellow", "aqua")):
        pts = loom(j)
        for end, p in enumerate([pts[0], pts[-1]]):
            out.append(
                f'<geom name="socket{j}_{end}" type="cylinder" pos="{vec((*p[:2], -0.0145))}" '
                f'size=".006 .0035" material="van_steel" mass="0"/>'
            )
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            pos = a if i == 0 else [u - v for u, v in zip(a, pts[i - 1])]
            local = [u - v for u, v in zip(b, a)]
            out.append(
                f'<body name="wire{j}_{i}" pos="{vec(pos)}">'
                f'<joint name="bend{j}_{i}" type="hinge" axis="0 1 0" range="-.72 .72" '
                'stiffness=".008" damping=".00038" armature=".000005"/>'
                f'<geom type="capsule" name="tube{j}_{i}" fromto="0 0 0 {vec(local)}" '
                f'size=".0043" material="van_{col}" mass=".00125" solref=".01 1"/>'
            )
        out.append("</body>" * LINKS)
    return "".join(out)


def fasteners():
    """Point restraints close the wire loops. Only mated guide surfaces are excluded."""
    ties = []
    excludes = []
    for j in range(3):
        pts = loom(j)
        offset = [u - v for u, v in zip(pts[-1], pts[-2])]
        ties.append(
            f'<connect name="seat{j}" body1="wire{j}_{LINKS - 1}" body2="cover" '
            f'anchor="{vec(offset)}" solref=".006 1" solimp=".99 .999 .0001"/>'
        )
        excludes.append(f'<exclude body1="cover" body2="wire{j}_{LINKS - 1}"/>')
    for k in ("radio", "lamp"):
        excludes.append(f'<exclude body1="{k}_head" body2="{k}_housing"/>')
    return f"<contact>{''.join(excludes)}</contact><equality>{''.join(ties)}</equality>"
