"""MuJoCo diner kitchen world with Hello Robot Stretch 3 (MuJoCo Menagerie, Apache-2.0).

Loads downloads/hello_robot_stretch_3/stretch.xml (run env/get_robot.py first), replaces the
freejoint with planar (base_x, base_y, base_yaw) joints bounded by position actuators (per
Game2Sim's robot guide), keeps all published arm/wrist/gripper/camera links intact, and injects
a fully enclosed diner scene textured with Poly Haven CC0 scans.
"""

import math
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Generator, Iterable, List, Optional, Tuple

import mujoco
import numpy as np

from env.detect import Held, PattyCookTracker, check_tray_stack, inside_xy
from env.layout import (
    COUNTER_Z,
    EAST_COUNTER,
    GRILL_THICK,
    GRILL_Z,
    ITEM_DIMS,
    ITEM_MASS,
    NORTH_COUNTER,
    TRAY_THICK,
    TRAY_Z,
    WEST_COUNTER,
    item_kind,
    make_layout,
)
from env.rules import Game

STEP_S = 0.002
SUBSTEPS = 5  # control update every 0.01 s (100 Hz)
CTRL_DT = STEP_S * SUBSTEPS

ROBOT_DIR = Path(__file__).resolve().parents[1] / "downloads" / "hello_robot_stretch_3"
ROBOT_XML = ROBOT_DIR / "stretch.xml"

# Measured from Hello Robot Stretch 3 (link_grasp_center in base_link frame at yaw=0):
#   x_local = -0.021 m, y_local = -0.415 - arm, z_local = 0.115 + lift.
GC_LOCAL_X = -0.021
GC_BASE_Y = 0.415
WRIST_BASE_Z = 0.115
LIFT_MIN, LIFT_MAX = 0.0, 1.10
REACH_MIN, REACH_MAX = 0.0, 0.52
# Linear fingertip opening (~0.206 m at 0.04, ~0.002 m at -0.02):
#   0.026 gives ~0.12 m inner gap (2.5 cm/side margin on 7 cm items, clears 17 cm neighbors).
FINGER_OPEN = 0.026
FINGER_CLOSE = -0.012
FINGER_PLUNGER = -0.020
CARRY_Z = 0.760
HEAD_PAN_WORK = -1.5708
HEAD_TILT_WORK = -0.82

MAX_VX = 1.60
MAX_YAW = 5.0
MAX_LIFT = 0.65
MAX_REACH = 0.80
MAX_ROLL = 4.2
MAX_FINGER = 0.22


def _wrap_angle(angle: float) -> float:
    return math.atan2(math.sin(angle), math.cos(angle))


def _slew(cur: float, target: float, max_rate: float, dt: float) -> float:
    step = max_rate * dt
    if target > cur + step:
        return cur + step
    if target < cur - step:
        return cur - step
    return target


def _scene_fragment(layout: dict) -> Tuple[str, str, str]:
    """Returns (assets_xml, worldbody_xml, contact_xml) for the enclosed diner scene."""
    bell_x, bell_y = layout["bell"]
    top_colors = {"cheese": "0.96 0.78 0.16 1", "tomato": "0.86 0.19 0.16 1", "lettuce": "0.26 0.68 0.26 1"}

    item_bodies: List[str] = []
    prep_pans: List[str] = []
    for name, (ix, iy, iz) in layout["items"].items():
        kind = item_kind(name)
        hx, hy, hz = ITEM_DIMS[kind]
        mass = ITEM_MASS[kind]
        # Recessed stainless gastronorm pan rim around each prep slot (flush 3 mm height so fingers never snag).
        prep_pans.append(
            f'<geom name="pan_{name}_b" type="box" pos="{ix:.4f} {iy:.4f} {COUNTER_Z + 0.001:.4f}" size="0.062 0.062 0.001" rgba="0.56 0.59 0.62 1" contype="0" conaffinity="0" group="2"/>'
            f'<geom name="pan_{name}_rn" type="box" pos="{ix:.4f} {iy + 0.060:.4f} {COUNTER_Z + 0.0025:.4f}" size="0.062 0.003 0.002" material="mat_metal" contype="0" conaffinity="0" group="2"/>'
            f'<geom name="pan_{name}_rs" type="box" pos="{ix:.4f} {iy - 0.060:.4f} {COUNTER_Z + 0.0025:.4f}" size="0.062 0.003 0.002" material="mat_metal" contype="0" conaffinity="0" group="2"/>'
            f'<geom name="pan_{name}_rw" type="box" pos="{ix - 0.060:.4f} {iy:.4f} {COUNTER_Z + 0.0025:.4f}" size="0.003 0.062 0.002" material="mat_metal" contype="0" conaffinity="0" group="2"/>'
        )
        if kind == "bbun":
            vis = (
                f'<geom name="{name}_crust" type="cylinder" pos="0 0 -0.001" size="{hx * 0.99:.4f} {hz * 0.92:.4f}" material="mat_bun_bottom" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_crumb" type="cylinder" pos="0 0 {hz - 0.0015:.4f}" size="{hx * 0.92:.4f} 0.002" rgba="0.91 0.78 0.52 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            )
        elif kind == "tbun":
            seeds = []
            for k, (sx, sy) in enumerate(((0.014, 0.010), (-0.012, 0.012), (0.002, -0.015), (0.018, -0.008), (-0.017, -0.006), (0.004, 0.018), (-0.005, -0.004), (0.009, 0.002))):
                seeds.append(
                    f'<geom name="{name}_s{k}" type="ellipsoid" pos="{sx:.4f} {sy:.4f} {hz * 1.16:.4f}" size="0.0032 0.0018 0.0014" rgba="0.96 0.91 0.76 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                )
            vis = (
                f'<geom name="{name}_base" type="cylinder" pos="0 0 -0.002" size="{hx * 0.98:.4f} {hz * 0.80:.4f}" rgba="0.86 0.66 0.36 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_dome" type="ellipsoid" pos="0 0 {hz * 0.30:.4f}" size="{hx * 0.98:.4f} {hy * 0.98:.4f} {hz * 0.96:.4f}" material="mat_bun_top" contype="0" conaffinity="0" mass="0" group="2"/>'
                + "".join(seeds)
            )
        elif kind == "patty":
            vis = (
                f'<geom name="{name}_top" type="cylinder" pos="0 0 {hz * 0.45:.4f}" size="{hx * 0.99:.4f} {hz * 0.50:.4f}" rgba="0.72 0.28 0.26 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_bot" type="cylinder" pos="0 0 {-hz * 0.45:.4f}" size="{hx * 0.99:.4f} {hz * 0.50:.4f}" rgba="0.42 0.19 0.15 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_g1" type="box" pos="0 -0.014 {-hz + 0.0005:.4f}" size="{hx * 0.78:.4f} 0.0032 0.001" rgba="0.18 0.09 0.07 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_g2" type="box" pos="0 0.0 {-hz + 0.0005:.4f}" size="{hx * 0.86:.4f} 0.0032 0.001" rgba="0.18 0.09 0.07 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_g3" type="box" pos="0 0.014 {-hz + 0.0005:.4f}" size="{hx * 0.78:.4f} 0.0032 0.001" rgba="0.18 0.09 0.07 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            )
        elif name == "cheese":
            vis = (
                f'<geom name="{name}_vis" type="box" size="{hx * 1.04:.4f} {hy * 1.04:.4f} {hz * 0.92:.4f}" rgba="0.96 0.76 0.14 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_gloss" type="box" pos="0 0 {hz * 0.88:.4f}" size="{hx * 0.94:.4f} {hy * 0.94:.4f} 0.001" rgba="0.99 0.84 0.30 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            )
        elif name == "tomato":
            vis = (
                f'<geom name="{name}_rim" type="cylinder" size="{hx * 0.98:.4f} {hz * 0.94:.4f}" rgba="0.82 0.16 0.13 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_flesh" type="cylinder" pos="0 0 {hz * 0.90:.4f}" size="{hx * 0.82:.4f} 0.0012" rgba="0.94 0.34 0.24 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_core" type="cylinder" pos="0 0 {hz * 0.96:.4f}" size="{hx * 0.28:.4f} 0.0012" rgba="0.96 0.72 0.56 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            )
        else:
            vis = (
                f'<geom name="{name}_l1" type="cylinder" pos="0 0 -0.001" size="{hx * 1.04:.4f} {hz * 0.65:.4f}" rgba="0.22 0.58 0.20 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_l2" type="box" pos="0.004 0.003 {hz * 0.25:.4f}" euler="0 0 0.45" size="{hx * 0.96:.4f} {hy * 0.78:.4f} {hz * 0.45:.4f}" rgba="0.34 0.74 0.28 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_l3" type="box" pos="-0.004 -0.003 {hz * 0.40:.4f}" euler="0 0 -0.55" size="{hx * 0.92:.4f} {hy * 0.74:.4f} {hz * 0.38:.4f}" rgba="0.42 0.80 0.34 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            )
        item_bodies.append(
            f"""
    <body name="{name}" pos="{ix:.4f} {iy:.4f} {iz:.4f}">
      <freejoint name="{name}_free"/>
      <geom name="{name}_col" type="box" size="{hx} {hy} {hz}" mass="{mass}"
            friction="1.2 0.005 0.001" solref="0.004 1" group="3" rgba="0 0 0 0"/>
      {vis}
    </body>"""
        )

    burner_geoms: List[str] = []
    for idx, (bx, by) in enumerate(layout["burners"]):
        burner_geoms.append(
            f'<geom name="burner_{idx}_ring" type="cylinder" pos="{bx:.4f} {by:.4f} {GRILL_Z + 0.0005:.4f}" size="0.076 0.001" rgba="0.92 0.34 0.10 0.88" contype="0" conaffinity="0" group="2"/>'
            f'<geom name="burner_{idx}_inner" type="cylinder" pos="{bx:.4f} {by:.4f} {GRILL_Z + 0.0009:.4f}" size="0.046 0.001" rgba="0.16 0.16 0.18 1" contype="0" conaffinity="0" group="2"/>'
        )
        for off in (-0.044, -0.022, 0.0, 0.022, 0.044):
            burner_geoms.append(
                f'<geom name="grate_{idx}_{off:+.3f}" type="box" pos="{bx + off:.4f} {by:.4f} {GRILL_Z + 0.0013:.4f}" size="0.0032 0.070 0.001" rgba="0.11 0.11 0.13 1" contype="0" conaffinity="0" group="2"/>'
            )

    tray_geoms: List[str] = []
    for idx, (tx, ty) in layout["trays"].items():
        tcol = top_colors[layout["ticket_toppings"][idx]]
        tray_geoms.append(
            f'<geom name="tray_{idx}_col" type="box" pos="{tx:.4f} {ty:.4f} {COUNTER_Z + TRAY_THICK * 0.5:.4f}" size="0.108 0.108 {TRAY_THICK * 0.5:.4f}" rgba="0.94 0.93 0.90 1" friction="1.1 0.005 0.001"/>'
            f'<geom name="tray_{idx}_rim" type="box" pos="{tx:.4f} {ty:.4f} {COUNTER_Z + 0.0015:.4f}" size="0.114 0.114 0.0015" rgba="0.72 0.70 0.68 1" contype="0" conaffinity="0" group="2"/>'
            f'<geom name="tray_{idx}_badge" type="box" pos="{tx - 0.118:.4f} {ty:.4f} {COUNTER_Z + 0.004:.4f}" size="0.012 0.050 0.005" rgba="{tcol}" contype="0" conaffinity="0" group="2"/>'
        )

    wc, nc, ec = WEST_COUNTER, NORTH_COUNTER, EAST_COUNTER
    cab_details: List[str] = []
    cab_h = COUNTER_Z * 0.5 - 0.03
    for k, cy in enumerate((-0.78, -0.26, 0.26, 0.78)):
        cab_details.append(
            f'<geom name="w_panel_{k}" type="box" pos="{wc["x"] + wc["hx"] - 0.015:.4f} {cy:.3f} {cab_h:.3f}" size="0.008 0.22 {cab_h - 0.04:.3f}" rgba="0.28 0.19 0.13 1" contype="0" conaffinity="0" group="2"/>'
            f'<geom name="w_pull_{k}" type="box" pos="{wc["x"] + wc["hx"] - 0.005:.4f} {cy:.3f} {COUNTER_Z - 0.11:.3f}" size="0.007 0.052 0.009" material="mat_metal" contype="0" conaffinity="0" group="2"/>'
            f'<geom name="e_panel_{k}" type="box" pos="{ec["x"] - ec["hx"] + 0.015:.4f} {cy:.3f} {cab_h:.3f}" size="0.008 0.22 {cab_h - 0.04:.3f}" rgba="0.28 0.19 0.13 1" contype="0" conaffinity="0" group="2"/>'
            f'<geom name="e_pull_{k}" type="box" pos="{ec["x"] - ec["hx"] + 0.005:.4f} {cy:.3f} {COUNTER_Z - 0.11:.3f}" size="0.007 0.052 0.009" material="mat_metal" contype="0" conaffinity="0" group="2"/>'
        )
    for k, cx in enumerate((-0.36, 0.0, 0.36)):
        cab_details.append(
            f'<geom name="n_panel_{k}" type="box" pos="{cx:.3f} {nc["y"] - nc["hy"] + 0.015:.4f} {cab_h:.3f}" size="0.15 0.008 {cab_h - 0.06:.3f}" rgba="0.28 0.19 0.13 1" contype="0" conaffinity="0" group="2"/>'
            f'<geom name="n_pull_{k}" type="box" pos="{cx:.3f} {nc["y"] - nc["hy"] + 0.005:.4f} {COUNTER_Z - 0.14:.3f}" size="0.045 0.007 0.009" material="mat_metal" contype="0" conaffinity="0" group="2"/>'
            f'<geom name="knob_{k}" type="cylinder" pos="{cx:.3f} {nc["y"] - nc["hy"] - 0.008:.4f} {COUNTER_Z - 0.055:.3f}" euler="1.5708 0 0" size="0.018 0.012" rgba="0.14 0.14 0.16 1" contype="0" conaffinity="0" group="2"/>'
            f'<geom name="knob_cap_{k}" type="cylinder" pos="{cx:.3f} {nc["y"] - nc["hy"] - 0.019:.4f} {COUNTER_Z - 0.055:.3f}" euler="1.5708 0 0" size="0.012 0.003" rgba="0.82 0.22 0.16 1" contype="0" conaffinity="0" group="2"/>'
        )

    assets_xml = """
    <texture name="tex_floor" type="2d" file="diner_tile.png"/>
    <material name="mat_floor" texture="tex_floor" texrepeat="6 5" reflectance="0.0" roughness="0.88" specular="0.05"/>
    <texture name="tex_wall" type="2d" file="subway_wall.png"/>
    <material name="mat_wall" texture="tex_wall" texuniform="true" texrepeat="2 2" roughness="0.48" specular="0.14"/>
    <texture name="tex_stainless" type="2d" file="stainless.png"/>
    <material name="mat_counter_top" texture="tex_stainless" texuniform="true" texrepeat="2 2" roughness="0.34" specular="0.42"/>
    <texture name="tex_wood" type="2d" file="dark_wood.png"/>
    <material name="mat_counter_side" texture="tex_wood" texuniform="true" texrepeat="2 2" roughness="0.62" specular="0.12"/>
    <texture name="tex_griddle" type="2d" file="griddle_iron.png"/>
    <material name="mat_grill" texture="tex_griddle" texrepeat="1 1" roughness="0.54" specular="0.22"/>
    <texture name="tex_menu" type="2d" file="menu_board.png"/>
    <material name="mat_menu" texture="tex_menu" roughness="0.72" specular="0.06"/>
    <material name="mat_bun_bottom" rgba="0.84 0.61 0.30 1" roughness="0.78"/>
    <material name="mat_bun_top" rgba="0.80 0.54 0.24 1" roughness="0.68"/>
    <material name="mat_metal" texture="tex_stainless" texuniform="true" texrepeat="3 3" roughness="0.28" specular="0.58"/>
    <material name="mat_brass" rgba="0.86 0.68 0.22 1" roughness="0.22" specular="0.76"/>
    <texture name="tex_diner_sky" type="skybox" builtin="gradient" rgb1="0.86 0.82 0.76" rgb2="0.62 0.58 0.54" width="256" height="256"/>
    """

    worldbody_xml = f"""
    <light name="key_light" pos="-0.2 -0.6 2.55" dir="0.06 0.20 -0.98" diffuse="1.08 1.02 0.94"
           specular="0.16 0.15 0.14" castshadow="true"/>
    <light name="hood_strip" pos="0.0 1.04 1.38" dir="0 -0.08 -0.99" diffuse="0.78 0.64 0.44"
           specular="0.16 0.13 0.10" cutoff="82" castshadow="false"/>
    <light name="pendant_w" pos="-1.18 0.18 2.02" dir="-0.32 0.0 -0.95" diffuse="0.72 0.68 0.60"
           specular="0.12 0.12 0.10" cutoff="92" castshadow="false"/>
    <light name="pendant_e" pos="1.18 0.18 2.02" dir="0.32 0.0 -0.95" diffuse="0.72 0.68 0.60"
           specular="0.12 0.12 0.10" cutoff="92" castshadow="false"/>

    <camera name="overview_cam" pos="0.0 -2.62 2.26" xyaxes="1 0 0 0 0.56 0.83" fovy="58"/>
    <camera name="closeup_cam" pos="-0.82 -0.58 1.06" xyaxes="0.52 0.85 0 -0.46 0.28 0.84" fovy="46"/>
    <camera name="work_cam" pos="0.92 -0.35 1.32" xyaxes="0.68 0.73 0 -0.26 0.24 0.93" fovy="56"/>

    <!-- Enclosed diner kitchen: matte checkered tile floor, tall subway-tiled walls, wainscot trim, ceiling soffit -->
    <geom name="floor" type="plane" size="6.0 6.0 0.05" material="mat_floor" friction="1.0 0.005 0.001"/>
    <geom name="wall_north" type="box" pos="0 1.48 1.30" size="2.06 0.06 1.30" material="mat_wall"/>
    <geom name="wall_west" type="box" pos="-1.98 0 1.30" size="0.06 2.80 1.30" material="mat_wall"/>
    <geom name="wall_east" type="box" pos="1.98 0 1.30" size="0.06 2.80 1.30" material="mat_wall"/>
    <geom name="ceiling_back" type="box" pos="0 0.1 2.62" size="2.10 1.55 0.05" rgba="0.88 0.86 0.82 1" contype="0" conaffinity="0" group="2"/>
    <geom name="tile_band_n" type="box" pos="0 1.414 0.88" size="1.94 0.008 0.065" rgba="0.62 0.16 0.14 1" contype="0" conaffinity="0" group="2"/>
    <geom name="tile_band_w" type="box" pos="-1.914 0 0.88" size="0.008 2.60 0.065" rgba="0.62 0.16 0.14 1" contype="0" conaffinity="0" group="2"/>
    <geom name="tile_band_e" type="box" pos="1.914 0 0.88" size="0.008 2.60 0.065" rgba="0.62 0.16 0.14 1" contype="0" conaffinity="0" group="2"/>
    <geom name="chair_rail_n" type="box" pos="0 1.410 0.95" size="1.94 0.015 0.015" rgba="0.22 0.18 0.16 1" contype="0" conaffinity="0" group="2"/>
    <geom name="chair_rail_w" type="box" pos="-1.910 0 0.95" size="0.015 2.60 0.015" rgba="0.22 0.18 0.16 1" contype="0" conaffinity="0" group="2"/>
    <geom name="chair_rail_e" type="box" pos="1.910 0 0.95" size="0.015 2.60 0.015" rgba="0.22 0.18 0.16 1" contype="0" conaffinity="0" group="2"/>

    <!-- Stainless range hood, grease baffles, exhaust duct, and glowing under-hood LED -->
    <geom name="hood_body" type="box" pos="0.0 1.24 1.56" size="0.68 0.22 0.12" material="mat_metal" contype="0" conaffinity="0" group="2"/>
    <geom name="hood_lip" type="box" pos="0.0 1.02 1.48" size="0.70 0.025 0.042" material="mat_metal" contype="0" conaffinity="0" group="2"/>
    <geom name="hood_duct" type="box" pos="0.0 1.32 2.12" size="0.24 0.14 0.48" material="mat_metal" contype="0" conaffinity="0" group="2"/>
    <geom name="hood_filter_l" type="box" pos="-0.31 1.22 1.436" size="0.25 0.14 0.008" rgba="0.34 0.36 0.39 1" contype="0" conaffinity="0" group="2"/>
    <geom name="hood_filter_r" type="box" pos="0.31 1.22 1.436" size="0.25 0.14 0.008" rgba="0.34 0.36 0.39 1" contype="0" conaffinity="0" group="2"/>
    <geom name="hood_led" type="box" pos="0.0 1.08 1.438" size="0.50 0.020 0.006" rgba="1.0 0.93 0.76 1" contype="0" conaffinity="0" group="2"/>

    <!-- Framed slate BURGERIA menu board (NE wall) -->
    <geom name="menu_frame" type="box" pos="1.22 1.408 1.42" size="0.50 0.016 0.27" rgba="0.34 0.22 0.14 1" contype="0" conaffinity="0" group="2"/>
    <geom name="menu_face" type="box" pos="1.22 1.390 1.42" euler="1.5708 0 0" size="0.46 0.23 0.004" material="mat_menu" contype="0" conaffinity="0" group="2"/>

    <!-- Chrome ticket rail and 3 hanging order slips (NW wall) -->
    <geom name="ticket_rail" type="box" pos="-1.20 1.406 1.44" size="0.46 0.016 0.024" material="mat_metal" contype="0" conaffinity="0" group="2"/>
    <geom name="slip_1" type="box" pos="-1.46 1.396 1.32" size="0.080 0.004 0.105" rgba="0.96 0.94 0.88 1" contype="0" conaffinity="0" group="2"/>
    <geom name="slip_1_bar" type="box" pos="-1.46 1.390 1.40" size="0.074 0.002 0.014" rgba="{top_colors[layout['ticket_toppings'][1]]}" contype="0" conaffinity="0" group="2"/>
    <geom name="slip_2" type="box" pos="-1.20 1.396 1.32" size="0.080 0.004 0.105" rgba="0.96 0.94 0.88 1" contype="0" conaffinity="0" group="2"/>
    <geom name="slip_2_bar" type="box" pos="-1.20 1.390 1.40" size="0.074 0.002 0.014" rgba="{top_colors[layout['ticket_toppings'][2]]}" contype="0" conaffinity="0" group="2"/>
    <geom name="slip_3" type="box" pos="-0.94 1.396 1.32" size="0.080 0.004 0.105" rgba="0.96 0.94 0.88 1" contype="0" conaffinity="0" group="2"/>
    <geom name="slip_3_bar" type="box" pos="-0.94 1.390 1.40" size="0.074 0.002 0.014" rgba="{top_colors[layout['ticket_toppings'][3]]}" contype="0" conaffinity="0" group="2"/>

    <!-- Side wall stainless prep shelf (west) and pass-through diner clock (north) -->
    <geom name="w_shelf" type="box" pos="-1.78 0.0 1.24" size="0.13 0.65 0.016" material="mat_metal" contype="0" conaffinity="0" group="2"/>
    <geom name="w_jar_1" type="cylinder" pos="-1.78 -0.35 1.316" size="0.042 0.060" rgba="0.88 0.86 0.80 1" contype="0" conaffinity="0" group="2"/>
    <geom name="w_jar_2" type="cylinder" pos="-1.78 -0.18 1.306" size="0.036 0.050" rgba="0.62 0.42 0.24 1" contype="0" conaffinity="0" group="2"/>
    <geom name="clock_rim" type="cylinder" pos="-0.0 1.408 2.15" euler="1.5708 0 0" size="0.13 0.018" rgba="0.18 0.18 0.20 1" contype="0" conaffinity="0" group="2"/>
    <geom name="clock_face" type="cylinder" pos="0.0 1.392 2.15" euler="1.5708 0 0" size="0.112 0.004" rgba="0.96 0.95 0.90 1" contype="0" conaffinity="0" group="2"/>
    <geom name="clock_h" type="box" pos="0.0 1.384 2.18" size="0.006 0.002 0.045" rgba="0.12 0.12 0.14 1" contype="0" conaffinity="0" group="2"/>
    <geom name="clock_m" type="box" pos="0.032 1.384 2.15" size="0.038 0.002 0.005" rgba="0.12 0.12 0.14 1" contype="0" conaffinity="0" group="2"/>

    <!-- Hanging red-enameled pendant lamp fixtures -->
    <geom name="lamp_w_rod" type="cylinder" pos="-1.18 0.18 2.34" size="0.012 0.24" rgba="0.16 0.16 0.18 1" contype="0" conaffinity="0" group="2"/>
    <geom name="lamp_w_shade" type="cylinder" pos="-1.18 0.18 2.08" size="0.15 0.040" rgba="0.62 0.16 0.14 1" contype="0" conaffinity="0" group="2"/>
    <geom name="lamp_w_bulb" type="sphere" pos="-1.18 0.18 2.03" size="0.048" rgba="1.0 0.94 0.78 1" contype="0" conaffinity="0" group="2"/>
    <geom name="lamp_e_rod" type="cylinder" pos="1.18 0.18 2.34" size="0.012 0.24" rgba="0.16 0.16 0.18 1" contype="0" conaffinity="0" group="2"/>
    <geom name="lamp_e_shade" type="cylinder" pos="1.18 0.18 2.08" size="0.15 0.040" rgba="0.62 0.16 0.14 1" contype="0" conaffinity="0" group="2"/>
    <geom name="lamp_e_bulb" type="sphere" pos="1.18 0.18 2.03" size="0.048" rgba="1.0 0.94 0.78 1" contype="0" conaffinity="0" group="2"/>

    <!-- Condiments, utensils, napkin dispenser, stacked plates (back corners, clear of gripper) -->
    <geom name="ketchup_body" type="cylinder" pos="-1.74 0.96 {COUNTER_Z + 0.080:.4f}" size="0.028 0.080" rgba="0.78 0.14 0.12 1" contype="0" conaffinity="0" group="2"/>
    <geom name="ketchup_cap" type="cylinder" pos="-1.74 0.96 {COUNTER_Z + 0.175:.4f}" size="0.011 0.016" rgba="0.94 0.92 0.88 1" contype="0" conaffinity="0" group="2"/>
    <geom name="mustard_body" type="cylinder" pos="-1.74 0.86 {COUNTER_Z + 0.075:.4f}" size="0.026 0.075" rgba="0.90 0.72 0.14 1" contype="0" conaffinity="0" group="2"/>
    <geom name="mustard_cap" type="cylinder" pos="-1.74 0.86 {COUNTER_Z + 0.165:.4f}" size="0.010 0.014" rgba="0.94 0.92 0.88 1" contype="0" conaffinity="0" group="2"/>
    <geom name="napkin_box" type="box" pos="1.74 0.96 {COUNTER_Z + 0.060:.4f}" size="0.058 0.048 0.060" material="mat_metal" contype="0" conaffinity="0" group="2"/>
    <geom name="napkin_front" type="box" pos="1.680 0.96 {COUNTER_Z + 0.060:.4f}" size="0.004 0.034 0.042" rgba="0.96 0.95 0.92 1" contype="0" conaffinity="0" group="2"/>
    <geom name="plate_stack" type="cylinder" pos="1.74 -0.94 {COUNTER_Z + 0.036:.4f}" size="0.072 0.036" rgba="0.94 0.93 0.90 1" contype="0" conaffinity="0" group="2"/>
    <geom name="plate_rim" type="cylinder" pos="1.74 -0.94 {COUNTER_Z + 0.073:.4f}" size="0.072 0.002" rgba="0.62 0.16 0.14 1" contype="0" conaffinity="0" group="2"/>
    <geom name="utensil_crock" type="cylinder" pos="-1.74 -0.96 {COUNTER_Z + 0.070:.4f}" size="0.046 0.070" rgba="0.30 0.34 0.40 1" contype="0" conaffinity="0" group="2"/>
    <geom name="spatula_h" type="cylinder" pos="-1.74 -0.96 {COUNTER_Z + 0.175:.4f}" euler="0.18 0.12 0" size="0.008 0.070" rgba="0.60 0.38 0.22 1" contype="0" conaffinity="0" group="2"/>

    <!-- West prep counter with walnut cabinetry and recessed gastronorm pans -->
    <geom name="west_base" type="box" pos="{wc['x']} {wc['y']} {COUNTER_Z * 0.5 - 0.01:.4f}"
          size="{wc['hx'] - 0.02:.4f} {wc['hy'] - 0.02:.4f} {COUNTER_Z * 0.5 - 0.01:.4f}" material="mat_counter_side"/>
    <geom name="west_top" type="box" pos="{wc['x']} {wc['y']} {COUNTER_Z - 0.01:.4f}"
          size="{wc['hx']} {wc['hy']} 0.01" material="mat_counter_top" friction="1.1 0.005 0.001"/>
    <geom name="west_kick" type="box" pos="{wc['x'] + wc['hx'] - 0.025:.4f} {wc['y']} 0.035" size="0.012 {wc['hy'] - 0.02:.4f} 0.035" rgba="0.14 0.13 0.13 1" contype="0" conaffinity="0" group="2"/>
    {"".join(prep_pans)}

    <!-- North grill counter -->
    <geom name="north_base" type="box" pos="{nc['x']} {nc['y']} {COUNTER_Z * 0.5 - 0.01:.4f}"
          size="{nc['hx'] - 0.02:.4f} {nc['hy'] - 0.02:.4f} {COUNTER_Z * 0.5 - 0.01:.4f}" material="mat_counter_side"/>
    <geom name="north_top" type="box" pos="{nc['x']} {nc['y']} {COUNTER_Z - 0.01:.4f}"
          size="{nc['hx']} {nc['hy']} 0.01" material="mat_counter_top" friction="1.1 0.005 0.001"/>
    <geom name="north_kick" type="box" pos="{nc['x']} {nc['y'] - nc['hy'] + 0.025:.4f} 0.035" size="{nc['hx'] - 0.02:.4f} 0.012 0.035" rgba="0.14 0.13 0.13 1" contype="0" conaffinity="0" group="2"/>
    <geom name="griddle" type="box" pos="0.0 1.02 {COUNTER_Z + GRILL_THICK * 0.5:.4f}"
          size="0.56 0.11 {GRILL_THICK * 0.5:.4f}" material="mat_grill" friction="1.1 0.005 0.001"/>
    <geom name="griddle_guard_b" type="box" pos="0.0 1.145 {COUNTER_Z + 0.055:.4f}" size="0.57 0.012 0.055" material="mat_metal" contype="0" conaffinity="0" group="2"/>
    <geom name="griddle_guard_l" type="box" pos="-0.572 1.02 {COUNTER_Z + 0.038:.4f}" size="0.010 0.12 0.038" material="mat_metal" contype="0" conaffinity="0" group="2"/>
    <geom name="griddle_guard_r" type="box" pos="0.572 1.02 {COUNTER_Z + 0.038:.4f}" size="0.010 0.12 0.038" material="mat_metal" contype="0" conaffinity="0" group="2"/>
    {"".join(burner_geoms)}

    <!-- East build & serve counter -->
    <geom name="east_base" type="box" pos="{ec['x']} {ec['y']} {COUNTER_Z * 0.5 - 0.01:.4f}"
          size="{ec['hx'] - 0.02:.4f} {ec['hy'] - 0.02:.4f} {COUNTER_Z * 0.5 - 0.01:.4f}" material="mat_counter_side"/>
    <geom name="east_top" type="box" pos="{ec['x']} {ec['y']} {COUNTER_Z - 0.01:.4f}"
          size="{ec['hx']} {ec['hy']} 0.01" material="mat_counter_top" friction="1.1 0.005 0.001"/>
    <geom name="east_kick" type="box" pos="{ec['x'] - ec['hx'] + 0.025:.4f} {ec['y']} 0.035" size="0.012 {ec['hy'] - 0.02:.4f} 0.035" rgba="0.14 0.13 0.13 1" contype="0" conaffinity="0" group="2"/>
    {"".join(cab_details)}
    {"".join(tray_geoms)}

    <!-- Physical spring-loaded brass service bell -->
    <body name="service_bell_base" pos="{bell_x:.4f} {bell_y:.4f} {COUNTER_Z:.4f}">
      <geom name="bell_ring" type="cylinder" pos="0 0 0.006" size="0.064 0.006" rgba="0.22 0.22 0.24 1"/>
      <body name="service_bell_plunger" pos="0 0 0.012">
        <joint name="bell_slide" type="slide" axis="0 0 1" range="-0.024 0.0" stiffness="200" damping="8"/>
        <geom name="bell_dome" type="cylinder" pos="0 0 0.016" size="0.052 0.016" mass="0.12"
              material="mat_brass" friction="0.8 0.005 0.001"/>
        <geom name="bell_knob" type="cylinder" pos="0 0 0.036" size="0.016 0.006" mass="0.02"
              rgba="0.92 0.92 0.94 1"/>
      </body>
    </body>

    {"".join(item_bodies)}
    """

    contact_xml = '<exclude body1="service_bell_base" body2="service_bell_plunger"/>'
    return assets_xml, worldbody_xml, contact_xml


def build_model(layout: dict, timestep: float = STEP_S) -> mujoco.MjModel:
    """Builds the MuJoCo model combining Stretch 3 MJCF and the textured diner kitchen."""
    if not ROBOT_XML.is_file():
        raise FileNotFoundError(f"Missing Stretch 3 model at {ROBOT_XML}. Run: python env/get_robot.py")

    root = ET.parse(ROBOT_XML).getroot()
    root.find("compiler").set("assetdir", str(ROBOT_DIR / "assets"))
    opt = root.find("option")
    opt.set("timestep", str(timestep))
    opt.set("gravity", "0 0 -9.81")

    vis = root.find("visual")
    if vis is None:
        vis = ET.SubElement(root, "visual")
    glob = vis.find("global")
    if glob is None:
        glob = ET.SubElement(vis, "global")
    glob.set("offwidth", "1280")
    glob.set("offheight", "1280")
    hl = vis.find("headlight")
    if hl is None:
        hl = ET.SubElement(vis, "headlight")
    hl.set("ambient", "0.10 0.10 0.10")
    hl.set("diffuse", "0.16 0.16 0.15")
    hl.set("specular", "0.04 0.04 0.04")
    qual = vis.find("quality")
    if qual is None:
        qual = ET.SubElement(vis, "quality")
    qual.set("shadowsize", "4096")

    # Replace Stretch 3 freejoint with planar (base_x, base_y, base_yaw) joints bounded by position actuators.
    world = root.find("worldbody")
    base = world.find("body[@name='base_link']")
    fj = base.find("freejoint")
    if fj is not None:
        base.remove(fj)
    base.insert(0, ET.Element("joint", name="base_yaw", type="hinge", axis="0 0 1", limited="false", damping="20"))
    base.insert(0, ET.Element("joint", name="base_y", type="slide", axis="0 1 0", range="-1.10 1.05", damping="40"))
    base.insert(0, ET.Element("joint", name="base_x", type="slide", axis="1 0 0", range="-1.25 1.25", damping="40"))
    for g in list(base.findall("geom")):
        if g.get("class") == "caster":
            base.remove(g)

    # Keep published Stretch 3 force limits (-70/70 N lift, -56/56 N arm) with exact unit-gain tracking.
    for cls, kp, kv, fr in (("lift", "1500", "150", "-70 70"), ("telescope", "600", "80", "-56 56")):
        d_el = root.find(f".//default[@class='{cls}']/general")
        if d_el is not None:
            d_el.set("gainprm", kp)
            d_el.set("biasprm", f"0 -{kp} -{kv}")
            d_el.set("forcerange", fr)

    act = root.find("actuator")
    for wname in ("left_wheel_vel", "right_wheel_vel"):
        el = act.find(f"velocity[@name='{wname}']")
        if el is not None:
            act.remove(el)
    act.insert(0, ET.Element("position", name="act_yaw", joint="base_yaw", kp="220", kv="40", forcerange="-45 45"))
    act.insert(0, ET.Element("position", name="act_y", joint="base_y", kp="550", kv="95", forcerange="-130 130"))
    act.insert(0, ET.Element("position", name="act_x", joint="base_x", kp="550", kv="95", forcerange="-130 130"))

    assets_xml, worldbody_xml, contact_xml = _scene_fragment(layout)
    asset_el = root.find("asset")
    for child in ET.fromstring(f"<wrap>{assets_xml}</wrap>"):
        asset_el.append(child)
    for child in ET.fromstring(f"<wrap>{worldbody_xml}</wrap>"):
        world.append(child)
    contact_el = root.find("contact")
    for child in ET.fromstring(f"<wrap>{contact_xml}</wrap>"):
        contact_el.append(child)

    tex_dir = Path(__file__).resolve().parent / "textures"
    tex_assets = {p.name: p.read_bytes() for p in sorted(tex_dir.glob("*.png"))}
    return mujoco.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"), assets=tex_assets)


class BurgeriaWorld:
    def __init__(self, seed: int, rules_off: Iterable[str] = (), timestep: float = STEP_S, recorder=None):
        self.seed = seed
        self.layout = make_layout(seed)
        self.game = Game(off=rules_off, ticket_toppings=self.layout["ticket_toppings"])
        self.timestep = timestep
        self.substeps = max(1, round(CTRL_DT / timestep))
        self.dt = self.timestep * self.substeps
        self.model = build_model(self.layout, timestep=timestep)
        self.data = mujoco.MjData(self.model)
        self.recorder = recorder
        self.active_action = "idle"
        self.ctrl_cmd = np.zeros(7, dtype=float)  # [base_x, base_y, base_yaw, lift, arm, wrist_roll, gripper]
        self._init_ids()
        self._init_cmd_from_qpos()
        mujoco.mj_forward(self.model, self.data)

        self.cook_trackers = {
            f"patty_{i}": PattyCookTracker(
                cook_min_s=self.game.number["cook_min_s"],
                burn_s=self.game.number["burn_s"],
            )
            for i in range(1, 4)
        }
        self.bell_held = Held(start_s=0.06, end_s=0.08)
        self._last_record_t = -1.0
        self._renderer = None

    def _init_ids(self) -> None:
        self.j_ids = {
            name: mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, name)
            for name in (
                "base_x", "base_y", "base_yaw",
                "joint_lift", "joint_arm_l0", "joint_arm_l1", "joint_arm_l2", "joint_arm_l3",
                "joint_wrist_yaw", "joint_wrist_pitch", "joint_wrist_roll",
                "joint_gripper_slide", "joint_gripper_finger_left_open", "joint_gripper_finger_right_open",
                "joint_head_pan", "joint_head_tilt", "bell_slide",
            )
        }
        self.q_adr = {k: int(self.model.jnt_qposadr[v]) for k, v in self.j_ids.items()}
        self.act_ids = {
            mujoco.mj_id2name(self.model, mujoco.mjtObj.mjOBJ_ACTUATOR, i): i
            for i in range(self.model.nu)
        }
        self.item_names = list(self.layout["items"].keys())
        self.item_bodies = {
            name: mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, name) for name in self.item_names
        }
        self.gc_body = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, "link_grasp_center")

    def _init_cmd_from_qpos(self) -> None:
        rx, ry, ryaw = self.layout["robot"]
        lift0 = CARRY_Z - WRIST_BASE_Z
        self.data.qpos[self.q_adr["base_x"]] = rx
        self.data.qpos[self.q_adr["base_y"]] = ry
        self.data.qpos[self.q_adr["base_yaw"]] = ryaw
        self.data.qpos[self.q_adr["joint_lift"]] = lift0
        self.data.qpos[self.q_adr["joint_gripper_slide"]] = FINGER_OPEN
        self.data.qpos[self.q_adr["joint_gripper_finger_left_open"]] = FINGER_OPEN * 10.0
        self.data.qpos[self.q_adr["joint_gripper_finger_right_open"]] = FINGER_OPEN * 10.0
        self.data.qpos[self.q_adr["joint_head_pan"]] = HEAD_PAN_WORK
        self.data.qpos[self.q_adr["joint_head_tilt"]] = HEAD_TILT_WORK
        self.ctrl_cmd[:] = [rx, ry, ryaw, lift0, 0.0, 0.0, FINGER_OPEN]
        self._apply_ctrl()

    def _apply_ctrl(self) -> None:
        self.data.ctrl[self.act_ids["act_x"]] = self.ctrl_cmd[0]
        self.data.ctrl[self.act_ids["act_y"]] = self.ctrl_cmd[1]
        self.data.ctrl[self.act_ids["act_yaw"]] = self.ctrl_cmd[2]
        self.data.ctrl[self.act_ids["lift"]] = self.ctrl_cmd[3]
        self.data.ctrl[self.act_ids["arm"]] = self.ctrl_cmd[4]
        self.data.ctrl[self.act_ids["wrist_yaw"]] = 0.0
        self.data.ctrl[self.act_ids["wrist_pitch"]] = 0.0
        self.data.ctrl[self.act_ids["wrist_roll"]] = self.ctrl_cmd[5]
        self.data.ctrl[self.act_ids["gripper"]] = self.ctrl_cmd[6]
        self.data.ctrl[self.act_ids["head_pan"]] = HEAD_PAN_WORK
        self.data.ctrl[self.act_ids["head_tilt"]] = HEAD_TILT_WORK

    def joint(self, name: str) -> float:
        return float(self.data.qpos[self.q_adr[name]])

    def arm_ext(self) -> float:
        return sum(self.joint(f"joint_arm_l{i}") for i in range(4))

    def item_pos(self, name: str) -> Tuple[float, float, float]:
        p = self.data.xpos[self.item_bodies[name]]
        return float(p[0]), float(p[1]), float(p[2])

    def item_up_z(self, name: str) -> float:
        return float(self.data.xmat[self.item_bodies[name]][8])

    def start_state(self) -> dict:
        return {
            "robot": [round(self.joint("base_x"), 3), round(self.joint("base_y"), 3), round(self.joint("base_yaw"), 3)],
            "items": {n: [round(v, 3) for v in self.item_pos(n)] for n in sorted(self.item_names)},
            "burners": [[round(v, 3) for v in b] for b in self.layout["burners"]],
            "trays": {str(k): [round(v, 3) for v in p] for k, p in self.layout["trays"].items()},
            "tickets": {str(k): v for k, v in self.layout["ticket_toppings"].items()},
        }

    def step_ctrl(self, target_x, target_y, target_yaw, target_z, target_reach, target_roll, target_finger):
        """Advances one control step (10 ms) with smooth slewing."""
        tx = _slew(self.ctrl_cmd[0], target_x, MAX_VX, self.dt)
        ty = _slew(self.ctrl_cmd[1], target_y, MAX_VX, self.dt)
        dyaw = _wrap_angle(target_yaw - self.ctrl_cmd[2])
        tyaw = self.ctrl_cmd[2] + max(-MAX_YAW * self.dt, min(MAX_YAW * self.dt, dyaw))
        t_lift = max(LIFT_MIN, min(LIFT_MAX, target_z - WRIST_BASE_Z))
        lift = _slew(self.ctrl_cmd[3], t_lift, MAX_LIFT, self.dt)
        t_reach = max(REACH_MIN, min(REACH_MAX, target_reach))
        reach = _slew(self.ctrl_cmd[4], t_reach, MAX_REACH, self.dt)
        roll = _slew(self.ctrl_cmd[5], target_roll, MAX_ROLL, self.dt)
        finger = _slew(self.ctrl_cmd[6], max(-0.02, min(0.04, target_finger)), MAX_FINGER, self.dt)

        self.ctrl_cmd[:] = [tx, ty, tyaw, lift, reach, roll, finger]
        self._apply_ctrl()
        for _ in range(self.substeps):
            mujoco.mj_step(self.model, self.data)
        self.game.tick(self.dt)
        self._run_detectors()
        if self.recorder is not None and (self.game.seconds - self._last_record_t >= 0.049 or self.game.over):
            self._last_record_t = self.game.seconds
            self.recorder(self)

    def _run_detectors(self) -> None:
        if self.game.over:
            return
        for name, tracker in self.cook_trackers.items():
            px, py, pz = self.item_pos(name)
            on_grill = inside_xy((px, py), (0.0, 1.02), (0.56, 0.11)) and pz <= GRILL_Z + 0.020
            ev = tracker.step(self.dt, on_grill, self.item_up_z(name))
            if ev:
                self.game.happen(ev, patty=name, **tracker.snapshot())

        bell_pressed = self.bell_held.step(self.dt, self.joint("bell_slide") <= -self.game.number["bell_press_m"])
        if bell_pressed == "began":
            poses = {n: self.item_pos(n) for n in self.item_names}
            ticket = self._pick_ticket_for_bell(poses)
            if ticket is not None:
                tray_xy = tuple(self.layout["trays"][ticket])
                expected = self.layout["ticket_toppings"][ticket]
                stack_ok, patty_name, top_name = check_tray_stack(tray_xy, poses, expected)
                snap = self.cook_trackers[patty_name].snapshot() if patty_name in self.cook_trackers else {
                    "side_a_s": 0.0, "side_b_s": 0.0, "cooked": False, "burned": False,
                }
                self.game.happen(
                    "bell_pressed",
                    ticket=ticket,
                    stack_ok=stack_ok,
                    patty=patty_name,
                    topping=top_name,
                    **snap,
                )

    def _pick_ticket_for_bell(self, poses: Dict[str, Tuple[float, float, float]]) -> Optional[int]:
        open_tickets = [
            t for t in (1, 2, 3)
            if t not in self.game.served_tickets and t not in self.game.rejected_tickets
        ]
        if not open_tickets:
            return None
        for t in open_tickets:
            tx, ty = self.layout["trays"][t]
            count = sum(1 for p in poses.values() if math.hypot(p[0] - tx, p[1] - ty) <= 0.085)
            if count >= 4:
                return t
        return open_tickets[0]

    # ---------- Shared physical skills (Hello Robot Stretch 3, arm along -Y_local) ----------

    def _stand_for(self, tx: float, ty: float, side: str) -> Tuple[float, float, float, float]:
        if side == "west":
            sx, sy, yaw = -0.78, ty + GC_LOCAL_X, -math.pi * 0.5
            reach = (sx - tx) - GC_BASE_Y
        elif side == "east":
            sx, sy, yaw = 0.78, ty - GC_LOCAL_X, math.pi * 0.5
            reach = (tx - sx) - GC_BASE_Y
        elif side == "north":
            sx, sy, yaw = tx + GC_LOCAL_X, 0.38, math.pi
            reach = (ty - sy) - GC_BASE_Y
        else:
            raise ValueError(side)
        return sx, sy, yaw, max(REACH_MIN, min(REACH_MAX, reach))

    def _move_until(
        self,
        tx: float,
        ty: float,
        yaw: float,
        z: float,
        reach: float,
        roll: float,
        finger: float,
        tol_xy: float = 0.008,
        tol_yaw: float = 0.020,
        tol_z: float = 0.012,
        tol_reach: float = 0.014,
        tol_roll: float = 0.08,
        tol_finger: float = 0.008,
        hold_steps: int = 3,
        max_steps: int = 900,
    ) -> Generator[None, None, None]:
        done = 0
        for _ in range(max_steps):
            if self.game.over:
                return
            self.step_ctrl(tx, ty, yaw, z, reach, roll, finger)
            yield
            ok = (
                abs(self.joint("base_x") - tx) <= tol_xy
                and abs(self.joint("base_y") - ty) <= tol_xy
                and abs(_wrap_angle(self.joint("base_yaw") - yaw)) <= tol_yaw
                and abs(self.joint("joint_lift") + WRIST_BASE_Z - z) <= tol_z
                and abs(self.arm_ext() - reach) <= tol_reach
                and abs(self.joint("joint_wrist_roll") - roll) <= tol_roll
                and abs(self.joint("joint_gripper_slide") - finger) <= tol_finger
            )
            done = done + 1 if ok else 0
            if done >= hold_steps:
                return

    def wait_s(self, seconds: float, label: str = "wait") -> Generator[None, None, None]:
        self.active_action = label
        steps = max(1, round(seconds / self.dt))
        cur = self.ctrl_cmd.copy()
        for _ in range(steps):
            if self.game.over:
                return
            self.step_ctrl(cur[0], cur[1], cur[2], cur[3] + WRIST_BASE_Z, cur[4], cur[5], cur[6])
            yield

    def drive_to(self, x: float, y: float, yaw: float) -> Generator[None, None, None]:
        self.active_action = "drive"
        finger = self.ctrl_cmd[6]
        roll = self.ctrl_cmd[5]
        cx, cy = self.joint("base_x"), self.joint("base_y")
        if self.arm_ext() >= 0.025 or abs(self.joint("joint_lift") + WRIST_BASE_Z - CARRY_Z) >= 0.025:
            yield from self._move_until(
                self.ctrl_cmd[0], self.ctrl_cmd[1], self.ctrl_cmd[2],
                CARRY_Z, 0.0, roll, finger, tol_xy=0.05, tol_yaw=0.06, tol_z=0.025, tol_reach=0.025, tol_finger=0.04, hold_steps=2,
            )
            cx, cy = self.joint("base_x"), self.joint("base_y")
        if abs(x - cx) > 0.25:
            if cy > 0.42:
                yield from self._move_until(
                    cx, 0.30, self.ctrl_cmd[2], CARRY_Z, 0.0, roll, finger,
                    tol_xy=0.06, tol_yaw=0.06, tol_z=0.025, tol_reach=0.025, tol_finger=0.04, hold_steps=1,
                )
            if y > 0.42:
                yield from self._move_until(
                    x, 0.30, yaw, CARRY_Z, 0.0, roll, finger,
                    tol_xy=0.06, tol_yaw=0.06, tol_z=0.025, tol_reach=0.025, tol_finger=0.04, hold_steps=1,
                )
        yield from self._move_until(
            x, y, yaw, CARRY_Z, 0.0, roll, finger, tol_xy=0.015, tol_yaw=0.04, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=3,
        )

    def pick_item(self, name: str, side: str) -> Generator[None, None, None]:
        self.active_action = f"grasp:{name}"
        ix, iy, iz = self.item_pos(name)
        sx, sy, yaw, reach = self._stand_for(ix, iy, side)
        surf_z = GRILL_Z if side == "north" else COUNTER_Z
        grasp_z = max(iz + 0.008, surf_z + 0.022)
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, grasp_z + 0.075, reach, 0.0, FINGER_OPEN, tol_xy=0.008, tol_yaw=0.020, tol_z=0.012, tol_reach=0.014, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, grasp_z, reach, 0.0, FINGER_OPEN, tol_xy=0.008, tol_yaw=0.020, tol_z=0.012, tol_reach=0.014, hold_steps=3)
        self.active_action = f"close:{name}"
        for _ in range(32):
            if self.game.over:
                return
            self.step_ctrl(sx, sy, yaw, grasp_z, reach, 0.0, FINGER_CLOSE)
            yield
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, 0.0, FINGER_CLOSE, tol_xy=0.02, tol_yaw=0.04, tol_finger=0.04, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, 0.0, FINGER_CLOSE, tol_xy=0.02, tol_yaw=0.04, tol_finger=0.04, hold_steps=2)

    def place_at(self, tx: float, ty: float, tz: float, side: str) -> Generator[None, None, None]:
        self.active_action = "place"
        sx, sy, yaw, reach = self._stand_for(tx, ty, side)
        roll = self.ctrl_cmd[5]
        surf_z = GRILL_Z if side == "north" else TRAY_Z
        drop_z = max(tz + 0.010, surf_z + 0.022)
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, max(CARRY_Z, drop_z + 0.085), reach, roll, FINGER_CLOSE, tol_xy=0.008, tol_yaw=0.020, tol_finger=0.04, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, drop_z, reach, roll, FINGER_CLOSE, tol_xy=0.008, tol_yaw=0.020, tol_z=0.012, tol_reach=0.014, tol_finger=0.04, hold_steps=3)
        for _ in range(22):
            if self.game.over:
                return
            self.step_ctrl(sx, sy, yaw, drop_z, reach, roll, FINGER_OPEN)
            yield
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, roll, FINGER_OPEN, tol_xy=0.02, tol_yaw=0.04, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, 0.0, FINGER_OPEN, tol_xy=0.02, tol_yaw=0.04, hold_steps=2)

    def flip_patty(self, name: str) -> Generator[None, None, None]:
        self.active_action = f"flip:{name}"
        ix, iy, iz = self.item_pos(name)
        sx, sy, yaw, reach = self._stand_for(ix, iy, "north")
        grasp_z = GRILL_Z + 0.022
        drop_z = GRILL_Z + 0.024
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, grasp_z + 0.075, reach, 0.0, FINGER_OPEN, tol_xy=0.008, tol_yaw=0.020, tol_z=0.012, tol_reach=0.014, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, grasp_z, reach, 0.0, FINGER_OPEN, tol_xy=0.008, tol_yaw=0.020, tol_z=0.012, tol_reach=0.014, hold_steps=3)
        for _ in range(32):
            if self.game.over:
                return
            self.step_ctrl(sx, sy, yaw, grasp_z, reach, 0.0, FINGER_CLOSE)
            yield
        flip_z = GRILL_Z + 0.105
        yield from self._move_until(sx, sy, yaw, flip_z, reach, 0.0, FINGER_CLOSE, tol_xy=0.02, tol_yaw=0.04, tol_finger=0.04, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, flip_z, reach, 3.12, FINGER_CLOSE, tol_xy=0.02, tol_yaw=0.04, tol_roll=0.08, tol_finger=0.04, hold_steps=3)
        yield from self._move_until(sx, sy, yaw, drop_z, reach, 3.12, FINGER_CLOSE, tol_xy=0.012, tol_yaw=0.03, tol_z=0.012, tol_reach=0.014, tol_finger=0.04, hold_steps=3)
        for _ in range(22):
            if self.game.over:
                return
            self.step_ctrl(sx, sy, yaw, drop_z, reach, 3.12, FINGER_OPEN)
            yield
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, 3.12, FINGER_OPEN, tol_xy=0.02, tol_yaw=0.04, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, 0.0, FINGER_OPEN, tol_xy=0.02, tol_yaw=0.04, hold_steps=2)

    def press_bell(self) -> Generator[None, None, None]:
        self.active_action = "press_bell"
        bx, by = self.layout["bell"]
        sx, sy, yaw, reach = self._stand_for(bx, by, "east")
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, COUNTER_Z + 0.095, reach, 0.0, FINGER_PLUNGER, tol_xy=0.008, tol_yaw=0.020, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, COUNTER_Z + 0.036, reach, 0.0, FINGER_PLUNGER, tol_xy=0.008, tol_yaw=0.020, tol_z=0.012, hold_steps=10, max_steps=320)
        yield from self.wait_s(0.15, label="press_bell")
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, 0.0, FINGER_OPEN, tol_xy=0.02, tol_yaw=0.04, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, 0.0, FINGER_OPEN, tol_xy=0.02, tol_yaw=0.04, hold_steps=2)

    # ---------- Rendering ----------

    def render(self, camera: str = "overview_cam", width: int = 1280, height: int = 720) -> np.ndarray:
        if camera == "d435i_camera_rgb":
            # RealSense D435i on Stretch 3 is portrait-mounted; render swapped then rotate 90° CCW upright.
            if self._renderer is None or self._renderer.height != width or self._renderer.width != height:
                if self._renderer is not None:
                    self._renderer.close()
                self._renderer = mujoco.Renderer(self.model, width, height)
            self._renderer.update_scene(self.data, camera=camera)
            return np.rot90(self._renderer.render().copy(), k=1)
        if self._renderer is None or self._renderer.height != height or self._renderer.width != width:
            if self._renderer is not None:
                self._renderer.close()
            self._renderer = mujoco.Renderer(self.model, height, width)
        self._renderer.update_scene(self.data, camera=camera)
        return self._renderer.render().copy()

    def close(self) -> None:
        if self._renderer is not None:
            self._renderer.close()
            self._renderer = None

    def snapshot_20hz(self) -> dict:
        return {
            "t": round(self.game.seconds, 3),
            "action": self.active_action,
            "q": [round(self.joint(k), 4) for k in ("base_x", "base_y", "base_yaw", "joint_lift")] + [round(self.arm_ext(), 4)] + [round(self.joint(k), 4) for k in ("joint_wrist_roll", "joint_gripper_slide", "bell_slide")],
            "ctrl": [round(float(v), 4) for v in self.ctrl_cmd],
            "items": {n: [round(float(v), 4) for v in self.item_pos(n)] for n in self.item_names},
            "cook": {k: tr.snapshot() for k, tr in self.cook_trackers.items()},
            "served": sorted(self.game.served_tickets),
            "score": self.game.score,
            "benchmark_score": self.game.benchmark_score,
            "contacts": int(self.data.ncon),
        }
