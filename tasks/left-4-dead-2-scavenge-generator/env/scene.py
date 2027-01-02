"""Photorealistic MuJoCo MJCF scene builder for Left 4 Dead 2 Scavenge generator fueling.

Imported ONLY inside env/sim.py (never at top level of env/trial.py) so pure-Python
checks and scan_layouts.py work with zero simulator dependencies.
"""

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
    FUNNEL_LOCAL,
    GEN_HALF_X,
    GEN_HALF_Y,
    LEVER_LOCAL,
    infected_patrol_pose,
)

TASK_DIR = pathlib.Path(__file__).resolve().parent.parent
PANDA_DIR = TASK_DIR / "env" / "panda"
SURFACES_DIR = TASK_DIR / "env" / "surfaces"

SURFACE_FILES = (
    "concrete_floor_worn_001_diff_1k.jpg",
    "painted_plaster_wall_diff_1k.jpg",
    "corrugated_iron_diff_1k.jpg",
    "metal_plate_02_diff_1k.jpg",
    "rusty_metal_02_diff_1k.jpg",
    "wood_table_worn_diff_1k.jpg",
)

# Cache raw binary assets in memory across repeated trials in one process
_ASSET_CACHE = None
_PANDA_SECTIONS = None


def _load_assets():
    global _ASSET_CACHE
    if _ASSET_CACHE is not None:
        return _ASSET_CACHE
    assets = {}
    with zipfile.ZipFile(PANDA_DIR / "panda_assets.zip") as zf:
        for info in zf.infolist():
            if not info.is_dir():
                assets["assets/" + info.filename] = zf.read(info.filename)
    for fname in SURFACE_FILES:
        fpath = SURFACES_DIR / fname
        if fpath.is_file():
            # Convert 1K Poly Haven JPEG surface to 512x512 PNG bytes in memory
            buf = io.BytesIO()
            with Image.open(fpath) as im:
                im.convert("RGB").resize((512, 512), Image.Resampling.BILINEAR).save(buf, format="PNG")
            png_name = pathlib.Path(fname).with_suffix(".png").name
            assets["surfaces/" + png_name] = buf.getvalue()
    _ASSET_CACHE = assets
    return assets


def _load_panda_sections():
    """Parse official Franka Emika Panda MJCF and apply physics.md gripping parameters."""
    global _PANDA_SECTIONS
    if _PANDA_SECTIONS is not None:
        return _PANDA_SECTIONS

    root = ET.fromstring((PANDA_DIR / "panda.xml").read_text(encoding="utf-8"))
    # Stiff high-friction fingertip pads (references/physics.md)
    for default in root.iter("default"):
        cls = default.attrib.get("class", "")
        if cls.startswith("fingertip_pad_collision"):
            geom = default.find("geom")
            if geom is not None:
                geom.set("solref", "0.004 1")
                geom.set("solimp", "0.95 0.99 0.001")
                geom.set("priority", "1")
                geom.set("friction", "2.0 0.01 0.001")

    # Configure real Franka Panda Hand grasp force (60 N/finger = 120 N split tendon,
    # within the Franka Emika Hand datasheet 70 N continuous / 140 N max specification)
    for act in root.iter("general"):
        if act.attrib.get("name") == "actuator8":
            act.set("forcerange", "-120 120")
            act.set("ctrlrange", "0 0.04")
            act.set("gainprm", "6500 0 0")
            act.set("biasprm", "0 -6500 -100")

    default_xml = "".join(ET.tostring(c, encoding="unicode") for c in root.find("default"))
    asset_xml = "".join(ET.tostring(c, encoding="unicode") for c in root.find("asset"))
    link0 = root.find("worldbody").find("body")
    for body in link0.iter("body"):
        if body.attrib.get("name") == "hand":
            ET.SubElement(
                body,
                "site",
                {"name": "grip_site", "pos": "0 0 0.103", "size": "0.007", "rgba": "0.1 0.95 0.2 0"},
            )
            # Wrist camera on front (+X) face of hand looking along +Z between the two gripper jaws
            ET.SubElement(
                body,
                "camera",
                {
                    "name": "wrist_cam",
                    "pos": "0.068 0.0 0.032",
                    "xyaxes": "0 1 0 0.956 0 0.293",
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


def _camera_xyaxes(pos, target):
    """Compute MuJoCo camera xyaxes string pointing from `pos` to `target` with world +Z up."""
    dx, dy, dz = target[0] - pos[0], target[1] - pos[1], target[2] - pos[2]
    fl = math.sqrt(dx * dx + dy * dy + dz * dz)
    fx, fy, fz = dx / fl, dy / fl, dz / fl
    rl = math.hypot(fy, -fx)
    rx, ry, rz = fy / rl, -fx / rl, 0.0
    ux = ry * fz - rz * fy
    uy = rz * fx - rx * fz
    uz = rx * fy - ry * fx
    return f"{rx:.5f} {ry:.5f} {rz:.5f} {ux:.5f} {uy:.5f} {uz:.5f}"


def _build_can_xml(can):
    """Sculpted bright-yellow 5-gallon fuel jerrycan with real parallel grasp handle & angled spout."""
    name = can["name"]
    cx, cy = can["pos"]
    yaw = can["yaw"]
    cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)
    return f"""
    <body name="{name}" pos="{cx:.3f} {cy:.3f} 0.0" quat="{cq:.6f} 0 0 {sq:.6f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 0.17" mass="0.85" diaginertia="0.006 0.007 0.005"/>
      <!-- Clean convex collision primitives (group 3 hidden from renderer) -->
      <geom name="{name}_body_c" type="box" size="0.105 0.085 0.095" pos="0 0 0.095" group="3" friction="0.9 0.01 0.001"/>
      <geom name="{name}_post_l_c" type="box" size="0.019 0.016 0.042" pos="0 -0.068 0.232" group="3"/>
      <geom name="{name}_post_r_c" type="box" size="0.019 0.016 0.042" pos="0  0.068 0.232" group="3"/>
      <geom name="{name}_handle_c" type="box" size="0.019 0.056 0.022" pos="0 0 0.262" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>
      <!-- Detailed visual jerrycan shell (group 0, non-colliding) -->
      <geom name="{name}_v_base" type="box" size="0.103 0.083 0.090" pos="0 0 0.093" material="can_yellow" contype="0" conaffinity="0"/>
      <geom name="{name}_v_foot" type="box" size="0.106 0.086 0.013" pos="0 0 0.013" material="can_yellow_dark" contype="0" conaffinity="0"/>
      <geom name="{name}_v_rib1" type="box" size="0.070 0.087 0.011" pos="0 0 0.062" material="can_yellow_dark" contype="0" conaffinity="0"/>
      <geom name="{name}_v_rib2" type="box" size="0.070 0.087 0.011" pos="0 0 0.128" material="can_yellow_dark" contype="0" conaffinity="0"/>
      <geom name="{name}_v_stripe" type="box" size="0.106 0.086 0.017" pos="0 0 0.095" material="hazard_red" contype="0" conaffinity="0"/>
      <geom name="{name}_v_shoulder" type="box" size="0.098 0.078 0.019" pos="0 0 0.192" material="can_yellow" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_l" type="box" size="0.018 0.016 0.042" pos="0 -0.066 0.232" material="can_yellow_dark" contype="0" conaffinity="0"/>
      <geom name="{name}_v_post_r" type="box" size="0.018 0.016 0.042" pos="0  0.066 0.232" material="can_yellow_dark" contype="0" conaffinity="0"/>
      <geom name="{name}_v_handle" type="box" size="0.019 0.060 0.021" pos="0 0 0.262" material="can_grip_black" contype="0" conaffinity="0"/>
      <geom name="{name}_v_neck" type="cylinder" size="0.024 0.020" pos="0.072 0 0.205" material="hazard_red" contype="0" conaffinity="0"/>
      <geom name="{name}_v_spout" type="capsule" fromto="0.078 0 0.215 0.168 0 0.272" size="0.015" material="can_spout_yellow" contype="0" conaffinity="0"/>
      <geom name="{name}_v_tip" type="cylinder" size="0.016 0.009" pos="0.172 0 0.274" euler="0 1.05 0" material="hazard_red" contype="0" conaffinity="0"/>
      <site name="{name}_spout" pos="0.175 0 0.275" size="0.010" rgba="1 0.3 0.1 0"/>
      <site name="{name}_handle" pos="0 0 0.262" size="0.008" rgba="0 1 0 0"/>
    </body>"""


def _build_pillar_xml(pillar):
    """Chamfered concrete structural pier (2.25 m tall: blocks 1.55 m eye LOS without obscuring main_cam)."""
    name = pillar["name"]
    px, py = pillar["pos"]
    hx, hy = pillar["half"]
    return f"""
    <body name="{name}" pos="{px:.3f} {py:.3f} 0.0">
      <!-- Collision box -->
      <geom name="{name}_c" type="box" size="{hx:.3f} {hy:.3f} 1.12" pos="0 0 1.12" group="3"/>
      <!-- Detailed visual pier -->
      <geom name="{name}_plinth" type="box" size="{hx+0.03:.3f} {hy+0.03:.3f} 0.14" pos="0 0 0.14" material="concrete_dark" contype="0" conaffinity="0"/>
      <geom name="{name}_band_y1" type="box" size="{hx+0.012:.3f} {hy+0.012:.3f} 0.17" pos="0 0 0.44" material="safety_yellow" contype="0" conaffinity="0"/>
      <geom name="{name}_band_b1" type="box" size="{hx+0.015:.3f} {hy+0.015:.3f} 0.050" pos="0 0 0.37" material="stripe_black" contype="0" conaffinity="0"/>
      <geom name="{name}_band_b2" type="box" size="{hx+0.015:.3f} {hy+0.015:.3f} 0.050" pos="0 0 0.51" material="stripe_black" contype="0" conaffinity="0"/>
      <geom name="{name}_shaft" type="box" size="{hx:.3f} {hy:.3f} 1.04" pos="0 0 1.14" material="concrete_pillar" contype="0" conaffinity="0"/>
      <geom name="{name}_cap" type="box" size="{hx+0.04:.3f} {hy+0.04:.3f} 0.09" pos="0 0 2.22" material="steel_plate" contype="0" conaffinity="0"/>
    </body>"""


def _build_crate_xml(crate):
    """Movable low wooden supply crate on a timber pallet (textured with Poly Haven wood_table_worn)."""
    name = crate["name"]
    cx, cy = crate["pos"]
    hx, hy = crate["half"]
    yaw = crate["yaw"]
    cq, sq = math.cos(0.5 * yaw), math.sin(0.5 * yaw)
    return f"""
    <body name="{name}" pos="{cx:.3f} {cy:.3f} 0.0" quat="{cq:.6f} 0 0 {sq:.6f}">
      <freejoint name="{name}_free"/>
      <inertial pos="0 0 0.19" mass="18.0" diaginertia="0.55 0.62 0.72"/>
      <geom name="{name}_c" type="box" size="{hx:.3f} {hy:.3f} 0.19" pos="0 0 0.19" group="3" friction="0.85 0.01 0.001"/>
      <geom name="{name}_pallet" type="box" size="{hx+0.02:.3f} {hy+0.02:.3f} 0.030" pos="0 0 0.030" material="wood_crate" contype="0" conaffinity="0"/>
      <geom name="{name}_box" type="box" size="{hx-0.01:.3f} {hy-0.01:.3f} 0.160" pos="0 0 0.220" material="wood_crate" contype="0" conaffinity="0"/>
      <geom name="{name}_frame_t" type="box" size="{hx+0.004:.3f} {hy+0.004:.3f} 0.020" pos="0 0 0.365" material="wood_trim" contype="0" conaffinity="0"/>
      <geom name="{name}_strap1" type="box" size="0.018 {hy+0.008:.3f} 0.162" pos="{-hx*0.5:.3f} 0 0.220" material="rusty_steel" contype="0" conaffinity="0"/>
      <geom name="{name}_strap2" type="box" size="0.018 {hy+0.008:.3f} 0.162" pos="{hx*0.5:.3f} 0 0.220" material="rusty_steel" contype="0" conaffinity="0"/>
    </body>"""


def _build_generator_xml(layout):
    """Detailed industrial red-and-steel diesel generator with intake funnel & real hinged starter lever."""
    gx, gy = layout["generator"]["pos"]
    fx, fy, fz = FUNNEL_LOCAL
    lx, ly, lz = LEVER_LOCAL
    return f"""
    <body name="generator" pos="{gx:.3f} {gy:.3f} 0.0">
      <!-- Clean collision box for main chassis -->
      <geom name="gen_chassis_c" type="box" size="{GEN_HALF_X:.3f} {GEN_HALF_Y:.3f} 0.48" pos="0 0 0.48" group="3"/>
      <!-- Detailed visual generator assembly -->
      <geom name="gen_skid_l" type="box" size="0.68 0.06 0.045" pos="0 -0.34 0.045" material="steel_plate" contype="0" conaffinity="0"/>
      <geom name="gen_skid_r" type="box" size="0.68 0.06 0.045" pos="0  0.34 0.045" material="steel_plate" contype="0" conaffinity="0"/>
      <geom name="gen_deck" type="box" size="0.64 0.39 0.05" pos="0 0 0.12" material="steel_plate" contype="0" conaffinity="0"/>
      <geom name="gen_tank" type="box" size="0.58 0.34 0.12" pos="0 0 0.28" material="gen_charcoal" contype="0" conaffinity="0"/>
      <geom name="gen_body_v" type="box" size="0.58 0.34 0.26" pos="0 0 0.66" material="gen_red" contype="0" conaffinity="0"/>
      <geom name="gen_roof" type="box" size="0.61 0.36 0.032" pos="0 0 0.945" material="gen_red_dark" contype="0" conaffinity="0"/>
      <!-- Protective steel roll-cage bars -->
      <geom name="gen_cage_fl" type="capsule" fromto="-0.61 -0.36 0.12 -0.61 -0.36 0.96" size="0.018" material="steel_plate" contype="0" conaffinity="0"/>
      <geom name="gen_cage_fr" type="capsule" fromto=" 0.61 -0.36 0.12  0.61 -0.36 0.96" size="0.018" material="steel_plate" contype="0" conaffinity="0"/>
      <geom name="gen_cage_bl" type="capsule" fromto="-0.61  0.36 0.12 -0.61  0.36 0.96" size="0.018" material="steel_plate" contype="0" conaffinity="0"/>
      <geom name="gen_cage_br" type="capsule" fromto=" 0.61  0.36 0.12  0.61  0.36 0.96" size="0.018" material="steel_plate" contype="0" conaffinity="0"/>
      <!-- Radiator grille with horizontal louver slats & control panel on front (-Y) face -->
      <geom name="gen_grille" type="box" size="0.24 0.015 0.18" pos="-0.22 -0.35 0.72" material="stripe_black" contype="0" conaffinity="0"/>
      <geom name="gen_louver_1" type="box" size="0.22 0.020 0.010" pos="-0.22 -0.358 0.82" material="steel_plate" contype="0" conaffinity="0"/>
      <geom name="gen_louver_2" type="box" size="0.22 0.020 0.010" pos="-0.22 -0.358 0.76" material="steel_plate" contype="0" conaffinity="0"/>
      <geom name="gen_louver_3" type="box" size="0.22 0.020 0.010" pos="-0.22 -0.358 0.70" material="steel_plate" contype="0" conaffinity="0"/>
      <geom name="gen_louver_4" type="box" size="0.22 0.020 0.010" pos="-0.22 -0.358 0.64" material="steel_plate" contype="0" conaffinity="0"/>
      <geom name="gen_panel" type="box" size="0.21 0.022 0.20" pos="0.28 -0.35 0.72" material="gen_charcoal" contype="0" conaffinity="0"/>
      <geom name="gen_gauge" type="cylinder" size="0.045 0.012" pos="0.19 -0.372 0.79" euler="1.5708 0 0" material="gauge_face" contype="0" conaffinity="0"/>
      <geom name="gen_gauge_rim" type="cylinder" size="0.052 0.008" pos="0.19 -0.368 0.79" euler="1.5708 0 0" material="steel_plate" contype="0" conaffinity="0"/>
      <geom name="gen_hazard_plate" type="box" size="0.14 0.012 0.032" pos="0.0 -0.352 0.34" material="safety_yellow" contype="0" conaffinity="0"/>
      <!-- Grounded rusted exhaust manifold, brackets, muffler & vertical stack -->
      <geom name="gen_exh_br1" type="cylinder" size="0.022 0.065" pos="-0.28 0.16 1.00" material="rusty_steel" contype="0" conaffinity="0"/>
      <geom name="gen_exh_br2" type="cylinder" size="0.022 0.065" pos="-0.46 0.16 1.00" material="rusty_steel" contype="0" conaffinity="0"/>
      <geom name="gen_muffler" type="cylinder" size="0.075 0.18" pos="-0.37 0.16 1.06" euler="0 1.5708 0" material="rusty_steel" contype="0" conaffinity="0"/>
      <geom name="gen_stack" type="cylinder" size="0.030 0.22" pos="-0.47 0.16 1.24" material="rusty_steel" contype="0" conaffinity="0"/>
      <!-- Galvanized Fuel Intake Funnel + Status LED Ring (front-left) -->
      <geom name="gen_funnel_pipe" type="cylinder" size="0.044 0.15" pos="{fx:.3f} {fy:.3f} {fz-0.15:.3f}" material="steel_plate" contype="0" conaffinity="0"/>
      <geom name="gen_funnel_brace" type="box" size="0.04 0.09 0.03" pos="{fx:.3f} {fy+0.07:.3f} {fz-0.16:.3f}" material="steel_plate" contype="0" conaffinity="0"/>
      <geom name="gen_funnel_cone" type="cylinder" size="0.115 0.035" pos="{fx:.3f} {fy:.3f} {fz-0.02:.3f}" material="steel_plate" contype="0" conaffinity="0"/>
      <geom name="gen_funnel_well" type="cylinder" size="0.095 0.012" pos="{fx:.3f} {fy:.3f} {fz+0.010:.3f}" material="stripe_black" contype="0" conaffinity="0"/>
      <geom name="gen_status_ring" type="cylinder" size="0.128 0.014" pos="{fx:.3f} {fy:.3f} {fz+0.002:.3f}" material="led_idle" contype="0" conaffinity="0"/>
      <site name="gen_funnel" pos="{fx:.3f} {fy:.3f} {fz:.3f}" size="0.06" rgba="0.2 0.9 0.3 0"/>
      <!-- Overhead work-light beacon on generator -->
      <geom name="gen_beacon_pole" type="cylinder" size="0.016 0.26" pos="0.46 0.22 1.20" material="steel_plate" contype="0" conaffinity="0"/>
      <geom name="gen_beacon_lamp" type="sphere" size="0.055" pos="0.46 0.22 1.48" material="led_idle" contype="0" conaffinity="0"/>
      <!-- Hinged Starter Lever (front-right, real physics hinge around +X!) -->
      <geom name="gen_lever_mount" type="box" size="0.06 0.045 0.06" pos="{lx:.3f} {ly+0.04:.3f} {lz:.3f}" material="steel_plate" contype="0" conaffinity="0"/>
      <body name="lever_pivot" pos="{lx:.3f} {ly:.3f} {lz:.3f}">
        <joint name="lever_hinge" type="hinge" axis="1 0 0" range="0.0 1.15" damping="0.35" frictionloss="0.50"/>
        <inertial pos="0 0 0.11" mass="0.35" diaginertia="0.002 0.002 0.0005"/>
        <geom name="lever_shaft_c" type="capsule" fromto="0 0 0 0 0 0.22" size="0.012" group="3"/>
        <geom name="lever_grip_c" type="box" size="0.048 0.016 0.016" pos="0 0 0.22" group="3" friction="2.0 0.01 0.001" solref="0.004 1"/>
        <geom name="lever_shaft_v" type="capsule" fromto="0 0 0 0 0 0.22" size="0.013" material="steel_plate" contype="0" conaffinity="0"/>
        <geom name="lever_grip_v" type="box" size="0.050 0.018 0.018" pos="0 0 0.22" material="safety_yellow" contype="0" conaffinity="0"/>
        <geom name="lever_cap_l" type="sphere" size="0.020" pos="-0.050 0 0.22" material="hazard_red" contype="0" conaffinity="0"/>
        <geom name="lever_cap_r" type="sphere" size="0.020" pos=" 0.050 0 0.22" material="hazard_red" contype="0" conaffinity="0"/>
        <site name="lever_tip" pos="0 0 0.22" size="0.010" rgba="1 1 0 0"/>
      </body>
    </body>"""


def _build_infected_xml(layout):
    """Articulated patrolling Infected figure on physical slide+yaw joints with clean ground FOV arc."""
    # Compact directional sight-cone indicator (1.85 m floor arc) so it clearly reads facing direction
    # and alert state without clipping through nearby concrete piers.
    cone_geoms = []
    reach = 1.75
    half_rad = math.radians(55.0)
    for k, ang in enumerate((-half_rad, half_rad)):
        ex = reach * math.cos(ang)
        ey = reach * math.sin(ang)
        cone_geoms.append(
            f'<geom name="inf_cone_{k}" type="capsule" fromto="0.32 0 0.025 {ex:.3f} {ey:.3f} 0.025" '
            f'size="0.022" material="cone_patrol" contype="0" conaffinity="0"/>'
        )
    n_arc = 7
    for k in range(n_arc):
        a0 = -half_rad + (2 * half_rad) * (k / n_arc)
        a1 = -half_rad + (2 * half_rad) * ((k + 1) / n_arc)
        cone_geoms.append(
            f'<geom name="inf_arc_{k}" type="capsule" '
            f'fromto="{reach*math.cos(a0):.3f} {reach*math.sin(a0):.3f} 0.025 '
            f'{reach*math.cos(a1):.3f} {reach*math.sin(a1):.3f} 0.025" '
            f'size="0.026" material="cone_patrol" contype="0" conaffinity="0"/>'
        )
    cone_xml = "\n      ".join(cone_geoms)

    return f"""
    <body name="infected" pos="0 0 0">
      <joint name="inf_x" type="slide" axis="1 0 0" damping="22"/>
      <joint name="inf_y" type="slide" axis="0 1 0" damping="22"/>
      <joint name="inf_yaw" type="hinge" axis="0 0 1" damping="6"/>
      <inertial pos="0 0 0.85" mass="65.0" diaginertia="8.0 8.0 2.5"/>
      <!-- Physical collision cylinder so the Infected has real mass and can collide/block -->
      <geom name="infected_c" type="cylinder" size="0.22 0.82" pos="0 0 0.84" group="3" friction="0.4 0.01 0.001"/>
      <!-- Articulated hunched Infected visual silhouette (facing local +X) -->
      <geom name="inf_leg_l" type="capsule" fromto="-0.03 0.09 0.08 0.01 0.09 0.78" size="0.068" material="inf_pants" contype="0" conaffinity="0"/>
      <geom name="inf_leg_r" type="capsule" fromto="0.04 -0.09 0.08 0.00 -0.09 0.78" size="0.068" material="inf_pants" contype="0" conaffinity="0"/>
      <geom name="inf_boot_l" type="box" size="0.10 0.055 0.04" pos="0.01 0.09 0.04" material="stripe_black" contype="0" conaffinity="0"/>
      <geom name="inf_boot_r" type="box" size="0.10 0.055 0.04" pos="0.06 -0.09 0.04" material="stripe_black" contype="0" conaffinity="0"/>
      <geom name="inf_pelvis" type="box" size="0.10 0.16 0.09" pos="0.0 0 0.82" material="inf_pants" contype="0" conaffinity="0"/>
      <geom name="inf_torso" type="capsule" fromto="0.0 0 0.88 0.10 0 1.38" size="0.165" material="inf_jacket" contype="0" conaffinity="0"/>
      <geom name="inf_shoulders" type="capsule" fromto="0.10 -0.20 1.36 0.10 0.20 1.36" size="0.085" material="inf_jacket" contype="0" conaffinity="0"/>
      <geom name="inf_head" type="sphere" size="0.115" pos="0.18 0 1.56" material="inf_skin" contype="0" conaffinity="0"/>
      <geom name="inf_eye_l" type="sphere" size="0.022" pos="0.28 0.042 1.58" material="inf_eye_glow" contype="0" conaffinity="0"/>
      <geom name="inf_eye_r" type="sphere" size="0.022" pos="0.28 -0.042 1.58" material="inf_eye_glow" contype="0" conaffinity="0"/>
      <geom name="inf_arm_l" type="capsule" fromto="0.10 0.22 1.34 0.34 0.20 1.08" size="0.050" material="inf_jacket" contype="0" conaffinity="0"/>
      <geom name="inf_arm_r" type="capsule" fromto="0.10 -0.22 1.34 0.34 -0.20 1.08" size="0.050" material="inf_jacket" contype="0" conaffinity="0"/>
      <geom name="inf_hand_l" type="sphere" size="0.045" pos="0.37 0.19 1.05" material="inf_skin" contype="0" conaffinity="0"/>
      <geom name="inf_hand_r" type="sphere" size="0.045" pos="0.37 -0.19 1.05" material="inf_skin" contype="0" conaffinity="0"/>
      <geom name="inf_status_ring" type="cylinder" size="0.34 0.012" pos="0 0 0.015" material="cone_patrol" contype="0" conaffinity="0"/>
      {cone_xml}
      <site name="infected_eye" pos="0.22 0 1.55" size="0.012" rgba="1 0.5 0 0"/>
    </body>"""


def _build_environment_xml(layout):
    """Garage atrium floor markings, perimeter walls, shutter doors, bollards, and overhead light fixtures."""
    hx, hy = ARENA_HALF_X, ARENA_HALF_Y
    gx, gy = layout["generator"]["pos"]
    wpts = layout["patrol"]["waypoints"]
    px0, px1 = min(p[0] for p in wpts), max(p[0] for p in wpts)
    py0, py1 = min(p[1] for p in wpts), max(p[1] for p in wpts)

    return f"""
    <!-- Thick perimeter walls (visual inner face at +-hx, +-hy; thick collision backing outward) -->
    <geom name="wall_n_c" type="box" size="{hx+0.5:.2f} 0.30 1.80" pos="0 {hy+0.30:.2f} 1.80" group="3"/>
    <geom name="wall_s_c" type="box" size="{hx+0.5:.2f} 0.30 1.80" pos="0 {-hy-0.30:.2f} 1.80" group="3"/>
    <geom name="wall_w_c" type="box" size="0.30 {hy+0.5:.2f} 1.80" pos="{-hx-0.30:.2f} 0 1.80" group="3"/>
    <geom name="wall_e_c" type="box" size="0.30 {hy+0.5:.2f} 1.80" pos="{hx+0.30:.2f} 0 1.80" group="3"/>

    <!-- Visual walls with Poly Haven painted plaster + concrete dado + safety stripe -->
    <geom name="wall_n_v" type="box" size="{hx+0.24:.2f} 0.14 1.55" pos="0 {hy+0.14:.2f} 1.55" material="plaster_wall" contype="0" conaffinity="0"/>
    <geom name="wall_w_v" type="box" size="0.14 {hy:.2f} 1.45" pos="{-hx-0.14:.2f} 0 1.45" material="plaster_wall" contype="0" conaffinity="0"/>
    <geom name="wall_e_v" type="box" size="0.14 {hy:.2f} 1.45" pos="{hx+0.14:.2f} 0 1.45" material="plaster_wall" contype="0" conaffinity="0"/>
    <!-- Low south garage curb wall so main_cam has completely unobstructed view -->
    <geom name="wall_s_curb" type="box" size="{hx+0.24:.2f} 0.14 0.16" pos="0 {-hy-0.14:.2f} 0.16" material="concrete_dark" contype="0" conaffinity="0"/>
    <geom name="wall_s_stripe" type="box" size="{hx+0.24:.2f} 0.15 0.04" pos="0 {-hy-0.14:.2f} 0.30" material="safety_yellow" contype="0" conaffinity="0"/>

    <!-- Lower concrete dado & painted yellow garage safety stripe on N/W/E walls -->
    <geom name="dado_n" type="box" size="{hx:.2f} 0.02 0.42" pos="0 {hy-0.01:.2f} 0.42" material="concrete_dark" contype="0" conaffinity="0"/>
    <geom name="dado_w" type="box" size="0.02 {hy:.2f} 0.42" pos="{-hx+0.01:.2f} 0 0.42" material="concrete_dark" contype="0" conaffinity="0"/>
    <geom name="dado_e" type="box" size="0.02 {hy:.2f} 0.42" pos="{hx-0.01:.2f} 0 0.42" material="concrete_dark" contype="0" conaffinity="0"/>
    <geom name="wall_stripe_n" type="box" size="{hx:.2f} 0.025 0.06" pos="0 {hy-0.012:.2f} 0.88" material="safety_yellow" contype="0" conaffinity="0"/>
    <geom name="wall_stripe_w" type="box" size="0.025 {hy:.2f} 0.06" pos="{-hx+0.012:.2f} 0 0.88" material="safety_yellow" contype="0" conaffinity="0"/>
    <geom name="wall_stripe_e" type="box" size="0.025 {hy:.2f} 0.06" pos="{hx-0.012:.2f} 0 0.88" material="safety_yellow" contype="0" conaffinity="0"/>

    <!-- Corrugated steel rolling shutter doors on North bay -->
    <geom name="shutter_n_l" type="box" size="1.55 0.04 1.25" pos="-3.85 {hy-0.02:.2f} 1.25" material="corrugated_door" contype="0" conaffinity="0"/>
    <geom name="shutter_n_r" type="box" size="1.55 0.04 1.25" pos=" 3.85 {hy-0.02:.2f} 1.25" material="corrugated_door" contype="0" conaffinity="0"/>
    <geom name="shutter_frame_nl" type="box" size="1.65 0.07 0.08" pos="-3.85 {hy-0.03:.2f} 2.54" material="steel_plate" contype="0" conaffinity="0"/>
    <geom name="shutter_frame_nr" type="box" size="1.65 0.07 0.08" pos=" 3.85 {hy-0.03:.2f} 2.54" material="steel_plate" contype="0" conaffinity="0"/>
    <geom name="exit_sign" type="box" size="0.34 0.03 0.13" pos="0 {hy-0.03:.2f} 2.68" material="exit_green" contype="0" conaffinity="0"/>
    <geom name="lamp_housing_n" type="box" size="0.65 0.14 0.05" pos="0.0 {hy-0.08:.2f} 2.98" material="steel_plate" contype="0" conaffinity="0"/>
    <geom name="lamp_glow_n" type="box" size="0.56 0.10 0.025" pos="0.0 {hy-0.08:.2f} 2.94" material="lamp_emissive" contype="0" conaffinity="0"/>

    <!-- Painted floor bay markings, generator hazard pad, and patrol lane stripes -->
    <geom name="gen_pad_outer" type="box" size="1.15 0.85 0.003" pos="{gx:.3f} {gy-0.25:.3f} 0.003" material="safety_yellow" contype="0" conaffinity="0"/>
    <geom name="gen_pad_inner" type="box" size="1.05 0.75 0.004" pos="{gx:.3f} {gy-0.25:.3f} 0.004" material="concrete_dark" contype="0" conaffinity="0"/>
    <geom name="patrol_line_w" type="box" size="0.035 {(py1-py0)*0.5:.2f} 0.003" pos="{px0:.3f} {(py0+py1)*0.5:.3f} 0.003" material="lane_stripe" contype="0" conaffinity="0"/>
    <geom name="patrol_line_e" type="box" size="0.035 {(py1-py0)*0.5:.2f} 0.003" pos="{px1:.3f} {(py0+py1)*0.5:.3f} 0.003" material="lane_stripe" contype="0" conaffinity="0"/>
    <geom name="patrol_line_n" type="box" size="{(px1-px0)*0.5:.2f} 0.035 0.003" pos="{(px0+px1)*0.5:.3f} {py1:.3f} 0.003" material="lane_stripe" contype="0" conaffinity="0"/>
    <geom name="patrol_line_s" type="box" size="{(px1-px0)*0.5:.2f} 0.035 0.003" pos="{(px0+px1)*0.5:.3f} {py0:.3f} 0.003" material="lane_stripe" contype="0" conaffinity="0"/>
    <geom name="bay_line_w1" type="box" size="1.35 0.035 0.003" pos="-4.80 1.45 0.003" material="bay_stripe" contype="0" conaffinity="0"/>
    <geom name="bay_line_w2" type="box" size="1.35 0.035 0.003" pos="-4.80 -2.15 0.003" material="bay_stripe" contype="0" conaffinity="0"/>
    <geom name="bay_line_e1" type="box" size="1.35 0.035 0.003" pos=" 4.80 1.45 0.003" material="bay_stripe" contype="0" conaffinity="0"/>
    <geom name="bay_line_e2" type="box" size="1.35 0.035 0.003" pos=" 4.80 -2.15 0.003" material="bay_stripe" contype="0" conaffinity="0"/>

    <!-- Industrial steel safety bollards flanking the generator bay -->
    <geom name="bollard_nl" type="cylinder" size="0.065 0.42" pos="{gx-1.65:.3f} {hy-0.35:.3f} 0.42" material="safety_yellow" contype="0" conaffinity="0"/>
    <geom name="bollard_nr" type="cylinder" size="0.065 0.42" pos="{gx+1.65:.3f} {hy-0.35:.3f} 0.42" material="safety_yellow" contype="0" conaffinity="0"/>
    <geom name="bollard_nl_top" type="sphere" size="0.068" pos="{gx-1.65:.3f} {hy-0.35:.3f} 0.84" material="hazard_red" contype="0" conaffinity="0"/>
    <geom name="bollard_nr_top" type="sphere" size="0.068" pos="{gx+1.65:.3f} {hy-0.35:.3f} 0.84" material="hazard_red" contype="0" conaffinity="0"/>
    """


def build_model(layout):
    """Build and compile the complete MuJoCo MjModel for `layout`."""
    panda = _load_panda_sections()
    assets = _load_assets()

    main_cam_pos = (0.0, -8.85, 8.35)
    main_cam_tgt = (0.0, 0.15, 0.35)
    main_xyaxes = _camera_xyaxes(main_cam_pos, main_cam_tgt)

    hero_pos = (layout["generator"]["pos"][0] - 2.10, layout["generator"]["pos"][1] - 2.35, 1.75)
    hero_tgt = (layout["generator"]["pos"][0], layout["generator"]["pos"][1] - 0.10, 0.62)
    hero_xyaxes = _camera_xyaxes(hero_pos, hero_tgt)

    pillars_xml = "\n".join(_build_pillar_xml(p) for p in layout["pillars"])
    crates_xml = "\n".join(_build_crate_xml(c) for c in layout["crates"])
    cans_xml = "\n".join(_build_can_xml(c) for c in layout["cans"])
    gen_xml = _build_generator_xml(layout)
    inf_xml = _build_infected_xml(layout)
    env_xml = _build_environment_xml(layout)

    xml = f"""<mujoco model="left_4_dead_2_scavenge_generator">
  <compiler angle="radian" meshdir="assets" texturedir="surfaces" autolimits="true"/>
  <option timestep="0.002" integrator="implicitfast" cone="elliptic" impratio="10"/>

  <visual>
    <global offwidth="1280" offheight="720" azimuth="90" elevation="-35"/>
    <quality shadowsize="4096"/>
    <headlight ambient="0.16 0.16 0.18" diffuse="0.22 0.22 0.24" specular="0.04 0.04 0.04"/>
    <map fogstart="22" fogend="40" znear="0.002" zfar="15"/>
  </visual>

  <default>
    {panda["default"]}
  </default>

  <asset>
    {panda["asset"]}
    <!-- Subtle industrial dusk skybox gradient so framing has zero harsh black void -->
    <texture name="skybox" type="skybox" builtin="gradient" rgb1="0.14 0.16 0.20" rgb2="0.06 0.07 0.09" width="256" height="256"/>

    <!-- 6 Poly Haven CC0 1K PBR surface textures (decoded to PNG in memory) -->
    <texture name="tex_concrete" type="2d" file="concrete_floor_worn_001_diff_1k.png"/>
    <texture name="tex_plaster" type="2d" file="painted_plaster_wall_diff_1k.png"/>
    <texture name="tex_corrugated" type="2d" file="corrugated_iron_diff_1k.png"/>
    <texture name="tex_metal" type="2d" file="metal_plate_02_diff_1k.png"/>
    <texture name="tex_rusty" type="2d" file="rusty_metal_02_diff_1k.png"/>
    <texture name="tex_wood" type="2d" file="wood_table_worn_diff_1k.png"/>

    <material name="garage_floor" texture="tex_concrete" texrepeat="11 10" texuniform="true" reflectance="0.0" specular="0.05" shininess="0.08" rgba="0.96 0.96 0.95 1"/>
    <material name="concrete_pillar" texture="tex_concrete" texrepeat="2 2" rgba="0.92 0.92 0.90 1" specular="0.05" shininess="0.08"/>
    <material name="concrete_dark" texture="tex_concrete" texrepeat="3 2" rgba="0.60 0.61 0.62 1" specular="0.04" shininess="0.06"/>
    <material name="plaster_wall" texture="tex_plaster" texrepeat="6 2" rgba="0.88 0.88 0.85 1" specular="0.04" shininess="0.06"/>
    <material name="corrugated_door" texture="tex_corrugated" texrepeat="2 2" rgba="0.84 0.86 0.88 1" specular="0.28" shininess="0.35"/>
    <material name="steel_plate" texture="tex_metal" texrepeat="2 2" rgba="0.86 0.88 0.90 1" specular="0.45" shininess="0.55"/>
    <material name="rusty_steel" texture="tex_rusty" texrepeat="1 1" rgba="0.92 0.80 0.70 1" specular="0.20" shininess="0.20"/>
    <material name="wood_crate" texture="tex_wood" texrepeat="1 1" rgba="0.96 0.88 0.74 1" specular="0.06" shininess="0.10"/>
    <material name="wood_trim" texture="tex_wood" texrepeat="1 1" rgba="0.72 0.60 0.45 1" specular="0.04" shininess="0.08"/>

    <!-- Industrial paint, hazard, LED & character materials -->
    <material name="can_yellow" rgba="0.97 0.78 0.06 1" specular="0.35" shininess="0.45"/>
    <material name="can_yellow_dark" rgba="0.82 0.62 0.04 1" specular="0.25" shininess="0.35"/>
    <material name="can_spout_yellow" rgba="0.99 0.82 0.12 1" specular="0.30" shininess="0.40"/>
    <material name="can_grip_black" rgba="0.14 0.15 0.17 1" specular="0.15" shininess="0.2"/>
    <material name="hazard_red" rgba="0.84 0.13 0.10 1" specular="0.25" shininess="0.30"/>
    <material name="safety_yellow" rgba="0.94 0.75 0.08 1" specular="0.18" shininess="0.22"/>
    <material name="lane_stripe" rgba="0.88 0.54 0.10 0.80" specular="0.05" shininess="0.08"/>
    <material name="bay_stripe" rgba="0.88 0.84 0.68 0.78" specular="0.05" shininess="0.08"/>
    <material name="stripe_black" rgba="0.13 0.14 0.16 1" specular="0.10" shininess="0.15"/>
    <material name="gen_red" rgba="0.74 0.12 0.10 1" specular="0.38" shininess="0.45"/>
    <material name="gen_red_dark" rgba="0.54 0.09 0.08 1" specular="0.30" shininess="0.40"/>
    <material name="gen_charcoal" rgba="0.20 0.21 0.24 1" specular="0.22" shininess="0.28"/>
    <material name="gauge_face" rgba="0.94 0.94 0.90 1" specular="0.35" shininess="0.45"/>
    <material name="led_idle" rgba="0.95 0.62 0.08 1" emission="0.45"/>
    <material name="led_pouring" rgba="0.15 0.92 0.35 1" emission="0.75"/>
    <material name="exit_green" rgba="0.12 0.84 0.28 1" emission="0.65"/>
    <material name="lamp_emissive" rgba="1.0 0.95 0.84 1" emission="0.95"/>

    <!-- Mobile base materials -->
    <material name="base_chassis_mat" texture="tex_metal" texrepeat="1 1" rgba="0.30 0.33 0.38 1" specular="0.35" shininess="0.40"/>
    <material name="base_accent" rgba="0.12 0.50 0.82 1" specular="0.30" shininess="0.40"/>
    <material name="rubber_wheel" rgba="0.10 0.10 0.11 1" specular="0.06" shininess="0.10"/>

    <!-- Patrolling Infected materials -->
    <material name="inf_jacket" rgba="0.24 0.29 0.22 1" specular="0.06" shininess="0.10"/>
    <material name="inf_pants" rgba="0.18 0.20 0.25 1" specular="0.05" shininess="0.08"/>
    <material name="inf_skin" rgba="0.50 0.53 0.45 1" specular="0.08" shininess="0.12"/>
    <material name="inf_eye_glow" rgba="1.0 0.72 0.18 1" emission="0.88"/>
    <material name="cone_patrol" rgba="0.96 0.68 0.16 0.52" emission="0.22"/>
    <material name="cone_alert" rgba="0.98 0.20 0.12 0.72" emission="0.48"/>
  </asset>

  <worldbody>
    <!-- Key directional overhead skylight with crisp shadows + industrial ceiling work-lights -->
    <light name="key_light" directional="true" pos="2.5 -4.5 9.5" dir="-0.22 0.36 -0.90" diffuse="0.72 0.69 0.64" specular="0.25 0.24 0.22" castshadow="true"/>
    <light name="work_light_n" directional="false" pos="0.0 3.6 3.5" dir="0 0 -1" diffuse="0.58 0.54 0.46" specular="0.18 0.16 0.14" attenuation="0.015 0.015 0.006" castshadow="true"/>
    <light name="work_light_w" directional="false" pos="-4.2 -0.5 4.0" dir="0 0 -1" diffuse="0.42 0.44 0.48" specular="0.10 0.10 0.12" attenuation="0.015 0.015 0.006" castshadow="false"/>
    <light name="work_light_e" directional="false" pos=" 4.2 -0.5 4.0" dir="0 0 -1" diffuse="0.42 0.44 0.48" specular="0.10 0.10 0.12" attenuation="0.015 0.015 0.006" castshadow="false"/>

    <!-- Cameras -->
    <camera name="main_cam" pos="{main_cam_pos[0]:.3f} {main_cam_pos[1]:.3f} {main_cam_pos[2]:.3f}" xyaxes="{main_xyaxes}" fovy="48"/>
    <camera name="hero_cam" pos="{hero_pos[0]:.3f} {hero_pos[1]:.3f} {hero_pos[2]:.3f}" xyaxes="{hero_xyaxes}" fovy="48"/>

    <!-- Textured worn concrete garage floor -->
    <geom name="floor" type="plane" size="16 16 0.1" material="garage_floor" friction="0.85 0.01 0.001"/>

    {env_xml}
    {pillars_xml}
    {gen_xml}
    {crates_xml}
    {cans_xml}
    {inf_xml}

    <!-- Real Franka Emika Panda mounted on a 0.50 m x 0.50 m wheeled industrial mobile base -->
    <body name="robot_base" pos="0 0 0">
      <joint name="base_x" type="slide" axis="1 0 0" damping="14"/>
      <joint name="base_y" type="slide" axis="0 1 0" damping="14"/>
      <joint name="base_yaw" type="hinge" axis="0 0 1" damping="4.5"/>
      <inertial pos="0 0 0.12" mass="34.0" diaginertia="1.3 1.3 1.9"/>
      <geom name="base_chassis_c" type="box" size="0.25 0.25 0.105" pos="0 0 0.135" group="3" friction="0.5 0.01 0.001"/>
      <geom name="base_deck_v" type="box" size="0.25 0.25 0.085" pos="0 0 0.155" material="base_chassis_mat" contype="0" conaffinity="0"/>
      <geom name="base_bumper_f" type="box" size="0.025 0.24 0.045" pos="0.255 0 0.115" material="safety_yellow" contype="0" conaffinity="0"/>
      <geom name="base_bumper_b" type="box" size="0.025 0.24 0.045" pos="-0.255 0 0.115" material="base_accent" contype="0" conaffinity="0"/>
      <geom name="base_trim_l" type="box" size="0.23 0.015 0.032" pos="0 0.252 0.175" material="base_accent" contype="0" conaffinity="0"/>
      <geom name="base_trim_r" type="box" size="0.23 0.015 0.032" pos="0 -0.252 0.175" material="base_accent" contype="0" conaffinity="0"/>
      <geom name="base_pedestal" type="cylinder" size="0.115 0.022" pos="0 0 0.24" material="steel_plate" contype="0" conaffinity="0"/>
      <geom name="base_battery" type="box" size="0.075 0.15 0.055" pos="-0.165 0 0.265" material="gen_charcoal" contype="0" conaffinity="0"/>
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
