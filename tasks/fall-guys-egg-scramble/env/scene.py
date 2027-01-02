"""Vibrant Fall Guys Egg Scramble MuJoCo 4.2.0 MJCF scene builder.

Loads the real Franka Emika Panda from `env/panda/{panda.xml,panda_assets.zip}`
and generates crisp procedural game-show stadium textures in memory with PIL,
compiling via `MjModel.from_xml_string(xml, assets=...)` using flat basenames.
Imported lazily inside `env/sim.py` so pure-Python CI tests need no simulator.
"""

from __future__ import annotations

import io
import math
import pathlib
import xml.etree.ElementTree as ET
import zipfile

import mujoco
from PIL import Image, ImageDraw

from env.layout import (
    ARENA_HALF_X,
    ARENA_HALF_Y,
    BLUE_RIM_X,
    BUZZER_POS,
    NEST_HALF_Y,
    NEST_RIM_HEIGHT,
    RED_RIM_X,
)

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent
PANDA_DIR = TASK_DIR / "env" / "panda"

_ASSET_CACHE: dict[str, bytes] | None = None
_PANDA_SECTIONS: dict[str, str] | None = None


def _make_arena_floor_png() -> bytes:
    """Render a seamless 2048x1536 Fall Guys stadium floor texture (zero coplanar floor decals -> zero Z-fighting)."""
    W, H = 2048, 1536
    im = Image.new("RGB", (W, H), (242, 240, 248))
    draw = ImageDraw.Draw(im)

    def wx_to_px(x: float) -> int:
        return int(round((x + ARENA_HALF_X) / (2.0 * ARENA_HALF_X) * W))

    def wy_to_py(y: float) -> int:
        # MuJoCo box top-face texture V=0 maps to -Y (bottom of image in PIL -> flip Y)
        return int(round((ARENA_HALF_Y - y) / (2.0 * ARENA_HALF_Y) * H))

    # 1. Vibrant Fall Guys pastel checkerboard stadium floor tiles (balanced mid-tone so white Panda & eggs pop!)
    cols, rows = 20, 16
    tw, th = W / cols, H / rows
    for r in range(rows):
        for c in range(cols):
            x0, y0 = int(round(c * tw)), int(round(r * th))
            x1, y1 = int(round((c + 1) * tw)), int(round((r + 1) * th))
            col = (152, 204, 218) if (r + c) % 2 == 0 else (132, 188, 206)
            draw.rectangle([x0, y0, x1, y1], fill=col)

    # 2. Bright pastel perimeter track border inside arena walls
    draw.rectangle([18, 18, W - 18, H - 18], outline=(235, 92, 156), width=16)
    draw.rectangle([40, 40, W - 40, H - 40], outline=(252, 206, 62), width=8)

    # 3. Central Egg Pit circular game-show ring + starburst medallion
    cx, cy = wx_to_px(0.0), wy_to_py(0.0)
    rx_outer = int(round(2.12 / (2.0 * ARENA_HALF_X) * W))
    ry_outer = int(round(2.12 / (2.0 * ARENA_HALF_Y) * H))
    draw.ellipse([cx - rx_outer, cy - ry_outer, cx + rx_outer, cy + ry_outer], fill=(242, 218, 158), outline=(244, 164, 34), width=18)

    rx_mid = int(round(1.68 / (2.0 * ARENA_HALF_X) * W))
    ry_mid = int(round(1.68 / (2.0 * ARENA_HALF_Y) * H))
    draw.ellipse([cx - rx_mid, cy - ry_mid, cx + rx_mid, cy + ry_mid], fill=(122, 198, 182), outline=(42, 162, 146), width=12)

    # Alternating pastel radial slices inside central pit ring
    n_slices = 12
    for k in range(n_slices):
        a0 = k * (360.0 / n_slices)
        a1 = (k + 0.5) * (360.0 / n_slices)
        rx_in = int(round(1.62 / (2.0 * ARENA_HALF_X) * W))
        ry_in = int(round(1.62 / (2.0 * ARENA_HALF_Y) * H))
        draw.pieslice([cx - rx_in, cy - ry_in, cx + rx_in, cy + ry_in], start=a0, end=a1, fill=(102, 182, 168))

    rx_gold = int(round(0.56 / (2.0 * ARENA_HALF_X) * W))
    ry_gold = int(round(0.56 / (2.0 * ARENA_HALF_Y) * H))
    draw.ellipse([cx - rx_gold, cy - ry_gold, cx + rx_gold, cy + ry_gold], fill=(248, 196, 62), outline=(214, 134, 18), width=12)
    rx_core = int(round(0.24 / (2.0 * ARENA_HALF_X) * W))
    ry_core = int(round(0.24 / (2.0 * ARENA_HALF_Y) * H))
    draw.ellipse([cx - rx_core, cy - ry_core, cx + rx_core, cy + ry_core], fill=(252, 224, 128), outline=(245, 245, 250), width=6)

    # 4. Recessed Blue Team Nest floor basin (West, -X)
    bx0, bx1 = wx_to_px(-ARENA_HALF_X), wx_to_px(BLUE_RIM_X)
    by0, by1 = wy_to_py(NEST_HALF_Y), wy_to_py(-NEST_HALF_Y)
    draw.rectangle([bx0, by0, bx1, by1], fill=(28, 96, 196))
    bstep = 64
    for y in range(by0, by1, bstep):
        for x in range(bx0, bx1, bstep):
            if ((x // bstep) + (y // bstep)) % 2 == 0:
                draw.rectangle([x, y, min(bx1, x + bstep), min(by1, y + bstep)], fill=(44, 118, 220))
    draw.rectangle([bx0 + 10, by0 + 10, bx1 - 10, by1 - 10], outline=(168, 218, 255), width=8)

    # Blue approach apron chevrons right outside Blue Nest rim
    ap_bx0, ap_bx1 = wx_to_px(BLUE_RIM_X + 0.05), wx_to_px(BLUE_RIM_X + 0.68)
    draw.rectangle([ap_bx0, by0 + 24, ap_bx1, by1 - 24], fill=(118, 178, 232), outline=(44, 120, 216), width=6)
    for sy in (-0.90, 0.0, 0.90):
        py = wy_to_py(sy)
        px_tip = wx_to_px(BLUE_RIM_X + 0.16)
        px_tail = wx_to_px(BLUE_RIM_X + 0.44)
        draw.polygon([(px_tip, py), (px_tail, py - 34), (px_tail + 24, py - 34), (px_tip + 24, py), (px_tail + 24, py + 34), (px_tail, py + 34)], fill=(30, 102, 206))

    # 5. Recessed Red Team Nest floor basin (East, +X)
    rx0, rx1 = wx_to_px(RED_RIM_X), wx_to_px(ARENA_HALF_X)
    ry0, ry1 = wy_to_py(NEST_HALF_Y), wy_to_py(-NEST_HALF_Y)
    draw.rectangle([rx0, ry0, rx1, ry1], fill=(196, 36, 66))
    for y in range(ry0, ry1, bstep):
        for x in range(rx0, rx1, bstep):
            if ((x // bstep) + (y // bstep)) % 2 == 0:
                draw.rectangle([x, y, min(rx1, x + bstep), min(ry1, y + bstep)], fill=(222, 54, 84))
    draw.rectangle([rx0 + 10, ry0 + 10, rx1 - 10, ry1 - 10], outline=(255, 190, 206), width=8)

    # Red approach apron chevrons right outside Red Nest rim
    ap_rx0, ap_rx1 = wx_to_px(RED_RIM_X - 0.68), wx_to_px(RED_RIM_X - 0.05)
    draw.rectangle([ap_rx0, ry0 + 24, ap_rx1, ry1 - 24], fill=(234, 146, 166), outline=(206, 52, 82), width=6)
    for sy in (-0.90, 0.0, 0.90):
        py = wy_to_py(sy)
        px_tip = wx_to_px(RED_RIM_X - 0.16)
        px_tail = wx_to_px(RED_RIM_X - 0.44)
        draw.polygon([(px_tip, py), (px_tail, py - 34), (px_tail - 24, py - 34), (px_tip - 24, py), (px_tail - 24, py + 34), (px_tail, py + 34)], fill=(204, 40, 72))

    # 6. Blue Nest Buzzer standing target pad on floor
    bz_x, bz_y = wx_to_px(BUZZER_POS[0] + 0.56), wy_to_py(BUZZER_POS[1])
    draw.ellipse([bz_x - 42, bz_y - 42, bz_x + 42, bz_y + 42], fill=(246, 204, 82), outline=(36, 110, 212), width=7)

    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_striped_wall_png(c1: tuple[int, int, int], c2: tuple[int, int, int]) -> bytes:
    """Crisp 512x512 diagonal pastel game-show stripe texture."""
    S = 512
    im = Image.new("RGB", (S, S), c1)
    draw = ImageDraw.Draw(im)
    step = 64
    for x in range(-S, 2 * S, step * 2):
        draw.polygon([(x, 0), (x + step, 0), (x + step - S, S), (x - S, S)], fill=c2)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _load_assets() -> dict[str, bytes]:
    """Load official Apache-2.0 Panda meshes + procedural game-show textures with flat basenames."""
    global _ASSET_CACHE
    if _ASSET_CACHE is not None:
        return _ASSET_CACHE
    assets: dict[str, bytes] = {}
    with zipfile.ZipFile(PANDA_DIR / "panda_assets.zip", "r") as zf:
        for info in zf.infolist():
            if not info.is_dir():
                base = pathlib.Path(info.filename).name
                assets[base] = zf.read(info.filename)
    assets["arena_floor.png"] = _make_arena_floor_png()
    assets["wall_pink_stripe.png"] = _make_striped_wall_png((244, 108, 166), (255, 148, 194))
    assets["wall_blue_stripe.png"] = _make_striped_wall_png((42, 130, 232), (76, 164, 248))
    assets["wall_red_stripe.png"] = _make_striped_wall_png((228, 54, 84), (248, 94, 122))
    _ASSET_CACHE = assets
    return assets


def _load_panda_sections() -> dict[str, str]:
    """Parse official Franka Emika Panda MJCF and configure high-friction stiff finger pads."""
    global _PANDA_SECTIONS
    if _PANDA_SECTIONS is not None:
        return _PANDA_SECTIONS

    root = ET.fromstring((PANDA_DIR / "panda.xml").read_text(encoding="utf-8"))
    for default in root.iter("default"):
        cls = default.attrib.get("class", "")
        if cls.startswith("fingertip_pad_collision"):
            geom = default.find("geom")
            if geom is not None:
                geom.set("solref", "0.004 1")
                geom.set("solimp", "0.95 0.99 0.001")
                geom.set("priority", "1")
                geom.set("friction", "2.2 0.01 0.001")
                geom.set("condim", "4")

    # Real Franka Emika Hand split-tendon actuator: +-100 N total (50 N/finger)
    for act in root.iter("general"):
        if act.attrib.get("name") == "actuator8":
            act.set("forcerange", "-100 100")
            act.set("ctrlrange", "0 0.04")
            act.set("gainprm", "5500 0 0")
            act.set("biasprm", "0 -5500 -90")

    default_xml = "".join(ET.tostring(c, encoding="unicode") for c in root.find("default"))
    asset_xml = "".join(ET.tostring(c, encoding="unicode") for c in root.find("asset"))
    link0 = root.find("worldbody").find("body")
    for body in link0.iter("body"):
        if body.attrib.get("name") == "hand":
            ET.SubElement(
                body,
                "site",
                {"name": "grip_site", "pos": "0 0 0.103", "size": "0.006", "rgba": "0.1 0.95 0.2 0"},
            )
            ET.SubElement(
                body,
                "camera",
                {
                    "name": "wrist_cam",
                    "pos": "0.0 0.095 0.015",
                    "xyaxes": "-1 0 0 0 0.680 -0.733",
                    "fovy": "74",
                },
            )
    link0.set("pos", "0 0 0.24")
    link0_xml = ET.tostring(link0, encoding="unicode")
    tendon_xml = "".join(ET.tostring(c, encoding="unicode") for c in root.find("tendon"))
    eq_xml = "".join(ET.tostring(c, encoding="unicode") for c in root.find("equality"))
    act_xml = "".join(ET.tostring(c, encoding="unicode") for c in root.find("actuator"))
    contact_xml = "".join(ET.tostring(c, encoding="unicode") for c in root.find("contact"))

    _PANDA_SECTIONS = {
        "default": default_xml,
        "asset": asset_xml,
        "link0": link0_xml,
        "tendon": tendon_xml,
        "equality": eq_xml,
        "actuator": act_xml,
        "contact": contact_xml,
    }
    return _PANDA_SECTIONS


def _camera_xyaxes(pos: tuple[float, float, float], target: tuple[float, float, float]) -> str:
    dx, dy, dz = target[0] - pos[0], target[1] - pos[1], target[2] - pos[2]
    fl = math.sqrt(dx * dx + dy * dy + dz * dz)
    fx, fy, fz = dx / fl, dy / fl, dz / fl
    rl = math.hypot(fy, -fx)
    rx, ry, rz = fy / rl, -fx / rl, 0.0
    ux = ry * fz - rz * fy
    uy = rz * fx - rx * fz
    uz = rx * fy - ry * fx
    return f"{rx:.5f} {ry:.5f} {rz:.5f} {ux:.5f} {uy:.5f} {uz:.5f}"


def _build_egg_xml(egg: dict) -> str:
    """Plump glossy Fall Guys White or Golden Egg with stable flat base, cylindrical hug belly, and Panda crown neck."""
    name = egg["name"]
    is_gold = egg["kind"] == "gold"
    mass = float(egg["mass"])
    ex, ey, ez = egg["pos"]
    yaw = float(egg["yaw"])
    cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)

    shell_mat = "egg_gold_shell" if is_gold else "egg_white_shell"
    band_mat = "egg_gold_trim" if is_gold else f"egg_band_{egg.get('band', 'cyan')}"
    crown_mat = "egg_gold_crown" if is_gold else "egg_white_crown"
    ixx, iyy, izz = (0.0028, 0.0028, 0.0022) if is_gold else (0.0020, 0.0020, 0.0016)

    return f"""
    <body name="{name}" pos="{ex:.3f} {ey:.3f} {ez:.3f}" quat="{cq:.6f} 0 0 {sq:.6f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 0.076" mass="{mass:.2f}" diaginertia="{ixx:.4f} {iyy:.4f} {izz:.4f}"/>
      <!-- Pure-physics convex collision primitives (group 3 hidden from renderer; flush 36 mm parallel pinch fin, zero overhang!) -->
      <geom name="{name}_foot_c" type="cylinder" size="0.068 0.012" pos="0 0 0.012" group="3" friction="0.95 0.01 0.001"/>
      <geom name="{name}_belly_c" type="cylinder" size="0.076 0.058" pos="0 0 0.084" group="3" friction="2.0 0.01 0.001" condim="4" solref="0.004 1"/>
      <geom name="{name}_neck_c" type="box" size="0.018 0.048 0.036" pos="0 0 0.202" group="3" friction="2.4 0.01 0.001" condim="4" solref="0.004 1"/>
      <!-- Glossy Fall Guys egg visual assembly (group 0, non-colliding) -->
      <geom name="{name}_v_shell" type="ellipsoid" size="0.084 0.084 0.112" pos="0 0 0.104" material="{shell_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_band" type="cylinder" size="0.0855 0.016" pos="0 0 0.096" material="{band_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_neck" type="box" size="0.017 0.044 0.034" pos="0 0 0.202" material="{crown_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_crest" type="capsule" fromto="0 -0.032 0.236 0 0.032 0.236" size="0.017" material="{band_mat}" contype="0" conaffinity="0"/>
      <site name="{name}_grasp" pos="0 0 0.206" size="0.008" rgba="0.2 1 0.2 0"/>
    </body>"""


def _build_nest_xml(side: str) -> str:
    """Build a recessed Blue (West) or Red (East) terraced team nest with perimeter rim and LED scoreboard arch."""
    is_blue = side == "blue"
    sgn = -1.0 if is_blue else 1.0
    rim_x = BLUE_RIM_X if is_blue else RED_RIM_X
    wall_mat = "nest_blue_wall" if is_blue else "nest_red_wall"
    step_mat = "nest_blue_step" if is_blue else "nest_red_step"
    rim_mat = "nest_blue_rim" if is_blue else "nest_red_rim"
    hy = NEST_HALF_Y
    rh = NEST_RIM_HEIGHT
    hx_out = ARENA_HALF_X

    parts: list[str] = []

    # 1. Front pit-facing perimeter rim (collision + crisp white-capped visual)
    parts.append(
        f'<geom name="{side}_rim_front_c" type="box" size="0.042 {hy+0.04:.3f} {rh*0.5:.4f}" '
        f'pos="{rim_x:.3f} 0.0 {rh*0.5:.4f}" group="3" friction="0.7 0.01 0.001"/>'
    )
    parts.append(
        f'<geom name="{side}_rim_front_v" type="box" size="0.040 {hy+0.04:.3f} {rh*0.5-0.012:.4f}" '
        f'pos="{rim_x:.3f} 0.0 {rh*0.5-0.012:.4f}" material="{rim_mat}" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="{side}_rim_front_cap" type="box" size="0.046 {hy+0.05:.3f} 0.014" '
        f'pos="{rim_x:.3f} 0.0 {rh-0.012:.4f}" material="gloss_white" contype="0" conaffinity="0"/>'
    )

    # 2. North and South terraced recessed nest side walls (3-step stadium tiers)
    mid_x = 0.5 * (rim_x + sgn * hx_out)
    span_x = abs(sgn * hx_out - rim_x) * 0.5
    for y_sgn, y_tag in ((1.0, "n"), (-1.0, "s")):
        # Collision containment wall along side of nest
        parts.append(
            f'<geom name="{side}_side_{y_tag}_c" type="box" size="{span_x:.3f} 0.06 0.24" '
            f'pos="{mid_x:.3f} {y_sgn*(hy+0.06):.3f} 0.24" group="3"/>'
        )
        # 3 stepped visual tiers rising outward
        for tier, (dy_off, th) in enumerate(((0.06, 0.16), (0.20, 0.32), (0.34, 0.48))):
            tmat = step_mat if tier % 2 == 0 else wall_mat
            parts.append(
                f'<geom name="{side}_side_{y_tag}_t{tier}" type="box" size="{span_x+0.02:.3f} 0.08 {th*0.5:.3f}" '
                f'pos="{mid_x:.3f} {y_sgn*(hy+dy_off):.3f} {th*0.5:.3f}" material="{tmat}" contype="0" conaffinity="0"/>'
            )
            parts.append(
                f'<geom name="{side}_side_{y_tag}_cap{tier}" type="box" size="{span_x+0.03:.3f} 0.085 0.015" '
                f'pos="{mid_x:.3f} {y_sgn*(hy+dy_off):.3f} {th+0.008:.3f}" material="gloss_white" contype="0" conaffinity="0"/>'
            )

    # 3. Rear terraced nest stadium wall + overhead team scoreboard arch with 7 live LED score bulbs
    back_x = sgn * (hx_out - 0.10)
    parts.append(
        f'<geom name="{side}_back_c" type="box" size="0.10 {hy+0.38:.3f} 0.35" '
        f'pos="{back_x:.3f} 0.0 0.35" group="3"/>'
    )
    for tier, (dx_in, th) in enumerate(((0.0, 0.22), (-0.14, 0.42), (-0.26, 0.62))):
        tx = sgn * (hx_out - 0.14 - dx_in)
        tmat = wall_mat if tier % 2 == 0 else step_mat
        parts.append(
            f'<geom name="{side}_back_t{tier}" type="box" size="0.09 {hy+0.36:.3f} {th*0.5:.3f}" '
            f'pos="{tx:.3f} 0.0 {th*0.5:.3f}" material="{tmat}" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="{side}_back_cap{tier}" type="box" size="0.095 {hy+0.37:.3f} 0.016" '
            f'pos="{tx:.3f} 0.0 {th+0.008:.3f}" material="gloss_white" contype="0" conaffinity="0"/>'
        )

    # Scoreboard arch pillars & horizontal banner bar behind nest
    arch_x = sgn * (hx_out - 0.08)
    for y_sgn, tag in ((1.0, "n"), (-1.0, "s")):
        parts.append(
            f'<geom name="{side}_arch_post_{tag}" type="cylinder" size="0.075 0.92" '
            f'pos="{arch_x:.3f} {y_sgn*1.42:.3f} 0.92" material="{rim_mat}" contype="0" conaffinity="0"/>'
        )
    parts.append(
        f'<geom name="{side}_arch_bar" type="box" size="0.10 1.54 0.18" '
        f'pos="{arch_x:.3f} 0.0 1.84" material="{rim_mat}" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="{side}_arch_trim" type="box" size="0.115 1.58 0.032" '
        f'pos="{arch_x:.3f} 0.0 2.03" material="gloss_white" contype="0" conaffinity="0"/>'
    )
    # 7 dynamic glowing scoreboard LED bulbs facing inward toward central pit
    led_x = arch_x - sgn * 0.115
    for idx in range(7):
        ly = -1.14 + idx * 0.38
        parts.append(
            f'<geom name="{side}_led_{idx}" type="sphere" size="0.075" '
            f'pos="{led_x:.3f} {ly:.3f} 1.84" material="led_off" contype="0" conaffinity="0"/>'
        )

    return "\n    ".join(parts)


def _build_arena_walls_xml(layout: dict) -> str:
    """Build outer game-show arena containment walls, bright pink/yellow stadium backdrop, and foam pylons."""
    hx, hy = ARENA_HALF_X, ARENA_HALF_Y
    parts: list[str] = []

    # Thick hidden collision containment walls (group 3)
    parts.append(f'<geom name="bound_n_c" type="box" size="{hx+0.4:.2f} 0.25 1.50" pos="0 {hy+0.25:.2f} 1.50" group="3"/>')
    parts.append(f'<geom name="bound_s_c" type="box" size="{hx+0.4:.2f} 0.25 1.50" pos="0 {-hy-0.25:.2f} 1.50" group="3"/>')
    parts.append(f'<geom name="bound_w_c" type="box" size="0.25 {hy+0.4:.2f} 1.50" pos="{-hx-0.25:.2f} 0 1.50" group="3"/>')
    parts.append(f'<geom name="bound_e_c" type="box" size="0.25 {hy+0.4:.2f} 1.50" pos="{hx+0.25:.2f} 0 1.50" group="3"/>')

    # North vibrant game-show bumper wall (visible across upper background of main_cam)
    parts.append(
        f'<geom name="wall_north_v" type="box" size="{hx+0.15:.2f} 0.14 0.56" '
        f'pos="0.0 {hy+0.10:.2f} 0.56" material="wall_pink_mat" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="wall_north_cap" type="box" size="{hx+0.18:.2f} 0.17 0.055" '
        f'pos="0.0 {hy+0.10:.2f} 1.15" material="sunny_yellow" contype="0" conaffinity="0"/>'
    )
    # Festive studio pillars & archway along North stadium edge
    for idx, px in enumerate((-3.8, -2.1, 0.0, 2.1, 3.8)):
        pmat = "sunny_yellow" if idx % 2 == 0 else "mint_accent"
        parts.append(
            f'<geom name="north_pillar_{idx}" type="cylinder" size="0.13 0.72" '
            f'pos="{px:.2f} {hy+0.14:.2f} 0.72" material="{pmat}" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="north_orb_{idx}" type="sphere" size="0.15" '
            f'pos="{px:.2f} {hy+0.14:.2f} 1.50" material="gloss_white" contype="0" conaffinity="0"/>'
        )

    # Low South foreground curb (0.14 m) so main_cam has 100% unobstructed view of pit & nests
    parts.append(
        f'<geom name="wall_south_curb" type="box" size="{hx+0.16:.2f} 0.10 0.09" '
        f'pos="0.0 {-hy-0.08:.2f} 0.09" material="wall_pink_mat" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="wall_south_cap" type="box" size="{hx+0.18:.2f} 0.115 0.025" '
        f'pos="0.0 {-hy-0.08:.2f} 0.19" material="gloss_white" contype="0" conaffinity="0"/>'
    )

    # Two soft padded Fall Guys game-show foam pylons (seed-shifted)
    for pylon in layout.get("pylons", []):
        pname = pylon["name"]
        px, py = pylon["pos"]
        rad = float(pylon["radius"])
        pmat = "pylon_pink" if pylon.get("color") == "pink" else "sunny_yellow"
        parts.append(
            f'<geom name="{pname}_c" type="cylinder" size="{rad:.3f} 0.42" '
            f'pos="{px:.3f} {py:.3f} 0.42" group="3"/>'
        )
        parts.append(
            f'<geom name="{pname}_base" type="cylinder" size="{rad+0.03:.3f} 0.05" '
            f'pos="{px:.3f} {py:.3f} 0.05" material="gloss_white" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="{pname}_body" type="cylinder" size="{rad:.3f} 0.36" '
            f'pos="{px:.3f} {py:.3f} 0.42" material="{pmat}" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="{pname}_stripe" type="cylinder" size="{rad+0.008:.3f} 0.06" '
            f'pos="{px:.3f} {py:.3f} 0.42" material="gloss_white" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="{pname}_dome" type="sphere" size="{rad:.3f}" '
            f'pos="{px:.3f} {py:.3f} 0.78" material="{pmat}" contype="0" conaffinity="0"/>'
        )

    # Blue Nest spring-loaded Score-Lock Buzzer Podium (real vertical slide joint!)
    bx, by, bz = BUZZER_POS
    parts.append(
        f"""
    <body name="blue_buzzer_podium" pos="{bx:.3f} {by:.3f} 0.0">
      <geom name="buzzer_pedestal_c" type="cylinder" size="0.11 0.145" pos="0 0 0.145" group="3"/>
      <geom name="buzzer_pedestal_v" type="cylinder" size="0.115 0.145" pos="0 0 0.145" material="nest_blue_rim" contype="0" conaffinity="0"/>
      <geom name="buzzer_collar_v" type="cylinder" size="0.128 0.020" pos="0 0 0.295" material="gloss_white" contype="0" conaffinity="0"/>
      <geom name="buzzer_status_ring" type="cylinder" size="0.132 0.012" pos="0 0 0.265" material="buzzer_ready" contype="0" conaffinity="0"/>
      <body name="blue_buzzer_cap" pos="0 0 {bz:.3f}">
        <joint name="blue_buzzer_slide" type="slide" axis="0 0 -1" range="0.0 0.052" stiffness="95" damping="8.5" ref="0.0"/>
        <inertial pos="0 0 0" mass="0.18" diaginertia="0.0005 0.0005 0.0005"/>
        <geom name="buzzer_cap_c" type="cylinder" size="0.088 0.026" pos="0 0 0" group="3" friction="1.2 0.01 0.001"/>
        <geom name="buzzer_cap_v" type="cylinder" size="0.088 0.024" pos="0 0 0" material="buzzer_dome_mat" contype="0" conaffinity="0"/>
        <geom name="buzzer_cap_top" type="sphere" size="0.072" pos="0 0 0.010" material="buzzer_dome_mat" contype="0" conaffinity="0"/>
        <site name="blue_buzzer_site" pos="0 0 0.032" size="0.010" rgba="1 1 0 0"/>
      </body>
    </body>"""
    )

    return "\n    ".join(parts)


def _build_rival_xml() -> str:
    """Autonomous physical Rival Red Raider wheeled robot with telescoping lift & twin padded hugging arms."""
    return """
    <body name="rival_base" pos="2.1 0 0">
      <joint name="rival_x" type="slide" axis="1 0 0" damping="16"/>
      <joint name="rival_y" type="slide" axis="0 1 0" damping="16"/>
      <joint name="rival_yaw" type="hinge" axis="0 0 1" damping="5.5"/>
      <inertial pos="0 0 0.16" mass="32.0" diaginertia="1.2 1.2 1.8"/>
      <!-- Real collision chassis (clears floor cleanly, collides physically with Blue robot for bump-drop!) -->
      <geom name="rival_chassis_c" type="box" size="0.21 0.21 0.135" pos="0 0 0.185" group="3" friction="0.5 0.01 0.001"/>
      <!-- Crimson/magenta Fall Guys game-show Rival Raider visual body -->
      <geom name="rival_hull_v" type="box" size="0.21 0.21 0.115" pos="0 0 0.185" material="rival_crimson" contype="0" conaffinity="0"/>
      <geom name="rival_dome_v" type="ellipsoid" size="0.185 0.175 0.135" pos="-0.02 0 0.34" material="rival_crimson" contype="0" conaffinity="0"/>
      <geom name="rival_visor_v" type="ellipsoid" size="0.06 0.115 0.075" pos="0.145 0 0.355" material="gloss_white" contype="0" conaffinity="0"/>
      <geom name="rival_eye_l" type="capsule" fromto="0.195 0.044 0.345 0.195 0.044 0.382" size="0.014" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="rival_eye_r" type="capsule" fromto="0.195 -0.044 0.345 0.195 -0.044 0.382" size="0.014" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="rival_crest_v" type="box" size="0.16 0.032 0.042" pos="-0.02 0 0.475" material="sunny_yellow" contype="0" conaffinity="0"/>
      <geom name="rival_stripe_l" type="box" size="0.19 0.014 0.032" pos="0 0.216 0.20" material="sunny_yellow" contype="0" conaffinity="0"/>
      <geom name="rival_stripe_r" type="box" size="0.19 0.014 0.032" pos="0 -0.216 0.20" material="sunny_yellow" contype="0" conaffinity="0"/>
      <geom name="rival_wheel_fl" type="cylinder" size="0.066 0.025" pos=" 0.14  0.22 0.066" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="rival_wheel_fr" type="cylinder" size="0.066 0.025" pos=" 0.14 -0.22 0.066" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="rival_wheel_bl" type="cylinder" size="0.066 0.025" pos="-0.14  0.22 0.066" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="rival_wheel_br" type="cylinder" size="0.066 0.025" pos="-0.14 -0.22 0.066" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>

      <!-- Pure-physics telescoping reach + vertical lift + twin padded hugging arms -->
      <body name="rival_reach_body" pos="0.24 0 0.082">
        <joint name="rival_reach" type="slide" axis="1 0 0" range="0.0 0.44" damping="12"/>
        <inertial pos="0 0 0" mass="1.8" diaginertia="0.02 0.02 0.02"/>
        <geom name="rival_boom_v" type="box" size="0.16 0.055 0.022" pos="-0.10 0 0.06" material="steel_silver" contype="0" conaffinity="0"/>

        <body name="rival_lift_body" pos="0 0 0">
          <joint name="rival_lift" type="slide" axis="0 0 1" range="0.0 0.30" damping="14"/>
          <inertial pos="0.04 0 0" mass="1.4" diaginertia="0.015 0.015 0.015"/>
          <!-- Rear cradle backstop pad (physical form-closure behind egg belly, 6 mm clearance) -->
          <geom name="rival_backstop_c" type="box" size="0.012 0.085 0.044" pos="0.046 0 0.0" group="3" friction="1.8 0.01 0.001" condim="4"/>
          <geom name="rival_backstop_v" type="box" size="0.014 0.145 0.046" pos="0.044 0 0.0" material="rival_dark" contype="0" conaffinity="0"/>

          <!-- Left hugging arm (+Y) with high-friction pad + front retaining hook 10 mm clear ahead of egg belly -->
          <body name="rival_arm_l" pos="0.14 0 0">
            <joint name="rival_claw_l" type="slide" axis="0 1 0" range="0.068 0.158" damping="8"/>
            <inertial pos="0 0.02 0" mass="0.6" diaginertia="0.004 0.004 0.004"/>
            <geom name="rival_pad_l_c" type="box" size="0.076 0.014 0.044" pos="0.0 0.014 0.0" group="3" friction="2.6 0.01 0.001" condim="4" solref="0.004 1"/>
            <geom name="rival_hook_l_c" type="box" size="0.012 0.028 0.042" pos="0.098 -0.016 0.0" group="3" friction="2.0 0.01 0.001" condim="4"/>
            <geom name="rival_pad_l_v" type="box" size="0.080 0.018 0.046" pos="0.0 0.016 0.0" material="rival_crimson" contype="0" conaffinity="0"/>
            <geom name="rival_hook_l_v" type="box" size="0.014 0.030 0.044" pos="0.099 -0.016 0.0" material="sunny_yellow" contype="0" conaffinity="0"/>
          </body>

          <!-- Right hugging arm (-Y) with high-friction pad + front retaining hook 10 mm clear ahead of egg belly -->
          <body name="rival_arm_r" pos="0.14 0 0">
            <joint name="rival_claw_r" type="slide" axis="0 -1 0" range="0.068 0.158" damping="8"/>
            <inertial pos="0 -0.02 0" mass="0.6" diaginertia="0.004 0.004 0.004"/>
            <geom name="rival_pad_r_c" type="box" size="0.076 0.014 0.044" pos="0.0 -0.014 0.0" group="3" friction="2.6 0.01 0.001" condim="4" solref="0.004 1"/>
            <geom name="rival_hook_r_c" type="box" size="0.012 0.028 0.042" pos="0.098 0.016 0.0" group="3" friction="2.0 0.01 0.001" condim="4"/>
            <geom name="rival_pad_r_v" type="box" size="0.080 0.018 0.046" pos="0.0 -0.016 0.0" material="rival_crimson" contype="0" conaffinity="0"/>
            <geom name="rival_hook_r_v" type="box" size="0.014 0.030 0.044" pos="0.099 0.016 0.0" material="sunny_yellow" contype="0" conaffinity="0"/>
          </body>
        </body>
      </body>
    </body>"""


def build_model(layout: dict) -> mujoco.MjModel:
    """Compile the complete Fall Guys Egg Scramble MuJoCo MjModel for `layout`."""
    panda = _load_panda_sections()
    assets = _load_assets()

    # Broadcast game-show camera: panoramic view of Blue Nest (left), Central Pit (middle), Red Nest (right)
    main_cam_pos = (0.0, -7.85, 6.25)
    main_cam_tgt = (0.0, 0.15, 0.35)
    main_xyaxes = _camera_xyaxes(main_cam_pos, main_cam_tgt)

    sun_az = math.radians(layout.get("lighting", {}).get("sun_azimuth_deg", 12.0))
    sun_dir = f"{math.sin(sun_az)*0.36:.3f} {math.cos(sun_az)*0.34:.3f} -0.87"

    blue_nest_xml = _build_nest_xml("blue")
    red_nest_xml = _build_nest_xml("red")
    arena_walls_xml = _build_arena_walls_xml(layout)
    eggs_xml = "\n".join(_build_egg_xml(e) for e in layout["eggs"])
    rival_xml = _build_rival_xml()

    xml = f"""<mujoco model="fall_guys_egg_scramble">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="0.002" integrator="implicitfast" cone="elliptic" impratio="10"/>

  <statistic extent="7.5" center="0 0 0.7"/>

  <visual>
    <global offwidth="1280" offheight="720" azimuth="90" elevation="-36"/>
    <quality shadowsize="4096"/>
    <headlight ambient="0.09 0.09 0.11" diffuse="0.10 0.10 0.10" specular="0.03 0.03 0.03"/>
    <map fogstart="26" fogend="52" znear="0.03" zfar="55" shadowclip="1.2" shadowscale="0.72"/>
    <rgba haze="0.56 0.68 0.88 1"/>
  </visual>

  <default>
    {panda["default"]}
  </default>

  <asset>
    {panda["asset"]}
    <!-- Vibrant sunny pastel Fall Guys game-show skybox gradient -->
    <texture name="skybox" type="skybox" builtin="gradient" rgb1="0.26 0.56 0.88" rgb2="0.78 0.60 0.84" width="256" height="256"/>

    <!-- Seamless procedural stadium textures (flat basenames) -->
    <texture name="tex_arena_floor" type="2d" file="arena_floor.png"/>
    <texture name="tex_wall_pink" type="2d" file="wall_pink_stripe.png"/>
    <texture name="tex_wall_blue" type="2d" file="wall_blue_stripe.png"/>
    <texture name="tex_wall_red" type="2d" file="wall_red_stripe.png"/>

    <material name="arena_floor_mat" texture="tex_arena_floor" texrepeat="1 1" texuniform="false" specular="0.06" shininess="0.12" reflectance="0.0"/>
    <material name="outer_deck_mat" rgba="0.34 0.30 0.52 1" specular="0.04" shininess="0.08"/>
    <material name="wall_pink_mat" texture="tex_wall_pink" texrepeat="4 1" texuniform="false" specular="0.14" shininess="0.25"/>
    <material name="nest_blue_wall" texture="tex_wall_blue" texrepeat="2 1" texuniform="false" specular="0.18" shininess="0.30"/>
    <material name="nest_red_wall" texture="tex_wall_red" texrepeat="2 1" texuniform="false" specular="0.18" shininess="0.30"/>
    <material name="nest_blue_step" rgba="0.16 0.50 0.92 1" specular="0.22" shininess="0.35"/>
    <material name="nest_red_step" rgba="0.90 0.22 0.34 1" specular="0.22" shininess="0.35"/>
    <material name="nest_blue_rim" rgba="0.10 0.42 0.88 1" specular="0.26" shininess="0.42"/>
    <material name="nest_red_rim" rgba="0.86 0.16 0.28 1" specular="0.26" shininess="0.42"/>

    <!-- Glossy game-show accents -->
    <material name="gloss_white" rgba="0.97 0.97 0.99 1" specular="0.24" shininess="0.40"/>
    <material name="sunny_yellow" rgba="1.00 0.82 0.18 1" specular="0.28" shininess="0.45"/>
    <material name="mint_accent" rgba="0.26 0.86 0.74 1" specular="0.24" shininess="0.38"/>
    <material name="pylon_pink" rgba="0.98 0.38 0.66 1" specular="0.24" shininess="0.38"/>
    <material name="steel_silver" rgba="0.72 0.76 0.82 1" specular="0.45" shininess="0.55"/>
    <material name="rubber_wheel" rgba="0.10 0.11 0.13 1" specular="0.06" shininess="0.10"/>

    <!-- Egg materials: pearlescent glossy White Eggs & gleaming metallic Golden Eggs -->
    <material name="egg_white_shell" rgba="0.98 0.97 0.94 1" specular="0.55" shininess="0.72" reflectance="0.04"/>
    <material name="egg_white_crown" rgba="0.92 0.93 0.96 1" specular="0.36" shininess="0.52"/>
    <material name="egg_gold_shell" rgba="1.00 0.78 0.10 1" specular="0.95" shininess="0.92" reflectance="0.22"/>
    <material name="egg_gold_trim" rgba="0.96 0.62 0.04 1" specular="0.88" shininess="0.85"/>
    <material name="egg_gold_crown" rgba="1.00 0.84 0.22 1" specular="0.90" shininess="0.88"/>
    <material name="egg_band_cyan" rgba="0.18 0.78 0.94 1" specular="0.32" shininess="0.48"/>
    <material name="egg_band_pink" rgba="0.98 0.44 0.72 1" specular="0.32" shininess="0.48"/>
    <material name="egg_band_mint" rgba="0.24 0.84 0.64 1" specular="0.32" shininess="0.48"/>
    <material name="egg_band_lavender" rgba="0.68 0.50 0.96 1" specular="0.32" shininess="0.48"/>
    <material name="egg_band_coral" rgba="0.98 0.52 0.36 1" specular="0.32" shininess="0.48"/>
    <material name="egg_band_sky" rgba="0.34 0.64 0.98 1" specular="0.32" shininess="0.48"/>
    <material name="egg_band_lemon" rgba="0.96 0.86 0.28 1" specular="0.32" shininess="0.48"/>

    <!-- Blue robot & Rival Red Raider materials -->
    <material name="blue_chassis_mat" rgba="0.12 0.46 0.92 1" specular="0.36" shininess="0.48"/>
    <material name="blue_accent_mat" rgba="0.36 0.78 1.00 1" specular="0.32" shininess="0.45"/>
    <material name="rival_crimson" rgba="0.90 0.14 0.30 1" specular="0.42" shininess="0.56"/>
    <material name="rival_dark" rgba="0.28 0.14 0.18 1" specular="0.20" shininess="0.30"/>

    <!-- Dynamic scoreboard LED & buzzer materials -->
    <material name="led_off" rgba="0.22 0.24 0.30 1" specular="0.12" shininess="0.20"/>
    <material name="led_blue_on" rgba="0.24 0.74 1.00 1" emission="0.92"/>
    <material name="led_red_on" rgba="1.00 0.24 0.36 1" emission="0.92"/>
    <material name="led_gold_on" rgba="1.00 0.84 0.16 1" emission="0.98"/>
    <material name="buzzer_dome_mat" rgba="1.00 0.76 0.12 1" specular="0.46" shininess="0.62"/>
    <material name="buzzer_ready" rgba="1.00 0.82 0.18 1" emission="0.65"/>
    <material name="buzzer_locked" rgba="0.16 0.96 0.44 1" emission="0.95"/>
  </asset>

  <worldbody>
    <!-- Bright cheerful Fall Guys broadcast studio lighting (balanced exposure, rich shadows) -->
    <light name="studio_key" directional="true" pos="-2.0 -5.5 10.5" dir="{sun_dir}" diffuse="0.46 0.44 0.42" specular="0.24 0.22 0.20" castshadow="true"/>
    <light name="studio_fill_l" directional="false" pos="-4.2 -2.0 5.5" dir="0.35 0.20 -0.90" cutoff="125" exponent="0.8" diffuse="0.15 0.17 0.22" specular="0.06 0.06 0.08" attenuation="0.01 0.008 0.002" castshadow="false"/>
    <light name="studio_fill_r" directional="false" pos="4.2 -2.0 5.5" dir="-0.35 0.20 -0.90" cutoff="125" exponent="0.8" diffuse="0.19 0.15 0.17" specular="0.06 0.06 0.06" attenuation="0.01 0.008 0.002" castshadow="false"/>

    <!-- Panoramic broadcast game-show main camera -->
    <camera name="main_cam" pos="{main_cam_pos[0]:.3f} {main_cam_pos[1]:.3f} {main_cam_pos[2]:.3f}" xyaxes="{main_xyaxes}" fovy="46"/>

    <!-- Outer stadium apron 0.10 m below arena floor (zero Z-fighting) -->
    <geom name="outer_apron" type="plane" size="25 25 0.1" pos="0 0 -0.10" material="outer_deck_mat" contype="0" conaffinity="0"/>
    <!-- Single seamless UV-mapped arena floor deck (top surface strictly at z = 0.0) -->
    <geom name="floor" type="box" size="{ARENA_HALF_X:.3f} {ARENA_HALF_Y:.3f} 0.05" pos="0 0 -0.05" material="arena_floor_mat" friction="0.90 0.01 0.001"/>

    {blue_nest_xml}
    {red_nest_xml}
    {arena_walls_xml}
    {eggs_xml}
    {rival_xml}

    <!-- Blue Team: Real Franka Emika Panda mounted on a bright Blue/White wheeled mobile rover base -->
    <body name="robot_base" pos="-2.1 0 0">
      <joint name="base_x" type="slide" axis="1 0 0" damping="14"/>
      <joint name="base_y" type="slide" axis="0 1 0" damping="14"/>
      <joint name="base_yaw" type="hinge" axis="0 0 1" damping="4.5"/>
      <inertial pos="0 0 0.12" mass="34.0" diaginertia="1.3 1.3 1.9"/>
      <geom name="base_chassis_c" type="box" size="0.24 0.24 0.105" pos="0 0 0.135" group="3" friction="0.5 0.01 0.001"/>
      <geom name="base_deck_v" type="box" size="0.24 0.24 0.085" pos="0 0 0.155" material="blue_chassis_mat" contype="0" conaffinity="0"/>
      <geom name="base_top_plate" type="box" size="0.22 0.22 0.012" pos="0 0 0.242" material="gloss_white" contype="0" conaffinity="0"/>
      <geom name="base_bumper_f" type="box" size="0.024 0.23 0.044" pos="0.246 0 0.115" material="sunny_yellow" contype="0" conaffinity="0"/>
      <geom name="base_bumper_b" type="box" size="0.024 0.23 0.044" pos="-0.246 0 0.115" material="blue_accent_mat" contype="0" conaffinity="0"/>
      <geom name="base_trim_l" type="box" size="0.22 0.015 0.032" pos="0 0.245 0.175" material="blue_accent_mat" contype="0" conaffinity="0"/>
      <geom name="base_trim_r" type="box" size="0.22 0.015 0.032" pos="0 -0.245 0.175" material="blue_accent_mat" contype="0" conaffinity="0"/>
      <geom name="base_pedestal" type="cylinder" size="0.115 0.020" pos="0 0 0.245" material="steel_silver" contype="0" conaffinity="0"/>
      <geom name="base_pack" type="box" size="0.068 0.14 0.052" pos="-0.158 0 0.275" material="blue_chassis_mat" contype="0" conaffinity="0"/>
      <geom name="wheel_fl" type="cylinder" size="0.066 0.025" pos=" 0.16  0.22 0.066" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="wheel_fr" type="cylinder" size="0.066 0.025" pos=" 0.16 -0.22 0.066" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="wheel_bl" type="cylinder" size="0.066 0.025" pos="-0.16  0.22 0.066" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="wheel_br" type="cylinder" size="0.066 0.025" pos="-0.16 -0.22 0.066" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      {panda["link0"]}
    </body>
  </worldbody>

  <tendon>
    {panda["tendon"]}
  </tendon>

  <equality>
    {panda["equality"]}
  </equality>

  <actuator>
    <velocity name="act_base_x" joint="base_x" kv="190" forcerange="-220 220"/>
    <velocity name="act_base_y" joint="base_y" kv="190" forcerange="-220 220"/>
    <velocity name="act_base_yaw" joint="base_yaw" kv="48" forcerange="-85 85"/>
    {panda["actuator"]}
    <!-- Rival Red Raider actuators -->
    <velocity name="act_rival_x" joint="rival_x" kv="190" forcerange="-220 220"/>
    <velocity name="act_rival_y" joint="rival_y" kv="190" forcerange="-220 220"/>
    <velocity name="act_rival_yaw" joint="rival_yaw" kv="48" forcerange="-85 85"/>
    <position name="act_rival_reach" joint="rival_reach" kp="720" kv="55" forcerange="-150 150"/>
    <position name="act_rival_lift" joint="rival_lift" kp="950" kv="72" forcerange="-190 190"/>
    <position name="act_rival_claw_l" joint="rival_claw_l" kp="680" kv="42" forcerange="-95 95"/>
    <position name="act_rival_claw_r" joint="rival_claw_r" kp="680" kv="42" forcerange="-95 95"/>
  </actuator>

  <contact>
    {panda["contact"]}
    <exclude body1="robot_base" body2="link0"/>
    <exclude body1="rival_base" body2="rival_reach_body"/>
    <exclude body1="rival_base" body2="rival_lift_body"/>
    <exclude body1="rival_reach_body" body2="rival_lift_body"/>
    <exclude body1="rival_lift_body" body2="rival_arm_l"/>
    <exclude body1="rival_lift_body" body2="rival_arm_r"/>
    <exclude body1="rival_arm_l" body2="rival_arm_r"/>
  </contact>
</mujoco>"""

    return mujoco.MjModel.from_xml_string(xml, assets)
