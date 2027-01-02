"""MuJoCo environment for Papa's Burgeria grill tickets (Franka Emika Panda + Wonik Allegro Hand (16-DoF dexterous))."""

import math
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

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
    PREP_NAMES,
    TRAY_THICK,
    TRAY_Z,
    WEST_COUNTER,
    item_kind,
    make_layout,
)
from env.rules import Game
from env.panda_allegro_rig import ALLEGRO_FIST, ALLEGRO_GRASP, ALLEGRO_OPEN, ALLEGRO_PINCH_TIGHT, ALLEGRO_RELEASE, PANDA_DOWN_SEED, PandaAllegroRig, desired_ee_mat, load_panda_allegro_xml_root

STEP_S = 0.002
SUBSTEPS = 5
CTRL_DT = STEP_S * SUBSTEPS
CARRY_Z = 0.800

DOWNLOADS_DIR = Path(__file__).resolve().parents[1] / "downloads"
PANDA_XML = DOWNLOADS_DIR / "franka_emika_panda" / "panda_nohand.xml"
ALLEGRO_XML = DOWNLOADS_DIR / "wonik_allegro" / "right_hand.xml"
DOWN_SEED = PANDA_DOWN_SEED
GRIP_OPEN_ARR = ALLEGRO_OPEN.copy()
GRIP_RELEASE_ARR = ALLEGRO_RELEASE.copy()
GRIP_CLOSE_ARR = ALLEGRO_GRASP.copy()
GRIP_FLIP_ARR = ALLEGRO_PINCH_TIGHT.copy()
GRIP_PLUNGER_ARR = ALLEGRO_FIST.copy()
CARRY_R = 0.36
MAX_ARM_V = 2.4
MAX_BASE_V = 0.62
MAX_YAW_V = 1.3
GRASP_Z_OFF = 0.025
GRASP_MIN_GRILL_Z = 0.038
GRASP_MIN_COUNTER_Z = 0.038
DROP_Z_OFF = 0.050
# Measured ALLEGRO_PINCH_TIGHT closed-hand item center relative to open grasp_site in tool-down frame (X forward, Y right) at GRASP_Z_OFF=0.025.
PLACE_OFFSET_LOCAL = (0.016, 0.011)
BELL_PRESS_Z = 0.000
CLOSE_STEPS = 55
OPEN_STEPS = 36


def _wrap_angle(angle: float) -> float:
    return math.atan2(math.sin(angle), math.cos(angle))


def _rot_z(theta: float) -> np.ndarray:
    c, s = math.cos(theta), math.sin(theta)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]], dtype=float)


def _rot_y(theta: float) -> np.ndarray:
    c, s = math.cos(theta), math.sin(theta)
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]], dtype=float)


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
    """Builds the MuJoCo model combining Franka Emika Panda + Wonik Allegro Hand (16-DoF dexterous) MJCF and the exact same diner kitchen."""
    root, _ = load_panda_allegro_xml_root(PANDA_XML, ALLEGRO_XML, base_x_range=(-1.25, 1.25), base_y_range=(-1.10, 1.05), timestep=timestep)
    assets_xml, worldbody_xml, contact_xml = _scene_fragment(layout)
    asset_el = root.find("asset")
    for child in ET.fromstring(f"<wrap>{assets_xml}</wrap>"):
        asset_el.append(child)
    world = root.find("worldbody")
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
        self._renderer = None
        self._last_record_t = -1.0

        self.rig = PandaAllegroRig(self.model, self.data)
        self.item_names = sorted(self.layout["items"].keys())
        self.item_bodies = {n: mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, n) for n in self.item_names}
        self.bell_jid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, "bell_slide")
        self.bell_qpos = int(self.model.jnt_qposadr[self.bell_jid])
        self.cook_trackers = {
            f"patty_{i}": PattyCookTracker(
                cook_min_s=self.game.number["cook_min_s"],
                burn_s=self.game.number["burn_s"],
            )
            for i in range(1, 4)
        }
        self.bell_held = Held(start_s=0.06, end_s=0.12)

        rx, ry, ryaw = self.layout["robot"]
        ee_init = np.array([rx + CARRY_R * math.cos(ryaw), ry + CARRY_R * math.sin(ryaw), CARRY_Z], dtype=float)
        q0, _, _ = self.rig.solve_ik(rx, ry, ryaw, ee_init, desired_ee_mat(ryaw), seed_q=DOWN_SEED, iters=120)
        self.ctrl_cmd = self.rig.reset_pose(rx, ry, ryaw, arm_q=q0, hand_q=ALLEGRO_OPEN)
        for _ in range(25):
            self.step_idle(record=False, tick=False)

    def joint(self, name: str) -> float:
        jid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, name)
        return float(self.data.qpos[self.model.jnt_qposadr[jid]])

    def base_pose(self) -> Tuple[float, float, float]:
        p = self.rig.base_pose()
        return float(p[0]), float(p[1]), float(p[2])

    def item_pos(self, name: str) -> Tuple[float, float, float]:
        p = self.data.xpos[self.item_bodies[name]]
        return float(p[0]), float(p[1]), float(p[2])

    def item_up_z(self, name: str) -> float:
        return float(self.data.xmat[self.item_bodies[name]][8])

    def start_state(self) -> dict:
        bx, by, byaw = self.base_pose()
        return {
            "robot": [round(bx, 3), round(by, 3), round(byaw, 3)],
            "items": {n: [round(v, 3) for v in self.item_pos(n)] for n in sorted(self.item_names)},
            "burners": [[round(v, 3) for v in b] for b in self.layout["burners"]],
            "trays": {str(k): [round(v, 3) for v in p] for k, p in self.layout["trays"].items()},
            "tickets": {str(k): v for k, v in self.layout["ticket_toppings"].items()},
        }

    def _step_target(
        self,
        tgt: np.ndarray,
        record: bool = True,
        tick: bool = True,
        max_arm_v: float = MAX_ARM_V,
        max_base_v: float = MAX_BASE_V,
        max_yaw_v: float = MAX_YAW_V,
        max_hand_v: float = 9.0,
    ) -> None:
        self.ctrl_cmd = self.rig.apply_slewed_cmd(
            self.ctrl_cmd,
            tgt,
            self.dt,
            max_base_v=max_base_v,
            max_yaw_v=max_yaw_v,
            max_arm_v=max_arm_v,
            max_hand_v=max_hand_v,
        )
        for _ in range(self.substeps):
            mujoco.mj_step(self.model, self.data)
        if tick:
            self.game.tick(self.dt)
            self._run_detectors()
        if record and self.recorder is not None and (self.game.seconds - self._last_record_t >= 0.049 or self.game.over):
            self._last_record_t = self.game.seconds
            self.recorder(self)

    def step_idle(self, record: bool = True, tick: bool = True) -> None:
        self._step_target(self.ctrl_cmd, record=record, tick=tick)

    def _run_detectors(self) -> None:
        if self.game.over:
            return
        for name, tracker in self.cook_trackers.items():
            px, py, pz = self.item_pos(name)
            on_grill = inside_xy((px, py), (0.0, 1.02), (0.56, 0.11)) and pz <= GRILL_Z + 0.020
            ev = tracker.step(self.dt, on_grill, self.item_up_z(name))
            if ev:
                self.game.happen(ev, patty=name, **tracker.snapshot())

        bell_pressed = self.bell_held.step(self.dt, float(self.data.qpos[self.bell_qpos]) <= -self.game.number["bell_press_m"])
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

    def _stand_for(self, tx: float, ty: float, side: str) -> Tuple[float, float, float]:
        if side == "west":
            return tx + 0.50, ty, math.pi
        if side == "east":
            return tx - 0.50, ty, 0.0
        if side == "north":
            return tx, ty - 0.50, math.pi * 0.5
        raise ValueError(side)

    def _wait_cmd(
        self,
        tgt: np.ndarray,
        tol_base: float = 0.015,
        tol_yaw: float = 0.04,
        tol_arm: float = 0.04,
        hold: int = 3,
        max_steps: int = 420,
        max_arm_v: float = MAX_ARM_V,
    ):
        done = 0
        for _ in range(max_steps):
            if self.game.over:
                return
            self._step_target(tgt, max_arm_v=max_arm_v)
            yield
            bp = self.rig.base_pose()
            aq = self.rig.arm_q()
            ok = (
                abs(bp[0] - tgt[0]) <= tol_base
                and abs(bp[1] - tgt[1]) <= tol_base
                and abs(_wrap_angle(bp[2] - tgt[2])) <= tol_yaw
                and float(np.max(np.abs(aq - tgt[3:10]))) <= tol_arm
            )
            done = done + 1 if ok else 0
            if done >= hold:
                return

    def wait_s(self, seconds: float, label: str = "wait"):
        self.active_action = label
        steps = max(1, round(seconds / self.dt))
        tgt = self.ctrl_cmd.copy()
        for _ in range(steps):
            if self.game.over:
                return
            self._step_target(tgt)
            yield

    def _retract(self):
        bx, by, byaw = self.base_pose()
        g = self.ctrl_cmd[10:].copy()
        ee_home = np.array([bx + CARRY_R * math.cos(byaw), by + CARRY_R * math.sin(byaw), CARRY_Z], dtype=float)
        q, _, _ = self.rig.solve_ik(bx, by, byaw, ee_home, desired_ee_mat(byaw), seed_q=DOWN_SEED, iters=90)
        tgt = np.concatenate([[bx, by, byaw], q, g])
        yield from self._wait_cmd(tgt, tol_base=0.04, tol_yaw=0.08, tol_arm=0.08, hold=2, max_steps=180)

    def drive_to(self, x: float, y: float, yaw: float):
        self.active_action = "drive"
        bp = self.rig.base_pose()
        if math.hypot(bp[0] - x, bp[1] - y) > 0.06 or abs(_wrap_angle(bp[2] - yaw)) > 0.12:
            yield from self._retract()
            bp = self.rig.base_pose()
        g = self.ctrl_cmd[10:].copy()
        tyaw = bp[2] + _wrap_angle(yaw - bp[2])
        if abs(x - bp[0]) > 0.25:
            if bp[1] > 0.40:
                q_mid, _, _ = self.rig.solve_ik(bp[0], 0.28, bp[2], np.array([bp[0] + CARRY_R * math.cos(bp[2]), 0.28 + CARRY_R * math.sin(bp[2]), CARRY_Z]), desired_ee_mat(bp[2]), seed_q=DOWN_SEED, iters=70)
                yield from self._wait_cmd(np.concatenate([[bp[0], 0.28, bp[2]], q_mid, g]), tol_base=0.06, tol_yaw=0.10, tol_arm=0.10, hold=1, max_steps=260)
            if y > 0.40:
                q_mid, _, _ = self.rig.solve_ik(x, 0.28, tyaw, np.array([x + CARRY_R * math.cos(tyaw), 0.28 + CARRY_R * math.sin(tyaw), CARRY_Z]), desired_ee_mat(tyaw), seed_q=DOWN_SEED, iters=70)
                yield from self._wait_cmd(np.concatenate([[x, 0.28, tyaw], q_mid, g]), tol_base=0.06, tol_yaw=0.10, tol_arm=0.10, hold=1, max_steps=520)
        ee_goal = np.array([x + CARRY_R * math.cos(tyaw), y + CARRY_R * math.sin(tyaw), CARRY_Z], dtype=float)
        q_tgt, _, _ = self.rig.solve_ik(x, y, tyaw, ee_goal, desired_ee_mat(tyaw), seed_q=DOWN_SEED, iters=90)
        yield from self._wait_cmd(np.concatenate([[x, y, tyaw], q_tgt, g]), tol_base=0.006, tol_yaw=0.015, tol_arm=0.04, hold=3, max_steps=600)

    def _move_ee_mat(self, tx: float, ty: float, tz: float, mat: np.ndarray, grip: np.ndarray, hold: int = 3, max_steps: int = 160, max_arm_v: float = 1.6, use_down_seed: bool = False, stand_xy: Optional[Tuple[float, float]] = None):
        goal = np.array([tx, ty, tz], dtype=float)
        bx, by = stand_xy if stand_xy is not None else self.base_pose()[:2]
        byaw = float(self.ctrl_cmd[2])
        sq = DOWN_SEED if use_down_seed else self.ctrl_cmd[3:10]
        q_tgt, _, _ = self.rig.solve_ik(bx, by, byaw, goal, mat, seed_q=sq, iters=120)
        tgt = np.concatenate([[bx, by, byaw], q_tgt, grip])
        yield from self._wait_cmd(tgt, tol_base=0.008, tol_yaw=0.015, tol_arm=0.025, hold=hold, max_steps=max_steps, max_arm_v=max_arm_v)

    def _move_ee(self, sx: float, sy: float, yaw: float, tx: float, ty: float, tz: float, grip: np.ndarray, roll: float = 0.0, pitch: float = 0.0, hold: int = 3, max_steps: int = 160, max_arm_v: float = 1.6, use_down_seed: bool = False):
        yield from self._move_ee_mat(tx, ty, tz, desired_ee_mat(yaw, pitch=pitch, roll=roll), grip, hold=hold, max_steps=max_steps, max_arm_v=max_arm_v, use_down_seed=use_down_seed, stand_xy=(sx, sy))

    def _set_grip(self, grip: np.ndarray, steps: int, max_hand_v: float = 9.0):
        tgt = self.ctrl_cmd.copy()
        tgt[10:] = grip
        for _ in range(steps):
            if self.game.over:
                return
            self._step_target(tgt, max_hand_v=max_hand_v)
            yield

    def pick_item(self, name: str, side: str):
        self.active_action = f"grasp:{name}"
        ix, iy, iz = self.item_pos(name)
        xmat = self.data.xmat[self.item_bodies[name]]
        pyaw_deg = math.degrees(math.atan2(float(xmat[3]), float(xmat[0])))
        dy_deg = ((pyaw_deg + 45.0) % 90.0) - 45.0
        sx, sy, yaw = self._stand_for(ix, iy, side)
        eyaw = yaw + math.radians(dy_deg)
        surf_z = GRILL_Z if side == "north" else COUNTER_Z
        min_z = GRASP_MIN_GRILL_Z if side == "north" else GRASP_MIN_COUNTER_Z
        grasp_z = max(iz + GRASP_Z_OFF, surf_z + min_z)
        grip = GRIP_FLIP_ARR
        yield from self.drive_to(sx, sy, yaw)
        self.active_action = f"grasp:{name}"
        yield from self._move_ee(sx, sy, eyaw, ix, iy, grasp_z + 0.09, GRIP_OPEN_ARR, hold=3, max_steps=130)
        yield from self._move_ee(sx, sy, eyaw, ix, iy, grasp_z, GRIP_OPEN_ARR, hold=4, max_steps=130, max_arm_v=1.5)
        self.active_action = f"close:{name}"
        yield from self._set_grip(grip, CLOSE_STEPS)
        yield from self._move_ee(sx, sy, eyaw, ix, iy, CARRY_Z, grip, hold=2, max_steps=130)
        yield from self._retract()

    def place_at(self, tx: float, ty: float, tz: float, side: str):
        self.active_action = "place"
        sx, sy, yaw = self._stand_for(tx, ty, side)
        # Compensate measured closed-hand pocket shift relative to open grasp_site in tool frame.
        c, s = math.cos(yaw), math.sin(yaw)
        ox, oy = PLACE_OFFSET_LOCAL
        ex = tx - (c * ox - s * oy)
        ey = ty - (s * ox + c * oy)
        surf_z = GRILL_Z if side == "north" else TRAY_Z
        min_z = GRASP_MIN_GRILL_Z if side == "north" else GRASP_MIN_COUNTER_Z
        drop_z = max(tz + DROP_Z_OFF, surf_z + min_z + 0.008)
        yield from self.drive_to(sx, sy, yaw)
        self.active_action = "place"
        yield from self._move_ee(sx, sy, yaw, ex, ey, max(CARRY_Z, drop_z + 0.09), GRIP_FLIP_ARR, hold=2, max_steps=160, max_arm_v=1.0)
        yield from self._move_ee(sx, sy, yaw, ex, ey, drop_z, GRIP_FLIP_ARR, hold=3, max_steps=160, max_arm_v=1.0)
        yield from self._set_grip(GRIP_OPEN_ARR, OPEN_STEPS, max_hand_v=6.0)
        yield from self._move_ee(sx, sy, yaw, ex, ey, CARRY_Z, GRIP_OPEN_ARR, hold=2, max_steps=110)
        yield from self._retract()

    def flip_patty(self, name: str):
        self.active_action = f"flip:{name}"
        ix, iy, _ = self.item_pos(name)
        xmat = self.data.xmat[self.item_bodies[name]]
        pyaw_deg = math.degrees(math.atan2(float(xmat[3]), float(xmat[0])))
        dy_deg = ((pyaw_deg + 45.0) % 90.0) - 45.0
        sx, sy, yaw = ix, 0.54, math.pi * 0.5
        eyaw = yaw + math.radians(dy_deg)
        # Keep release at fz=GRILL_Z+0.185 so link6 stays clear above neighboring burner patties during roll.
        fz = GRILL_Z + 0.185
        yield from self.drive_to(sx, sy, yaw)
        self.active_action = f"flip:{name}"
        yield from self._move_ee(sx, sy, eyaw, ix, iy, GRILL_Z + 0.036 + 0.09, GRIP_OPEN_ARR, hold=3, max_steps=140)
        yield from self._move_ee(sx, sy, eyaw, ix, iy, GRILL_Z + 0.036, GRIP_OPEN_ARR, hold=4, max_steps=140, max_arm_v=1.4)
        yield from self._set_grip(GRIP_FLIP_ARR, 55)
        yield from self._move_ee(sx, sy, eyaw, ix, iy, fz, GRIP_FLIP_ARR, hold=2, max_steps=120, max_arm_v=1.8)
        for deg in (-30.0, -60.0, -90.0, -110.0):
            yield from self._move_ee(sx, sy, eyaw, ix, 1.01, fz, GRIP_FLIP_ARR, roll=math.radians(deg), hold=1, max_steps=100, max_arm_v=1.6)
        yield from self._move_ee(sx, sy, eyaw, ix, 1.01, GRILL_Z + 0.145, GRIP_FLIP_ARR, roll=math.radians(-110.0), hold=2, max_steps=120, max_arm_v=1.4)
        yield from self._set_grip(GRIP_RELEASE_ARR, 36, max_hand_v=9.0)
        yield from self._move_ee(sx, sy, eyaw, ix, 0.94, GRILL_Z + 0.30, GRIP_RELEASE_ARR, roll=math.radians(-110.0), hold=2, max_steps=120, max_arm_v=2.0)
        yield from self.wait_s(0.20, label="flip_settle")
        yield from self._move_ee(sx, sy, eyaw, ix, 0.94, GRILL_Z + 0.30, GRIP_OPEN_ARR, roll=math.radians(-60.0), hold=1, max_steps=120, max_arm_v=2.0, use_down_seed=False)
        yield from self._move_ee(sx, sy, yaw, ix, 0.94, GRILL_Z + 0.30, GRIP_OPEN_ARR, roll=0.0, hold=2, max_steps=140, max_arm_v=2.0, use_down_seed=False)
        # Open-loop finishing sweep 30 mm above flat patties to tip any edge-balanced rigid box flat onto its flipped face.
        dx, dy = -math.sin(eyaw), math.cos(eyaw)
        yield from self._move_ee(sx, sy, yaw, ix - 0.08 * dx, 1.01 - 0.08 * dy, GRILL_Z + 0.068, GRIP_PLUNGER_ARR, hold=1, max_steps=100, max_arm_v=2.0)
        yield from self._move_ee(sx, sy, yaw, ix + 0.08 * dx, 1.01 + 0.08 * dy, GRILL_Z + 0.068, GRIP_PLUNGER_ARR, hold=1, max_steps=100, max_arm_v=2.0)
        yield from self._move_ee(sx, sy, yaw, ix + 0.08 * dx, 0.94, GRILL_Z + 0.24, GRIP_OPEN_ARR, hold=1, max_steps=100, max_arm_v=2.0)
        yield from self.wait_s(0.15, label="flip_settle")
        yield from self._retract()

    def press_bell(self):
        self.active_action = "press_bell"
        bx, by = self.layout["bell"]
        sx, sy, yaw = self._stand_for(bx, by, "east")
        yield from self.drive_to(sx, sy, yaw)
        self.active_action = "press_bell"
        yield from self._move_ee(sx, sy, yaw, bx, by, COUNTER_Z + 0.12, GRIP_PLUNGER_ARR, hold=2, max_steps=110)
        yield from self._move_ee(sx, sy, yaw, bx, by, COUNTER_Z + BELL_PRESS_Z, GRIP_PLUNGER_ARR, hold=10, max_steps=130, max_arm_v=1.5)
        yield from self.wait_s(0.15, label="press_bell")
        yield from self._move_ee(sx, sy, yaw, bx, by, CARRY_Z, GRIP_OPEN_ARR, hold=2, max_steps=110)
        yield from self._retract()

    def render(self, camera: str = "overview_cam", width: int = 1280, height: int = 720) -> np.ndarray:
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
        bx, by, byaw = self.base_pose()
        return {
            "t": round(self.game.seconds, 3),
            "action": self.active_action,
            "q": [round(bx, 4), round(by, 4), round(byaw, 4)] + [round(float(v), 4) for v in self.rig.arm_q()] + [round(float(self.data.qpos[self.bell_qpos]), 4)],
            "ctrl": [round(float(v), 4) for v in self.ctrl_cmd],
            "items": {n: [round(float(v), 4) for v in self.item_pos(n)] for n in self.item_names},
            "cook": {k: tr.snapshot() for k, tr in self.cook_trackers.items()},
            "served": sorted(self.game.served_tickets),
            "score": self.game.score,
            "benchmark_score": self.game.benchmark_score,
            "contacts": int(self.data.ncon),
        }
