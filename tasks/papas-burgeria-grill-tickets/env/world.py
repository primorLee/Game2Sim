"""MuJoCo kitchen world, robot controller, detectors wiring, and offscreen cameras."""

import math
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

GRIP_BASE_OFFSET_X = 0.255  # pad center x offset from robot base origin when reach_x = 0
WRIST_BASE_Z = 0.340  # wrist center z when lift_z = 0
LIFT_MIN, LIFT_MAX = -0.04, 0.30
REACH_MIN, REACH_MAX = 0.0, 0.38
FINGER_OPEN = 0.048  # 9.6 cm inner gap; clears 7.0 cm buns comfortably
FINGER_CLOSE = 0.012  # squeezes 6.6-7.0 cm items firmly via position actuator
FINGER_PLUNGER = 0.0  # closed pads for pressing the service bell
CARRY_Z = 0.530
PRE_Z = 0.500

MAX_VX = 1.60
MAX_YAW = 5.0
MAX_LIFT = 0.65
MAX_REACH = 0.80
MAX_ROLL = 4.2
MAX_FINGER = 0.28


def _wrap_angle(angle: float) -> float:
    return math.atan2(math.sin(angle), math.cos(angle))


def _slew(cur: float, target: float, max_rate: float, dt: float) -> float:
    step = max_rate * dt
    if target > cur + step:
        return cur + step
    if target < cur - step:
        return cur - step
    return target


def build_xml(layout: dict, timestep: float = STEP_S) -> str:
    """Builds the procedural MJCF scene for a given layout dictionary."""
    rx, ry, ryaw = layout["robot"]
    bell_x, bell_y = layout["bell"]

    item_bodies: List[str] = []
    for name, (ix, iy, iz) in layout["items"].items():
        kind = item_kind(name)
        hx, hy, hz = ITEM_DIMS[kind]
        mass = ITEM_MASS[kind]
        if kind == "bbun":
            vis = (
                f'<geom name="{name}_vis" type="box" size="{hx} {hy} {hz}" '
                f'material="mat_bun_bottom" contype="0" conaffinity="0"/>'
                f'<geom name="{name}_crumb" type="cylinder" pos="0 0 {hz - 0.001:.4f}" '
                f'size="{hx * 0.96:.4f} 0.002" rgba="0.88 0.72 0.44 1" contype="0" conaffinity="0"/>'
            )
        elif kind == "tbun":
            vis = (
                f'<geom name="{name}_vis" type="box" size="{hx} {hy} {hz}" '
                f'material="mat_bun_top" contype="0" conaffinity="0"/>'
                f'<geom name="{name}_dome" type="ellipsoid" pos="0 0 {hz * 0.35:.4f}" '
                f'size="{hx * 0.96:.4f} {hy * 0.96:.4f} {hz * 0.95:.4f}" '
                f'material="mat_bun_top" contype="0" conaffinity="0"/>'
                f'<geom name="{name}_s1" type="sphere" pos="0.014 0.010 {hz * 1.15:.4f}" size="0.0025" rgba="0.96 0.90 0.72 1" contype="0" conaffinity="0"/>'
                f'<geom name="{name}_s2" type="sphere" pos="-0.012 0.012 {hz * 1.15:.4f}" size="0.0025" rgba="0.96 0.90 0.72 1" contype="0" conaffinity="0"/>'
                f'<geom name="{name}_s3" type="sphere" pos="0.002 -0.015 {hz * 1.15:.4f}" size="0.0025" rgba="0.96 0.90 0.72 1" contype="0" conaffinity="0"/>'
            )
        elif kind == "patty":
            # Distinct top (+Z, lighter) and bottom (-Z, darker grill-seared) bands so 180° flips are unmistakable.
            vis = (
                f'<geom name="{name}_top" type="box" pos="0 0 {hz * 0.5:.4f}" '
                f'size="{hx} {hy} {hz * 0.5:.4f}" rgba="0.72 0.30 0.28 1" contype="0" conaffinity="0"/>'
                f'<geom name="{name}_bot" type="box" pos="0 0 {-hz * 0.5:.4f}" '
                f'size="{hx} {hy} {hz * 0.5:.4f}" rgba="0.46 0.20 0.16 1" contype="0" conaffinity="0"/>'
                f'<geom name="{name}_stripe1" type="box" pos="0 -0.012 {-hz + 0.0005:.4f}" '
                f'size="{hx * 0.85:.4f} 0.004 0.001" rgba="0.22 0.10 0.08 1" contype="0" conaffinity="0"/>'
                f'<geom name="{name}_stripe2" type="box" pos="0 0.012 {-hz + 0.0005:.4f}" '
                f'size="{hx * 0.85:.4f} 0.004 0.001" rgba="0.22 0.10 0.08 1" contype="0" conaffinity="0"/>'
            )
        elif name == "cheese":
            vis = (
                f'<geom name="{name}_vis" type="box" size="{hx} {hy} {hz}" '
                f'rgba="0.96 0.78 0.16 1" contype="0" conaffinity="0"/>'
            )
        elif name == "tomato":
            vis = (
                f'<geom name="{name}_vis" type="box" size="{hx} {hy} {hz}" '
                f'rgba="0.86 0.19 0.16 1" contype="0" conaffinity="0"/>'
                f'<geom name="{name}_cap" type="cylinder" pos="0 0 0" '
                f'size="{hx * 0.96:.4f} {hz * 0.96:.4f}" rgba="0.92 0.26 0.20 1" contype="0" conaffinity="0"/>'
            )
        else:
            vis = (
                f'<geom name="{name}_vis" type="box" size="{hx} {hy} {hz}" '
                f'rgba="0.26 0.68 0.26 1" contype="0" conaffinity="0"/>'
                f'<geom name="{name}_frill" type="cylinder" pos="0 0 0" '
                f'size="{hx * 1.02:.4f} {hz * 0.80:.4f}" rgba="0.34 0.76 0.30 1" contype="0" conaffinity="0"/>'
            )

        item_bodies.append(
            f"""
    <body name="{name}" pos="{ix:.4f} {iy:.4f} {iz:.4f}">
      <freejoint name="{name}_free"/>
      <geom name="{name}_col" type="box" size="{hx} {hy} {hz}" mass="{mass}"
            friction="1.2 0.005 0.001" solref="0.004 1" rgba="0 0 0 0"/>
      {vis}
    </body>"""
        )

    burner_geoms: List[str] = []
    for idx, (bx, by) in enumerate(layout["burners"]):
        burner_geoms.append(
            f'<geom name="burner_{idx}_ring" type="cylinder" pos="{bx:.4f} {by:.4f} {GRILL_Z + 0.0005:.4f}" '
            f'size="0.085 0.001" rgba="0.92 0.34 0.10 0.85" contype="0" conaffinity="0"/>'
            f'<geom name="burner_{idx}_inner" type="cylinder" pos="{bx:.4f} {by:.4f} {GRILL_Z + 0.0009:.4f}" '
            f'size="0.052 0.001" rgba="0.18 0.18 0.20 1" contype="0" conaffinity="0"/>'
        )

    tray_geoms: List[str] = []
    top_colors = {"cheese": "0.96 0.78 0.16 1", "tomato": "0.86 0.19 0.16 1", "lettuce": "0.26 0.68 0.26 1"}
    for idx, (tx, ty) in layout["trays"].items():
        tcol = top_colors[layout["ticket_toppings"][idx]]
        tray_geoms.append(
            f'<geom name="tray_{idx}_col" type="box" pos="{tx:.4f} {ty:.4f} {COUNTER_Z + TRAY_THICK * 0.5:.4f}" '
            f'size="0.105 0.105 {TRAY_THICK * 0.5:.4f}" rgba="0.92 0.91 0.88 1" friction="1.1 0.005 0.001"/>'
            f'<geom name="tray_{idx}_badge" type="box" pos="{tx - 0.115:.4f} {ty:.4f} {COUNTER_Z + 0.004:.4f}" '
            f'size="0.012 0.048 0.005" rgba="{tcol}" contype="0" conaffinity="0"/>'
        )

    wc, nc, ec = WEST_COUNTER, NORTH_COUNTER, EAST_COUNTER
    # Visual-only diner cabinet panels and chrome pulls on robot-facing sides.
    cab_details: List[str] = []
    for k, cy in enumerate((-0.78, -0.26, 0.26, 0.78)):
        cab_details.append(
            f'<geom name="w_panel_{k}" type="box" pos="{wc["x"] + wc["hx"] - 0.015:.4f} {cy:.3f} 0.19" size="0.006 0.21 0.12" rgba="0.30 0.20 0.13 1" contype="0" conaffinity="0"/>'
            f'<geom name="w_pull_{k}" type="box" pos="{wc["x"] + wc["hx"] - 0.006:.4f} {cy:.3f} 0.27" size="0.006 0.045 0.008" material="mat_metal" contype="0" conaffinity="0"/>'
            f'<geom name="e_panel_{k}" type="box" pos="{ec["x"] - ec["hx"] + 0.015:.4f} {cy:.3f} 0.19" size="0.006 0.21 0.12" rgba="0.30 0.20 0.13 1" contype="0" conaffinity="0"/>'
            f'<geom name="e_pull_{k}" type="box" pos="{ec["x"] - ec["hx"] + 0.006:.4f} {cy:.3f} 0.27" size="0.006 0.045 0.008" material="mat_metal" contype="0" conaffinity="0"/>'
        )
    for k, cx in enumerate((-0.34, 0.0, 0.34)):
        cab_details.append(
            f'<geom name="n_panel_{k}" type="box" pos="{cx:.3f} {nc["y"] - nc["hy"] + 0.015:.4f} 0.19" size="0.14 0.006 0.12" rgba="0.30 0.20 0.13 1" contype="0" conaffinity="0"/>'
            f'<geom name="n_pull_{k}" type="box" pos="{cx:.3f} {nc["y"] - nc["hy"] + 0.006:.4f} 0.27" size="0.04 0.006 0.008" material="mat_metal" contype="0" conaffinity="0"/>'
        )
    # Griddle cast-iron grate bars (visual-only thin bars flush with griddle top).
    grate_details: List[str] = []
    for idx, (bx, by) in enumerate(layout["burners"]):
        for off in (-0.045, 0.0, 0.045):
            grate_details.append(
                f'<geom name="grate_{idx}_{off:+.3f}" type="box" pos="{bx + off:.4f} {by:.4f} {GRILL_Z + 0.0012:.4f}" size="0.004 0.078 0.001" rgba="0.12 0.12 0.14 1" contype="0" conaffinity="0"/>'
            )

    xml = f"""<mujoco model="papas_burgeria_grill_tickets">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="{timestep}" gravity="0 0 -9.81" cone="elliptic" impratio="10" integrator="implicitfast"/>

  <visual>
    <global offwidth="1280" offheight="720"/>
    <headlight ambient="0.14 0.14 0.15" diffuse="0.30 0.29 0.27" specular="0.16 0.16 0.16"/>
    <quality shadowsize="2048"/>
    <rgba haze="0.14 0.12 0.11 1"/>
  </visual>

  <asset>
    <texture name="tex_floor" type="2d" file="diner_tile.png"/>
    <material name="mat_floor" texture="tex_floor" texrepeat="6 5" reflectance="0.03" roughness="0.52" specular="0.18"/>
    <texture name="tex_wall" type="2d" file="subway_wall.png"/>
    <material name="mat_wall" texture="tex_wall" texuniform="true" texrepeat="2 2" roughness="0.40" specular="0.22"/>
    <texture name="tex_stainless" type="2d" file="stainless.png"/>
    <material name="mat_counter_top" texture="tex_stainless" texuniform="true" texrepeat="2 2" roughness="0.28" specular="0.56"/>
    <texture name="tex_wood" type="2d" file="dark_wood.png"/>
    <material name="mat_counter_side" texture="tex_wood" texuniform="true" texrepeat="2 2" roughness="0.58" specular="0.18"/>
    <texture name="tex_griddle" type="2d" file="griddle_iron.png"/>
    <material name="mat_grill" texture="tex_griddle" texrepeat="1 1" roughness="0.46" specular="0.34"/>
    <texture name="tex_menu" type="2d" file="menu_board.png"/>
    <material name="mat_menu" texture="tex_menu" roughness="0.62" specular="0.12"/>
    <material name="mat_bun_bottom" rgba="0.84 0.62 0.32 1" roughness="0.72"/>
    <material name="mat_bun_top" rgba="0.82 0.56 0.26 1" roughness="0.65"/>
    <material name="mat_robot" rgba="0.20 0.38 0.64 1" roughness="0.30" specular="0.45"/>
    <material name="mat_robot_trim" rgba="0.92 0.52 0.18 1" roughness="0.32"/>
    <material name="mat_metal" texture="tex_stainless" texuniform="true" texrepeat="3 3" roughness="0.22" specular="0.72"/>
    <material name="mat_brass" rgba="0.86 0.68 0.22 1" roughness="0.20" specular="0.80"/>
  </asset>

  <worldbody>
    <light name="key_light" pos="-0.4 -1.0 2.5" dir="0.14 0.36 -0.92" diffuse="0.88 0.84 0.76"
           specular="0.32 0.30 0.28" castshadow="true"/>
    <light name="grill_warm" pos="0.0 1.02 1.02" dir="0 -0.10 -0.99" diffuse="0.66 0.48 0.30"
           specular="0.24 0.18 0.14" cutoff="72" castshadow="true"/>
    <light name="pendant_w" pos="-1.05 0.25 1.65" dir="-0.45 0.05 -0.89" diffuse="0.48 0.46 0.42"
           specular="0.18 0.18 0.16" cutoff="88" castshadow="false"/>
    <light name="pendant_e" pos="1.05 0.25 1.65" dir="0.45 0.05 -0.89" diffuse="0.48 0.46 0.42"
           specular="0.18 0.18 0.16" cutoff="88" castshadow="false"/>

    <camera name="overview_cam" pos="0.0 -2.92 2.38" xyaxes="1 0 0 0 0.64 0.77" fovy="52"/>

    <!-- Floor and subway-tiled diner walls (visual enclosure) -->
    <geom name="floor" type="plane" size="3.0 2.5 0.05" material="mat_floor" friction="1.0 0.005 0.001"/>
    <geom name="wall_north" type="box" pos="0 1.48 0.72" size="2.05 0.06 0.72" material="mat_wall"/>
    <geom name="wall_west" type="box" pos="-1.98 0 0.72" size="0.06 1.54 0.72" material="mat_wall"/>
    <geom name="wall_east" type="box" pos="1.98 0 0.72" size="0.06 1.54 0.72" material="mat_wall"/>
    <geom name="tile_band_n" type="box" pos="0 1.414 0.56" size="1.92 0.008 0.055" rgba="0.62 0.16 0.14 1" contype="0" conaffinity="0"/>
    <geom name="tile_band_w" type="box" pos="-1.914 0 0.56" size="0.008 1.42 0.055" rgba="0.62 0.16 0.14 1" contype="0" conaffinity="0"/>
    <geom name="tile_band_e" type="box" pos="1.914 0 0.56" size="0.008 1.42 0.055" rgba="0.62 0.16 0.14 1" contype="0" conaffinity="0"/>
    <geom name="chair_rail_n" type="box" pos="0 1.410 0.62" size="1.92 0.014 0.014" rgba="0.22 0.18 0.16 1" contype="0" conaffinity="0"/>
    <geom name="chair_rail_w" type="box" pos="-1.910 0 0.62" size="0.014 1.42 0.014" rgba="0.22 0.18 0.16 1" contype="0" conaffinity="0"/>
    <geom name="chair_rail_e" type="box" pos="1.910 0 0.62" size="0.014 1.42 0.014" rgba="0.22 0.18 0.16 1" contype="0" conaffinity="0"/>

    <!-- Stainless range hood with baffle filters and glowing task strip (visual-only) -->
    <geom name="hood_body" type="box" pos="0.0 1.24 1.06" size="0.66 0.20 0.09" material="mat_metal" contype="0" conaffinity="0"/>
    <geom name="hood_lip" type="box" pos="0.0 1.03 1.00" size="0.68 0.02 0.032" material="mat_metal" contype="0" conaffinity="0"/>
    <geom name="hood_duct" type="box" pos="0.0 1.32 1.28" size="0.22 0.12 0.16" material="mat_metal" contype="0" conaffinity="0"/>
    <geom name="hood_filter_l" type="box" pos="-0.30 1.22 0.965" size="0.24 0.13 0.006" rgba="0.34 0.36 0.39 1" contype="0" conaffinity="0"/>
    <geom name="hood_filter_r" type="box" pos="0.30 1.22 0.965" size="0.24 0.13 0.006" rgba="0.34 0.36 0.39 1" contype="0" conaffinity="0"/>
    <geom name="hood_led" type="box" pos="0.0 1.09 0.966" size="0.48 0.018 0.006" rgba="1.0 0.92 0.72 1" contype="0" conaffinity="0"/>

    <!-- Wall menu board (NE back wall) -->
    <geom name="menu_frame" type="box" pos="1.18 1.408 0.92" size="0.48 0.014 0.25" rgba="0.36 0.24 0.14 1" contype="0" conaffinity="0"/>
    <geom name="menu_face" type="box" pos="1.18 1.392 0.92" euler="1.5708 0 0" size="0.45 0.225 0.004" material="mat_menu" contype="0" conaffinity="0"/>

    <!-- Chrome ticket rail and 3 hanging order slips (NW back wall) -->
    <geom name="ticket_rail" type="box" pos="-1.16 1.406 0.96" size="0.44 0.014 0.022" material="mat_metal" contype="0" conaffinity="0"/>
    <geom name="slip_1" type="box" pos="-1.42 1.398 0.85" size="0.075 0.004 0.095" rgba="0.96 0.94 0.88 1" contype="0" conaffinity="0"/>
    <geom name="slip_1_bar" type="box" pos="-1.42 1.393 0.92" size="0.070 0.002 0.012" rgba="{top_colors[layout['ticket_toppings'][1]]}" contype="0" conaffinity="0"/>
    <geom name="slip_2" type="box" pos="-1.16 1.398 0.85" size="0.075 0.004 0.095" rgba="0.96 0.94 0.88 1" contype="0" conaffinity="0"/>
    <geom name="slip_2_bar" type="box" pos="-1.16 1.393 0.92" size="0.070 0.002 0.012" rgba="{top_colors[layout['ticket_toppings'][2]]}" contype="0" conaffinity="0"/>
    <geom name="slip_3" type="box" pos="-0.90 1.398 0.85" size="0.075 0.004 0.095" rgba="0.96 0.94 0.88 1" contype="0" conaffinity="0"/>
    <geom name="slip_3_bar" type="box" pos="-0.90 1.393 0.92" size="0.070 0.002 0.012" rgba="{top_colors[layout['ticket_toppings'][3]]}" contype="0" conaffinity="0"/>

    <!-- Hanging pendant lamp fixtures (flanking back wall) -->
    <geom name="lamp_w_rod" type="cylinder" pos="-1.18 0.65 1.72" size="0.012 0.16" rgba="0.16 0.16 0.18 1" contype="0" conaffinity="0"/>
    <geom name="lamp_w_shade" type="cylinder" pos="-1.18 0.65 1.54" size="0.14 0.035" rgba="0.62 0.16 0.14 1" contype="0" conaffinity="0"/>
    <geom name="lamp_w_bulb" type="sphere" pos="-1.18 0.65 1.50" size="0.045" rgba="1.0 0.94 0.76 1" contype="0" conaffinity="0"/>
    <geom name="lamp_e_rod" type="cylinder" pos="1.18 0.65 1.72" size="0.012 0.16" rgba="0.16 0.16 0.18 1" contype="0" conaffinity="0"/>
    <geom name="lamp_e_shade" type="cylinder" pos="1.18 0.65 1.54" size="0.14 0.035" rgba="0.62 0.16 0.14 1" contype="0" conaffinity="0"/>
    <geom name="lamp_e_bulb" type="sphere" pos="1.18 0.65 1.50" size="0.045" rgba="1.0 0.94 0.76 1" contype="0" conaffinity="0"/>

    <!-- Diner counter condiments and utensils on far back corners (visual-only, clear of gripper) -->
    <geom name="ketchup_body" type="cylinder" pos="-1.77 0.96 {COUNTER_Z + 0.075:.4f}" size="0.028 0.075" rgba="0.78 0.14 0.12 1" contype="0" conaffinity="0"/>
    <geom name="ketchup_cap" type="cylinder" pos="-1.77 0.96 {COUNTER_Z + 0.162:.4f}" size="0.012 0.014" rgba="0.92 0.90 0.86 1" contype="0" conaffinity="0"/>
    <geom name="mustard_body" type="cylinder" pos="-1.77 0.86 {COUNTER_Z + 0.070:.4f}" size="0.026 0.070" rgba="0.90 0.72 0.14 1" contype="0" conaffinity="0"/>
    <geom name="mustard_cap" type="cylinder" pos="-1.77 0.86 {COUNTER_Z + 0.152:.4f}" size="0.011 0.012" rgba="0.92 0.90 0.86 1" contype="0" conaffinity="0"/>
    <geom name="napkin_box" type="box" pos="1.76 0.98 {COUNTER_Z + 0.055:.4f}" size="0.055 0.045 0.055" material="mat_metal" contype="0" conaffinity="0"/>
    <geom name="napkin_front" type="box" pos="1.703 0.98 {COUNTER_Z + 0.055:.4f}" size="0.004 0.032 0.038" rgba="0.96 0.95 0.92 1" contype="0" conaffinity="0"/>
    <geom name="plate_stack" type="cylinder" pos="1.76 -0.96 {COUNTER_Z + 0.032:.4f}" size="0.068 0.032" rgba="0.94 0.92 0.88 1" contype="0" conaffinity="0"/>
    <geom name="utensil_crock" type="cylinder" pos="-1.76 -0.98 {COUNTER_Z + 0.065:.4f}" size="0.045 0.065" rgba="0.32 0.36 0.42 1" contype="0" conaffinity="0"/>
    <geom name="spatula_h" type="cylinder" pos="-1.76 -0.98 {COUNTER_Z + 0.165:.4f}" euler="0.18 0.12 0" size="0.008 0.065" rgba="0.62 0.40 0.22 1" contype="0" conaffinity="0"/>

    <!-- West prep counter -->
    <geom name="west_base" type="box" pos="{wc['x']} {wc['y']} {COUNTER_Z * 0.5 - 0.01:.4f}"
          size="{wc['hx'] - 0.02:.4f} {wc['hy'] - 0.02:.4f} {COUNTER_Z * 0.5 - 0.01:.4f}" material="mat_counter_side"/>
    <geom name="west_top" type="box" pos="{wc['x']} {wc['y']} {COUNTER_Z - 0.01:.4f}"
          size="{wc['hx']} {wc['hy']} 0.01" material="mat_counter_top" friction="1.1 0.005 0.001"/>
    <geom name="west_kick" type="box" pos="{wc['x'] + wc['hx'] - 0.025:.4f} {wc['y']} 0.028" size="0.012 {wc['hy'] - 0.02:.4f} 0.028" rgba="0.16 0.14 0.14 1" contype="0" conaffinity="0"/>

    <!-- North grill counter -->
    <geom name="north_base" type="box" pos="{nc['x']} {nc['y']} {COUNTER_Z * 0.5 - 0.01:.4f}"
          size="{nc['hx'] - 0.02:.4f} {nc['hy'] - 0.02:.4f} {COUNTER_Z * 0.5 - 0.01:.4f}" material="mat_counter_side"/>
    <geom name="north_top" type="box" pos="{nc['x']} {nc['y']} {COUNTER_Z - 0.01:.4f}"
          size="{nc['hx']} {nc['hy']} 0.01" material="mat_counter_top" friction="1.1 0.005 0.001"/>
    <geom name="north_kick" type="box" pos="{nc['x']} {nc['y'] - nc['hy'] + 0.025:.4f} 0.028" size="{nc['hx'] - 0.02:.4f} 0.012 0.028" rgba="0.16 0.14 0.14 1" contype="0" conaffinity="0"/>
    <geom name="griddle" type="box" pos="0.0 1.00 {COUNTER_Z + GRILL_THICK * 0.5:.4f}"
          size="0.56 0.18 {GRILL_THICK * 0.5:.4f}" material="mat_grill" friction="1.1 0.005 0.001"/>
    <geom name="griddle_guard_b" type="box" pos="0.0 1.195 {COUNTER_Z + 0.045:.4f}" size="0.57 0.012 0.045" material="mat_metal" contype="0" conaffinity="0"/>
    <geom name="griddle_guard_l" type="box" pos="-0.572 1.00 {COUNTER_Z + 0.032:.4f}" size="0.010 0.19 0.032" material="mat_metal" contype="0" conaffinity="0"/>
    <geom name="griddle_guard_r" type="box" pos="0.572 1.00 {COUNTER_Z + 0.032:.4f}" size="0.010 0.19 0.032" material="mat_metal" contype="0" conaffinity="0"/>
    {"".join(burner_geoms)}
    {"".join(grate_details)}

    <!-- East build & serve counter -->
    <geom name="east_base" type="box" pos="{ec['x']} {ec['y']} {COUNTER_Z * 0.5 - 0.01:.4f}"
          size="{ec['hx'] - 0.02:.4f} {ec['hy'] - 0.02:.4f} {COUNTER_Z * 0.5 - 0.01:.4f}" material="mat_counter_side"/>
    <geom name="east_top" type="box" pos="{ec['x']} {ec['y']} {COUNTER_Z - 0.01:.4f}"
          size="{ec['hx']} {ec['hy']} 0.01" material="mat_counter_top" friction="1.1 0.005 0.001"/>
    <geom name="east_kick" type="box" pos="{ec['x'] - ec['hx'] + 0.025:.4f} {ec['y']} 0.028" size="0.012 {ec['hy'] - 0.02:.4f} 0.028" rgba="0.16 0.14 0.14 1" contype="0" conaffinity="0"/>
    {"".join(cab_details)}
    {"".join(tray_geoms)}

    <!-- Physical spring-loaded service bell -->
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

    <!-- Wheeled gripper robot -->
    <body name="burgerbot" pos="0.0 0.0 0.0">
      <joint name="base_x" type="slide" axis="1 0 0" range="-1.25 1.25" damping="40"/>
      <joint name="base_y" type="slide" axis="0 1 0" range="-1.10 1.05" damping="40"/>
      <joint name="base_yaw" type="hinge" axis="0 0 1" limited="false" damping="12"/>
      <geom name="chassis" type="box" pos="0 0 0.16" size="0.18 0.17 0.12" mass="15.0" material="mat_robot"/>
      <geom name="chassis_stripe" type="box" pos="0 0 0.22" size="0.184 0.174 0.022" material="mat_robot_trim" contype="0" conaffinity="0"/>
      <geom name="wheel_fl" type="cylinder" pos="0.11 0.16 0.05" quat="0.7071 0.7071 0 0" size="0.05 0.02" rgba="0.14 0.14 0.15 1" contype="0" conaffinity="0"/>
      <geom name="wheel_fr" type="cylinder" pos="0.11 -0.16 0.05" quat="0.7071 0.7071 0 0" size="0.05 0.02" rgba="0.14 0.14 0.15 1" contype="0" conaffinity="0"/>
      <geom name="wheel_bl" type="cylinder" pos="-0.11 0.16 0.05" quat="0.7071 0.7071 0 0" size="0.05 0.02" rgba="0.14 0.14 0.15 1" contype="0" conaffinity="0"/>
      <geom name="wheel_br" type="cylinder" pos="-0.11 -0.16 0.05" quat="0.7071 0.7071 0 0" size="0.05 0.02" rgba="0.14 0.14 0.15 1" contype="0" conaffinity="0"/>
      <geom name="mast" type="box" pos="0.06 0 0.44" size="0.032 0.036 0.20" material="mat_metal" contype="0" conaffinity="0"/>
      <camera name="head_cam" pos="-0.02 0 0.68" xyaxes="0 -1 0 0.56 0 0.83" fovy="58"/>

      <body name="lift_carriage" pos="0.06 0 {WRIST_BASE_Z:.4f}" gravcomp="1">
        <joint name="lift_z" type="slide" axis="0 0 1" range="{LIFT_MIN} {LIFT_MAX}" damping="18"/>
        <geom name="carriage" type="box" pos="0.04 0 0" size="0.045 0.05 0.032" mass="1.5" material="mat_metal" contype="0" conaffinity="0"/>

        <body name="reach_boom" pos="0.14 0 0" gravcomp="1">
          <joint name="reach_x" type="slide" axis="1 0 0" range="{REACH_MIN} {REACH_MAX}" damping="12"/>
          <geom name="boom" type="box" pos="-0.11 0 0" size="0.12 0.022 0.018" mass="0.8" material="mat_metal" contype="0" conaffinity="0"/>

          <body name="wrist_body" pos="0 0 0" gravcomp="1">
            <joint name="wrist_roll" type="hinge" axis="1 0 0" range="-3.3 3.3" damping="1.2"/>
            <geom name="wrist_hub" type="box" pos="0.012 0 0" size="0.018 0.062 0.020" mass="0.3" rgba="0.24 0.26 0.30 1" contype="0" conaffinity="0"/>

            <body name="left_finger_body" pos="0 0.006 0" gravcomp="1">
              <joint name="left_finger" type="slide" axis="0 1 0" range="0.0 0.055" damping="4"/>
              <geom name="left_pad" type="box" pos="0.055 0 0" size="0.026 0.006 0.006" mass="0.08"
                    rgba="0.16 0.16 0.18 1" friction="1.6 0.005 0.001" solref="0.004 1" priority="1"/>
            </body>
            <body name="right_finger_body" pos="0 -0.006 0" gravcomp="1">
              <joint name="right_finger" type="slide" axis="0 -1 0" range="0.0 0.055" damping="4"/>
              <geom name="right_pad" type="box" pos="0.055 0 0" size="0.026 0.006 0.006" mass="0.08"
                    rgba="0.16 0.16 0.18 1" friction="1.6 0.005 0.001" solref="0.004 1" priority="1"/>
            </body>
          </body>
        </body>
      </body>
    </body>

    {"".join(item_bodies)}
  </worldbody>

  <contact>
    <exclude body1="service_bell_base" body2="service_bell_plunger"/>
  </contact>

  <equality>
    <joint joint1="left_finger" joint2="right_finger" solref="0.005 1"/>
  </equality>

  <actuator>
    <position name="act_x" joint="base_x" kp="450" kv="85" forcerange="-130 130"/>
    <position name="act_y" joint="base_y" kp="450" kv="85" forcerange="-130 130"/>
    <position name="act_yaw" joint="base_yaw" kp="180" kv="30" forcerange="-50 50"/>
    <position name="act_lift" joint="lift_z" kp="500" kv="65" forcerange="-90 90"/>
    <position name="act_reach" joint="reach_x" kp="400" kv="55" forcerange="-70 70"/>
    <position name="act_roll" joint="wrist_roll" kp="45" kv="6" forcerange="-14 14"/>
    <position name="act_lf" joint="left_finger" kp="900" kv="40" forcerange="-45 45"/>
    <position name="act_rf" joint="right_finger" kp="900" kv="40" forcerange="-45 45"/>
  </actuator>
</mujoco>
"""
    return xml


class BurgeriaWorld:
    def __init__(self, seed: int, rules_off: Iterable[str] = (), timestep: float = STEP_S, recorder=None):
        self.seed = seed
        self.layout = make_layout(seed)
        self.game = Game(off=rules_off, ticket_toppings=self.layout["ticket_toppings"])
        self.timestep = timestep
        self.substeps = max(1, round(CTRL_DT / timestep))
        self.dt = self.timestep * self.substeps
        tex_dir = Path(__file__).resolve().parent / "textures"
        assets = {p.name: p.read_bytes() for p in sorted(tex_dir.glob("*.png"))}
        self.model = mujoco.MjModel.from_xml_string(build_xml(self.layout, timestep=timestep), assets=assets)
        self.data = mujoco.MjData(self.model)
        self.recorder = recorder
        self.active_action = "idle"
        self.ctrl_cmd = np.zeros(self.model.nu, dtype=float)
        self._init_ids()
        self._init_cmd_from_qpos()
        mujoco.mj_forward(self.model, self.data)

        # Detectors (pure Python).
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
            for name in ("base_x", "base_y", "base_yaw", "lift_z", "reach_x", "wrist_roll", "left_finger", "right_finger", "bell_slide")
        }
        self.q_adr = {k: int(self.model.jnt_qposadr[v]) for k, v in self.j_ids.items()}
        self.act_ids = {
            name: mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_ACTUATOR, name)
            for name in ("act_x", "act_y", "act_yaw", "act_lift", "act_reach", "act_roll", "act_lf", "act_rf")
        }
        self.item_names = list(self.layout["items"].keys())
        self.item_bodies = {
            name: mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, name) for name in self.item_names
        }
        self.lf_geom = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_GEOM, "left_pad")
        self.rf_geom = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_GEOM, "right_pad")

    def _init_cmd_from_qpos(self) -> None:
        rx, ry, ryaw = self.layout["robot"]
        self.data.qpos[self.q_adr["base_x"]] = rx
        self.data.qpos[self.q_adr["base_y"]] = ry
        self.data.qpos[self.q_adr["base_yaw"]] = ryaw
        self.data.qpos[self.q_adr["lift_z"]] = CARRY_Z - WRIST_BASE_Z
        self.data.qpos[self.q_adr["reach_x"]] = 0.0
        self.data.qpos[self.q_adr["wrist_roll"]] = 0.0
        self.data.qpos[self.q_adr["left_finger"]] = FINGER_OPEN
        self.data.qpos[self.q_adr["right_finger"]] = FINGER_OPEN
        self.ctrl_cmd[:] = [
            rx, ry, ryaw, CARRY_Z - WRIST_BASE_Z, 0.0, 0.0, FINGER_OPEN, FINGER_OPEN
        ]
        self.data.ctrl[:] = self.ctrl_cmd

    def joint(self, name: str) -> float:
        return float(self.data.qpos[self.q_adr[name]])

    def item_pos(self, name: str) -> Tuple[float, float, float]:
        p = self.data.xpos[self.item_bodies[name]]
        return float(p[0]), float(p[1]), float(p[2])

    def item_up_z(self, name: str) -> float:
        xmat = self.data.xmat[self.item_bodies[name]]
        return float(xmat[8])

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
        finger = _slew(self.ctrl_cmd[6], max(0.0, min(0.055, target_finger)), MAX_FINGER, self.dt)

        self.ctrl_cmd[:] = [tx, ty, tyaw, lift, reach, roll, finger, finger]
        self.data.ctrl[:] = self.ctrl_cmd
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
        # 1. Check grill cooking for all 3 patties.
        for name, tracker in self.cook_trackers.items():
            px, py, pz = self.item_pos(name)
            on_grill = inside_xy((px, py), (0.0, 1.00), (0.56, 0.18)) and pz <= GRILL_Z + 0.020
            ev = tracker.step(self.dt, on_grill, self.item_up_z(name))
            if ev:
                self.game.happen(ev, patty=name, **tracker.snapshot())

        # 2. Check spring service bell press.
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

    # ---------- Shared physical skills (used identically by all plans) ----------

    def _stand_for(self, tx: float, ty: float, side: str) -> Tuple[float, float, float, float]:
        if side == "west":
            sx, sy, yaw = -0.92, ty, math.pi
            reach = abs(tx - sx) - GRIP_BASE_OFFSET_X
        elif side == "east":
            sx, sy, yaw = 0.92, ty, 0.0
            reach = abs(tx - sx) - GRIP_BASE_OFFSET_X
        elif side == "north":
            sx, sy, yaw = tx, 0.54, math.pi * 0.5
            reach = abs(ty - sy) - GRIP_BASE_OFFSET_X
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
        tol_xy: float = 0.015,
        tol_z: float = 0.008,
        tol_reach: float = 0.010,
        tol_roll: float = 0.06,
        tol_finger: float = 0.006,
        hold_steps: int = 4,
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
                and abs(_wrap_angle(self.joint("base_yaw") - yaw)) <= 0.05
                and abs(self.joint("lift_z") + WRIST_BASE_Z - z) <= tol_z
                and abs(self.joint("reach_x") - reach) <= tol_reach
                and abs(self.joint("wrist_roll") - roll) <= tol_roll
                and abs(self.joint("left_finger") - finger) <= tol_finger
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
        # Retract reach and lift before driving unless already compact at carry height.
        if self.joint("reach_x") >= 0.015 or abs(self.joint("lift_z") + WRIST_BASE_Z - CARRY_Z) >= 0.02:
            yield from self._move_until(
                self.ctrl_cmd[0], self.ctrl_cmd[1], self.ctrl_cmd[2],
                CARRY_Z, 0.0, roll, finger, tol_xy=0.05, tol_z=0.02, tol_reach=0.02, tol_finger=0.03, hold_steps=2,
            )
            cx, cy = self.joint("base_x"), self.joint("base_y")
        # Never cut diagonally across y > 0.56 when changing X, so the north grill counter is always cleared.
        if abs(x - cx) > 0.25:
            if cy > 0.56:
                yield from self._move_until(
                    cx, 0.44, self.ctrl_cmd[2], CARRY_Z, 0.0, roll, finger,
                    tol_xy=0.06, tol_z=0.02, tol_reach=0.02, tol_finger=0.03, hold_steps=1,
                )
            if y > 0.56:
                yield from self._move_until(
                    x, 0.44, yaw, CARRY_Z, 0.0, roll, finger,
                    tol_xy=0.06, tol_z=0.02, tol_reach=0.02, tol_finger=0.03, hold_steps=1,
                )
        yield from self._move_until(
            x, y, yaw, CARRY_Z, 0.0, roll, finger, tol_xy=0.02, tol_z=0.02, tol_reach=0.02, tol_finger=0.03, hold_steps=3,
        )

    def pick_item(self, name: str, side: str) -> Generator[None, None, None]:
        self.active_action = f"grasp:{name}"
        ix, iy, iz = self.item_pos(name)
        sx, sy, yaw, reach = self._stand_for(ix, iy, side)
        yield from self.drive_to(sx, sy, yaw)
        # Extend over the item at safe height, then descend vertically so jaws straddle it cleanly.
        yield from self._move_until(sx, sy, yaw, iz + 0.055, reach, 0.0, FINGER_OPEN, tol_z=0.008, tol_reach=0.008, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, iz, reach, 0.0, FINGER_OPEN, tol_z=0.005, tol_reach=0.006, hold_steps=3)
        self.active_action = f"close:{name}"
        for _ in range(28):
            if self.game.over:
                return
            self.step_ctrl(sx, sy, yaw, iz, reach, 0.0, FINGER_CLOSE)
            yield
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, 0.0, FINGER_CLOSE, tol_finger=0.04, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, 0.0, FINGER_CLOSE, tol_finger=0.04, hold_steps=2)

    def place_at(self, tx: float, ty: float, tz: float, side: str) -> Generator[None, None, None]:
        self.active_action = "place"
        sx, sy, yaw, reach = self._stand_for(tx, ty, side)
        roll = self.ctrl_cmd[5]
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, max(CARRY_Z, tz + 0.08), reach, roll, FINGER_CLOSE, tol_finger=0.04, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, tz + 0.004, reach, roll, FINGER_CLOSE, tol_z=0.005, tol_reach=0.006, tol_finger=0.04, hold_steps=3)
        for _ in range(18):
            if self.game.over:
                return
            self.step_ctrl(sx, sy, yaw, tz + 0.004, reach, roll, FINGER_OPEN)
            yield
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, roll, FINGER_OPEN, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, 0.0, FINGER_OPEN, hold_steps=2)

    def flip_patty(self, name: str) -> Generator[None, None, None]:
        self.active_action = f"flip:{name}"
        ix, iy, iz = self.item_pos(name)
        sx, sy, yaw, reach = self._stand_for(ix, iy, "north")
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, iz + 0.055, reach, 0.0, FINGER_OPEN, tol_z=0.008, tol_reach=0.008, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, iz, reach, 0.0, FINGER_OPEN, tol_z=0.005, tol_reach=0.006, hold_steps=3)
        for _ in range(28):
            if self.game.over:
                return
            self.step_ctrl(sx, sy, yaw, iz, reach, 0.0, FINGER_CLOSE)
            yield
        flip_z = GRILL_Z + 0.082
        yield from self._move_until(sx, sy, yaw, flip_z, reach, 0.0, FINGER_CLOSE, tol_finger=0.04, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, flip_z, reach, math.pi, FINGER_CLOSE, tol_roll=0.05, tol_finger=0.04, hold_steps=3)
        yield from self._move_until(sx, sy, yaw, GRILL_Z + ITEM_DIMS["patty"][2] + 0.004, reach, math.pi, FINGER_CLOSE, tol_z=0.005, tol_finger=0.04, hold_steps=3)
        for _ in range(18):
            if self.game.over:
                return
            self.step_ctrl(sx, sy, yaw, GRILL_Z + ITEM_DIMS["patty"][2] + 0.004, reach, math.pi, FINGER_OPEN)
            yield
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, math.pi, FINGER_OPEN, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, 0.0, FINGER_OPEN, hold_steps=2)

    def press_bell(self) -> Generator[None, None, None]:
        self.active_action = "press_bell"
        bx, by = self.layout["bell"]
        sx, sy, yaw, reach = self._stand_for(bx, by, "east")
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, COUNTER_Z + 0.085, reach, 0.0, FINGER_PLUNGER, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, COUNTER_Z + 0.032, reach, 0.0, FINGER_PLUNGER, tol_z=0.010, hold_steps=10, max_steps=300)
        yield from self.wait_s(0.15, label="press_bell")
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, 0.0, FINGER_OPEN, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, 0.0, FINGER_OPEN, hold_steps=2)

    # ---------- Rendering ----------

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
        return {
            "t": round(self.game.seconds, 3),
            "action": self.active_action,
            "q": [round(self.joint(k), 4) for k in ("base_x", "base_y", "base_yaw", "lift_z", "reach_x", "wrist_roll", "left_finger", "bell_slide")],
            "ctrl": [round(float(v), 4) for v in self.ctrl_cmd[:7]],
            "items": {n: [round(float(v), 4) for v in self.item_pos(n)] for n in self.item_names},
            "cook": {k: tr.snapshot() for k, tr in self.cook_trackers.items()},
            "served": sorted(self.game.served_tickets),
            "score": self.game.score,
            "benchmark_score": self.game.benchmark_score,
            "contacts": int(self.data.ncon),
        }
