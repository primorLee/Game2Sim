"""Sunlit late-afternoon / pre-dusk Minecraft-inspired survival clearing in MuJoCo 4.2.0.

Loads the real Franka Emika Panda from `env/panda/{panda.xml,panda_assets.zip}`,
7 CC0 Poly Haven 1K textures from `env/textures/`, and 3 original procedural
textures generated in-memory (`proc_meadow_grass.png`, `proc_cobble_path.png`,
`proc_bench_top.png`) via `MjModel.from_xml_string(xml, assets=...)` with flat
basenames ONLY. Zero assets from Minecraft are used.
"""

from __future__ import annotations

import io
import math
import pathlib
import xml.etree.ElementTree as ET
import zipfile

import mujoco
import numpy as np
from PIL import Image

from env.layout import (
    ARENA_HALF_X,
    ARENA_HALF_Y,
    BENCH_DOOR_CRADLE_LOCAL,
    BENCH_JIG_0_LOCAL,
    BENCH_JIG_1_LOCAL,
    BENCH_LEVER_LEN,
    BENCH_LEVER_LOCAL,
    DOOR_HANDLE_R,
    DOOR_HANDLE_Z,
    DOOR_HINGE_LOCAL,
    DOOR_LEAF_LEN,
    EAST_WALL_X,
    NORTH_WALL_Y,
)

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent
PANDA_DIR = TASK_DIR / "env" / "panda"
TEXTURES_DIR = TASK_DIR / "env" / "textures"

TEXTURE_FILES = (
    "brown_planks_03_diff_1k.jpg",
    "rough_wood_diff_1k.jpg",
    "wood_table_worn_diff_1k.jpg",
    "rock_surface_diff_1k.jpg",
    "lichen_rock_diff_1k.jpg",
    "metal_plate_02_diff_1k.jpg",
    "rusty_metal_02_diff_1k.jpg",
)

_ASSET_CACHE: dict[str, bytes] | None = None
_PANDA_SECTIONS: dict[str, str] | None = None


def _make_procedural_textures() -> dict[str, bytes]:
    """Generate 3 original voxel-inspired survival textures purely in code (Apache-2.0)."""
    out: dict[str, bytes] = {}
    rng = np.random.default_rng(20270102)

    # 1. Organic survival meadow grass with subtle square-tuft modulation (512x512)
    grid = 32
    base = np.zeros((grid, grid, 3), dtype=np.float32)
    base[:, :, 0] = rng.uniform(70, 96, (grid, grid))
    base[:, :, 1] = rng.uniform(106, 134, (grid, grid))
    base[:, :, 2] = rng.uniform(46, 66, (grid, grid))
    # Subtle earthy soil & sunlit clover speckles
    dirt_mask = rng.random((grid, grid)) < 0.09
    base[dirt_mask] = np.array([104.0, 92.0, 62.0])
    clover_mask = rng.random((grid, grid)) < 0.08
    base[clover_mask] = np.array([96.0, 142.0, 58.0])
    img_g = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).resize((512, 512), Image.Resampling.NEAREST)
    arr_g = np.asarray(img_g, dtype=np.float32)
    fine = rng.normal(0.0, 6.5, arr_g.shape)
    arr_g = np.clip(arr_g + fine, 0, 255).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(arr_g).save(buf, format="PNG")
    out["proc_meadow_grass.png"] = buf.getvalue()

    # 2. Dressed cobblestone walkway & shelter foundation paving (512x512)
    cob = np.full((512, 512, 3), [74, 72, 68], dtype=np.uint8)
    tile_h, tile_w = 64, 64
    for r in range(0, 512, tile_h):
        off = 32 if (r // tile_h) % 2 == 1 else 0
        for c in range(-32, 512, tile_w):
            x0, y0 = max(0, c + off + 3), r + 3
            x1, y1 = min(512, c + off + tile_w - 3), min(512, r + tile_h - 3)
            if x1 > x0 and y1 > y0:
                v = int(rng.integers(108, 152))
                moss = rng.random() < 0.16
                col = np.array([v - 10, v + 8, v - 14] if moss else [v + 2, v, v - 4], dtype=np.float32)
                patch = col + rng.normal(0.0, 7.0, (y1 - y0, x1 - x0, 3))
                cob[y0:y1, x0:x1] = np.clip(patch, 0, 255).astype(np.uint8)
    buf2 = io.BytesIO()
    Image.fromarray(cob).save(buf2, format="PNG")
    out["proc_cobble_path.png"] = buf2.getvalue()

    # 3. Oak Crafting Bench carpenter's layout grid top (512x512)
    top = np.zeros((512, 512, 3), dtype=np.float32)
    top[:, :, 0] = 172.0
    top[:, :, 1] = 124.0
    top[:, :, 2] = 74.0
    # Wood plank grain stripes
    for y in range(512):
        stripe = 8.0 * math.sin(y * 0.17) + rng.normal(0.0, 3.0)
        top[y, :, :] += stripe
    # Dark outer border & crisp high-contrast 3x3 carpentry scribe grid
    bdr = 30
    top[:bdr, :, :] *= 0.44
    top[-bdr:, :, :] *= 0.44
    top[:, :bdr, :] *= 0.44
    top[:, -bdr:, :] *= 0.44
    inner = 512 - 2 * bdr
    for k in range(4):
        pos = bdr + int(round(k * inner / 3.0))
        top[max(0, pos - 7) : min(512, pos + 7), bdr : 512 - bdr, :] *= 0.24
        top[bdr : 512 - bdr, max(0, pos - 7) : min(512, pos + 7), :] *= 0.24
    buf3 = io.BytesIO()
    Image.fromarray(np.clip(top, 0, 255).astype(np.uint8)).save(buf3, format="PNG")
    out["proc_bench_top.png"] = buf3.getvalue()

    return out


def _load_assets() -> dict[str, bytes]:
    """Load Panda meshes, CC0 Poly Haven textures, and procedural PNGs with flat basenames ONLY."""
    global _ASSET_CACHE
    if _ASSET_CACHE is not None:
        return _ASSET_CACHE
    assets: dict[str, bytes] = {}
    with zipfile.ZipFile(PANDA_DIR / "panda_assets.zip", "r") as zf:
        for info in zf.infolist():
            if not info.is_dir():
                base = pathlib.Path(info.filename).name
                assets[base] = zf.read(info.filename)
    for fname in TEXTURE_FILES:
        fpath = TEXTURES_DIR / fname
        if fpath.is_file():
            buf = io.BytesIO()
            with Image.open(fpath) as im:
                im.convert("RGB").resize((1024, 1024), Image.Resampling.LANCZOS).save(buf, format="PNG")
            assets[fpath.stem + ".png"] = buf.getvalue()
    assets.update(_make_procedural_textures())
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
                    "pos": "0.0 0.090 0.010",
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


def _build_log_xml(name: str, pos: tuple[float, float, float], yaw: float, mass: float = 0.68) -> str:
    """Hewn oak timber log block assembly with stable flat foot and top parallel grasp handle."""
    px, py, pz = pos
    cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)
    return f"""
    <body name="{name}" pos="{px:.3f} {py:.3f} {pz:.3f}" quat="{cq:.6f} 0 0 {sq:.6f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 0.145" mass="{mass:.2f}" diaginertia="0.0115 0.0082 0.0082"/>
      <!-- Convex collision primitives (group 3 hidden from renderer) -->
      <geom name="{name}_foot_c" type="box" size="0.085 0.175 0.012" pos="0 0 0.012" group="3" friction="0.95 0.01 0.001"/>
      <geom name="{name}_slab_c" type="box" size="0.028 0.172 0.155" pos="0 0 0.179" group="3" friction="0.88 0.01 0.001"/>
      <geom name="{name}_post_l_c" type="box" size="0.016 0.014 0.036" pos="0 -0.078 0.376" group="3"/>
      <geom name="{name}_post_r_c" type="box" size="0.016 0.014 0.036" pos="0  0.078 0.376" group="3"/>
      <geom name="{name}_handle_c" type="box" size="0.018 0.072 0.022" pos="0 0 0.415" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>
      <!-- Layered voxel-inspired oak timber log visual assembly -->
      <geom name="{name}_v_foot" type="box" size="0.084 0.174 0.012" pos="0 0 0.012" material="oak_bark" contype="0" conaffinity="0"/>
      <geom name="{name}_v_core" type="box" size="0.027 0.168 0.152" pos="0 0 0.179" material="oak_planks" contype="0" conaffinity="0"/>
      <geom name="{name}_v_log_b" type="box" size="0.034 0.174 0.036" pos="0 0 0.064" material="oak_bark" contype="0" conaffinity="0"/>
      <geom name="{name}_v_log_m" type="box" size="0.034 0.174 0.036" pos="0 0 0.179" material="oak_bark" contype="0" conaffinity="0"/>
      <geom name="{name}_v_log_t" type="box" size="0.034 0.174 0.036" pos="0 0 0.294" material="oak_bark" contype="0" conaffinity="0"/>
      <geom name="{name}_v_end_l" type="box" size="0.035 0.016 0.154" pos="0 -0.164 0.179" material="oak_heartwood" contype="0" conaffinity="0"/>
      <geom name="{name}_v_end_r" type="box" size="0.035 0.016 0.154" pos="0  0.164 0.179" material="oak_heartwood" contype="0" conaffinity="0"/>
      <geom name="{name}_v_band_l" type="box" size="0.036 0.015 0.156" pos="0 -0.095 0.179" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_v_band_r" type="box" size="0.036 0.015 0.156" pos="0  0.095 0.179" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_l" type="box" size="0.015 0.014 0.035" pos="0 -0.078 0.374" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_r" type="box" size="0.015 0.014 0.035" pos="0  0.078 0.374" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_v_handle" type="box" size="0.018 0.088 0.018" pos="0 0 0.415" material="amber_grip" contype="0" conaffinity="0"/>
      <site name="{name}_handle" pos="0 0 0.415" size="0.008" rgba="0.2 1 0.2 0"/>
    </body>"""


def _build_wooden_door_xml(park_pos: tuple[float, float, float]) -> str:
    """Crafted oak Wooden Door free body (spawns onto Crafting Bench cradle on door_crafted)."""
    px, py, pz = park_pos
    return f"""
    <body name="wooden_door" pos="{px:.3f} {py:.3f} {pz:.3f}" quat="1 0 0 0">
      <freejoint name="wooden_door_free"/>
      <inertial pos="0 0 0.155" mass="0.76" diaginertia="0.013 0.009 0.009"/>
      <geom name="wooden_door_foot_c" type="box" size="0.078 0.180 0.012" pos="0 0 0.012" group="3" friction="0.95 0.01 0.001"/>
      <geom name="wooden_door_slab_c" type="box" size="0.022 0.185 0.160" pos="0 0 0.184" group="3" friction="0.88 0.01 0.001"/>
      <geom name="wooden_door_post_l_c" type="box" size="0.016 0.014 0.034" pos="0 -0.076 0.376" group="3"/>
      <geom name="wooden_door_post_r_c" type="box" size="0.016 0.014 0.034" pos="0  0.076 0.376" group="3"/>
      <geom name="wooden_door_handle_c" type="box" size="0.018 0.072 0.022" pos="0 0 0.415" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>
      <!-- Detailed framed oak Wooden Door visuals with iron hinge straps, lattice window & brass knob -->
      <geom name="wooden_door_v_foot" type="box" size="0.076 0.178 0.012" pos="0 0 0.012" material="oak_bark" contype="0" conaffinity="0"/>
      <geom name="wooden_door_v_slab" type="box" size="0.020 0.180 0.156" pos="0 0 0.184" material="oak_planks" contype="0" conaffinity="0"/>
      <geom name="wooden_door_v_stile_l" type="box" size="0.026 0.030 0.160" pos="0 -0.158 0.184" material="oak_heartwood" contype="0" conaffinity="0"/>
      <geom name="wooden_door_v_stile_r" type="box" size="0.026 0.030 0.160" pos="0  0.158 0.184" material="oak_heartwood" contype="0" conaffinity="0"/>
      <geom name="wooden_door_v_rail_b" type="box" size="0.026 0.184 0.026" pos="0 0 0.044" material="oak_heartwood" contype="0" conaffinity="0"/>
      <geom name="wooden_door_v_rail_m" type="box" size="0.026 0.184 0.022" pos="0 0 0.200" material="oak_heartwood" contype="0" conaffinity="0"/>
      <geom name="wooden_door_v_rail_t" type="box" size="0.026 0.184 0.026" pos="0 0 0.326" material="oak_heartwood" contype="0" conaffinity="0"/>
      <geom name="wooden_door_v_win_bg" type="box" size="0.023 0.095 0.042" pos="0 0 0.264" material="door_window_dark" contype="0" conaffinity="0"/>
      <geom name="wooden_door_v_win_bar" type="box" size="0.025 0.012 0.044" pos="0 0 0.264" material="oak_heartwood" contype="0" conaffinity="0"/>
      <geom name="wooden_door_v_hinge_1" type="box" size="0.028 0.068 0.016" pos="0 0.118 0.112" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="wooden_door_v_hinge_2" type="box" size="0.028 0.068 0.016" pos="0 0.118 0.278" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="wooden_door_v_knob" type="sphere" size="0.024" pos="0.032 -0.105 0.195" material="brass_handle" contype="0" conaffinity="0"/>
      <geom name="wooden_door_v_post_l" type="box" size="0.015 0.014 0.034" pos="0 -0.076 0.375" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="wooden_door_v_post_r" type="box" size="0.015 0.014 0.034" pos="0  0.076 0.375" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="wooden_door_v_handle" type="box" size="0.018 0.088 0.018" pos="0 0 0.415" material="brass_handle" contype="0" conaffinity="0"/>
      <site name="wooden_door_handle" pos="0 0 0.415" size="0.008" rgba="1 0.85 0.1 0"/>
    </body>"""


def _build_shelter_slot_xml(slot: dict) -> str:
    """Breached shelter wall bay OR decorative golden-trimmed front parapet bolster slot."""
    name = slot["name"]
    bx, by = slot["pos"]
    yaw = float(slot["yaw"])
    kind = slot["kind"]
    cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)

    if kind == "wall":
        post_mat = "oak_bark"
        cheek_mat = "cobble_wall"
        sill_mat = "sill_breach"
        led_mat = "led_breach"
        mark_mat = "safety_amber"
        lintel_xml = f"""
      <geom name="{name}_lintel_v" type="box" size="0.46 0.125 0.095" pos="0.0 0.02 1.32" material="oak_bark" contype="0" conaffinity="0"/>
      <geom name="{name}_upper_plank" type="box" size="0.32 0.055 0.18" pos="0.0 0.06 1.08" material="oak_planks" contype="0" conaffinity="0"/>
      <geom name="{name}_cobble_base_l" type="box" size="0.092 0.120 0.18" pos="-0.34 0.02 0.18" material="cobble_wall" contype="0" conaffinity="0"/>
      <geom name="{name}_cobble_base_r" type="box" size="0.092 0.120 0.18" pos=" 0.34 0.02 0.18" material="cobble_wall" contype="0" conaffinity="0"/>"""
        post_h = 0.72
        beacon_z = 1.12
    else:
        # Optional decorative front parapet / bolster pedestal (visually distinct golden trim)
        post_mat = "oak_heartwood"
        cheek_mat = "bolster_gold"
        sill_mat = "sill_bolster"
        led_mat = "led_bolster"
        mark_mat = "bolster_gold"
        lintel_xml = f"""
      <geom name="{name}_cap_l" type="box" size="0.10 0.12 0.04" pos="-0.34 0.02 0.72" material="bolster_gold" contype="0" conaffinity="0"/>
      <geom name="{name}_cap_r" type="box" size="0.10 0.12 0.04" pos=" 0.34 0.02 0.72" material="bolster_gold" contype="0" conaffinity="0"/>
      <geom name="{name}_cobble_plinth" type="box" size="0.42 0.14 0.05" pos="0.0 0.16 0.05" material="mossy_cobble" contype="0" conaffinity="0"/>"""
        post_h = 0.35
        beacon_z = 0.78

    return f"""
    <body name="{name}" pos="{bx:.3f} {by:.3f} 0.0" quat="{cq:.6f} 0 0 {sq:.6f}">
      <geom name="{name}_post_l_c" type="box" size="0.072 0.105 {post_h:.2f}" pos="-0.34 0.02 {post_h:.2f}" group="3"/>
      <geom name="{name}_post_r_c" type="box" size="0.072 0.105 {post_h:.2f}" pos=" 0.34 0.02 {post_h:.2f}" group="3"/>
      <geom name="{name}_cheek_l_c" type="box" size="0.020 0.095 0.14" pos="-0.250 0.03 0.14" group="3"/>
      <geom name="{name}_cheek_r_c" type="box" size="0.020 0.095 0.14" pos=" 0.250 0.03 0.14" group="3"/>
      <geom name="{name}_backstop_c" type="box" size="0.29 0.045 0.06" pos="0.0 0.175 0.06" group="3"/>
      <!-- Visual framing -->
      <geom name="{name}_post_l_v" type="box" size="0.076 0.105 {post_h:.2f}" pos="-0.34 0.02 {post_h:.2f}" material="{post_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_post_r_v" type="box" size="0.076 0.105 {post_h:.2f}" pos=" 0.34 0.02 {post_h:.2f}" material="{post_mat}" contype="0" conaffinity="0"/>
      {lintel_xml}
      <geom name="{name}_cheek_l_v" type="box" size="0.024 0.095 0.16" pos="-0.250 0.03 0.16" material="{cheek_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_cheek_r_v" type="box" size="0.024 0.095 0.16" pos=" 0.250 0.03 0.16" material="{cheek_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_backstop_v" type="box" size="0.28 0.045 0.06" pos="0.0 0.175 0.06" material="cobble_wall" contype="0" conaffinity="0"/>
      <geom name="{name}_sill_pad" type="box" size="0.24 0.13 0.003" pos="0.0 0.0 0.004" material="{sill_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_floor_mark" type="box" size="0.28 0.022 0.003" pos="0.0 -0.15 0.004" material="{mark_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_beacon_lamp" type="sphere" size="0.048" pos="-0.34 -0.12 {beacon_z:.2f}" material="{led_mat}" contype="0" conaffinity="0"/>
      <site name="{name}_slot" pos="0 0 0.02" size="0.02" rgba="1 0.2 0.2 0"/>
    </body>"""


def _build_doorway_xml(doorway: dict) -> str:
    """Front shelter doorway with pintle hinges, warm wall torch, and mountable real hinged Wooden Door leaf."""
    dx, dy = doorway["pos"]
    hx, hy = DOOR_HINGE_LOCAL
    dlen = DOOR_LEAF_LEN
    hr = DOOR_HANDLE_R
    hz = DOOR_HANDLE_Z

    return f"""
    <body name="doorway" pos="{dx:.3f} {dy:.3f} 0.0">
      <!-- Doorway jamb posts & overhead lintel (completely clear opening from x=-0.27 to x=+0.27) -->
      <geom name="doorway_post_l_c" type="box" size="0.075 0.105 0.78" pos="-0.34 0.02 0.78" group="3"/>
      <geom name="doorway_post_r_c" type="box" size="0.075 0.105 0.78" pos=" 0.34 0.02 0.78" group="3"/>
      <geom name="doorway_backstop_c" type="box" size="0.30 0.045 0.05" pos="0.0 0.24 0.05" group="3"/>
      <!-- Visual oak & cobblestone doorway arch -->
      <geom name="doorway_post_l_v" type="box" size="0.082 0.115 0.80" pos="-0.34 0.02 0.80" material="oak_bark" contype="0" conaffinity="0"/>
      <geom name="doorway_post_r_v" type="box" size="0.082 0.115 0.80" pos=" 0.34 0.02 0.80" material="oak_bark" contype="0" conaffinity="0"/>
      <geom name="doorway_base_l_v" type="box" size="0.095 0.125 0.18" pos="-0.34 0.02 0.18" material="cobble_wall" contype="0" conaffinity="0"/>
      <geom name="doorway_base_r_v" type="box" size="0.095 0.125 0.18" pos=" 0.34 0.02 0.18" material="cobble_wall" contype="0" conaffinity="0"/>
      <geom name="doorway_lintel_v" type="box" size="0.48 0.130 0.10" pos="0.0 0.02 1.44" material="oak_bark" contype="0" conaffinity="0"/>
      <geom name="doorway_plaque_v" type="box" size="0.32 0.045 0.08" pos="0.0 -0.09 1.44" material="oak_heartwood" contype="0" conaffinity="0"/>
      <geom name="doorway_sill_pad" type="box" size="0.28 0.14 0.003" pos="0.0 0.0 0.004" material="sill_breach" contype="0" conaffinity="0"/>
      <geom name="doorway_hang_pad" type="box" size="0.11 0.22 0.003" pos="{hx:.3f} -0.28 0.005" material="door_hang_zone" contype="0" conaffinity="0"/>
      <!-- Iron hinge pintles on left jamb -->
      <geom name="doorway_pintle_b" type="cylinder" size="0.018 0.032" pos="{hx:.3f} {hy:.3f} 0.12" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="doorway_pintle_t" type="cylinder" size="0.018 0.032" pos="{hx:.3f} {hy:.3f} 0.30" material="rusty_iron" contype="0" conaffinity="0"/>
      <!-- Doorway status beacon & warm Minecraft-style wall torch -->
      <geom name="doorway_beacon_lamp" type="sphere" size="0.055" pos="0.0 -0.14 1.44" material="led_breach" contype="0" conaffinity="0"/>
      <geom name="doorway_torch_stick" type="box" size="0.022 0.022 0.14" pos="0.34 -0.14 1.05" euler="0.35 0 0" material="oak_bark" contype="0" conaffinity="0"/>
      <geom name="doorway_torch_flame" type="box" size="0.034 0.034 0.042" pos="0.34 -0.19 1.18" material="torch_glow" contype="0" conaffinity="0"/>
      <!-- Real physical hinged Wooden Door leaf (starts parked underground at z=-5.0 until door_hung mounts it at z=0.0, 0 deg) -->
      <body name="shelter_door_leaf" pos="{hx:.3f} {hy:.3f} -5.0">
        <joint name="shelter_door_hinge" type="hinge" axis="0 0 1" range="0.0 1.56" damping="0.45" frictionloss="0.30"/>
        <inertial pos="0 {-dlen*0.48:.3f} 0.21" mass="0.65" diaginertia="0.012 0.010 0.012"/>
        <!-- Collision geoms compiled active so MuJoCo broadphase stays enabled when body moves z=-5.0 -> 0.0 on door_hung -->
        <geom name="shelter_door_leaf_c" type="box" size="0.020 {dlen*0.48:.3f} 0.172" pos="0 {-dlen*0.50:.3f} 0.202" group="3" contype="1" conaffinity="1" friction="0.8 0.01 0.001"/>
        <geom name="shelter_door_lug_c" type="box" size="0.018 0.028 0.032" pos="0 {-hr:.3f} {hz:.3f}" group="3" contype="1" conaffinity="1" friction="2.0 0.01 0.001" solref="0.004 1"/>
        <!-- Visual oak plank hinged door (switched from invisible_mat -> real materials upon door_hung) -->
        <geom name="shelter_door_v_slab" type="box" size="0.019 {dlen*0.48:.3f} 0.172" pos="0 {-dlen*0.50:.3f} 0.202" material="invisible_mat" contype="0" conaffinity="0"/>
        <geom name="shelter_door_v_stile_h" type="box" size="0.025 0.032 0.176" pos="0 -0.042 0.202" material="invisible_mat" contype="0" conaffinity="0"/>
        <geom name="shelter_door_v_stile_f" type="box" size="0.025 0.032 0.176" pos="0 {-dlen+0.042:.3f} 0.202" material="invisible_mat" contype="0" conaffinity="0"/>
        <geom name="shelter_door_v_rail_b" type="box" size="0.025 {dlen*0.49:.3f} 0.026" pos="0 {-dlen*0.50:.3f} 0.052" material="invisible_mat" contype="0" conaffinity="0"/>
        <geom name="shelter_door_v_rail_t" type="box" size="0.025 {dlen*0.49:.3f} 0.026" pos="0 {-dlen*0.50:.3f} 0.354" material="invisible_mat" contype="0" conaffinity="0"/>
        <geom name="shelter_door_v_win" type="box" size="0.022 0.105 0.046" pos="0 {-dlen*0.50:.3f} 0.280" material="invisible_mat" contype="0" conaffinity="0"/>
        <geom name="shelter_door_v_strap_1" type="box" size="0.027 0.080 0.016" pos="0 -0.09 0.115" material="invisible_mat" contype="0" conaffinity="0"/>
        <geom name="shelter_door_v_strap_2" type="box" size="0.027 0.080 0.016" pos="0 -0.09 0.305" material="invisible_mat" contype="0" conaffinity="0"/>
        <geom name="shelter_door_v_lug" type="box" size="0.019 0.028 0.032" pos="0 {-hr:.3f} {hz:.3f}" material="invisible_mat" contype="0" conaffinity="0"/>
        <geom name="shelter_door_v_knob" type="sphere" size="0.024" pos="0.030 {-hr:.3f} 0.205" material="invisible_mat" contype="0" conaffinity="0"/>
        <site name="shelter_door_handle" pos="0 {-hr:.3f} {hz:.3f}" size="0.009" rgba="1 0.85 0.1 0"/>
      </body>
      <site name="doorway_slot" pos="0 0 0.02" size="0.02" rgba="1 0.2 0.2 0"/>
    </body>"""


def _build_crafting_bench_xml(bench: dict) -> str:
    """Crafting Bench with carpentry grid top, 2-slot front timber jig, hinged craft lever, and door output cradle."""
    bx, by = bench["pos"]
    j0x, j0y = BENCH_JIG_0_LOCAL
    j1x, j1y = BENCH_JIG_1_LOCAL
    lx, ly, lz = BENCH_LEVER_LOCAL
    llen = BENCH_LEVER_LEN
    cx, cy = BENCH_DOOR_CRADLE_LOCAL

    return f"""
    <body name="crafting_bench" pos="{bx:.3f} {by:.3f} 0.0">
      <!-- Solid backing carpentry table collision -->
      <geom name="bench_table_c" type="box" size="1.02 0.22 0.36" pos="0.04 0.25 0.36" group="3"/>
      <!-- Recessed front timber jig cheek guides (jig_0 at x=-0.56, jig_1 at x=-0.08) -->
      <geom name="jig_0_cheek_l_c" type="box" size="0.018 0.095 0.11" pos="{j0x-0.23:.3f} {j0y+0.02:.3f} 0.11" group="3"/>
      <geom name="jig_0_cheek_r_c" type="box" size="0.018 0.095 0.11" pos="{j0x+0.23:.3f} {j0y+0.02:.3f} 0.11" group="3"/>
      <geom name="jig_1_cheek_r_c" type="box" size="0.018 0.095 0.11" pos="{j1x+0.23:.3f} {j1y+0.02:.3f} 0.11" group="3"/>
      <!-- Visual Crafting Bench body & classic carpentry grid tabletop -->
      <geom name="bench_pad" type="box" size="1.22 0.56 0.002" pos="0.06 0.06 0.0042" material="cobble_path" contype="0" conaffinity="0"/>
      <geom name="bench_body" type="box" size="1.00 0.21 0.33" pos="0.04 0.25 0.33" material="bench_wood" contype="0" conaffinity="0"/>
      <geom name="bench_top" type="box" size="1.04 0.24 0.032" pos="0.04 0.25 0.675" material="bench_grid_top" contype="0" conaffinity="0"/>
      <geom name="bench_leg_fl" type="box" size="0.06 0.06 0.34" pos="-0.92 0.06 0.34" material="oak_bark" contype="0" conaffinity="0"/>
      <geom name="bench_leg_fr" type="box" size="0.06 0.06 0.34" pos=" 1.00 0.06 0.34" material="oak_bark" contype="0" conaffinity="0"/>
      <geom name="bench_leg_bl" type="box" size="0.06 0.06 0.34" pos="-0.92 0.44 0.34" material="oak_bark" contype="0" conaffinity="0"/>
      <geom name="bench_leg_br" type="box" size="0.06 0.06 0.34" pos=" 1.00 0.44 0.34" material="oak_bark" contype="0" conaffinity="0"/>
      <!-- Carpentry mallet, saw blade & lantern props on bench top (visual only) -->
      <geom name="bench_mallet_h" type="box" size="0.018 0.11 0.016" pos="-0.62 0.24 0.725" euler="0 0 0.25" material="oak_heartwood" contype="0" conaffinity="0"/>
      <geom name="bench_mallet_b" type="box" size="0.055 0.035 0.032" pos="-0.59 0.35 0.735" euler="0 0 0.25" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="bench_lantern_base" type="box" size="0.055 0.055 0.025" pos="0.86 0.26 0.73" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="bench_lantern_glow" type="box" size="0.045 0.045 0.065" pos="0.86 0.26 0.81" material="torch_glow" contype="0" conaffinity="0"/>
      <geom name="bench_lantern_cap" type="box" size="0.062 0.062 0.020" pos="0.86 0.26 0.89" material="rusty_iron" contype="0" conaffinity="0"/>
      <!-- Visual 2-slot front jig bays & status gems -->
      <geom name="jig_0_cheek_l_v" type="box" size="0.022 0.095 0.12" pos="{j0x-0.23:.3f} {j0y+0.02:.3f} 0.12" material="oak_heartwood" contype="0" conaffinity="0"/>
      <geom name="jig_0_cheek_r_v" type="box" size="0.022 0.095 0.12" pos="{j0x+0.23:.3f} {j0y+0.02:.3f} 0.12" material="oak_heartwood" contype="0" conaffinity="0"/>
      <geom name="jig_1_cheek_r_v" type="box" size="0.022 0.095 0.12" pos="{j1x+0.23:.3f} {j1y+0.02:.3f} 0.12" material="oak_heartwood" contype="0" conaffinity="0"/>
      <geom name="jig_0_pad" type="box" size="0.21 0.12 0.004" pos="{j0x:.3f} {j0y:.3f} 0.006" material="jig_pad_empty" contype="0" conaffinity="0"/>
      <geom name="jig_1_pad" type="box" size="0.21 0.12 0.004" pos="{j1x:.3f} {j1y:.3f} 0.006" material="jig_pad_empty" contype="0" conaffinity="0"/>
      <geom name="jig_0_led" type="sphere" size="0.036" pos="{j0x:.3f} 0.03 0.62" material="led_breach" contype="0" conaffinity="0"/>
      <geom name="jig_1_led" type="sphere" size="0.036" pos="{j1x:.3f} 0.03 0.62" material="led_breach" contype="0" conaffinity="0"/>
      <!-- Door output cradle pad & status lamp -->
      <geom name="door_cradle_pad" type="box" size="0.22 0.13 0.004" pos="{cx:.3f} {cy:.3f} 0.006" material="door_cradle_zone" contype="0" conaffinity="0"/>
      <geom name="bench_craft_led" type="sphere" size="0.045" pos="{cx:.3f} 0.03 0.62" material="led_breach" contype="0" conaffinity="0"/>
      <!-- Real physical hinged Craft Lever (axis 0 -1 0; swings cleanly along -X when pulled!) -->
      <geom name="craft_lever_plate" type="box" size="0.055 0.065 0.065" pos="{lx:.3f} {ly+0.12:.3f} {lz:.3f}" material="cobble_wall" contype="0" conaffinity="0"/>
      <body name="craft_lever" pos="{lx:.3f} {ly:.3f} {lz:.3f}">
        <joint name="craft_lever_hinge" type="hinge" axis="0 -1 0" range="0.0 1.40" damping="0.35" frictionloss="0.40"/>
        <inertial pos="0 0 {llen*0.48:.3f}" mass="0.22" diaginertia="0.002 0.002 0.0005"/>
        <geom name="craft_lever_bar_c" type="capsule" fromto="0 0 0 0 0 {llen:.3f}" size="0.011" group="3"/>
        <geom name="craft_lever_lug_c" type="box" size="0.024 0.016 0.024" pos="0 0 {llen:.3f}" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>
        <geom name="craft_lever_pivot_v" type="cylinder" size="0.026 0.028" pos="0 0 0" euler="1.5708 0 0" material="rusty_iron" contype="0" conaffinity="0"/>
        <geom name="craft_lever_bar_v" type="box" size="0.018 0.014 {llen*0.52:.3f}" pos="0 0 {llen*0.50:.3f}" material="oak_heartwood" contype="0" conaffinity="0"/>
        <geom name="craft_lever_lug_v" type="box" size="0.024 0.017 0.024" pos="0 0 {llen:.3f}" material="lever_redstone" contype="0" conaffinity="0"/>
        <geom name="craft_lever_cap_v" type="sphere" size="0.022" pos="0 0 {llen+0.024:.3f}" material="brass_handle" contype="0" conaffinity="0"/>
        <site name="craft_lever_tip" pos="0 0 {llen:.3f}" size="0.009" rgba="1 0.3 0.1 0"/>
      </body>
    </body>"""


def _build_shelter_and_clearing_xml(layout: dict) -> str:
    """Build shelter timber walls, cobblestone foundation, pitched eaves, fence, woodpile rail, and exterior forest."""
    hx, hy = ARENA_HALF_X, ARENA_HALF_Y
    ny, ex = NORTH_WALL_Y, EAST_WALL_X
    parts: list[str] = []

    # Thick hidden outer arena containment walls (behind visual shelter & fence)
    parts.append(f'<geom name="outer_n_c" type="box" size="{hx+0.6:.2f} 0.35 1.80" pos="0 {ny+0.55:.2f} 1.80" group="3"/>')
    parts.append(f'<geom name="outer_s_c" type="box" size="{hx+0.6:.2f} 0.30 1.80" pos="0 {-hy-0.30:.2f} 1.80" group="3"/>')
    parts.append(f'<geom name="outer_w_c" type="box" size="0.30 {hy+0.6:.2f} 1.80" pos="{-hx-0.30:.2f} 0 1.80" group="3"/>')
    parts.append(f'<geom name="outer_e_c" type="box" size="0.35 {hy+0.6:.2f} 1.80" pos="{ex+0.55:.2f} 0 1.80" group="3"/>')

    # Cobblestone walkway strips connecting Woodpile -> Bench -> Doorway -> East wall bays (clean Z-layering, zero z-fighting)
    wx, wy = layout["woodpile"]["pos"]
    bx, by = layout["crafting_bench"]["pos"]
    dx, _ = layout["doorway"]["pos"]
    parts.append(
        f'<geom name="path_pile_to_door" type="box" size="0.65 {0.5*(ny - wy):.2f} 0.0015" '
        f'pos="{0.5*(wx+dx):.2f} {0.5*(ny+wy):.2f} 0.0016" material="cobble_path" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="path_bench_to_door" type="box" size="{0.5*abs(dx-bx)+0.6:.2f} 0.52 0.0015" '
        f'pos="{0.5*(bx+dx):.2f} {by-0.65:.2f} 0.0030" material="cobble_path" contype="0" conaffinity="0"/>'
    )

    # Shelter raised cobblestone floor slab behind North & East facade walls
    parts.append(
        f'<geom name="shelter_floor_n" type="box" size="{hx-0.1:.2f} 0.55 0.06" '
        f'pos="0.0 {ny+0.52:.2f} 0.06" material="cobble_path" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="shelter_floor_e" type="box" size="0.36 {hy-0.1:.2f} 0.06" '
        f'pos="{ex+0.36:.2f} 0.0 0.06" material="cobble_path" contype="0" conaffinity="0"/>'
    )

    # Solid visual shelter North wall segments between bolster_1, doorway, wall_0, wall_1
    north_slots = sorted(
        [s for s in [*layout["wall_bays"], *layout["bolsters"], layout["doorway"]] if s["wall"] == "north"],
        key=lambda s: s["pos"][0],
    )
    cursor = -hx
    for idx, s in enumerate(north_slots):
        gap_l = s["pos"][0] - 0.42
        if gap_l - cursor > 0.08:
            mid = 0.5 * (cursor + gap_l)
            hl = 0.5 * (gap_l - cursor)
            parts.append(
                f'<geom name="shelter_n_base_{idx}" type="box" size="{hl:.3f} 0.12 0.22" '
                f'pos="{mid:.3f} {ny+0.04:.3f} 0.22" material="cobble_wall" contype="0" conaffinity="0"/>'
            )
            parts.append(
                f'<geom name="shelter_n_wall_{idx}" type="box" size="{hl:.3f} 0.11 0.58" '
                f'pos="{mid:.3f} {ny+0.04:.3f} 1.02" material="oak_planks" contype="0" conaffinity="0"/>'
            )
        cursor = s["pos"][0] + 0.42
    if ex + 0.08 - cursor > 0.08:
        mid = 0.5 * (cursor + ex + 0.08)
        hl = 0.5 * (ex + 0.08 - cursor)
        parts.append(
            f'<geom name="shelter_n_base_end" type="box" size="{hl:.3f} 0.12 0.22" '
            f'pos="{mid:.3f} {ny+0.04:.3f} 0.22" material="cobble_wall" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="shelter_n_wall_end" type="box" size="{hl:.3f} 0.11 0.58" '
            f'pos="{mid:.3f} {ny+0.04:.3f} 1.02" material="oak_planks" contype="0" conaffinity="0"/>'
        )

    # Pitched rustic shelter roof eaves behind North facade (clearly frames cabin without occluding camera)
    parts.append(
        f'<geom name="shelter_roof_beam" type="box" size="{hx+0.05:.2f} 0.14 0.10" '
        f'pos="0.0 {ny+0.05:.2f} 1.62" material="oak_bark" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="shelter_roof_slope" type="box" size="{hx+0.05:.2f} 0.65 0.08" '
        f'pos="0.0 {ny+0.55:.2f} 1.86" euler="0.34 0 0" material="oak_planks" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="shelter_chimney" type="box" size="0.30 0.30 0.95" '
        f'pos="3.45 {ny+0.55:.2f} 1.85" material="cobble_wall" contype="0" conaffinity="0"/>'
    )

    # Solid visual shelter East wing segments between bolster_0, wall_3, wall_2
    east_slots = sorted(
        [s for s in [*layout["wall_bays"], *layout["bolsters"]] if s["wall"] == "east"],
        key=lambda s: s["pos"][1],
    )
    cursor_y = -hy
    for idx, s in enumerate(east_slots):
        gap_b = s["pos"][1] - 0.42
        if gap_b - cursor_y > 0.08:
            mid = 0.5 * (cursor_y + gap_b)
            hl = 0.5 * (gap_b - cursor_y)
            parts.append(
                f'<geom name="shelter_e_base_{idx}" type="box" size="0.12 {hl:.3f} 0.22" '
                f'pos="{ex+0.04:.3f} {mid:.3f} 0.22" material="cobble_wall" contype="0" conaffinity="0"/>'
            )
            parts.append(
                f'<geom name="shelter_e_wall_{idx}" type="box" size="0.11 {hl:.3f} 0.56" '
                f'pos="{ex+0.04:.3f} {mid:.3f} 1.00" material="oak_planks" contype="0" conaffinity="0"/>'
            )
        cursor_y = s["pos"][1] + 0.42
    if ny + 0.08 - cursor_y > 0.08:
        mid = 0.5 * (cursor_y + ny + 0.08)
        hl = 0.5 * (ny + 0.08 - cursor_y)
        parts.append(
            f'<geom name="shelter_e_base_end" type="box" size="0.12 {hl:.3f} 0.22" '
            f'pos="{ex+0.04:.3f} {mid:.3f} 0.22" material="cobble_wall" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="shelter_e_wall_end" type="box" size="0.11 {hl:.3f} 0.56" '
            f'pos="{ex+0.04:.3f} {mid:.3f} 1.00" material="oak_planks" contype="0" conaffinity="0"/>'
        )
    parts.append(
        f'<geom name="shelter_e_cap" type="box" size="0.14 {0.5*(ny+hy)+0.05:.2f} 0.08" '
        f'pos="{ex+0.04:.3f} {0.5*(ny-hy):.2f} 1.58" material="oak_bark" contype="0" conaffinity="0"/>'
    )

    # Rustic oak corner log pillars & glowing survival torches (NE, NW, SE)
    for cname, px, py, h in [
        ("pillar_nw", -hx + 0.05, ny + 0.04, 1.90),
        ("pillar_ne", ex + 0.04, ny + 0.04, 2.05),
        ("pillar_se", ex + 0.04, -hy + 0.08, 1.75),
    ]:
        parts.append(
            f'<geom name="{cname}" type="box" size="0.16 0.16 {h*0.5:.2f}" '
            f'pos="{px:.3f} {py:.3f} {h*0.5:.2f}" material="oak_bark" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="{cname}_torch_b" type="box" size="0.032 0.032 0.14" '
            f'pos="{px:.3f} {py:.3f} {h+0.12:.2f}" material="oak_heartwood" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="{cname}_torch_f" type="box" size="0.048 0.048 0.055" '
            f'pos="{px:.3f} {py:.3f} {h+0.28:.2f}" material="torch_glow" contype="0" conaffinity="0"/>'
        )

    # West rustic oak split-rail fence & low South clearing curb (keeps main_cam sightline open)
    for fi, fy in enumerate((-3.5, -2.2, -0.9, 0.4, 1.7)):
        parts.append(
            f'<geom name="fence_w_post_{fi}" type="box" size="0.075 0.075 0.46" '
            f'pos="{-hx-0.02:.2f} {fy:.2f} 0.46" material="oak_bark" contype="0" conaffinity="0"/>'
        )
    parts.append(
        f'<geom name="fence_w_rail_b" type="box" size="0.035 {hy-0.35:.2f} 0.045" '
        f'pos="{-hx-0.02:.2f} -0.45 0.34" material="oak_planks" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="fence_w_rail_t" type="box" size="0.035 {hy-0.35:.2f} 0.045" '
        f'pos="{-hx-0.02:.2f} -0.45 0.68" material="oak_planks" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="fence_s_curb" type="box" size="{hx+0.1:.2f} 0.10 0.12" '
        f'pos="0.0 {-hy-0.08:.2f} 0.12" material="oak_bark" contype="0" conaffinity="0"/>'
    )

    # Low woodpile pallet & backing curb (keeps all 6 oak timber logs unobstructed from main_cam)
    parts.append(f'<geom name="woodpile_rail_c" type="box" size="1.20 0.08 0.10" pos="{wx:.3f} {wy-0.06:.3f} 0.10" group="3"/>')
    parts.append(
        f'<geom name="woodpile_mat" type="box" size="1.36 0.40 0.002" '
        f'pos="{wx:.3f} {wy+0.06:.3f} 0.0048" material="woodpile_zone" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="woodpile_rail_v" type="box" size="1.24 0.070 0.055" '
        f'pos="{wx:.3f} {wy-0.08:.3f} 0.055" material="oak_bark" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="woodpile_rail_cap" type="box" size="1.27 0.082 0.018" '
        f'pos="{wx:.3f} {wy-0.08:.3f} 0.118" material="oak_heartwood" contype="0" conaffinity="0"/>'
    )

    # Original stylized voxel-inspired oak trees outside the perimeter fence (rich natural backdrop, zero collision)
    for ti, (tx, ty, th) in enumerate([
        (-5.85, 3.60, 2.35),
        (-5.90, 0.25, 2.10),
        (-5.70, -2.50, 2.00),
        (-2.20, 4.65, 2.50),
        (1.60, 4.80, 2.60),
        (5.85, 3.55, 2.40),
        (5.95, 0.40, 2.15),
    ]):
        parts.append(
            f'<geom name="tree_trunk_{ti}" type="box" size="0.22 0.22 {th*0.42:.2f}" '
            f'pos="{tx:.2f} {ty:.2f} {th*0.42:.2f}" material="oak_bark" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="tree_canopy_b_{ti}" type="box" size="0.82 0.82 0.48" '
            f'pos="{tx:.2f} {ty:.2f} {th*0.85+0.25:.2f}" material="oak_leaves" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="tree_canopy_t_{ti}" type="box" size="0.52 0.52 0.34" '
            f'pos="{tx:.2f} {ty:.2f} {th*0.85+0.92:.2f}" material="oak_leaves_light" contype="0" conaffinity="0"/>'
        )

    return "\n    ".join(parts)


def _build_obstacle_xml(ob: dict) -> str:
    """Natural clearing obstacle (mossy cobblestone boulder or weathered oak supply chest)."""
    name = ob["name"]
    cx, cy = ob["pos"]
    hx, hy = ob["half"]
    yaw = float(ob["yaw"])
    cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)
    if ob["kind"] == "boulder":
        return f"""
    <body name="{name}" pos="{cx:.3f} {cy:.3f} 0.0" quat="{cq:.6f} 0 0 {sq:.6f}">
      <geom name="{name}_c" type="box" size="{hx:.3f} {hy:.3f} 0.26" pos="0 0 0.26" group="3"/>
      <geom name="{name}_v1" type="box" size="{hx:.3f} {hy:.3f} 0.24" pos="0 0 0.24" material="mossy_cobble" contype="0" conaffinity="0"/>
      <geom name="{name}_v2" type="box" size="{hx*0.72:.3f} {hy*0.72:.3f} 0.14" pos="0.03 -0.02 0.52" material="cobble_wall" contype="0" conaffinity="0"/>
    </body>"""
    return f"""
    <body name="{name}" pos="{cx:.3f} {cy:.3f} 0.0" quat="{cq:.6f} 0 0 {sq:.6f}">
      <geom name="{name}_c" type="box" size="{hx:.3f} {hy:.3f} 0.24" pos="0 0 0.24" group="3"/>
      <geom name="{name}_v_box" type="box" size="{hx:.3f} {hy:.3f} 0.22" pos="0 0 0.22" material="oak_planks" contype="0" conaffinity="0"/>
      <geom name="{name}_v_lid" type="box" size="{hx+0.01:.3f} {hy+0.01:.3f} 0.045" pos="0 0 0.45" material="oak_heartwood" contype="0" conaffinity="0"/>
      <geom name="{name}_v_clasp" type="box" size="0.032 0.025 0.055" pos="0 {-hy-0.012:.3f} 0.41" material="brass_handle" contype="0" conaffinity="0"/>
    </body>"""


def build_model(layout: dict) -> mujoco.MjModel:
    """Compile the full MuJoCo MjModel for `layout` using flat-basename assets."""
    panda = _load_panda_sections()
    assets = _load_assets()

    main_cam_pos = (-0.05, -7.85, 6.35)
    main_cam_tgt = (0.05, 0.35, 0.45)
    main_xyaxes = _camera_xyaxes(main_cam_pos, main_cam_tgt)

    sun_az = math.radians(layout.get("lighting", {}).get("sun_azimuth_deg", -26.0))
    warmth = float(layout.get("lighting", {}).get("dusk_warmth", 0.55))
    sun_dir = f"{math.sin(sun_az)*0.55:.3f} {math.cos(sun_az)*0.48:.3f} -0.68"
    sun_diff = f"{0.84 + 0.08*warmth:.3f} {0.72 - 0.04*warmth:.3f} {0.56 - 0.06*warmth:.3f}"

    env_xml = _build_shelter_and_clearing_xml(layout)
    slots_xml = "\n".join(_build_shelter_slot_xml(s) for s in [*layout["wall_bays"], *layout["bolsters"]])
    doorway_xml = _build_doorway_xml(layout["doorway"])
    bench_xml = _build_crafting_bench_xml(layout["crafting_bench"])
    obs_xml = "\n".join(_build_obstacle_xml(o) for o in layout["obstacles"])

    logs_xml_list = [
        _build_log_xml(lg["name"], tuple(lg["pos"]), float(lg["yaw"]), float(lg["mass"]))
        for lg in layout["logs"]
    ]
    # Reserve logs & crafted Wooden Door start parked underground in an off-stage pool (z = -5.0 m)
    for idx, rlg in enumerate(layout["reserve_logs"]):
        logs_xml_list.append(
            _build_log_xml(rlg["name"], (-3.0 + idx * 1.2, -5.5, -5.0), 0.0, float(rlg["mass"]))
        )
    door_xml = _build_wooden_door_xml((0.0, -5.5, -5.0))

    xml = f"""<mujoco model="minecraft_first_night_shelter">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="0.002" integrator="implicitfast" cone="elliptic" impratio="10"/>

  <statistic extent="7.5" center="0 0 0.8"/>

  <visual>
    <global offwidth="1280" offheight="720" azimuth="90" elevation="-35"/>
    <quality shadowsize="4096"/>
    <headlight ambient="0.22 0.20 0.18" diffuse="0.22 0.20 0.18" specular="0.04 0.035 0.03"/>
    <map fogstart="18" fogend="38" znear="0.03" zfar="48" shadowclip="1.2" shadowscale="0.68"/>
    <rgba haze="0.45 0.36 0.28 1"/>
  </visual>

  <default>
    {panda["default"]}
  </default>

  <asset>
    {panda["asset"]}
    <!-- Late-afternoon / golden pre-dusk survival skybox gradient -->
    <texture name="skybox" type="skybox" builtin="gradient" rgb1="0.82 0.56 0.36" rgb2="0.22 0.34 0.58" width="256" height="256"/>

    <!-- 7 CC0 Poly Haven 1K PBR textures + 3 procedural textures (flat basenames) -->
    <texture name="tex_planks" type="2d" file="brown_planks_03_diff_1k.png"/>
    <texture name="tex_rough_wood" type="2d" file="rough_wood_diff_1k.png"/>
    <texture name="tex_bench_wood" type="2d" file="wood_table_worn_diff_1k.png"/>
    <texture name="tex_rock" type="2d" file="rock_surface_diff_1k.png"/>
    <texture name="tex_lichen" type="2d" file="lichen_rock_diff_1k.png"/>
    <texture name="tex_metal" type="2d" file="metal_plate_02_diff_1k.png"/>
    <texture name="tex_rusty" type="2d" file="rusty_metal_02_diff_1k.png"/>
    <texture name="tex_grass" type="2d" file="proc_meadow_grass.png"/>
    <texture name="tex_cobble_path" type="2d" file="proc_cobble_path.png"/>
    <texture name="tex_bench_top" type="2d" file="proc_bench_top.png"/>

    <material name="meadow_floor" texture="tex_grass" texrepeat="0.55 0.55" texuniform="true" reflectance="0.0" specular="0.03" shininess="0.05" rgba="0.96 0.96 0.92 1"/>
    <material name="cobble_path" texture="tex_cobble_path" texrepeat="0.85 0.85" texuniform="true" specular="0.05" shininess="0.08" rgba="0.94 0.92 0.88 1"/>
    <material name="cobble_wall" texture="tex_rock" texrepeat="0.90 0.90" texuniform="true" specular="0.06" shininess="0.10" rgba="0.72 0.72 0.70 1"/>
    <material name="mossy_cobble" texture="tex_lichen" texrepeat="0.95 0.95" texuniform="true" specular="0.05" shininess="0.08" rgba="0.76 0.82 0.70 1"/>
    <material name="oak_planks" texture="tex_planks" texrepeat="0.95 0.95" texuniform="true" specular="0.06" shininess="0.10" rgba="0.96 0.86 0.70 1"/>
    <material name="oak_bark" texture="tex_rough_wood" texrepeat="0.95 0.95" texuniform="true" specular="0.04" shininess="0.08" rgba="0.62 0.48 0.36 1"/>
    <material name="oak_heartwood" texture="tex_bench_wood" texrepeat="0.90 0.90" texuniform="true" specular="0.06" shininess="0.10" rgba="0.88 0.72 0.48 1"/>
    <material name="bench_wood" texture="tex_bench_wood" texrepeat="0.90 0.90" texuniform="true" specular="0.07" shininess="0.12" rgba="0.80 0.60 0.40 1"/>
    <material name="bench_grid_top" texture="tex_bench_top" texrepeat="1 1" specular="0.08" shininess="0.12" rgba="1 1 1 1"/>
    <material name="rusty_iron" texture="tex_rusty" texrepeat="1.1 1.1" texuniform="true" specular="0.18" shininess="0.26" rgba="0.54 0.50 0.46 1"/>
    <material name="steel_dark" texture="tex_metal" texrepeat="1.0 1.0" texuniform="true" specular="0.26" shininess="0.34" rgba="0.28 0.32 0.38 1"/>
    <material name="oak_leaves" texture="tex_grass" texrepeat="0.7 0.7" texuniform="true" specular="0.04" shininess="0.06" rgba="0.46 0.72 0.34 1"/>
    <material name="oak_leaves_light" texture="tex_grass" texrepeat="0.7 0.7" texuniform="true" specular="0.04" shininess="0.06" rgba="0.58 0.84 0.40 1"/>

    <!-- High-visibility craft handles, status beacons, zones, and invisible standby material -->
    <material name="amber_grip" rgba="0.82 0.56 0.14 1" specular="0.16" shininess="0.22"/>
    <material name="brass_handle" rgba="0.94 0.76 0.24 1" specular="0.38" shininess="0.48"/>
    <material name="lever_redstone" rgba="0.88 0.20 0.12 1" specular="0.22" shininess="0.28"/>
    <material name="bolster_gold" rgba="0.88 0.66 0.18 1" specular="0.26" shininess="0.32"/>
    <material name="safety_amber" rgba="0.80 0.52 0.14 1" specular="0.12" shininess="0.18"/>
    <material name="door_window_dark" rgba="0.14 0.12 0.10 1" specular="0.06" shininess="0.08"/>
    <material name="woodpile_zone" texture="tex_cobble_path" texrepeat="0.8 0.8" texuniform="true" rgba="0.62 0.48 0.28 1"/>
    <material name="jig_pad_empty" texture="tex_cobble_path" texrepeat="1 1" texuniform="true" rgba="0.56 0.38 0.22 1"/>
    <material name="jig_pad_done" texture="tex_cobble_path" texrepeat="1 1" texuniform="true" rgba="0.22 0.68 0.32 1"/>
    <material name="door_cradle_zone" texture="tex_cobble_path" texrepeat="1 1" texuniform="true" rgba="0.32 0.56 0.70 1"/>
    <material name="door_hang_zone" texture="tex_cobble_path" texrepeat="1 1" texuniform="true" rgba="0.36 0.58 0.72 1"/>
    <material name="sill_breach" texture="tex_cobble_path" texrepeat="1 1" texuniform="true" rgba="0.64 0.20 0.16 1"/>
    <material name="sill_bolster" texture="tex_cobble_path" texrepeat="1 1" texuniform="true" rgba="0.72 0.56 0.18 1"/>
    <material name="sill_done" texture="tex_cobble_path" texrepeat="1 1" texuniform="true" rgba="0.20 0.68 0.30 1"/>
    <material name="led_breach" rgba="0.98 0.20 0.12 1" emission="0.82"/>
    <material name="led_bolster" rgba="0.98 0.78 0.18 1" emission="0.75"/>
    <material name="led_amber" rgba="0.98 0.66 0.12 1" emission="0.80"/>
    <material name="led_done" rgba="0.16 0.94 0.36 1" emission="0.88"/>
    <material name="torch_glow" rgba="1.0 0.80 0.34 1" emission="0.95"/>
    <material name="invisible_mat" rgba="0 0 0 0"/>

    <!-- Mobile wheeled rover base materials -->
    <material name="base_chassis_mat" texture="tex_metal" texrepeat="1 1" rgba="0.28 0.32 0.36 1" specular="0.28" shininess="0.34"/>
    <material name="base_accent" rgba="0.22 0.56 0.34 1" specular="0.20" shininess="0.26"/>
    <material name="rubber_wheel" rgba="0.09 0.09 0.10 1" specular="0.04" shininess="0.06"/>
  </asset>

  <worldbody>
    <!-- Warm late-afternoon sunlight + physically attenuated shelter & bench torch lights -->
    <light name="afternoon_sun" directional="true" pos="-4.0 -5.5 9.5" dir="{sun_dir}" diffuse="{sun_diff}" specular="0.18 0.15 0.12" castshadow="true"/>
    <light name="door_torch_light" directional="false" pos="{layout['doorway']['pos'][0]+0.35:.2f} {NORTH_WALL_Y-0.30:.2f} 1.45" dir="0 -0.45 -0.85" cutoff="120" exponent="0.8" diffuse="0.52 0.34 0.18" specular="0.10 0.07 0.04" attenuation="1.0 0.18 0.06" castshadow="false"/>
    <light name="bench_lantern_light" directional="false" pos="{layout['crafting_bench']['pos'][0]+0.80:.2f} {layout['crafting_bench']['pos'][1]+0.15:.2f} 1.35" dir="-0.25 -0.35 -0.88" cutoff="120" exponent="0.8" diffuse="0.46 0.32 0.18" specular="0.08 0.06 0.04" attenuation="1.0 0.18 0.06" castshadow="false"/>
    <light name="ne_torch_light" directional="false" pos="{EAST_WALL_X-0.35:.2f} {NORTH_WALL_Y-0.35:.2f} 2.25" dir="-0.50 -0.45 -0.74" cutoff="120" exponent="0.8" diffuse="0.44 0.30 0.18" specular="0.08 0.06 0.04" attenuation="1.0 0.16 0.05" castshadow="false"/>

    <!-- Cameras -->
    <camera name="main_cam" pos="{main_cam_pos[0]:.3f} {main_cam_pos[1]:.3f} {main_cam_pos[2]:.3f}" xyaxes="{main_xyaxes}" fovy="46"/>

    <!-- Survival clearing grass ground + hidden underground support floor for off-stage pool (z = -5.0 m) -->
    <geom name="floor" type="plane" size="18 18 0.1" material="meadow_floor" friction="0.88 0.01 0.001"/>
    <geom name="pool_floor" type="box" size="6.0 2.0 0.05" pos="0.0 -5.5 -5.05" group="3" friction="1.0 0.01 0.001"/>

    {env_xml}
    {slots_xml}
    {doorway_xml}
    {bench_xml}
    {obs_xml}
    {"".join(logs_xml_list)}
    {door_xml}

    <!-- Real Franka Emika Panda mounted on a 0.50 m x 0.50 m planar wheeled rover base -->
    <body name="robot_base" pos="0 0 0">
      <joint name="base_x" type="slide" axis="1 0 0" damping="14"/>
      <joint name="base_y" type="slide" axis="0 1 0" damping="14"/>
      <joint name="base_yaw" type="hinge" axis="0 0 1" damping="4.5"/>
      <inertial pos="0 0 0.12" mass="34.0" diaginertia="1.3 1.3 1.9"/>
      <geom name="base_chassis_c" type="box" size="0.25 0.25 0.105" pos="0 0 0.135" group="3" friction="0.5 0.01 0.001"/>
      <geom name="base_deck_v" type="box" size="0.25 0.25 0.085" pos="0 0 0.155" material="base_chassis_mat" contype="0" conaffinity="0"/>
      <geom name="base_bumper_f" type="box" size="0.025 0.24 0.045" pos="0.255 0 0.115" material="safety_amber" contype="0" conaffinity="0"/>
      <geom name="base_bumper_b" type="box" size="0.025 0.24 0.045" pos="-0.255 0 0.115" material="base_accent" contype="0" conaffinity="0"/>
      <geom name="base_trim_l" type="box" size="0.23 0.015 0.032" pos="0 0.252 0.175" material="base_accent" contype="0" conaffinity="0"/>
      <geom name="base_trim_r" type="box" size="0.23 0.015 0.032" pos="0 -0.252 0.175" material="base_accent" contype="0" conaffinity="0"/>
      <geom name="base_pedestal" type="cylinder" size="0.115 0.022" pos="0 0 0.24" material="steel_dark" contype="0" conaffinity="0"/>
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
    {panda["actuator"]}
  </actuator>

  <contact>
    {panda["contact"]}
    <exclude body1="robot_base" body2="link0"/>
  </contact>
</mujoco>"""

    return mujoco.MjModel.from_xml_string(xml, assets)
