"""Subnautica Cyclops Submarine Engine Room MuJoCo 4.2.0 MJCF scene builder.

Loads the real Franka Emika Panda from `env/panda/{panda.xml,panda_assets.zip}`
and 4 Poly Haven CC0 1K industrial hull/metal textures from `env/textures/`,
combined with original procedural submarine grated-deck, deep-ocean viewport,
and hazard-stripe textures synthesized in memory with Pillow. Compiled via
`MjModel.from_xml_string(xml, assets=...)` using flat basenames ONLY.
Imported lazily inside `env/sim.py` so pure-Python CI tests require no simulator.
"""

from __future__ import annotations

import io
import math
import pathlib
import random
import xml.etree.ElementTree as ET
import zipfile

import mujoco
import numpy as np
from PIL import Image, ImageDraw

from env.layout import (
    ARC_CATWALK_Y_HALF,
    ARENA_HALF_X,
    ARENA_HALF_Y,
    BREAKER_BASE_Z,
    BREAKER_LEN,
)

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent
PANDA_DIR = TASK_DIR / "env" / "panda"
TEXTURES_DIR = TASK_DIR / "env" / "textures"

POLYHAVEN_FILES = (
    "metal_plate_02_diff_1k.jpg",
    "corrugated_iron_diff_1k.jpg",
    "rusty_metal_02_diff_1k.jpg",
    "concrete_wall_008_diff_1k.jpg",
)

_STATIC_ASSETS: dict[str, bytes] | None = None
_PANDA_SECTIONS: dict[str, str] | None = None


def _make_ocean_viewport_png() -> bytes:
    """512x256 bioluminescent deep-sea ocean viewport backdrop for Cyclops bulkhead portholes."""
    W, H = 512, 256
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    yn = yy / float(H)
    xn = xx / float(W)

    # Deep Subnautica abyssal blue-to-teal gradient with slanted light shafts
    shaft = 0.5 + 0.5 * np.sin((xn * 9.0 + yn * 2.6) * math.pi)
    shaft *= np.clip(1.0 - yn * 0.9, 0.0, 1.0)
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    rgb[..., 0] = 8.0 + 18.0 * (1.0 - yn) + 14.0 * shaft
    rgb[..., 1] = 48.0 + 96.0 * (1.0 - yn) + 46.0 * shaft
    rgb[..., 2] = 74.0 + 122.0 * (1.0 - yn) + 44.0 * shaft

    # Deep hydrothermal glow along bottom horizon
    vent = np.exp(-((xn - 0.52) / 0.14) ** 2) * np.clip((yn - 0.55) / 0.45, 0.0, 1.0)
    rgb[..., 0] += 85.0 * vent
    rgb[..., 1] += 36.0 * vent
    rgb[..., 2] += 10.0 * vent

    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(im, "RGBA")
    rng = random.Random(4546)  # Planet 4546B homage
    # Distant kelp silhouettes and glowing bioluminescent spores
    for k in range(14):
        kx = rng.randint(16, W - 16)
        kh = rng.randint(55, 130)
        pts = [(kx + int(8 * math.sin(s * 0.5)), H - int(kh * s / 6.0)) for s in range(7)]
        draw.line(pts, fill=(10, 44, 52, 160), width=4)
    for _ in range(95):
        px = rng.randint(8, W - 8)
        py = rng.randint(8, H - 24)
        rad = rng.randint(1, 3)
        draw.ellipse([px - rad, py - rad, px + rad, py + rad], fill=(120, 245, 255, 200))

    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_hazard_stripe_png() -> bytes:
    """256x256 crisp industrial submarine yellow-black diagonal caution stripes."""
    S = 256
    yy, xx = np.mgrid[0:S, 0:S]
    stripe = ((xx + yy) // 28) % 2
    rgb = np.zeros((S, S, 3), dtype=np.uint8)
    rgb[stripe == 0] = (232, 174, 30)
    rgb[stripe == 1] = (28, 32, 38)
    im = Image.fromarray(rgb, mode="RGB")
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_power_cell_label_png(charged: bool) -> bytes:
    """256x256 procedural Subnautica Power Cell jacket with vertical energy bars."""
    S = 256
    im = Image.new("RGB", (S, S), (28, 36, 46) if charged else (42, 26, 22))
    draw = ImageDraw.Draw(im)
    # Metallic band trim top & bottom
    trim = (210, 222, 232) if charged else (92, 86, 82)
    draw.rectangle([0, 0, S, 34], fill=trim)
    draw.rectangle([0, S - 34, S, S], fill=trim)
    # Vertical glowing energy cell indicator windows
    bar_col = (46, 238, 224) if charged else (246, 78, 26)
    glow_col = (140, 255, 246) if charged else (255, 148, 56)
    for x0 in range(18, S - 20, 44):
        draw.rounded_rectangle([x0, 50, x0 + 28, S - 50], radius=5, fill=bar_col, outline=(18, 22, 28), width=3)
        draw.rectangle([x0 + 8, 60, x0 + 20, S - 60], fill=glow_col)
    # Subtle horizontal power gauge ticks
    for y_t in range(72, S - 64, 24):
        draw.line([(0, y_t), (S, y_t)], fill=(22, 28, 34), width=3)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_console_screen_png() -> bytes:
    """256x256 Alterra Cyclops Engine Control schematic screen."""
    S = 256
    im = Image.new("RGB", (S, S), (10, 28, 42))
    draw = ImageDraw.Draw(im)
    # Subtle tactical grid
    for g in range(0, S, 32):
        draw.line([(g, 0), (g, S)], fill=(18, 58, 78), width=1)
        draw.line([(0, g), (S, g)], fill=(18, 58, 78), width=1)
    # Submarine hull silhouette schematic + 4 power-cell bar gauges
    draw.rounded_rectangle([24, 34, 232, 114], radius=36, outline=(52, 218, 242), width=4)
    draw.ellipse([186, 52, 220, 96], outline=(110, 242, 255), width=3)
    for bi in range(4):
        bx = 34 + bi * 50
        draw.rectangle([bx, 138, bx + 34, 216], outline=(62, 206, 228), width=3, fill=(14, 54, 70))
        draw.rectangle([bx + 6, 152, bx + 28, 210], fill=(46, 228, 178))
    # Emergency alert header bar
    draw.rectangle([16, 10, 240, 24], fill=(238, 146, 36))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _load_static_assets() -> dict[str, bytes]:
    """Load Panda meshes, 4 Poly Haven CC0 industrial textures, and procedural submarine PNGs once."""
    global _STATIC_ASSETS
    if _STATIC_ASSETS is not None:
        return _STATIC_ASSETS
    assets: dict[str, bytes] = {}
    with zipfile.ZipFile(PANDA_DIR / "panda_assets.zip", "r") as zf:
        for info in zf.infolist():
            if not info.is_dir():
                base = pathlib.Path(info.filename).name
                assets[base] = zf.read(info.filename)
    for fname in POLYHAVEN_FILES:
        fpath = TEXTURES_DIR / fname
        if fpath.is_file():
            buf = io.BytesIO()
            with Image.open(fpath) as im:
                im.convert("RGB").resize((512, 512), Image.Resampling.LANCZOS).save(buf, format="PNG")
            assets[fpath.stem + ".png"] = buf.getvalue()
    assets["tex_ocean_viewport.png"] = _make_ocean_viewport_png()
    assets["tex_hazard_stripe.png"] = _make_hazard_stripe_png()
    assets["tex_cell_charged.png"] = _make_power_cell_label_png(charged=True)
    assets["tex_cell_depleted.png"] = _make_power_cell_label_png(charged=False)
    assets["tex_console_screen.png"] = _make_console_screen_png()
    _STATIC_ASSETS = assets
    return assets


def _make_cyclops_deck_png(layout: dict) -> bytes:
    """Synthesize a crisp 1536x1270 Cyclops submarine engine-room deck floor unique to `layout`.

    Zero coplanar floor decals -> zero Z-fighting! Clearly visually separates:
      - Central Sweeping Electrical Arc Hazard Catwalk (yellow-black chevrons + plasma busbar tracks)
      - Turbine-Shielded Coolant Bypass Corridor (illuminated cyan-teal safe maintenance walkway)
      - North Engine Power-Cell Bay Deck Apron & Yellow Hazmat Discharge Bin zone
      - South Charged Cell Supply Apron, Breaker Console mat, Repair Rack mat, and Seawater Flood Pool
    """
    W, H = 1536, 1270
    rng = np.random.default_rng(int(layout["seed"]) * 1315423911 + 2654435761)

    def wx_to_px(x: float) -> int:
        return int(round((x + ARENA_HALF_X) / (2.0 * ARENA_HALF_X) * W))

    def wy_to_py(y: float) -> int:
        return int(round((ARENA_HALF_Y - y) / (2.0 * ARENA_HALF_Y) * H))

    # 1. Brushed dark naval-steel submarine hull deck plating
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    brushed = 4.0 * np.sin(xx * 0.28) + 2.5 * np.cos(yy * 0.22)
    grain = rng.normal(0.0, 3.2, (H, W)).astype(np.float32)
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    rgb[..., 0] = 44.0 + brushed + grain
    rgb[..., 1] = 55.0 + brushed + grain
    rgb[..., 2] = 68.0 + brushed + grain

    im = Image.fromarray(np.clip(rgb, 18, 120).astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(im, "RGBA")

    # Bolted industrial steel deck-plate seams
    for gx in range(0, W, 96):
        draw.line([(gx, 0), (gx, H)], fill=(24, 30, 38, 180), width=3)
        draw.line([(gx + 3, 0), (gx + 3, H)], fill=(76, 92, 108, 70), width=1)
    for gy in range(0, H, 96):
        draw.line([(0, gy), (W, gy)], fill=(24, 30, 38, 180), width=3)
        draw.line([(0, gy + 3), (W, gy + 3)], fill=(76, 92, 108, 70), width=1)

    side = int(layout["bypass_side"])
    bf = layout["baffle"]
    bx, _ = bf["pos"]
    bhx, _ = bf["half"]

    if side > 0:
        hx0, hx1 = wx_to_px(-ARENA_HALF_X + 0.16), wx_to_px(bx - bhx - 0.04)
        sx0, sx1 = wx_to_px(bx + bhx + 0.08), wx_to_px(ARENA_HALF_X - 0.16)
    else:
        hx0, hx1 = wx_to_px(bx + bhx + 0.04), wx_to_px(ARENA_HALF_X - 0.16)
        sx0, sx1 = wx_to_px(-ARENA_HALF_X + 0.16), wx_to_px(bx - bhx - 0.08)

    hy0, hy1 = wy_to_py(ARC_CATWALK_Y_HALF), wy_to_py(-ARC_CATWALK_Y_HALF)

    # 2. Central Sweeping Electrical Arc Hazard Catwalk (scorched dark steel + yellow-black stripes + plasma rails)
    draw.rectangle([hx0, hy0, hx1, hy1], fill=(56, 36, 32, 185))
    # Subtle grated metal ribs inside hazard catwalk
    for ry in range(hy0 + 18, hy1 - 12, 22):
        draw.line([(hx0 + 16, ry), (hx1 - 16, ry)], fill=(28, 22, 22, 140), width=4)
    # Twin glowing electric-blue plasma busbar tracks
    ap = layout["arc_patrol"]
    rx_l = wx_to_px(ap["x"] - ap["amp_x"] - 0.15)
    rx_r = wx_to_px(ap["x"] + ap["amp_x"] + 0.15)
    ry_t = wy_to_py(ap["y_max"])
    ry_b = wy_to_py(ap["y_min"])
    draw.rounded_rectangle([rx_l, ry_t, rx_r, ry_b], radius=24, outline=(52, 188, 255, 195), width=8)
    draw.line([(rx_l, (ry_t + ry_b) // 2), (rx_r, (ry_t + ry_b) // 2)], fill=(255, 152, 46, 175), width=6)

    # Bold industrial yellow-black hazard border around arc catwalk
    draw.rectangle([hx0, hy0, hx1, hy1], outline=(232, 168, 26, 235), width=10)
    for dx in range(hx0, hx1, 36):
        draw.line([(dx, hy0), (min(hx1, dx + 18), hy0)], fill=(22, 24, 28, 235), width=10)
        draw.line([(dx, hy1), (min(hx1, dx + 18), hy1)], fill=(22, 24, 28, 235), width=10)

    # 3. Turbine-Shielded Coolant Bypass Corridor (illuminated deep-cyan safe walkway)
    draw.rectangle([sx0, hy0 - 36, sx1, hy1 + 36], fill=(28, 72, 86, 155), outline=(44, 206, 218, 215), width=7)
    smid = (sx0 + sx1) // 2
    for cy_w in (-1.05, -0.52, 0.0, 0.52, 1.05):
        py = wy_to_py(cy_w)
        draw.polygon(
            [(smid, py - 24), (smid + 34, py + 12), (smid + 14, py + 12), (smid, py - 4), (smid - 14, py + 12), (smid - 34, py + 12)],
            fill=(74, 226, 232, 165),
        )

    # 4. North Engine Power-Cell Bay Deck Apron
    ex, ey = layout["engine_bank"]["pos"]
    nx0, nx1 = wx_to_px(ex - 1.58), wx_to_px(ex + 1.58)
    ny0, ny1 = wy_to_py(ey + 0.34), wy_to_py(ey - 0.52)
    draw.rounded_rectangle([nx0, ny0, nx1, ny1], radius=18, fill=(28, 48, 66, 175), outline=(64, 186, 216, 220), width=6)

    # North Hazmat Discharge Bin apron (yellow caution box)
    dbx, dby = layout["discharge_bin"]["pos"]
    dx0, dx1 = wx_to_px(dbx - 0.44), wx_to_px(dbx + 0.44)
    dy0, dy1 = wy_to_py(dby + 0.30), wy_to_py(dby - 0.32)
    draw.rounded_rectangle([dx0, dy0, dx1, dy1], radius=12, fill=(92, 66, 24, 175), outline=(238, 176, 36, 230), width=6)

    # 5. South Charged Power Cell Supply Rack Apron
    srx, sry = layout["supply_rack"]["pos"]
    cx0, cx1 = wx_to_px(srx - 1.42), wx_to_px(srx + 1.42)
    cy0, cy1 = wy_to_py(sry + 0.38), wy_to_py(sry - 0.42)
    draw.rounded_rectangle([cx0, cy0, cx1, cy1], radius=18, fill=(22, 64, 72, 175), outline=(44, 224, 196, 220), width=6)

    # South Engine Control Console mat
    brx, bry = layout["breaker"]["pos"]
    bpx, bpy = wx_to_px(brx), wy_to_py(bry)
    draw.ellipse([bpx - 52, bpy - 52, bpx + 52, bpy + 52], fill=(82, 56, 28, 185), outline=(238, 168, 38, 225), width=6)

    # South Emergency Repair Rack mat (under Hull Patch Plate)
    prx, pry = layout["patch_rack"]["pos"]
    px0, px1 = wx_to_px(prx - 0.38), wx_to_px(prx + 0.38)
    py0, py1 = wy_to_py(pry + 0.34), wy_to_py(pry - 0.34)
    draw.rounded_rectangle([px0, py0, px1, py1], radius=12, fill=(76, 68, 32, 175), outline=(238, 196, 48, 225), width=5)

    # South Leaking Hull Breach wet seawater flood pool
    hbx, hby = layout["hull_breach"]["pos"]
    hpx, hpy = wx_to_px(hbx), wy_to_py(hby)
    draw.ellipse([hpx - 110, hpy - 92, hpx + 110, hpy + 76], fill=(24, 124, 162, 165), outline=(66, 214, 248, 200), width=5)
    draw.ellipse([hpx - 68, hpy - 56, hpx + 68, hpy + 48], fill=(38, 166, 208, 185))

    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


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
                    "pos": "0.0 -0.115 -0.045",
                    "xyaxes": "-1 0 0 0 0.8575 -0.5145",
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


def _build_power_cell_xml(cell: dict) -> str:
    """Subnautica Cyclops Power Cell (depleted red/orange OR charged cyan/emerald) with 34 mm carry bail."""
    name = cell["name"]
    charged = cell["kind"] == "charged_cell"
    mass = float(cell["mass"])
    px, py, pz = cell["pos"]
    yaw = float(cell["yaw"])
    cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)

    core_mat = "cell_charged_core" if charged else "cell_depleted_core"
    cap_mat = "alterra_navy" if charged else "scorched_steel"
    ring_mat = "cell_charged_ring" if charged else "cell_depleted_ring"
    bail_mat = "cyan_handle" if charged else "safety_amber"

    return f"""
    <body name="{name}" pos="{px:.3f} {py:.3f} {pz:.3f}" quat="{cq:.6f} 0 0 {sq:.6f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 0.105" mass="{mass:.2f}" diaginertia="0.0055 0.0055 0.0045"/>
      <!-- Convex collision primitives (group 3): stable flat base + cylinder body + twin bail posts + 34 mm grip bar -->
      <geom name="{name}_foot_c" type="box" size="0.082 0.082 0.014" pos="0 0 0.014" group="3" friction="0.95 0.01 0.001"/>
      <geom name="{name}_body_c" type="cylinder" size="0.066 0.088" pos="0 0 0.116" group="3" friction="0.88 0.01 0.001"/>
      <geom name="{name}_post_l_c" type="box" size="0.012 0.012 0.048" pos="-0.056 0 0.238" group="3"/>
      <geom name="{name}_post_r_c" type="box" size="0.012 0.012 0.048" pos=" 0.056 0 0.238" group="3"/>
      <geom name="{name}_handle_c" type="box" size="0.056 0.017 0.022" pos="0 0 0.295" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>
      <!-- Visual Subnautica Cyclops cylindrical Power Cell -->
      <geom name="{name}_v_base" type="cylinder" size="0.084 0.016" pos="0 0 0.016" material="{cap_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_core" type="cylinder" size="0.074 0.086" pos="0 0 0.116" material="{core_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_ring_b" type="cylinder" size="0.081 0.015" pos="0 0 0.048" material="{ring_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_ring_t" type="cylinder" size="0.081 0.015" pos="0 0 0.184" material="{ring_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_cap" type="cylinder" size="0.080 0.016" pos="0 0 0.202" material="{cap_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_l" type="box" size="0.011 0.011 0.048" pos="-0.056 0 0.238" material="hull_steel" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_r" type="box" size="0.011 0.011 0.048" pos=" 0.056 0 0.238" material="hull_steel" contype="0" conaffinity="0"/>
      <geom name="{name}_v_handle" type="box" size="0.068 0.017 0.019" pos="0 0 0.295" material="{bail_mat}" contype="0" conaffinity="0"/>
      <site name="{name}_handle" pos="0 0 0.295" size="0.008" rgba="0.2 1 0.8 0"/>
    </body>"""


def _build_hull_patch_xml(patch: dict) -> str:
    """Physical riveted metallic Hull Breach Patch Plate with safety-yellow 34 mm clamp handle."""
    name = patch["name"]
    mass = float(patch["mass"])
    px, py, pz = patch["pos"]
    yaw = float(patch["yaw"])
    cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)

    return f"""
    <body name="{name}" pos="{px:.3f} {py:.3f} {pz:.3f}" quat="{cq:.6f} 0 0 {sq:.6f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 0.045" mass="{mass:.2f}" diaginertia="0.0065 0.0050 0.0085"/>
      <!-- Convex collision primitives (group 3): broad titanium armor plate + twin handle posts + 34 mm clamp bar -->
      <geom name="{name}_plate_c" type="box" size="0.155 0.105 0.018" pos="0 0 0.018" group="3" friction="1.00 0.01 0.001"/>
      <geom name="{name}_post_l_c" type="box" size="0.012 0.012 0.078" pos="-0.060 0 0.114" group="3"/>
      <geom name="{name}_post_r_c" type="box" size="0.012 0.012 0.078" pos=" 0.060 0 0.114" group="3"/>
      <geom name="{name}_handle_c" type="box" size="0.060 0.017 0.022" pos="0 0 0.215" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>
      <!-- Visual riveted steel hull armor patch plate with yellow-black emergency border & safety-yellow clamp bar -->
      <geom name="{name}_v_slab" type="box" size="0.156 0.106 0.017" pos="0 0 0.018" material="patch_titanium" contype="0" conaffinity="0"/>
      <geom name="{name}_v_trim_n" type="box" size="0.158 0.016 0.020" pos="0  0.094 0.020" material="hazard_stripe" contype="0" conaffinity="0"/>
      <geom name="{name}_v_trim_s" type="box" size="0.158 0.016 0.020" pos="0 -0.094 0.020" material="hazard_stripe" contype="0" conaffinity="0"/>
      <geom name="{name}_v_rib_a" type="box" size="0.120 0.018 0.012" pos="0 0 0.040" material="hull_steel" contype="0" conaffinity="0"/>
      <geom name="{name}_v_rib_b" type="box" size="0.018 0.074 0.012" pos="0 0 0.040" material="hull_steel" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_l" type="box" size="0.012 0.012 0.080" pos="-0.060 0 0.116" material="hull_steel" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_r" type="box" size="0.012 0.012 0.080" pos=" 0.060 0 0.116" material="hull_steel" contype="0" conaffinity="0"/>
      <geom name="{name}_v_handle" type="box" size="0.072 0.017 0.019" pos="0 0 0.215" material="safety_amber" contype="0" conaffinity="0"/>
      <site name="{name}_handle" pos="0 0 0.215" size="0.008" rgba="1 0.85 0.1 0"/>
    </body>"""


def _build_north_engine_bank_xml(layout: dict) -> str:
    """North Bulkhead: 4 Engine Power-Cell Bays (2 Port, 2 Starboard), Central Reactor Core, and Discharge Bin."""
    eb = layout["engine_bank"]
    ex, ey = eb["pos"]
    bays = eb["bays"]
    parts: list[str] = []

    # Rear engine bulkhead housing behind the 4 bays
    parts.append(f'<geom name="engine_back_c" type="box" size="1.48 0.055 0.28" pos="{ex:.3f} {ey+0.195:.3f} 0.28" group="3"/>')
    parts.append(f'<geom name="engine_back_v" type="box" size="1.52 0.060 0.44" pos="{ex:.3f} {ey+0.200:.3f} 0.44" material="hull_plate" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="engine_header_bar" type="box" size="1.54 0.090 0.055" pos="{ex:.3f} {ey+0.190:.3f} 0.88" material="alterra_navy" contype="0" conaffinity="0"/>')

    # Iconic Central Cyclops Engine Reactor Core column dividing Port (0,1) and Starboard (2,3) banks
    parts.append(f'<geom name="reactor_col_c" type="cylinder" size="0.21 0.44" pos="{ex:.3f} {ey+0.02:.3f} 0.44" group="3"/>')
    parts.append(f'<geom name="reactor_pedestal" type="cylinder" size="0.23 0.10" pos="{ex:.3f} {ey+0.02:.3f} 0.10" material="hull_steel" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="reactor_plasma" type="cylinder" size="0.165 0.34" pos="{ex:.3f} {ey+0.02:.3f} 0.46" material="reactor_cyan_glow" contype="0" conaffinity="0"/>')
    for rz in (0.26, 0.46, 0.66):
        parts.append(f'<geom name="reactor_ring_{int(rz*100)}" type="cylinder" size="0.215 0.025" pos="{ex:.3f} {ey+0.02:.3f} {rz:.2f}" material="alterra_white" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="reactor_cap" type="cylinder" size="0.24 0.075" pos="{ex:.3f} {ey+0.02:.3f} 0.85" material="hull_steel" contype="0" conaffinity="0"/>')

    # Four Engine Power-Cell Bays with physical pocket walls (height 0.22 m so lifted cells clear cleanly!)
    for bay in bays:
        bname = bay["name"]
        bx, by = bay["pos"]
        init_pad_mat = "bay_pad_blocked" if bay["initially_blocked"] else "bay_pad_open"
        init_led_mat = "led_red" if bay["initially_blocked"] else "led_amber"
        parts.append(f'<geom name="{bname}_cheek_l_c" type="box" size="0.022 0.120 0.110" pos="{bx-0.165:.3f} {by:.3f} 0.110" group="3"/>')
        parts.append(f'<geom name="{bname}_cheek_r_c" type="box" size="0.022 0.120 0.110" pos="{bx+0.165:.3f} {by:.3f} 0.110" group="3"/>')
        parts.append(f'<geom name="{bname}_cheek_l_v" type="box" size="0.024 0.122 0.118" pos="{bx-0.165:.3f} {by:.3f} 0.118" material="hull_steel" contype="0" conaffinity="0"/>')
        parts.append(f'<geom name="{bname}_cheek_r_v" type="box" size="0.024 0.122 0.118" pos="{bx+0.165:.3f} {by:.3f} 0.118" material="hull_steel" contype="0" conaffinity="0"/>')
        parts.append(f'<geom name="{bname}_pad" type="box" size="0.130 0.115 0.004" pos="{bx:.3f} {by:.3f} 0.004" material="{init_pad_mat}" contype="0" conaffinity="0"/>')
        parts.append(f'<geom name="{bname}_lamp" type="sphere" size="0.044" pos="{bx:.3f} {by+0.195:.3f} 0.72" material="{init_led_mat}" contype="0" conaffinity="0"/>')
        parts.append(f'<site name="{bname}_slot" pos="{bx:.3f} {by:.3f} 0.02" size="0.015" rgba="0.2 1 0.8 0"/>')

    # North Bypass Flank: Hazmat Discharge Bin for the 2 extracted Depleted Power Cells
    db = layout["discharge_bin"]
    dbx, dby = db["pos"]
    parts.append(f'<geom name="bin_back_c" type="box" size="0.33 0.024 0.075" pos="{dbx:.3f} {dby+0.155:.3f} 0.075" group="3"/>')
    parts.append(f'<geom name="bin_front_c" type="box" size="0.33 0.020 0.055" pos="{dbx:.3f} {dby-0.155:.3f} 0.055" group="3"/>')
    parts.append(f'<geom name="bin_left_c" type="box" size="0.024 0.175 0.075" pos="{dbx-0.315:.3f} {dby:.3f} 0.075" group="3"/>')
    parts.append(f'<geom name="bin_right_c" type="box" size="0.024 0.175 0.075" pos="{dbx+0.315:.3f} {dby:.3f} 0.075" group="3"/>')
    parts.append(f'<geom name="bin_back_v" type="box" size="0.335 0.026 0.085" pos="{dbx:.3f} {dby+0.155:.3f} 0.085" material="hazard_stripe" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="bin_front_v" type="box" size="0.335 0.022 0.062" pos="{dbx:.3f} {dby-0.155:.3f} 0.062" material="hazard_stripe" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="bin_left_v" type="box" size="0.026 0.178 0.085" pos="{dbx-0.315:.3f} {dby:.3f} 0.085" material="scorched_steel" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="bin_right_v" type="box" size="0.026 0.178 0.085" pos="{dbx+0.315:.3f} {dby:.3f} 0.085" material="scorched_steel" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="bin_beacon_post" type="cylinder" size="0.025 0.28" pos="{dbx:.3f} {dby+0.20:.3f} 0.28" material="hull_steel" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="bin_lamp" type="sphere" size="0.048" pos="{dbx:.3f} {dby+0.20:.3f} 0.59" material="led_amber" contype="0" conaffinity="0"/>')
    for sl in db["slots"]:
        slx, sly = sl["pos"]
        parts.append(f'<geom name="{sl["name"]}_pad" type="box" size="0.115 0.110 0.004" pos="{slx:.3f} {sly:.3f} 0.004" material="bay_pad_open" contype="0" conaffinity="0"/>')

    return "\n    ".join(parts)


def _build_south_stations_xml(layout: dict) -> str:
    """South Bulkhead: Charged Cell Supply Rack, Engine Control Console + Hinged Breaker, Repair Rack, & Hull Breach."""
    parts: list[str] = []

    # 1. South Charged Power Cell Supply Rack (low backing rail behind the 4 cyan cells so main_cam sees clearly!)
    srx, sry = layout["supply_rack"]["pos"]
    parts.append(f'<geom name="supply_rail_c" type="box" size="1.32 0.065 0.12" pos="{srx:.3f} {sry-0.23:.3f} 0.12" group="3"/>')
    parts.append(f'<geom name="supply_rail_v" type="box" size="1.36 0.070 0.13" pos="{srx:.3f} {sry-0.23:.3f} 0.13" material="alterra_navy" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="supply_trim_v" type="box" size="1.36 0.025 0.022" pos="{srx:.3f} {sry-0.16:.3f} 0.23" material="alterra_teal" contype="0" conaffinity="0"/>')

    # 2. South Emergency Repair Rack backing rail (behind Hull Breach Patch Plate)
    prx, pry = layout["patch_rack"]["pos"]
    parts.append(f'<geom name="patch_rail_c" type="box" size="0.24 0.055 0.11" pos="{prx:.3f} {pry-0.22:.3f} 0.11" group="3"/>')
    parts.append(f'<geom name="patch_rail_v" type="box" size="0.26 0.060 0.12" pos="{prx:.3f} {pry-0.22:.3f} 0.12" material="hazard_stripe" contype="0" conaffinity="0"/>')

    # 3. South Non-Bypass Flank: Leaking Bulkhead Hull Breach Frame (seawater leak plumes + flood alarm lamp!)
    hbx, hby = layout["hull_breach"]["pos"]
    parts.append(f'<geom name="breach_back_c" type="box" size="0.26 0.045 0.14" pos="{hbx:.3f} {hby-0.20:.3f} 0.14" group="3"/>')
    parts.append(f'<geom name="breach_cheek_l_c" type="box" size="0.020 0.125 0.045" pos="{hbx-0.215:.3f} {hby:.3f} 0.045" group="3"/>')
    parts.append(f'<geom name="breach_cheek_r_c" type="box" size="0.020 0.125 0.045" pos="{hbx+0.215:.3f} {hby:.3f} 0.045" group="3"/>')
    parts.append(f'<geom name="breach_back_v" type="box" size="0.27 0.050 0.16" pos="{hbx:.3f} {hby-0.20:.3f} 0.16" material="hull_plate" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="breach_cheek_l_v" type="box" size="0.022 0.128 0.052" pos="{hbx-0.215:.3f} {hby:.3f} 0.052" material="hazard_stripe" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="breach_cheek_r_v" type="box" size="0.022 0.128 0.052" pos="{hbx+0.215:.3f} {hby:.3f} 0.052" material="hazard_stripe" contype="0" conaffinity="0"/>')
    # Dark hull rupture tear + glowing cyan pressurized seawater leak jets (switch material when sealed!)
    parts.append(f'<geom name="breach_tear" type="box" size="0.165 0.110 0.005" pos="{hbx:.3f} {hby:.3f} 0.005" material="breach_open_tear" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="breach_water_0" type="capsule" fromto="{hbx-0.06:.3f} {hby-0.04:.3f} 0.02 {hbx-0.09:.3f} {hby+0.04:.3f} 0.24" size="0.028" material="seawater_jet" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="breach_water_1" type="capsule" fromto="{hbx+0.04:.3f} {hby-0.02:.3f} 0.02 {hbx+0.08:.3f} {hby+0.05:.3f} 0.28" size="0.032" material="seawater_jet" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="breach_water_2" type="sphere" size="0.055" pos="{hbx:.3f} {hby:.3f} 0.11" material="seawater_spray" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="breach_alarm_post" type="cylinder" size="0.024 0.30" pos="{hbx-0.25:.3f} {hby-0.20:.3f} 0.30" material="hull_steel" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="breach_alarm_lamp" type="sphere" size="0.062" pos="{hbx-0.25:.3f} {hby-0.20:.3f} 0.64" material="led_red" contype="0" conaffinity="0"/>')

    # 4. South Bypass Flank: Engine Control Console + Hinged Main Propulsion Breaker Lever
    br = layout["breaker"]
    bx, by = br["pos"]
    sdir = int(br["swing_dir"])
    parts.append(f"""
    <body name="breaker_console" pos="{bx:.3f} {by:.3f} 0.0">
      <geom name="breaker_pedestal_c" type="box" size="0.130 0.130 {BREAKER_BASE_Z*0.5:.3f}" pos="0 0 {BREAKER_BASE_Z*0.5:.3f}" group="3"/>
      <geom name="breaker_pedestal_v" type="box" size="0.138 0.138 {BREAKER_BASE_Z*0.5:.3f}" pos="0 0 {BREAKER_BASE_Z*0.5:.3f}" material="alterra_navy" contype="0" conaffinity="0"/>
      <geom name="breaker_collar_v" type="box" size="0.148 0.148 0.020" pos="0 0 {BREAKER_BASE_Z:.3f}" material="hazard_stripe" contype="0" conaffinity="0"/>
      <geom name="breaker_screen_v" type="box" size="0.105 0.008 0.105" pos="0 0.140 {BREAKER_BASE_Z*0.56:.3f}" material="console_screen" contype="0" conaffinity="0"/>
      <!-- Illuminated propulsion status beacon pylon flanking the console -->
      <geom name="breaker_pylon" type="cylinder" size="0.032 0.44" pos="{sdir*0.21:.3f} -0.17 0.44" material="hull_steel" contype="0" conaffinity="0"/>
      <geom name="breaker_hood" type="cylinder" size="0.078 0.030" pos="{sdir*0.21:.3f} -0.17 0.89" material="alterra_white" contype="0" conaffinity="0"/>
      <geom name="breaker_signal_lamp" type="sphere" size="0.082" pos="{sdir*0.21:.3f} -0.17 0.99" material="led_red" contype="0" conaffinity="0"/>
      <!-- Real physical hinged Main Propulsion Breaker Lever (pulled past 50 deg = 0.8727 rad) -->
      <body name="breaker_lever_body" pos="0 0 {BREAKER_BASE_Z+0.02:.3f}">
        <joint name="breaker_hinge" type="hinge" axis="0 {sdir} 0" range="0.0 1.38" damping="0.35" frictionloss="0.45"/>
        <inertial pos="0 0 {BREAKER_LEN*0.5:.3f}" mass="0.24" diaginertia="0.002 0.002 0.0006"/>
        <geom name="breaker_bar_c" type="capsule" fromto="0 0 0 0 0 {BREAKER_LEN:.3f}" size="0.011" group="3"/>
        <geom name="breaker_lug_c" type="box" size="0.024 0.016 0.024" pos="0 0 {BREAKER_LEN:.3f}" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>
        <geom name="breaker_pivot_v" type="cylinder" size="0.028 0.032" pos="0 0 0" euler="1.5708 0 0" material="hull_steel" contype="0" conaffinity="0"/>
        <geom name="breaker_bar_v" type="cylinder" size="0.014 {BREAKER_LEN*0.50:.3f}" pos="0 0 {BREAKER_LEN*0.50:.3f}" material="alterra_white" contype="0" conaffinity="0"/>
        <geom name="breaker_lug_v" type="box" size="0.024 0.017 0.024" pos="0 0 {BREAKER_LEN:.3f}" material="safety_amber" contype="0" conaffinity="0"/>
        <geom name="breaker_knob_v" type="sphere" size="0.028" pos="0 0 {BREAKER_LEN+0.028:.3f}" material="led_red" contype="0" conaffinity="0"/>
        <site name="breaker_tip" pos="0 0 {BREAKER_LEN:.3f}" size="0.009" rgba="1 0.6 0.1 0"/>
      </body>
    </body>""")

    return "\n    ".join(parts)


def _build_submarine_hull_and_baffle_xml(layout: dict) -> str:
    """Pressure hull bulkheads, curved submarine ribs, abyssal viewports, Armored Turbine Baffle, & coolant tanks."""
    hx, hy = ARENA_HALF_X, ARENA_HALF_Y
    parts: list[str] = []

    # Hidden outer containment collision walls (group 3)
    parts.append(f'<geom name="outer_n_c" type="box" size="{hx+0.5:.2f} 0.25 1.80" pos="0 {hy+0.25:.2f} 1.80" group="3"/>')
    parts.append(f'<geom name="outer_s_c" type="box" size="{hx+0.5:.2f} 0.25 1.80" pos="0 {-hy-0.25:.2f} 1.80" group="3"/>')
    parts.append(f'<geom name="outer_w_c" type="box" size="0.25 {hy+0.5:.2f} 1.80" pos="{-hx-0.25:.2f} 0 1.80" group="3"/>')
    parts.append(f'<geom name="outer_e_c" type="box" size="0.25 {hy+0.5:.2f} 1.80" pos="{hx+0.25:.2f} 0 1.80" group="3"/>')

    # Visual submarine pressure-hull bulkheads (North, West, East only — South open for main_cam!)
    parts.append(f'<geom name="hull_n_wall" type="box" size="{hx+0.3:.2f} 0.12 1.40" pos="0 {hy+0.12:.2f} 1.40" material="hull_plate" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="hull_w_wall" type="box" size="0.12 {hy+0.3:.2f} 1.25" pos="{-hx-0.12:.2f} 0 1.25" material="hull_corrugated" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="hull_e_wall" type="box" size="0.12 {hy+0.3:.2f} 1.25" pos="{hx+0.12:.2f} 0 1.25" material="hull_corrugated" contype="0" conaffinity="0"/>')

    # Curved Cyclops Pressure-Hull Rib Arches along West & East walls (unmistakable submarine interior!)
    for ry in (-2.6, -1.3, 0.0, 1.3, 2.6):
        parts.append(f'<geom name="rib_w_{int(ry*10)}" type="box" size="0.18 0.11 1.15" pos="{-hx+0.02:.2f} {ry:.2f} 1.15" material="alterra_white" contype="0" conaffinity="0"/>')
        parts.append(f'<geom name="rib_e_{int(ry*10)}" type="box" size="0.18 0.11 1.15" pos="{hx-0.02:.2f} {ry:.2f} 1.15" material="alterra_white" contype="0" conaffinity="0"/>')
        # Angled upper pressure-hull arch bevels curving inward overhead
        parts.append(f'<geom name="arch_w_{int(ry*10)}" type="box" size="0.46 0.10 0.11" pos="{-hx+0.26:.2f} {ry:.2f} 2.38" euler="0 -0.58 0" material="alterra_navy" contype="0" conaffinity="0"/>')
        parts.append(f'<geom name="arch_e_{int(ry*10)}" type="box" size="0.46 0.10 0.11" pos="{hx-0.26:.2f} {ry:.2f} 2.38" euler="0 0.58 0" material="alterra_navy" contype="0" conaffinity="0"/>')

    # Glowing overhead cyan submarine strip lights along West & East ribs (trimmed cleanly flush with ribs)
    parts.append(f'<geom name="strip_light_w" type="box" size="0.036 2.66 0.036" pos="{-hx+0.08:.2f} 0 2.02" material="alterra_teal" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="strip_light_e" type="box" size="0.036 2.66 0.036" pos="{hx-0.08:.2f} 0 2.02" material="alterra_teal" contype="0" conaffinity="0"/>')

    # Three Deep-Ocean Subnautica Abyssal Viewports along the upper North pressure bulkhead!
    for vi, vx in enumerate((-2.70, 0.0, 2.70)):
        parts.append(f'<geom name="viewport_frame_{vi}" type="box" size="0.88 0.07 0.48" pos="{vx:.2f} {hy-0.02:.2f} 1.80" material="alterra_white" contype="0" conaffinity="0"/>')
        parts.append(f'<geom name="viewport_glass_{vi}" type="box" size="0.78 0.04 0.39" pos="{vx:.2f} {hy-0.06:.2f} 1.80" material="ocean_viewport" contype="0" conaffinity="0"/>')

    # Central Armored Engine Turbine Baffle (solid LOS shield between live Electrical Arc Catwalk & Bypass!)
    bf = layout["baffle"]
    bx, by = bf["pos"]
    bhx, bhy = bf["half"]
    parts.append(f'<geom name="baffle_c" type="box" size="{bhx:.3f} {bhy:.3f} 0.80" pos="{bx:.3f} {by:.3f} 0.80" group="3"/>')
    parts.append(f'<geom name="baffle_body_v" type="box" size="{bhx:.3f} {bhy:.3f} 0.52" pos="{bx:.3f} {by:.3f} 0.52" material="hull_plate" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="baffle_trim_t" type="box" size="{bhx+0.03:.3f} {bhy+0.02:.3f} 0.055" pos="{bx:.3f} {by:.3f} 1.04" material="alterra_white" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="baffle_hazard_b" type="box" size="{bhx+0.02:.3f} {bhy+0.02:.3f} 0.070" pos="{bx:.3f} {by:.3f} 0.070" material="hazard_stripe" contype="0" conaffinity="0"/>')
    # Glowing cyan coolant manifold pipes & copper heat-exchanger cylinders along the turbine housing
    for pi, pz in enumerate((0.36, 0.66, 0.90)):
        pmat = "reactor_cyan_glow" if pi == 1 else "copper_pipe"
        parts.append(
            f'<geom name="baffle_pipe_{pi}" type="cylinder" size="0.048 {bhy*0.92:.3f}" '
            f'pos="{bx+0.26*int(layout["bypass_side"]):.3f} {by:.3f} {pz:.2f}" euler="1.5708 0 0" material="{pmat}" contype="0" conaffinity="0"/>'
        )
    parts.append(
        f'<geom name="baffle_turbine_drum" type="cylinder" size="0.24 {bhy*0.76:.3f}" '
        f'pos="{bx:.3f} {by:.3f} 1.18" euler="1.5708 0 0" material="hull_corrugated" contype="0" conaffinity="0"/>'
    )

    # Decorative Cyclops high-pressure coolant tanks on far non-bypass corners
    for prop in layout["props"]:
        pname = prop["name"]
        px, py = prop["pos"]
        phx, phy = prop["half"]
        yaw = float(prop["yaw"])
        cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)
        parts.append(f"""
    <body name="{pname}" pos="{px:.3f} {py:.3f} 0.0" quat="{cq:.6f} 0 0 {sq:.6f}">
      <geom name="{pname}_c" type="box" size="{phx:.3f} {phy:.3f} 0.42" pos="0 0 0.42" group="3"/>
      <geom name="{pname}_base" type="box" size="{phx:.3f} {phy:.3f} 0.08" pos="0 0 0.08" material="alterra_navy" contype="0" conaffinity="0"/>
      <geom name="{pname}_tank_a" type="cylinder" size="0.115 0.44" pos="-0.12 0 0.52" material="alterra_white" contype="0" conaffinity="0"/>
      <geom name="{pname}_tank_b" type="cylinder" size="0.115 0.44" pos=" 0.12 0 0.52" material="copper_pipe" contype="0" conaffinity="0"/>
      <geom name="{pname}_band" type="cylinder" size="0.122 0.035" pos="-0.12 0 0.72" material="reactor_cyan_glow" contype="0" conaffinity="0"/>
    </body>""")

    return "\n    ".join(parts)


def _build_arc_emitter_xml() -> str:
    """Sweeping Electrical Arc / Thermal Vent Hazard patrolling the central engine catwalk."""
    return """
    <body name="arc_emitter" pos="0 0 0">
      <joint name="arc_x" type="slide" axis="1 0 0" damping="18"/>
      <joint name="arc_y" type="slide" axis="0 1 0" damping="18"/>
      <joint name="arc_yaw" type="hinge" axis="0 0 1" damping="5.0"/>
      <inertial pos="0 0 0.40" mass="46.0" diaginertia="2.0 2.0 2.0"/>
      <!-- Real rigid collision cylinder -->
      <geom name="arc_body_c" type="cylinder" size="0.28 0.46" pos="0 0 0.48" group="3" friction="0.6 0.01 0.001"/>
      <!-- Translucent deck plasma discharge hazard radius ring (visual only) -->
      <geom name="arc_hazard_ring" type="cylinder" size="0.84 0.003" pos="0 0 0.008" material="arc_ring_patrol" contype="0" conaffinity="0"/>
      <!-- Industrial tracked plasma emitter & thermal vent discharge assembly -->
      <geom name="arc_carriage" type="cylinder" size="0.29 0.075" pos="0 0 0.085" material="scorched_steel" contype="0" conaffinity="0"/>
      <geom name="arc_trim" type="cylinder" size="0.30 0.030" pos="0 0 0.145" material="hazard_stripe" contype="0" conaffinity="0"/>
      <geom name="arc_column" type="cylinder" size="0.145 0.28" pos="0 0 0.44" material="hull_steel" contype="0" conaffinity="0"/>
      <geom name="arc_coil_1" type="cylinder" size="0.22 0.032" pos="0 0 0.34" material="copper_pipe" contype="0" conaffinity="0"/>
      <geom name="arc_coil_2" type="cylinder" size="0.20 0.032" pos="0 0 0.50" material="copper_pipe" contype="0" conaffinity="0"/>
      <geom name="arc_coil_3" type="cylinder" size="0.18 0.032" pos="0 0 0.66" material="copper_pipe" contype="0" conaffinity="0"/>
      <!-- Glowing electric-blue plasma arc sphere + twin lightning filaments + emitter crown & warning strobe -->
      <geom name="arc_plasma_core" type="sphere" size="0.185" pos="0 0 0.88" material="arc_plasma_patrol" contype="0" conaffinity="0"/>
      <geom name="arc_bolt_a" type="capsule" fromto="-0.24 0 0.54 0.20 0.14 1.04" size="0.022" material="arc_bolt_blue" contype="0" conaffinity="0"/>
      <geom name="arc_bolt_b" type="capsule" fromto="0.24 0 0.54 -0.20 -0.14 1.04" size="0.022" material="arc_bolt_blue" contype="0" conaffinity="0"/>
      <geom name="arc_crown_ring" type="cylinder" size="0.21 0.024" pos="0 0 1.06" material="hull_steel" contype="0" conaffinity="0"/>
      <geom name="arc_vent_collar" type="cylinder" size="0.14 0.032" pos="0 0 0.72" material="thermal_vent_orange" contype="0" conaffinity="0"/>
      <geom name="arc_beacon" type="sphere" size="0.068" pos="0 0 1.15" material="arc_beacon_patrol" contype="0" conaffinity="0"/>
      <site name="arc_center" pos="0 0 0.88" size="0.01" rgba="0.2 0.8 1.0 0"/>
    </body>"""


def build_model(layout: dict) -> mujoco.MjModel:
    """Compile the full MuJoCo MjModel for `layout` using flat-basename in-memory assets."""
    panda = _load_panda_sections()
    assets: dict[str, bytes] = {}
    assets.update(_load_static_assets())
    assets["cyclops_deck.png"] = _make_cyclops_deck_png(layout)

    main_cam_pos = (0.0, -8.10, 6.55)
    main_cam_tgt = (0.0, 0.10, 0.35)
    main_xyaxes = _camera_xyaxes(main_cam_pos, main_cam_tgt)

    hero_pos = (1.80 * int(layout["bypass_side"]), -3.35, 2.30)
    hero_tgt = (0.0, 0.55, 0.42)
    hero_xyaxes = _camera_xyaxes(hero_pos, hero_tgt)

    depth_tint = float(layout.get("lighting", {}).get("ocean_depth_tint", 0.5))
    amb_int = float(layout.get("lighting", {}).get("emergency_amber_intensity", 0.55))

    ex, ey = layout["engine_bank"]["pos"]
    hbx, hby = layout["hull_breach"]["pos"]

    depleted_xml = "\n".join(_build_power_cell_xml(c) for c in layout["depleted_cells"])
    charged_xml = "\n".join(_build_power_cell_xml(c) for c in layout["charged_cells"])
    patch_xml = _build_hull_patch_xml(layout["hull_patch"])
    north_xml = _build_north_engine_bank_xml(layout)
    south_xml = _build_south_stations_xml(layout)
    hull_xml = _build_submarine_hull_and_baffle_xml(layout)
    arc_xml = _build_arc_emitter_xml()

    xml = f"""<mujoco model="subnautica_cyclops_power_cells">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="0.002" integrator="implicitfast" cone="elliptic" impratio="10"/>

  <statistic extent="8.2" center="0 0 0.7"/>

  <visual>
    <global offwidth="1280" offheight="720" azimuth="90" elevation="-38"/>
    <quality shadowsize="4096"/>
    <headlight ambient="0.18 0.21 0.24" diffuse="0.10 0.12 0.14" specular="0.02 0.02 0.03"/>
    <map fogstart="16" fogend="46" znear="0.03" zfar="55" shadowclip="1.2" shadowscale="0.7"/>
    <rgba haze="0.06 0.14 0.20 1"/>
  </visual>

  <default>
    {panda["default"]}
  </default>

  <asset>
    {panda["asset"]}
    <!-- Deep-ocean abyssal backdrop outside Cyclops submarine compartment -->
    <texture name="skybox" type="skybox" builtin="gradient" rgb1="0.03 0.10 0.16" rgb2="0.07 0.21 0.30" width="256" height="256"/>

    <!-- Cyclops engine-room textures (Poly Haven CC0 + original procedural PNGs, flat basenames) -->
    <texture name="tex_cyclops_deck" type="2d" file="cyclops_deck.png"/>
    <texture name="tex_metal_plate" type="2d" file="metal_plate_02_diff_1k.png"/>
    <texture name="tex_corrugated" type="2d" file="corrugated_iron_diff_1k.png"/>
    <texture name="tex_rusty_metal" type="2d" file="rusty_metal_02_diff_1k.png"/>
    <texture name="tex_concrete_hull" type="2d" file="concrete_wall_008_diff_1k.png"/>
    <texture name="tex_ocean_viewport" type="2d" file="tex_ocean_viewport.png"/>
    <texture name="tex_hazard_stripe" type="2d" file="tex_hazard_stripe.png"/>
    <texture name="tex_cell_charged" type="2d" file="tex_cell_charged.png"/>
    <texture name="tex_cell_depleted" type="2d" file="tex_cell_depleted.png"/>
    <texture name="tex_console_screen" type="2d" file="tex_console_screen.png"/>

    <material name="mat_cyclops_deck" texture="tex_cyclops_deck" texrepeat="1 1" texuniform="false" specular="0.16" shininess="0.24"/>
    <material name="hull_plate" texture="tex_metal_plate" rgba="0.26 0.40 0.54 1" texrepeat="1.8 1.2" texuniform="true" specular="0.22" shininess="0.30"/>
    <material name="hull_corrugated" texture="tex_corrugated" rgba="0.24 0.38 0.50 1" texrepeat="1.5 1.0" texuniform="true" specular="0.20" shininess="0.28"/>
    <material name="hull_steel" texture="tex_metal_plate" rgba="0.34 0.42 0.50 1" texrepeat="1.0 1.0" texuniform="true" specular="0.28" shininess="0.36"/>
    <material name="scorched_steel" texture="tex_rusty_metal" rgba="0.36 0.30 0.28 1" texrepeat="1.0 1.0" texuniform="true" specular="0.18" shininess="0.24"/>
    <material name="patch_titanium" texture="tex_concrete_hull" rgba="0.54 0.62 0.70 1" texrepeat="1.2 1.2" texuniform="true" specular="0.26" shininess="0.34"/>
    <material name="ocean_viewport" texture="tex_ocean_viewport" texrepeat="1 1" texuniform="false" emission="0.46" specular="0.16" shininess="0.28"/>
    <material name="hazard_stripe" texture="tex_hazard_stripe" texrepeat="1 1" texuniform="false" specular="0.08" shininess="0.14"/>
    <material name="console_screen" texture="tex_console_screen" texrepeat="1 1" texuniform="false" emission="0.55" specular="0.14" shininess="0.24"/>

    <!-- Subnautica Alterra / Cyclops hardware & glowing Power Cell materials -->
    <material name="alterra_white" rgba="0.66 0.74 0.80 1" specular="0.14" shininess="0.22"/>
    <material name="alterra_navy" rgba="0.14 0.24 0.36 1" specular="0.20" shininess="0.28"/>
    <material name="alterra_teal" rgba="0.12 0.58 0.70 1" emission="0.16" specular="0.18" shininess="0.24"/>
    <material name="copper_pipe" rgba="0.68 0.38 0.20 1" specular="0.34" shininess="0.44"/>
    <material name="safety_amber" rgba="0.90 0.60 0.12 1" specular="0.10" shininess="0.16"/>
    <material name="cyan_handle" rgba="0.12 0.76 0.84 1" specular="0.12" shininess="0.18"/>
    <material name="reactor_cyan_glow" rgba="0.14 0.90 0.96 1" emission="0.72" specular="0.10" shininess="0.18"/>

    <material name="cell_charged_core" texture="tex_cell_charged" texrepeat="1 1" texuniform="false" emission="0.64" specular="0.18" shininess="0.28"/>
    <material name="cell_depleted_core" texture="tex_cell_depleted" texrepeat="1 1" texuniform="false" emission="0.68" specular="0.16" shininess="0.24"/>
    <material name="cell_charged_ring" rgba="0.10 0.98 0.76 1" emission="0.88"/>
    <material name="cell_depleted_ring" rgba="1.00 0.28 0.08 1" emission="0.92"/>

    <!-- Bay pads, hull breach seawater, and status indicator LEDs -->
    <material name="bay_pad_blocked" rgba="0.92 0.22 0.12 0.90" emission="0.36" specular="0.06" shininess="0.10"/>
    <material name="bay_pad_open" rgba="0.86 0.56 0.16 0.88" emission="0.22" specular="0.06" shininess="0.10"/>
    <material name="bay_pad_powered" rgba="0.12 0.90 0.64 0.94" emission="0.48" specular="0.10" shininess="0.18"/>
    <material name="led_red" rgba="0.98 0.20 0.14 1" emission="0.92"/>
    <material name="led_amber" rgba="0.98 0.68 0.14 1" emission="0.88"/>
    <material name="led_green" rgba="0.12 0.96 0.52 1" emission="0.96"/>

    <material name="breach_open_tear" rgba="0.04 0.10 0.16 1" specular="0.05" shininess="0.10"/>
    <material name="seawater_jet" rgba="0.22 0.82 0.98 0.78" emission="0.65" specular="0.30" shininess="0.45"/>
    <material name="seawater_spray" rgba="0.46 0.92 1.00 0.58" emission="0.55" specular="0.25" shininess="0.35"/>
    <material name="breach_sealed_hidden" rgba="0.14 0.24 0.34 0.0" specular="0.0" shininess="0.0"/>

    <!-- Sweeping Electrical Arc / Thermal Vent Hazard materials -->
    <material name="arc_plasma_patrol" rgba="0.24 0.78 1.00 0.94" emission="0.95"/>
    <material name="arc_plasma_alert" rgba="1.00 0.22 0.18 0.98" emission="1.00"/>
    <material name="arc_bolt_blue" rgba="0.56 0.92 1.00 0.95" emission="0.98"/>
    <material name="thermal_vent_orange" rgba="1.00 0.48 0.12 0.82" emission="0.92"/>
    <material name="arc_beacon_patrol" rgba="1.00 0.62 0.12 1" emission="0.90"/>
    <material name="arc_beacon_alert" rgba="1.00 0.12 0.12 1" emission="1.00"/>
    <material name="arc_ring_patrol" rgba="0.22 0.74 1.00 0.26" specular="0.0" shininess="0.0"/>
    <material name="arc_ring_alert" rgba="1.00 0.18 0.14 0.52" emission="0.42" specular="0.0" shininess="0.0"/>

    <!-- Alterra Submarine Maintenance Rover (Franka Panda mobile base) -->
    <material name="rover_white" rgba="0.84 0.88 0.92 1" specular="0.26" shininess="0.36"/>
    <material name="rover_ocean" rgba="0.14 0.38 0.56 1" specular="0.28" shininess="0.38"/>
    <material name="rover_dark" rgba="0.16 0.20 0.24 1" specular="0.24" shininess="0.32"/>
    <material name="rubber_wheel" rgba="0.09 0.10 0.11 1" specular="0.05" shininess="0.08"/>
  </asset>

  <worldbody>
    <!-- Cyclops engine-room overhead directional worklight + reactor cyan glow + emergency hull-breach amber light -->
    <light name="deck_key" directional="true" pos="-1.8 -4.5 9.2" dir="0.18 0.36 -0.88" diffuse="{0.68 - 0.04*depth_tint:.3f} {0.74:.3f} {0.80 + 0.04*depth_tint:.3f}" specular="0.22 0.24 0.26" castshadow="true"/>
    <light name="bay_fill_n" directional="false" pos="{ex:.2f} {ey-0.4:.2f} 3.8" dir="0 0 -1" cutoff="130" exponent="0.8" diffuse="0.34 0.44 0.48" specular="0.06 0.08 0.10" attenuation="1.0 0.04 0.005" castshadow="false"/>
    <light name="deck_fill_s" directional="false" pos="0.0 -2.6 4.0" dir="0 0.1 -1" cutoff="130" exponent="0.8" diffuse="0.32 0.36 0.40" specular="0.06 0.06 0.08" attenuation="1.0 0.04 0.005" castshadow="false"/>
    <light name="breach_emergency_light" directional="false" pos="{hbx:.2f} {hby+0.2:.2f} 1.4" dir="0 0 -1" cutoff="150" exponent="0.6" diffuse="{0.55*amb_int:.3f} {0.28*amb_int:.3f} {0.10:.3f}" specular="0.08 0.04 0.02" attenuation="1.0 0.12 0.04" castshadow="false"/>

    <!-- Cameras -->
    <camera name="main_cam" pos="{main_cam_pos[0]:.3f} {main_cam_pos[1]:.3f} {main_cam_pos[2]:.3f}" xyaxes="{main_xyaxes}" fovy="46"/>
    <camera name="hero_cam" pos="{hero_pos[0]:.3f} {hero_pos[1]:.3f} {hero_pos[2]:.3f}" xyaxes="{hero_xyaxes}" fovy="46"/>

    <!-- Cyclops submarine deck floor (single plane with procedural textured plating -> zero Z-fighting) -->
    <geom name="floor" type="plane" size="{ARENA_HALF_X:.3f} {ARENA_HALF_Y:.3f} 0.1" material="mat_cyclops_deck" friction="0.95 0.01 0.001"/>
    <geom name="abyss_surround" type="plane" pos="0 0 -0.025" size="26 26 0.1" rgba="0.03 0.07 0.11 1" contype="0" conaffinity="0"/>

    <!-- Submarine pressure hull, abyssal viewports, and Armored Engine Turbine Baffle -->
    {hull_xml}

    <!-- North Engine Power-Cell Bank (4 bays + Central Reactor Core) & Hazmat Discharge Bin -->
    {north_xml}

    <!-- South Charged Power Cell Supply Rack, Repair Rack, Hull Breach Frame, & Breaker Console -->
    {south_xml}

    <!-- Sweeping Electrical Arc / Thermal Vent Hazard patrolling central catwalk -->
    {arc_xml}

    <!-- Wheeled Alterra Submarine Maintenance Franka Emika Panda -->
    <body name="robot_base" pos="0 0 0">
      <joint name="base_x" type="slide" axis="1 0 0" damping="22"/>
      <joint name="base_y" type="slide" axis="0 1 0" damping="22"/>
      <joint name="base_yaw" type="hinge" axis="0 0 1" damping="6.0"/>
      <inertial pos="0 0 0.14" mass="76.0" diaginertia="3.0 3.0 3.6"/>
      <geom name="chassis_c" type="box" size="0.25 0.25 0.11" pos="0 0 0.13" group="3" friction="0.5 0.01 0.001"/>
      <geom name="chassis_body_v" type="box" size="0.25 0.24 0.078" pos="0 0 0.135" material="rover_white" contype="0" conaffinity="0"/>
      <geom name="chassis_trim_v" type="box" size="0.26 0.25 0.028" pos="0 0 0.195" material="rover_ocean" contype="0" conaffinity="0"/>
      <geom name="chassis_bumper_f" type="box" size="0.026 0.25 0.042" pos="0.255 0 0.110" material="safety_amber" contype="0" conaffinity="0"/>
      <geom name="chassis_headlight_l" type="sphere" size="0.022" pos="0.268 0.14 0.155" material="reactor_cyan_glow" contype="0" conaffinity="0"/>
      <geom name="chassis_headlight_r" type="sphere" size="0.022" pos="0.268 -0.14 0.155" material="reactor_cyan_glow" contype="0" conaffinity="0"/>
      <geom name="chassis_pedestal_v" type="cylinder" size="0.115 0.028" pos="0 0 0.228" material="rover_dark" contype="0" conaffinity="0"/>
      <!-- Four rubber wheels -->
      <geom name="wheel_fl" type="cylinder" size="0.068 0.030" pos=" 0.17  0.245 0.068" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="wheel_fr" type="cylinder" size="0.068 0.030" pos=" 0.17 -0.245 0.068" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="wheel_rl" type="cylinder" size="0.068 0.030" pos="-0.17  0.245 0.068" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="wheel_rr" type="cylinder" size="0.068 0.030" pos="-0.17 -0.245 0.068" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      {panda["link0"]}
    </body>

    <!-- Depleted Power Cells (2 initially blocking 1 Port & 1 Starboard bay) -->
    {depleted_xml}

    <!-- Charged Power Cells (4 on opposite South Supply Rack) -->
    {charged_xml}

    <!-- Physical Metallic Hull Breach Patch Plate -->
    {patch_xml}
  </worldbody>

  <tendon>
    {panda["tendon"]}
  </tendon>

  <equality>
    {panda["equality"]}
  </equality>

  <contact>
    {panda["contact"]}
  </contact>

  <actuator>
    <velocity name="act_base_x" joint="base_x" kv="950" ctrllimited="true" ctrlrange="-2.4 2.4"/>
    <velocity name="act_base_y" joint="base_y" kv="950" ctrllimited="true" ctrlrange="-2.4 2.4"/>
    <velocity name="act_base_yaw" joint="base_yaw" kv="260" ctrllimited="true" ctrlrange="-3.0 3.0"/>
    <velocity name="act_arc_x" joint="arc_x" kv="650" ctrllimited="true" ctrlrange="-3.0 3.0"/>
    <velocity name="act_arc_y" joint="arc_y" kv="650" ctrllimited="true" ctrlrange="-3.0 3.0"/>
    <velocity name="act_arc_yaw" joint="arc_yaw" kv="180" ctrllimited="true" ctrlrange="-5.0 5.0"/>
    <motor name="act_breaker_trip" joint="breaker_hinge" ctrllimited="true" ctrlrange="-6.0 6.0"/>
    {panda["actuator"]}
  </actuator>
</mujoco>
"""
    return mujoco.MjModel.from_xml_string(xml, assets=assets)
