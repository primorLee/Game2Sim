"""Mobile dual-arm manipulators with independent Dex3-1 fingers."""

import json
from pathlib import Path
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

from env.fetch import MANIFEST, ROOT

add = ET.SubElement
MODEL = MANIFEST["robot"]
WHEELS = np.array([[x, y] for x in (0.112, -0.34) for y in (0.199, -0.199)])
R = 0.102
SIDES = ("left", "right")


def vec(v):
    return " ".join(map(str, v))


BIPED = MODEL != "g2"


def robot(xml, base, motors):
    def visual(b, path, pos="0 0 0", rpy="0 0 0", color=".77 .82 .85 1"):
        add(
            b,
            "site",
            name="mesh:" + path + "@" + b.get("name"),
            type="sphere",
            size=".001",
            pos=pos,
            euler=rpy,
            rgba=color,
        )

    def servo(link, name, axis, limits, limit, group):
        armature, damp = {
            "leg": (".07", "1.4"),
            "arm": (".042", ".4"),
            "finger": (".0015", ".02"),
        }[group]
        add(
            link,
            "joint",
            name=name,
            axis=axis,
            range=limits,
            armature=armature,
            damping=damp,
        )
        add(motors, "motor", joint=name, ctrlrange=f"-{limit} {limit}")

    def proxy(link, group, name):
        if group == "arm":
            add(
                link,
                "geom",
                type="sphere",
                size=".024" if "wrist" in name or "hand" in name else ".034",
                group="3",
            )
        if group == "leg":
            if "ankle_roll" in name or "foot_roll" in name:
                side = "left" if name.startswith("l") else "right"
                h = 0.037 if MODEL == "g1" else 0.055
                add(
                    link,
                    "geom",
                    name=side + "_sole",
                    type="box",
                    size=".093 .044 .016",
                    pos=f".026 0 {0.016 - h}",
                    friction="1.25 .006 .001",
                    solref=".006 1",
                    priority="1",
                    group="3",
                )
            else:
                add(link, "geom", type="sphere", size=".04", group="3")
        if group == "finger":
            side = name.split("_")[0]
            sign = 1 if side == "left" else -1
            if "palm" in name:
                pos = [0.041, 0, 0]
                size = [0.041, 0.019, 0.043]
            elif "thumb" in name:
                length = 0.01 if "_0_" in name else 0.023
                pos = [0, -sign * length, 0]
                size = [0.01, length, 0.01]
            else:
                pos = [0.023, 0, 0]
                size = [0.023, 0.010, 0.012]
            add(
                link,
                "geom",
                name=name + "_pad",
                group="3",
                type="box",
                size=vec(size),
                pos=vec(pos),
                friction="1.6 .016 .0002",
                condim="4",
                solref=".004 1",
                priority="2",
            )

    def mount(link, side):
        kwargs = {"pos": ".048 0 0"}
        if MODEL == "gr1":
            kwargs = {"pos": "0 0 -.058", "euler": "0 1.570796327 0"}
        if MODEL == "g2":
            kwargs = {"pos": ".088 0 0"}
        name = side + "_hand_palm_link"
        palm = add(link, "body", name=name, **kwargs)
        # Fixed coupler in the palm frame. The G1 wrist ends 6.5 mm
        # short of the palm. The Fourier wrist face is 29 mm short.
        if MODEL in ("gr1", "g1"):
            gap = 0.029 if MODEL == "gr1" else 0.0065
            for k, (lo, hi, radius, color) in enumerate(
                [
                    (-gap - 0.001, 0.001, 0.018, ".29 .3 .32 1"),
                    (-min(0.005, gap), 0.0005, 0.021, ".74 .74 .74 1"),
                ]
            ):
                add(
                    palm,
                    "geom",
                    name=f"{side}_coupler{k}",
                    type="cylinder",
                    pos=vec([(lo + hi) / 2, 0, 0]),
                    euler="0 1.570796327 0",
                    size=vec([radius, (hi - lo) / 2]),
                    mass="0",
                    rgba=color,
                )
        key = "dex3_1_" + side[0]
        urdf(palm, ET.parse(ROOT / (key + ".urdf")), name, "finger", key)

    def urdf(b, tree, name, group, key):
        l = tree.find(f"link[@name='{name}']")
        if group:
            i = l.find("inertial")
            tensor = i.find("inertia")
            add(
                b,
                "inertial",
                pos=i.find("origin").get("xyz"),
                mass=i.find("mass").get("value"),
                fullinertia=vec(
                    [tensor.get("i" + v) for v in ("xx", "yy", "zz", "xy", "xz", "yz")]
                ),
            )
        proxy(b, group, name)
        for v in l.findall("visual"):
            mesh = v.find("geometry/mesh")
            if mesh is None:
                continue
            filename = mesh.get("filename")
            path = (
                filename.removeprefix("package://")
                if key == "g2"
                else key + "/" + Path(filename).name
            )
            # Inline URDF colors override references to named robot materials.
            material = v.find("material")
            paint = v.find("material/color")
            if paint is None and material is not None:
                paint = tree.find(f"material[@name='{material.get('name')}']/color")
            color = paint.get("rgba") if paint is not None else ".7 .7 .7 1"
            if key == "g2" and name.startswith(("arm_l_link", "arm_r_link")):
                # Genie Sim G2_NO_GRIPPER uses the neutral default on both arms.
                color = ".752941 .752941 .752941 1"
            if group == "finger":
                # Light assembly finish matching the local G1/O6 reference.
                # These are still the articulated Dex3-1 links.
                color = ".7 .7 .7 1"
            o = v.find("origin")
            visual(b, path, o.get("xyz"), o.get("rpy", "0 0 0"), color)

        def priority(j):
            n = j.find("child").get("link")
            return (int("hip" in n), int("right" in n or "arm_r" in n))

        for j in sorted(tree.findall("joint"), key=priority):
            if j.find("parent").get("link") != name:
                continue
            child = j.find("child").get("link")
            if group != "finger" and any(
                a in child
                for a in (
                    "chassis",
                    "wheel",
                    "rubber_hand",
                    "palm",
                    "imu_",
                    "mid360",
                    "d435",
                )
            ):
                continue
            sub = group
            if "shoulder" in child or child.startswith(("arm_l_link", "arm_r_link")):
                sub = "arm"
            if "hip" in child:
                sub = "leg"
            o = j.find("origin")
            if o is None:
                o = {}
            rotation = o.get("rpy", "0 0 0")
            if child in ("body_link1", "body_link2", "body_link3"):
                rotation = {
                    "body_link1": "0 -.84 0",
                    "body_link2": "0 1.62 0",
                    "body_link3": "0 -.78 0",
                }[child]
            link = add(
                b,
                "body",
                name="upper" if child == "torso_link" else child,
                pos=o.get("xyz", "0 0 0"),
                euler=rotation,
            )
            if j.get("type") == "fixed":
                sub = ""
            if sub and j.get("type") != "fixed":
                lim = j.find("limit")
                servo(
                    link,
                    j.get("name"),
                    j.find("axis").get("xyz"),
                    lim.get("lower") + " " + lim.get("upper"),
                    lim.get("effort"),
                    sub,
                )
            urdf(link, tree, child, sub, key)
            if "wrist_yaw" in child or child in ("arm_l_link7", "arm_r_link7"):
                mount(link, "left" if child.startswith(("left", "arm_l")) else "right")

    def fourier(b, el, group=""):
        n = el.get("name")
        for g in el.findall("geom[@class='visual']"):
            visual(
                b,
                "gr1t2/meshes/" + grfiles[g.get("mesh")],
                pos=g.get("pos", "0 0 0"),
                rpy=g.get("euler", "0 0 0"),
            )
        if group and el.find("inertial") is not None:
            add(b, "inertial", **el.find("inertial").attrib)
        if group and el.find("joint") is not None:
            j = el.find("joint")
            cap = 116 if group == "leg" else 14 if "hand" in n else 42
            servo(b, j.get("name"), j.get("axis"), j.get("range"), cap, group)
            proxy(b, group, n)

        # Keep the public arm / finger / leg actuator ordering.
        def order(c):
            key = c.get("name")
            return ("thigh" in key, key.startswith("right"))

        for c in sorted(el.findall("body"), key=order):
            key = c.get("name")
            if "end_effector" in key:
                continue
            sub = (
                "arm"
                if "upper_arm_pitch" in key
                else "leg"
                if "thigh" in key
                else group
            )
            child = add(
                b,
                "body",
                name="chest" if key == "torso_link" else key,
                pos=c.get("pos", "0 0 0"),
                euler=c.get("euler", "0 0 0"),
            )
            fourier(child, c, sub)
            if key.endswith("hand_pitch_link"):
                mount(child, key.split("_")[0])

    if MODEL == "gr1":
        source = ET.parse(ROOT / "gr1t2/mjcf/gr1t2.xml")
        grfiles = {m.get("name"): m.get("file") for m in source.findall("asset/mesh")}
        fourier(
            add(base, "body", name="pelvis", pos="-.023 0 .026"),
            source.find(".//body[@name='base_link']"),
        )
    elif MODEL == "g1":
        urdf(
            add(base, "body", name="origin", pos="-.025 0 -.065"),
            ET.parse(ROOT / "g1.urdf"),
            "pelvis",
            "",
            "unitree",
        )
    else:
        urdf(
            add(base, "body", name="origin", pos="-.165 0 -.719"),
            ET.parse(ROOT / "genie_robot/model.urdf"),
            "base_link",
            "",
            "g2",
        )


def visuals(xml):
    """Only the renderer loads triangle data. Sites store the URDF visual frames."""
    assets = xml.find("asset")
    for b in xml.iter("body"):
        for s in b.findall("site"):
            if not s.get("name", "").startswith("mesh:"):
                continue
            name = s.get("name")[5:]
            add(
                assets,
                "mesh",
                name=name,
                file=str(ROOT / name.split("@")[0]),
                inertia="shell",
            )
            add(
                b,
                "geom",
                type="mesh",
                mesh=name,
                pos=s.get("pos"),
                euler=s.get("euler"),
                rgba=s.get("rgba"),
                mass="0",
                contype="0",
                conaffinity="0",
            )


def pack_xml(masses):
    xml = ET.Element("mujoco")
    add(xml, "compiler", angle="radian", eulerseq="XYZ", balanceinertia="true")
    add(xml, "option", cone="elliptic", impratio="12")
    add(xml, "asset")
    world = add(xml, "worldbody")
    motors = add(xml, "actuator")
    add(world, "geom", name="ground", type="plane", size="0 0 .1", pos="0 0 -1.3")
    torso = add(world, "body", name="torso_link", pos="0 0 .784")
    add(torso, "freejoint", name="drive")

    def box(pos, size, mass, group="3"):
        add(
            torso,
            "geom",
            type="box",
            pos=pos,
            size=size,
            mass=str(mass),
            group=group,
            rgba=".11 .17 .2 1",
        )

    if BIPED:
        box("-.024 0 -.024", ".075 .088 .09", 9)
    else:
        box("-.16 0 -.60", ".28 .21 .059", 56)
        box("-.12 0 -.23", ".061 .075 .337", 10)
    box("-.05 0 .184", ".07 .089 .13", 6)
    box("-.046 0 .471", ".063 .064 .075", 0.5)
    box("-.202 0 .086", ".079 .038 .022", 0.42, "0")
    for name, angle in [("eyes", ".19 0 .98"), ("intake", ".83 0 .56")]:
        add(
            torso,
            "camera",
            name=name,
            pos=".163 0 .622" if MODEL == "g2" else ".124 0 .485",
            xyaxes="0 -1 0 " + angle,
            fovy="79",
        )
    robot(xml, torso, motors)
    # The palm proxy covers the thumb pivot. Avoid fighting this built-in overlap.
    contact = add(xml, "contact")
    if MODEL == "gr1":
        for leg in ("left_thigh_yaw_link", "right_thigh_yaw_link"):
            add(contact, "exclude", body1=leg, body2="torso_link")
    for hand in SIDES:
        add(
            contact,
            "exclude",
            body1=hand + "_hand_palm_link",
            body2=hand + "_hand_thumb_1_link",
        )
    # Each spherical drive is actuated about its own three local axes.
    for j, (x, y) in enumerate([] if BIPED else WHEELS):
        b = add(torso, "body", name=f"wheel{j}", pos=f"{x} {y} {R - 0.784}")
        add(b, "joint", name=f"spin{j}", type="ball", armature=".022")
        add(
            b,
            "geom",
            name=f"tire{j}",
            type="sphere",
            size=str(R),
            mass="1.4",
            friction="1.2 .001 .001",
            rgba=".09 .12 .14 1",
            solref=".007 1",
            priority="1",
        )
        for gear in ("1 0 0", "0 1 0", "0 0 1"):
            add(motors, "motor", joint=f"spin{j}", gear=gear, ctrlrange="-26 26")
        box(f"{x} {y} -.566", ".098 .077 .014", 0.25, "0")
    pack = add(torso, "body", name="rack", pos="-.29 0 .121")
    # A compliant harness permits roll and pitch under dynamic loads.
    for name, axis in (("sway", "1 0 0"), ("pitch", "0 1 0")):
        add(
            pack,
            "joint",
            name=name,
            type="hinge",
            axis=axis,
            stiffness="310",
            damping="12",
            range="-.11 .11",
            armature=".03",
        )
    add(
        pack,
        "geom",
        name="frame",
        type="box",
        size=".012 .122 .235",
        pos="0 0 .19",
        mass=".28",
        rgba=".10 .16 .18 1",
    )
    for joint in ("sway", "pitch"):
        add(motors, "motor", name="trim_" + joint, joint=joint, ctrlrange="-6 6")
    ties = add(xml, "equality")
    for i, mass in enumerate(masses):
        # Each level has a lateral rail and a vertical winch.
        slider = add(pack, "body", name=f"slide{i}", pos=f"0 0 {(i - 1) * 0.144}")
        clamp = add(slider, "body", name=f"clamp{i}")
        for carrier, axis, key, limits in [
            (slider, "0 -1 0", "out", "-.015 .94"),
            (clamp, "0 0 -1", "lower", "-.065 1.09"),
        ]:
            add(
                carrier,
                "inertial",
                pos="0 0 0",
                mass=".016",
                diaginertia=".0001 .0001 .0001",
            )
            add(
                carrier,
                "joint",
                name=f"{key}{i}",
                type="slide",
                axis=axis,
                armature=".048",
                damping="65",
                range=limits,
            )
            add(
                motors,
                "position",
                joint=f"{key}{i}",
                kp="3600",
                forcerange="-90 90",
                ctrlrange=limits,
            )
        # Each payload is a free body. Opening a tie removes only its constraint.
        case = add(world, "body", name=f"case{i}")
        add(case, "freejoint", name=f"parcel{i}")
        add(
            case,
            "geom",
            name=f"box{i}",
            type="box",
            size=".084 .137 .065",
            mass=str(mass),
            rgba=".89 .48 .06 1",
            friction="1 .01 .005",
        )
        add(
            ties,
            "weld",
            name=f"tie{i}",
            body1=f"clamp{i}",
            body2=f"case{i}",
            relpose="-.112 0 0 1 0 0 0",
            torquescale=".18",
            solref=".004 1",
        )
    # The top clamp extends over the operator for pickup at dispatch.
    clamp = world.find(".//body[@name='clamp5']")
    add(
        clamp,
        "joint",
        name="boom",
        type="slide",
        axis="1 0 0",
        range="-.01 .96",
        armature=".048",
        damping="65",
    )
    add(
        motors,
        "position",
        joint="boom",
        kp="3600",
        forcerange="-90 90",
        ctrlrange="0 .96",
    )
    clamp.find("joint").set("range", "-.20 1.09")
    motors.findall("position")[-2].set("ctrlrange", "-.20 1.09")
    ties[5].set("active", "false")
    world.find("body[@name='case5']").set("pos", ".388 0 .872")
    table = add(world, "body", name="table", pos=".388 0 .777")
    add(
        table,
        "joint",
        name="feed",
        type="slide",
        axis="0 1 0",
        range="0 1.8",
        damping="32",
    )
    add(
        table,
        "geom",
        name="bench",
        type="box",
        size=".106 .046 .03",
        mass="1",
        rgba=".12 .27 .29 1",
    )
    add(
        motors,
        "position",
        joint="feed",
        kp="900",
        forcerange="-60 60",
        ctrlrange="0 1.8",
    )
    return xml


class Walker:
    def __init__(self, xml, dt=0.002):
        self.m = m = mj.MjModel.from_xml_string(ET.tostring(xml, encoding="unicode"))
        self.d = d = mj.MjData(m)
        m.opt.timestep = dt
        self.substeps = round(0.02 / dt)
        self.balance = True
        self.push = self.lift = 0.0
        self.path = json.loads(Path(__file__).with_name("poses.json").read_text())
        self.arms = np.array([*range(7), *range(14, 21)])
        self.fingers = self.arms + 7
        self.target = np.zeros(28)
        self.target[self.arms] = self.path["home"]
        d.qpos[7:35] = self.target
        if BIPED:
            from env.walk import Steps

            self.legs = Steps(self)
        else:
            self.wheels = np.array([m.body(f"wheel{i}").id for i in range(4)])
        mj.mj_forward(m, d)
        for i in range(5):
            rack = d.body(f"clamp{i}")
            pose = d.joint(f"parcel{i}").qpos
            pose[:3] = rack.xpos + rack.xmat.reshape(3, 3) @ m.eq_data[i, 3:6]
            pose[3:] = rack.xquat
        mj.mj_forward(m, d)
        self.rack = m.body("rack").id
        self.speed = np.zeros(3)
        self.kp = np.array(([2400] * 4 + [980] * 3 + [12] * 7) * 2)
        self.kd = np.array(([35, 32, 20, 21, 10, 10, 10] + [0.22] * 7) * 2)
        self.manual = False
        self.trim = m.actuator("trim_sway").id
        self.sway = m.joint("sway").dofadr[0]

    def aim(self, path, amount, grip=0, single=False):
        poses = self.path[path]
        f = np.clip(amount, 0, 1) * (len(poses) - 1)
        i = min(int(f), len(poses) - 2)
        self.target[self.arms] = np.array(poses[i]) * (1 - f + i) + np.array(
            poses[i + 1]
        ) * (f - i)
        if single:
            self.target[14:21] = self.path["home"][7:]
        # Open the thumbs during approach, then oppose the curling fingers.
        spread = min(1.0, 2 * amount) if path == "lift" else 0.0
        close = grip / 0.66 if path == "lift" else 0.0
        for s, u in [(1, 7), (-1, 21)]:
            self.target[u : u + 7] = [
                0.0,
                s * (-0.22 - 0.18 * spread + 0.34 * close),
                s * (0.13 - 0.06 * spread + 0.47 * close),
                -s * grip,
                -s * grip * 0.54,
                -s * grip,
                -s * grip * 0.54,
            ]

    def drive(self, v, hook=None, reach=0.0):
        m, d = self.m, self.d
        if not self.manual:
            self.aim("press" if reach else "push", reach or self.push, 0.023)
        self.speed += np.clip(np.array(v) - self.speed, -0.055, 0.055)
        x, y, yaw = self.speed
        demand = (
            np.column_stack(
                (-(y + yaw * WHEELS[:, 0]), x - yaw * WHEELS[:, 1], np.zeros(4))
            )
            / R
        )
        if BIPED:
            self.legs.plan(self.speed)
        for _ in range(self.substeps):
            d.ctrl[:28] = (
                d.qfrc_bias[6:34]
                + self.kp * (self.target - d.qpos[7:35])
                - self.kd * d.qvel[6:34]
            )
            if BIPED:
                self.legs.act()
            else:
                jac = d.xmat[self.wheels].reshape(4, 3, 3)
                angular = np.einsum(
                    "nij,ni->nj", jac, demand @ d.xmat[1].reshape(3, 3).T
                )
                d.ctrl[28:40] = 3.9 * (angular.ravel() - d.qvel[34:46])
            # Stabilize the suspended payload from its own tilt and hinge rates.
            u = d.xmat[self.rack, 6:8]
            d.ctrl[self.trim : self.trim + 2] = (
                (np.array([-u[1], u[0]]) * 85 - 3 * d.qvel[self.sway : self.sway + 2])
                if self.balance and any(v)
                else 0
            )
            mj.mj_step(m, d)
            if hook:
                hook()
