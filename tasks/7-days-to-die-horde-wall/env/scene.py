"""Photorealistic Dusk Blood Moon MuJoCo MJCF scene builder for 7 Days to Die.

Loads the real Franka Emika Panda from `env/panda/{panda.xml,panda_assets.zip}`
and all 6 Poly Haven CC0 1K textures from `env/textures/` into MuJoCo via
`MjModel.from_xml_string(xml, assets=...)` using flat basenames ONLY.
Imported lazily inside `env/sim.py` so pure-Python CI tests need no simulator.
"""

from __future__ import annotations

import io
import math
import pathlib
import xml.etree.ElementTree as ET
import zipfile

import mujoco
from PIL import Image

from env.layout import (
    ARENA_HALF_X,
    ARENA_HALF_Y,
    BAY_LATCH_LEN,
    BAY_LATCH_LOCAL,
    PARTITION_HALF_T,
    PARTITION_X,
)

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent
PANDA_DIR = TASK_DIR / "env" / "panda"
TEXTURES_DIR = TASK_DIR / "env" / "textures"

TEXTURE_FILES = (
    "concrete_floor_worn_001_diff_1k.jpg",
    "brown_planks_03_diff_1k.jpg",
    "rough_wood_diff_1k.jpg",
    "corrugated_iron_diff_1k.jpg",
    "rusty_metal_02_diff_1k.jpg",
    "metal_plate_02_diff_1k.jpg",
)

_ASSET_CACHE: dict[str, bytes] | None = None
_PANDA_SECTIONS: dict[str, str] | None = None


def _load_assets() -> dict[str, bytes]:
    """Load Panda meshes and Poly Haven textures once with flat basenames ONLY."""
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

    # Real Franka Emika Hand split-tendon actuator: +-100 N total (50 N/finger, within 70 N continuous / 140 N max)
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


def _build_panel_xml(panel: dict) -> str:
    """Reinforcement panel (timber or forged steel) with stable flat foot and top parallel grasp handle."""
    name = panel["name"]
    mat_type = panel["material"]
    mass = float(panel["mass"])
    px, py, pz = panel["pos"]
    yaw = float(panel["yaw"])
    cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)

    if mat_type == "timber":
        slab_mat = "timber_planks"
        frame_mat = "rough_timber"
        strap_mat = "rusty_iron"
        handle_mat = "amber_grip"
        ixx, iyy, izz = 0.011, 0.008, 0.008
    else:
        slab_mat = "forged_steel"
        frame_mat = "rusty_iron"
        strap_mat = "steel_dark"
        handle_mat = "steel_grip"
        ixx, iyy, izz = 0.019, 0.014, 0.014

    return f"""
    <body name="{name}" pos="{px:.3f} {py:.3f} {pz:.3f}" quat="{cq:.6f} 0 0 {sq:.6f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 0.145" mass="{mass:.2f}" diaginertia="{ixx:.4f} {iyy:.4f} {izz:.4f}"/>
      <!-- Convex collision primitives (group 3 hidden from renderer) -->
      <geom name="{name}_foot_c" type="box" size="0.085 0.180 0.012" pos="0 0 0.012" group="3" friction="0.95 0.01 0.001"/>
      <geom name="{name}_slab_c" type="box" size="0.020 0.178 0.158" pos="0 0 0.182" group="3" friction="0.85 0.01 0.001"/>
      <geom name="{name}_post_l_c" type="box" size="0.016 0.014 0.036" pos="0 -0.078 0.376" group="3"/>
      <geom name="{name}_post_r_c" type="box" size="0.016 0.014 0.036" pos="0  0.078 0.376" group="3"/>
      <geom name="{name}_handle_c" type="box" size="0.018 0.072 0.022" pos="0 0 0.415" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>
      <!-- Detailed visual panel assembly (group 0, non-colliding) -->
      <geom name="{name}_v_foot" type="box" size="0.084 0.179 0.012" pos="0 0 0.012" material="{frame_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_slab" type="box" size="0.019 0.176 0.155" pos="0 0 0.182" material="{slab_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_rail_b" type="box" size="0.024 0.178 0.020" pos="0 0 0.050" material="{frame_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_rail_m" type="box" size="0.024 0.178 0.018" pos="0 0 0.182" material="{strap_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_rail_t" type="box" size="0.024 0.178 0.020" pos="0 0 0.322" material="{frame_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_brace_l" type="box" size="0.025 0.022 0.155" pos="0 -0.156 0.182" material="{frame_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_brace_r" type="box" size="0.025 0.022 0.155" pos="0  0.156 0.182" material="{frame_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_l" type="box" size="0.016 0.014 0.035" pos="0 -0.078 0.374" material="{strap_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_r" type="box" size="0.016 0.014 0.035" pos="0  0.078 0.374" material="{strap_mat}" contype="0" conaffinity="0"/>
      <geom name="{name}_v_handle" type="box" size="0.018 0.088 0.018" pos="0 0 0.415" material="{handle_mat}" contype="0" conaffinity="0"/>
      <site name="{name}_handle" pos="0 0 0.415" size="0.008" rgba="0.2 1 0.2 0"/>
    </body>"""


def _build_bay_xml(bay: dict) -> str:
    """Breached timber perimeter wall bay with recessed slot guides and real hinged iron crossbar."""
    name = bay["name"]
    bx, by = bay["pos"]
    yaw = float(bay["yaw"])
    cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)
    lx, ly, lz = BAY_LATCH_LOCAL
    llen = BAY_LATCH_LEN

    return f"""
    <body name="{name}" pos="{bx:.3f} {by:.3f} 0.0" quat="{cq:.6f} 0 0 {sq:.6f}">
      <!-- Collision framing: sturdy left/right timber posts + recessed slot cheek guides + rear stop -->
      <geom name="{name}_post_l_c" type="box" size="0.075 0.110 0.78" pos="-0.35 0.02 0.78" group="3"/>
      <geom name="{name}_post_r_c" type="box" size="0.075 0.110 0.78" pos=" 0.35 0.02 0.78" group="3"/>
      <geom name="{name}_cheek_l_c" type="box" size="0.020 0.095 0.14" pos="-0.255 0.03 0.14" group="3"/>
      <geom name="{name}_cheek_r_c" type="box" size="0.020 0.095 0.14" pos=" 0.255 0.03 0.14" group="3"/>
      <geom name="{name}_backstop_c" type="box" size="0.30 0.045 0.06" pos="0.0 0.185 0.06" group="3"/>
      <!-- Detailed visual timber bay frame & jagged breach opening -->
      <geom name="{name}_post_l_v" type="box" size="0.078 0.105 0.80" pos="-0.35 0.02 0.80" material="rough_timber" contype="0" conaffinity="0"/>
      <geom name="{name}_post_r_v" type="box" size="0.078 0.105 0.80" pos=" 0.35 0.02 0.80" material="rough_timber" contype="0" conaffinity="0"/>
      <geom name="{name}_lintel_v" type="box" size="0.46 0.115 0.09" pos="0.0 0.02 1.48" material="rough_timber" contype="0" conaffinity="0"/>
      <geom name="{name}_plank_top" type="box" size="0.30 0.040 0.14" pos="0.0 0.08 1.28" material="timber_planks" contype="0" conaffinity="0"/>
      <geom name="{name}_splinter_1" type="box" size="0.055 0.035 0.11" pos="-0.17 0.08 1.11" euler="0 0.14 0" material="timber_planks" contype="0" conaffinity="0"/>
      <geom name="{name}_splinter_2" type="box" size="0.050 0.035 0.09" pos=" 0.14 0.08 1.13" euler="0 -0.18 0" material="timber_planks" contype="0" conaffinity="0"/>
      <geom name="{name}_cheek_l_v" type="box" size="0.024 0.095 0.18" pos="-0.255 0.03 0.18" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_cheek_r_v" type="box" size="0.024 0.095 0.18" pos=" 0.255 0.03 0.18" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_backstop_v" type="box" size="0.28 0.045 0.06" pos="0.0 0.185 0.06" material="rough_timber" contype="0" conaffinity="0"/>
      <geom name="{name}_sill_pad" type="box" size="0.25 0.13 0.002" pos="0.0 0.0 0.005" material="bay_sill_breach" contype="0" conaffinity="0"/>
      <geom name="{name}_floor_mark" type="box" size="0.28 0.022 0.002" pos="0.0 -0.15 0.005" material="safety_amber" contype="0" conaffinity="0"/>
      <!-- Left post catch-bracket & status beacon lamp -->
      <geom name="{name}_catch_bracket" type="box" size="0.035 0.070 0.055" pos="-0.29 -0.17 0.44" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_beacon_mount" type="box" size="0.045 0.055 0.035" pos="-0.35 -0.11 1.24" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_beacon_lamp" type="sphere" size="0.052" pos="-0.35 -0.15 1.24" material="led_breach" contype="0" conaffinity="0"/>
      <!-- Right post hinge mount & real physical hinged iron fortification crossbar -->
      <geom name="{name}_hinge_plate" type="box" size="0.042 0.075 0.060" pos="{lx:.3f} {ly+0.075:.3f} {lz:.3f}" material="rusty_iron" contype="0" conaffinity="0"/>
      <body name="{name}_latch" pos="{lx:.3f} {ly:.3f} {lz:.3f}">
        <joint name="{name}_latch_hinge" type="hinge" axis="0 -1 0" range="0.0 1.40" damping="0.35" frictionloss="0.45"/>
        <inertial pos="0 0 {llen*0.48:.3f}" mass="0.22" diaginertia="0.002 0.002 0.0005"/>
        <!-- Collision bar + parallel-sided grasp lug (thin along local Y: 0.032 m!) -->
        <geom name="{name}_latch_bar_c" type="capsule" fromto="0 0 0 0 0 {llen:.3f}" size="0.011" group="3"/>
        <geom name="{name}_latch_lug_c" type="box" size="0.024 0.016 0.024" pos="0 0 {llen:.3f}" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>
        <!-- Visual iron fortification bar + bright orange grip knob -->
        <geom name="{name}_latch_pivot_v" type="cylinder" size="0.024 0.026" pos="0 0 0" euler="1.5708 0 0" material="rusty_iron" contype="0" conaffinity="0"/>
        <geom name="{name}_latch_bar_v" type="box" size="0.018 0.014 {llen*0.52:.3f}" pos="0 0 {llen*0.50:.3f}" material="rusty_iron" contype="0" conaffinity="0"/>
        <geom name="{name}_latch_lug_v" type="box" size="0.024 0.017 0.024" pos="0 0 {llen:.3f}" material="latch_orange" contype="0" conaffinity="0"/>
        <geom name="{name}_latch_cap_v" type="sphere" size="0.022" pos="0 0 {llen+0.024:.3f}" material="safety_amber" contype="0" conaffinity="0"/>
        <site name="{name}_latch_tip" pos="0 0 {llen:.3f}" size="0.009" rgba="1 0.6 0 0"/>
      </body>
      <site name="{name}_slot" pos="0 0 0.02" size="0.02" rgba="1 0.2 0.2 0"/>
    </body>"""


def _build_palisade_segments(layout: dict) -> str:
    """Build solid timber palisade walls with real openings where the 5 breached bays sit."""
    hx, hy = ARENA_HALF_X, ARENA_HALF_Y
    parts: list[str] = []

    # Thick hidden outer containment collision walls (positioned cleanly behind bay backstops!)
    parts.append(f'<geom name="outer_n_c" type="box" size="{hx+0.6:.2f} 0.30 1.80" pos="0 {hy+0.42:.2f} 1.80" group="3"/>')
    parts.append(f'<geom name="outer_s_c" type="box" size="{hx+0.6:.2f} 0.30 1.80" pos="0 {-hy-0.30:.2f} 1.80" group="3"/>')
    parts.append(f'<geom name="outer_w_c" type="box" size="0.30 {hy+0.6:.2f} 1.80" pos="{-hx-0.30:.2f} 0 1.80" group="3"/>')
    parts.append(f'<geom name="outer_e_c" type="box" size="0.30 {hy+0.6:.2f} 1.80" pos="{hx+0.42:.2f} 0 1.80" group="3"/>')

    # North wall solid visual segments between the 3 North bays
    north_bays = sorted([b for b in layout["bays"] if b["wall"] == "north"], key=lambda b: b["pos"][0])
    cursor = -hx
    for idx, b in enumerate(north_bays):
        gap_l = b["pos"][0] - 0.42
        if gap_l - cursor > 0.08:
            mid = 0.5 * (cursor + gap_l)
            hl = 0.5 * (gap_l - cursor)
            parts.append(
                f'<geom name="palisade_n_{idx}" type="box" size="{hl:.3f} 0.12 0.85" '
                f'pos="{mid:.3f} {hy-0.04:.3f} 0.85" material="timber_planks" contype="0" conaffinity="0"/>'
            )
            parts.append(
                f'<geom name="palisade_n_cap_{idx}" type="box" size="{hl:.3f} 0.14 0.06" '
                f'pos="{mid:.3f} {hy-0.04:.3f} 1.72" material="rough_timber" contype="0" conaffinity="0"/>'
            )
        # Exterior wooden defensive spikes visible through the open breach (visual only, well outside arena)
        parts.append(
            f'<geom name="breach_stake_l_{b["name"]}" type="cylinder" size="0.038 0.58" '
            f'pos="{b["pos"][0]-0.24:.3f} {hy+0.92:.3f} 0.42" euler="0.38 0.14 0" material="rough_timber" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="breach_stake_r_{b["name"]}" type="cylinder" size="0.038 0.58" '
            f'pos="{b["pos"][0]+0.22:.3f} {hy+0.96:.3f} 0.42" euler="0.35 -0.16 0" material="rough_timber" contype="0" conaffinity="0"/>'
        )
        cursor = b["pos"][0] + 0.42
    if hx - cursor > 0.08:
        mid = 0.5 * (cursor + hx)
        hl = 0.5 * (hx - cursor)
        parts.append(
            f'<geom name="palisade_n_end" type="box" size="{hl:.3f} 0.12 0.85" '
            f'pos="{mid:.3f} {hy-0.04:.3f} 0.85" material="timber_planks" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="palisade_n_cap_end" type="box" size="{hl:.3f} 0.14 0.06" '
            f'pos="{mid:.3f} {hy-0.04:.3f} 1.72" material="rough_timber" contype="0" conaffinity="0"/>'
        )

    # East wall solid visual segments between the 2 East bays
    east_bays = sorted([b for b in layout["bays"] if b["wall"] == "east"], key=lambda b: b["pos"][1])
    cursor_y = -hy
    for idx, b in enumerate(east_bays):
        gap_b = b["pos"][1] - 0.42
        if gap_b - cursor_y > 0.08:
            mid = 0.5 * (cursor_y + gap_b)
            hl = 0.5 * (gap_b - cursor_y)
            parts.append(
                f'<geom name="palisade_e_{idx}" type="box" size="0.12 {hl:.3f} 0.85" '
                f'pos="{hx-0.04:.3f} {mid:.3f} 0.85" material="timber_planks" contype="0" conaffinity="0"/>'
            )
            parts.append(
                f'<geom name="palisade_e_cap_{idx}" type="box" size="0.14 {hl:.3f} 0.06" '
                f'pos="{hx-0.04:.3f} {mid:.3f} 1.72" material="rough_timber" contype="0" conaffinity="0"/>'
            )
        parts.append(
            f'<geom name="breach_stake_l_{b["name"]}" type="cylinder" size="0.038 0.58" '
            f'pos="{hx+0.92:.3f} {b["pos"][1]-0.22:.3f} 0.42" euler="0.14 -0.38 0" material="rough_timber" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="breach_stake_r_{b["name"]}" type="cylinder" size="0.038 0.58" '
            f'pos="{hx+0.96:.3f} {b["pos"][1]+0.24:.3f} 0.42" euler="-0.16 -0.35 0" material="rough_timber" contype="0" conaffinity="0"/>'
        )
        cursor_y = b["pos"][1] + 0.42
    if hy - cursor_y > 0.08:
        mid = 0.5 * (cursor_y + hy)
        hl = 0.5 * (hy - cursor_y)
        parts.append(
            f'<geom name="palisade_e_end" type="box" size="0.12 {hl:.3f} 0.85" '
            f'pos="{hx-0.04:.3f} {mid:.3f} 0.85" material="timber_planks" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="palisade_e_cap_end" type="box" size="0.14 {hl:.3f} 0.06" '
            f'pos="{hx-0.04:.3f} {mid:.3f} 1.72" material="rough_timber" contype="0" conaffinity="0"/>'
        )

    # West corrugated-iron Forge Shed exterior wall with structural iron ribs & low South foreground curb
    parts.append(
        f'<geom name="wall_w_shed" type="box" size="0.12 {hy:.2f} 0.96" '
        f'pos="{-hx-0.04:.3f} 0.0 0.96" material="corrugated_wall" contype="0" conaffinity="0"/>'
    )
    for rib_i, ry in enumerate((-2.8, -1.6, -0.4, 0.8, 2.0, 3.0)):
        parts.append(
            f'<geom name="wall_w_rib_{rib_i}" type="box" size="0.03 0.045 0.94" '
            f'pos="{-hx+0.09:.3f} {ry:.2f} 0.94" material="rusty_iron" contype="0" conaffinity="0"/>'
        )
    parts.append(
        f'<geom name="wall_w_mid_rail" type="box" size="0.025 {hy:.2f} 0.045" '
        f'pos="{-hx+0.085:.3f} 0.0 0.96" material="steel_dark" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="wall_w_base_skirting" type="box" size="0.035 {hy:.2f} 0.12" '
        f'pos="{-hx+0.085:.3f} 0.0 0.12" material="rusty_iron" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="wall_w_beam" type="box" size="0.15 {hy:.2f} 0.07" '
        f'pos="{-hx-0.04:.3f} 0.0 1.94" material="rusty_iron" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="wall_s_curb" type="box" size="{hx+0.12:.2f} 0.12 0.16" '
        f'pos="0.0 {-hy-0.06:.3f} 0.16" material="rough_timber" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="wall_s_cap" type="box" size="{hx+0.12:.2f} 0.14 0.035" '
        f'pos="0.0 {-hy-0.06:.3f} 0.33" material="steel_dark" contype="0" conaffinity="0"/>'
    )

    # Watchtower corner posts with caged warm floodlight lanterns (NW, NE, SE corners; keep SW low for camera)
    for cname, cx, cy, h in [
        ("tower_nw", -hx + 0.04, hy - 0.04, 2.45),
        ("tower_ne", hx - 0.04, hy - 0.04, 2.55),
        ("tower_se", hx - 0.04, -hy + 0.04, 2.15),
    ]:
        parts.append(
            f'<geom name="{cname}_post" type="box" size="0.16 0.16 {h*0.5:.2f}" '
            f'pos="{cx:.3f} {cy:.3f} {h*0.5:.2f}" material="rough_timber" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="{cname}_cap" type="box" size="0.22 0.22 0.05" '
            f'pos="{cx:.3f} {cy:.3f} {h+0.04:.2f}" material="rusty_iron" contype="0" conaffinity="0"/>'
        )
        lx = cx - 0.22 if cx > 0 else cx + 0.22
        ly = cy - 0.22 if cy > 0 else cy + 0.22
        parts.append(
            f'<geom name="{cname}_arm" type="box" size="0.14 0.035 0.035" '
            f'pos="{0.5*(cx+lx):.3f} {0.5*(cy+ly):.3f} {h-0.18:.2f}" material="rusty_iron" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="{cname}_hood" type="cylinder" size="0.11 0.025" '
            f'pos="{lx:.3f} {ly:.3f} {h-0.21:.2f}" material="rusty_iron" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="{cname}_lantern" type="sphere" size="0.080" '
            f'pos="{lx:.3f} {ly:.3f} {h-0.29:.2f}" material="lantern_glow" contype="0" conaffinity="0"/>'
        )

    # Partition wall separating West Forge Shed from courtyard (corrugated iron + framing studs + doorway frame)
    door_top = layout["forge_shed"]["door_top_y"]
    part_len = hy - door_top
    part_mid_y = 0.5 * (hy + door_top)
    parts.append(
        f'<geom name="partition_c" type="box" size="{PARTITION_HALF_T:.3f} {part_len*0.5:.3f} 0.90" '
        f'pos="{PARTITION_X:.3f} {part_mid_y:.3f} 0.90" group="3"/>'
    )
    parts.append(
        f'<geom name="partition_v" type="box" size="0.075 {part_len*0.5:.3f} 0.88" '
        f'pos="{PARTITION_X:.3f} {part_mid_y:.3f} 0.88" material="corrugated_wall" contype="0" conaffinity="0"/>'
    )
    for pi in range(5):
        py_stud = door_top + 0.55 + pi * ((hy - door_top - 0.90) / 4.0)
        parts.append(
            f'<geom name="partition_stud_{pi}" type="box" size="0.095 0.042 0.88" '
            f'pos="{PARTITION_X:.3f} {py_stud:.3f} 0.88" material="rusty_iron" contype="0" conaffinity="0"/>'
        )
    parts.append(
        f'<geom name="partition_mid_rail" type="box" size="0.090 {part_len*0.5:.3f} 0.04" '
        f'pos="{PARTITION_X:.3f} {part_mid_y:.3f} 0.90" material="steel_dark" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="partition_top" type="box" size="0.11 {part_len*0.5+0.03:.3f} 0.06" '
        f'pos="{PARTITION_X:.3f} {part_mid_y:.3f} 1.78" material="rusty_iron" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="partition_door_post" type="box" size="0.11 0.09 0.95" '
        f'pos="{PARTITION_X:.3f} {door_top:.3f} 0.95" material="rough_timber" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="partition_south_post" type="box" size="0.11 0.09 0.95" '
        f'pos="{PARTITION_X:.3f} {-hy+0.02:.3f} 0.95" material="rough_timber" contype="0" conaffinity="0"/>'
    )
    # Overhead doorway header beam + weathered threshold marker (1.88 m high, completely clear of robot)
    door_mid_y = 0.5 * (door_top - hy)
    door_hl = 0.5 * (door_top + hy)
    parts.append(
        f'<geom name="forge_door_lintel" type="box" size="0.11 {door_hl:.3f} 0.07" '
        f'pos="{PARTITION_X:.3f} {door_mid_y:.3f} 1.88" material="rusty_iron" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="forge_door_floor" type="box" size="0.14 {door_hl-0.08:.3f} 0.002" '
        f'pos="{PARTITION_X:.3f} {door_mid_y:.3f} 0.005" material="threshold_mark" contype="0" conaffinity="0"/>'
    )
    # Forge Shed interior floor pad & anvil/ember forge hearth prop in far NW corner
    shed_cx = 0.5 * (-hx + PARTITION_X)
    shed_hx = 0.5 * (PARTITION_X - (-hx)) - 0.14
    parts.append(
        f'<geom name="forge_floor_pad" type="box" size="{shed_hx:.3f} {hy-0.16:.3f} 0.002" '
        f'pos="{shed_cx:.3f} 0.0 0.004" material="forge_floor" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="forge_hearth_base" type="box" size="0.34 0.30 0.36" '
        f'pos="-4.20 3.20 0.36" material="rusty_iron" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="forge_embers" type="box" size="0.24 0.20 0.04" '
        f'pos="-4.20 3.20 0.74" material="ember_glow" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="forge_chimney" type="cylinder" size="0.10 0.75" '
        f'pos="-4.35 3.35 1.45" material="corrugated_wall" contype="0" conaffinity="0"/>'
    )

    # Near Timber Staging Rack backing rail + floor staging mat
    tx, ty = layout["timber_rack"]["pos"]
    parts.append(f'<geom name="timber_rack_c" type="box" size="1.14 0.09 0.24" pos="{tx:.3f} {ty-0.06:.3f} 0.24" group="3"/>')
    parts.append(
        f'<geom name="timber_rack_mat" type="box" size="1.26 0.38 0.002" '
        f'pos="{tx:.3f} {ty+0.06:.3f} 0.005" material="rack_zone_timber" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="timber_rack_beam" type="box" size="1.15 0.075 0.20" '
        f'pos="{tx:.3f} {ty-0.06:.3f} 0.20" material="rough_timber" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="timber_rack_top" type="box" size="1.18 0.09 0.035" '
        f'pos="{tx:.3f} {ty-0.06:.3f} 0.41" material="amber_grip" contype="0" conaffinity="0"/>'
    )

    # Far Forged-Steel Forge Rack backing rail + floor mat
    sx, sy = layout["steel_rack"]["pos"]
    parts.append(f'<geom name="steel_rack_c" type="box" size="0.09 1.14 0.24" pos="{sx-0.06:.3f} {sy:.3f} 0.24" group="3"/>')
    parts.append(
        f'<geom name="steel_rack_mat" type="box" size="0.38 1.26 0.002" '
        f'pos="{sx+0.06:.3f} {sy:.3f} 0.005" material="rack_zone_steel" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="steel_rack_beam" type="box" size="0.075 1.15 0.20" '
        f'pos="{sx-0.06:.3f} {sy:.3f} 0.20" material="rusty_iron" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="steel_rack_top" type="box" size="0.09 1.18 0.035" '
        f'pos="{sx-0.06:.3f} {sy:.3f} 0.41" material="forged_steel" contype="0" conaffinity="0"/>'
    )

    return "\n    ".join(parts)


def _build_crate_xml(crate: dict) -> str:
    """Grounded weathered timber supply crate obstacle in the survivor courtyard."""
    name = crate["name"]
    cx, cy = crate["pos"]
    hx, hy = crate["half"]
    yaw = float(crate["yaw"])
    cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)
    return f"""
    <body name="{name}" pos="{cx:.3f} {cy:.3f} 0.0" quat="{cq:.6f} 0 0 {sq:.6f}">
      <geom name="{name}_c" type="box" size="{hx:.3f} {hy:.3f} 0.28" pos="0 0 0.28" group="3"/>
      <geom name="{name}_pallet" type="box" size="{hx+0.02:.3f} {hy+0.02:.3f} 0.035" pos="0 0 0.035" material="rough_timber" contype="0" conaffinity="0"/>
      <geom name="{name}_box" type="box" size="{hx-0.01:.3f} {hy-0.01:.3f} 0.23" pos="0 0 0.30" material="timber_planks" contype="0" conaffinity="0"/>
      <geom name="{name}_lid" type="box" size="{hx+0.01:.3f} {hy+0.01:.3f} 0.025" pos="0 0 0.545" material="rough_timber" contype="0" conaffinity="0"/>
      <geom name="{name}_strap_l" type="box" size="0.022 {hy+0.008:.3f} 0.235" pos="{-hx*0.52:.3f} 0 0.30" material="rusty_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_strap_r" type="box" size="0.022 {hy+0.008:.3f} 0.235" pos="{hx*0.52:.3f} 0 0.30" material="rusty_iron" contype="0" conaffinity="0"/>
    </body>"""


def build_model(layout: dict) -> mujoco.MjModel:
    """Compile the full MuJoCo MjModel for `layout` using flat-basename assets."""
    panda = _load_panda_sections()
    assets = _load_assets()

    main_cam_pos = (0.05, -7.75, 6.45)
    main_cam_tgt = (0.05, 0.25, 0.42)
    main_xyaxes = _camera_xyaxes(main_cam_pos, main_cam_tgt)

    hero_pos = (1.65, -2.55, 2.15)
    hero_tgt = (1.15, 2.45, 0.55)
    hero_xyaxes = _camera_xyaxes(hero_pos, hero_tgt)

    sun_az = math.radians(layout.get("lighting", {}).get("sun_azimuth_deg", -22.0))
    btint = float(layout.get("lighting", {}).get("blood_tint", 0.5))
    sun_dir = f"{math.sin(sun_az)*0.52:.3f} {math.cos(sun_az)*0.45:.3f} -0.72"
    sun_diff = f"{0.46 + 0.06*btint:.3f} {0.30 - 0.03*btint:.3f} {0.23 - 0.02*btint:.3f}"

    env_xml = _build_palisade_segments(layout)
    bays_xml = "\n".join(_build_bay_xml(b) for b in layout["bays"])
    crates_xml = "\n".join(_build_crate_xml(c) for c in layout["crates"])
    panels_xml = "\n".join(
        _build_panel_xml(p) for p in list(layout["timber_panels"]) + list(layout["steel_panels"])
    )

    xml = f"""<mujoco model="7_days_to_die_horde_wall">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="0.002" integrator="implicitfast" cone="elliptic" impratio="10"/>

  <statistic extent="7.5" center="0 0 0.8"/>

  <visual>
    <global offwidth="1280" offheight="720" azimuth="90" elevation="-35"/>
    <quality shadowsize="4096"/>
    <headlight ambient="0.06 0.05 0.05" diffuse="0.07 0.06 0.06" specular="0.02 0.015 0.015"/>
    <map fogstart="16" fogend="34" znear="0.03" zfar="45" shadowclip="1.2" shadowscale="0.7"/>
    <rgba haze="0.14 0.06 0.06 1"/>
  </visual>

  <default>
    {panda["default"]}
  </default>

  <asset>
    {panda["asset"]}
    <!-- Dusk Blood Moon atmospheric skybox gradient -->
    <texture name="skybox" type="skybox" builtin="gradient" rgb1="0.34 0.09 0.07" rgb2="0.06 0.03 0.05" width="256" height="256"/>

    <!-- 6 Poly Haven CC0 1K PBR textures (decoded to PNG in memory, flat basenames) -->
    <texture name="tex_concrete" type="2d" file="concrete_floor_worn_001_diff_1k.png"/>
    <texture name="tex_planks" type="2d" file="brown_planks_03_diff_1k.png"/>
    <texture name="tex_wood" type="2d" file="rough_wood_diff_1k.png"/>
    <texture name="tex_corrugated" type="2d" file="corrugated_iron_diff_1k.png"/>
    <texture name="tex_rusty" type="2d" file="rusty_metal_02_diff_1k.png"/>
    <texture name="tex_metal" type="2d" file="metal_plate_02_diff_1k.png"/>

    <material name="courtyard_floor" texture="tex_concrete" texrepeat="0.45 0.45" texuniform="true" reflectance="0.0" specular="0.04" shininess="0.06" rgba="0.80 0.74 0.70 1"/>
    <material name="forge_floor" texture="tex_concrete" texrepeat="0.55 0.55" texuniform="true" rgba="0.48 0.46 0.47 1" specular="0.06" shininess="0.08"/>
    <material name="timber_planks" texture="tex_planks" texrepeat="0.85 0.85" texuniform="true" rgba="0.88 0.78 0.66 1" specular="0.06" shininess="0.10"/>
    <material name="rough_timber" texture="tex_wood" texrepeat="0.90 0.90" texuniform="true" rgba="0.78 0.66 0.52 1" specular="0.05" shininess="0.08"/>
    <material name="corrugated_wall" texture="tex_corrugated" texrepeat="1.40 1.40" texuniform="true" rgba="0.24 0.27 0.31 1" specular="0.12" shininess="0.18"/>
    <material name="rusty_iron" texture="tex_rusty" texrepeat="1.10 1.10" texuniform="true" rgba="0.62 0.48 0.38 1" specular="0.14" shininess="0.20"/>
    <material name="forged_steel" texture="tex_metal" texrepeat="1.20 1.20" texuniform="true" rgba="0.70 0.76 0.84 1" specular="0.36" shininess="0.45"/>
    <material name="steel_dark" texture="tex_metal" texrepeat="1.00 1.00" texuniform="true" rgba="0.26 0.30 0.36 1" specular="0.24" shininess="0.34"/>

    <!-- Weathered high-visibility handle, beacon, warning, and staging zone materials -->
    <material name="amber_grip" rgba="0.68 0.44 0.10 1" specular="0.14" shininess="0.20"/>
    <material name="steel_grip" rgba="0.20 0.52 0.78 1" specular="0.30" shininess="0.40"/>
    <material name="latch_orange" rgba="0.86 0.30 0.08 1" specular="0.20" shininess="0.26"/>
    <material name="safety_amber" rgba="0.72 0.46 0.10 1" specular="0.12" shininess="0.16"/>
    <material name="threshold_mark" texture="tex_concrete" texrepeat="0.6 0.6" texuniform="true" rgba="0.62 0.38 0.12 1" specular="0.08" shininess="0.10"/>
    <material name="bay_sill_breach" texture="tex_concrete" texrepeat="1.0 1.0" texuniform="true" rgba="0.54 0.14 0.10 1" specular="0.06" shininess="0.10"/>
    <material name="bay_sill_done" texture="tex_concrete" texrepeat="1.0 1.0" texuniform="true" rgba="0.16 0.62 0.26 1" specular="0.06" shininess="0.10"/>
    <material name="rack_zone_timber" texture="tex_concrete" texrepeat="0.7 0.7" texuniform="true" rgba="0.48 0.35 0.16 1" specular="0.05" shininess="0.08"/>
    <material name="rack_zone_steel" texture="tex_concrete" texrepeat="0.7 0.7" texuniform="true" rgba="0.26 0.34 0.44 1" specular="0.08" shininess="0.12"/>
    <material name="led_breach" rgba="0.98 0.16 0.10 1" emission="0.85"/>
    <material name="led_seated" rgba="0.98 0.66 0.10 1" emission="0.78"/>
    <material name="led_fortified" rgba="0.14 0.94 0.34 1" emission="0.88"/>
    <material name="lantern_glow" rgba="1.0 0.80 0.44 1" emission="0.95"/>
    <material name="ember_glow" rgba="1.0 0.32 0.05 1" emission="0.95"/>
    <material name="blood_horizon" rgba="0.42 0.09 0.07 1" emission="0.20"/>

    <!-- Mobile wheeled base materials -->
    <material name="base_chassis_mat" texture="tex_metal" texrepeat="1 1" rgba="0.24 0.28 0.32 1" specular="0.28" shininess="0.34"/>
    <material name="base_accent" rgba="0.76 0.34 0.09 1" specular="0.20" shininess="0.26"/>
    <material name="rubber_wheel" rgba="0.09 0.09 0.10 1" specular="0.04" shininess="0.06"/>
  </asset>

  <worldbody>
    <!-- Blood Moon dusk crimson-amber directional sun + physical watchtower lanterns + Forge hearth light -->
    <light name="blood_moon_sun" directional="true" pos="-3.5 -5.0 9.0" dir="{sun_dir}" diffuse="{sun_diff}" specular="0.12 0.08 0.06" castshadow="true"/>
    <light name="tower_ne_light" directional="false" pos="4.4 3.4 2.35" dir="-0.55 -0.45 -0.70" cutoff="120" exponent="1.0" diffuse="0.36 0.28 0.20" specular="0.08 0.06 0.04" attenuation="0.015 0.012 0.003" castshadow="false"/>
    <light name="tower_se_light" directional="false" pos="4.4 -3.4 2.00" dir="-0.55 0.45 -0.70" cutoff="120" exponent="1.0" diffuse="0.28 0.22 0.15" specular="0.06 0.05 0.03" attenuation="0.015 0.012 0.003" castshadow="false"/>
    <light name="tower_nw_light" directional="false" pos="-4.4 3.4 2.35" dir="0.35 -0.55 -0.75" cutoff="120" exponent="1.0" diffuse="0.30 0.24 0.20" specular="0.07 0.06 0.05" attenuation="0.015 0.012 0.003" castshadow="false"/>
    <light name="forge_hearth_light" directional="false" pos="-4.1 2.9 1.35" dir="0.25 -0.45 -0.85" cutoff="125" exponent="0.9" diffuse="0.38 0.18 0.10" specular="0.08 0.04 0.02" attenuation="0.02 0.015 0.004" castshadow="false"/>

    <!-- Cameras -->
    <camera name="main_cam" pos="{main_cam_pos[0]:.3f} {main_cam_pos[1]:.3f} {main_cam_pos[2]:.3f}" xyaxes="{main_xyaxes}" fovy="46"/>
    <camera name="hero_cam" pos="{hero_pos[0]:.3f} {hero_pos[1]:.3f} {hero_pos[2]:.3f}" xyaxes="{hero_xyaxes}" fovy="46"/>

    <!-- Worn cracked concrete outpost courtyard floor -->
    <geom name="floor" type="plane" size="16 16 0.1" material="courtyard_floor" friction="0.88 0.01 0.001"/>

    {env_xml}
    {bays_xml}
    {crates_xml}
    {panels_xml}

    <!-- Real Franka Emika Panda mounted on a 0.50 m x 0.50 m wheeled outpost rover base -->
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
      <geom name="base_pedestal" type="cylinder" size="0.115 0.022" pos="0 0 0.24" material="forged_steel" contype="0" conaffinity="0"/>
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
