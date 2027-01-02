"""Sunlit Pine Forest Clearing MuJoCo 4.2.0 MJCF scene builder for Sons of the Forest.

Loads the real Franka Emika Panda from `env/panda/{panda.xml,panda_assets.zip}`
and 5 Poly Haven CC0 1K textures from `env/textures/`, combined with original
procedural mossy forest-floor, end-grain, and pine-foliage textures synthesized
in memory with Pillow. Compiled via `MjModel.from_xml_string(xml, assets=...)`
using flat basenames ONLY. Imported lazily inside `env/sim.py` so pure-Python
CI unit tests require no simulator.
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
    ARENA_HALF_X,
    ARENA_HALF_Y,
    GATE_BASE_Z,
    GATE_LEN,
    RAIDER_TURF_Y_HALF,
    SAPLING_BASE_Z,
    SAPLING_GRIP_LEN,
)

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent
PANDA_DIR = TASK_DIR / "env" / "panda"
TEXTURES_DIR = TASK_DIR / "env" / "textures"

POLYHAVEN_FILES = (
    "rough_wood_diff_1k.jpg",
    "brown_planks_03_diff_1k.jpg",
    "lichen_rock_diff_1k.jpg",
    "rock_surface_diff_1k.jpg",
    "rusty_metal_02_diff_1k.jpg",
)

_STATIC_ASSETS: dict[str, bytes] | None = None
_PANDA_SECTIONS: dict[str, str] | None = None


def _make_log_endgrain_png() -> bytes:
    """256x256 freshly cut timber log end-grain with growth rings and outer bark rim."""
    S = 256
    yy, xx = np.mgrid[0:S, 0:S]
    dx = (xx - 0.5 * S) / (0.5 * S)
    dy = (yy - 0.5 * S) / (0.5 * S)
    r = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    wobble = 0.025 * np.sin(5.0 * ang) + 0.015 * np.cos(9.0 * ang + 0.7)
    rr = r + wobble
    rings = 0.5 + 0.5 * np.sin(rr * 46.0)

    rgb = np.zeros((S, S, 3), dtype=np.float32)
    # Warm freshly-sawn pine sapwood & darker heartwood rings
    heart = np.clip(1.0 - rr * 0.9, 0.0, 1.0)
    rgb[..., 0] = 216 - 24 * rings - 26 * heart
    rgb[..., 1] = 178 - 26 * rings - 28 * heart
    rgb[..., 2] = 122 - 24 * rings - 22 * heart
    # Dark fibrous bark rim
    bark = rr > 0.87
    rgb[bark, 0] = 74
    rgb[bark, 1] = 52
    rgb[bark, 2] = 36
    # Subtle radial drying checks
    check = (np.abs(np.sin(ang * 2.0 + 0.4)) < 0.025) & (rr > 0.10) & (rr < 0.76)
    rgb[check] *= 0.68

    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB")
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_pine_foliage_png() -> bytes:
    """256x256 rich Pacific-Northwest spruce/pine needle texture."""
    S = 256
    rng = np.random.default_rng(7042)
    base = np.zeros((S, S, 3), dtype=np.float32)
    base[..., 0] = 38.0
    base[..., 1] = 74.0
    base[..., 2] = 40.0
    yy, xx = np.mgrid[0:S, 0:S]
    band = 0.5 + 0.5 * np.sin(yy * 0.35 + 0.8 * np.sin(xx * 0.18))
    noise = rng.normal(0.0, 1.0, (S, S))
    base[..., 0] += 14.0 * band + 7.0 * noise
    base[..., 1] += 24.0 * band + 10.0 * noise
    base[..., 2] += 10.0 * band + 6.0 * noise
    im = Image.fromarray(np.clip(base, 14, 150).astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(im)
    prng = random.Random(7042)
    for _ in range(420):
        x0 = prng.randint(0, S - 1)
        y0 = prng.randint(0, S - 1)
        dx = prng.randint(-10, 10)
        dy = prng.randint(6, 18)
        col = (prng.randint(30, 62), prng.randint(68, 118), prng.randint(32, 58))
        draw.line([(x0, y0), (x0 + dx, y0 + dy)], fill=col, width=2)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _make_bark_notch_png() -> bytes:
    """256x256 rough pine bark with bright freshly axed pale-gold sapwood felling notch."""
    S = 256
    rng = np.random.default_rng(9123)
    rgb = np.zeros((S, S, 3), dtype=np.float32)
    yy, xx = np.mgrid[0:S, 0:S]
    ridges = 0.5 + 0.5 * np.sin(xx * 0.42 + 0.6 * np.sin(yy * 0.08))
    grain = rng.normal(0.0, 6.0, (S, S))
    rgb[..., 0] = 74 + 26 * ridges + grain
    rgb[..., 1] = 56 + 20 * ridges + grain * 0.8
    rgb[..., 2] = 42 + 14 * ridges + grain * 0.6
    # Freshly axed felling-notch sapwood band near lower third
    notch = (yy >= int(S * 0.56)) & (yy <= int(S * 0.74))
    rgb[notch, 0] = 224 + grain[notch]
    rgb[notch, 1] = 178 + grain[notch] * 0.8
    rgb[notch, 2] = 104 + grain[notch] * 0.6
    im = Image.fromarray(np.clip(rgb, 18, 245).astype(np.uint8), mode="RGB")
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _load_static_assets() -> dict[str, bytes]:
    """Load Panda meshes, 5 Poly Haven CC0 textures, and procedural wood/pine PNGs once."""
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
    assets["tex_log_endgrain.png"] = _make_log_endgrain_png()
    assets["tex_pine_foliage.png"] = _make_pine_foliage_png()
    assets["tex_bark_notch.png"] = _make_bark_notch_png()
    _STATIC_ASSETS = assets
    return assets


def _make_forest_floor_png(layout: dict) -> bytes:
    """Synthesize a rich 1536x1270 sunlit mossy forest clearing floor unique to `layout`.

    Zero coplanar floor decals -> zero Z-fighting! Clearly visually separates:
      - Open Central Dirt Clearing Trail (warm worn earth with subtle ochre patrol stakes)
      - Boulder-Screened Treeline Stealth Corridor (lush cool moss + pale stepping stones)
      - North Timber Harvest Clearing (sawdust & woodchips around saplings & timber crib)
      - South Log-Cabin Shelter Clearing (compacted earth apron & dark campfire ash ring)
    """
    W, H = 1536, 1270
    rng = np.random.default_rng(int(layout["seed"]) * 1315423911 + 2654435761)

    def wx_to_px(x: float) -> int:
        return int(round((x + ARENA_HALF_X) / (2.0 * ARENA_HALF_X) * W))

    def wy_to_py(y: float) -> int:
        return int(round((ARENA_HALF_Y - y) / (2.0 * ARENA_HALF_Y) * H))

    # 1. Organic mossy forest earth & pine-needle humus base (multi-frequency value noise)
    ys = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    xs = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]
    moss_wave = (
        0.50
        + 0.22 * np.sin(xs * 19.0 + 1.3 * np.cos(ys * 15.0))
        + 0.18 * np.cos(ys * 23.0 - 1.1 * np.sin(xs * 13.0))
        + 0.10 * np.sin((xs + ys) * 41.0)
    )
    grain = rng.normal(0.0, 1.0, (H, W)).astype(np.float32)

    # Forest floor palette: deep mossy green blended with warm pine-needle brown loam
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    rgb[..., 0] = 74.0 + 30.0 * (1.0 - moss_wave) + 7.5 * grain
    rgb[..., 1] = 88.0 + 26.0 * moss_wave + 8.0 * grain
    rgb[..., 2] = 52.0 + 12.0 * moss_wave + 5.5 * grain

    side = int(layout["stealth_side"])
    rg = layout["ridge"]
    rx, _ = rg["pos"]
    rhx, _ = rg["half"]

    im = Image.fromarray(np.clip(rgb, 24, 195).astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(im, "RGBA")

    # 2. Open Central Dirt Clearing Trail (Raider patrol turf: worn reddish-brown dirt footpath)
    if side > 0:
        tx0, tx1 = wx_to_px(-ARENA_HALF_X + 0.18), wx_to_px(rx - rhx - 0.04)
        sx0, sx1 = wx_to_px(rx + rhx + 0.08), wx_to_px(ARENA_HALF_X - 0.18)
    else:
        tx0, tx1 = wx_to_px(rx + rhx + 0.04), wx_to_px(ARENA_HALF_X - 0.18)
        sx0, sx1 = wx_to_px(-ARENA_HALF_X + 0.18), wx_to_px(rx - rhx - 0.08)

    ty0, ty1 = wy_to_py(RAIDER_TURF_Y_HALF), wy_to_py(-RAIDER_TURF_Y_HALF)
    draw.rectangle([tx0, ty0, tx1, ty1], fill=(138, 102, 74, 175))
    # Subtle worn dirt footpath track running N-S across open clearing
    cx_trail = wx_to_px(0.0)
    draw.rectangle([cx_trail - 120, ty0 - 70, cx_trail + 120, ty1 + 70], fill=(148, 114, 82, 130))
    # Crisp crimson-ochre forest-raider patrol boundary dashes so danger zone reads clearly
    draw.rectangle([tx0, ty0, tx1, ty1], outline=(176, 52, 42, 225), width=8)
    draw.rectangle([tx0 + 10, ty0 + 10, tx1 - 10, ty1 - 10], outline=(218, 152, 68, 185), width=4)

    # 3. Boulder-Screened Treeline Stealth Corridor (lush cool moss trail + pale granite stepping stones)
    draw.rectangle([sx0, ty0 - 38, sx1, ty1 + 38], fill=(64, 112, 76, 160), outline=(42, 136, 78, 215), width=7)
    smid = (sx0 + sx1) // 2
    for cy_w in (-1.05, -0.52, 0.0, 0.52, 1.05):
        py = wy_to_py(cy_w)
        draw.ellipse([smid - 46, py - 24, smid + 46, py + 24], fill=(122, 134, 120, 175), outline=(64, 88, 66, 200), width=3)

    # 4. North Timber Harvest Clearing (warm woodchip & sawdust apron beneath saplings & crib)
    hcx, hcy = layout["harvest_crib"]["pos"]
    nx0, nx1 = wx_to_px(hcx - 2.08), wx_to_px(hcx + 2.08)
    ny0, ny1 = wy_to_py(hcy + 0.52), wy_to_py(hcy - 0.56)
    draw.rounded_rectangle([nx0, ny0, nx1, ny1], radius=24, fill=(142, 114, 78, 165), outline=(110, 82, 48, 210), width=5)

    # 5. South Log-Cabin Shelter Clearing (compacted earth pad around 5-bay wall frame & gate)
    shx, shy = layout["shelter"]["pos"]
    ax0, ax1 = wx_to_px(shx - 1.65), wx_to_px(shx + 1.65)
    ay0, ay1 = wy_to_py(shy + 0.96), wy_to_py(-ARENA_HALF_Y + 0.14)
    draw.rounded_rectangle([ax0, ay0, ax1, ay1], radius=22, fill=(124, 102, 76, 165), outline=(92, 72, 48, 210), width=5)

    # Gate entryway floor pad
    gx, gy = layout["gate"]["pos"]
    gpx, gpy = wx_to_px(gx), wy_to_py(gy)
    draw.ellipse([gpx - 44, gpy - 44, gpx + 44, gpy + 44], fill=(166, 132, 78, 195), outline=(74, 118, 68, 220), width=5)

    # Scorched ash ring under stone campfire
    fx, fy = layout["campfire"]["pos"]
    fpx, fpy = wx_to_px(fx), wy_to_py(fy)
    draw.ellipse([fpx - 74, fpy - 74, fpx + 74, fpy + 74], fill=(42, 36, 32, 215), outline=(88, 68, 52, 200), width=5)

    # Subtle scattered fallen pine needles / pebbles across the forest clearing
    prng = random.Random(int(layout["seed"]) + 505)
    for _ in range(900):
        px = prng.randint(24, W - 24)
        py = prng.randint(24, H - 24)
        rad = prng.randint(2, 5)
        col = (
            prng.randint(52, 112),
            prng.randint(68, 118),
            prng.randint(36, 70),
            110,
        )
        draw.ellipse([px - rad, py - rad, px + rad, py + rad], fill=col)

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


def _build_sapling_xml(sap: dict) -> str:
    """Notched young pine sapling mounted on a physical hinged stump pivot."""
    name = sap["name"]
    sx, sy = sap["pos"]
    sdir = int(sap["swing_dir"])
    base_z = float(sap["base_z"])
    glen = float(sap["grip_len"])
    th = float(sap["trunk_h"])

    return f"""
    <body name="{name}_stump" pos="{sx:.3f} {sy:.3f} 0.0">
      <!-- Stump collision & rough bark visual -->
      <geom name="{name}_stump_c" type="cylinder" size="0.105 {base_z*0.5:.3f}" pos="0 0 {base_z*0.5:.3f}" group="3"/>
      <geom name="{name}_stump_v" type="cylinder" size="0.110 {base_z*0.5:.3f}" pos="0 0 {base_z*0.5:.3f}" material="bark_notch" contype="0" conaffinity="0"/>
      <geom name="{name}_stump_cap" type="cylinder" size="0.106 0.008" pos="0 0 {base_z:.3f}" material="log_endgrain" contype="0" conaffinity="0"/>
      <!-- Stump status blaze (amber standing -> emerald felled) -->
      <geom name="{name}_blaze" type="sphere" size="0.045" pos="0 -0.115 {base_z*0.65:.3f}" material="led_unbuilt" contype="0" conaffinity="0"/>
      <!-- Real hinged pine sapling trunk (swings outward past 65 deg = 1.1345 rad) -->
      <body name="{name}_trunk" pos="0 0 {base_z:.3f}">
        <joint name="{name}_hinge" type="hinge" axis="0 {sdir} 0" range="0.0 1.44" damping="0.40" frictionloss="0.38"/>
        <inertial pos="0 0 {glen*0.65:.3f}" mass="0.34" diaginertia="0.004 0.004 0.001"/>
        <!-- Collision lower shaft + parallel-sided 32 mm grasp collar -->
        <geom name="{name}_shaft_c" type="capsule" fromto="0 0 0.02 0 0 {glen:.3f}" size="0.012" group="3"/>
        <geom name="{name}_collar_c" type="box" size="0.024 0.016 0.026" pos="0 0 {glen:.3f}" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>
        <!-- Visual notched pine trunk, bright forestry pull collar, and layered conifer boughs -->
        <geom name="{name}_notch_v" type="cylinder" size="0.068 0.055" pos="0 0 0.055" material="log_endgrain" contype="0" conaffinity="0"/>
        <geom name="{name}_bark_v" type="cylinder" size="0.052 {th*0.48:.3f}" pos="0 0 {th*0.50:.3f}" material="bark_brown" contype="0" conaffinity="0"/>
        <geom name="{name}_collar_v" type="box" size="0.026 0.017 0.026" pos="0 0 {glen:.3f}" material="safety_amber" contype="0" conaffinity="0"/>
        <geom name="{name}_bough_1" type="ellipsoid" size="0.28 0.28 0.13" pos="0 0 {th*0.64:.3f}" material="pine_foliage_dark" contype="0" conaffinity="0"/>
        <geom name="{name}_bough_2" type="ellipsoid" size="0.22 0.22 0.13" pos="0 0 {th*0.78:.3f}" material="pine_foliage" contype="0" conaffinity="0"/>
        <geom name="{name}_bough_3" type="ellipsoid" size="0.15 0.15 0.12" pos="0 0 {th*0.91:.3f}" material="pine_foliage_dark" contype="0" conaffinity="0"/>
        <geom name="{name}_bough_tip" type="ellipsoid" size="0.08 0.08 0.12" pos="0 0 {th+0.02:.3f}" material="pine_foliage" contype="0" conaffinity="0"/>
        <site name="{name}_grip" pos="0 0 {glen:.3f}" size="0.009" rgba="1 0.7 0.1 0"/>
      </body>
    </body>"""


def _build_log_xml(log: dict) -> str:
    """Cut pine timber log with flat anti-roll bark skids and wrought-iron forestry carry bail."""
    name = log["name"]
    kind = log["kind"]
    mass = float(log["mass"])
    px, py, pz = log["pos"]
    yaw = float(log["yaw"])
    cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)
    band_mat = "forest_emerald" if kind == "sapling_log" else "safety_amber"

    return f"""
    <body name="{name}" pos="{px:.3f} {py:.3f} {pz:.3f}" quat="{cq:.6f} 0 0 {sq:.6f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 0.115" mass="{mass:.2f}" diaginertia="0.0085 0.0070 0.0080"/>
      <!-- Convex collision primitives (group 3): stable flat base + horizontal timber body + parallel 34 mm bail -->
      <geom name="{name}_foot_c" type="box" size="0.155 0.072 0.014" pos="0 0 0.014" group="3" friction="0.95 0.01 0.001"/>
      <geom name="{name}_body_c" type="box" size="0.158 0.070 0.068" pos="0 0 0.096" group="3" friction="0.88 0.01 0.001"/>
      <geom name="{name}_post_l_c" type="box" size="0.014 0.014 0.066" pos="-0.062 0 0.232" group="3"/>
      <geom name="{name}_post_r_c" type="box" size="0.014 0.014 0.066" pos=" 0.062 0 0.232" group="3"/>
      <geom name="{name}_handle_c" type="box" size="0.062 0.017 0.022" pos="0 0 0.320" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>
      <!-- Visual bark-textured timber log with freshly sawn growth-ring end-caps and iron timber-tongs bail -->
      <geom name="{name}_v_skid_l" type="box" size="0.028 0.070 0.014" pos="-0.105 0 0.014" material="bark_brown" contype="0" conaffinity="0"/>
      <geom name="{name}_v_skid_r" type="box" size="0.028 0.070 0.014" pos=" 0.105 0 0.014" material="bark_brown" contype="0" conaffinity="0"/>
      <geom name="{name}_v_log" type="cylinder" size="0.072 0.154" pos="0 0 0.096" euler="0 1.5708 0" material="bark_brown" contype="0" conaffinity="0"/>
      <geom name="{name}_v_end_l" type="cylinder" size="0.069 0.006" pos="-0.156 0 0.096" euler="0 1.5708 0" material="log_endgrain" contype="0" conaffinity="0"/>
      <geom name="{name}_v_end_r" type="cylinder" size="0.069 0.006" pos=" 0.156 0 0.096" euler="0 1.5708 0" material="log_endgrain" contype="0" conaffinity="0"/>
      <geom name="{name}_v_band_l" type="cylinder" size="0.076 0.012" pos="-0.064 0 0.096" euler="0 1.5708 0" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_v_band_r" type="cylinder" size="0.076 0.012" pos=" 0.064 0 0.096" euler="0 1.5708 0" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_l" type="box" size="0.013 0.013 0.068" pos="-0.062 0 0.232" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_r" type="box" size="0.013 0.013 0.068" pos=" 0.062 0 0.232" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_v_handle" type="box" size="0.076 0.017 0.019" pos="0 0 0.320" material="{band_mat}" contype="0" conaffinity="0"/>
      <site name="{name}_handle" pos="0 0 0.320" size="0.008" rgba="0.2 1 0.4 0"/>
    </body>"""


def _build_shelter_and_gate_xml(layout: dict) -> str:
    """South 5-Bay Log-Cabin Shelter Wall Frame + Hinged Defensive Gate Crossbar + Stone Campfire."""
    sh = layout["shelter"]
    shx, shy = sh["pos"]
    bays = sh["bays"]
    parts: list[str] = []

    # 6 vertical rough-hewn timber framing posts dividing the 5 cabin wall bays (low open-frame height 0.56 m
    # so main_cam from the South sees cleanly into every bay!)
    post_offsets = (-1.40, -0.84, -0.28, 0.28, 0.84, 1.40)
    for pi, dx in enumerate(post_offsets):
        px = shx + dx
        parts.append(f'<geom name="shelter_post_{pi}_c" type="box" size="0.052 0.095 0.28" pos="{px:.3f} {shy:.3f} 0.28" group="3"/>')
        parts.append(f'<geom name="shelter_post_{pi}_v" type="cylinder" size="0.058 0.30" pos="{px:.3f} {shy:.3f} 0.30" material="rough_wood" contype="0" conaffinity="0"/>')
        parts.append(f'<geom name="shelter_post_cap_{pi}" type="cylinder" size="0.054 0.008" pos="{px:.3f} {shy:.3f} 0.605" material="log_endgrain" contype="0" conaffinity="0"/>')

    # Rear timber sill / backstop beam along the South face of the wall frame (height 0.14 m)
    parts.append(f'<geom name="shelter_backstop_c" type="box" size="1.44 0.045 0.070" pos="{shx:.3f} {shy-0.155:.3f} 0.070" group="3"/>')
    parts.append(f'<geom name="shelter_backstop_v" type="cylinder" size="0.062 1.45" pos="{shx:.3f} {shy-0.155:.3f} 0.068" euler="0 1.5708 0" material="brown_planks" contype="0" conaffinity="0"/>')

    # Per-bay centering saddle cheeks + foundation sill marker (amber unbuilt -> forest emerald when seated)
    for bay in bays:
        bname = bay["name"]
        bx, by = bay["pos"]
        parts.append(f'<geom name="{bname}_cheek_l_c" type="box" size="0.018 0.085 0.075" pos="{bx-0.210:.3f} {by:.3f} 0.075" group="3"/>')
        parts.append(f'<geom name="{bname}_cheek_r_c" type="box" size="0.018 0.085 0.075" pos="{bx+0.210:.3f} {by:.3f} 0.075" group="3"/>')
        parts.append(f'<geom name="{bname}_cheek_l_v" type="box" size="0.020 0.085 0.082" pos="{bx-0.210:.3f} {by:.3f} 0.082" material="brown_planks" contype="0" conaffinity="0"/>')
        parts.append(f'<geom name="{bname}_cheek_r_v" type="box" size="0.020 0.085 0.082" pos="{bx+0.210:.3f} {by:.3f} 0.082" material="brown_planks" contype="0" conaffinity="0"/>')
        parts.append(f'<geom name="{bname}_sill_pad" type="box" size="0.185 0.095 0.004" pos="{bx:.3f} {by:.3f} 0.004" material="bay_sill_open" contype="0" conaffinity="0"/>')
        parts.append(f'<geom name="{bname}_status_lamp" type="sphere" size="0.036" pos="{bx:.3f} {by-0.155:.3f} 0.165" material="led_unbuilt" contype="0" conaffinity="0"/>')
        parts.append(f'<site name="{bname}_slot" pos="{bx:.3f} {by:.3f} 0.02" size="0.015" rgba="0.2 1 0.3 0"/>')

    # Physical Hinged Defensive Shelter Gate Crossbar Post + Camp Lantern Beacon
    gt = layout["gate"]
    gx, gy = gt["pos"]
    sdir = int(gt["swing_dir"])
    parts.append(f"""
    <body name="shelter_gate_post" pos="{gx:.3f} {gy:.3f} 0.0">
      <geom name="gate_post_c" type="box" size="0.115 0.115 {GATE_BASE_Z*0.5:.3f}" pos="0 0 {GATE_BASE_Z*0.5:.3f}" group="3"/>
      <geom name="gate_post_v" type="cylinder" size="0.115 {GATE_BASE_Z*0.52:.3f}" pos="0 0 {GATE_BASE_Z*0.52:.3f}" material="rough_wood" contype="0" conaffinity="0"/>
      <geom name="gate_collar_v" type="cylinder" size="0.125 0.025" pos="0 0 {GATE_BASE_Z:.3f}" material="rusty_iron" contype="0" conaffinity="0"/>
      <!-- Defensive sharpened palisade gate flank stake & camp-lantern status beacon -->
      <geom name="gate_lantern_post" type="cylinder" size="0.038 0.48" pos="{sdir*0.20:.3f} -0.18 0.48" material="rough_wood" contype="0" conaffinity="0"/>
      <geom name="gate_lantern_hood" type="cylinder" size="0.088 0.035" pos="{sdir*0.20:.3f} -0.18 0.96" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="gate_signal_lamp" type="sphere" size="0.088" pos="{sdir*0.20:.3f} -0.18 1.07" material="led_unbuilt" contype="0" conaffinity="0"/>
      <!-- Physical hinged defensive timber crossbar (swings past 45 deg = 0.7854 rad) -->
      <body name="shelter_gate_bar" pos="0 0 {GATE_BASE_Z+0.02:.3f}">
        <joint name="gate_latch_hinge" type="hinge" axis="0 {sdir} 0" range="0.0 1.40" damping="0.35" frictionloss="0.45"/>
        <inertial pos="0 0 {GATE_LEN*0.5:.3f}" mass="0.24" diaginertia="0.002 0.002 0.0006"/>
        <geom name="gate_bar_c" type="capsule" fromto="0 0 0 0 0 {GATE_LEN:.3f}" size="0.011" group="3"/>
        <geom name="gate_lug_c" type="box" size="0.024 0.016 0.024" pos="0 0 {GATE_LEN:.3f}" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>
        <geom name="gate_pivot_v" type="cylinder" size="0.028 0.030" pos="0 0 0" euler="1.5708 0 0" material="rusty_iron" contype="0" conaffinity="0"/>
        <geom name="gate_bar_v" type="box" size="0.022 0.016 {GATE_LEN*0.50:.3f}" pos="0 0 {GATE_LEN*0.50:.3f}" material="brown_planks" contype="0" conaffinity="0"/>
        <geom name="gate_lug_v" type="box" size="0.024 0.017 0.024" pos="0 0 {GATE_LEN:.3f}" material="safety_amber" contype="0" conaffinity="0"/>
        <geom name="gate_knob_v" type="sphere" size="0.026" pos="0 0 {GATE_LEN+0.026:.3f}" material="rusty_iron" contype="0" conaffinity="0"/>
        <site name="gate_latch_tip" pos="0 0 {GATE_LEN:.3f}" size="0.009" rgba="1 0.6 0.1 0"/>
      </body>
    </body>""")

    # Stone Campfire Ring with glowing ember core & crossed charred logs
    fx, fy = layout["campfire"]["pos"]
    fr = float(layout["campfire"]["radius"])
    stones = []
    for k in range(10):
        ang = 2.0 * math.pi * k / 10.0
        sx = (fr - 0.06) * math.cos(ang)
        sy = (fr - 0.06) * math.sin(ang)
        stones.append(
            f'<geom name="fire_stone_{k}" type="sphere" size="0.095" pos="{sx:.3f} {sy:.3f} 0.065" material="rock_surface" contype="0" conaffinity="0"/>'
        )
    parts.append(f"""
    <body name="stone_campfire" pos="{fx:.3f} {fy:.3f} 0.0">
      <geom name="campfire_c" type="cylinder" size="{fr:.3f} 0.16" pos="0 0 0.16" group="3"/>
      {"".join(stones)}
      <geom name="fire_log_a" type="cylinder" size="0.036 0.22" pos="0 0 0.055" euler="1.35 0.0 0.45" material="charred_wood" contype="0" conaffinity="0"/>
      <geom name="fire_log_b" type="cylinder" size="0.036 0.22" pos="0 0 0.055" euler="1.35 0.0 -0.85" material="charred_wood" contype="0" conaffinity="0"/>
      <geom name="fire_log_c" type="cylinder" size="0.032 0.20" pos="0 0 0.075" euler="1.42 0.0 2.05" material="charred_wood" contype="0" conaffinity="0"/>
      <geom name="fire_ember_core" type="sphere" size="0.115" pos="0 0 0.085" material="campfire_ember" contype="0" conaffinity="0"/>
      <geom name="fire_flame_tip" type="capsule" fromto="0 0 0.12 0 0 0.27" size="0.052" material="campfire_flame" contype="0" conaffinity="0"/>
    </body>""")

    return "\n    ".join(parts)


def _build_forest_environment_xml(layout: dict) -> str:
    """Perimeter containment, pine treeline, Mossy Boulder Outcrop Ridge, timber crib, and boulders."""
    hx, hy = ARENA_HALF_X, ARENA_HALF_Y
    parts: list[str] = []

    # Thick hidden outer containment collision walls (group 3)
    parts.append(f'<geom name="outer_n_c" type="box" size="{hx+0.5:.2f} 0.25 1.80" pos="0 {hy+0.25:.2f} 1.80" group="3"/>')
    parts.append(f'<geom name="outer_s_c" type="box" size="{hx+0.5:.2f} 0.25 1.80" pos="0 {-hy-0.25:.2f} 1.80" group="3"/>')
    parts.append(f'<geom name="outer_w_c" type="box" size="0.25 {hy+0.5:.2f} 1.80" pos="{-hx-0.25:.2f} 0 1.80" group="3"/>')
    parts.append(f'<geom name="outer_e_c" type="box" size="0.25 {hy+0.5:.2f} 1.80" pos="{hx+0.25:.2f} 0 1.80" group="3"/>')

    # Low rustic timber split-rail perimeter border logs around West, East, and North clearing edge
    parts.append(f'<geom name="edge_n_log" type="cylinder" size="0.085 {hx+0.15:.2f}" pos="0 {hy+0.08:.2f} 0.085" euler="0 1.5708 0" material="rough_wood" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="edge_w_log" type="cylinder" size="0.085 {hy+0.15:.2f}" pos="{-hx-0.08:.2f} 0 0.085" euler="1.5708 0 0" material="rough_wood" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="edge_e_log" type="cylinder" size="0.085 {hy+0.15:.2f}" pos="{hx+0.08:.2f} 0 0.085" euler="1.5708 0 0" material="rough_wood" contype="0" conaffinity="0"/>')

    # North Timber Crib / Sawbuck Backing Rail behind the 3 cut logs (0.34 m behind log centers!)
    hcx, hcy = layout["harvest_crib"]["pos"]
    parts.append(f'<geom name="crib_rail_c" type="box" size="1.45 0.11 0.20" pos="{hcx:.3f} {hcy+0.44:.3f} 0.20" group="3"/>')
    parts.append(f'<geom name="crib_beam_b" type="cylinder" size="0.075 1.48" pos="{hcx:.3f} {hcy+0.45:.3f} 0.10" euler="0 1.5708 0" material="brown_planks" contype="0" conaffinity="0"/>')
    parts.append(f'<geom name="crib_beam_t" type="cylinder" size="0.072 1.48" pos="{hcx:.3f} {hcy+0.45:.3f} 0.26" euler="0 1.5708 0" material="rough_wood" contype="0" conaffinity="0"/>')
    for ci, cdx in enumerate((-1.32, -0.44, 0.44, 1.32)):
        parts.append(f'<geom name="crib_stake_{ci}" type="cylinder" size="0.048 0.24" pos="{hcx+cdx:.3f} {hcy+0.45:.3f} 0.24" material="rough_wood" contype="0" conaffinity="0"/>')

    # Mossy Boulder Outcrop & Fallen Deadfall Ridge (solid LOS occluder between Central Trail & Stealth Corridor!)
    rg = layout["ridge"]
    rx, ry = rg["pos"]
    rhx, rhy = rg["half"]
    parts.append(f'<geom name="ridge_c" type="box" size="{rhx:.3f} {rhy:.3f} 0.80" pos="{rx:.3f} {ry:.3f} 0.80" group="3"/>')
    # Sculpted overlapping mossy boulders + fallen moss-draped pine deadfall trunk along the ridge
    boulder_specs = [
        (0.00, -rhy * 0.72, 0.34, 0.32, 0.40, 0.36),
        (0.03, -rhy * 0.26, 0.44, 0.34, 0.42, 0.46),
        (-0.02, rhy * 0.22, 0.48, 0.36, 0.44, 0.50),
        (0.02, rhy * 0.72, 0.36, 0.32, 0.38, 0.38),
    ]
    for bi, (dx, dy, cz, sx, sy, sz) in enumerate(boulder_specs):
        parts.append(
            f'<geom name="ridge_rock_{bi}" type="ellipsoid" size="{sx:.3f} {sy:.3f} {sz:.3f}" '
            f'pos="{rx+dx:.3f} {ry+dy:.3f} {cz:.3f}" material="lichen_rock" contype="0" conaffinity="0"/>'
        )
    # Fallen mossy pine trunk resting atop the boulders
    parts.append(
        f'<geom name="ridge_deadfall" type="cylinder" size="0.145 {rhy*0.95:.3f}" '
        f'pos="{rx:.3f} {ry:.3f} 0.84" euler="1.5708 0.04 0" material="rough_wood" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="ridge_deadfall_cap_n" type="cylinder" size="0.140 0.012" '
        f'pos="{rx:.3f} {ry+rhy*0.95:.3f} 0.84" euler="1.5708 0.04 0" material="log_endgrain" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="ridge_deadfall_cap_s" type="cylinder" size="0.140 0.012" '
        f'pos="{rx:.3f} {ry-rhy*0.95:.3f} 0.84" euler="1.5708 0.04 0" material="log_endgrain" contype="0" conaffinity="0"/>'
    )
    # Low evergreen fern tufts along the ridge base
    for fi, fdy in enumerate((-rhy * 0.55, 0.0, rhy * 0.55)):
        parts.append(
            f'<geom name="ridge_fern_{fi}" type="ellipsoid" size="0.34 0.24 0.14" '
            f'pos="{rx+0.12*int(layout["stealth_side"]):.3f} {ry+fdy:.3f} 0.12" material="pine_foliage" contype="0" conaffinity="0"/>'
        )

    # Decorative mossy corner boulders inside outer open edge
    for bd in layout["boulders"]:
        name = bd["name"]
        bx, by = bd["pos"]
        bhx, bhy = bd["half"]
        yaw = float(bd["yaw"])
        cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)
        parts.append(f"""
    <body name="{name}" pos="{bx:.3f} {by:.3f} 0.0" quat="{cq:.6f} 0 0 {sq:.6f}">
      <geom name="{name}_c" type="box" size="{bhx:.3f} {bhy:.3f} 0.28" pos="0 0 0.28" group="3"/>
      <geom name="{name}_v1" type="ellipsoid" size="{bhx+0.04:.3f} {bhy+0.02:.3f} 0.24" pos="-0.03 0.02 0.20" material="lichen_rock" contype="0" conaffinity="0"/>
      <geom name="{name}_v2" type="ellipsoid" size="{bhx*0.72:.3f} {bhy*0.74:.3f} 0.21" pos="0.12 -0.07 0.28" material="rock_surface" contype="0" conaffinity="0"/>
      <geom name="{name}_v3" type="ellipsoid" size="{bhx*0.52:.3f} {bhy*0.48:.3f} 0.16" pos="-0.14 -0.10 0.14" material="lichen_rock" contype="0" conaffinity="0"/>
      <geom name="{name}_fern" type="ellipsoid" size="0.22 0.18 0.10" pos="0.18 0.16 0.08" material="pine_foliage_dark" contype="0" conaffinity="0"/>
    </body>""")

    # Surrounding Pacific-Northwest Pine Treeline outside the playable clearing (N, W, E only so South camera stays clear!)
    rng = random.Random(int(layout["seed"]) * 97 + 19)
    tree_spots: list[tuple[float, float]] = []
    for tx in np.linspace(-hx - 1.4, hx + 1.4, 13):
        tree_spots.append((float(tx) + rng.uniform(-0.20, 0.20), hy + rng.uniform(0.65, 1.35)))
    for tx in np.linspace(-hx - 2.2, hx + 2.2, 13):
        tree_spots.append((float(tx) + rng.uniform(-0.25, 0.25), hy + rng.uniform(1.85, 2.70)))
    for ty in np.linspace(-hy + 0.3, hy + 0.5, 9):
        tree_spots.append((-hx - rng.uniform(0.65, 1.25), float(ty) + rng.uniform(-0.18, 0.18)))
        tree_spots.append((hx + rng.uniform(0.65, 1.25), float(ty) + rng.uniform(-0.18, 0.18)))
    for ty in np.linspace(-hy + 0.5, hy + 1.5, 7):
        tree_spots.append((-hx - rng.uniform(1.75, 2.45), float(ty) + rng.uniform(-0.22, 0.22)))
        tree_spots.append((hx + rng.uniform(1.75, 2.45), float(ty) + rng.uniform(-0.22, 0.22)))

    for ti, (tx, ty) in enumerate(tree_spots):
        th = rng.uniform(2.5, 3.8)
        rad = rng.uniform(0.11, 0.16)
        parts.append(
            f'<geom name="pine_trunk_{ti}" type="cylinder" size="{rad:.3f} {th*0.44:.3f}" '
            f'pos="{tx:.3f} {ty:.3f} {th*0.44:.3f}" material="bark_brown" contype="0" conaffinity="0"/>'
        )
        tiers = (
            (0.42, 0.68, 0.26, "pine_foliage_dark"),
            (0.56, 0.56, 0.25, "pine_foliage"),
            (0.70, 0.44, 0.24, "pine_foliage_dark"),
            (0.83, 0.30, 0.22, "pine_foliage"),
            (0.95, 0.16, 0.20, "pine_foliage_dark"),
        )
        for tier, (zfrac, r_cone, h_cone, fmat) in enumerate(tiers):
            parts.append(
                f'<geom name="pine_crown_{ti}_{tier}" type="ellipsoid" size="{r_cone:.3f} {r_cone:.3f} {h_cone:.3f}" '
                f'pos="{tx:.3f} {ty:.3f} {th*zfrac:.3f}" material="{fmat}" contype="0" conaffinity="0"/>'
            )

    return "\n    ".join(parts)


def _build_forest_raider_xml() -> str:
    """Original Forest Raider / Scout patrolling the open central clearing trail."""
    return """
    <body name="forest_raider" pos="0 0 0">
      <joint name="raider_x" type="slide" axis="1 0 0" damping="18"/>
      <joint name="raider_y" type="slide" axis="0 1 0" damping="18"/>
      <joint name="raider_yaw" type="hinge" axis="0 0 1" damping="5.0"/>
      <inertial pos="0 0 0.42" mass="48.0" diaginertia="2.0 2.0 2.0"/>
      <!-- Real rigid collision cylinder -->
      <geom name="raider_body_c" type="cylinder" size="0.28 0.46" pos="0 0 0.48" group="3" friction="0.6 0.01 0.001"/>
      <!-- Translucent ground ambush radius ring (visual only) -->
      <geom name="raider_hazard_ring" type="cylinder" size="0.86 0.003" pos="0 0 0.007" material="raider_ring_patrol" contype="0" conaffinity="0"/>
      <!-- Original stylized Woodland Raider / Scout assembly (ash-stained pelt, crimson war-paint mask, carved club) -->
      <geom name="raider_boot_l" type="capsule" fromto="0 0.11 0.06 0 0.11 0.28" size="0.072" material="leather_dark" contype="0" conaffinity="0"/>
      <geom name="raider_boot_r" type="capsule" fromto="0 -0.11 0.06 0 -0.11 0.28" size="0.072" material="leather_dark" contype="0" conaffinity="0"/>
      <geom name="raider_torso" type="capsule" fromto="0 0 0.34 0 0 0.68" size="0.185" material="raider_tunic" contype="0" conaffinity="0"/>
      <geom name="raider_belt" type="cylinder" size="0.196 0.040" pos="0 0 0.41" material="leather_dark" contype="0" conaffinity="0"/>
      <geom name="raider_strap_a" type="capsule" fromto="0.02 -0.16 0.72 0.02 0.15 0.42" size="0.026" material="bone_ivory" contype="0" conaffinity="0"/>
      <geom name="raider_strap_b" type="capsule" fromto="0.02 0.16 0.72 0.02 -0.15 0.42" size="0.026" material="bone_ivory" contype="0" conaffinity="0"/>
      <geom name="raider_pauldron_l" type="ellipsoid" size="0.095 0.105 0.072" pos="0 0.21 0.68" material="leather_dark" contype="0" conaffinity="0"/>
      <geom name="raider_pauldron_r" type="ellipsoid" size="0.095 0.105 0.072" pos="0 -0.21 0.68" material="leather_dark" contype="0" conaffinity="0"/>
      <geom name="raider_head" type="sphere" size="0.150" pos="0.02 0 0.88" material="raider_skin" contype="0" conaffinity="0"/>
      <geom name="raider_hood" type="ellipsoid" size="0.155 0.155 0.095" pos="-0.02 0 0.96" material="leather_dark" contype="0" conaffinity="0"/>
      <geom name="raider_mask" type="box" size="0.055 0.120 0.068" pos="0.138 0 0.87" material="raider_crimson" contype="0" conaffinity="0"/>
      <geom name="raider_horn_l" type="capsule" fromto="0.02 0.08 1.00 0.06 0.17 1.12" size="0.018" material="bone_ivory" contype="0" conaffinity="0"/>
      <geom name="raider_horn_r" type="capsule" fromto="0.02 -0.08 1.00 0.06 -0.17 1.12" size="0.018" material="bone_ivory" contype="0" conaffinity="0"/>
      <!-- Scout arms + carved woodland timber club -->
      <geom name="raider_arm_l" type="capsule" fromto="0.02 0.21 0.64 0.20 0.20 0.50" size="0.050" material="raider_skin" contype="0" conaffinity="0"/>
      <geom name="raider_arm_r" type="capsule" fromto="0.02 -0.21 0.64 0.22 -0.20 0.54" size="0.050" material="raider_skin" contype="0" conaffinity="0"/>
      <geom name="raider_club" type="capsule" fromto="0.22 -0.21 0.36 0.30 -0.21 0.88" size="0.032" material="bark_brown" contype="0" conaffinity="0"/>
      <geom name="raider_club_head" type="ellipsoid" size="0.055 0.055 0.075" pos="0.31 -0.21 0.90" material="rusty_iron" contype="0" conaffinity="0"/>
      <!-- Overhead alertness totem beacon (amber patrol -> bright crimson ambush sprint) -->
      <geom name="raider_beacon" type="sphere" size="0.068" pos="0 0 1.22" material="raider_beacon_patrol" contype="0" conaffinity="0"/>
      <site name="raider_eye" pos="0.16 0 0.89" size="0.01" rgba="1 0.2 0.1 0"/>
    </body>"""


def build_model(layout: dict) -> mujoco.MjModel:
    """Compile the full MuJoCo MjModel for `layout` using flat-basename in-memory assets."""
    panda = _load_panda_sections()
    assets: dict[str, bytes] = {}
    assets.update(_load_static_assets())
    assets["forest_floor.png"] = _make_forest_floor_png(layout)

    main_cam_pos = (0.0, -8.05, 6.55)
    main_cam_tgt = (0.0, 0.05, 0.35)
    main_xyaxes = _camera_xyaxes(main_cam_pos, main_cam_tgt)

    hero_pos = (1.85 * int(layout["stealth_side"]), -3.35, 2.35)
    hero_tgt = (0.0, 0.45, 0.40)
    hero_xyaxes = _camera_xyaxes(hero_pos, hero_tgt)

    sun_az = math.radians(layout.get("lighting", {}).get("sun_azimuth_deg", 14.0))
    wt = float(layout.get("lighting", {}).get("warm_tint", 0.5))
    sun_dir = f"{math.sin(sun_az)*0.48:.3f} {math.cos(sun_az)*0.40:.3f} -0.78"
    sun_diff = f"{0.58 + 0.05*wt:.3f} {0.53 + 0.03*wt:.3f} {0.44 - 0.02*wt:.3f}"

    fx, fy = layout["campfire"]["pos"]

    saplings_xml = "\n".join(_build_sapling_xml(s) for s in layout["saplings"])
    logs_xml = "\n".join(_build_log_xml(lg) for lg in layout["logs"])
    shelter_xml = _build_shelter_and_gate_xml(layout)
    env_xml = _build_forest_environment_xml(layout)
    raider_xml = _build_forest_raider_xml()

    xml = f"""<mujoco model="sons_of_the_forest_log_shelter">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="0.002" integrator="implicitfast" cone="elliptic" impratio="10"/>

  <statistic extent="8.2" center="0 0 0.7"/>

  <visual>
    <global offwidth="1280" offheight="720" azimuth="90" elevation="-38"/>
    <quality shadowsize="4096"/>
    <headlight ambient="0.22 0.23 0.21" diffuse="0.11 0.11 0.10" specular="0.02 0.02 0.02"/>
    <map fogstart="16" fogend="44" znear="0.03" zfar="55" shadowclip="1.2" shadowscale="0.7"/>
    <rgba haze="0.34 0.42 0.46 1"/>
  </visual>

  <default>
    {panda["default"]}
  </default>

  <asset>
    {panda["asset"]}
    <!-- Crisp Pacific-Northwest woodland afternoon skybox -->
    <texture name="skybox" type="skybox" builtin="gradient" rgb1="0.26 0.39 0.52" rgb2="0.58 0.66 0.72" width="256" height="256"/>

    <!-- Forest clearing textures (Poly Haven CC0 + original procedural PNGs, flat basenames) -->
    <texture name="tex_forest_floor" type="2d" file="forest_floor.png"/>
    <texture name="tex_rough_wood" type="2d" file="rough_wood_diff_1k.png"/>
    <texture name="tex_brown_planks" type="2d" file="brown_planks_03_diff_1k.png"/>
    <texture name="tex_lichen_rock" type="2d" file="lichen_rock_diff_1k.png"/>
    <texture name="tex_rock_surface" type="2d" file="rock_surface_diff_1k.png"/>
    <texture name="tex_rusty_metal" type="2d" file="rusty_metal_02_diff_1k.png"/>
    <texture name="tex_log_endgrain" type="2d" file="tex_log_endgrain.png"/>
    <texture name="tex_pine_foliage" type="2d" file="tex_pine_foliage.png"/>
    <texture name="tex_bark_notch" type="2d" file="tex_bark_notch.png"/>

    <material name="mat_forest_floor" texture="tex_forest_floor" texrepeat="1 1" texuniform="false" specular="0.04" shininess="0.08"/>
    <material name="rough_wood" texture="tex_rough_wood" texrepeat="1.2 1.2" texuniform="true" specular="0.05" shininess="0.08"/>
    <material name="bark_brown" texture="tex_rough_wood" rgba="0.72 0.52 0.36 1" texrepeat="1.2 1.2" texuniform="true" specular="0.04" shininess="0.08"/>
    <material name="brown_planks" texture="tex_brown_planks" texrepeat="1.2 1.2" texuniform="true" specular="0.05" shininess="0.08"/>
    <material name="lichen_rock" texture="tex_lichen_rock" texrepeat="1.2 1.2" texuniform="true" specular="0.06" shininess="0.10"/>
    <material name="rock_surface" texture="tex_rock_surface" texrepeat="1.5 1.5" texuniform="true" specular="0.06" shininess="0.10"/>
    <material name="rusty_iron" texture="tex_rusty_metal" texrepeat="1.0 1.0" texuniform="true" specular="0.24" shininess="0.30"/>
    <material name="log_endgrain" texture="tex_log_endgrain" texrepeat="1 1" texuniform="false" specular="0.04" shininess="0.08"/>
    <material name="pine_foliage" texture="tex_pine_foliage" texrepeat="2 2" texuniform="false" specular="0.03" shininess="0.06"/>
    <material name="pine_foliage_dark" texture="tex_pine_foliage" rgba="0.74 0.80 0.72 1" texrepeat="2 2" texuniform="false" specular="0.03" shininess="0.06"/>
    <material name="bark_notch" texture="tex_bark_notch" texrepeat="1 1" texuniform="false" specular="0.04" shininess="0.08"/>

    <!-- Forest shelter, campfire & status indicator materials -->
    <material name="safety_amber" rgba="0.86 0.54 0.14 1" specular="0.08" shininess="0.14"/>
    <material name="forest_emerald" rgba="0.16 0.60 0.30 1" specular="0.06" shininess="0.12"/>
    <material name="bay_sill_open" rgba="0.76 0.44 0.18 0.85" specular="0.04" shininess="0.08"/>
    <material name="bay_sill_done" rgba="0.16 0.72 0.34 0.92" emission="0.15" specular="0.08" shininess="0.12"/>
    <material name="led_unbuilt" rgba="0.96 0.22 0.16 1" emission="0.88"/>
    <material name="led_done" rgba="0.14 0.94 0.40 1" emission="0.95"/>
    <material name="charred_wood" rgba="0.14 0.12 0.11 1" specular="0.04" shininess="0.08"/>
    <material name="campfire_ember" rgba="0.98 0.38 0.08 1" emission="0.92"/>
    <material name="campfire_flame" rgba="1.00 0.68 0.14 0.90" emission="0.98"/>

    <!-- Forest Raider materials -->
    <material name="leather_dark" rgba="0.18 0.14 0.11 1" specular="0.06" shininess="0.10"/>
    <material name="raider_tunic" rgba="0.28 0.20 0.16 1" specular="0.08" shininess="0.12"/>
    <material name="raider_skin" rgba="0.52 0.39 0.30 1" specular="0.08" shininess="0.12"/>
    <material name="raider_crimson" rgba="0.82 0.14 0.12 1" specular="0.12" shininess="0.18"/>
    <material name="bone_ivory" rgba="0.84 0.79 0.68 1" specular="0.10" shininess="0.16"/>
    <material name="raider_ring_patrol" rgba="0.90 0.22 0.16 0.26" specular="0.0" shininess="0.0"/>
    <material name="raider_ring_alert" rgba="1.00 0.10 0.10 0.48" emission="0.38" specular="0.0" shininess="0.0"/>
    <material name="raider_beacon_patrol" rgba="0.98 0.66 0.12 1" emission="0.84"/>
    <material name="raider_beacon_alert" rgba="1.00 0.10 0.10 1" emission="1.00"/>

    <!-- Forestry Rover wheeled Panda base materials -->
    <material name="rover_olive" rgba="0.24 0.36 0.24 1" specular="0.22" shininess="0.30"/>
    <material name="rover_steel" rgba="0.68 0.72 0.75 1" specular="0.38" shininess="0.46"/>
    <material name="rover_dark" rgba="0.18 0.20 0.22 1" specular="0.24" shininess="0.32"/>
    <material name="rubber_wheel" rgba="0.10 0.10 0.11 1" specular="0.05" shininess="0.08"/>
  </asset>

  <worldbody>
    <!-- Sunlit late-afternoon woodland key light + cool forest canopy fill + warm campfire glow -->
    <light name="forest_sun" directional="true" pos="-2.5 -4.8 10.0" dir="{sun_dir}" diffuse="{sun_diff}" specular="0.16 0.14 0.11" castshadow="true"/>
    <light name="canopy_fill_n" directional="false" pos="0.0 2.8 4.8" dir="0 -0.1 -1" cutoff="125" exponent="0.8" diffuse="0.16 0.18 0.17" specular="0.03 0.03 0.03" attenuation="0.01 0.008 0.002" castshadow="false"/>
    <light name="canopy_fill_s" directional="false" pos="0.0 -2.8 4.6" dir="0 0.1 -1" cutoff="125" exponent="0.8" diffuse="0.16 0.16 0.15" specular="0.03 0.03 0.03" attenuation="0.01 0.008 0.002" castshadow="false"/>
    <light name="campfire_glow" directional="false" pos="{fx:.3f} {fy:.3f} 0.55" dir="0 0 -1" cutoff="150" exponent="0.5" diffuse="0.42 0.22 0.08" specular="0.08 0.04 0.01" attenuation="0.15 0.12 0.05" castshadow="false"/>

    <!-- Cameras -->
    <camera name="main_cam" pos="{main_cam_pos[0]:.3f} {main_cam_pos[1]:.3f} {main_cam_pos[2]:.3f}" xyaxes="{main_xyaxes}" fovy="46"/>
    <camera name="hero_cam" pos="{hero_pos[0]:.3f} {hero_pos[1]:.3f} {hero_pos[2]:.3f}" xyaxes="{hero_xyaxes}" fovy="46"/>

    <!-- Flush sunlit mossy forest clearing ground slab (zero Z-fighting) -->
    <geom name="forest_ground_c" type="box" size="{ARENA_HALF_X+3.0:.2f} {ARENA_HALF_Y+3.0:.2f} 0.05" pos="0 0 -0.05" group="3" friction="0.92 0.01 0.001"/>
    <geom name="forest_outer_v" type="box" size="{ARENA_HALF_X+12.0:.2f} {ARENA_HALF_Y+12.0:.2f} 0.04" pos="0 0 -0.045" material="pine_foliage_dark" contype="0" conaffinity="0"/>
    <geom name="forest_ground_v" type="box" size="{ARENA_HALF_X:.2f} {ARENA_HALF_Y:.2f} 0.05" pos="0 0 -0.05" material="mat_forest_floor" contype="0" conaffinity="0"/>

    {env_xml}
    {shelter_xml}
    {saplings_xml}
    {logs_xml}
    {raider_xml}

    <!-- Real Franka Emika Panda mounted on a 0.50 m x 0.50 m Olive Forestry Wheeled Rover Base -->
    <body name="robot_base" pos="0 0 0">
      <joint name="base_x" type="slide" axis="1 0 0" damping="14"/>
      <joint name="base_y" type="slide" axis="0 1 0" damping="14"/>
      <joint name="base_yaw" type="hinge" axis="0 0 1" damping="4.5"/>
      <inertial pos="0 0 0.12" mass="34.0" diaginertia="1.3 1.3 1.9"/>
      <geom name="base_chassis_c" type="box" size="0.25 0.25 0.105" pos="0 0 0.135" group="3" friction="0.5 0.01 0.001"/>
      <geom name="base_deck_v" type="box" size="0.25 0.25 0.085" pos="0 0 0.155" material="rover_olive" contype="0" conaffinity="0"/>
      <geom name="base_bumper_f" type="box" size="0.025 0.24 0.045" pos="0.255 0 0.115" material="safety_amber" contype="0" conaffinity="0"/>
      <geom name="base_bumper_b" type="box" size="0.025 0.24 0.045" pos="-0.255 0 0.115" material="rover_steel" contype="0" conaffinity="0"/>
      <geom name="base_trim_l" type="box" size="0.23 0.015 0.032" pos="0 0.252 0.175" material="safety_amber" contype="0" conaffinity="0"/>
      <geom name="base_trim_r" type="box" size="0.23 0.015 0.032" pos="0 -0.252 0.175" material="safety_amber" contype="0" conaffinity="0"/>
      <geom name="base_pedestal" type="cylinder" size="0.115 0.022" pos="0 0 0.24" material="rover_steel" contype="0" conaffinity="0"/>
      <geom name="base_battery" type="box" size="0.075 0.15 0.055" pos="-0.165 0 0.265" material="rover_dark" contype="0" conaffinity="0"/>
      <geom name="wheel_fl" type="cylinder" size="0.068 0.028" pos=" 0.17  0.23 0.068" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="wheel_fr" type="cylinder" size="0.068 0.028" pos=" 0.17 -0.23 0.068" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="wheel_bl" type="cylinder" size="0.068 0.028" pos="-0.17  0.23 0.068" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
      <geom name="wheel_br" type="cylinder" size="0.068 0.028" pos="-0.17 -0.23 0.068" euler="1.5708 0 0" material="rubber_wheel" contype="0" conaffinity="0"/>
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
    <velocity name="act_raider_x" joint="raider_x" kv="240" forcerange="-320 320"/>
    <velocity name="act_raider_y" joint="raider_y" kv="240" forcerange="-320 320"/>
    <velocity name="act_raider_yaw" joint="raider_yaw" kv="55" forcerange="-90 90"/>
    {panda["actuator"]}
  </actuator>

  <contact>
    {panda["contact"]}
    <exclude body1="robot_base" body2="link0"/>
  </contact>
</mujoco>"""

    return mujoco.MjModel.from_xml_string(xml, assets)
