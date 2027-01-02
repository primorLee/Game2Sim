"""Procedural photorealistic MuJoCo scene builder for zelda-totk-shrine-bridge-ur5e-allegro.

Loads the real Universal Robots UR5e 6-DOF arm + Wonik Allegro 16-DOF 4-finger dexterous
hand from env/ur5e_allegro/ur5e_allegro.xml + env/ur5e_allegro/ur5e_allegro_assets.zip
and applies the exact same 6 Poly Haven CC0 1K textures, shrine geometry, seesaw bridge,
anchor tray, bronze locking bolt, counterweights, orbs, sockets, pedestal, lighting, and
cameras as Robot 1 (zelda-totk-shrine-bridge).
"""

import io
import math
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from PIL import Image

from env.layout import BRIDGE_HALF_LEN, BRIDGE_LANE_HALF_W, CHAMBER_Y_MAX, CHAMBER_Y_MIN, FAR_X_MAX, FAR_X_MIN, NEAR_X_MAX, NEAR_X_MIN

ENV_DIR = Path(__file__).resolve().parent
UR5E_DIR = ENV_DIR / "ur5e_allegro"
SURFACES_DIR = ENV_DIR / "surfaces"

SURFACE_FILES = (
    "rock_surface_diff_1k.jpg",
    "lichen_rock_diff_1k.jpg",
    "brown_planks_03_diff_1k.jpg",
    "concrete_wall_008_diff_1k.jpg",
    "rough_wood_diff_1k.jpg",
    "metal_plate_02_diff_1k.jpg",
)

_CACHED_ASSETS = None
_CACHED_ROBOT_PARTS = None


def load_binary_assets():
    """Load UR5e+Allegro meshes from ur5e_allegro_assets.zip and Poly Haven textures into memory once."""
    global _CACHED_ASSETS
    if _CACHED_ASSETS is not None:
        return _CACHED_ASSETS
    assets = {}
    zip_path = UR5E_DIR / "ur5e_allegro_assets.zip"
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            if not info.is_dir():
                name = Path(info.filename).name
                assets[name] = zf.read(info.filename)
    for fname in SURFACE_FILES:
        fpath = SURFACES_DIR / fname
        if fpath.is_file():
            png_name = fpath.stem + ".png"
            buf = io.BytesIO()
            with Image.open(fpath) as img:
                img.convert("RGB").save(buf, format="PNG", compress_level=1)
            assets[png_name] = buf.getvalue()
    _CACHED_ASSETS = assets
    return assets


def _load_ur5e_allegro_parts():
    """Parse env/ur5e_allegro/ur5e_allegro.xml and extract defaults, assets, arm+hand tree, contacts, actuators."""
    global _CACHED_ROBOT_PARTS
    if _CACHED_ROBOT_PARTS is not None:
        return _CACHED_ROBOT_PARTS

    root = ET.parse(UR5E_DIR / "ur5e_allegro.xml").getroot()

    defaults_el = root.find("default")
    # Tune Menagerie UR5e PD damping from overdamped quasi-static (400/100) to physically
    # responsive critical damping (100/25) while preserving real UR5e 150 N*m / 28 N*m torque caps.
    for gen in defaults_el.iter("general"):
        if gen.get("biasprm") == "0 -2000 -400":
            gen.set("biasprm", "0 -2000 -100")
        elif gen.get("biasprm") == "0 -500 -100":
            gen.set("biasprm", "0 -500 -25")
    defaults_xml = "\n    ".join(ET.tostring(child, encoding="unicode") for child in defaults_el)

    asset_el = root.find("asset")
    robot_materials = []
    robot_meshes = []
    for child in asset_el:
        if child.tag == "material":
            robot_materials.append(ET.tostring(child, encoding="unicode"))
        elif child.tag == "mesh":
            robot_meshes.append(ET.tostring(child, encoding="unicode"))

    base_body = root.find("worldbody").find("body")
    if base_body is None or base_body.get("name") != "base":
        raise RuntimeError("ur5e_allegro.xml missing UR5e base body")
    # Orient wrist_cam right-side-up aimed directly into the Allegro grasp zone
    for cam in base_body.iter("camera"):
        if cam.get("name") == "wrist_cam":
            cam.set("pos", "-0.08 0.0 -0.14")
            cam.set("xyaxes", "0 -1 0 -0.58 0 0.815")
            cam.set("fovy", "65")
    base_xml = ET.tostring(base_body, encoding="unicode")

    contact_el = root.find("contact")
    excludes_xml = "\n    ".join(ET.tostring(child, encoding="unicode") for child in contact_el)

    act_el = root.find("actuator")
    actuators_xml = "\n    ".join(ET.tostring(child, encoding="unicode") for child in act_el)

    _CACHED_ROBOT_PARTS = {
        "defaults": defaults_xml,
        "materials": "\n    ".join(robot_materials),
        "meshes": "\n    ".join(robot_meshes),
        "base_body": base_xml,
        "excludes": excludes_xml,
        "actuators": actuators_xml,
    }
    return _CACHED_ROBOT_PARTS


def _column_xml(name, x, y, height=2.25, radius=0.14):
    """Build a sculpted fluted shrine stone column (visual only)."""
    return f"""
      <geom name="{name}_base" type="box" pos="{x:.3f} {y:.3f} 0.07" size="{radius + 0.05:.3f} {radius + 0.05:.3f} 0.07" material="mat_shrine_stone" contype="0" conaffinity="0"/>
      <geom name="{name}_plinth" type="box" pos="{x:.3f} {y:.3f} 0.17" size="{radius + 0.025:.3f} {radius + 0.025:.3f} 0.03" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
      <geom name="{name}_shaft" type="cylinder" pos="{x:.3f} {y:.3f} {0.18 + height * 0.45:.3f}" size="{radius:.3f} {height * 0.45:.3f}" material="mat_mossy_wall" contype="0" conaffinity="0"/>
      <geom name="{name}_band1" type="cylinder" pos="{x:.3f} {y:.3f} {height * 0.35:.3f}" size="{radius + 0.015:.3f} 0.025" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
      <geom name="{name}_band2" type="cylinder" pos="{x:.3f} {y:.3f} {height * 0.72:.3f}" size="{radius + 0.015:.3f} 0.025" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
      <geom name="{name}_rune" type="box" pos="{x:.3f} {y:.3f} {height * 0.54:.3f}" size="{radius + 0.008:.3f} 0.022 0.28" material="mat_zonai_emerald" contype="0" conaffinity="0"/>
      <geom name="{name}_cap" type="box" pos="{x:.3f} {y:.3f} {height:.3f}" size="{radius + 0.06:.3f} {radius + 0.06:.3f} 0.08" material="mat_shrine_stone" contype="0" conaffinity="0"/>"""


def _socket_xml(name, sx, sy):
    """Build a recessed 8-segment brass-rimmed floor orb socket with a true open center hollow."""
    parts = [
        f'<geom name="{name}_floor" type="cylinder" pos="{sx:.3f} {sy:.3f} 0.003" size="0.115 0.003" material="mat_altar_flagstone" contype="0" conaffinity="0"/>',
        f'<geom name="{name}_glow" type="cylinder" pos="{sx:.3f} {sy:.3f} 0.006" size="0.095 0.003" rgba="0.58 0.38 0.14 1" contype="0" conaffinity="0"/>',
        f'<geom name="{name}_base_ring" type="cylinder" pos="{sx:.3f} {sy:.3f} 0.012" size="0.165 0.012" material="mat_shrine_stone" contype="0" conaffinity="0"/>',
    ]
    r_mid = 0.138
    seg_half_len = 0.058
    for i in range(8):
        ang = i * (math.pi / 4.0)
        px = sx + r_mid * math.cos(ang)
        py = sy + r_mid * math.sin(ang)
        deg = math.degrees(ang)
        parts.append(
            f'<geom name="{name}_rim_{i}" type="box" pos="{px:.4f} {py:.4f} 0.030" '
            f'euler="0 0 {deg:.1f}" size="0.022 {seg_half_len:.4f} 0.028" '
            f'material="mat_ancient_bronze" friction="0.7 0.01 0.001" contype="1" conaffinity="1"/>'
        )
    return "\n      ".join(parts)


def _counterweight_xml(name, cx, cy, mass):
    """Build a carved stone counterweight block with iron bands and an overhead flat grip handle."""
    return f"""
    <body name="{name}" pos="{cx:.4f} {cy:.4f} 0.001">
      <freejoint name="{name}_joint"/>
      <inertial pos="0 0 0.082" mass="{mass:.3f}" diaginertia="0.012 0.012 0.013"/>
      <geom name="{name}_body" type="box" pos="0 0 0.075" size="0.085 0.085 0.075"
            material="mat_shrine_stone" friction="1.15 0.02 0.002" solref="0.006 1" contype="1" conaffinity="1"/>
      <geom name="{name}_cap" type="box" pos="0 0 0.152" size="0.078 0.078 0.005" material="mat_mossy_wall" contype="0" conaffinity="0"/>
      <geom name="{name}_band_l" type="box" pos="0 0 0.022" size="0.088 0.088 0.012" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
      <geom name="{name}_band_u" type="box" pos="0 0 0.128" size="0.088 0.088 0.012" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
      <geom name="{name}_rune_x" type="box" pos="0 0 0.075" size="0.087 0.022 0.036" material="mat_zonai_gold" contype="0" conaffinity="0"/>
      <geom name="{name}_rune_y" type="box" pos="0 0 0.075" size="0.022 0.087 0.036" material="mat_zonai_gold" contype="0" conaffinity="0"/>
      <geom name="{name}_post_1" type="box" pos="-0.050 0 0.176" size="0.012 0.016 0.026" material="mat_dark_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_post_2" type="box" pos="0.050 0 0.176" size="0.012 0.016 0.026" material="mat_dark_iron" contype="0" conaffinity="0"/>
      <geom name="{name}_handle" type="box" pos="0 0 0.206" size="0.060 0.018 0.018"
            material="mat_ancient_bronze" friction="1.8 0.02 0.002" solref="0.004 1" contype="1" conaffinity="1"/>
    </body>"""


def _orb_xml(name, ox, oy, mass):
    """Build a luminous faceted Zonai shrine energy orb with bronze filigree and a flat top crown grip lug."""
    return f"""
    <body name="{name}" pos="{ox:.4f} {oy:.4f} 0.002">
      <freejoint name="{name}_joint"/>
      <inertial pos="0 0 0.082" mass="{mass:.3f}" diaginertia="0.0024 0.0024 0.0024"/>
      <geom name="{name}_sphere" type="sphere" pos="0 0 0.082" size="0.080"
            material="mat_zonai_emerald" friction="0.85 0.015 0.002" solref="0.005 1" contype="1" conaffinity="1"/>
      <geom name="{name}_foot" type="cylinder" pos="0 0 0.006" size="0.042 0.006"
            material="mat_ancient_bronze" friction="1.0 0.02 0.002" contype="1" conaffinity="1"/>
      <geom name="{name}_eq_ring" type="cylinder" pos="0 0 0.082" size="0.084 0.009" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
      <geom name="{name}_core_band" type="cylinder" pos="0 0 0.082" size="0.0815 0.022" material="mat_zonai_gold" contype="0" conaffinity="0"/>
      <geom name="{name}_crown_collar" type="cylinder" pos="0 0 0.146" size="0.036 0.009" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
      <geom name="{name}_stem" type="cylinder" pos="0 0 0.156" size="0.014 0.012" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
      <geom name="{name}_handle" type="box" pos="0 0 0.178" size="0.034 0.019 0.020"
            material="mat_ancient_bronze" friction="1.8 0.02 0.002" solref="0.004 1" contype="1" conaffinity="1"/>
    </body>"""


def build_scene_xml(layout, rules_off=()):
    """Generate the complete MuJoCo MJCF XML string for a given layout and rule configuration."""
    off = set(rules_off)
    robot = _load_ur5e_allegro_parts()
    by = float(layout["bridge_y"])
    bolt_side = int(layout["bolt_side"])
    tray_side = int(layout["tray_side"])
    ped_x, ped_y = layout["pedestal"]

    az = math.radians(float(layout.get("key_azimuth_deg", 0.0)))
    key_dir_x = 0.36 * math.cos(az) - 0.30 * math.sin(az)
    key_dir_y = 0.36 * math.sin(az) + 0.30 * math.cos(az)

    if "bridge_tipping" in off:
        bridge_hinge_xml = (
            '<joint name="bridge_hinge" type="hinge" axis="0 1 0" '
            'range="-0.003 0.003" stiffness="2500" damping="120" springref="0"/>'
        )
    else:
        bridge_hinge_xml = (
            '<joint name="bridge_hinge" type="hinge" axis="0 1 0" '
            'range="-0.004 0.52" stiffness="620" damping="48" springref="0"/>'
        )

    balustrade_parts = []
    y_neg_top = by - 1.38
    y_pos_bot = by + 1.38
    for side_x, tag in ((-1.15, "near"), (1.15, "far")):
        if y_neg_top > CHAMBER_Y_MIN + 0.12:
            ym = 0.5 * (CHAMBER_Y_MIN + y_neg_top)
            yh = 0.5 * (y_neg_top - CHAMBER_Y_MIN)
            balustrade_parts.append(
                f'<geom name="parapet_{tag}_neg" type="box" pos="{side_x:.3f} {ym:.3f} 0.14" '
                f'size="0.06 {yh:.3f} 0.14" material="mat_shrine_stone" contype="1" conaffinity="1"/>'
            )
        if y_pos_bot < CHAMBER_Y_MAX - 0.12:
            ym = 0.5 * (y_pos_bot + CHAMBER_Y_MAX)
            yh = 0.5 * (CHAMBER_Y_MAX - y_pos_bot)
            balustrade_parts.append(
                f'<geom name="parapet_{tag}_pos" type="box" pos="{side_x:.3f} {ym:.3f} 0.14" '
                f'size="0.06 {yh:.3f} 0.14" material="mat_shrine_stone" contype="1" conaffinity="1"/>'
            )

    if "throw_and_parapet_enforcement" not in off:
        balustrade_parts.append(
            f'<geom name="chasm_ward_lintel" type="box" pos="0.98 {by:.3f} 1.44" '
            f'size="0.08 2.02 0.26" material="mat_mossy_wall" contype="1" conaffinity="1"/>'
        )
        balustrade_parts.append(
            f'<geom name="chasm_ward_trim" type="box" pos="0.98 {by:.3f} 1.18" '
            f'size="0.10 2.02 0.025" material="mat_ancient_bronze" contype="0" conaffinity="0"/>'
        )
        balustrade_parts.append(
            f'<geom name="chasm_ward_rune" type="box" pos="0.89 {by:.3f} 1.44" '
            f'size="0.01 1.45 0.036" material="mat_zonai_emerald" contype="0" conaffinity="0"/>'
        )
        for sy_pier in (-2.08, 2.08):
            balustrade_parts.append(
                f'<geom name="chasm_ward_pier_{sy_pier:+.1f}" type="box" pos="0.98 {sy_pier:.3f} 0.72" '
                f'size="0.10 0.10 0.92" material="mat_shrine_stone" contype="0" conaffinity="0"/>'
            )

    ty_loc = 0.78 * tray_side
    flange_y_loc = 0.65 * bolt_side
    bolt_x = -0.82
    bolt_housing_y = by + 0.96 * bolt_side
    bolt_axis_y = -bolt_side

    cw_xml = "\n".join(
        _counterweight_xml(name, info["pos"][0], info["pos"][1], info["mass"])
        for name, info in sorted(layout["counterweights"].items())
    )
    orb_xml = "\n".join(
        _orb_xml(name, info["pos"][0], info["pos"][1], info["mass"])
        for name, info in sorted(layout["orbs"].items())
    )
    cradle_xml = "\n".join(
        f'<geom name="cradle_{name}" type="cylinder" pos="{info["pos"][0]:.3f} {info["pos"][1]:.3f} 0.008" '
        f'size="0.115 0.008" material="mat_ancient_bronze" contype="0" conaffinity="0"/>'
        for name, info in sorted(layout["orbs"].items())
    )
    sockets_xml = "\n".join(
        _socket_xml(name, pos[0], pos[1]) for name, pos in sorted(layout["sockets"].items())
    )

    columns_xml = "\n".join(
        [
            _column_xml("col_nl", -3.35, 2.02, height=2.20),
            _column_xml("col_nm", -1.30, 2.02, height=2.20),
            _column_xml("col_fm", 1.30, 2.02, height=2.20),
            _column_xml("col_fr", 3.35, 2.02, height=2.20),
            _column_xml("col_fl_front", -3.35, -2.02, height=1.35),
            _column_xml("col_fr_front", 3.35, -2.02, height=1.35),
        ]
    )

    plank_slats = []
    for idx in range(11):
        px = -1.00 + idx * 0.20
        plank_slats.append(
            f'<geom name="bridge_plank_{idx}" type="box" pos="{px:.3f} 0 0.138" '
            f'size="0.088 {BRIDGE_LANE_HALF_W - 0.03:.3f} 0.008" material="mat_bridge_planks" contype="0" conaffinity="0"/>'
        )
    plank_slats_xml = "\n        ".join(plank_slats)

    near_w = NEAR_X_MAX - NEAR_X_MIN
    near_cx = 0.5 * (NEAR_X_MIN + NEAR_X_MAX)
    far_w = FAR_X_MAX - FAR_X_MIN
    far_cx = 0.5 * (FAR_X_MIN + FAR_X_MAX)
    ch_w = CHAMBER_Y_MAX - CHAMBER_Y_MIN

    xml = f"""<mujoco model="zelda_totk_shrine_bridge_ur5e_allegro">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="0.002" gravity="0 0 -9.81" cone="elliptic" impratio="10" integrator="implicitfast"/>

  <size nconmax="1200" njmax="3000"/>

  <visual>
    <global offwidth="1280" offheight="720" fovy="44"/>
    <quality shadowsize="4096" offsamples="4"/>
    <headlight ambient="0.20 0.21 0.23" diffuse="0.22 0.22 0.22" specular="0.14 0.14 0.14"/>
    <map znear="0.02" zfar="40" shadowclip="1.0"/>
    <rgba haze="0.07 0.11 0.13 1"/>
  </visual>

  <default>
    {robot["defaults"]}
  </default>

  <asset>
    <texture type="skybox" builtin="gradient" rgb1="0.11 0.16 0.21" rgb2="0.03 0.05 0.08" width="256" height="256"/>

    <!-- Poly Haven CC0 1K photographed PBR surface textures -->
    <texture name="tex_rock" type="2d" file="rock_surface_diff_1k.png"/>
    <texture name="tex_lichen" type="2d" file="lichen_rock_diff_1k.png"/>
    <texture name="tex_planks" type="2d" file="brown_planks_03_diff_1k.png"/>
    <texture name="tex_concrete" type="2d" file="concrete_wall_008_diff_1k.png"/>
    <texture name="tex_wood" type="2d" file="rough_wood_diff_1k.png"/>
    <texture name="tex_metal" type="2d" file="metal_plate_02_diff_1k.png"/>

    <material name="mat_shrine_stone" texture="tex_rock" texrepeat="3 3" rgba="0.90 0.85 0.76 1" specular="0.12" shininess="0.20"/>
    <material name="mat_mossy_wall" texture="tex_lichen" texrepeat="4 2" rgba="0.76 0.80 0.73 1" specular="0.08" shininess="0.12"/>
    <material name="mat_bridge_planks" texture="tex_planks" texrepeat="2 1" rgba="0.88 0.75 0.58 1" specular="0.16" shininess="0.24"/>
    <material name="mat_bridge_beams" texture="tex_wood" texrepeat="2 1" rgba="0.62 0.50 0.38 1" specular="0.10" shininess="0.15"/>
    <material name="mat_altar_flagstone" texture="tex_concrete" texrepeat="6 5" rgba="0.82 0.80 0.75 1" specular="0.15" shininess="0.22"/>
    <material name="mat_ancient_bronze" texture="tex_metal" texrepeat="2 2" rgba="0.82 0.64 0.34 1" specular="0.72" shininess="0.65" reflectance="0.14"/>
    <material name="mat_dark_iron" texture="tex_metal" texrepeat="2 2" rgba="0.34 0.36 0.40 1" specular="0.60" shininess="0.55"/>
    <material name="mat_robot_chassis" texture="tex_metal" texrepeat="2 2" rgba="0.24 0.27 0.32 1" specular="0.62" shininess="0.55"/>
    <material name="mat_rubber" rgba="0.13 0.14 0.15 1" specular="0.10" shininess="0.10"/>
    <material name="mat_zonai_emerald" rgba="0.16 0.96 0.68 1" emission="0.72" specular="0.90" shininess="0.85"/>
    <material name="mat_zonai_gold" rgba="0.96 0.78 0.30 1" emission="0.42" specular="0.85" shininess="0.80"/>
    <material name="mat_chasm_dark" rgba="0.06 0.09 0.11 1" specular="0.05" shininess="0.05"/>

    <!-- Universal Robots UR5e + Wonik Allegro Right Hand materials and meshes -->
    {robot["materials"]}
    {robot["meshes"]}
  </asset>

  <worldbody>
    <!-- Atmospheric ancient shrine lighting (identical to Robot 1) -->
    <light name="sun_key" directional="true" castshadow="true"
           pos="-3.5 -3.8 6.0" dir="{key_dir_x:.3f} {key_dir_y:.3f} -0.88"
           diffuse="0.92 0.87 0.78" specular="0.38 0.35 0.30" ambient="0.04 0.04 0.05"/>
    <light name="chasm_underglow" directional="false" castshadow="false"
           pos="0.0 {by:.3f} -1.45" dir="0 0 1"
           diffuse="0.14 0.56 0.46" specular="0.10 0.35 0.30" attenuation="1.0 0.22 0.08"/>
    <light name="altar_fill" directional="false" castshadow="false"
           pos="2.45 {by:.3f} 2.65" dir="0.1 0 -1"
           diffuse="0.46 0.42 0.34" specular="0.20 0.18 0.14" attenuation="1.0 0.14 0.03"/>
    <light name="near_fill" directional="false" castshadow="false"
           pos="-2.30 {by - 0.5:.3f} 2.50" dir="0.1 0.1 -1"
           diffuse="0.36 0.35 0.34" specular="0.14 0.14 0.14" attenuation="1.0 0.16 0.04"/>

    <!-- Elevated three-quarter player view framing near terrace, bridge over chasm, far sockets & full shrine archway -->
    <camera name="main_cam" pos="0.05 -6.20 4.05"
            xyaxes="0.998 0.060 0.000 -0.034 0.562 0.826" fovy="46"/>
    <camera name="bridge_cam" pos="-0.55 -2.45 1.45"
            xyaxes="0.985 0.174 0.000 -0.075 0.425 0.902" fovy="46"/>

    <!-- ===== NEAR & FAR SHRINE TERRACES (top flush at z = 0.000 m) ===== -->
    <geom name="near_terrace_floor" type="box" pos="{near_cx:.3f} 0 -0.40"
          size="{near_w * 0.5:.3f} {ch_w * 0.5:.3f} 0.40"
          material="mat_altar_flagstone" friction="0.9 0.02 0.002" contype="1" conaffinity="1"/>
    <geom name="far_terrace_floor" type="box" pos="{far_cx:.3f} 0 -0.40"
          size="{far_w * 0.5:.3f} {ch_w * 0.5:.3f} 0.40"
          material="mat_altar_flagstone" friction="0.9 0.02 0.002" contype="1" conaffinity="1"/>

    <geom name="near_cliff" type="box" pos="-1.24 0 -1.30" size="0.12 2.25 0.90" material="mat_mossy_wall" contype="0" conaffinity="0"/>
    <geom name="far_cliff" type="box" pos="1.24 0 -1.30" size="0.12 2.25 0.90" material="mat_mossy_wall" contype="0" conaffinity="0"/>
    <geom name="near_lip_trim" type="box" pos="-1.14 {by:.3f} -0.02" size="0.03 0.62 0.022" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
    <geom name="far_lip_trim" type="box" pos="1.14 {by:.3f} -0.02" size="0.03 0.62 0.022" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
    <geom name="near_lane_stripe_1" type="box" pos="-2.30 {by - 0.54:.3f} 0.002" size="1.12 0.024 0.002" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
    <geom name="near_lane_stripe_2" type="box" pos="-2.30 {by + 0.54:.3f} 0.002" size="1.12 0.024 0.002" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
    <geom name="far_lane_stripe_1" type="box" pos="2.15 {by - 0.54:.3f} 0.002" size="0.98 0.024 0.002" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
    <geom name="far_lane_stripe_2" type="box" pos="2.15 {by + 0.54:.3f} 0.002" size="0.98 0.024 0.002" material="mat_ancient_bronze" contype="0" conaffinity="0"/>

    <geom name="chasm_floor" type="box" pos="0 0 -2.20" size="1.30 2.25 0.10" material="mat_chasm_dark" contype="1" conaffinity="1"/>
    <geom name="plinth_front_skirt" type="box" pos="0 -2.24 -0.62" size="3.62 0.14 0.60" material="mat_shrine_stone" contype="0" conaffinity="0"/>
    <geom name="chasm_inner_front" type="box" pos="0 -2.14 -1.60" size="1.22 0.06 0.56" material="mat_chasm_dark" contype="0" conaffinity="0"/>
    <geom name="chasm_energy_1" type="box" pos="-0.55 0 -2.09" size="0.06 2.04 0.01" material="mat_zonai_emerald" contype="0" conaffinity="0"/>
    <geom name="chasm_energy_2" type="box" pos="0.00 0 -2.09" size="0.09 2.04 0.01" material="mat_zonai_emerald" contype="0" conaffinity="0"/>
    <geom name="chasm_energy_3" type="box" pos="0.55 0 -2.09" size="0.06 2.04 0.01" material="mat_zonai_emerald" contype="0" conaffinity="0"/>

    <geom name="fulcrum_pier" type="cylinder" pos="0.0 {by:.3f} -1.16" size="0.26 0.96" material="mat_mossy_wall" contype="0" conaffinity="0"/>
    <geom name="fulcrum_capital" type="box" pos="0.0 {by:.3f} -0.22" size="0.22 0.70 0.06" material="mat_shrine_stone" contype="0" conaffinity="0"/>
    <geom name="fulcrum_axle_vis" type="cylinder" pos="0.0 {by:.3f} -0.14" euler="1.5708 0 0" size="0.048 0.74" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
    <geom name="fulcrum_trunnion_l" type="box" pos="0.0 {by - 0.66:.3f} -0.14" size="0.09 0.06 0.09" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
    <geom name="fulcrum_trunnion_r" type="box" pos="0.0 {by + 0.66:.3f} -0.14" size="0.09 0.06 0.09" material="mat_ancient_bronze" contype="0" conaffinity="0"/>

    <geom name="wall_near" type="box" pos="-3.68 0 0.22" size="0.23 2.35 0.58" material="mat_shrine_stone" contype="1" conaffinity="1"/>
    <geom name="wall_far" type="box" pos="3.68 0 0.90" size="0.23 2.35 1.30" material="mat_mossy_wall" contype="1" conaffinity="1"/>
    <geom name="wall_back" type="box" pos="0 2.35 0.90" size="3.90 0.25 1.30" material="mat_mossy_wall" contype="1" conaffinity="1"/>
    <geom name="wall_front_curb" type="box" pos="0 -2.30 0.04" size="3.90 0.20 0.12" material="mat_shrine_stone" contype="1" conaffinity="1"/>
    <geom name="wall_back_cornice" type="box" pos="0 2.12 2.15" size="3.70 0.14 0.10" material="mat_shrine_stone" contype="0" conaffinity="0"/>
    <geom name="wall_back_rune" type="box" pos="0 2.09 1.15" size="3.20 0.015 0.045" material="mat_zonai_emerald" contype="0" conaffinity="0"/>

    {columns_xml}

    {"".join(balustrade_parts)}

    <!-- ===== ORNATE DOUBLE-PILLAR SHRINE ARCHWAY GATE (Far Altar X = +3.36) ===== -->
    <geom name="gate_pillar_1" type="box" pos="3.36 {by - 0.68:.3f} 1.02" size="0.16 0.16 1.02" material="mat_shrine_stone" contype="0" conaffinity="0"/>
    <geom name="gate_pillar_2" type="box" pos="3.36 {by + 0.68:.3f} 1.02" size="0.16 0.16 1.02" material="mat_shrine_stone" contype="0" conaffinity="0"/>
    <geom name="gate_trim_1" type="box" pos="3.36 {by - 0.68:.3f} 0.12" size="0.20 0.20 0.12" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
    <geom name="gate_trim_2" type="box" pos="3.36 {by + 0.68:.3f} 0.12" size="0.20 0.20 0.12" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
    <geom name="gate_lintel_1" type="box" pos="3.36 {by:.3f} 2.04" size="0.20 0.96 0.14" material="mat_shrine_stone" contype="0" conaffinity="0"/>
    <geom name="gate_lintel_2" type="box" pos="3.36 {by:.3f} 2.24" size="0.16 0.72 0.10" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
    <geom name="gate_crest" type="cylinder" pos="3.36 {by:.3f} 2.42" euler="0 1.5708 0" size="0.16 0.05" material="mat_zonai_gold" contype="0" conaffinity="0"/>
    <geom name="gate_rune_bar_0" type="box" pos="3.34 {by - 0.34:.3f} 1.00" size="0.03 0.05 0.86" rgba="0.55 0.36 0.16 1" contype="0" conaffinity="0"/>
    <geom name="gate_rune_bar_1" type="box" pos="3.34 {by:.3f} 1.00" size="0.03 0.06 0.86" rgba="0.55 0.36 0.16 1" contype="0" conaffinity="0"/>
    <geom name="gate_rune_bar_2" type="box" pos="3.34 {by + 0.34:.3f} 1.00" size="0.03 0.05 0.86" rgba="0.55 0.36 0.16 1" contype="0" conaffinity="0"/>

    <!-- ===== NEAR ORB CRADLES & FAR ALTAR RECESSED SOCKETS ===== -->
    {cradle_xml}
    {sockets_xml}

    <!-- ===== SPRING-LOADED SHRINE PEDESTAL PRESSURE SWITCH ===== -->
    <geom name="pedestal_base" type="cylinder" pos="{ped_x:.3f} {ped_y:.3f} 0.18" size="0.19 0.18" material="mat_shrine_stone" contype="1" conaffinity="1"/>
    <geom name="pedestal_collar" type="cylinder" pos="{ped_x:.3f} {ped_y:.3f} 0.365" size="0.165 0.015" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
    <body name="pedestal_switch" pos="{ped_x:.3f} {ped_y:.3f} 0.42">
      <inertial pos="0 0 0" mass="0.50" diaginertia="0.002 0.002 0.004"/>
      <joint name="pedestal_switch_joint" type="slide" axis="0 0 -1" range="0.0 0.06"
             stiffness="220" damping="18" springref="-0.045"/>
      <geom name="pedestal_plate" type="cylinder" pos="0 0 0" size="0.125 0.022"
            material="mat_ancient_bronze" friction="0.8 0.01 0.001" contype="1" conaffinity="1"/>
      <geom name="pedestal_glow" type="cylinder" pos="0 0 0.023" size="0.088 0.003"
            rgba="0.62 0.40 0.16 1" contype="0" conaffinity="0"/>
    </body>

    <!-- ===== CANTILEVERED PIVOTING TIMBER-AND-BRONZE SEESAW BRIDGE ===== -->
    <body name="seesaw_bridge" pos="0.0 {by:.3f} -0.14">
      <inertial pos="0.139 0.0 0.08" mass="18.0" diaginertia="3.0 8.5 9.0"/>
      {bridge_hinge_xml}
      <geom name="bridge_deck_col" type="box" pos="0 0 0.090" size="{BRIDGE_HALF_LEN:.3f} {BRIDGE_LANE_HALF_W:.3f} 0.050"
            material="mat_bridge_beams" friction="0.9 0.02 0.002" solref="0.004 1" contype="1" conaffinity="1"/>
      <geom name="bridge_apron_near" type="box" pos="-1.088 0 0.120" euler="0 -0.45 0" size="0.020 {BRIDGE_LANE_HALF_W - 0.01:.3f} 0.012"
            material="mat_ancient_bronze" friction="0.04 0.002 0.001" contype="1" conaffinity="1"/>
      <geom name="bridge_apron_far" type="box" pos="1.088 0 0.120" euler="0 0.45 0" size="0.020 {BRIDGE_LANE_HALF_W - 0.01:.3f} 0.012"
            material="mat_ancient_bronze" friction="0.04 0.002 0.001" contype="1" conaffinity="1"/>
      {plank_slats_xml}
      <geom name="bridge_rail_neg" type="box" pos="0 {-BRIDGE_LANE_HALF_W - 0.02:.3f} 0.125" size="{BRIDGE_HALF_LEN:.3f} 0.025 0.045" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
      <geom name="bridge_rail_pos" type="box" pos="0 {BRIDGE_LANE_HALF_W + 0.02:.3f} 0.125" size="{BRIDGE_HALF_LEN:.3f} 0.025 0.045" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
      <geom name="bridge_truss_1" type="box" pos="0 -0.36 0.02" size="0.98 0.05 0.04" material="mat_bridge_beams" contype="0" conaffinity="0"/>
      <geom name="bridge_truss_2" type="box" pos="0 0.36 0.02" size="0.98 0.05 0.04" material="mat_bridge_beams" contype="0" conaffinity="0"/>

      <geom name="anchor_tray_floor" type="box" pos="-0.78 {ty_loc:.3f} 0.090" size="0.28 0.22 0.042"
            material="mat_bridge_beams" friction="1.2 0.02 0.002" solref="0.004 1" contype="1" conaffinity="1"/>
      <geom name="anchor_tray_rim_outer" type="box" pos="-0.78 {ty_loc + 0.21 * tray_side:.3f} 0.145" size="0.29 0.018 0.022"
            material="mat_ancient_bronze" contype="1" conaffinity="1"/>
      <geom name="anchor_tray_rim_near" type="box" pos="-1.06 {ty_loc:.3f} 0.145" size="0.018 0.22 0.022"
            material="mat_ancient_bronze" contype="1" conaffinity="1"/>
      <geom name="anchor_tray_rim_far" type="box" pos="-0.50 {ty_loc:.3f} 0.145" size="0.018 0.22 0.022"
            material="mat_ancient_bronze" contype="1" conaffinity="1"/>
      <geom name="tray_slot_glow_0" type="box" pos="-0.92 {ty_loc:.3f} 0.133" size="0.088 0.088 0.002"
            rgba="0.62 0.42 0.16 1" contype="0" conaffinity="0"/>
      <geom name="tray_slot_glow_1" type="box" pos="-0.64 {ty_loc:.3f} 0.133" size="0.088 0.088 0.002"
            rgba="0.62 0.42 0.16 1" contype="0" conaffinity="0"/>

      <geom name="bridge_lock_flange" type="box" pos="{bolt_x:.3f} {flange_y_loc:.3f} 0.110" size="0.11 0.11 0.030"
            material="mat_ancient_bronze" friction="0.4 0.01 0.001" solref="0.003 1" priority="1" contype="1" conaffinity="1"/>
    </body>

    <!-- ===== FIXED STONE PIER & SLIDING BRONZE FULCRUM LOCKING BOLT ===== -->
    <geom name="bolt_pier" type="box" pos="{bolt_x:.3f} {bolt_housing_y + 0.10 * bolt_side:.3f} -0.35"
          size="0.16 0.22 0.35" material="mat_shrine_stone" contype="1" conaffinity="1"/>
    <geom name="bolt_sleeve_top" type="box" pos="{bolt_x:.3f} {bolt_housing_y + 0.06 * bolt_side:.3f} 0.092"
          size="0.13 0.14 0.018" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
    <geom name="bolt_lock_glow" type="box" pos="{bolt_x:.3f} {bolt_housing_y + 0.06 * bolt_side:.3f} 0.112"
          size="0.09 0.06 0.004" rgba="0.62 0.38 0.15 1" contype="0" conaffinity="0"/>

    <body name="lock_bolt" pos="{bolt_x:.3f} {bolt_housing_y:.3f} 0.038">
      <inertial pos="0 0 0" mass="1.4" diaginertia="0.008 0.008 0.008"/>
      <joint name="lock_bolt_joint" type="slide" axis="0 {bolt_axis_y} 0" range="0.0 0.18"
             damping="22.0" frictionloss="3.8"/>
      <geom name="lock_bolt_bar" type="box" pos="0 0 0" size="0.065 0.18 0.030"
            material="mat_ancient_bronze" friction="0.5 0.01 0.001" solref="0.003 1" priority="1" contype="1" conaffinity="1"/>
      <geom name="lock_bolt_paddle" type="box" pos="0 {0.165 * bolt_side:.3f} 0.055" size="0.075 0.025 0.065"
            material="mat_zonai_gold" friction="0.9 0.01 0.001" solref="0.004 1" contype="1" conaffinity="1"/>
    </body>

    <!-- ===== WHEELED MOBILE BASE + UNIVERSAL ROBOTS UR5e + WONIK ALLEGRO 16-DOF DEXTEROUS HAND ===== -->
    <body name="mobile_base" pos="0 0 0">
      <inertial pos="0 0 0.14" mass="34.0" diaginertia="1.1 1.1 1.4"/>
      <joint name="base_x" type="slide" axis="1 0 0" range="-3.35 3.35" damping="60" armature="2.0"/>
      <joint name="base_y" type="slide" axis="0 1 0" range="-1.98 1.98" damping="60" armature="2.0"/>
      <joint name="base_z" type="slide" axis="0 0 1" range="-1.80 0.50" damping="6.0" armature="0.5"/>
      <joint name="base_yaw" type="hinge" axis="0 0 1" limited="false" damping="18" armature="1.0"/>

      <geom name="wheel_col_fl" type="sphere" pos="0.185 0.185 0.085" size="0.085" friction="0.03 0.002 0.001" solref="0.004 1" priority="1" contype="1" conaffinity="1" rgba="0.1 0.1 0.1 0"/>
      <geom name="wheel_col_fr" type="sphere" pos="0.185 -0.185 0.085" size="0.085" friction="0.03 0.002 0.001" solref="0.004 1" priority="1" contype="1" conaffinity="1" rgba="0.1 0.1 0.1 0"/>
      <geom name="wheel_col_rl" type="sphere" pos="-0.185 0.185 0.085" size="0.085" friction="0.03 0.002 0.001" solref="0.004 1" priority="1" contype="1" conaffinity="1" rgba="0.1 0.1 0.1 0"/>
      <geom name="wheel_col_rr" type="sphere" pos="-0.185 -0.185 0.085" size="0.085" friction="0.03 0.002 0.001" solref="0.004 1" priority="1" contype="1" conaffinity="1" rgba="0.1 0.1 0.1 0"/>

      <geom name="base_chassis_col" type="box" pos="0 0 0.195" size="0.235 0.235 0.100"
            material="mat_robot_chassis" friction="0.4 0.01 0.001" contype="1" conaffinity="1"/>

      <geom name="base_deck_top" type="box" pos="0 0 0.296" size="0.242 0.242 0.010" material="mat_dark_iron" contype="0" conaffinity="0"/>
      <geom name="base_bumper_f" type="box" pos="0.242 0 0.15" size="0.014 0.21 0.025" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
      <geom name="base_bumper_r" type="box" pos="-0.242 0 0.15" size="0.014 0.21 0.025" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
      <geom name="base_led_strip" type="box" pos="0.244 0 0.235" size="0.006 0.14 0.010" material="mat_zonai_emerald" contype="0" conaffinity="0"/>
      <geom name="base_mount_flange" type="cylinder" pos="0.08 0 0.302" size="0.105 0.010" material="mat_dark_iron" contype="0" conaffinity="0"/>
      <geom name="wheel_vis_fl" type="cylinder" pos="0.175 0.225 0.085" euler="1.5708 0 0" size="0.082 0.028" material="mat_rubber" contype="0" conaffinity="0"/>
      <geom name="wheel_hub_fl" type="cylinder" pos="0.175 0.248 0.085" euler="1.5708 0 0" size="0.038 0.008" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
      <geom name="wheel_vis_fr" type="cylinder" pos="0.175 -0.225 0.085" euler="1.5708 0 0" size="0.082 0.028" material="mat_rubber" contype="0" conaffinity="0"/>
      <geom name="wheel_hub_fr" type="cylinder" pos="0.175 -0.248 0.085" euler="1.5708 0 0" size="0.038 0.008" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
      <geom name="wheel_vis_rl" type="cylinder" pos="-0.175 0.225 0.085" euler="1.5708 0 0" size="0.082 0.028" material="mat_rubber" contype="0" conaffinity="0"/>
      <geom name="wheel_hub_rl" type="cylinder" pos="-0.175 0.248 0.085" euler="1.5708 0 0" size="0.038 0.008" material="mat_ancient_bronze" contype="0" conaffinity="0"/>
      <geom name="wheel_vis_rr" type="cylinder" pos="-0.175 -0.225 0.085" euler="1.5708 0 0" size="0.082 0.028" material="mat_rubber" contype="0" conaffinity="0"/>
      <geom name="wheel_hub_rr" type="cylinder" pos="-0.175 -0.248 0.085" euler="1.5708 0 0" size="0.038 0.008" material="mat_ancient_bronze" contype="0" conaffinity="0"/>

      <!-- Universal Robots UR5e + Wonik Allegro Right Hand kinematic tree -->
      <body name="arm_mount" pos="0.08 0 0.305">
        {robot["base_body"]}
      </body>
    </body>

    <!-- ===== MOVABLE COUNTERWEIGHT BLOCKS & SHRINE ENERGY ORBS ===== -->
    {cw_xml}
    {orb_xml}
  </worldbody>

  <actuator>
    <general name="base_x_act" joint="base_x" dyntype="none" biastype="affine" ctrlrange="-3.35 3.35" forcerange="-260 260" gainprm="2200" biasprm="0 -2200 -280"/>
    <general name="base_y_act" joint="base_y" dyntype="none" biastype="affine" ctrlrange="-1.98 1.98" forcerange="-260 260" gainprm="2200" biasprm="0 -2200 -280"/>
    <general name="base_yaw_act" joint="base_yaw" dyntype="none" biastype="affine" ctrlrange="-1000 1000" forcerange="-90 90" gainprm="500" biasprm="0 -500 -75"/>
    {robot["actuators"]}
  </actuator>

  <contact>
    <exclude body1="mobile_base" body2="arm_mount"/>
    <exclude body1="mobile_base" body2="base"/>
    <exclude body1="mobile_base" body2="shoulder_link"/>
    <exclude body1="arm_mount" body2="base"/>
    <exclude body1="base" body2="shoulder_link"/>
    {robot["excludes"]}
  </contact>
</mujoco>
"""
    return xml
