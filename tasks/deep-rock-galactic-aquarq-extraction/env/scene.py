"""Dark Hoxxes IV volcanic cavern MuJoCo 4.2.0 MJCF scene builder.

Loads the real Apache-2.0 Franka Emika Panda from `env/panda/{panda.xml,panda_assets.zip}`
and 5 Poly Haven CC0 1K PBR rock/metal textures from `env/textures/` into MuJoCo via
`MjModel.from_xml_string(xml, assets=...)` using flat basenames ONLY.
Imported lazily inside `env/sim.py` so pure-Python CI tests require no simulator.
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
    GLYPHID_CONE_HALF_RAD,
    GLYPHID_CONE_RANGE,
    GLYPHID_PROX_RADIUS,
    ellipse_point_and_yaw,
)

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent
PANDA_DIR = TASK_DIR / "env" / "panda"
TEXTURES_DIR = TASK_DIR / "env" / "textures"

TEXTURE_FILES = (
    "rock_surface_diff_1k.jpg",
    "lichen_rock_diff_1k.jpg",
    "metal_plate_02_diff_1k.jpg",
    "rusty_metal_02_diff_1k.jpg",
    "corrugated_iron_diff_1k.jpg",
)

_ASSET_CACHE: dict[str, bytes] | None = None
_PANDA_SECTIONS: dict[str, str] | None = None


def _load_assets() -> dict[str, bytes]:
    """Load Panda meshes and Poly Haven CC0 textures once with flat basenames ONLY."""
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
    """Parse official Franka Emika Panda MJCF with high-friction finger pads and wrist camera."""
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

    # Official Franka Hand tendon actuator: +-100 N total (50 N/finger, within 70 N continuous / 140 N max)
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
                    "xyaxes": "-1 0 0 0 0.520 -0.854",
                    "fovy": "76",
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


def _build_minehead_xml(layout: dict) -> str:
    """Central industrial Minehead platform, 5-chute deposit hopper, floodlights, and Launch Button."""
    mh = layout["minehead"]
    mx, my = mh["center"]
    hcx, hcy = mh["hopper_center"]
    bx, by, bz = mh["launch_button"]["pos"]

    parts: list[str] = []

    # Ground deck apron (z=0.005, non-coplanar with floor z=0.000)
    parts.append(
        f'<geom name="mh_floor_pad" type="box" size="0.82 0.78 0.002" pos="{mx:.3f} {my-0.08:.3f} 0.005" '
        'material="minehead_pad" contype="0" conaffinity="0"/>'
    )

    # Main solid industrial chassis core (collision group 3)
    parts.append(
        f'<geom name="mh_core_c" type="box" size="0.64 0.48 0.68" pos="{mx:.3f} {my+0.08:.3f} 0.68" group="3"/>'
    )
    # Detailed visual Minehead industrial platform & drill-rocket gantry (on +Y rear half so main_cam sees front clearly)
    parts.append(
        f'<geom name="mh_deck_base" type="box" size="0.64 0.46 0.16" pos="{mx:.3f} {my+0.08:.3f} 0.16" '
        'material="minehead_steel" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="mh_deck_stripe" type="box" size="0.66 0.48 0.032" pos="{mx:.3f} {my+0.08:.3f} 0.34" '
        'material="safety_amber" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="mh_upper_hull" type="box" size="0.56 0.40 0.24" pos="{mx:.3f} {my+0.12:.3f} 0.58" '
        'material="minehead_iron" contype="0" conaffinity="0"/>'
    )
    # Central extraction rocket silo & corrugated housing
    parts.append(
        f'<geom name="mh_rocket_silo" type="cylinder" size="0.30 0.52" pos="{mx:.3f} {my+0.18:.3f} 1.05" '
        'material="minehead_corrugated" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="mh_rocket_ring1" type="cylinder" size="0.33 0.04" pos="{mx:.3f} {my+0.18:.3f} 0.86" '
        'material="safety_amber" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="mh_rocket_ring2" type="cylinder" size="0.33 0.04" pos="{mx:.3f} {my+0.18:.3f} 1.38" '
        'material="minehead_rust" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="mh_rocket_cap" type="cylinder" size="0.22 0.14" pos="{mx:.3f} {my+0.18:.3f} 1.66" '
        'material="minehead_steel" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="mh_beacon_top" type="sphere" size="0.09" pos="{mx:.3f} {my+0.18:.3f} 1.84" '
        'material="amber_flood" contype="0" conaffinity="0"/>'
    )
    # Four heavy angled hydraulic landing legs at outer corners
    for li, (dx, dy) in enumerate(((-0.56, 0.44), (0.56, 0.44), (-0.58, -0.34), (0.58, -0.34))):
        parts.append(
            f'<geom name="mh_leg_{li}" type="box" size="0.08 0.08 0.24" pos="{mx+dx:.3f} {my+dy:.3f} 0.24" '
            'material="minehead_rust" contype="0" conaffinity="0"/>'
        )
    # Twin elevated industrial floodlight masts on NW/NE rear deck corners
    for fi, sx in enumerate((-0.48, 0.48)):
        parts.append(
            f'<geom name="mh_mast_{fi}" type="cylinder" size="0.032 0.56" pos="{mx+sx:.3f} {my+0.36:.3f} 1.34" '
            'material="minehead_rust" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="mh_flood_box_{fi}" type="box" size="0.11 0.07 0.06" pos="{mx+sx:.3f} {my+0.30:.3f} 1.88" '
            'material="minehead_steel" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="mh_flood_lens_{fi}" type="box" size="0.09 0.02 0.045" pos="{mx+sx:.3f} {my+0.23:.3f} 1.86" '
            'material="amber_flood" contype="0" conaffinity="0"/>'
        )

    # ------------------------------------------------------------------
    # Front 5-Chute Raised Industrial Deposit Hopper (pure collision basin)
    # Inner basin X in [hcx-0.525, hcx+0.525], Y in [hcy-0.145, hcy+0.145], floor z=0.15, collar rim z=0.41
    # ------------------------------------------------------------------
    # Solid basin floor (z=0.0..0.15)
    parts.append(
        f'<geom name="hopper_floor_c" type="box" size="0.56 0.18 0.075" pos="{hcx:.3f} {hcy:.3f} 0.075" '
        'group="3" friction="1.1 0.01 0.001"/>'
    )
    # Raised outer collar walls (front, rear, left, right) -> rim at z=0.36 m blocks floor-shoving & low tosses
    parts.append(
        f'<geom name="hopper_front_c" type="box" size="0.56 0.018 0.105" pos="{hcx:.3f} {hcy-0.162:.3f} 0.255" group="3"/>'
    )
    parts.append(
        f'<geom name="hopper_back_c" type="box" size="0.56 0.018 0.18" pos="{hcx:.3f} {hcy+0.162:.3f} 0.33" group="3"/>'
    )
    parts.append(
        f'<geom name="hopper_left_c" type="box" size="0.018 0.18 0.14" pos="{hcx-0.542:.3f} {hcy:.3f} 0.29" group="3"/>'
    )
    parts.append(
        f'<geom name="hopper_right_c" type="box" size="0.018 0.18 0.14" pos="{hcx+0.542:.3f} {hcy:.3f} 0.29" group="3"/>'
    )
    # Low internal slot divider ribs between the 5 chutes (z=0.15..0.24 so crystals sit cleanly in 5 neat slots)
    for di, dx in enumerate((-0.315, -0.105, 0.105, 0.315)):
        parts.append(
            f'<geom name="hopper_div_c_{di}" type="box" size="0.008 0.140 0.045" '
            f'pos="{hcx+dx:.3f} {hcy:.3f} 0.195" group="3"/>'
        )
        parts.append(
            f'<geom name="hopper_div_v_{di}" type="box" size="0.009 0.142 0.048" '
            f'pos="{hcx+dx:.3f} {hcy:.3f} 0.198" material="minehead_rust" contype="0" conaffinity="0"/>'
        )

    # Visual hopper casing + hazard lip + 5 glowing chute status LEDs
    parts.append(
        f'<geom name="hopper_base_v" type="box" size="0.565 0.182 0.075" pos="{hcx:.3f} {hcy:.3f} 0.075" '
        'material="minehead_steel" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="hopper_bed_v" type="box" size="0.525 0.142 0.003" pos="{hcx:.3f} {hcy:.3f} 0.152" '
        'material="hopper_grate" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="hopper_front_v" type="box" size="0.565 0.020 0.100" pos="{hcx:.3f} {hcy-0.162:.3f} 0.250" '
        'material="minehead_rust" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="hopper_front_lip_v" type="box" size="0.575 0.026 0.018" pos="{hcx:.3f} {hcy-0.162:.3f} 0.356" '
        'material="safety_amber" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="hopper_back_v" type="box" size="0.565 0.022 0.195" pos="{hcx:.3f} {hcy+0.162:.3f} 0.345" '
        'material="minehead_steel" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="hopper_left_v" type="box" size="0.020 0.182 0.145" pos="{hcx-0.545:.3f} {hcy:.3f} 0.295" '
        'material="minehead_rust" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="hopper_right_v" type="box" size="0.020 0.182 0.145" pos="{hcx+0.545:.3f} {hcy:.3f} 0.295" '
        'material="minehead_rust" contype="0" conaffinity="0"/>'
    )
    # 5 dynamic chute LEDs mounted across rear hopper header bar
    for idx, ch in enumerate(mh["chutes"]):
        cx = ch["pos"][0]
        parts.append(
            f'<geom name="chute_led_{idx}" type="sphere" size="0.036" pos="{cx:.3f} {hcy+0.135:.3f} 0.565" '
            'material="led_chute_empty" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<site name="chute_site_{idx}" pos="{cx:.3f} {hcy:.3f} 0.18" size="0.014" rgba="0.1 0.8 1 0"/>'
        )

    # ------------------------------------------------------------------
    # Front-Right Launch Console + Real Physical Spring-Loaded Red Launch Button
    # ------------------------------------------------------------------
    parts.append(
        f'<geom name="launch_pedestal_c" type="box" size="0.125 0.155 0.255" pos="{bx:.3f} {by:.3f} 0.255" group="3"/>'
    )
    parts.append(
        f'<geom name="launch_pedestal_v" type="box" size="0.130 0.160 0.255" pos="{bx:.3f} {by:.3f} 0.255" '
        'material="minehead_steel" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f'<geom name="launch_bezel_v" type="cylinder" size="0.088 0.018" pos="{bx:.3f} {by:.3f} 0.520" '
        'material="safety_amber" contype="0" conaffinity="0"/>'
    )
    parts.append(
        f"""
    <body name="launch_button_cap" pos="{bx:.3f} {by:.3f} {bz:.3f}">
      <joint name="launch_button_joint" type="slide" axis="0 0 -1" range="0.0 0.042" stiffness="260" damping="12.0"/>
      <inertial pos="0 0 0" mass="0.12" diaginertia="0.0004 0.0004 0.0004"/>
      <geom name="launch_btn_c" type="cylinder" size="0.068 0.022" pos="0 0 0" group="3" friction="1.0 0.01 0.001"/>
      <geom name="launch_btn_v" type="cylinder" size="0.068 0.022" pos="0 0 0" material="btn_locked" contype="0" conaffinity="0"/>
      <site name="launch_button_site" pos="0 0 0.022" size="0.008" rgba="1 0.1 0.1 0"/>
    </body>"""
    )

    return "\n    ".join(parts)


def _build_aquarq_and_pocket_xml(aq: dict) -> str:
    """Basalt mineral rock pocket socket + free-body glowing cyan-blue faceted Aquarq crystal."""
    name = aq["name"]
    px, py = aq["pocket_pos"]
    cx, cy, cz = aq["crystal_pos"]
    yaw = float(aq["crystal_yaw"])
    mass = float(aq["mass"])
    cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)

    # Recessed basalt rock pocket collar (inner cavity 0.176 x 0.176 m, rim z=0.145 m)
    pocket_xml = f"""
    <body name="{name}_pocket" pos="{px:.3f} {py:.3f} 0.0">
      <geom name="{name}_p_base_c" type="box" size="0.175 0.175 0.014" pos="0 0 0.014" group="3" friction="1.0 0.01 0.001"/>
      <geom name="{name}_p_w1_c" type="box" size="0.175 0.044 0.065" pos="0  0.132 0.080" group="3"/>
      <geom name="{name}_p_w2_c" type="box" size="0.175 0.044 0.065" pos="0 -0.132 0.080" group="3"/>
      <geom name="{name}_p_w3_c" type="box" size="0.044 0.100 0.065" pos=" 0.132 0 0.080" group="3"/>
      <geom name="{name}_p_w4_c" type="box" size="0.044 0.100 0.065" pos="-0.132 0 0.080" group="3"/>
      <!-- Sculpted dark basalt mineral mound with glowing cyan crystalline flecks -->
      <geom name="{name}_p_ring_v" type="cylinder" size="0.24 0.048" pos="0 0 0.048" material="basalt_pillar" contype="0" conaffinity="0"/>
      <geom name="{name}_p_c1_v" type="box" size="0.18 0.052 0.072" pos="0  0.138 0.072" euler="0.08 0 0.06" material="basalt_pillar" contype="0" conaffinity="0"/>
      <geom name="{name}_p_c2_v" type="box" size="0.18 0.052 0.072" pos="0 -0.138 0.072" euler="-0.08 0 -0.05" material="basalt_pillar" contype="0" conaffinity="0"/>
      <geom name="{name}_p_c3_v" type="box" size="0.052 0.120 0.072" pos=" 0.138 0 0.072" euler="0 -0.08 0.04" material="basalt_pillar" contype="0" conaffinity="0"/>
      <geom name="{name}_p_c4_v" type="box" size="0.052 0.120 0.072" pos="-0.138 0 0.072" euler="0  0.08 -0.06" material="basalt_pillar" contype="0" conaffinity="0"/>
      <geom name="{name}_fleck_1" type="box" size="0.028 0.022 0.018" pos=" 0.15  0.12 0.140" euler="0.3 0.4 0.5" material="aquarq_glow" contype="0" conaffinity="0"/>
      <geom name="{name}_fleck_2" type="box" size="0.024 0.026 0.016" pos="-0.14  0.11 0.135" euler="-0.2 0.3 -0.4" material="aquarq_glow" contype="0" conaffinity="0"/>
      <geom name="{name}_fleck_3" type="box" size="0.026 0.020 0.018" pos=" 0.12 -0.15 0.138" euler="0.4 -0.3 0.2" material="aquarq_glow" contype="0" conaffinity="0"/>
      <geom name="{name}_fleck_4" type="box" size="0.024 0.024 0.016" pos="-0.15 -0.13 0.132" euler="-0.3 -0.2 0.6" material="aquarq_glow" contype="0" conaffinity="0"/>
      <site name="{name}_pocket_site" pos="0 0 0.04" size="0.015" rgba="0.1 0.8 1 0"/>
    </body>"""

    # Free-body glowing cyan Aquarq crystal chunk with stable flat base and 36 mm parallel crystal neck
    crystal_xml = f"""
    <body name="{name}" pos="{cx:.3f} {cy:.3f} {cz:.3f}" quat="{cq:.6f} 0 0 {sq:.6f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 0.125" mass="{mass:.2f}" diaginertia="0.0055 0.0055 0.0040"/>
      <!-- Convex collision primitives (group 3 hidden) -->
      <geom name="{name}_foot_c" type="box" size="0.060 0.060 0.015" pos="0 0 0.015" group="3" friction="1.1 0.01 0.001"/>
      <geom name="{name}_core_c" type="box" size="0.056 0.056 0.092" pos="0 0 0.122" group="3" friction="0.95 0.01 0.001"/>
      <geom name="{name}_neck_c" type="box" size="0.018 0.036 0.052" pos="0 0 0.266" group="3" friction="2.2 0.01 0.001" solref="0.004 1"/>
      <!-- Faceted luminous cyan-blue Aquarq crystal visual cluster -->
      <geom name="{name}_v_base" type="box" size="0.062 0.062 0.022" pos="0 0 0.022" material="aquarq_deep" contype="0" conaffinity="0"/>
      <geom name="{name}_v_prism1" type="box" size="0.058 0.058 0.098" pos="0 0 0.125" euler="0 0 0.39" material="aquarq_glow" contype="0" conaffinity="0"/>
      <geom name="{name}_v_prism2" type="box" size="0.052 0.052 0.092" pos="0 0 0.130" euler="0 0 1.18" material="aquarq_bright" contype="0" conaffinity="0"/>
      <geom name="{name}_v_shard1" type="box" size="0.028 0.028 0.068" pos=" 0.044  0.026 0.125" euler="0.22 -0.28 0.3" material="aquarq_bright" contype="0" conaffinity="0"/>
      <geom name="{name}_v_shard2" type="box" size="0.026 0.026 0.062" pos="-0.042 -0.028 0.120" euler="-0.24 0.26 -0.2" material="aquarq_glow" contype="0" conaffinity="0"/>
      <geom name="{name}_v_shard3" type="box" size="0.024 0.024 0.056" pos="-0.030  0.042 0.116" euler="0.26 0.20 0.5" material="aquarq_bright" contype="0" conaffinity="0"/>
      <geom name="{name}_v_neck" type="box" size="0.019 0.040 0.052" pos="0 0 0.266" material="aquarq_bright" contype="0" conaffinity="0"/>
      <geom name="{name}_v_crown" type="box" size="0.024 0.024 0.024" pos="0 0 0.326" euler="0.785 0.55 0.785" material="aquarq_core" contype="0" conaffinity="0"/>
      <site name="{name}_handle" pos="0 0 0.276" size="0.008" rgba="0.1 1 1 0"/>
    </body>"""

    return pocket_xml + "\n" + crystal_xml


def _build_pillars_and_cavern_xml(layout: dict) -> str:
    """Basalt cover pillars, perimeter volcanic cavern walls, patrol scuffs, and background crystals."""
    hx, hy = ARENA_HALF_X, ARENA_HALF_Y
    parts: list[str] = []

    # Outer containment collision walls (group 3 hidden)
    parts.append(f'<geom name="wall_n_c" type="box" size="{hx+0.6:.2f} 0.30 1.80" pos="0 {hy+0.30:.2f} 1.80" group="3"/>')
    parts.append(f'<geom name="wall_s_c" type="box" size="{hx+0.6:.2f} 0.30 1.80" pos="0 {-hy-0.30:.2f} 1.80" group="3"/>')
    parts.append(f'<geom name="wall_w_c" type="box" size="0.30 {hy+0.6:.2f} 1.80" pos="{-hx-0.30:.2f} 0 1.80" group="3"/>')
    parts.append(f'<geom name="wall_e_c" type="box" size="0.30 {hy+0.6:.2f} 1.80" pos="{hx+0.30:.2f} 0 1.80" group="3"/>')

    # Sculpted jagged volcanic cavern perimeter rock walls (North, West, East tall; South low rock rim for main_cam)
    for wi, wx in enumerate((-4.4, -2.6, -0.8, 1.0, 2.8, 4.5)):
        h = 1.45 + 0.25 * ((wi * 3) % 3)
        parts.append(
            f'<geom name="cavern_n_{wi}" type="box" size="1.05 0.36 {h*0.5:.2f}" '
            f'pos="{wx:.2f} {hy+0.14:.2f} {h*0.5:.2f}" euler="0 0 {0.06*(wi%2-0.5):.2f}" '
            'material="cavern_wall" contype="0" conaffinity="0"/>'
        )
    for wi, wy in enumerate((-3.4, -1.6, 0.2, 2.0, 3.6)):
        h = 1.35 + 0.22 * ((wi * 2 + 1) % 3)
        parts.append(
            f'<geom name="cavern_w_{wi}" type="box" size="0.36 1.05 {h*0.5:.2f}" '
            f'pos="{-hx-0.14:.2f} {wy:.2f} {h*0.5:.2f}" euler="0 0 {0.07*(wi%2-0.5):.2f}" '
            'material="cavern_wall" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="cavern_e_{wi}" type="box" size="0.36 1.05 {h*0.5:.2f}" '
            f'pos="{hx+0.14:.2f} {wy:.2f} {h*0.5:.2f}" euler="0 0 {-0.07*(wi%2-0.5):.2f}" '
            'material="cavern_wall" contype="0" conaffinity="0"/>'
        )
    # Low South foreground volcanic basalt curb (does not block main_cam)
    parts.append(
        f'<geom name="cavern_s_curb" type="box" size="{hx+0.40:.2f} 0.22 0.14" '
        f'pos="0 {-hy-0.14:.2f} 0.14" material="cavern_wall" contype="0" conaffinity="0"/>'
    )

    # Four tall sculpted basalt cover pillars (collision group 3 + stepped hexagonal-look visuals)
    for pil in layout["pillars"]:
        name = pil["name"]
        px, py = pil["pos"]
        phx, phy = pil["half"]
        h = float(pil["height"])
        parts.append(
            f'<geom name="{name}_c" type="box" size="{phx:.3f} {phy:.3f} {h*0.5:.3f}" '
            f'pos="{px:.3f} {py:.3f} {h*0.5:.3f}" group="3"/>'
        )
        parts.append(
            f'<geom name="{name}_base_v" type="box" size="{phx+0.04:.3f} {phy+0.04:.3f} 0.14" '
            f'pos="{px:.3f} {py:.3f} 0.14" euler="0 0 0.15" material="cavern_wall" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="{name}_shaft_v" type="box" size="{phx-0.01:.3f} {phy-0.01:.3f} {h*0.48:.3f}" '
            f'pos="{px:.3f} {py:.3f} {h*0.48:.3f}" material="basalt_pillar" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="{name}_rib_v" type="box" size="{phx*0.76:.3f} {phy*0.76:.3f} {h*0.42:.3f}" '
            f'pos="{px:.3f} {py:.3f} {h*0.46:.3f}" euler="0 0 0.785" material="basalt_pillar" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="{name}_cap_v" type="box" size="{phx*0.66:.3f} {phy*0.66:.3f} 0.10" '
            f'pos="{px:.3f} {py:.3f} {h+0.02:.3f}" euler="0.06 -0.05 0.35" material="cavern_wall" contype="0" conaffinity="0"/>'
        )
        # Subtle glowing mineral vein on pillar face facing Minehead
        vx = px + (0.04 if px < 0 else -0.04)
        vy = py + (0.04 if py < 0 else -0.04)
        parts.append(
            f'<geom name="{name}_vein_v" type="box" size="{phx*0.88:.3f} 0.024 0.18" '
            f'pos="{vx:.3f} {vy:.3f} 0.56" euler="0 0 0.785" material="mineral_vein" contype="0" conaffinity="0"/>'
        )

    # Subtle patrol-ring floor trail markers (z=0.009, non-coplanar with floor & cone!)
    patrol = layout["patrol"]
    pcx, pcy = patrol["center"]
    rx, ry = float(patrol["rx"]), float(patrol["ry"])
    pdir = int(patrol["direction"])
    for mi in range(28):
        th = 2.0 * math.pi * mi / 28.0
        gx, gy, gyaw = ellipse_point_and_yaw((pcx, pcy), rx, ry, th, pdir)
        parts.append(
            f'<geom name="patrol_mark_{mi}" type="box" size="0.11 0.024 0.0015" '
            f'pos="{gx:.3f} {gy:.3f} 0.009" euler="0 0 {gyaw:.3f}" '
            'material="patrol_trail" contype="0" conaffinity="0"/>'
        )

    # Decorative outer rim background crimson Nitra-inspired cavern crystal clusters (visual only)
    for ci, dc in enumerate(layout.get("decor_crystals", [])):
        dx_c, dy_c = dc["pos"]
        sc = float(dc["scale"])
        yw = float(dc["yaw"])
        parts.append(
            f'<geom name="decor_crys_{ci}_a" type="box" size="{0.055*sc:.3f} {0.045*sc:.3f} {0.16*sc:.3f}" '
            f'pos="{dx_c:.3f} {dy_c:.3f} {0.13*sc:.3f}" euler="0.18 -0.14 {yw:.2f}" '
            'material="cavern_nitra_crystal" contype="0" conaffinity="0"/>'
        )
        parts.append(
            f'<geom name="decor_crys_{ci}_b" type="box" size="{0.042*sc:.3f} {0.038*sc:.3f} {0.11*sc:.3f}" '
            f'pos="{dx_c+0.07*sc:.3f} {dy_c-0.05*sc:.3f} {0.09*sc:.3f}" euler="-0.22 0.16 {yw+0.8:.2f}" '
            'material="cavern_nitra_dark" contype="0" conaffinity="0"/>'
        )

    return "\n    ".join(parts)


def _build_glyphid_xml() -> str:
    """Armored Glyphid Praetorian body with glowing toxic-green abdomen & clean non-overlapping floor threat cone."""
    # Clean non-overlapping concentric arc-band sector at z=0.015 (never coplanar with floor z=0 or trail z=0.009)
    cone_geoms: list[str] = []
    r_cone = GLYPHID_CONE_RANGE
    half_ang = GLYPHID_CONE_HALF_RAD
    n_seg = 10
    d_ang = (2.0 * half_ang) / n_seg

    # 6 concentric non-overlapping arc rings spanning r=0.42..2.22 m (clean seamless translucent green wedge)
    ring_edges = (0.42, 0.72, 1.02, 1.32, 1.62, 1.92, r_cone - 0.02)
    for ri in range(len(ring_edges) - 1):
        r0, r1 = ring_edges[ri], ring_edges[ri + 1]
        rm = 0.5 * (r0 + r1)
        dr = 0.5 * (r1 - r0) - 0.002
        for si in range(n_seg):
            ang = -half_ang + (si + 0.5) * d_ang
            chord_half = r0 * math.tan(0.5 * d_ang) * 1.02
            mx = rm * math.cos(ang)
            my = rm * math.sin(ang)
            cone_geoms.append(
                f'<geom name="glyphid_cone_r{ri}_s{si}" type="box" size="{dr:.3f} {chord_half:.3f} 0.0012" '
                f'pos="{mx:.3f} {my:.3f} 0.015" euler="0 0 {ang:.4f}" '
                'material="glyphid_cone_mat" contype="0" conaffinity="0"/>'
            )

    # Two crisp radial boundary rays at -45 deg and +45 deg (z=0.017)
    for side_i, sign in enumerate((-1.0, 1.0)):
        ang = sign * half_ang
        rm = 0.5 * (0.42 + r_cone)
        hl = 0.5 * (r_cone - 0.42)
        cone_geoms.append(
            f'<geom name="glyphid_cone_side_{side_i}" type="box" size="{hl:.3f} 0.020 0.0018" '
            f'pos="{rm*math.cos(ang):.3f} {rm*math.sin(ang):.3f} 0.017" euler="0 0 {ang:.4f}" '
            'material="glyphid_cone_edge" contype="0" conaffinity="0"/>'
        )

    # Crisp outer arc boundary dashes along r_cone (z=0.018)
    for si in range(n_seg):
        ang = -half_ang + (si + 0.5) * d_ang
        chord_half = r_cone * math.tan(0.5 * d_ang) * 0.92
        ax = r_cone * math.cos(ang)
        ay = r_cone * math.sin(ang)
        cone_geoms.append(
            f'<geom name="glyphid_cone_arc_{si}" type="box" size="0.022 {chord_half:.3f} 0.0018" '
            f'pos="{ax:.3f} {ay:.3f} 0.018" euler="0 0 {ang:.4f}" '
            'material="glyphid_cone_edge" contype="0" conaffinity="0"/>'
        )

    # Subtle 360-deg close-proximity aggro ring at GLYPHID_PROX_RADIUS (z=0.016)
    for pi in range(18):
        ang = 2.0 * math.pi * pi / 18.0
        px = GLYPHID_PROX_RADIUS * math.cos(ang)
        py = GLYPHID_PROX_RADIUS * math.sin(ang)
        cone_geoms.append(
            f'<geom name="glyphid_prox_arc_{pi}" type="box" size="0.018 0.14 0.0014" '
            f'pos="{px:.3f} {py:.3f} 0.016" euler="0 0 {ang:.4f}" '
            'material="glyphid_prox_mat" contype="0" conaffinity="0"/>'
        )
    cone_xml = "\n      ".join(cone_geoms)

    # 6 articulated-style dark chitinous spider/beetle legs (3 per side)
    leg_geoms: list[str] = []
    for side_idx, sy in enumerate((-1, 1)):
        for li, lx in enumerate((0.20, -0.02, -0.24)):
            leg_geoms.append(
                f'<geom name="glyphid_leg_u_{side_idx}_{li}" type="capsule" '
                f'fromto="{lx:.2f} {sy*0.18:.2f} 0.28 {lx+0.04:.2f} {sy*0.36:.2f} 0.36" size="0.036" '
                'material="glyphid_chitin" contype="0" conaffinity="0"/>'
            )
            leg_geoms.append(
                f'<geom name="glyphid_leg_l_{side_idx}_{li}" type="capsule" '
                f'fromto="{lx+0.04:.2f} {sy*0.36:.2f} 0.36 {lx+0.08:.2f} {sy*0.42:.2f} 0.03" size="0.028" '
                'material="glyphid_armor" contype="0" conaffinity="0"/>'
            )
    legs_xml = "\n      ".join(leg_geoms)

    return f"""
    <body name="glyphid" pos="0 0 0">
      <joint name="glyphid_x" type="slide" axis="1 0 0" damping="18"/>
      <joint name="glyphid_y" type="slide" axis="0 1 0" damping="18"/>
      <joint name="glyphid_yaw" type="hinge" axis="0 0 1" damping="6.0"/>
      <inertial pos="0 0 0.28" mass="65.0" diaginertia="3.5 3.5 4.2"/>
      <!-- Physical hull collision capsule (group 3 hidden) -->
      <geom name="glyphid_hull_c" type="capsule" fromto="-0.28 0 0.26 0.26 0 0.26" size="0.24" group="3"/>
      <!-- Local glowing toxic-green abdomen light positioned aft so dark dorsal plates never bleach white -->
      <light name="glyphid_glow_light" directional="false" pos="-0.44 0 0.38" dir="-0.2 0 -1" cutoff="115" exponent="1.2" diffuse="0.08 0.36 0.08" specular="0.01 0.04 0.01" attenuation="0.08 0.06 0.03" castshadow="false"/>
      <!-- Heavy armored dark-chitin thorax & dorsal ridge plates -->
      <geom name="glyphid_thorax" type="ellipsoid" size="0.30 0.23 0.19" pos="0.08 0 0.30" material="glyphid_armor" contype="0" conaffinity="0"/>
      <geom name="glyphid_plate1" type="box" size="0.18 0.20 0.055" pos="0.14 0 0.45" euler="0 0.16 0" material="glyphid_chitin" contype="0" conaffinity="0"/>
      <geom name="glyphid_plate2" type="box" size="0.16 0.22 0.055" pos="-0.04 0 0.46" euler="0 -0.10 0" material="glyphid_chitin" contype="0" conaffinity="0"/>
      <!-- Armored head, mandibles & glowing acid mouth -->
      <geom name="glyphid_head" type="ellipsoid" size="0.17 0.15 0.13" pos="0.34 0 0.27" material="glyphid_chitin" contype="0" conaffinity="0"/>
      <geom name="glyphid_mouth" type="sphere" size="0.065" pos="0.46 0 0.23" material="glyphid_abdomen" contype="0" conaffinity="0"/>
      <geom name="glyphid_mand_l" type="capsule" fromto="0.40 0.11 0.24 0.56 0.06 0.21" size="0.026" material="glyphid_fang" contype="0" conaffinity="0"/>
      <geom name="glyphid_mand_r" type="capsule" fromto="0.40 -0.11 0.24 0.56 -0.06 0.21" size="0.026" material="glyphid_fang" contype="0" conaffinity="0"/>
      <!-- Iconic glowing bioluminescent toxic-green Praetorian abdomen -->
      <geom name="glyphid_abdomen_main" type="ellipsoid" size="0.32 0.23 0.21" pos="-0.33 0 0.31" euler="0 -0.18 0" material="glyphid_abdomen" contype="0" conaffinity="0"/>
      <geom name="glyphid_abdomen_rib" type="box" size="0.13 0.23 0.042" pos="-0.22 0 0.46" euler="0 -0.22 0" material="glyphid_armor" contype="0" conaffinity="0"/>
      {legs_xml}
      {cone_xml}
      <site name="glyphid_site" pos="0 0 0.32" size="0.02" rgba="0.2 1 0.2 0"/>
    </body>"""


def build_model(layout: dict) -> mujoco.MjModel:
    """Compile the full MuJoCo 4.2.0 MjModel for `layout` using flat-basename assets."""
    panda = _load_panda_sections()
    assets = _load_assets()

    main_cam_pos = (0.0, -8.35, 6.85)
    main_cam_tgt = (0.0, 0.08, 0.25)
    main_xyaxes = _camera_xyaxes(main_cam_pos, main_cam_tgt)

    hero_pos = (2.15, -3.55, 2.35)
    hero_tgt = (0.0, -0.35, 0.45)
    hero_xyaxes = _camera_xyaxes(hero_pos, hero_tgt)

    key_az = math.radians(layout.get("lighting", {}).get("key_azimuth_deg", -14.0))
    key_dir = f"{math.sin(key_az)*0.34:.3f} {math.cos(key_az)*0.26:.3f} -0.90"

    minehead_xml = _build_minehead_xml(layout)
    cavern_xml = _build_pillars_and_cavern_xml(layout)
    aquarqs_xml = "\n".join(_build_aquarq_and_pocket_xml(aq) for aq in layout["aquarqs"])
    glyphid_xml = _build_glyphid_xml()

    mx, my = layout["minehead"]["center"]

    xml = f"""<mujoco model="deep_rock_galactic_aquarq_extraction">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="0.002" integrator="implicitfast" cone="elliptic" impratio="10"/>

  <statistic extent="9.0" center="0 0 0.8"/>

  <visual>
    <global offwidth="1280" offheight="720" azimuth="90" elevation="-36"/>
    <quality shadowsize="4096"/>
    <headlight ambient="0.04 0.045 0.06" diffuse="0.05 0.055 0.07" specular="0.01 0.01 0.02"/>
    <map fogstart="16" fogend="34" znear="0.03" zfar="50" shadowclip="1.2" shadowscale="0.7"/>
    <rgba haze="0.02 0.03 0.06 1"/>
  </visual>

  <default>
    {panda["default"]}
  </default>

  <asset>
    {panda["asset"]}
    <!-- Deep subterranean Hoxxes IV cavern skybox -->
    <texture name="skybox" type="skybox" builtin="gradient" rgb1="0.02 0.03 0.06" rgb2="0.005 0.01 0.02" width="256" height="256"/>

    <!-- 5 Poly Haven CC0 1K PBR textures (decoded to PNG in memory, flat basenames) -->
    <texture name="tex_rock" type="2d" file="rock_surface_diff_1k.png"/>
    <texture name="tex_lichen" type="2d" file="lichen_rock_diff_1k.png"/>
    <texture name="tex_metal" type="2d" file="metal_plate_02_diff_1k.png"/>
    <texture name="tex_rusty" type="2d" file="rusty_metal_02_diff_1k.png"/>
    <texture name="tex_corrugated" type="2d" file="corrugated_iron_diff_1k.png"/>

    <!-- Volcanic basalt cavern surfaces (deep charcoal-slate so cyan Aquarqs & green Glyphid pop) -->
    <material name="cavern_floor" texture="tex_rock" texrepeat="0.44 0.44" texuniform="true" rgba="0.26 0.27 0.33 1" reflectance="0.0" specular="0.05" shininess="0.08"/>
    <material name="cavern_wall" texture="tex_rock" texrepeat="0.58 0.58" texuniform="true" rgba="0.20 0.21 0.27 1" specular="0.05" shininess="0.08"/>
    <material name="basalt_pillar" texture="tex_lichen" texrepeat="0.72 0.72" texuniform="true" rgba="0.30 0.33 0.39 1" specular="0.06" shininess="0.10"/>
    <material name="mineral_vein" rgba="0.08 0.72 0.98 1" emission="0.42" specular="0.35" shininess="0.45"/>
    <material name="cavern_nitra_crystal" rgba="0.70 0.10 0.12 1" emission="0.24" specular="0.25" shininess="0.35"/>
    <material name="cavern_nitra_dark" rgba="0.44 0.06 0.08 1" emission="0.12" specular="0.18" shininess="0.28"/>
    <material name="patrol_trail" rgba="0.16 0.54 0.18 0.45" emission="0.10"/>

    <!-- Central industrial Minehead materials -->
    <material name="minehead_pad" texture="tex_metal" texrepeat="0.8 0.8" texuniform="true" rgba="0.24 0.27 0.32 1" specular="0.12" shininess="0.18"/>
    <material name="minehead_steel" texture="tex_metal" texrepeat="1.1 1.1" texuniform="true" rgba="0.44 0.49 0.56 1" specular="0.24" shininess="0.32"/>
    <material name="minehead_iron" texture="tex_metal" texrepeat="1.0 1.0" texuniform="true" rgba="0.24 0.28 0.34 1" specular="0.18" shininess="0.26"/>
    <material name="minehead_rust" texture="tex_rusty" texrepeat="1.1 1.1" texuniform="true" rgba="0.62 0.42 0.28 1" specular="0.12" shininess="0.18"/>
    <material name="minehead_corrugated" texture="tex_corrugated" texrepeat="1.3 1.3" texuniform="true" rgba="0.40 0.45 0.52 1" specular="0.16" shininess="0.22"/>
    <material name="hopper_grate" texture="tex_metal" texrepeat="1.6 1.6" texuniform="true" rgba="0.14 0.16 0.20 1" specular="0.08" shininess="0.14"/>
    <material name="safety_amber" rgba="0.86 0.56 0.08 1" specular="0.14" shininess="0.20"/>
    <material name="amber_flood" rgba="1.0 0.78 0.32 1" emission="0.82"/>

    <!-- Dynamic Minehead chute LEDs & Launch Button states -->
    <material name="led_chute_empty" rgba="0.52 0.30 0.08 1" emission="0.28"/>
    <material name="led_chute_full" rgba="0.08 0.88 1.00 1" emission="0.85"/>
    <material name="btn_locked" rgba="0.52 0.10 0.10 1" emission="0.18" specular="0.15" shininess="0.22"/>
    <material name="btn_armed" rgba="1.00 0.14 0.10 1" emission="0.88" specular="0.25" shininess="0.35"/>
    <material name="btn_launched" rgba="0.12 0.94 0.32 1" emission="0.88" specular="0.25" shininess="0.35"/>

    <!-- Glowing cyan-blue faceted Aquarq crystal materials -->
    <material name="aquarq_deep" rgba="0.04 0.34 0.86 1" emission="0.32" specular="0.45" shininess="0.55"/>
    <material name="aquarq_glow" rgba="0.08 0.76 1.00 1" emission="0.58" specular="0.50" shininess="0.62"/>
    <material name="aquarq_bright" rgba="0.24 0.88 1.00 1" emission="0.72" specular="0.55" shininess="0.68"/>
    <material name="aquarq_core" rgba="0.62 0.96 1.00 1" emission="0.86" specular="0.60" shininess="0.75"/>

    <!-- Glyphid Praetorian materials + dynamic floor threat cone (saturated toxic green, zero wash-out) -->
    <material name="glyphid_armor" rgba="0.12 0.16 0.10 1" specular="0.10" shininess="0.16"/>
    <material name="glyphid_chitin" rgba="0.08 0.10 0.07 1" specular="0.08" shininess="0.14"/>
    <material name="glyphid_fang" rgba="0.70 0.66 0.52 1" specular="0.18" shininess="0.24"/>
    <material name="glyphid_abdomen" rgba="0.14 0.94 0.16 1" emission="0.62" specular="0.08" shininess="0.15"/>
    <material name="glyphid_cone_mat" rgba="0.10 0.88 0.16 0.19" emission="0.20" specular="0.0" shininess="0.0"/>
    <material name="glyphid_cone_edge" rgba="0.18 1.00 0.24 0.78" emission="0.50" specular="0.0" shininess="0.0"/>
    <material name="glyphid_prox_mat" rgba="0.96 0.30 0.10 0.56" emission="0.32" specular="0.0" shininess="0.0"/>
    <material name="glyphid_cone_off" rgba="0.14 0.45 0.14 0.0"/>

    <!-- Industrial mining wheeled rover base materials -->
    <material name="base_chassis_mat" texture="tex_metal" texrepeat="1 1" rgba="0.24 0.27 0.33 1" specular="0.18" shininess="0.24"/>
    <material name="base_yellow" rgba="0.92 0.62 0.10 1" specular="0.16" shininess="0.22"/>
    <material name="rubber_wheel" rgba="0.07 0.07 0.08 1" specular="0.03" shininess="0.05"/>
  </asset>

  <worldbody>
    <!-- Moody subterranean Hoxxes IV cavern shaft key light + focused warm Minehead floodlights -->
    <light name="cavern_shaft_key" directional="true" pos="-2.0 -3.5 11.0" dir="{key_dir}" diffuse="0.40 0.44 0.52" specular="0.09 0.10 0.12" castshadow="true"/>
    <light name="mh_flood_w" directional="false" pos="{mx-0.55:.2f} {my+0.25:.2f} 2.05" dir="-0.35 -0.45 -0.82" cutoff="125" exponent="1.0" diffuse="0.32 0.24 0.13" specular="0.06 0.05 0.03" attenuation="0.045 0.035 0.012" castshadow="false"/>
    <light name="mh_flood_e" directional="false" pos="{mx+0.55:.2f} {my+0.25:.2f} 2.05" dir="0.35 -0.45 -0.82" cutoff="125" exponent="1.0" diffuse="0.32 0.24 0.13" specular="0.06 0.05 0.03" attenuation="0.045 0.035 0.012" castshadow="false"/>
    <light name="cavern_fill_s" directional="false" pos="0.0 -5.2 4.8" dir="0.0 0.55 -0.83" cutoff="135" exponent="1.0" diffuse="0.14 0.18 0.24" specular="0.03 0.04 0.05" attenuation="0.020 0.015 0.004" castshadow="false"/>

    <!-- Cameras -->
    <camera name="main_cam" pos="{main_cam_pos[0]:.3f} {main_cam_pos[1]:.3f} {main_cam_pos[2]:.3f}" xyaxes="{main_xyaxes}" fovy="45"/>
    <camera name="hero_cam" pos="{hero_pos[0]:.3f} {hero_pos[1]:.3f} {hero_pos[2]:.3f}" xyaxes="{hero_xyaxes}" fovy="48"/>

    <!-- Dark volcanic Hoxxes IV basalt cavern floor -->
    <geom name="floor" type="plane" size="18 18 0.1" material="cavern_floor" friction="0.90 0.01 0.001"/>

    {minehead_xml}
    {cavern_xml}
    {aquarqs_xml}
    {glyphid_xml}

    <!-- Real Franka Emika Panda mounted on a Clearpath Ridgeback-class 0.50 m x 0.50 m mining rover base -->
    <body name="robot_base" pos="0 0 0">
      <joint name="base_x" type="slide" axis="1 0 0" damping="14"/>
      <joint name="base_y" type="slide" axis="0 1 0" damping="14"/>
      <joint name="base_yaw" type="hinge" axis="0 0 1" damping="4.5"/>
      <inertial pos="0 0 0.12" mass="34.0" diaginertia="1.3 1.3 1.9"/>
      <geom name="base_chassis_c" type="box" size="0.25 0.25 0.105" pos="0 0 0.135" group="3" friction="0.5 0.01 0.001"/>
      <geom name="base_deck_v" type="box" size="0.25 0.25 0.085" pos="0 0 0.155" material="base_chassis_mat" contype="0" conaffinity="0"/>
      <geom name="base_bumper_f" type="box" size="0.025 0.24 0.045" pos="0.255 0 0.115" material="base_yellow" contype="0" conaffinity="0"/>
      <geom name="base_bumper_b" type="box" size="0.025 0.24 0.045" pos="-0.255 0 0.115" material="minehead_rust" contype="0" conaffinity="0"/>
      <geom name="base_trim_l" type="box" size="0.23 0.016 0.034" pos="0 0.252 0.175" material="base_yellow" contype="0" conaffinity="0"/>
      <geom name="base_trim_r" type="box" size="0.23 0.016 0.034" pos="0 -0.252 0.175" material="base_yellow" contype="0" conaffinity="0"/>
      <geom name="base_headlamp_l" type="sphere" size="0.024" pos="0.268  0.14 0.165" material="amber_flood" contype="0" conaffinity="0"/>
      <geom name="base_headlamp_r" type="sphere" size="0.024" pos="0.268 -0.14 0.165" material="amber_flood" contype="0" conaffinity="0"/>
      <geom name="base_pedestal" type="cylinder" size="0.115 0.022" pos="0 0 0.24" material="minehead_steel" contype="0" conaffinity="0"/>
      <geom name="base_battery" type="box" size="0.075 0.15 0.055" pos="-0.165 0 0.265" material="minehead_iron" contype="0" conaffinity="0"/>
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
    <velocity name="act_glyphid_x" joint="glyphid_x" kv="260" forcerange="-450 450"/>
    <velocity name="act_glyphid_y" joint="glyphid_y" kv="260" forcerange="-450 450"/>
    <velocity name="act_glyphid_yaw" joint="glyphid_yaw" kv="75" forcerange="-160 160"/>
    {panda["actuator"]}
  </actuator>

  <contact>
    {panda["contact"]}
    <exclude body1="robot_base" body2="link0"/>
  </contact>
</mujoco>"""

    return mujoco.MjModel.from_xml_string(xml, assets)
