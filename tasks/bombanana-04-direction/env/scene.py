"""The field console. All dimensions are SI. Group 2 holds flush overlays or trim covered by a physical shell."""

from math import ceil, pi
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

from . import arms, fixture, fixtures, fleet, interior, props, rules

MOUNTS = {
    "A": ((0, -0.475, 0), pi / 2),
    "B": ((0.65, 0.005, 0), pi),
    "C": ((-0.29, 0.80, 0), -pi / 2),
}
PARK = {"A": (-0.10, -0.09, 0.255), "B": (0.385, 0.245, 0.315), "C": (-0.29, 0.397, 0.304)}
PADS = {"up": (0.14, 0.053), "down": (0.14, -0.053), "left": (0.079, 0), "right": (0.201, 0)}
SLOTS = (-0.126, -0.075, -0.024, 0.027)
SERVICE_X = -0.193
RGB = {
    "red": (0.94, 0.112, 0.072),
    "green": (0.095, 0.78, 0.27),
    "blue": (0.09, 0.35, 1.0),
    "yellow": (1.0, 0.73, 0.045),
}


def insert(swapped):
    return (tuple(x - 0.076 for x in SLOTS), SERVICE_X + 0.213) if swapped else (SLOTS, SERVICE_X)


def vec(a):
    return " ".join(f"{x:.7f}" for x in a)


def camera(name, pos, target, fov, up=(0, 0, 1)):
    back = np.subtract(pos, target)
    back = back / np.linalg.norm(back)
    right = np.cross(up, back)
    right /= np.linalg.norm(right)
    return f'<camera name="{name}" pos="{vec(pos)}" xyaxes="{vec(right)} {vec(np.cross(back, right))}" fovy="{fov}"/>'


def parts(layout, detail=True, mixed=False, hardware=None):
    if hardware is None:
        hardware = fixture.fit(0, "nominal")
    graphite = ".085 .104 .123"
    steel = ".49 .56 .56"
    copper = ".88 .42 .125"
    amber = ".98 .63 .08"
    ivory = ".92 .90 .8"
    dark = ".018 .028 .04"
    visual = 'contype="0" conaffinity="0" mass="0" group="2"'
    a = []
    w = []
    files = {}
    if detail:
        try:
            from . import plates

            files = plates.make(layout)
            files["roles.png"] = plates.safety_card()
        except ImportError:
            pass
    for name in ("manual", "panel", "lid", "roles"):
        if name + ".png" in files:
            a.append(
                f'<texture type="2d" name="t_{name}" file="{name}.png"/><material name="console_{name}" texture="t_{name}" specular=".18" shininess=".24"/>'
            )
        else:
            a.append(f'<material name="console_{name}" rgba=".13 .19 .22 1"/>')
    for role in "ABC":
        if detail:
            files["badge" + role + ".png"] = plates.badge(role)
            a.append(
                f'<texture type="2d" name="sign_{role}" file="badge{role}.png"/><material name="tag_{role}" texture="sign_{role}" specular=".05" emission=".22"/>'
            )
        else:
            a.append(f'<material name="tag_{role}" rgba=".4 .6 .7 1"/>')
    a.append(
        '<material name="led" specular="0" emission=".66"/><material name="signal" specular=".65" emission=".58" shininess=".38"/>'
    )

    def g(pos, sz, col=steel, typ="box", name="", extra="", physical=False):
        nm = f'name="{name}"' if name else ""
        color = f'rgba="{col} 1"' if col else ""
        w.append(
            f'<geom type="{typ}" {nm} pos="{vec(pos)}" size="{vec(sz)}" {color} {extra} {"" if physical else visual}/>'
        )

    def shell(pos, sz, col=steel, typ="box", name="", extra=""):
        # The enclosure's integral trim uses the host body's mass. It remains
        # touchable, including the handles, hinge and lectern structure.
        g(pos, sz, col, typ, name, extra + ' mass="0"', physical=True)

    def dot(pos, r, name, col=dark):
        g(pos, (r, 0.00085), col, "cylinder", name, 'material="led"')

    # The contact box coincides with the visible worktop.
    w.append(
        '<geom name="worktop" type="box" pos="-.198 -.0745 -.025" size=".688 .6215 .025" rgba="0 0 0 0"/>'
        if mixed
        else '<geom name="worktop" type="box" pos="-.0105 .119 -.025" size=".9345 .815 .025" rgba="0 0 0 0"/>'
    )
    # A milled plate with five pockets. The cover artwork is a flat print.
    # The floor at 52 mm leaves clearance for even the deepest key at its
    # 9 mm end stop and the six sliding shafts in their guide bores.
    shell((0, -0.007, 0.026), (0.251, 0.158, 0.026), graphite, name="case")
    w.append(fixtures.deck())

    g((0, -0.007, 0.042), (0.252, 0.159, 0.006), steel)
    g((0, -0.007, 0.056), (0.249, 0.155, 0.005), dark)
    g((0, -0.0075, 0.061), (0.244, 0.1505, 0.001), None, extra='material="console_panel"')
    for s in (-1, 1):
        for x in (-0.226, 0.226):
            shell((x, 0.131 * s - 0.007, 0.064), (0.005, 0.002), steel, "cylinder")
            shell((x, 0.131 * s - 0.007, 0.0663), (0.003, 0.00065, 0.0003), dark)
            shell((x, 0.157 * s - 0.007, 0.031), (0.02, 0.005, 0.020), ".29 .325 .32")
        shell((0.25 * s, -0.007, 0.045), (0.004, 0.147, 0.012), ".23 .27 .28")
        shell((s * 0.128, -0.168, 0.037), (0.014, 0.005, 0.021), steel)
        shell((s * 0.128, -0.174, 0.036), (0.011, 0.002, 0.011), graphite)
    shell((0, -0.179, 0.027), (0.062, 0.008, 0.009), dark)
    for x in (-0.056, 0.056):
        shell((x, -0.168, 0.027), (0.006, 0.013, 0.008), steel)
    # Hinged cover. A releases the spring by physically starting the rotation.
    w.append(
        '<body name="cover" pos="0 .147 .126" gravcomp="1"><joint name="lid" type="hinge" axis="-1 0 0" range="0 1.74" damping=".42" armature=".015" solreflimit=".012 1"/>'
    )
    g(
        (0, -0.153, 0),
        (0.251, 0.155, 0.011),
        graphite,
        name="lid_plate",
        extra='mass=".49"',
        physical=True,
    )
    g(
        (0, -0.153, -0.0118),
        (0.245, 0.15, 0.001),
        None,
        extra='material="console_lid" quat="0 1 0 0"',
    )
    shell((0, -0.153, 0.013), (0.238, 0.144, 0.003), ".135 .207 .21")
    for x in (-0.22, 0.22):
        shell((x, -0.154, 0.018), (0.007, 0.132, 0.0025), steel)
        shell((x, -0.154, -0.015), (0.008, 0.135, 0.002), steel)
    g(
        (0, -0.274, 0.046),
        (0.054, 0.009, 0.042),
        copper,
        name="lift",
        extra='mass=".048" friction=".28 .01 .001"',
        physical=True,
    )
    g((0, -0.274, 0.086), (0.055, 0.011, 0.003), dark)
    shell((0, -0.168, -0.017), (0.143, 0.063, 0.004), dark, name="display_body")
    for x in (-0.132, 0.132):
        for y in (-0.216, -0.120):
            g((x, y, -0.022), (0.0025, 0.001), steel, "cylinder")
    for side in (-1, 1):
        shell(
            (side * 0.19, 0, 0),
            (0.014, 0.036),
            steel,
            "cylinder",
            name=f"bearing_{side}",
            extra='euler="0 1.5707963 0"',
        )
    w.append(fixtures.wiring())
    for k in range(4):
        x = (-0.088, -0.038, 0.038, 0.088)[k]
        for i, (u, v) in enumerate(
            (
                (0, 0.034),
                (0.018, 0.017),
                (0.018, -0.017),
                (0, -0.034),
                (-0.018, -0.017),
                (-0.018, 0.017),
                (0, 0),
            )
        ):
            size = (0.0155, 0.0027, 0.0006) if u == 0 else (0.0027, 0.014, 0.0006)
            g((x + u, -0.18 - v, -0.022), size, dark, name=f"digit{k}_{i}", extra='material="led"')
    for s in (-1, 1):
        dot((0, -0.18 + 0.012 * s, -0.022), 0.0035, "colon" + str(s), ".3 .88 .63")
    for j in range(3):
        for s in (-1, 1):
            g(
                ((j - 1) * 0.031, -0.125, -0.022),
                (0.010, 0.002, 0.001),
                dark,
                name=f"strike{j}_{s}",
                extra=f'euler="0 0 {s * pi / 4}" material="led"',
            )
    w.append("</body>")
    for x in (-0.19, 0.19):
        shell((x, 0.147, 0.0868), (0.035, 0.009, 0.0248), graphite)
    slots, service = insert(layout["bank_right"])
    for i, x in enumerate(slots):
        shell((x, 0, 0.063), (0.0085, 0.052, 0.0014), dark)
        for y in (-0.039, 0.039):
            g((x, y, 0.065), (0.010, 0.001, 0.0009), ivory)
        dot((x, -0.075, 0.065), 0.0055, f"progress{i}")
        w.append(
            f'<body name="slide{i}" pos="{x} 0 .083"><joint name="slot{i}" type="slide" axis="0 1 0" damping=".8" frictionloss="{hardware.friction[i]}" range="-.036 .036" solreflimit=".008 1"/>'
        )
        g(
            (0, 0, 0),
            (0.014, 0.010, 0.018),
            graphite,
            name=f"knob{i}",
            extra='mass=".064" friction=".32 .001 .001"',
            physical=True,
        )
        g((0, 0, 0.018), (0.014, 0.010, 0.001), vec(RGB[layout["colors"][i]]), name=f"cap{i}")
        for y in (-0.004, 0, 0.004):
            g((0, y, 0.0195), (0.010, 0.0006, 0.0005), ivory)
        w.append("</body>")
    # One passive damped slide; the constant upward force is supplied by the mechanism.
    shell((service, -0.008, 0.063), (0.012, 0.103, 0.0015), dark)
    for k in range(10):
        g(
            (service - 0.017, -0.091 + 0.018 * k, 0.064),
            (0.0035, 0.0049, 0.001),
            ".14 .69 .49" if k < 7 else ".92 .26 .09",
            name=f"meter{k}",
            extra='material="led"',
        )
    w.append(
        f'<body name="handle" pos="{service} -.09 .083"><joint name="drift" type="slide" axis="0 1 0" range="0 .170" damping="3.6" solreflimit=".009 1"/>'
    )
    g(
        (0, 0, 0),
        (0.018, 0.010, 0.018),
        amber,
        name="drift_tab",
        extra='mass=".075" friction=".32 .001 .001"',
        physical=True,
    )
    for y in (-0.005, 0, 0.005):
        g((0, y, 0.0181), (0.013, 0.0008, 0.0005), dark)
    w.append("</body>")
    for pad_i, (di, (x, y)) in enumerate(PADS.items()):
        # Four independent bezel walls leave the full cap stroke clear.
        for side in (-1, 1):
            shell((x + side * 0.022, y, 0.065), (0.0015, 0.021, 0.003), dark)
            shell((x, y + side * 0.020, 0.065), (0.0205, 0.001, 0.003), dark)
        w.append(
            f'<body name="key_{di}" pos="{x} {y} {0.082 - hardware.depth[pad_i]}" gravcomp="1"><joint name="key_{di}" type="slide" axis="0 0 -1" damping="4" stiffness="{hardware.springs[pad_i]}" range="0 .009" solreflimit=".008 1"/>'
        )
        g(
            (0, 0, 0),
            (0.0195, 0.0175, 0.012),
            ".68 .175 .085",
            name=f"pad_{di}",
            extra='mass=".062" friction=".38 .001 .001"',
            physical=True,
        )
        q = {"left": pi / 2, "right": -pi / 2, "up": 0.0, "down": pi}[di]
        w.append(f'<body euler="0 0 {q}">')
        for s in (-1, 1):
            g(
                (s * 0.005, 0.002, 0.0121),
                (0.008, 0.0018, 0.0004),
                ivory,
                extra=f'euler="0 0 {-s * 0.76}"',
            )
        w.append("</body></body>")
    for k in range(4):
        dot((0.095 + 0.030 * k, -0.094, 0.065), 0.0055, f"step{k}")
    shell((0.14, 0.10, 0.0655), (0.016, 0.0035), steel, "cylinder")
    dot((0.14, 0.10, 0.0698), 0.012, "clue_light")
    # A rigid enamel chart on C's lectern faces away from the operator.
    w.append('<body name="stand" pos="-.606 .445 .197" quat="0 0 .5 .866025404">')
    g((0, 0, 0), (0.140, 0.19, 0.007), graphite, name="backing", physical=True)
    g((0, 0, 0.008), (0.132, 0.181, 0.001), None, extra='material="console_manual"')
    g((0, 0, -0.008), (0.132, 0.181, 0.001), None, extra='material="console_roles" quat="0 0 1 0"')
    shell((0, 0.18, 0.011), (0.045, 0.009, 0.002), steel)
    w.append("</body>")
    for x in (-0.736, -0.482):
        for y in (0.376, 0.504):
            shell((x, y, 0.016), (0.014, 0.016, 0.016), steel)
        shell((x, 0.450, 0.012), (0.007, 0.086, 0.010), graphite)
    for x in (-0.71, -0.5):
        shell((x, 0.445, 0.094), (0.007, 0.007, 0.094), graphite)
    w.extend([fixtures.trim(), fixtures.accessories()])
    return "".join(a), "".join(w), files


def model_for(robot, seed, detail=True, *, manual_seed=0, profile="shifted"):
    hardware = fixture.fit(seed, profile)
    mixed = robot == "mixed"
    a, w, files = parts(rules.setup(seed, manual_seed=manual_seed), detail, mixed, hardware)
    aa, ww = interior.parts(mixed)
    a += aa
    w += ww
    aa, ww = props.tray()
    a += aa
    w += ww
    w += camera("player", (-0.52, -0.735, 0.706), (-0.06, 0.071, 0.148), 44)
    w += camera("overview", (-1.28, -1.435, 1.30), (0, 0.145, 0.20), 42)
    w += camera("detail", (-0.305, -0.365, 0.426), (-0.01, 0.005, 0.055), 42)
    w += camera("reader", (-0.606, 0.8511659, 0.4315), (-0.606, 0.445, 0.197), 45)
    if not mixed:
        w += camera("station", (0.36, -0.25, 0.55), (0.04, 0, 0.052), 42)
    w += camera("crew", (-1.52, -1.64, 1.19), (0.035, 0.148, 0.15), 42)
    w += camera("field", (-0.058, -0.331, 0.969), (0, 0.032, 0.106), 43)
    w += camera("cross", (-0.847, 0.098, 0.845), (0.004, 0.026, 0.138), 48)
    w += camera("wide", (-1.48, -1.49, 0.93), (0.09, 0.145, 0.12), 49)
    w += camera("sign", (0.36, -0.11, 0.648), (-0.17, 0.766, 0.44), 46)
    w += camera("radio_cam", (0.102, -0.16, 0.364), (0.39, -0.36, 0.084), 64)
    w += camera("lamp_cam", (0.1, 0.4, 0.538), (0.39, 0.354, 0.075), 54)
    w += camera("drive", (0.73, -1.286, -0.375), (0.794, -0.128, -0.516), 48)
    w += camera("crew_front", (0.02, -1.674, 0.79), (0.01, 0.16, 0.228), 42)
    w += camera("side", (-1.654, -0.708, 0.859), (0.032, 0.205, 0.19), 46)
    w += camera("head", (-0.415, -0.264, 0.692), (0.066, 0.049, 0.119), 46)
    w += camera("reader_over", (0.49, -0.495, 0.432), (-0.092, 0.887, 0.379), 44)
    w += camera("rear", (0.18, 0.92, 0.80), (0.085, -0.087, 0.123), 44)
    w += camera("side_track", (0.915, -1.502, 0.356), (0.59, 0.138, 0.022), 52)
    w += camera("cooperation", (-1.60, -0.37, 0.55), (0.105, 0.206, 0.19), 49)
    w += camera("shelf", (-0.038, -0.19, 0.83), (0.336, 0.006, 0.065), 57)
    w += camera("observer", (0.48, -0.82, 0.47), (0.83, -0.096, 0.27), 41)
    w += camera("crew_high", (-0.96, -0.73, 1.195), (-0.037, 0.184, 0.225), 46)
    w += camera("right", (0.48, -1.076, 0.75), (0.19, 0.30, 0.285), 55)
    w += camera("hero", (-1.09, -1.147, 0.777), (0.00, 0.154, 0.203), 44)
    w += camera("table_left", (-0.512, -0.668, 0.581), (-0.213, 0.01, 0.143), 48)
    w += camera("confer", (-0.887, -0.945, 0.582), (0.099, 0.235, 0.257), 45)
    w += camera("triad", (0.385, -0.929, 0.595), (0.068, 0.225, 0.243), 44)
    w += camera("key_view", (0.445, -0.418, 0.398), (0.102, 0.03, 0.093), 45)
    w += camera("operator", (-0.25, -0.528, 0.505), (-0.012, 0.071, 0.149), 49)
    w += camera("tools", (0.063, -0.46, 0.253), (0.142, 0.011, 0.085), 34)
    w += camera("point", (0.268, -0.202, 0.414), (-0.247, 0.474, 0.337), 46)
    w += camera("map_view", (-0.192, 0.083, 1.245), (-0.020, 0.037, 0.095), 64, (0, 1, 0))
    w += camera("return_view", (-0.344, -0.366, 0.247), (-0.10, 0.003, 0.102), 39)
    w += camera("near_lamp", (0.129, 0.20, 0.207), (0.391, 0.385, 0.116), 54)
    w += camera("near_radio", (0.14, -0.18, 0.246), (0.40, -0.349, 0.097), 51)
    w += camera("drive_side", (0.992, -1.05, -0.418), (0.76, 0.09, -0.50), 43)
    w += camera("cab", (-1.317, -1.33, 0.777), (0.029, 0.186, 0.143), 43)
    w += camera("tag_view", (-0.821, -0.197, 0.445), (-0.326, -0.087, 0.098), 52)
    # USB-size visible fiducial on C. Camera extrinsics are set at reset.
    dots, acts = fixture.dots(hardware)
    w += dots
    sensors = ""
    extras = fixtures.fasteners()
    for role, (pos, ang) in MOUNTS.items():
        if mixed and role != "A":
            continue
        if role == "A":
            pos = (pos[0] + hardware.x, pos[1] + hardware.y, pos[2])
        assets, bodies, act, extra = arms.parts("panda" if mixed else robot, role, pos, ang)
        root = ET.fromstring(bodies)
        parent = next(
            b for b in root.iter("body") if b.find(f"site[@name='{role}_tcp']") is not None
        )
        point = np.fromstring(parent.find(f"site[@name='{role}_tcp']").get("pos"), sep=" ")
        if role == "A":
            sensors += fixture.attach(parent, point)
        if role == "C":
            # An annular optical beacon integrated into the closed hand housing.
            for name, z, radius, depth, finish in [
                ("signal_head", -0.003, 0.021, 0.012, {"material": "van_nickel"}),
                ("signal_trim", 0.009, 0.022, 0.003, {"material": "van_rubber"}),
                (
                    "cue_marker",
                    0.018,
                    0.019,
                    0.006,
                    {"material": "signal", "rgba": ".94 .014 .60 1"},
                ),
                ("signal_cap", 0.027, 0.020, 0.003, {"material": "van_shadow"}),
                ("signal_end", 0.031, 0.016, 0.0015, {"material": "van_steel"}),
            ]:
                ET.SubElement(
                    parent,
                    "geom",
                    name=name,
                    type="cylinder",
                    pos=vec(point + [0, 0, z]),
                    size=vec([radius, depth]),
                    mass="0",
                    contype="8",
                    conaffinity="7",
                    **finish,
                )
        else:
            ET.SubElement(
                parent,
                "camera",
                name="relay" if role == "B" else "wrist",
                pos="0 0 0",
                fovy="39" if role == "B" else "64",
            )
        a += assets
        w += ET.tostring(root, encoding="unicode")
        acts += act
        extras += extra
    if mixed:
        aa, ww, ac, ex = fleet.parts()
        sensors += '<gyro name="B_gyro" site="B_IMU"/>'
        a += aa
        w += ww
        acts += ac
        extras += ex
    for r, (x, y, z) in (
        {"A": (-0.127, -0.438, 0.003)}
        if mixed
        else {
            "A": (-0.127, -0.438, 0.003),
            "B": (0.663, -0.159, 0.003),
            "C": (-0.312, 0.629, 0.003),
        }
    ).items():
        w += f'<geom type="box" pos="{x} {y} {z}" size=".072 .036 .003" material="tag_{r}"/>'
    xml = f"""<mujoco model="relay bench"><compiler angle="radian" autolimits="true"/>
    <statistic extent="3" center="0 0 0"/>
    <visual><global offwidth="1280" offheight="720"/><quality shadowsize="2048" offsamples="2"/><map znear=".007" zfar="10"/><headlight active="0"/></visual>
    <option timestep=".0025" integrator="implicitfast" solver="Newton" iterations="16" cone="elliptic" tolerance="1e-8"/>
    <asset>{a}</asset><worldbody>{w}</worldbody><actuator>{acts}</actuator><sensor>{sensors}</sensor>{extras}</mujoco>"""
    m = mj.MjModel.from_xml_string(xml, assets=files)
    d = mj.MjData(m)
    for r, p in PARK.items():
        if mixed and r != "A":
            continue
        arm = arms.Arm(m, d, r, "panda" if mixed else robot)
        arm.reset(arm.ik(p))
    mj.mj_forward(m, d)
    for name, r, offset, target in [
        ("relay", "B", (-0.072, 0.040, 0.115), PARK["C"]),
        ("wrist", "A", (0.066, -0.07, 0.129), (-0.10, -0.09, 0.074)),
    ]:
        if mixed and r == "B":
            continue
        cam = m.camera(name)
        bid = cam.bodyid[0]
        R = d.xmat[bid].reshape(3, 3)
        orig = d.site(r + "_tcp").xpos + offset
        cam.pos[:] = R.T @ (orig - d.xpos[bid])
        z = orig - target
        z /= np.linalg.norm(z)
        x = np.cross([0, 0, 1] if r == "B" else [0, 1, 0], z)
        x /= np.linalg.norm(x)
        mj.mju_mat2Quat(cam.quat, (R.T @ np.column_stack([x, np.cross(z, x), z])).ravel())
    m.light_bulbradius[0] = 0.122
    m.light_softness[0] = 0.62
    return m


_DIGITS = ("012345", "12", "01346", "01236", "1256", "02356", "023456", "012", "0123456", "012356")


def paint(m, d, state):
    def rgb(name, col):
        m.geom(name).rgba[:3] = col

    for part in ("lamp", "radio"):
        rgb(part + "_led", (1, 0.035, 0.018) if state.get(part, False) else (0.02, 0.4, 0.18))
    rgb("work_globe", (0.043, 0.042, 0.04) if state.get("lamp") else (1.0, 0.84, 0.42))
    rgb("tuner", (1, 0.025, 0.018) if state.get("radio") else (0.02, 0.44, 0.38))
    m.light_active[:] = not state.get("lamp", False)
    # The van lights extinguish during an outage. Keep backup LEDs lit.
    m.mat("van_warm").emission[0] = 0.0 if state.get("lamp") else 0.91
    m.mat("console_manual").rgba[:3] = (0.16, 0.16, 0.18) if state.get("lamp") else (1, 1, 1)
    light = (0.1, 0.87, 0.56)
    off = (0.027, 0.058, 0.052)
    n = ceil(state["clock"] - 1e-9)
    for k, s in enumerate(f"{n // 60:02}{n % 60:02}"):
        for j in range(7):
            rgb(f"digit{k}_{j}", light if str(j) in _DIGITS[int(s)] else off)
    for k in range(3):
        for s in [-1, 1]:
            rgb(f"strike{k}_{s}", (1, 0.08, 0.025) if k < state["strikes"] else off)
    for k in range(4):
        rgb(f"progress{k}", light if k < state["color"] else off)
        rgb(f"step{k}", light if k < state["direction"] else off)
    for k in range(10):
        rgb(
            f"meter{k}",
            (light if k < 7 else (1, 0.10, 0.025)) if k < state.get("gauge", 0) else off,
        )
    _, col = state.get("clue", [1, "blue"])
    rgb("clue_light", RGB[col] if state["direction"] < 4 else light)
    for k in range(6):
        rgb(
            f"braille{k}",
            (0.80, 0.85, 0.80) if d.joint("dot_stroke" + str(k)).qpos[0] > 0.0018 else off,
        )


def restricted(rgb):
    # A sees local contours, not RGB, text on the private sheet or the full board.
    gray = rgb.astype(float).mean(axis=2)
    h, w = gray.shape
    mask = np.hypot((np.arange(h)[:, None] - h * 0.5) / h, (np.arange(w) - w * 0.5) / h) < 0.39
    v = np.clip(sum(abs(g) for g in np.gradient(gray)) * 3, 0, 250) * mask + 4
    return np.repeat(v.astype("uint8")[:, :, None], 3, axis=2)
