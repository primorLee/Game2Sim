"""Shared scenery for the live RGB-D sensor and recorded pose playback."""

from math import cos, sin
from xml.etree.ElementTree import SubElement as add

from env.scene import GATE, LANES, STOPS, layout

INK = ".10 .15 .19"
METAL = ".34 .42 .45"
WHITE = ".87 .90 .83"
TEAL = ".05 .65 .64"
AMBER = ".98 .54 .07"
RED = ".86 .24 .09"


def vec(seq):
    return " ".join(map(str, seq))


def part(body, pos, size, color, kind="box", **attrs):
    return add(
        body,
        "geom",
        pos=vec(pos),
        size=vec(size),
        type=kind,
        rgba=color + " 1",
        mass="0",
        contype="0",
        conaffinity="0",
        **attrs,
    )


def fixtures(xml, seed):
    world = xml.find("worldbody")
    table = world.find("body[@name='table']")
    part(table, (0, 0, -0.401), (0.066, 0.04, 0.369), INK)
    part(table, (0, 0, -0.70), (0.10, 0.046, 0.072), AMBER)
    part(table, (0, 0, -0.067), (0.10, 0.047, 0.012), TEAL)
    mechanism(xml, world)
    for i in range(6):
        case = world.find(f".//body[@name='case{i}']")
        # Matching lid gasket, webbing, corner bumpers and side plates.
        for side in [-1, 1]:
            part(case, (0, side * 0.094, 0), (0.086, 0.009, 0.066), INK)
            part(case, (0, 0, 0.036), (0.0845, 0.1375, 0.003), INK)
            part(case, (0, side * 0.138, -0.006), (0.052, 0.002, 0.024), INK)
            part(case, (0, side * 0.141, 0.027), (0.034, 0.002, 0.004), METAL)
            part(case, (-0.087, side * 0.094, 0), (0.003, 0.012, 0.017), METAL)
            part(case, (-0.091, side * 0.094, 0), (0.002, 0.008, 0.011), INK)
            for y in [-1, 1]:
                for z in [-0.052, 0.054]:
                    part(case, (side * 0.069, y * 0.123, z), (0.016, 0.015, 0.011), INK)
            for j in range(6 - i):
                part(
                    case,
                    (-0.025 + j * 0.012, side * 0.141, -0.005),
                    (0.003, 0.001, 0.011),
                    WHITE,
                )
        part(case, (-0.085, 0, -0.008), (0.002, 0.072, 0.031), INK)
        part(case, (-0.088, 0.018, -0.008), (0.001, 0.042, 0.023), WHITE)
        for j in range(16):
            part(
                case,
                (-0.09, 0.049 - j * 0.004, -0.011),
                (0.001, 0.0007 + (j % 3) * 0.00027, 0.012),
                INK,
            )
        part(
            case,
            (-0.088, -0.046, -0.009),
            (0.002, 0.014, 0.011),
            TEAL,
            name=f"indicator{i}",
        )
    # Shoulder posts, overhead impact vanes and a mechanical entry rail.
    part(world, (GATE, -1, 0.55), (0.064, 0.55), INK, "cylinder")
    for z in (0.7, 0.8, 1.1):
        part(world, (GATE, -1, z), (0.067, 0.019), AMBER, "cylinder")
    gate = world.find("body[@name='gate']")
    for j in range(6):
        part(
            gate,
            (0, j * 0.25 + 0.13, 0),
            (0.028, 0.06, 0.098),
            WHITE,
        )
    plan = layout(seed)
    for i, (x, rises) in enumerate(plan["paths"]):
        if i == 3:
            deck = world.find("body[@name='ladder']")
            for sign in (-1, 1):
                part(
                    deck,
                    (-0.016, sign * 0.334, 1.1),
                    (0.006, 0.028, 0.24),
                    TEAL,
                    name=f"stripe_bank{sign}",
                )
                part(deck, (-0.016, sign * 0.334, 0.08), (0.039, 0.04, 0.08), METAL)
            for k in range(20):
                part(
                    deck,
                    (-0.014, 0, (k + 0.5) * 0.136),
                    (0.001, 0.29, 0.009),
                    AMBER if k % 4 == 0 else INK,
                )
            continue
        for j, rise in enumerate(rises):
            for side in (-1, 1):
                hill = world.find(f"geom[@name='hill{i}_{j}_{side}']")
                hill.set(
                    "rgba", (".42 .42 .36" if rise < 0.3 else ".34 .34 .29") + " 1"
                )
                half_length = float(hill.get("size").split()[0])
                if i != 3:
                    # Back the exposed slope with earth down to the valley floor.
                    a, b, c = map(float, hill.get("pos").split())
                    _bank, angle, _ = map(float, hill.get("euler").split())
                    part(
                        world,
                        (a - 0.29 * sin(angle), b, c - 0.29 * cos(angle)),
                        (half_length - 0.012, 0.575, 0.255),
                        ".52 .49 .38",
                        euler=hill.get("euler"),
                    )
        if i in plan["hazards"]:
            for sign in [-1, 1]:
                y = sign * 2.4
                if i == 1:
                    for k in (-1, 1):
                        part(
                            world,
                            (x + 1.6, y + sign * 1.17 + k * 0.56, 1.62),
                            (2.55, 0.65, 0.052),
                            ".60 .41 .19",
                            euler=f"{-k * 0.37} 0 0",
                        )
                        for dx in (-0.83, 1.6, 4):
                            part(
                                world,
                                (x + dx, y + sign * 1.17 + k * 0.99, 0.67),
                                (0.027, 0.027, 0.74),
                                METAL,
                            )
                    for j in range(3):
                        part(
                            world,
                            (x + j * 0.73, y, 0.47),
                            (0.35, 0.5, 0.46),
                            ".51 .29 .075",
                        )
                        part(world, (x + j * 0.73, y, 0.92), (0.35, 0.51, 0.035), INK)
                        for dx in [-0.21, 0.21]:
                            part(
                                world,
                                (x + j * 0.73 + dx, y, 0.5),
                                (0.025, 0.51, 0.45),
                                METAL,
                            )
                    part(world, (x, y, 1.58), (0.032, 1.55), METAL, "cylinder")
                    part(world, (x, y, 2.86), (0.15, 0.11), AMBER, "cylinder")
                    part(world, (x, y, 3.0), (0.18, 0.035), INK, "cylinder")
                else:
                    # Blackened root clusters and thin suspended strands mark the fog bank.
                    for k in range(16):
                        xx = x - 3.5 + k * 0.41
                        yy = y + sign * (0.22 + 0.33 * sin(k))
                        part(
                            world,
                            (xx, yy, 0.06),
                            (0.18, 0.16, 0.18),
                            INK,
                            euler=f".27 {sin(k) * 0.46} 0",
                        )
                        for d in [-1, 1]:
                            part(
                                world,
                                (xx, yy, 0.36),
                                (0.019, 0.46),
                                INK,
                                "cylinder",
                                euler=f"{d * 0.31} {sin(k) * 0.57} 0",
                            )
                        if k % 3 == 1:
                            part(
                                world,
                                (xx, yy, 3.8),
                                (0.007, 3.6),
                                INK,
                                "cylinder",
                                euler=f".013 {cos(k) * 0.04} 0",
                            )
    for i in range(6):
        # Upper hold points and guides on the moving backpack.
        rack = world.find(".//body[@name='rack']")
        for s in (-1, 1):
            part(rack, (-0.019, s * 0.097, i * 0.113), (0.009, 0.013, 0.048), METAL)
    landscape(world, plan)
    depot(world)
    # Static solids use the very same shapes for contact and RTX. A layer
    # separate from the articulated gate prevents collisions with its hinge.
    for k, g in enumerate(world.findall("geom")):
        if g.get("name"):
            continue
        g.set("name", f"fixture{k}")
        g.set("contype", "2")
        g.set("conaffinity", "1")
    # Gate swings about its own hinge. Ground is a separate collision layer.
    gate.find("geom").set("contype", "4")
    gate.find("geom").set("conaffinity", "1")
    for g in table.findall("geom"):
        g.set("contype", "1")
        g.set("conaffinity", "1")
    from env.rocks import rim

    rim(xml, plan["paths"][3][0])
    return xml


def mechanism(xml, world):
    # These segments connect real rail and clamp links. They exert no forces.
    rack = world.find(".//body[@name='rack']")
    # Twin loaded rails linking the compliant rack to the shoulder yoke.
    for side in [-1, 1]:
        part(rack, (0.089, side * 0.083, 0.096), (0.09, 0.016, 0.018), METAL)
        part(rack, (0.18, side * 0.083, 0.032), (0.017, 0.018, 0.08), INK)
    part(rack, (0, 0, 0.43), (0.012, 0.065, 0.16), INK)
    tendons = add(xml, "tendon")
    for side in (-1, 1):
        part(
            rack,
            (0.047, side * 0.079, -0.069),
            (0.053, 0.017, 0.025),
            INK,
            euler="0 -.6 0",
        )
        part(
            rack,
            (0.035, side * 0.084, 0.025),
            (0.051, 0.017, 0.016),
            INK,
            euler="0 .21 0",
        )
        part(rack, (0.004, side * 0.09, 0.19), (0.018, 0.013, 0.25), METAL)
    for i in range(6):
        slider = world.find(f".//body[@name='slide{i}']")
        clamp = world.find(f".//body[@name='clamp{i}']")
        part(slider, (0, 0, 0), (0.025, 0.036, 0.025), METAL)
        part(clamp, (-0.016, 0, 0), (0.014, 0.053, 0.023), TEAL)
        for tag, body, pos in [
            ("base", rack, (0, 0.034, 0.144 * i)),
            ("rail", slider, (0, 0, 0)),
            ("winch", slider, (0, 0, 0.043)),
            ("latch", clamp, (0, 0, 0)),
        ]:
            add(
                body,
                "site",
                name=f"{tag}{i}",
                pos=vec(pos),
                size=".001",
                rgba="0 0 0 0",
            )
        if i == 5:
            add(
                slider, "site", name="tip5", pos="0 0 .043", size=".001", rgba="0 0 0 0"
            )
        for a, b, w, color in [
            ("base", "rail", 0.016, AMBER),
            ("winch", "latch", 0.010, INK),
        ]:
            segment = add(tendons, "spatial", width=str(w), rgba=color + " 1")
            add(segment, "site", site=f"{a}{i}")
            if a == "winch" and i == 5:
                add(segment, "site", site="tip5")
            add(segment, "site", site=f"{b}{i}")


def landscape(world, plan):
    for x, width in [(-3.15, 1.66), (52.4, 1.43)]:
        sign = 1 if x < 0 else -1
        for side in [-1, 1]:
            y = side * (2.1 if x < 0 else 2.4)
            for j in range(24):
                off = (j / 23 - 0.5) * width * 2
                part(
                    world,
                    (x + sign * 0.009, y + off, 0.46),
                    (0.021, 0.018, 0.47),
                    METAL,
                )
            for z in (0.17, 0.93, 2.13):
                part(world, (x + sign * 0.06, y, z), (0.06, width, 0.034), METAL)
            for j in (-1, 1):
                part(
                    world,
                    (x + sign * 0.072, y + j * (width - 0.03), 1.24),
                    (0.069, 0.054, 1.28),
                    METAL,
                )
                part(
                    world,
                    (x + sign * 0.085, y + j * 0.73, 2.23),
                    (0.087, 0.24, 0.04),
                    WHITE,
                )
    for side in [-1, 1]:
        # The final outpost stands on the far bank.
        y = side * 2.4
        part(world, (54, y, 1.33), (1.6, 1.43, 1.4), INK)
        part(world, (54, y, 2.75), (1.68, 1.59, 0.056), METAL)
        for j in range(6):
            part(
                world,
                (52.38, y + (j - 2.5) * 0.44, 1.51),
                (0.021, 0.17, 0.45),
                ".31 .60 .64",
            )
        part(world, (52.35, y, 2.35), (0.045, 1.4, 0.072), AMBER)
    # A solar watchtower overlooks the patrol approach.
    for x in [8.3, 8.94]:
        for y in [2.48, 3.12]:
            part(world, (x, y, 1.64), (0.04, 0.04, 1.82), METAL)
    part(world, (8.62, 2.80, 3.06), (0.59, 0.59, 0.071), INK)
    part(world, (8.62, 2.80, 3.17), (0.6, 0.6, 0.055), AMBER)
    part(world, (8.62, 2.80, 3.61), (0.14, 0.36), WHITE, "cylinder")
    part(world, (8.62, 2.80, 3.98), (0.33, 0.09), TEAL, "cylinder")
    for i in range(11):
        part(world, (8.28, 2.8, 0.24 * (i + 1)), (0.022, 0.33, 0.019), METAL)
    # Dispatch shelter on the west end of the trail.
    for y in (-2.1, 2.1):
        part(world, (-4.4, y, 1.21), (1.25, 1.66, 1.32), INK)
        part(world, (-4.4, y, 2.54), (1.47, 1.86, 0.092), METAL)
        part(world, (-3.11, y, 1.95), (0.042, 1.59, 0.049), AMBER)
        for j in range(5):
            part(
                world,
                (-3.12, y + 0.54 * (j - 2), 1.37),
                (0.037, 0.229, 0.35),
                ".26 .49 .54",
            )


def depot(world):
    # One receiving center with an indexed metal conveyor.
    for i, x in [(4, STOPS[-1])]:
        accent = [AMBER, ".87 .29 .14", TEAL, ".39 .61 .92", ".89 .79 .56"][i]
        for j in range(1 + i % 3):
            part(world, (x - 0.58 + j * 0.58, 2.8, 0.44), (0.26, 0.42, 0.49), METAL)
            part(world, (x - 0.58 + j * 0.58, 2.8, 0.91), (0.28, 0.44, 0.08), accent)
        if i in (0, 2, 4):
            part(world, (x + 0.65, 2.23, 1.32), (0.028, 1.42), METAL, "cylinder")
            part(world, (x + 0.92, 2.23, 2.51), (0.28, 0.009, 0.124), accent)
        if i in (1, 4):
            part(world, (x, 3.91, 0.94), (1.49, 1.17, 1.03), INK)
            part(world, (x, 3.91, 2.03), (1.63, 1.32, 0.065), accent)
            for j in range(4):
                part(
                    world,
                    (x - 0.83 + j * 0.53, 2.72, 1.48),
                    (0.235, 0.013, 0.243),
                    ".48 .68 .72",
                )
        part(world, (x + 0.11, 0.87, 0.56), (0.29, 0.18, 0.56), INK)
        part(world, (x + 0.11, 0.87, 0.19), (0.35, 0.23, 0.19), METAL)
        part(world, (x + 0.11, 0.87, 1.14), (0.31, 0.19, 0.032), accent)
        button = world.find("body[@name='terminal0']")
        part(button, (0, 0.20, 0), (0.16, 0.19, 0.115), METAL)
        part(button, (0, -0.017, 0), (0.066, 0.003, 0.066), WHITE, euler="0 .785 0")
        # Vent slots, corner rails and switch surround.
        for j in range(7):
            part(
                world, (x + 0.11, 0.685, 0.43 + j * 0.029), (0.131, 0.012, 0.007), METAL
            )
        for side in (-1, 1):
            part(
                world,
                (x + 0.11 + side * 0.273, 0.68, 0.76),
                (0.021, 0.025, 0.33),
                METAL,
            )
            part(
                world,
                (x + 0.11 + side * 0.175, 0.68, 0.76),
                (0.008, 0.021, 0.28),
                accent,
            )
            part(button, (side * 0.194, -0.017, 0), (0.008, 0.004, 0.152), WHITE)
            part(button, (0, -0.017, side * 0.159), (0.197, 0.004, 0.009), WHITE)
        # Open steel canopy, with the stop number facing the chase camera.
        for dx in [-0.54, 0.54]:
            part(world, (x + dx, 1.18, 1.01), (0.054, 0.055, 1.01), INK)
            part(world, (x + dx, 1.18, 0.34), (0.059, 0.06, 0.20), AMBER)
        part(world, (x, 1.18, 1.64), (0.55, 0.065, 0.36), INK)
        part(world, (x, 1.16, 2.04), (0.79, 0.42, 0.045), METAL)
        part(world, (x, 0.74, 2.04), (0.79, 0.012, 0.04), accent)
        part(world, (x - 0.29, 1.10, 1.64), (0.016, 0.012, 0.205), TEAL)
        for j in range(5):
            part(
                world,
                (x - 0.19 + j * 0.098, 1.10, 1.36),
                (0.036, 0.01, 0.019),
                AMBER if j <= i else METAL,
            )
        segments = [
            (0, 0.2),
            (0.11, 0.1),
            (0.11, -0.1),
            (0, -0.2),
            (-0.11, -0.1),
            (-0.11, 0.1),
            (0, 0),
        ]
        for k in ("12", "01643", "01623", "5612", "05623")[i]:
            dx, dz = segments[int(k)]
            part(
                world,
                (x + 0.06 + dx, 1.10, 1.67 + dz),
                (0.111 if dx == 0 else 0.018, 0.012, 0.018 if dx == 0 else 0.091),
                WHITE,
            )
        deck = world.find("body[@name='conveyor']")
        for j in range(12):
            part(deck, ((j - 5.5) * 0.202, 0, 0.035), (0.094, 0.32, 0.002), METAL)
        for side in [-1, 1]:
            part(
                world,
                (x - 0.36, -0.8 + side * 0.36, 0.398),
                (2.14, 0.021, 0.036),
                AMBER,
            )
            for j in range(6):
                part(
                    world,
                    (x - 2.25 + j * 0.75, -0.80 + side * 0.30, 0.206),
                    (0.046, 0.035, 0.201),
                    INK,
                )
        part(world, (x - 0.36, -0.80, 0.37), (2.12, 0.34, 0.027), METAL)


class View:
    """A separate render model keeps cosmetic geometry out of the physics world."""

    def __init__(self, seed, height=360, width=640):
        from xml.etree.ElementTree import tostring

        import mujoco as mj

        from env.porter import visuals
        from env.scene import scene

        xml = scene(seed)
        visuals(xml)
        self.model = mj.MjModel.from_xml_string(tostring(xml, encoding="unicode"))
        from env.export import Stage

        self.data = mj.MjData(self.model)
        self.renderer = Stage(self.model, layout(seed)["paths"][3][0], width, height)

    def update(self, qpos, damage):
        import mujoco as mj

        self.data.qpos[:] = qpos
        self.model.site("tip5").pos[0] = self.data.joint("boom").qpos[0]
        mj.mj_forward(self.model, self.data)
        for i in range(6):
            color = (1, 0.05, 0.01, 1) if damage[i] >= 100 else (0.03, 0.92, 0.8, 1)
            self.model.geom(f"indicator{i}").rgba[:] = color
            self.model.geom(f"box{i}").rgba[:3] = (
                (0.76, 0.11, 0.04) if damage[i] >= 100 else (0.89, 0.48, 0.06)
            )

    def eyes(self, size=(640, 360), camera="eyes"):
        return self.renderer.observe(self.data, camera)

    def depth(self):
        return self.renderer.depth

    def slopes(self, depth):
        """Local grade estimates from head depth and an IMU gravity reference."""
        import numpy as np

        rows, cols = depth.shape
        f = (
            0.5
            * rows
            / np.tan(np.deg2rad(self.model.cam_fovy[self.model.camera("eyes").id] / 2))
        )
        y, x = np.mgrid[:rows, :cols]
        z = depth
        cloud = np.stack(
            ((x + 0.5 - cols / 2) * z / f, (rows / 2 - y - 0.5) * z / f, -z), axis=-1
        )
        up = self.data.cam_xmat[self.model.camera("eyes").id].reshape(3, 3)[2]
        right = np.cross([0, 0, -1], up)
        if np.linalg.norm(right) < 1e-5:
            return [None] * 3
        right /= np.linalg.norm(right)
        forward = np.cross(up, right)
        height = cloud @ up
        distance = cloud @ forward
        side = cloud @ right
        values = []
        for offset in reversed(LANES):
            mask = (
                (distance > 3.6)
                & (distance < 4.65)
                & (height < -0.64)
                & (height > -1.65)
                & (abs(side - offset) < 0.32)
            )
            if mask.sum() < 12 or np.ptp(distance[mask]) < 0.48:
                values.append(None)
            else:
                matrix = np.column_stack(
                    (distance[mask], side[mask], np.ones(mask.sum()))
                )
                grade = np.linalg.lstsq(matrix, height[mask], rcond=None)[0][0]
                values.append(round(float(np.degrees(np.arctan(grade))), 1))
        return values

    def close(self):
        self.renderer.close()
