"""Overcast Eastern-European Chernarus village MuJoCo 4.2.0 scene builder for DayZ.

Loads the real Franka Emika Panda from `env/panda/{panda.xml,panda_assets.zip}`,
6 Poly Haven CC0 1K architectural textures from `env/textures/`, and two original
in-memory procedural textures (village gravel road + meadow + treeline ground map,
and dark spruce/pine foliage) via `MjModel.from_xml_string(xml, assets=...)`.
Imported lazily inside `env/sim.py` so pure-Python CI tests need no simulator.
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
    CRATE_DECK_Z,
    DOOR_HANDLE_R,
    DOOR_HANDLE_Z,
    DOOR_LEAF_LEN,
    SHELF_TOP_Z,
)

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent
PANDA_DIR = TASK_DIR / "env" / "panda"
TEXTURES_DIR = TASK_DIR / "env" / "textures"

TEXTURE_FILES = (
    "painted_plaster_wall_diff_1k.jpg",
    "brown_planks_03_diff_1k.jpg",
    "rough_wood_diff_1k.jpg",
    "corrugated_iron_diff_1k.jpg",
    "concrete_floor_worn_001_diff_1k.jpg",
    "rusty_metal_02_diff_1k.jpg",
)

_ASSET_CACHE: dict[str, bytes] | None = None
_PANDA_SECTIONS: dict[str, str] | None = None


def _make_procedural_ground_png() -> bytes:
    """Generate a crisp 1024x1024 original Chernarus village ground map (gravel road, meadow, treeline humus).

    Maps cleanly onto a 16 m x 12 m ground box covering the 12.0 m x 9.6 m playable clearing plus margins:
    - Central village gravel road band across y in [-2.05, +0.90] with weathered wheel ruts & loose gravel speckle
    - Damp overcast Eastern-European meadow grass around north cottages & south stealth corridor
    - Dark pine-needle forest floor along outer treeline margins
    """
    w, h = 1024, 1024
    rng = np.random.default_rng(20270102)
    # World coordinates for each pixel (box half-size 8.0 x 6.0 -> x in [-8, 8], y in [-6, 6])
    xs = np.linspace(-8.0, 8.0, w, dtype=np.float32)[None, :]
    ys = np.linspace(6.0, -6.0, h, dtype=np.float32)[:, None]

    # Multi-scale smooth value noise for natural organic earth & meadow patches
    def smooth_noise(grid_n: int) -> np.ndarray:
        coarse = rng.random((grid_n, grid_n), dtype=np.float32)
        im = Image.fromarray((coarse * 255).astype(np.uint8), mode="L").resize((w, h), Image.Resampling.BICUBIC)
        return np.asarray(im, dtype=np.float32) / 255.0

    n_macro = smooth_noise(16)
    n_mid = smooth_noise(48)
    n_fine = smooth_noise(160)
    n_grain = rng.normal(0.0, 0.035, (h, w)).astype(np.float32)
    fbm = 0.55 * n_macro + 0.30 * n_mid + 0.15 * n_fine

    # Base muted overcast Chernarus meadow grass (olive-sage earth)
    r = 0.25 + 0.09 * fbm + n_grain
    g = 0.31 + 0.10 * fbm + n_grain
    b = 0.19 + 0.05 * fbm + n_grain * 0.7

    # Subtle muddy footsteps / worn path in south stealth corridor (y around -3.30) & north porch lane (y around +1.85)
    south_path = np.exp(-((ys + 3.25) / 0.52) ** 2) * (1.0 - np.clip((np.abs(xs) - 5.1) / 0.6, 0.0, 1.0))
    north_path = np.exp(-((ys - 1.85) / 0.55) ** 2) * (1.0 - np.clip((np.abs(xs) - 4.8) / 0.6, 0.0, 1.0))
    side_paths = np.exp(-((np.abs(xs) - 4.85) / 0.55) ** 2) * np.clip(1.0 - np.abs(ys + 0.55) / 3.2, 0.0, 1.0)
    footpath = np.clip(0.50 * np.maximum.reduce([south_path, north_path, side_paths]), 0.0, 0.55)
    r = r * (1.0 - footpath) + (0.37 + 0.08 * n_fine) * footpath
    g = g * (1.0 - footpath) + (0.34 + 0.07 * n_fine) * footpath
    b = b * (1.0 - footpath) + (0.26 + 0.05 * n_fine) * footpath

    # Central Village Gravel Street (y in [-1.95, +0.85]) with feathered muddy verges & dual wheel ruts
    road_center = -0.55
    road_half = 1.28 + 0.12 * (n_macro - 0.5)
    road_mask = np.clip(1.0 - (np.abs(ys - road_center) - (road_half - 0.25)) / 0.32, 0.0, 1.0)
    # Central gate spur road leading north to Cottage 2
    gate_spur = np.clip(1.0 - (np.abs(xs) - 0.72) / 0.24, 0.0, 1.0) * np.clip(
        1.0 - (np.abs(ys - 1.35) - 0.85) / 0.30, 0.0, 1.0
    )
    road_mask = np.maximum(road_mask, 0.85 * gate_spur)

    # Gravel color + pebble speckle + twin worn damp wheel tracks at y = -1.05 and y = -0.05
    gravel_speckle = rng.normal(0.0, 0.055, (h, w)).astype(np.float32)
    rut1 = np.exp(-((ys + 1.05) / 0.22) ** 2)
    rut2 = np.exp(-((ys + 0.05) / 0.22) ** 2)
    ruts = 0.20 * np.maximum(rut1, rut2)
    gr = 0.44 + 0.08 * n_mid - ruts * 0.45 + gravel_speckle
    gg = 0.43 + 0.08 * n_mid - ruts * 0.48 + gravel_speckle
    gb = 0.40 + 0.07 * n_mid - ruts * 0.50 + gravel_speckle

    r = r * (1.0 - road_mask) + gr * road_mask
    g = g * (1.0 - road_mask) + gg * road_mask
    b = b * (1.0 - road_mask) + gb * road_mask

    # Dark pine-needle forest humus along outer treeline border (north y > 3.85, SW stash corner, outer flanks)
    treeline = np.clip((ys - 3.65) / 1.1, 0.0, 1.0)
    treeline = np.maximum(treeline, np.clip((np.abs(xs) - 5.35) / 0.9, 0.0, 1.0))
    treeline = np.maximum(treeline, np.clip((-ys - 4.15) / 0.9, 0.0, 1.0))
    treeline = np.clip(treeline * 0.85, 0.0, 0.85)
    r = r * (1.0 - treeline) + (0.18 + 0.05 * n_fine) * treeline
    g = g * (1.0 - treeline) + (0.20 + 0.05 * n_fine) * treeline
    b = b * (1.0 - treeline) + (0.13 + 0.04 * n_fine) * treeline

    rgb = np.stack([np.clip(r, 0.0, 1.0), np.clip(g, 0.0, 1.0), np.clip(b, 0.0, 1.0)], axis=-1)
    buf = io.BytesIO()
    Image.fromarray((rgb * 255).astype(np.uint8), mode="RGB").save(buf, format="PNG")
    return buf.getvalue()


def _make_procedural_foliage_png() -> bytes:
    """Generate an original 256x256 dark Chernarus spruce/pine & hedge foliage texture."""
    rng = np.random.default_rng(20270109)
    n = 256
    coarse = rng.random((24, 24), dtype=np.float32)
    base = np.asarray(
        Image.fromarray((coarse * 255).astype(np.uint8), mode="L").resize((n, n), Image.Resampling.BICUBIC),
        dtype=np.float32,
    ) / 255.0
    fine = rng.normal(0.0, 0.07, (n, n)).astype(np.float32)
    r = np.clip(0.11 + 0.08 * base + fine * 0.6, 0.04, 0.30)
    g = np.clip(0.22 + 0.13 * base + fine, 0.08, 0.46)
    b = np.clip(0.12 + 0.07 * base + fine * 0.5, 0.05, 0.28)
    rgb = np.stack([r, g, b], axis=-1)
    buf = io.BytesIO()
    Image.fromarray((rgb * 255).astype(np.uint8), mode="RGB").save(buf, format="PNG")
    return buf.getvalue()


def _load_assets() -> dict[str, bytes]:
    """Load Panda meshes, Poly Haven CC0 textures, and procedural ground/foliage PNGs with flat basenames."""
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
    assets["chernarus_ground.png"] = _make_procedural_ground_png()
    assets["pine_foliage.png"] = _make_procedural_foliage_png()
    _ASSET_CACHE = assets
    return assets


def _load_panda_sections() -> dict[str, str]:
    """Parse official Franka Emika Panda MJCF and configure high-friction parallel fingertips."""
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

    # Real Franka Emika Hand split-tendon actuator (+-100 N total, 50 N/finger)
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
                    "pos": "-0.068 0.0 0.020",
                    "xyaxes": "0 1 0 0.878 0 -0.478",
                    "fovy": "68",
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


def _build_supply_xml(sup: dict) -> str:
    """Build one of the 4 iconic DayZ essential supplies with stable base & 32 mm parallel grasp handle."""
    name = sup["name"]
    mass = float(sup["mass"])
    px, py, pz = sup["pos"]

    # Shared clean collision footprint: wide stable base (0.048 m half-width) + 32 mm parallel top grasp lug at z=0.205
    coll_xml = f"""
      <geom name="{name}_base_c" type="box" size="0.048 0.046 0.064" pos="0 0 0.064" group="3" friction="0.95 0.01 0.001"/>
      <geom name="{name}_neck_c" type="box" size="0.015 0.018 0.032" pos="0 0 0.156" group="3"/>
      <geom name="{name}_grip_c" type="box" size="0.016 0.028 0.026" pos="0 0 0.205" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>"""

    if name == "food_1":
        # Canned Beans: crimson & cream labeled ration tin pack + wire carry bail
        vis_xml = f"""
      <geom name="{name}_v_can" type="cylinder" size="0.048 0.068" pos="0 0 0.068" material="beans_red" contype="0" conaffinity="0"/>
      <geom name="{name}_v_label" type="cylinder" size="0.049 0.038" pos="0 0 0.068" material="beans_label" contype="0" conaffinity="0"/>
      <geom name="{name}_v_band" type="cylinder" size="0.050 0.012" pos="0 0 0.068" material="beans_red" contype="0" conaffinity="0"/>
      <geom name="{name}_v_rim_t" type="cylinder" size="0.050 0.008" pos="0 0 0.134" material="tin_metal" contype="0" conaffinity="0"/>
      <geom name="{name}_v_rim_b" type="cylinder" size="0.050 0.008" pos="0 0 0.008" material="tin_metal" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_l" type="box" size="0.008 0.008 0.036" pos="0 -0.026 0.172" material="tin_metal" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_r" type="box" size="0.008 0.008 0.036" pos="0  0.026 0.172" material="tin_metal" contype="0" conaffinity="0"/>
      <geom name="{name}_v_bail" type="box" size="0.016 0.034 0.022" pos="0 0 0.205" material="beans_red" contype="0" conaffinity="0"/>"""
    elif name == "food_2":
        # Water Canteen: olive-drab military field flask + canvas strap + brushed steel cap neck
        vis_xml = f"""
      <geom name="{name}_v_flask" type="box" size="0.046 0.034 0.068" pos="0 0 0.068" material="canteen_olive" contype="0" conaffinity="0"/>
      <geom name="{name}_v_side_l" type="cylinder" size="0.034 0.068" pos="-0.034 0 0.068" material="canteen_olive" contype="0" conaffinity="0"/>
      <geom name="{name}_v_side_r" type="cylinder" size="0.034 0.068" pos=" 0.034 0 0.068" material="canteen_olive" contype="0" conaffinity="0"/>
      <geom name="{name}_v_strap" type="box" size="0.050 0.037 0.018" pos="0 0 0.064" material="dark_canvas" contype="0" conaffinity="0"/>
      <geom name="{name}_v_neck" type="cylinder" size="0.017 0.026" pos="0 0 0.156" material="tin_metal" contype="0" conaffinity="0"/>
      <geom name="{name}_v_cap" type="box" size="0.016 0.030 0.024" pos="0 0 0.205" material="canteen_cap" contype="0" conaffinity="0"/>"""
    elif name == "med_1":
        # Bandage Roll: sterile off-white first-aid pack with bold red cross & canvas lift tab
        vis_xml = f"""
      <geom name="{name}_v_pouch" type="box" size="0.048 0.042 0.064" pos="0 0 0.064" material="bandage_white" contype="0" conaffinity="0"/>
      <geom name="{name}_v_cross_h" type="box" size="0.028 0.044 0.009" pos="0 0 0.068" material="med_red_cross" contype="0" conaffinity="0"/>
      <geom name="{name}_v_cross_v" type="box" size="0.009 0.044 0.028" pos="0 0 0.068" material="med_red_cross" contype="0" conaffinity="0"/>
      <geom name="{name}_v_roll_t" type="cylinder" size="0.024 0.040" pos="0 0 0.132" euler="1.5708 0 0" material="bandage_white" contype="0" conaffinity="0"/>
      <geom name="{name}_v_tab_s" type="box" size="0.012 0.022 0.026" pos="0 0 0.165" material="dark_canvas" contype="0" conaffinity="0"/>
      <geom name="{name}_v_tab" type="box" size="0.016 0.030 0.024" pos="0 0 0.205" material="med_red_cross" contype="0" conaffinity="0"/>"""
    else:
        # tool_1: Crowbar & Wrench Tool Caddy (dark tool block with upright forged-red crowbar & steel wrench)
        vis_xml = f"""
      <geom name="{name}_v_caddy" type="box" size="0.048 0.044 0.056" pos="0 0 0.056" material="tool_caddy" contype="0" conaffinity="0"/>
      <geom name="{name}_v_strap" type="box" size="0.050 0.046 0.012" pos="0 0 0.056" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_v_wrench" type="box" size="0.011 0.014 0.072" pos="-0.018 0.012 0.130" material="tin_metal" contype="0" conaffinity="0"/>
      <geom name="{name}_v_bar" type="box" size="0.015 0.026 0.076" pos="0 0 0.174" material="crowbar_red" contype="0" conaffinity="0"/>
      <geom name="{name}_v_hook" type="box" size="0.026 0.014 0.014" pos="0.014 0 0.244" euler="0 0.35 0" material="tin_metal" contype="0" conaffinity="0"/>"""

    return f"""
    <body name="{name}" pos="{px:.3f} {py:.3f} {pz:.3f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 0.085" mass="{mass:.2f}" diaginertia="0.0022 0.0022 0.0014"/>
      {coll_xml}
      {vis_xml}
      <site name="{name}_grip" pos="0 0 0.205" size="0.008" rgba="0.2 1 0.2 0"/>
    </body>"""


def _build_cottage_xml(cot: dict) -> str:
    """Build one Eastern-European village cottage/shed with cutaway roof for clear overhead camera visibility."""
    name = cot["name"]
    cx, cy = cot["pos"]
    hw = float(cot["half_w"])
    dp = float(cot["depth"])
    mat_wall = f"{name}_plaster"
    has_door = cot["door_name"] is not None

    parts: list[str] = []
    # Interior wooden floor porch deck (visual only)
    parts.append(
        f'<geom name="{name}_floor_v" type="box" size="{hw:.3f} {dp*0.5:.3f} 0.012" '
        f'pos="{cx:.3f} {cy+dp*0.5:.3f} 0.012" material="timber_planks" contype="0" conaffinity="0"/>'
    )
    # North back wall (full height 1.72 m with weathered plaster, timber corner posts, framed cottage window & low eaves)
    parts.append(
        f'<geom name="{name}_back_c" type="box" size="{hw:.3f} 0.07 0.85" '
        f'pos="{cx:.3f} {cy+dp:.3f} 0.85" group="3"/>'
    )
    parts.append(
        f'<geom name="{name}_back_v" type="box" size="{hw:.3f} 0.07 0.86" '
        f'pos="{cx:.3f} {cy+dp:.3f} 0.86" material="{mat_wall}" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="{name}_dado_back" type="box" size="{hw+0.01:.3f} 0.08 0.24" '
        f'pos="{cx:.3f} {cy+dp:.3f} 0.24" material="rough_timber" contype="0" conaffinity="0"/>'
    )
    # Framed Russian/Eastern-European cottage window on back wall
    parts.append(
        f'<geom name="{name}_win_glass" type="box" size="0.28 0.02 0.24" '
        f'pos="{cx:.3f} {cy+dp-0.068:.3f} 1.18" material="window_glass" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="{name}_win_sill" type="box" size="0.34 0.05 0.03" '
        f'pos="{cx:.3f} {cy+dp-0.075:.3f} 0.92" material="window_trim" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="{name}_win_top" type="box" size="0.34 0.05 0.03" '
        f'pos="{cx:.3f} {cy+dp-0.075:.3f} 1.44" material="window_trim" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="{name}_win_mull_v" type="box" size="0.02 0.03 0.25" '
        f'pos="{cx:.3f} {cy+dp-0.075:.3f} 1.18" material="window_trim" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="{name}_win_mull_h" type="box" size="0.29 0.03 0.02" '
        f'pos="{cx:.3f} {cy+dp-0.075:.3f} 1.18" material="window_trim" contype="0" conaffinity="0"/>'
    )
    # Slanted corrugated-iron roof eaves along the rear half (leaves front interior open to main_cam!)
    parts.append(
        f'<geom name="{name}_roof_eave" type="box" size="{hw+0.12:.3f} 0.42 0.035" '
        f'pos="{cx:.3f} {cy+dp-0.18:.3f} 1.78" euler="0.22 0 0" material="corrugated_roof" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="{name}_roof_ridge" type="box" size="{hw+0.14:.3f} 0.06 0.06" '
        f'pos="{cx:.3f} {cy+dp+0.18:.3f} 1.88" material="rough_timber" contype="0" conaffinity="0"/>'
    )

    # West and East side walls (height 1.25 m)
    for tag, sx in (("w", cx - hw), ("e", cx + hw)):
        parts.append(
            f'<geom name="{name}_side_{tag}_c" type="box" size="0.06 {dp*0.5:.3f} 0.65" '
            f'pos="{sx:.3f} {cy+dp*0.5:.3f} 0.65" group="3"/>'
        )
        parts.append(
            f'<geom name="{name}_side_{tag}_v" type="box" size="0.065 {dp*0.5:.3f} 0.64" '
            f'pos="{sx:.3f} {cy+dp*0.5:.3f} 0.64" material="{mat_wall}" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="{name}_post_{tag}" type="box" size="0.08 0.08 0.72" '
            f'pos="{sx:.3f} {cy:.3f} 0.72" material="rough_timber" contype="0" conaffinity="0"/>'
        )

    if has_door:
        # Front wall framing left and right of doorway [cx-0.38, cx+0.34]
        dname = cot["door_name"]
        hx, hy = cot["hinge_pos"]
        # Left jamb panel: [cx-hw, cx-0.38]
        lw_l = (cx - 0.38) - (cx - hw)
        parts.append(
            f'<geom name="{name}_front_l_c" type="box" size="{lw_l*0.5:.3f} 0.05 0.60" '
            f'pos="{cx-hw+lw_l*0.5:.3f} {cy:.3f} 0.60" group="3"/>'
        )
        parts.append(
            f'<geom name="{name}_front_l_v" type="box" size="{lw_l*0.5:.3f} 0.055 0.60" '
            f'pos="{cx-hw+lw_l*0.5:.3f} {cy:.3f} 0.60" material="{mat_wall}" contype="0" conaffinity="0"/>'
        )
        # Right jamb panel: [cx+0.26, cx+hw]
        lw_r = (cx + hw) - (cx + 0.26)
        parts.append(
            f'<geom name="{name}_front_r_c" type="box" size="{lw_r*0.5:.3f} 0.05 0.60" '
            f'pos="{cx+0.26+lw_r*0.5:.3f} {cy:.3f} 0.60" group="3"/>'
        )
        parts.append(
            f'<geom name="{name}_front_r_v" type="box" size="{lw_r*0.5:.3f} 0.055 0.60" '
            f'pos="{cx+0.26+lw_r*0.5:.3f} {cy:.3f} 0.60" material="{mat_wall}" contype="0" conaffinity="0"/>'
        )
        # Timber door jamb posts + status indicator lantern on right jamb
        parts.append(
            f'<geom name="{name}_jamb_l" type="box" size="0.045 0.07 0.64" '
            f'pos="{cx-0.38:.3f} {cy:.3f} 0.64" material="rough_timber" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="{name}_jamb_r" type="box" size="0.045 0.07 0.64" '
            f'pos="{cx+0.26:.3f} {cy:.3f} 0.64" material="rough_timber" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="{dname}_beacon" type="sphere" size="0.042" '
            f'pos="{cx+0.36:.3f} {cy-0.08:.3f} 1.15" material="led_closed" contype="0" conaffinity="0"/>'
        )

        # Interior weathered wooden supply shelf (top surface at z = SHELF_TOP_Z = 0.34 m)
        parts.append(
            f'<geom name="{name}_shelf_c" type="box" size="0.34 0.19 {SHELF_TOP_Z*0.5:.3f}" '
            f'pos="{cx+0.04:.3f} {cy+0.20:.3f} {SHELF_TOP_Z*0.5:.3f}" group="3" friction="0.95 0.01 0.001"/>'
        )
        parts.append(
            f'<geom name="{name}_shelf_top_v" type="box" size="0.35 0.20 0.025" '
            f'pos="{cx+0.04:.3f} {cy+0.20:.3f} {SHELF_TOP_Z-0.025:.3f}" material="timber_planks" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="{name}_shelf_leg_l" type="box" size="0.04 0.17 {(SHELF_TOP_Z-0.04)*0.5:.3f}" '
            f'pos="{cx-0.24:.3f} {cy+0.20:.3f} {(SHELF_TOP_Z-0.04)*0.5:.3f}" material="rough_timber" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="{name}_shelf_leg_r" type="box" size="0.04 0.17 {(SHELF_TOP_Z-0.04)*0.5:.3f}" '
            f'pos="{cx+0.32:.3f} {cy+0.20:.3f} {(SHELF_TOP_Z-0.04)*0.5:.3f}" material="rough_timber" contype="0" conaffinity="0"/>'
        )

        # Real physical hinged wooden cottage door! Axis 0 0 -1 swings outward toward -Y (0..1.65 rad)
        llen = DOOR_LEAF_LEN
        hr = DOOR_HANDLE_R
        hz = DOOR_HANDLE_Z
        leaf_gap = 0.025
        leaf_half = 0.5 * (llen - leaf_gap)
        leaf_cx = leaf_gap + leaf_half
        parts.append(f"""
      <body name="{dname}" pos="{hx:.3f} {hy:.3f} 0.0">
        <joint name="{dname}_hinge" type="hinge" axis="0 0 -1" range="0.0 1.65" damping="0.35" frictionloss="0.18"/>
        <inertial pos="{leaf_cx:.3f} 0 0.30" mass="0.75" diaginertia="0.028 0.028 0.022"/>
        <!-- Door leaf collision (0.04..0.56 m Dutch cottage half-door clearing left jamb across 95 deg swing) + top latch lug at z=0.62 -->
        <geom name="{dname}_leaf_c" type="box" size="{leaf_half:.3f} 0.016 0.26" pos="{leaf_cx:.3f} 0 0.30" group="3" friction="0.6 0.01 0.001"/>
        <geom name="{dname}_lug_c" type="box" size="0.016 0.016 0.042" pos="{hr:.3f} -0.035 {hz:.3f}" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>
        <!-- Weathered wooden door leaf visual + iron hinges + bright brass top latch handle -->
        <geom name="{dname}_leaf_v" type="box" size="{leaf_half:.3f} 0.018 0.27" pos="{leaf_cx:.3f} 0 0.30" material="door_wood" contype="0" conaffinity="0"/>
        <geom name="{dname}_brace_t" type="box" size="{leaf_half*0.92:.3f} 0.023 0.028" pos="{leaf_cx:.3f} 0 0.51" material="rough_timber" contype="0" conaffinity="0"/>
        <geom name="{dname}_brace_b" type="box" size="{leaf_half*0.92:.3f} 0.023 0.028" pos="{leaf_cx:.3f} 0 0.12" material="rough_timber" contype="0" conaffinity="0"/>
        <geom name="{dname}_strap_t" type="box" size="0.11 0.026 0.018" pos="0.11 0 0.48" material="rusty_iron" contype="0" conaffinity="0"/>
        <geom name="{dname}_strap_b" type="box" size="0.11 0.026 0.018" pos="0.11 0 0.16" material="rusty_iron" contype="0" conaffinity="0"/>
        <geom name="{dname}_bracket" type="box" size="0.018 0.026 0.018" pos="{hr:.3f} -0.020 {hz-0.050:.3f}" material="rusty_iron" contype="0" conaffinity="0"/>
        <geom name="{dname}_lug_v" type="box" size="0.017 0.017 0.044" pos="{hr:.3f} -0.035 {hz:.3f}" material="handle_brass" contype="0" conaffinity="0"/>
        <site name="{dname}_handle" pos="{hr:.3f} -0.035 {hz:.3f}" size="0.009" rgba="1 0.7 0.1 0"/>
      </body>""")
    else:
        # Cottage 2 (open supply shed porch with wide double shelf bench holding 2 supplies)
        parts.append(
            f'<geom name="{name}_shelf_c" type="box" size="0.78 0.19 {SHELF_TOP_Z*0.5:.3f}" '
            f'pos="{cx:.3f} {cy+0.20:.3f} {SHELF_TOP_Z*0.5:.3f}" group="3" friction="0.95 0.01 0.001"/>'
        )
        parts.append(
            f'<geom name="{name}_shelf_top_v" type="box" size="0.80 0.20 0.025" '
            f'pos="{cx:.3f} {cy+0.20:.3f} {SHELF_TOP_Z-0.025:.3f}" material="timber_planks" contype="0" conaffinity="0"/>'
        )
        for lx in (cx - 0.70, cx, cx + 0.70):
            parts.append(
                f'<geom name="{name}_shelf_leg_{lx:.2f}" type="box" size="0.04 0.17 {(SHELF_TOP_Z-0.04)*0.5:.3f}" '
                f'pos="{lx:.3f} {cy+0.20:.3f} {(SHELF_TOP_Z-0.04)*0.5:.3f}" material="rough_timber" contype="0" conaffinity="0"/>'
            )

    return "\n    ".join(parts)


def _build_fence_xml(fence: dict) -> str:
    """Weathered Eastern-European timber plank fence backed by dense dark pine hedge foliage."""
    name = fence["name"]
    x0, x1 = fence["x_min"], fence["x_max"]
    yc = fence["y_center"]
    ht = fence["half_t"]
    h = fence["height"]
    mid = 0.5 * (x0 + x1)
    hl = 0.5 * (x1 - x0)

    parts = [
        f'<geom name="{name}_c" type="box" size="{hl:.3f} {ht:.3f} {h*0.5:.3f}" pos="{mid:.3f} {yc:.3f} {h*0.5:.3f}" group="3"/>',
        # Timber fence rails + plank panels
        f'<geom name="{name}_planks" type="box" size="{hl:.3f} 0.045 {h*0.44:.3f}" pos="{mid:.3f} {yc:.3f} {h*0.44:.3f}" material="timber_planks" contype="0" conaffinity="0"/>',
        f'<geom name="{name}_rail_t" type="box" size="{hl+0.02:.3f} 0.055 0.035" pos="{mid:.3f} {yc:.3f} {h*0.78:.3f}" material="rough_timber" contype="0" conaffinity="0"/>',
        f'<geom name="{name}_rail_b" type="box" size="{hl+0.02:.3f} 0.055 0.035" pos="{mid:.3f} {yc:.3f} {h*0.20:.3f}" material="rough_timber" contype="0" conaffinity="0"/>',
    ]
    # Vertical timber posts and tufted pine hedge clumps along the fence line
    n_posts = max(3, int(round((x1 - x0) / 0.85)) + 1)
    for k in range(n_posts):
        px = x0 + (x1 - x0) * (k / max(1, n_posts - 1))
        parts.append(
            f'<geom name="{name}_post_{k}" type="box" size="0.055 0.065 {h*0.50:.3f}" '
            f'pos="{px:.3f} {yc:.3f} {h*0.50:.3f}" material="rough_timber" contype="0" conaffinity="0"/>'
        )
    n_hedges = max(3, int(round((x1 - x0) / 0.65)))
    for k in range(n_hedges):
        hx = x0 + 0.30 + (x1 - x0 - 0.60) * (k / max(1, n_hedges - 1)) if n_hedges > 1 else mid
        hz = 0.52 + 0.08 * ((k % 3) - 1)
        sy = yc + (0.04 if k % 2 == 0 else -0.04)
        parts.append(
            f'<geom name="{name}_hedge_{k}" type="ellipsoid" size="0.34 0.14 {hz:.2f}" '
            f'pos="{hx:.3f} {sy:.3f} {hz*0.85:.2f}" material="pine_hedge" contype="0" conaffinity="0"/>'
        )
    return "\n    ".join(parts)


def _build_stash_crate_xml(crate: dict) -> str:
    """Weathered wooden 4-compartment Extraction Stash Crate nestled in the SW pine treeline."""
    cx, cy = crate["pos"]
    hx, hy = crate["half_x"], crate["half_y"]
    dz = CRATE_DECK_Z

    parts = [
        # Solid wooden crate body (top deck at z = CRATE_DECK_Z = 0.26 m)
        f'<geom name="stash_base_c" type="box" size="{hx:.3f} {hy:.3f} {dz*0.5:.3f}" pos="{cx:.3f} {cy:.3f} {dz*0.5:.3f}" group="3" friction="0.95 0.01 0.001"/>',
        f'<geom name="stash_base_v" type="box" size="{hx:.3f} {hy:.3f} {dz*0.5:.3f}" pos="{cx:.3f} {cy:.3f} {dz*0.5:.3f}" material="timber_planks" contype="0" conaffinity="0"/>',
        # Low wooden tray rim rails around the back & ends (front kept low for clean placement & camera view)
        f'<geom name="stash_rim_back" type="box" size="{hx+0.02:.3f} 0.022 0.036" pos="{cx:.3f} {cy-hy-0.01:.3f} {dz+0.030:.3f}" material="rough_timber" contype="0" conaffinity="0"/>',
        f'<geom name="stash_rim_l" type="box" size="0.022 {hy+0.02:.3f} 0.036" pos="{cx-hx-0.01:.3f} {cy:.3f} {dz+0.030:.3f}" material="rough_timber" contype="0" conaffinity="0"/>',
        f'<geom name="stash_rim_r" type="box" size="0.022 {hy+0.02:.3f} 0.036" pos="{cx+hx+0.01:.3f} {cy:.3f} {dz+0.030:.3f}" material="rough_timber" contype="0" conaffinity="0"/>',
        # Visual extraction ground tarp / beacon corner posts framing the treeline stash
        f'<geom name="stash_tarp" type="box" size="{hx+0.36:.3f} {hy+0.26:.3f} 0.004" pos="{cx:.3f} {cy+0.08:.3f} 0.004" material="stash_tarp" contype="0" conaffinity="0"/>',
        f'<geom name="stash_post_l" type="cylinder" size="0.035 0.48" pos="{cx-hx-0.16:.3f} {cy-hy-0.06:.3f} 0.48" material="rough_timber" contype="0" conaffinity="0"/>',
        f'<geom name="stash_post_r" type="cylinder" size="0.035 0.48" pos="{cx+hx+0.16:.3f} {cy-hy-0.06:.3f} 0.48" material="rough_timber" contype="0" conaffinity="0"/>',
    ]
    # 4 recessed compartment pads + individual slot LED indicators (turn emerald when packed!)
    for sl in crate["slots"]:
        idx = sl["index"]
        sx, sy, _ = sl["pos"]
        parts.append(
            f'<geom name="stash_slot_pad_{idx}" type="box" size="0.105 0.125 0.003" '
            f'pos="{sx:.3f} {sy:.3f} {dz+0.003:.3f}" material="slot_empty" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="stash_slot_led_{idx}" type="sphere" size="0.024" '
            f'pos="{sx:.3f} {sy-hy-0.01:.3f} {dz+0.082:.3f}" material="led_closed" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<site name="stash_slot_{idx}" pos="{sx:.3f} {sy:.3f} {dz:.3f}" size="0.015" rgba="0.2 0.9 0.3 0"/>'
        )
    return "\n    ".join(parts)


def _build_pine_treeline_xml() -> str:
    """Dark Eastern-European spruce/pine treeline framing the village clearing (visual only, outside arena)."""
    trees = [
        # North dense treeline backdrop behind the cottages
        (-5.6, 4.55, 1.15), (-4.4, 4.65, 1.30), (-2.1, 4.55, 1.22),
        (-1.1, 4.70, 1.08), (1.1, 4.70, 1.26), (2.2, 4.55, 1.14),
        (4.5, 4.62, 1.28), (5.6, 4.50, 1.18),
        # West & East forest flank trees outside outer containment walls
        (-6.55, 3.3, 1.20), (-6.60, 1.6, 1.10), (-6.55, -0.4, 1.25),
        (-6.60, -2.5, 1.15), (-6.45, -4.3, 1.22),
        (6.55, 3.2, 1.18), (6.60, 1.2, 1.24), (6.55, -0.9, 1.12),
        (6.60, -2.9, 1.20), (6.45, -4.3, 1.15),
    ]
    parts: list[str] = []
    for i, (tx, ty, sc) in enumerate(trees):
        jx = 0.06 * math.sin(i * 2.1)
        jy = 0.06 * math.cos(i * 1.7)
        parts.append(
            f'<geom name="pine_trunk_{i}" type="cylinder" size="{0.11*sc:.2f} {0.72*sc:.2f}" '
            f'pos="{tx:.2f} {ty:.2f} {0.72*sc:.2f}" material="rough_timber" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="pine_tier1_{i}" type="ellipsoid" size="{0.76*sc:.2f} {0.72*sc:.2f} {0.42*sc:.2f}" '
            f'pos="{tx+jx:.2f} {ty+jy:.2f} {1.25*sc:.2f}" material="pine_canopy_dark" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="pine_tier2_{i}" type="ellipsoid" size="{0.56*sc:.2f} {0.58*sc:.2f} {0.38*sc:.2f}" '
            f'pos="{tx-jx*0.7:.2f} {ty+jy*0.5:.2f} {1.78*sc:.2f}" material="pine_canopy" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="pine_tier3_{i}" type="ellipsoid" size="{0.36*sc:.2f} {0.34*sc:.2f} {0.34*sc:.2f}" '
            f'pos="{tx+jx*0.5:.2f} {ty-jy*0.6:.2f} {2.24*sc:.2f}" material="pine_canopy_dark" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="pine_tier4_{i}" type="ellipsoid" size="{0.18*sc:.2f} {0.18*sc:.2f} {0.28*sc:.2f}" '
            f'pos="{tx:.2f} {ty:.2f} {2.62*sc:.2f}" material="pine_canopy" contype="0" conaffinity="0"/>'
        )
    return "\n    ".join(parts)


def _build_props_xml(layout: dict) -> str:
    """Rural Eastern-European village props (stone well, firewood pile, rusty barrels) clear of lanes."""
    parts: list[str] = []
    for idx, pr in enumerate(layout["props"]):
        px, py = pr["pos"]
        kind = pr["kind"]
        if kind == "well":
            parts.append(f'<geom name="prop_{idx}_c" type="cylinder" size="0.30 0.35" pos="{px:.3f} {py:.3f} 0.35" group="3"/>')
            parts.append(f'<geom name="prop_{idx}_base" type="cylinder" size="0.30 0.32" pos="{px:.3f} {py:.3f} 0.32" material="stone_well" contype="0" conaffinity="0"/>')
            parts.append(f'<geom name="prop_{idx}_post_l" type="box" size="0.04 0.04 0.50" pos="{px-0.25:.3f} {py:.3f} 0.80" material="rough_timber" contype="0" conaffinity="0"/>')
            parts.append(f'<geom name="prop_{idx}_post_r" type="box" size="0.04 0.04 0.50" pos="{px+0.25:.3f} {py:.3f} 0.80" material="rough_timber" contype="0" conaffinity="0"/>')
            parts.append(f'<geom name="prop_{idx}_roof" type="box" size="0.38 0.30 0.04" pos="{px:.3f} {py:.3f} 1.32" material="corrugated_roof" contype="0" conaffinity="0"/>')
        elif kind == "woodpile":
            parts.append(f'<geom name="prop_{idx}_c" type="box" size="0.32 0.24 0.24" pos="{px:.3f} {py:.3f} 0.24" group="3"/>')
            for row, zc in enumerate((0.10, 0.24, 0.36)):
                for col in range(3 - (row == 2)):
                    lx = px - 0.16 + 0.16 * col + (0.08 if row == 2 else 0.0)
                    parts.append(
                        f'<geom name="prop_{idx}_log_{row}_{col}" type="cylinder" size="0.075 0.22" '
                        f'pos="{lx:.3f} {py:.3f} {zc:.2f}" euler="1.5708 0 0" material="rough_timber" contype="0" conaffinity="0"/>'
                    )
        else:
            parts.append(f'<geom name="prop_{idx}_c" type="box" size="0.28 0.16 0.34" pos="{px:.3f} {py:.3f} 0.34" group="3"/>')
            parts.append(f'<geom name="prop_{idx}_b1" type="cylinder" size="0.14 0.32" pos="{px-0.14:.3f} {py:.3f} 0.32" material="rusty_iron" contype="0" conaffinity="0"/>')
            parts.append(f'<geom name="prop_{idx}_b2" type="cylinder" size="0.14 0.30" pos="{px+0.15:.3f} {py:.3f} 0.30" material="barrel_blue" contype="0" conaffinity="0"/>')
    return "\n    ".join(parts)


def _build_infected_xml() -> str:
    """Articulated patrolling Infected Villager with physical slide+yaw joints & directional vision cone."""
    cone_geoms: list[str] = []
    reach_vis = 1.08  # Crisp directional sight wedge staying cleanly inside the gravel street between fences
    half_rad = math.radians(52.0)
    for k, ang in enumerate((-half_rad, half_rad)):
        ex, ey = reach_vis * math.cos(ang), reach_vis * math.sin(ang)
        cone_geoms.append(
            f'<geom name="inf_cone_{k}" type="capsule" fromto="0.30 0 0.025 {ex:.3f} {ey:.3f} 0.025" '
            f'size="0.022" material="cone_patrol" contype="0" conaffinity="0"/>'
        )
    n_arc = 7
    for k in range(n_arc):
        a0 = -half_rad + (2.0 * half_rad) * (k / n_arc)
        a1 = -half_rad + (2.0 * half_rad) * ((k + 1) / n_arc)
        cone_geoms.append(
            f'<geom name="inf_arc_{k}" type="capsule" '
            f'fromto="{reach_vis*math.cos(a0):.3f} {reach_vis*math.sin(a0):.3f} 0.025 '
            f'{reach_vis*math.cos(a1):.3f} {reach_vis*math.sin(a1):.3f} 0.025" '
            f'size="0.026" material="cone_patrol" contype="0" conaffinity="0"/>'
        )
    cone_xml = "\n      ".join(cone_geoms)

    return f"""
    <body name="infected" pos="0 0 0">
      <joint name="inf_x" type="slide" axis="1 0 0" damping="22"/>
      <joint name="inf_y" type="slide" axis="0 1 0" damping="22"/>
      <joint name="inf_yaw" type="hinge" axis="0 0 1" damping="6"/>
      <inertial pos="0 0 0.85" mass="65.0" diaginertia="8.0 8.0 2.5"/>
      <!-- Physical collision cylinder (65 kg) -->
      <geom name="infected_c" type="cylinder" size="0.21 0.82" pos="0 0 0.84" group="3" friction="0.4 0.01 0.001"/>
      <!-- Hunched Eastern-European rural Infected villager silhouette (facing local +X) -->
      <geom name="inf_leg_l" type="capsule" fromto="-0.03 0.09 0.08 0.01 0.09 0.78" size="0.066" material="inf_pants" contype="0" conaffinity="0"/>
      <geom name="inf_leg_r" type="capsule" fromto="0.04 -0.09 0.08 0.00 -0.09 0.78" size="0.066" material="inf_pants" contype="0" conaffinity="0"/>
      <geom name="inf_boot_l" type="box" size="0.10 0.055 0.04" pos="0.01 0.09 0.04" material="dark_canvas" contype="0" conaffinity="0"/>
      <geom name="inf_boot_r" type="box" size="0.10 0.055 0.04" pos="0.06 -0.09 0.04" material="dark_canvas" contype="0" conaffinity="0"/>
      <geom name="inf_pelvis" type="box" size="0.10 0.16 0.09" pos="0.0 0 0.82" material="inf_pants" contype="0" conaffinity="0"/>
      <geom name="inf_torso" type="capsule" fromto="0.0 0 0.88 0.11 0 1.38" size="0.165" material="inf_coat" contype="0" conaffinity="0"/>
      <geom name="inf_shoulders" type="capsule" fromto="0.11 -0.20 1.36 0.11 0.20 1.36" size="0.085" material="inf_coat" contype="0" conaffinity="0"/>
      <geom name="inf_head" type="sphere" size="0.115" pos="0.19 0 1.56" material="inf_skin" contype="0" conaffinity="0"/>
      <geom name="inf_cap" type="cylinder" size="0.118 0.045" pos="0.19 0 1.64" material="dark_canvas" contype="0" conaffinity="0"/>
      <geom name="inf_eye_l" type="sphere" size="0.022" pos="0.29 0.042 1.58" material="inf_eye_glow" contype="0" conaffinity="0"/>
      <geom name="inf_eye_r" type="sphere" size="0.022" pos="0.29 -0.042 1.58" material="inf_eye_glow" contype="0" conaffinity="0"/>
      <geom name="inf_arm_l" type="capsule" fromto="0.11 0.22 1.34 0.35 0.20 1.07" size="0.048" material="inf_coat" contype="0" conaffinity="0"/>
      <geom name="inf_arm_r" type="capsule" fromto="0.11 -0.22 1.34 0.35 -0.20 1.07" size="0.048" material="inf_coat" contype="0" conaffinity="0"/>
      <geom name="inf_hand_l" type="sphere" size="0.044" pos="0.38 0.19 1.04" material="inf_skin" contype="0" conaffinity="0"/>
      <geom name="inf_hand_r" type="sphere" size="0.044" pos="0.38 -0.19 1.04" material="inf_skin" contype="0" conaffinity="0"/>
      <geom name="inf_status_ring" type="cylinder" size="0.36 0.012" pos="0 0 0.016" material="cone_patrol" contype="0" conaffinity="0"/>
      {cone_xml}
      <site name="infected_eye" pos="0.22 0 1.55" size="0.012" rgba="1 0.5 0 0"/>
    </body>"""


def build_model(layout: dict) -> mujoco.MjModel:
    """Compile the complete MuJoCo 4.2.0 MjModel for `layout`."""
    panda = _load_panda_sections()
    assets = _load_assets()

    hx, hy = ARENA_HALF_X, ARENA_HALF_Y
    main_cam_pos = (0.0, -9.85, 8.65)
    main_cam_tgt = (0.0, 0.10, 0.35)
    main_xyaxes = _camera_xyaxes(main_cam_pos, main_cam_tgt)

    # Per-cottage weathered plaster materials
    cot_mats = []
    for c in layout["cottages"]:
        r, g, b = c["wall_tint"]
        cot_mats.append(
            f'<material name="{c["name"]}_plaster" texture="tex_plaster" texrepeat="2 1" '
            f'rgba="{r:.3f} {g:.3f} {b:.3f} 1" specular="0.04" shininess="0.06"/>'
        )
    cot_mats_xml = "\n    ".join(cot_mats)

    cottages_xml = "\n    ".join(_build_cottage_xml(c) for c in layout["cottages"])
    fences_xml = "\n    ".join(_build_fence_xml(f) for f in layout["fences"])
    supplies_xml = "\n    ".join(_build_supply_xml(s) for s in layout["supplies"])
    stash_xml = _build_stash_crate_xml(layout["stash_crate"])
    trees_xml = _build_pine_treeline_xml()
    props_xml = _build_props_xml(layout)
    inf_xml = _build_infected_xml()

    st = float(layout.get("sky_tint", 0.0))
    sky1 = f"{0.46+st:.3f} {0.51+st:.3f} {0.57+st:.3f}"
    sky2 = f"{0.24+st:.3f} {0.28+st:.3f} {0.32+st:.3f}"

    xml = f"""<mujoco model="dayz_quiet_scavenge">
  <compiler angle="radian" meshdir="assets" texturedir="textures" autolimits="true"/>
  <option timestep="0.002" integrator="implicitfast" cone="elliptic" impratio="10"/>

  <visual>
    <global offwidth="1280" offheight="720" azimuth="90" elevation="-35"/>
    <quality shadowsize="4096"/>
    <headlight ambient="0.24 0.25 0.27" diffuse="0.26 0.27 0.28" specular="0.04 0.04 0.04"/>
    <map fogstart="26" fogend="52" znear="0.002" zfar="25"/>
  </visual>

  <default>
    {panda["default"]}
  </default>

  <asset>
    {panda["asset"]}
    <!-- Overcast Eastern-European Chernarus twilight skybox -->
    <texture name="skybox" type="skybox" builtin="gradient" rgb1="{sky1}" rgb2="{sky2}" width="256" height="256"/>

    <!-- Original procedural ground & pine foliage + 6 Poly Haven CC0 1K textures -->
    <texture name="tex_ground" type="2d" file="chernarus_ground.png"/>
    <texture name="tex_foliage" type="2d" file="pine_foliage.png"/>
    <texture name="tex_plaster" type="2d" file="painted_plaster_wall_diff_1k.png"/>
    <texture name="tex_planks" type="2d" file="brown_planks_03_diff_1k.png"/>
    <texture name="tex_rough_wood" type="2d" file="rough_wood_diff_1k.png"/>
    <texture name="tex_corrugated" type="2d" file="corrugated_iron_diff_1k.png"/>
    <texture name="tex_concrete" type="2d" file="concrete_floor_worn_001_diff_1k.png"/>
    <texture name="tex_rusty" type="2d" file="rusty_metal_02_diff_1k.png"/>

    <material name="village_ground" texture="tex_ground" texrepeat="1 1" reflectance="0.0" specular="0.04" shininess="0.06" rgba="1 1 1 1"/>
    <material name="forest_skirt" texture="tex_foliage" texrepeat="18 18" reflectance="0.0" specular="0.02" shininess="0.04" rgba="0.72 0.78 0.68 1"/>
    <material name="pine_canopy" texture="tex_foliage" texrepeat="2 2" rgba="0.88 0.94 0.86 1" specular="0.03" shininess="0.05"/>
    <material name="pine_canopy_dark" texture="tex_foliage" texrepeat="2 2" rgba="0.64 0.72 0.64 1" specular="0.02" shininess="0.04"/>
    <material name="pine_hedge" texture="tex_foliage" texrepeat="3 2" rgba="0.96 1.00 0.92 1" specular="0.03" shininess="0.05"/>
    <material name="timber_planks" texture="tex_planks" texrepeat="2 1" rgba="0.84 0.76 0.66 1" specular="0.05" shininess="0.08"/>
    <material name="door_wood" texture="tex_planks" texrepeat="1 1" rgba="0.68 0.50 0.34 1" specular="0.06" shininess="0.10"/>
    <material name="rough_timber" texture="tex_rough_wood" texrepeat="2 2" rgba="0.68 0.60 0.50 1" specular="0.04" shininess="0.06"/>
    <material name="corrugated_roof" texture="tex_corrugated" texrepeat="3 2" rgba="0.58 0.54 0.50 1" specular="0.22" shininess="0.28"/>
    <material name="stone_well" texture="tex_concrete" texrepeat="2 2" rgba="0.68 0.69 0.67 1" specular="0.05" shininess="0.08"/>
    <material name="rusty_iron" texture="tex_rusty" texrepeat="1 1" rgba="0.72 0.60 0.50 1" specular="0.22" shininess="0.25"/>
    {cot_mats_xml}

    <!-- Architectural accents, supplies, rover, & Infected materials -->
    <material name="window_glass" rgba="0.16 0.22 0.26 1" specular="0.45" shininess="0.65"/>
    <material name="window_trim" rgba="0.84 0.85 0.82 1" specular="0.06" shininess="0.08"/>
    <material name="handle_brass" rgba="0.94 0.72 0.20 1" specular="0.45" shininess="0.55"/>
    <material name="stash_tarp" rgba="0.24 0.31 0.22 1" specular="0.04" shininess="0.06"/>
    <material name="slot_empty" rgba="0.24 0.22 0.20 1" specular="0.04" shininess="0.06"/>
    <material name="slot_packed" rgba="0.18 0.62 0.28 1" specular="0.08" shininess="0.12"/>
    <material name="led_closed" rgba="0.92 0.58 0.14 1" emission="0.42"/>
    <material name="led_open" rgba="0.18 0.90 0.38 1" emission="0.72"/>
    <material name="barrel_blue" rgba="0.20 0.34 0.48 1" specular="0.24" shininess="0.30"/>

    <!-- Supply materials -->
    <material name="beans_red" rgba="0.82 0.18 0.14 1" specular="0.32" shininess="0.42"/>
    <material name="beans_label" rgba="0.94 0.88 0.74 1" specular="0.12" shininess="0.18"/>
    <material name="tin_metal" rgba="0.78 0.80 0.82 1" specular="0.52" shininess="0.62"/>
    <material name="canteen_olive" rgba="0.27 0.38 0.20 1" specular="0.22" shininess="0.30"/>
    <material name="canteen_cap" rgba="0.18 0.22 0.18 1" specular="0.26" shininess="0.32"/>
    <material name="dark_canvas" rgba="0.15 0.15 0.14 1" specular="0.06" shininess="0.08"/>
    <material name="bandage_white" rgba="0.94 0.93 0.88 1" specular="0.08" shininess="0.12"/>
    <material name="med_red_cross" rgba="0.86 0.12 0.12 1" specular="0.18" shininess="0.25"/>
    <material name="tool_caddy" rgba="0.24 0.25 0.27 1" specular="0.22" shininess="0.28"/>
    <material name="crowbar_red" rgba="0.84 0.16 0.12 1" specular="0.42" shininess="0.52"/>

    <!-- Mobile Franka rover materials -->
    <material name="base_chassis_mat" rgba="0.28 0.31 0.34 1" specular="0.30" shininess="0.38"/>
    <material name="base_accent" rgba="0.24 0.46 0.32 1" specular="0.24" shininess="0.32"/>
    <material name="safety_amber" rgba="0.92 0.72 0.14 1" specular="0.22" shininess="0.28"/>
    <material name="rubber_wheel" rgba="0.10 0.10 0.11 1" specular="0.06" shininess="0.10"/>

    <!-- Patrolling Infected materials -->
    <material name="inf_coat" rgba="0.26 0.28 0.24 1" specular="0.05" shininess="0.08"/>
    <material name="inf_pants" rgba="0.18 0.20 0.24 1" specular="0.05" shininess="0.08"/>
    <material name="inf_skin" rgba="0.52 0.55 0.48 1" specular="0.08" shininess="0.12"/>
    <material name="inf_eye_glow" rgba="1.0 0.74 0.18 1" emission="0.88"/>
    <material name="cone_patrol" rgba="0.96 0.70 0.16 0.55" emission="0.25"/>
    <material name="cone_alert" rgba="0.98 0.18 0.12 0.76" emission="0.52"/>
  </asset>

  <worldbody>
    <!-- Overcast Eastern-European skylight with crisp shadows + cool sky fill -->
    <light name="overcast_key" directional="true" pos="2.5 -4.5 10.5" dir="-0.18 0.34 -0.92" diffuse="0.72 0.73 0.74" specular="0.18 0.19 0.20" castshadow="true"/>
    <light name="cool_fill" directional="true" pos="-4.0 3.0 8.0" dir="0.35 -0.25 -0.90" diffuse="0.30 0.33 0.38" specular="0.06 0.06 0.08" castshadow="false"/>
    <light name="cottage_fill" directional="false" pos="0.0 2.6 3.8" dir="0 0 -1" diffuse="0.32 0.30 0.26" specular="0.06 0.06 0.06" attenuation="0.02 0.02 0.008" castshadow="false"/>

    <!-- Main overview camera -->
    <camera name="main_cam" pos="{main_cam_pos[0]:.3f} {main_cam_pos[1]:.3f} {main_cam_pos[2]:.3f}" xyaxes="{main_xyaxes}" fovy="46"/>

    <!-- Physics ground plane (dark forest humus skirt outside clearing) + textured Chernarus village clearing -->
    <geom name="floor_c" type="plane" size="24 24 0.1" group="3" friction="0.88 0.01 0.001"/>
    <geom name="floor_skirt_v" type="plane" size="24 24 0.1" pos="0 0 -0.010" material="forest_skirt" contype="0" conaffinity="0"/>
    <geom name="floor_v" type="box" size="8.0 6.0 0.004" pos="0 0 -0.004" material="village_ground" contype="0" conaffinity="0"/>

    <!-- Outer perimeter containment collision walls (hidden) + rustic perimeter boundary rails -->
    <geom name="outer_n_c" type="box" size="{hx+0.6:.2f} 0.30 1.80" pos="0 {hy+0.30:.2f} 1.80" group="3"/>
    <geom name="outer_s_c" type="box" size="{hx+0.6:.2f} 0.30 1.80" pos="0 {-hy-0.30:.2f} 1.80" group="3"/>
    <geom name="outer_w_c" type="box" size="0.30 {hy+0.6:.2f} 1.80" pos="{-hx-0.30:.2f} 0 1.80" group="3"/>
    <geom name="outer_e_c" type="box" size="0.30 {hy+0.6:.2f} 1.80" pos="{hx+0.30:.2f} 0 1.80" group="3"/>

    <!-- Low perimeter timber curb along West/East edges (South kept open for main_cam!) -->
    <geom name="curb_w_v" type="box" size="0.08 {hy:.2f} 0.18" pos="{-hx-0.08:.2f} 0 0.18" material="rough_timber" contype="0" conaffinity="0"/>
    <geom name="curb_e_v" type="box" size="0.08 {hy:.2f} 0.18" pos="{hx+0.08:.2f} 0 0.18" material="rough_timber" contype="0" conaffinity="0"/>
    <geom name="curb_n_v" type="box" size="{hx+0.16:.2f} 0.08 0.30" pos="0 {hy+0.08:.2f} 0.30" material="rough_timber" contype="0" conaffinity="0"/>

    {cottages_xml}
    {fences_xml}
    {stash_xml}
    {supplies_xml}
    {trees_xml}
    {props_xml}
    {inf_xml}

    <!-- Real Franka Emika Panda mounted on a 0.50 m x 0.50 m wheeled mobile rover base -->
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
      <geom name="base_pedestal" type="cylinder" size="0.115 0.022" pos="0 0 0.24" material="tin_metal" contype="0" conaffinity="0"/>
      <geom name="base_battery" type="box" size="0.075 0.15 0.055" pos="-0.165 0 0.265" material="dark_canvas" contype="0" conaffinity="0"/>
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
    <velocity name="act_base_yaw" joint="base_yaw" kv="120" forcerange="-180 180"/>
    <velocity name="act_inf_x" joint="inf_x" kv="240" forcerange="-350 350"/>
    <velocity name="act_inf_y" joint="inf_y" kv="240" forcerange="-350 350"/>
    <velocity name="act_inf_yaw" joint="inf_yaw" kv="60" forcerange="-90 90"/>
    {panda["actuator"]}
  </actuator>

  <contact>
    {panda["contact"]}
    <exclude body1="robot_base" body2="link0"/>
  </contact>
</mujoco>"""

    return mujoco.MjModel.from_xml_string(xml, assets)
