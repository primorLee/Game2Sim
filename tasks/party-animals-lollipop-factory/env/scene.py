"""Bright, original Candy Factory MuJoCo 4.2.0 MJCF scene builder for Party Animals.

Loads the real Franka Emika Panda from `env/panda/{panda.xml,panda_assets.zip}`
and generates crisp procedural candy-factory textures in memory with PIL,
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
    CHUTE_DEPTH,
    CHUTE_HALF_X,
    CHUTE_HALF_Y,
    LEVER_BASE_Z,
    LEVER_LEN,
    RIVAL_TURF_Y_HALF,
)

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent
PANDA_DIR = TASK_DIR / "env" / "panda"

_PANDA_ASSETS: dict[str, bytes] | None = None
_PANDA_SECTIONS: dict[str, str] | None = None
_STATIC_TEXTURES: dict[str, bytes] | None = None


def _load_panda_assets() -> dict[str, bytes]:
    global _PANDA_ASSETS
    if _PANDA_ASSETS is not None:
        return _PANDA_ASSETS
    assets: dict[str, bytes] = {}
    with zipfile.ZipFile(PANDA_DIR / "panda_assets.zip", "r") as zf:
        for info in zf.infolist():
            if not info.is_dir():
                base = pathlib.Path(info.filename).name
                assets[base] = zf.read(info.filename)
    _PANDA_ASSETS = assets
    return assets


def _make_swirl_lollipop_png() -> bytes:
    """512x512 pink-and-cream spiral candy swirl texture for the Giant Lollipop."""
    S = 512
    im = Image.new("RGB", (S, S), (252, 242, 236))
    px = im.load()
    cx = cy = 0.5 * S
    for y in range(S):
        dy = (y - cy) / (0.5 * S)
        for x in range(S):
            dx = (x - cx) / (0.5 * S)
            r = math.hypot(dx, dy)
            ang = math.atan2(dy, dx)
            phase = (3.0 * ang / math.pi + 7.5 * r) % 2.0
            if r > 0.92:
                px[x, y] = (232, 56, 118)
            elif phase < 0.95:
                px[x, y] = (242, 68, 134)
            elif phase < 1.12:
                px[x, y] = (255, 178, 206)
            else:
                px[x, y] = (252, 246, 242)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_diagonal_stripe_png(
    c1: tuple[int, int, int], c2: tuple[int, int, int], stripe_w: int = 44
) -> bytes:
    S = 512
    im = Image.new("RGB", (S, S), c1)
    draw = ImageDraw.Draw(im)
    for x in range(-S, 2 * S, stripe_w * 2):
        draw.polygon([(x, 0), (x + stripe_w, 0), (x + stripe_w - S, S), (x - S, S)], fill=c2)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_hatch_leaf_png() -> bytes:
    """512x512 brushed industrial steel trapdoor leaf with crisp caution border stripes."""
    S = 512
    im = Image.new("RGB", (S, S), (126, 146, 168))
    draw = ImageDraw.Draw(im)
    # Brushed steel panel grid + bolts
    for y in range(0, S, 8):
        tone = 122 + (y // 8 % 3) * 4
        draw.line([(0, y), (S, y)], fill=(tone, tone + 16, tone + 34), width=2)
    # Caution border strip around outer frame
    b = 46
    draw.rectangle([0, 0, S, b], fill=(238, 188, 36))
    draw.rectangle([0, S - b, S, S], fill=(238, 188, 36))
    draw.rectangle([0, 0, b, S], fill=(238, 188, 36))
    draw.rectangle([S - b, 0, S, S], fill=(238, 188, 36))
    for x in range(-S, 2 * S, 64):
        draw.polygon([(x, 0), (x + 28, 0), (x + 28 - b, b), (x - b, b)], fill=(38, 46, 58))
        draw.polygon([(x, S - b), (x + 28, S - b), (x + 28 - b, S), (x - b, S)], fill=(38, 46, 58))
    # Inner steel recess plate + corner rivets
    draw.rectangle([b, b, S - b, S - b], fill=(116, 138, 164), outline=(56, 74, 98), width=8)
    for rx in (b + 28, S - b - 28):
        for ry in (b + 28, S - b - 28):
            draw.ellipse([rx - 12, ry - 12, rx + 12, ry + 12], fill=(176, 194, 214), outline=(52, 66, 84), width=3)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_factory_wall_png() -> bytes:
    """512x512 cheerful candy-factory interior wall paneling (balanced mid-tone, zero highlight clip)."""
    S = 512
    im = Image.new("RGB", (S, S), (208, 194, 176))
    draw = ImageDraw.Draw(im)
    # Lower wainscoting in rich teal-mint with crisp tile joints
    draw.rectangle([0, int(S * 0.56), S, S], fill=(112, 168, 162))
    draw.rectangle([0, int(S * 0.51), S, int(S * 0.57)], fill=(214, 86, 112))
    draw.rectangle([0, int(S * 0.57), S, int(S * 0.60)], fill=(228, 192, 108))
    for x in range(0, S, 64):
        draw.line([(x, int(S * 0.60)), (x, S)], fill=(88, 142, 138), width=3)
        draw.line([(x, 0), (x, int(S * 0.51))], fill=(188, 174, 156), width=3)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_conveyor_deck_png() -> bytes:
    """512x512 industrial conveyor belt slats with mint edge rails."""
    S = 512
    im = Image.new("RGB", (S, S), (78, 86, 98))
    draw = ImageDraw.Draw(im)
    for x in range(0, S, 32):
        draw.rectangle([x, 28, x + 22, S - 28], fill=(96, 106, 120), outline=(58, 66, 78), width=2)
    draw.rectangle([0, 0, S, 26], fill=(238, 176, 48))
    draw.rectangle([0, S - 26, S, S], fill=(238, 176, 48))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _get_static_textures() -> dict[str, bytes]:
    global _STATIC_TEXTURES
    if _STATIC_TEXTURES is not None:
        return _STATIC_TEXTURES
    _STATIC_TEXTURES = {
        "tex_lollipop_swirl.png": _make_swirl_lollipop_png(),
        "tex_candy_pink.png": _make_diagonal_stripe_png((238, 72, 134), (252, 228, 238), 42),
        "tex_candy_gold.png": _make_diagonal_stripe_png((244, 182, 34), (255, 244, 194), 42),
        "tex_candy_mint.png": _make_diagonal_stripe_png((46, 188, 138), (220, 250, 236), 42),
        "tex_candy_cyan.png": _make_diagonal_stripe_png((46, 152, 224), (218, 242, 255), 42),
        "tex_divider_stripe.png": _make_diagonal_stripe_png((228, 92, 114), (250, 240, 232), 54),
        "tex_hatch_leaf.png": _make_hatch_leaf_png(),
        "tex_factory_wall.png": _make_factory_wall_png(),
        "tex_conveyor.png": _make_conveyor_deck_png(),
        "tex_crate_wood.png": _make_diagonal_stripe_png((212, 156, 98), (190, 134, 78), 64),
    }
    return _STATIC_TEXTURES


def _make_floor_slices(layout: dict) -> dict[str, bytes]:
    """Render one master 2048x1664 candy-factory floor and slice pixel-exact around the trapdoor pit.

    Zero coplanar floor decals -> zero Z-fighting, and a genuine physical recessed pit!
    """
    W, H = 2048, 1664
    im = Image.new("RGB", (W, H), (228, 222, 210))
    draw = ImageDraw.Draw(im)

    def wx_to_px(x: float) -> int:
        return int(round((x + ARENA_HALF_X) / (2.0 * ARENA_HALF_X) * W))

    def wy_to_py(y: float) -> int:
        return int(round((ARENA_HALF_Y - y) / (2.0 * ARENA_HALF_Y) * H))

    # 1. Warm butterscotch/terrazzo candy-factory floor tiles (mid-tone so white Panda pops!)
    cols, rows = 22, 18
    tw, th = W / cols, H / rows
    for r in range(rows):
        for c in range(cols):
            x0, y0 = int(round(c * tw)), int(round(r * th))
            x1, y1 = int(round((c + 1) * tw)), int(round((r + 1) * th))
            col = (186, 174, 158) if (r + c) % 2 == 0 else (168, 156, 140)
            draw.rectangle([x0, y0, x1, y1], fill=col, outline=(146, 134, 120), width=1)

    side = int(layout["bypass_side"])
    dv = layout["divider"]
    dx, _ = dv["pos"]
    dhx, _ = dv["half"]

    # 2. Red-striped Rival Brawler Central Patrol Turf hazard floor zone
    if side > 0:
        rx0, rx1 = wx_to_px(-ARENA_HALF_X + 0.14), wx_to_px(dx - dhx - 0.04)
        bx0, bx1 = wx_to_px(dx + dhx + 0.06), wx_to_px(ARENA_HALF_X - 0.14)
    else:
        rx0, rx1 = wx_to_px(dx + dhx + 0.04), wx_to_px(ARENA_HALF_X - 0.14)
        bx0, bx1 = wx_to_px(-ARENA_HALF_X + 0.14), wx_to_px(dx - dhx - 0.06)

    ty0, ty1 = wy_to_py(RIVAL_TURF_Y_HALF), wy_to_py(-RIVAL_TURF_Y_HALF)
    draw.rectangle([rx0, ty0, rx1, ty1], fill=(208, 136, 132))
    # Crisp red diagonal hazard stripes inside Rival Turf
    for sx in range(rx0 - (ty1 - ty0), rx1 + (ty1 - ty0), 86):
        pts = [(sx, ty0), (sx + 34, ty0), (sx + 34 - (ty1 - ty0), ty1), (sx - (ty1 - ty0), ty1)]
        draw.polygon(pts, fill=(186, 98, 96))
    # Re-tile outside turf box so diagonal overhangs stay strictly inside the hazard box
    for r in range(rows):
        for c in range(cols):
            x0, y0 = int(round(c * tw)), int(round(r * th))
            x1, y1 = int(round((c + 1) * tw)), int(round((r + 1) * th))
            if y1 <= ty0 or y0 >= ty1 or x1 <= rx0 or x0 >= rx1:
                col = (186, 174, 158) if (r + c) % 2 == 0 else (168, 156, 140)
                draw.rectangle([x0, y0, x1, y1], fill=col, outline=(146, 134, 120), width=1)
    # Crisp clean red caution perimeter around Rival Central Patrol Turf
    draw.rectangle([rx0, ty0, rx1, ty1], outline=(182, 34, 38), width=14)
    draw.rectangle([rx0 + 16, ty0 + 16, rx1 - 16, ty1 - 16], outline=(238, 204, 88), width=6)

    # 3. Cool Mint-Teal Safe Side Bypass Aisle with bold directional lane chevrons
    draw.rectangle([bx0, ty0 - 40, bx1, ty1 + 40], fill=(134, 190, 178), outline=(34, 136, 118), width=12)
    bmid = (bx0 + bx1) // 2
    for cy_w in (-0.82, 0.0, 0.82):
        py = wy_to_py(cy_w)
        draw.polygon(
            [(bmid, py - 42), (bmid - 48, py + 10), (bmid - 22, py + 10), (bmid, py - 14), (bmid + 22, py + 10), (bmid + 48, py + 10)],
            fill=(34, 136, 118),
        )

    # 4. North Candy Supply Loading Apron
    sx, sy = layout["supply_rack"]["pos"]
    nx0, nx1 = wx_to_px(sx - 1.56), wx_to_px(sx + 1.56)
    ny0, ny1 = wy_to_py(sy + 0.56), wy_to_py(sy - 0.56)
    draw.rectangle([nx0, ny0, nx1, ny1], fill=(214, 178, 124), outline=(184, 114, 32), width=10)

    # 5. South Blue Team Apron & Trapdoor Chute Safety Border
    cx, cy = layout["chute"]["pos"]
    ax0, ax1 = wx_to_px(cx - 1.66), wx_to_px(cx + 1.66)
    ay0, ay1 = wy_to_py(cy + 0.96), wy_to_py(-ARENA_HALF_Y + 0.12)
    draw.rectangle([ax0, ay0, ax1, ay1], fill=(132, 174, 214), outline=(32, 94, 174), width=10)

    # Lever console floor pad
    lx, ly = layout["lever"]["pos"]
    lpx, lpy = wx_to_px(lx), wy_to_py(ly)
    draw.ellipse([lpx - 54, lpy - 54, lpx + 54, lpy + 54], fill=(244, 206, 92), outline=(42, 114, 198), width=8)

    # Outer factory trim stripe
    draw.rectangle([14, 14, W - 14, H - 14], outline=(228, 102, 128), width=12)

    # Slice the master floor image into 4 pixel-exact rectangles framing the recessed trapdoor pit
    pit_x0 = cx - CHUTE_HALF_X
    pit_x1 = cx + CHUTE_HALF_X
    pit_y0 = cy - CHUTE_HALF_Y
    pit_y1 = cy + CHUTE_HALF_Y

    slices = {
        "floor_n.png": (-ARENA_HALF_X, pit_y1, ARENA_HALF_X, ARENA_HALF_Y),
        "floor_s.png": (-ARENA_HALF_X, -ARENA_HALF_Y, ARENA_HALF_X, pit_y0),
        "floor_w.png": (-ARENA_HALF_X, pit_y0, pit_x0, pit_y1),
        "floor_e.png": (pit_x1, pit_y0, ARENA_HALF_X, pit_y1),
    }
    out: dict[str, bytes] = {}
    for fname, (xmin, ymin, xmax, ymax) in slices.items():
        px0 = max(0, min(W - 2, wx_to_px(xmin)))
        px1 = max(px0 + 2, min(W, wx_to_px(xmax)))
        py0 = max(0, min(H - 2, wy_to_py(ymax)))
        py1 = max(py0 + 2, min(H, wy_to_py(ymin)))
        crop = im.crop((px0, py0, px1, py1))
        buf = io.BytesIO()
        crop.save(buf, format="PNG")
        out[fname] = buf.getvalue()
    return out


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
                geom.set("friction", "2.0 0.01 0.001")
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
                    "pos": "0.0 -0.095 -0.020",
                    "xyaxes": "-1 0 0 0 0.8895 -0.4568",
                    "fovy": "72",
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


def _build_candy_xml(candy: dict) -> str:
    """Giant Swirled Lollipop (+3 pts) or Wrapped Candy (+1 pt) with parallel friction grasp handle."""
    name = candy["name"]
    kind = candy["kind"]
    mass = float(candy["mass"])
    px, py, pz = candy["pos"]
    yaw = float(candy["yaw"])
    cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)

    if kind == "lollipop":
        # Iconic oversized swirled pink-and-white Giant Lollipop upright on a wide stable gold candy base
        return f"""
    <body name="{name}" pos="{px:.3f} {py:.3f} {pz:.3f}" quat="{cq:.6f} 0 0 {sq:.6f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 0.145" mass="{mass:.2f}" diaginertia="0.0110 0.0090 0.0085"/>
      <!-- Convex collision primitives (group 3 hidden from renderer) -->
      <geom name="{name}_foot_c" type="box" size="0.105 0.090 0.016" pos="0 0 0.016" group="3" friction="0.95 0.01 0.001"/>
      <geom name="{name}_core_c" type="box" size="0.110 0.036 0.132" pos="0 0 0.164" group="3" friction="0.85 0.01 0.001"/>
      <geom name="{name}_post_l_c" type="box" size="0.015 0.014 0.034" pos="-0.068 0 0.330" group="3"/>
      <geom name="{name}_post_r_c" type="box" size="0.015 0.014 0.034" pos=" 0.068 0 0.330" group="3"/>
      <geom name="{name}_handle_c" type="box" size="0.066 0.017 0.022" pos="0 0 0.372" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>
      <!-- Visual Giant Swirled Lollipop assembly -->
      <geom name="{name}_v_base" type="cylinder" size="0.108 0.016" pos="0 0 0.016" material="gold_trim" contype="0" conaffinity="0"/>
      <geom name="{name}_v_stick" type="cylinder" size="0.018 0.055" pos="0 0 0.065" material="cream_white" contype="0" conaffinity="0"/>
      <geom name="{name}_v_bow_l" type="box" size="0.036 0.016 0.018" pos="-0.034 0 0.092" euler="0 0.25 0" material="gold_trim" contype="0" conaffinity="0"/>
      <geom name="{name}_v_bow_r" type="box" size="0.036 0.016 0.018" pos=" 0.034 0 0.092" euler="0 -0.25 0" material="gold_trim" contype="0" conaffinity="0"/>
      <geom name="{name}_v_disc" type="cylinder" size="0.132 0.026" pos="0 0 0.215" euler="1.5708 0 0" material="lollipop_swirl" contype="0" conaffinity="0"/>
      <geom name="{name}_v_rim" type="cylinder" size="0.138 0.016" pos="0 0 0.215" euler="1.5708 0 0" material="berry_accent" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_l" type="box" size="0.014 0.014 0.034" pos="-0.068 0 0.330" material="cream_white" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_r" type="box" size="0.014 0.014 0.034" pos=" 0.068 0 0.330" material="cream_white" contype="0" conaffinity="0"/>
      <geom name="{name}_v_handle" type="box" size="0.080 0.017 0.019" pos="0 0 0.372" material="gold_trim" contype="0" conaffinity="0"/>
      <site name="{name}_handle" pos="0 0 0.372" size="0.008" rgba="1 0.85 0.1 0"/>
    </body>"""

    flavor_map = {
        "berry_pink": ("candy_pink", "berry_accent"),
        "lemon_gold": ("candy_gold", "gold_trim"),
        "mint_green": ("candy_mint", "mint_accent"),
        "blueberry_cyan": ("candy_cyan", "blue_team"),
    }
    body_mat, wrap_mat = flavor_map.get(candy.get("flavor", "berry_pink"), ("candy_pink", "berry_accent"))
    return f"""
    <body name="{name}" pos="{px:.3f} {py:.3f} {pz:.3f}" quat="{cq:.6f} 0 0 {sq:.6f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 0.130" mass="{mass:.2f}" diaginertia="0.0075 0.0065 0.0060"/>
      <!-- Convex collision primitives (group 3) -->
      <geom name="{name}_foot_c" type="box" size="0.078 0.072 0.014" pos="0 0 0.014" group="3" friction="0.95 0.01 0.001"/>
      <geom name="{name}_body_c" type="box" size="0.076 0.066 0.095" pos="0 0 0.123" group="3" friction="0.85 0.01 0.001"/>
      <geom name="{name}_post_l_c" type="box" size="0.014 0.014 0.048" pos="-0.056 0 0.270" group="3"/>
      <geom name="{name}_post_r_c" type="box" size="0.014 0.014 0.048" pos=" 0.056 0 0.270" group="3"/>
      <geom name="{name}_handle_c" type="box" size="0.056 0.017 0.022" pos="0 0 0.340" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>
      <!-- Visual colorful wrapped candy with twisted foil wrapper tails -->
      <geom name="{name}_v_foot" type="box" size="0.076 0.068 0.014" pos="0 0 0.014" material="cream_white" contype="0" conaffinity="0"/>
      <geom name="{name}_v_body" type="box" size="0.074 0.062 0.092" pos="0 0 0.122" material="{body_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_twist_l" type="box" size="0.028 0.048 0.062" pos="-0.098 0 0.122" euler="0 0.22 0" material="{wrap_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_twist_r" type="box" size="0.028 0.048 0.062" pos=" 0.098 0 0.122" euler="0 -0.22 0" material="{wrap_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_ribbon" type="box" size="0.022 0.066 0.096" pos="0 0 0.122" material="cream_white" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_l" type="box" size="0.013 0.013 0.048" pos="-0.056 0 0.270" material="cream_white" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_r" type="box" size="0.013 0.013 0.048" pos=" 0.056 0 0.270" material="cream_white" contype="0" conaffinity="0"/>
      <geom name="{name}_v_handle" type="box" size="0.070 0.017 0.019" pos="0 0 0.340" material="{wrap_mat}" contype="0" conaffinity="0"/>
      <site name="{name}_handle" pos="0 0 0.340" size="0.008" rgba="0.2 1 0.4 0"/>
    </body>"""


def _build_floor_and_chute_xml(layout: dict) -> str:
    """Four flush floor slabs framing the recessed trapdoor pit + double hinged trapdoor leaves + lever."""
    hx, hy = ARENA_HALF_X, ARENA_HALF_Y
    cx, cy = layout["chute"]["pos"]
    pit_x0, pit_x1 = cx - CHUTE_HALF_X, cx + CHUTE_HALF_X
    pit_y0, pit_y1 = cy - CHUTE_HALF_Y, cy + CHUTE_HALF_Y
    depth = CHUTE_DEPTH
    slab_hz = 0.05

    def slab(name: str, xmin: float, ymin: float, xmax: float, ymax: float, mat: str) -> str:
        mx, my = 0.5 * (xmin + xmax), 0.5 * (ymin + ymax)
        shx, shy = 0.5 * (xmax - xmin), 0.5 * (ymax - ymin)
        return (
            f'<geom name="{name}_c" type="box" size="{shx:.4f} {shy:.4f} {slab_hz:.3f}" '
            f'pos="{mx:.4f} {my:.4f} {-slab_hz:.3f}" group="3" friction="0.88 0.01 0.001"/>\n'
            f'    <geom name="{name}_v" type="box" size="{shx:.4f} {shy:.4f} {slab_hz:.3f}" '
            f'pos="{mx:.4f} {my:.4f} {-slab_hz:.3f}" material="{mat}" contype="0" conaffinity="0"/>'
        )

    parts = [
        # 4 flush factory floor slabs framing exact trapdoor pit opening
        slab("floor_n", -hx, pit_y1, hx, hy, "mat_floor_n"),
        slab("floor_s", -hx, -hy, hx, pit_y0, "mat_floor_s"),
        slab("floor_w", -hx, pit_y0, pit_x0, pit_y1, "mat_floor_w"),
        slab("floor_e", pit_x1, pit_y0, hx, pit_y1, "mat_floor_e"),
        # Recessed Blue Team Trapdoor Chute pit floor & 4 interior walls
        f'<geom name="chute_pit_floor_c" type="box" size="{CHUTE_HALF_X+0.04:.3f} {CHUTE_HALF_Y+0.04:.3f} 0.04" '
        f'pos="{cx:.3f} {cy:.3f} {-depth-0.04:.3f}" group="3" friction="0.95 0.01 0.001"/>',
        f'<geom name="chute_pit_floor_v" type="box" size="{CHUTE_HALF_X:.3f} {CHUTE_HALF_Y:.3f} 0.01" '
        f'pos="{cx:.3f} {cy:.3f} {-depth-0.01:.3f}" material="chute_pit_glow" contype="0" conaffinity="0"/>',
        f'<geom name="chute_wall_n" type="box" size="{CHUTE_HALF_X+0.03:.3f} 0.025 {depth*0.5:.3f}" '
        f'pos="{cx:.3f} {pit_y1+0.025:.3f} {-depth*0.5:.3f}" material="chute_pit_wall"/>',
        f'<geom name="chute_wall_s" type="box" size="{CHUTE_HALF_X+0.03:.3f} 0.025 {depth*0.5:.3f}" '
        f'pos="{cx:.3f} {pit_y0-0.025:.3f} {-depth*0.5:.3f}" material="chute_pit_wall"/>',
        f'<geom name="chute_wall_w" type="box" size="0.025 {CHUTE_HALF_Y+0.03:.3f} {depth*0.5:.3f}" '
        f'pos="{pit_x0-0.025:.3f} {cy:.3f} {-depth*0.5:.3f}" material="chute_pit_wall"/>',
        f'<geom name="chute_wall_e" type="box" size="0.025 {CHUTE_HALF_Y+0.03:.3f} {depth*0.5:.3f}" '
        f'pos="{pit_x1+0.025:.3f} {cy:.3f} {-depth*0.5:.3f}" material="chute_pit_wall"/>',
        # Decorative blue-steel rim collar around the pit opening (flush outside opening)
        f'<geom name="chute_rim_n" type="box" size="{CHUTE_HALF_X+0.06:.3f} 0.026 0.008" pos="{cx:.3f} {pit_y1+0.026:.3f} 0.008" material="blue_team" contype="0" conaffinity="0"/>',
        f'<geom name="chute_rim_s" type="box" size="{CHUTE_HALF_X+0.06:.3f} 0.026 0.008" pos="{cx:.3f} {pit_y0-0.026:.3f} 0.008" material="blue_team" contype="0" conaffinity="0"/>',
        f'<geom name="chute_rim_w" type="box" size="0.026 {CHUTE_HALF_Y+0.04:.3f} 0.008" pos="{pit_x0-0.026:.3f} {cy:.3f} 0.008" material="blue_team" contype="0" conaffinity="0"/>',
        f'<geom name="chute_rim_e" type="box" size="0.026 {CHUTE_HALF_Y+0.04:.3f} 0.008" pos="{pit_x1+0.026:.3f} {cy:.3f} 0.008" material="blue_team" contype="0" conaffinity="0"/>',
        f'<site name="chute_center" pos="{cx:.3f} {cy:.3f} 0.0" size="0.02" rgba="0.2 0.6 1 0"/>',
    ]

    # Real physical double hinged trapdoor leaves (mounted flush above pit rim at z=+0.015 so 0..105 deg swing NEVER binds on floor!)
    leaf_hx = 0.5 * (CHUTE_HALF_X - 0.018)
    parts.append(f"""
    <body name="trapdoor_leaf_l" pos="{pit_x0:.4f} {cy:.4f} 0.015">
      <joint name="trapdoor_l_hinge" type="hinge" axis="0 -1 0" range="0.0 1.85" damping="1.6"/>
      <inertial pos="{leaf_hx+0.015:.4f} 0 0" mass="1.6" diaginertia="0.04 0.06 0.08"/>
      <geom name="trapdoor_l_c" type="box" size="{leaf_hx:.4f} {CHUTE_HALF_Y-0.010:.4f} 0.011" pos="{leaf_hx+0.015:.4f} 0 0" group="3" friction="0.92 0.01 0.001"/>
      <geom name="trapdoor_l_v" type="box" size="{leaf_hx:.4f} {CHUTE_HALF_Y-0.010:.4f} 0.011" pos="{leaf_hx+0.015:.4f} 0 0" material="hatch_leaf" contype="0" conaffinity="0"/>
      <geom name="trapdoor_l_hinge_pin" type="cylinder" size="0.018 {CHUTE_HALF_Y-0.04:.3f}" pos="0 0 0" euler="1.5708 0 0" material="steel_dark" contype="0" conaffinity="0"/>
    </body>
    <body name="trapdoor_leaf_r" pos="{pit_x1:.4f} {cy:.4f} 0.015">
      <joint name="trapdoor_r_hinge" type="hinge" axis="0 1 0" range="0.0 1.85" damping="1.6"/>
      <inertial pos="{-(leaf_hx+0.015):.4f} 0 0" mass="1.6" diaginertia="0.04 0.06 0.08"/>
      <geom name="trapdoor_r_c" type="box" size="{leaf_hx:.4f} {CHUTE_HALF_Y-0.010:.4f} 0.011" pos="{-(leaf_hx+0.015):.4f} 0 0" group="3" friction="0.92 0.01 0.001"/>
      <geom name="trapdoor_r_v" type="box" size="{leaf_hx:.4f} {CHUTE_HALF_Y-0.010:.4f} 0.011" pos="{-(leaf_hx+0.015):.4f} 0 0" material="hatch_leaf" contype="0" conaffinity="0"/>
      <geom name="trapdoor_r_hinge_pin" type="cylinder" size="0.018 {CHUTE_HALF_Y-0.04:.3f}" pos="0 0 0" euler="1.5708 0 0" material="steel_dark" contype="0" conaffinity="0"/>
    </body>""")

    # Physical Hinged Trapdoor Lever Console + Glowing Red/Green Signal Beacon
    lx, ly = layout["lever"]["pos"]
    swing_dir = 1 if int(layout["bypass_side"]) > 0 else -1
    parts.append(f"""
    <body name="chute_lever_console" pos="{lx:.3f} {ly:.3f} 0.0">
      <geom name="lever_pedestal_c" type="box" size="0.11 0.11 {LEVER_BASE_Z*0.5:.3f}" pos="0 0 {LEVER_BASE_Z*0.5:.3f}" group="3"/>
      <geom name="lever_pedestal_v" type="box" size="0.115 0.115 {LEVER_BASE_Z*0.5:.3f}" pos="0 0 {LEVER_BASE_Z*0.5:.3f}" material="blue_team" contype="0" conaffinity="0"/>
      <geom name="lever_collar_v" type="box" size="0.125 0.125 0.025" pos="0 0 {LEVER_BASE_Z:.3f}" material="gold_trim" contype="0" conaffinity="0"/>
      <!-- Tall factory status signal post behind lever console (360-deg Red closed -> Green open beacon orb) -->
      <geom name="signal_post_v" type="cylinder" size="0.028 0.54" pos="0 -0.22 0.54" material="steel_dark" contype="0" conaffinity="0"/>
      <geom name="signal_housing_v" type="cylinder" size="0.092 0.045" pos="0 -0.22 1.10" material="blue_team" contype="0" conaffinity="0"/>
      <geom name="signal_collar_v" type="cylinder" size="0.098 0.018" pos="0 -0.22 1.15" material="gold_trim" contype="0" conaffinity="0"/>
      <geom name="trapdoor_signal_lamp" type="sphere" size="0.100" pos="0 -0.22 1.26" material="led_closed" contype="0" conaffinity="0"/>
      <!-- Physical hinged lever arm (swings outward away from trapdoor past 45 deg = 0.7854 rad) -->
      <body name="chute_lever_arm" pos="0 0 {LEVER_BASE_Z+0.02:.3f}">
        <joint name="chute_lever_hinge" type="hinge" axis="0 {swing_dir} 0" range="0.0 1.40" damping="0.35" frictionloss="0.45"/>
        <inertial pos="0 0 {LEVER_LEN*0.5:.3f}" mass="0.22" diaginertia="0.002 0.002 0.0005"/>
        <geom name="lever_bar_c" type="capsule" fromto="0 0 0 0 0 {LEVER_LEN:.3f}" size="0.011" group="3"/>
        <geom name="lever_lug_c" type="box" size="0.024 0.016 0.024" pos="0 0 {LEVER_LEN:.3f}" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>
        <geom name="lever_pivot_v" type="cylinder" size="0.026 0.028" pos="0 0 0" euler="1.5708 0 0" material="steel_dark" contype="0" conaffinity="0"/>
        <geom name="lever_bar_v" type="cylinder" size="0.014 {LEVER_LEN*0.48:.3f}" pos="0 0 {LEVER_LEN*0.48:.3f}" material="cream_white" contype="0" conaffinity="0"/>
        <geom name="lever_lug_v" type="box" size="0.024 0.017 0.024" pos="0 0 {LEVER_LEN:.3f}" material="berry_accent" contype="0" conaffinity="0"/>
        <geom name="lever_knob_v" type="sphere" size="0.026" pos="0 0 {LEVER_LEN+0.026:.3f}" material="gold_trim" contype="0" conaffinity="0"/>
        <site name="chute_lever_tip" pos="0 0 {LEVER_LEN:.3f}" size="0.009" rgba="1 0.4 0.2 0"/>
      </body>
    </body>""")

    return "\n    ".join(parts)


def _build_factory_architecture_xml(layout: dict) -> str:
    """Candy-factory perimeter walls, North conveyor & candy hoppers, Divider Sugar Vat, and crates."""
    hx, hy = ARENA_HALF_X, ARENA_HALF_Y
    parts: list[str] = []

    # Thick outer containment collision walls (group 3)
    parts.append(f'<geom name="outer_n_c" type="box" size="{hx+0.5:.2f} 0.25 1.80" pos="0 {hy+0.25:.2f} 1.80" group="3"/>')
    parts.append(f'<geom name="outer_s_c" type="box" size="{hx+0.5:.2f} 0.25 1.80" pos="0 {-hy-0.25:.2f} 1.80" group="3"/>')
    parts.append(f'<geom name="outer_w_c" type="box" size="0.25 {hy+0.5:.2f} 1.80" pos="{-hx-0.25:.2f} 0 1.80" group="3"/>')
    parts.append(f'<geom name="outer_e_c" type="box" size="0.25 {hy+0.5:.2f} 1.80" pos="{hx+0.25:.2f} 0 1.80" group="3"/>')

    # Visual bright pastel candy-factory walls (keep South curb low so main_cam has unobstructed sight!)
    parts.append(f'<geom name="wall_n_v" type="box" size="{hx+0.12:.2f} 0.12 1.15" pos="0 {hy+0.12:.2f} 1.15" material="factory_wall" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="wall_n_trim" type="box" size="{hx+0.14:.2f} 0.15 0.06" pos="0 {hy+0.12:.2f} 2.32" material="berry_accent" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="wall_w_v" type="box" size="0.12 {hy+0.12:.2f} 1.05" pos="{-hx-0.12:.2f} 0 1.05" material="factory_wall" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="wall_w_trim" type="box" size="0.15 {hy+0.14:.2f} 0.06" pos="{-hx-0.12:.2f} 0 2.12" material="mint_accent" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="wall_e_v" type="box" size="0.12 {hy+0.12:.2f} 1.05" pos="{hx+0.12:.2f} 0 1.05" material="factory_wall" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="wall_e_trim" type="box" size="0.15 {hy+0.14:.2f} 0.06" pos="{hx+0.12:.2f} 0 2.12" material="mint_accent" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="wall_s_curb" type="box" size="{hx+0.12:.2f} 0.12 0.16" pos="0 {-hy-0.10:.2f} 0.16" material="blue_team" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="wall_s_cap" type="box" size="{hx+0.14:.2f} 0.14 0.035" pos="0 {-hy-0.10:.2f} 0.34" material="gold_trim" contype="0" conaffinity="0"/>')

    # Decorative candy-cane columns along North/West/East walls + overhead warm factory lamps
    for ci, (px, py) in enumerate([(-hx + 0.06, hy - 0.06), (hx - 0.06, hy - 0.06), (-hx + 0.06, 0.0), (hx - 0.06, 0.0)]):
        parts.append(
            f'<geom name="col_cane_{ci}" type="cylinder" size="0.13 1.25" '
            f'pos="{px:.3f} {py:.3f} 1.25" material="divider_stripe" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="col_cap_{ci}" type="cylinder" size="0.17 0.05" '
            f'pos="{px:.3f} {py:.3f} 2.52" material="gold_trim" contype="0" conaffinity="0"/>'
        )

    # North Candy Supply Conveyor Rail & overhead Sugar Dispenser Hoppers (0.32 m behind candy handles for clean gripper clearance)
    sx, sy = layout["supply_rack"]["pos"]
    parts.append(f'<geom name="supply_rail_c" type="box" size="1.48 0.12 0.22" pos="{sx:.3f} {sy+0.44:.3f} 0.22" group="3"/>')
    parts.append(f'<geom name="supply_rail_v" type="box" size="1.52 0.13 0.22" pos="{sx:.3f} {sy+0.45:.3f} 0.22" material="conveyor_belt" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="supply_rail_top" type="box" size="1.56 0.15 0.035" pos="{sx:.3f} {sy+0.45:.3f} 0.45" material="gold_trim" contype="0" conaffinity="0"/>')
    for hi, hdx in enumerate((-0.95, 0.0, 0.95)):
        hmat = ("candy_pink", "candy_gold", "candy_mint")[hi]
        parts.append(
            f'<geom name="hopper_pipe_{hi}" type="cylinder" size="0.14 0.45" '
            f'pos="{sx+hdx:.3f} {sy+0.58:.3f} 1.48" material="{hmat}" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="hopper_nozzle_{hi}" type="cylinder" size="0.18 0.06" '
            f'pos="{sx+hdx:.3f} {sy+0.58:.3f} 1.00" material="steel_bright" contype="0" conaffinity="0"/>'
        )

    # Factory Divider Vat & Candy-Striped Partition Wall (solid occluder between Rival Turf and Safe Bypass!)
    dv = layout["divider"]
    dx, dy = dv["pos"]
    dhx, dhy = dv["half"]
    parts.append(f'<geom name="divider_c" type="box" size="{dhx:.3f} {dhy:.3f} 0.85" pos="{dx:.3f} {dy:.3f} 0.85" group="3"/>')
    parts.append(f'<geom name="divider_base_v" type="box" size="{dhx+0.02:.3f} {dhy+0.02:.3f} 0.12" pos="{dx:.3f} {dy:.3f} 0.12" material="steel_dark" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="divider_wall_v" type="box" size="{dhx-0.02:.3f} {dhy-0.02:.3f} 0.62" pos="{dx:.3f} {dy:.3f} 0.78" material="divider_stripe" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="divider_cap_v" type="box" size="{dhx+0.03:.3f} {dhy+0.03:.3f} 0.05" pos="{dx:.3f} {dy:.3f} 1.42" material="gold_trim" contype="0" conaffinity="0"/>')
    # Stainless-steel sugar mixing vats mounted on top of the divider wall
    for vi, vdy in enumerate((-0.68, 0.0, 0.68)):
        parts.append(
            f'<geom name="sugar_vat_{vi}" type="cylinder" size="0.22 0.24" '
            f'pos="{dx:.3f} {dy+vdy:.3f} 1.66" material="steel_bright" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="sugar_vat_dome_{vi}" type="sphere" size="0.21" '
            f'pos="{dx:.3f} {dy+vdy:.3f} 1.90" material="berry_accent" contype="0" conaffinity="0"/>'
        )

    # Decorative factory sugar crates along far outer corners
    for cr in layout["crates"]:
        name = cr["name"]
        px, py = cr["pos"]
        chx, chy = cr["half"]
        yaw = float(cr["yaw"])
        cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)
        parts.append(f"""
    <body name="{name}" pos="{px:.3f} {py:.3f} 0.0" quat="{cq:.6f} 0 0 {sq:.6f}">
      <geom name="{name}_c" type="box" size="{chx:.3f} {chy:.3f} 0.26" pos="0 0 0.26" group="3"/>
      <geom name="{name}_v" type="box" size="{chx-0.01:.3f} {chy-0.01:.3f} 0.24" pos="0 0 0.25" material="crate_wood" contype="0" conaffinity="0"/>
      <geom name="{name}_lid" type="box" size="{chx+0.01:.3f} {chy+0.01:.3f} 0.024" pos="0 0 0.50" material="gold_trim" contype="0" conaffinity="0"/>
    </body>""")

    return "\n    ".join(parts)


def _build_rival_brawler_xml() -> str:
    """Original Red-Team Candy-Factory Rival Brawler mascot on planar slide/hinge joints."""
    return """
    <body name="rival_brawler" pos="0 0 0">
      <joint name="rival_x" type="slide" axis="1 0 0" damping="18"/>
      <joint name="rival_y" type="slide" axis="0 1 0" damping="18"/>
      <joint name="rival_yaw" type="hinge" axis="0 0 1" damping="5.0"/>
      <inertial pos="0 0 0.36" mass="45.0" diaginertia="1.8 1.8 1.8"/>
      <!-- Real rigid collision cylinder (tackle contact impulse) -->
      <geom name="rival_body_c" type="cylinder" size="0.28 0.42" pos="0 0 0.44" group="3" friction="0.6 0.01 0.001"/>
      <!-- Translucent floor caution ring showing tackle danger radius (visual only) -->
      <geom name="rival_hazard_ring" type="cylinder" size="0.86 0.003" pos="0 0 0.006" material="rival_ring_patrol" contype="0" conaffinity="0"/>
      <!-- Original charming Red-Team Candy-Factory Brawler visual assembly -->
      <geom name="rival_base_v" type="cylinder" size="0.27 0.07" pos="0 0 0.08" material="steel_dark" contype="0" conaffinity="0"/>
      <geom name="rival_torso_v" type="capsule" fromto="0 0 0.24 0 0 0.56" size="0.22" material="rival_red" contype="0" conaffinity="0"/>
      <geom name="rival_belly_v" type="sphere" size="0.17" pos="0.10 0 0.38" material="cream_white" contype="0" conaffinity="0"/>
      <geom name="rival_belt_v" type="cylinder" size="0.23 0.035" pos="0 0 0.26" material="gold_trim" contype="0" conaffinity="0"/>
      <geom name="rival_head_v" type="sphere" size="0.175" pos="0.02 0 0.72" material="rival_red" contype="0" conaffinity="0"/>
      <geom name="rival_visor_v" type="box" size="0.06 0.13 0.045" pos="0.15 0 0.74" material="steel_dark" contype="0" conaffinity="0"/>
      <geom name="rival_ear_l" type="sphere" size="0.065" pos="-0.02 0.14 0.87" material="rival_red" contype="0" conaffinity="0"/>
      <geom name="rival_ear_r" type="sphere" size="0.065" pos="-0.02 -0.14 0.87" material="rival_red" contype="0" conaffinity="0"/>
      <!-- Forward boxing-glove bumper arms -->
      <geom name="rival_arm_l" type="capsule" fromto="0.04 0.22 0.50 0.24 0.22 0.44" size="0.055" material="rival_red" contype="0" conaffinity="0"/>
      <geom name="rival_arm_r" type="capsule" fromto="0.04 -0.22 0.50 0.24 -0.22 0.44" size="0.055" material="rival_red" contype="0" conaffinity="0"/>
      <geom name="rival_glove_l" type="sphere" size="0.088" pos="0.28 0.21 0.44" material="gold_trim" contype="0" conaffinity="0"/>
      <geom name="rival_glove_r" type="sphere" size="0.088" pos="0.28 -0.21 0.44" material="gold_trim" contype="0" conaffinity="0"/>
      <!-- Overhead state beacon (amber patrol -> bright flashing red charge) -->
      <geom name="rival_beacon" type="sphere" size="0.065" pos="0 0 0.99" material="rival_beacon_patrol" contype="0" conaffinity="0"/>
      <site name="rival_eye" pos="0.16 0 0.74" size="0.01" rgba="1 0.2 0.2 0"/>
    </body>"""


def build_model(layout: dict) -> mujoco.MjModel:
    """Compile the full MuJoCo MjModel for `layout` using flat-basename in-memory assets."""
    panda = _load_panda_sections()
    assets: dict[str, bytes] = {}
    assets.update(_load_panda_assets())
    assets.update(_get_static_textures())
    assets.update(_make_floor_slices(layout))

    main_cam_pos = (0.0, -7.55, 6.25)
    main_cam_tgt = (0.0, 0.05, 0.35)
    main_xyaxes = _camera_xyaxes(main_cam_pos, main_cam_tgt)

    hero_pos = (1.65 * int(layout["bypass_side"]), -3.15, 2.35)
    hero_tgt = (0.0, 0.45, 0.40)
    hero_xyaxes = _camera_xyaxes(hero_pos, hero_tgt)

    sun_az = math.radians(layout.get("lighting", {}).get("sun_azimuth_deg", 12.0))
    wt = float(layout.get("lighting", {}).get("warm_tint", 0.5))
    sun_dir = f"{math.sin(sun_az)*0.45:.3f} {math.cos(sun_az)*0.42:.3f} -0.78"
    sun_diff = f"{0.46 + 0.04*wt:.3f} {0.43 + 0.03*wt:.3f} {0.40 - 0.02*wt:.3f}"

    floor_chute_xml = _build_floor_and_chute_xml(layout)
    arch_xml = _build_factory_architecture_xml(layout)
    candies_xml = "\n".join(_build_candy_xml(c) for c in layout["candies"])
    rival_xml = _build_rival_brawler_xml()

    xml = f"""<mujoco model="party_animals_lollipop_factory">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="0.002" integrator="implicitfast" cone="elliptic" impratio="10"/>

  <statistic extent="7.5" center="0 0 0.7"/>

  <visual>
    <global offwidth="1280" offheight="720" azimuth="90" elevation="-38"/>
    <quality shadowsize="4096"/>
    <headlight ambient="0.16 0.16 0.17" diffuse="0.09 0.09 0.10" specular="0.02 0.02 0.02"/>
    <map fogstart="22" fogend="46" znear="0.03" zfar="50" shadowclip="1.2" shadowscale="0.7"/>
    <rgba haze="0.28 0.33 0.42 1"/>
  </visual>

  <default>
    {panda["default"]}
  </default>

  <asset>
    {panda["asset"]}
    <!-- Balanced studio skybox framing the warm candy-factory floor -->
    <texture name="skybox" type="skybox" builtin="gradient" rgb1="0.20 0.25 0.34" rgb2="0.38 0.44 0.54" width="256" height="256"/>

    <!-- Procedural candy-factory PNG textures (in memory, flat basenames) -->
    <texture name="tex_floor_n" type="2d" file="floor_n.png"/>
    <texture name="tex_floor_s" type="2d" file="floor_s.png"/>
    <texture name="tex_floor_w" type="2d" file="floor_w.png"/>
    <texture name="tex_floor_e" type="2d" file="floor_e.png"/>
    <texture name="tex_lollipop_swirl" type="2d" file="tex_lollipop_swirl.png"/>
    <texture name="tex_candy_pink" type="2d" file="tex_candy_pink.png"/>
    <texture name="tex_candy_gold" type="2d" file="tex_candy_gold.png"/>
    <texture name="tex_candy_mint" type="2d" file="tex_candy_mint.png"/>
    <texture name="tex_candy_cyan" type="2d" file="tex_candy_cyan.png"/>
    <texture name="tex_divider_stripe" type="2d" file="tex_divider_stripe.png"/>
    <texture name="tex_hatch_leaf" type="2d" file="tex_hatch_leaf.png"/>
    <texture name="tex_factory_wall" type="2d" file="tex_factory_wall.png"/>
    <texture name="tex_conveyor" type="2d" file="tex_conveyor.png"/>
    <texture name="tex_crate_wood" type="2d" file="tex_crate_wood.png"/>

    <material name="mat_floor_n" texture="tex_floor_n" texrepeat="1 1" texuniform="false" specular="0.06" shininess="0.10"/>
    <material name="mat_floor_s" texture="tex_floor_s" texrepeat="1 1" texuniform="false" specular="0.06" shininess="0.10"/>
    <material name="mat_floor_w" texture="tex_floor_w" texrepeat="1 1" texuniform="false" specular="0.06" shininess="0.10"/>
    <material name="mat_floor_e" texture="tex_floor_e" texrepeat="1 1" texuniform="false" specular="0.06" shininess="0.10"/>
    <material name="lollipop_swirl" texture="tex_lollipop_swirl" texrepeat="1 1" texuniform="false" specular="0.32" shininess="0.50"/>
    <material name="candy_pink" texture="tex_candy_pink" texrepeat="1 1" texuniform="false" specular="0.28" shininess="0.44"/>
    <material name="candy_gold" texture="tex_candy_gold" texrepeat="1 1" texuniform="false" specular="0.28" shininess="0.44"/>
    <material name="candy_mint" texture="tex_candy_mint" texrepeat="1 1" texuniform="false" specular="0.28" shininess="0.44"/>
    <material name="candy_cyan" texture="tex_candy_cyan" texrepeat="1 1" texuniform="false" specular="0.28" shininess="0.44"/>
    <material name="divider_stripe" texture="tex_divider_stripe" texrepeat="1.2 1.2" texuniform="true" specular="0.18" shininess="0.24"/>
    <material name="hatch_leaf" texture="tex_hatch_leaf" texrepeat="1 1" texuniform="false" specular="0.26" shininess="0.34"/>
    <material name="factory_wall" texture="tex_factory_wall" texrepeat="0.5 0.5" texuniform="true" specular="0.08" shininess="0.12"/>
    <material name="conveyor_belt" texture="tex_conveyor" texrepeat="1.2 1.2" texuniform="true" specular="0.16" shininess="0.22"/>
    <material name="crate_wood" texture="tex_crate_wood" texrepeat="1 1" texuniform="false" specular="0.08" shininess="0.12"/>

    <!-- Candy factory solid & emissive materials -->
    <material name="blue_team" rgba="0.16 0.48 0.84 1" specular="0.24" shininess="0.34"/>
    <material name="berry_accent" rgba="0.90 0.24 0.48 1" specular="0.26" shininess="0.38"/>
    <material name="mint_accent" rgba="0.20 0.72 0.56 1" specular="0.22" shininess="0.30"/>
    <material name="gold_trim" rgba="0.94 0.72 0.18 1" specular="0.36" shininess="0.46"/>
    <material name="cream_white" rgba="0.96 0.94 0.90 1" specular="0.14" shininess="0.20"/>
    <material name="steel_bright" rgba="0.76 0.81 0.86 1" specular="0.45" shininess="0.55"/>
    <material name="steel_dark" rgba="0.22 0.26 0.32 1" specular="0.28" shininess="0.36"/>
    <material name="chute_pit_wall" rgba="0.09 0.17 0.30 1" specular="0.14" shininess="0.20"/>
    <material name="chute_pit_glow" rgba="0.10 0.38 0.68 1" emission="0.22" specular="0.20" shininess="0.28"/>

    <material name="led_closed" rgba="0.98 0.18 0.14 1" emission="0.90"/>
    <material name="led_open" rgba="0.12 0.94 0.38 1" emission="0.95"/>

    <!-- Rival Brawler materials -->
    <material name="rival_red" rgba="0.88 0.18 0.18 1" specular="0.24" shininess="0.34"/>
    <material name="rival_ring_patrol" rgba="0.94 0.24 0.18 0.26" specular="0.0" shininess="0.0"/>
    <material name="rival_ring_alert" rgba="1.00 0.12 0.10 0.46" emission="0.35" specular="0.0" shininess="0.0"/>
    <material name="rival_beacon_patrol" rgba="0.98 0.66 0.12 1" emission="0.82"/>
    <material name="rival_beacon_alert" rgba="1.00 0.10 0.10 1" emission="1.00"/>

    <!-- Blue Team wheeled Panda base materials -->
    <material name="base_chassis_mat" rgba="0.16 0.44 0.78 1" specular="0.26" shininess="0.36"/>
    <material name="base_accent" rgba="0.96 0.76 0.20 1" specular="0.24" shininess="0.32"/>
    <material name="rubber_wheel" rgba="0.10 0.10 0.12 1" specular="0.05" shininess="0.08"/>
  </asset>

  <worldbody>
    <!-- Balanced studio candy-factory overhead skylight + soft warm/cool fill -->
    <light name="factory_skylight" directional="true" pos="-2.0 -4.5 9.5" dir="{sun_dir}" diffuse="{sun_diff}" specular="0.14 0.13 0.12" castshadow="true"/>
    <light name="fill_north" directional="false" pos="0.0 2.6 4.2" dir="0 -0.15 -1" cutoff="125" exponent="0.8" diffuse="0.15 0.14 0.14" specular="0.04 0.04 0.04" attenuation="0.01 0.008 0.002" castshadow="false"/>
    <light name="fill_south" directional="false" pos="0.0 -2.6 4.0" dir="0 0.15 -1" cutoff="125" exponent="0.8" diffuse="0.14 0.15 0.17" specular="0.04 0.04 0.04" attenuation="0.01 0.008 0.002" castshadow="false"/>

    <!-- Cameras -->
    <camera name="main_cam" pos="{main_cam_pos[0]:.3f} {main_cam_pos[1]:.3f} {main_cam_pos[2]:.3f}" xyaxes="{main_xyaxes}" fovy="46"/>
    <camera name="hero_cam" pos="{hero_pos[0]:.3f} {hero_pos[1]:.3f} {hero_pos[2]:.3f}" xyaxes="{hero_xyaxes}" fovy="46"/>

    {floor_chute_xml}
    {arch_xml}
    {candies_xml}
    {rival_xml}

    <!-- Real Franka Emika Panda mounted on a 0.50 m x 0.50 m Blue-Team wheeled factory rover base -->
    <body name="robot_base" pos="0 0 0">
      <joint name="base_x" type="slide" axis="1 0 0" damping="14"/>
      <joint name="base_y" type="slide" axis="0 1 0" damping="14"/>
      <joint name="base_yaw" type="hinge" axis="0 0 1" damping="4.5"/>
      <inertial pos="0 0 0.12" mass="34.0" diaginertia="1.3 1.3 1.9"/>
      <geom name="base_chassis_c" type="box" size="0.25 0.25 0.105" pos="0 0 0.135" group="3" friction="0.5 0.01 0.001"/>
      <geom name="base_deck_v" type="box" size="0.25 0.25 0.085" pos="0 0 0.155" material="base_chassis_mat" contype="0" conaffinity="0"/>
      <geom name="base_bumper_f" type="box" size="0.025 0.24 0.045" pos="0.255 0 0.115" material="base_accent" contype="0" conaffinity="0"/>
      <geom name="base_bumper_b" type="box" size="0.025 0.24 0.045" pos="-0.255 0 0.115" material="cream_white" contype="0" conaffinity="0"/>
      <geom name="base_trim_l" type="box" size="0.23 0.015 0.032" pos="0 0.252 0.175" material="base_accent" contype="0" conaffinity="0"/>
      <geom name="base_trim_r" type="box" size="0.23 0.015 0.032" pos="0 -0.252 0.175" material="base_accent" contype="0" conaffinity="0"/>
      <geom name="base_pedestal" type="cylinder" size="0.115 0.022" pos="0 0 0.24" material="steel_bright" contype="0" conaffinity="0"/>
      <geom name="base_battery" type="box" size="0.075 0.15 0.055" pos="-0.165 0 0.265" material="steel_dark" contype="0" conaffinity="0"/>
      <geom name="wheel_fl" type="cylinder" size="0.068 0.026" pos=" 0.17  0.23 0.068" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="wheel_fr" type="cylinder" size="0.068 0.026" pos=" 0.17 -0.23 0.068" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="wheel_bl" type="cylinder" size="0.068 0.026" pos="-0.17  0.23 0.068" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="wheel_br" type="cylinder" size="0.068 0.026" pos="-0.17 -0.23 0.068" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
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
    <velocity name="act_rival_x" joint="rival_x" kv="240" forcerange="-320 320"/>
    <velocity name="act_rival_y" joint="rival_y" kv="240" forcerange="-320 320"/>
    <velocity name="act_rival_yaw" joint="rival_yaw" kv="55" forcerange="-90 90"/>
    <position name="act_trapdoor_l" joint="trapdoor_l_hinge" kp="38" kv="7" forcerange="-55 55"/>
    <position name="act_trapdoor_r" joint="trapdoor_r_hinge" kp="38" kv="7" forcerange="-55 55"/>
    {panda["actuator"]}
  </actuator>

  <contact>
    {panda["contact"]}
    <exclude body1="robot_base" body2="link0"/>
  </contact>
</mujoco>"""

    return mujoco.MjModel.from_xml_string(xml, assets)
