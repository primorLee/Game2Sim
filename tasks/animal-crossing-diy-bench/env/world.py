"""MuJoCo island clearing world for Animal Crossing: New Horizons DIY bench task."""

import math
from pathlib import Path
from typing import Dict, Generator, Iterable, List, Optional, Tuple

import mujoco
import numpy as np

from env.detect import Held, inside_xy
from env.layout import (
    AXE_PAD_CENTER,
    AXE_PAD_HALF,
    BENCH_Y,
    BENCH_Z,
    FORAGE_NAMES,
    ITEM_DIMS,
    ITEM_MASS,
    MEADOW_Z,
    PATIO_HALF,
    PATIO_Z,
    STUMP_X,
    STUMP_Z,
    WOOD_NAMES,
    WOOD_PAD_CENTER,
    WOOD_PAD_HALF,
    make_layout,
)
from env.rules import Game

STEP_S = 0.002
SUBSTEPS = 5
CTRL_DT = STEP_S * SUBSTEPS

GRIP_BASE_OFFSET_X = 0.255
WRIST_BASE_Z = 0.300
LIFT_MIN, LIFT_MAX = -0.285, 0.290
REACH_MIN, REACH_MAX = 0.0, 0.38
FINGER_OPEN = 0.048
FINGER_CLOSE = 0.012
FINGER_PLUNGER = 0.0
CARRY_Z = 0.490

MAX_VX = 1.60
MAX_YAW = 5.0
MAX_LIFT = 0.65
MAX_REACH = 0.80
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


def _item_visual(name: str, hx: float, hy: float, hz: float) -> str:
    if name.startswith("branch"):
        return (
            f'<geom name="{name}_twig" type="box" size="{hx * 1.15:.4f} 0.010 0.008" rgba="0.46 0.30 0.16 1" contype="0" conaffinity="0"/>'
            f'<geom name="{name}_fork" type="box" pos="0.012 0.010 0" euler="0 0 0.65" size="0.018 0.006 0.006" rgba="0.52 0.34 0.18 1" contype="0" conaffinity="0"/>'
        )
    if name == "stone_1":
        return (
            f'<geom name="{name}_vis" type="ellipsoid" size="{hx} {hy * 0.94:.4f} {hz}" rgba="0.54 0.56 0.58 1" contype="0" conaffinity="0"/>'
        )
    if name.startswith("wood"):
        return (
            f'<geom name="{name}_log" type="cylinder" euler="0 1.5708 0" size="{hz * 0.95:.4f} {hx * 0.95:.4f}" rgba="0.60 0.38 0.20 1" contype="0" conaffinity="0"/>'
            f'<geom name="{name}_end" type="cylinder" pos="{hx * 0.90:.4f} 0 0" euler="0 1.5708 0" size="{hz * 0.72:.4f} 0.003" rgba="0.82 0.66 0.44 1" contype="0" conaffinity="0"/>'
        )
    if name == "flimsy_axe":
        return (
            f'<geom name="{name}_shaft" type="box" pos="0 0 0" size="0.032 0.008 0.008" rgba="0.62 0.40 0.20 1" contype="0" conaffinity="0"/>'
            f'<geom name="{name}_head" type="box" pos="-0.022 0 0.004" size="0.014 0.026 0.014" rgba="0.58 0.62 0.68 1" contype="0" conaffinity="0"/>'
            f'<geom name="{name}_lash" type="box" pos="-0.012 0 0.002" size="0.008 0.014 0.012" rgba="0.86 0.72 0.46 1" contype="0" conaffinity="0"/>'
        )
    # wooden_chair
    return (
        f'<geom name="{name}_seat" type="box" pos="0 0 -0.004" size="{hx * 0.95:.4f} {hy * 0.95:.4f} 0.007" rgba="0.72 0.48 0.24 1" contype="0" conaffinity="0"/>'
        f'<geom name="{name}_back" type="box" pos="-{hx * 0.72:.4f} 0 0.016" size="0.007 {hy * 0.90:.4f} 0.020" rgba="0.66 0.42 0.20 1" contype="0" conaffinity="0"/>'
        f'<geom name="{name}_l1" type="box" pos="{hx * 0.65:.4f} {hy * 0.65:.4f} -0.014" size="0.006 0.006 0.008" rgba="0.52 0.34 0.16 1" contype="0" conaffinity="0"/>'
        f'<geom name="{name}_l2" type="box" pos="{hx * 0.65:.4f} -{hy * 0.65:.4f} -0.014" size="0.006 0.006 0.008" rgba="0.52 0.34 0.16 1" contype="0" conaffinity="0"/>'
    )


def build_xml(layout: dict, timestep: float = STEP_S) -> str:
    cbx, cby = layout["craft_btn"]
    tx, ty = layout["tree_xy"]
    px, py = layout["patio_xy"]

    all_starts: Dict[str, List[float]] = {}
    all_starts.update(layout["forage_pos"])
    all_starts.update(layout["wood_pos"])
    all_starts["flimsy_axe"] = layout["axe_rack"]
    all_starts["wooden_chair"] = layout["chair_rack"]

    item_bodies: List[str] = []
    for name, (ix, iy, iz) in all_starts.items():
        hx, hy, hz = ITEM_DIMS[name]
        mass = ITEM_MASS[name]
        vis = _item_visual(name, hx, hy, hz)
        item_bodies.append(
            f"""
    <body name="{name}" pos="{ix:.4f} {iy:.4f} {iz:.4f}">
      <freejoint name="{name}_free"/>
      <geom name="{name}_col" type="box" size="{hx} {hy} {hz}" mass="{mass}"
            friction="1.2 0.005 0.001" solref="0.004 1" rgba="0 0 0 0"/>
      {vis}
    </body>"""
        )

    apx, apy = AXE_PAD_CENTER
    ahx, ahy = AXE_PAD_HALF
    wpx, wpy = WOOD_PAD_CENTER
    whx, why = WOOD_PAD_HALF
    phx, phy = PATIO_HALF

    decor_geoms: List[str] = []
    # Split-rail cedar fence posts along all 4 sides
    for k, fx_p in enumerate((-1.80, -1.08, -0.36, 0.36, 1.08, 1.80)):
        decor_geoms.append(
            f'<geom name="fpost_n_{k}" type="box" pos="{fx_p:.2f} 1.72 0.40" size="0.045 0.045 0.40" material="mat_fence" contype="0" conaffinity="0"/>'
            f'<geom name="fpost_s_{k}" type="box" pos="{fx_p:.2f} -1.67 0.21" size="0.045 0.045 0.21" material="mat_fence" contype="0" conaffinity="0"/>'
        )
    for k, fy_p in enumerate((-1.40, -0.70, 0.0, 0.70, 1.40)):
        decor_geoms.append(
            f'<geom name="fpost_w_{k}" type="box" pos="-2.07 {fy_p:.2f} 0.40" size="0.045 0.045 0.40" material="mat_fence" contype="0" conaffinity="0"/>'
            f'<geom name="fpost_e_{k}" type="box" pos="2.07 {fy_p:.2f} 0.40" size="0.045 0.045 0.40" material="mat_fence" contype="0" conaffinity="0"/>'
        )
    # Wildflowers and flat stepping stones in the open meadow
    for k, (fx_p, fy_p, col) in enumerate((
        (-1.05, 1.38, "0.96 0.84 0.22 1"), (-0.98, 1.24, "0.96 0.96 0.94 1"),
        (1.62, 1.20, "0.94 0.44 0.56 1"), (1.72, 1.02, "0.96 0.84 0.22 1"),
        (1.70, 0.28, "0.96 0.96 0.94 1"), (1.62, 0.14, "0.94 0.44 0.56 1"),
        (-1.02, -1.28, "0.96 0.84 0.22 1"), (0.58, -1.28, "0.96 0.96 0.94 1"),
        (0.76, -1.18, "0.94 0.44 0.56 1"), (-1.45, -1.24, "0.96 0.96 0.94 1"),
    )):
        decor_geoms.append(
            f'<geom name="fl_s_{k}" type="cylinder" pos="{fx_p:.2f} {fy_p:.2f} 0.025" size="0.008 0.025" rgba="0.24 0.56 0.22 1" contype="0" conaffinity="0"/>'
            f'<geom name="fl_p_{k}" type="sphere" pos="{fx_p:.2f} {fy_p:.2f} 0.055" size="0.026" rgba="{col}" contype="0" conaffinity="0"/>'
        )
    for k, (sx_p, sy_p) in enumerate(((-0.55, 0.28), (-0.20, 0.16), (0.18, 0.02), (0.54, -0.22), (0.86, -0.44))):
        decor_geoms.append(
            f'<geom name="path_st_{k}" type="cylinder" pos="{sx_p:.2f} {sy_p:.2f} 0.003" size="{0.10 + (k % 2) * 0.015:.3f} 0.003" material="mat_stone" contype="0" conaffinity="0"/>'
        )

    return f"""<mujoco model="animal_crossing_diy_bench">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="{timestep}" gravity="0 0 -9.81" cone="elliptic" impratio="10" integrator="implicitfast"/>

  <visual>
    <global offwidth="1280" offheight="720"/>
    <headlight ambient="0.20 0.22 0.20" diffuse="0.22 0.22 0.20" specular="0.06 0.06 0.06"/>
    <quality shadowsize="4096"/>
    <rgba haze="0.72 0.86 0.94 1"/>
  </visual>

  <asset>
    <texture name="tex_sky" type="skybox" builtin="gradient" rgb1="0.46 0.76 0.96" rgb2="0.88 0.94 0.98" width="512" height="512"/>
    <texture name="tex_grass" type="2d" file="island_grass.png"/>
    <material name="mat_grass" texture="tex_grass" texrepeat="6 5" roughness="0.96" specular="0.01"/>
    <texture name="tex_fence" type="2d" file="cedar_fence.png"/>
    <material name="mat_fence" texture="tex_fence" texuniform="true" texrepeat="2 2" roughness="0.82" specular="0.05"/>
    <texture name="tex_bench" type="2d" file="workbench_wood.png"/>
    <material name="mat_wood" texture="tex_bench" texuniform="true" texrepeat="2 2" roughness="0.70" specular="0.10"/>
    <texture name="tex_bark" type="2d" file="tree_bark.png"/>
    <material name="mat_bark" texture="tex_bark" texuniform="true" texrepeat="2 2" roughness="0.90" specular="0.04"/>
    <texture name="tex_leaf" type="2d" file="leaf_canopy.png"/>
    <material name="mat_leaf" texture="tex_leaf" texuniform="true" texrepeat="2 2" roughness="0.86" specular="0.04"/>
    <texture name="tex_stone" type="2d" file="flagstone.png"/>
    <material name="mat_stone" texture="tex_stone" texuniform="true" texrepeat="2 2" roughness="0.88" specular="0.03"/>
    <texture name="tex_sand" type="2d" file="sand_beach.png"/>
    <material name="mat_sand" texture="tex_sand" texrepeat="6 3" roughness="0.96" specular="0.01"/>
    <material name="mat_robot" rgba="0.94 0.92 0.88 1" roughness="0.30" specular="0.45"/>
    <material name="mat_robot_trim" rgba="0.18 0.64 0.58 1" roughness="0.32"/>
    <material name="mat_metal" rgba="0.66 0.69 0.72 1" roughness="0.28" specular="0.6"/>
    <material name="mat_brass" rgba="0.88 0.70 0.20 1" roughness="0.20" specular="0.78"/>
  </asset>

  <worldbody>
    <light name="sun_key" pos="2.0 -1.8 3.9" dir="-0.40 0.36 -0.84" diffuse="0.78 0.74 0.64"
           specular="0.10 0.10 0.08" castshadow="true"/>
    <light name="sky_fill" pos="-1.7 1.4 2.9" dir="0.30 -0.20 -0.92" diffuse="0.30 0.36 0.44"
           specular="0.04 0.04 0.04" castshadow="false"/>

    <camera name="overview_cam" pos="0.08 -3.48 3.02" xyaxes="1 0 0 0 0.65 0.76" fovy="49"/>

    <geom name="ground" type="plane" size="10.0 10.0 0.05" material="mat_grass" friction="1.0 0.005 0.001"/>

    <!-- Beach sand strip and turquoise shoreline visible outside south fence (visual-only) -->
    <geom name="beach_s" type="box" pos="0.0 -2.65 0.006" size="6.0 0.82 0.003" material="mat_sand" contype="0" conaffinity="0"/>
    <geom name="ocean_s" type="box" pos="0.0 -4.85 0.004" size="8.0 1.42 0.002" rgba="0.22 0.68 0.78 1" contype="0" conaffinity="0"/>
    <geom name="foam_s" type="box" pos="0.0 -3.44 0.009" size="6.5 0.06 0.002" rgba="0.90 0.96 0.98 0.85" contype="0" conaffinity="0"/>

    <!-- Perimeter wooden island fence with posts & caps (low south rail keeps meadow in view) -->
    <geom name="wall_west" type="box" pos="-2.15 0.025 0.36" size="0.08 1.82 0.36" material="mat_fence"/>
    <geom name="wall_east" type="box" pos="2.15 0.025 0.36" size="0.08 1.82 0.36" material="mat_fence"/>
    <geom name="wall_north" type="box" pos="0.0 1.80 0.36" size="2.23 0.08 0.36" material="mat_fence"/>
    <geom name="wall_south" type="box" pos="0.0 -1.75 0.18" size="2.23 0.08 0.18" material="mat_fence"/>
    <geom name="rail_n_cap" type="box" pos="0.0 1.80 0.742" size="2.26 0.10 0.02" rgba="0.62 0.44 0.24 1" contype="0" conaffinity="0"/>
    <geom name="rail_w_cap" type="box" pos="-2.15 0.025 0.742" size="0.10 1.84 0.02" rgba="0.62 0.44 0.24 1" contype="0" conaffinity="0"/>
    <geom name="rail_e_cap" type="box" pos="2.15 0.025 0.742" size="0.10 1.84 0.02" rgba="0.62 0.44 0.24 1" contype="0" conaffinity="0"/>
    <geom name="rail_s_cap" type="box" pos="0.0 -1.75 0.382" size="2.26 0.10 0.02" rgba="0.62 0.44 0.24 1" contype="0" conaffinity="0"/>
    {"".join(decor_geoms)}

    <!-- DIY Workbench (North) with pegboard backboard, vise, hanging tools, and framed recipe mats -->
    <geom name="bench_base" type="box" pos="0.22 {BENCH_Y} {BENCH_Z * 0.5 - 0.01:.4f}"
          size="1.10 0.16 {BENCH_Z * 0.5 - 0.01:.4f}" material="mat_bark"/>
    <geom name="bench_top" type="box" pos="0.22 {BENCH_Y} {BENCH_Z - 0.01:.4f}"
          size="1.12 0.18 0.01" material="mat_wood" friction="1.1 0.005 0.001"/>
    <geom name="bench_trim_f" type="box" pos="0.22 {BENCH_Y - 0.182:.4f} {BENCH_Z - 0.024:.4f}" size="1.13 0.008 0.014" rgba="0.44 0.28 0.14 1" contype="0" conaffinity="0"/>
    <geom name="bench_vise" type="box" pos="-0.60 {BENCH_Y - 0.195:.4f} 0.22" size="0.07 0.025 0.04" rgba="0.30 0.34 0.38 1" contype="0" conaffinity="0"/>
    <geom name="bench_vise_h" type="cylinder" pos="-0.60 {BENCH_Y - 0.23:.4f} 0.22" euler="0 1.5708 0" size="0.008 0.09" material="mat_metal" contype="0" conaffinity="0"/>
    <geom name="bench_pegboard" type="box" pos="0.22 {BENCH_Y + 0.21:.4f} 0.62" size="1.08 0.018 0.32" rgba="0.72 0.56 0.38 1" contype="0" conaffinity="0"/>
    <geom name="peg_frame" type="box" pos="0.22 {BENCH_Y + 0.225:.4f} 0.62" size="1.11 0.010 0.35" rgba="0.46 0.30 0.16 1" contype="0" conaffinity="0"/>
    <geom name="peg_saw_blade" type="box" pos="-0.48 {BENCH_Y + 0.185:.4f} 0.68" size="0.14 0.006 0.028" material="mat_metal" contype="0" conaffinity="0"/>
    <geom name="peg_saw_grip" type="box" pos="-0.64 {BENCH_Y + 0.185:.4f} 0.68" size="0.036 0.010 0.042" rgba="0.78 0.34 0.18 1" contype="0" conaffinity="0"/>
    <geom name="peg_bp" type="box" pos="0.16 {BENCH_Y + 0.185:.4f} 0.70" size="0.18 0.005 0.13" rgba="0.20 0.44 0.68 1" contype="0" conaffinity="0"/>
    <geom name="peg_bp_l1" type="box" pos="0.16 {BENCH_Y + 0.178:.4f} 0.73" size="0.13 0.002 0.010" rgba="0.92 0.94 0.98 1" contype="0" conaffinity="0"/>
    <geom name="peg_bp_l2" type="box" pos="0.16 {BENCH_Y + 0.178:.4f} 0.67" size="0.10 0.002 0.010" rgba="0.92 0.94 0.98 1" contype="0" conaffinity="0"/>
    <geom name="peg_mallet_h" type="cylinder" pos="0.72 {BENCH_Y + 0.185:.4f} 0.64" size="0.012 0.08" rgba="0.62 0.40 0.22 1" contype="0" conaffinity="0"/>
    <geom name="peg_mallet_hd" type="box" pos="0.72 {BENCH_Y + 0.185:.4f} 0.73" size="0.055 0.022 0.028" rgba="0.48 0.30 0.16 1" contype="0" conaffinity="0"/>
    <geom name="pad_axe_vis" type="box" pos="{apx} {apy} {BENCH_Z + 0.001:.4f}"
          size="{ahx} {ahy} 0.002" rgba="0.26 0.58 0.38 0.90" contype="0" conaffinity="0"/>
    <geom name="pad_wood_vis" type="box" pos="{wpx} {wpy} {BENCH_Z + 0.001:.4f}"
          size="{whx} {why} 0.002" rgba="0.78 0.56 0.26 0.90" contype="0" conaffinity="0"/>
    <geom name="rack_axe_vis" type="box" pos="-0.74 {BENCH_Y} {BENCH_Z + 0.001:.4f}"
          size="0.10 0.12 0.002" rgba="0.34 0.44 0.54 0.90" contype="0" conaffinity="0"/>
    <geom name="rack_chair_vis" type="box" pos="1.12 {BENCH_Y} {BENCH_Z + 0.001:.4f}"
          size="0.10 0.12 0.002" rgba="0.72 0.42 0.30 0.90" contype="0" conaffinity="0"/>

    <!-- Spring-loaded DIY craft button -->
    <body name="craft_base" pos="{cbx:.4f} {cby:.4f} 0.0">
      <geom name="craft_post" type="cylinder" pos="0 0 {(BENCH_Z + 0.026) * 0.5:.4f}" size="0.036 {(BENCH_Z + 0.026) * 0.5:.4f}" material="mat_stone" contype="0" conaffinity="0"/>
      <body name="craft_plunger" pos="0 0 {BENCH_Z:.4f}">
        <joint name="craft_slide" type="slide" axis="0 0 1" range="-0.024 0.0" stiffness="200" damping="8"/>
        <geom name="craft_cap" type="cylinder" pos="0 0 0.042" size="0.050 0.016" mass="0.10" material="mat_brass"/>
        <geom name="craft_knob" type="cylinder" pos="0 0 0.064" size="0.022 0.008" mass="0.02" rgba="0.86 0.24 0.18 1"/>
      </body>
    </body>

    <!-- Hardwood tree with flared roots, layered dappled canopy, and horizontal spring strike pad -->
    <body name="tree_trunk" pos="{tx:.4f} {ty:.4f} 0.0">
      <geom name="trunk_col" type="cylinder" pos="0 0 0.40" size="0.16 0.40" material="mat_bark"/>
      <geom name="root_1" type="box" pos="0.10 0.10 0.04" euler="0 0 0.78" size="0.11 0.05 0.04" material="mat_bark" contype="0" conaffinity="0"/>
      <geom name="root_2" type="box" pos="-0.10 0.10 0.04" euler="0 0 -0.78" size="0.11 0.05 0.04" material="mat_bark" contype="0" conaffinity="0"/>
      <geom name="root_3" type="box" pos="-0.10 -0.10 0.04" euler="0 0 0.78" size="0.11 0.05 0.04" material="mat_bark" contype="0" conaffinity="0"/>
      <geom name="canopy_main" type="ellipsoid" pos="0 0 0.98" size="0.38 0.36 0.28" material="mat_leaf" contype="0" conaffinity="0"/>
      <geom name="canopy_l" type="sphere" pos="-0.18 0.22 0.88" size="0.24" material="mat_leaf" contype="0" conaffinity="0"/>
      <geom name="canopy_r" type="sphere" pos="0.14 -0.22 0.90" size="0.24" material="mat_leaf" contype="0" conaffinity="0"/>
      <geom name="canopy_top" type="sphere" pos="-0.02 0.02 1.18" size="0.20" material="mat_leaf" contype="0" conaffinity="0"/>
      <body name="tree_strike_pad" pos="0.20 0.0 0.34">
        <joint name="tree_slide" type="slide" axis="-1 0 0" range="0.0 0.026" stiffness="220" damping="10"/>
        <geom name="strike_plate" type="box" size="0.025 0.075 0.075" mass="0.18" rgba="0.86 0.66 0.34 1"
              friction="0.6 0.005 0.001"/>
        <geom name="strike_bullseye" type="cylinder" pos="0.026 0 0" euler="0 1.5708 0" size="0.042 0.003"
              mass="0" rgba="0.84 0.24 0.18 1" contype="0" conaffinity="0"/>
      </body>
    </body>

    <!-- Stump wood rack (West, south of tree) -->
    <geom name="stump_base" type="box" pos="{STUMP_X} -0.42 {STUMP_Z * 0.5 - 0.01:.4f}"
          size="0.12 0.32 {STUMP_Z * 0.5 - 0.01:.4f}" material="mat_bark"/>
    <geom name="stump_top" type="box" pos="{STUMP_X} -0.42 {STUMP_Z - 0.01:.4f}"
          size="0.14 0.34 0.01" material="mat_wood" friction="1.1 0.005 0.001"/>
    <geom name="stump_trim" type="box" pos="{STUMP_X} -0.42 {STUMP_Z - 0.025:.4f}" size="0.148 0.348 0.008" rgba="0.38 0.24 0.14 1" contype="0" conaffinity="0"/>

    <!-- Meadow foraging patch (South) with timber border -->
    <geom name="meadow_patch" type="box" pos="-0.26 -1.10 {MEADOW_Z * 0.5:.4f}"
          size="0.48 0.16 {MEADOW_Z * 0.5:.4f}" rgba="0.44 0.62 0.30 1" friction="1.1 0.005 0.001"/>
    <geom name="meadow_rim_n" type="box" pos="-0.26 -0.935 0.032" size="0.50 0.018 0.032" material="mat_bark" contype="0" conaffinity="0"/>
    <geom name="meadow_rim_s" type="box" pos="-0.26 -1.265 0.032" size="0.50 0.018 0.032" material="mat_bark" contype="0" conaffinity="0"/>

    <!-- Sandstone flagstone patio mat (South-East) with corner planters & lantern -->
    <geom name="patio_mat" type="box" pos="{px:.4f} {py:.4f} {PATIO_Z * 0.5:.4f}"
          size="{phx} {phy} {PATIO_Z * 0.5:.4f}" material="mat_stone" friction="1.1 0.005 0.001"/>
    <geom name="patio_trim" type="box" pos="{px:.4f} {py:.4f} {PATIO_Z + 0.001:.4f}"
          size="{phx - 0.035:.4f} {phy - 0.035:.4f} 0.002" rgba="0.86 0.80 0.70 0.45" contype="0" conaffinity="0"/>
    <geom name="planter_ne" type="cylinder" pos="1.78 -0.32 0.08" size="0.085 0.08" rgba="0.74 0.36 0.22 1" contype="0" conaffinity="0"/>
    <geom name="planter_ne_l" type="sphere" pos="1.78 -0.32 0.20" size="0.09" material="mat_leaf" contype="0" conaffinity="0"/>
    <geom name="lantern_post" type="cylinder" pos="1.78 -1.04 0.18" size="0.024 0.18" material="mat_bark" contype="0" conaffinity="0"/>
    <geom name="lantern_glow" type="box" pos="1.78 -1.04 0.39" size="0.042 0.042 0.048" rgba="1.0 0.88 0.58 1" contype="0" conaffinity="0"/>
    <geom name="lantern_cap" type="box" pos="1.78 -1.04 0.455" size="0.068 0.068 0.016" rgba="0.30 0.22 0.14 1" contype="0" conaffinity="0"/>

    <!-- Wheeled gripper robot ("acbot") -->
    <body name="acbot" pos="0.0 0.0 0.0">
      <joint name="base_x" type="slide" axis="1 0 0" range="-1.55 1.55" damping="40"/>
      <joint name="base_y" type="slide" axis="0 1 0" range="-1.30 1.25" damping="40"/>
      <joint name="base_yaw" type="hinge" axis="0 0 1" limited="false" damping="12"/>
      <geom name="chassis" type="box" pos="0 0 0.16" size="0.18 0.17 0.12" mass="15.0" material="mat_robot"/>
      <geom name="chassis_stripe" type="box" pos="0 0 0.22" size="0.184 0.174 0.022" material="mat_robot_trim" contype="0" conaffinity="0"/>
      <geom name="wheel_fl" type="cylinder" pos="0.11 0.16 0.05" quat="0.7071 0.7071 0 0" size="0.05 0.02" rgba="0.14 0.14 0.15 1" contype="0" conaffinity="0"/>
      <geom name="wheel_fr" type="cylinder" pos="0.11 -0.16 0.05" quat="0.7071 0.7071 0 0" size="0.05 0.02" rgba="0.14 0.14 0.15 1" contype="0" conaffinity="0"/>
      <geom name="wheel_bl" type="cylinder" pos="-0.11 0.16 0.05" quat="0.7071 0.7071 0 0" size="0.05 0.02" rgba="0.14 0.14 0.15 1" contype="0" conaffinity="0"/>
      <geom name="wheel_br" type="cylinder" pos="-0.11 -0.16 0.05" quat="0.7071 0.7071 0 0" size="0.05 0.02" rgba="0.14 0.14 0.15 1" contype="0" conaffinity="0"/>
      <geom name="mast" type="box" pos="0.06 0 0.42" size="0.030 0.034 0.20" material="mat_metal" contype="0" conaffinity="0"/>
      <camera name="head_cam" pos="-0.02 0 0.65" xyaxes="0 -1 0 0.56 0 0.83" fovy="58"/>

      <body name="lift_carriage" pos="0.06 0 {WRIST_BASE_Z:.4f}" gravcomp="1">
        <joint name="lift_z" type="slide" axis="0 0 1" range="{LIFT_MIN} {LIFT_MAX}" damping="18"/>
        <geom name="carriage" type="box" pos="0.04 0 0" size="0.045 0.05 0.030" mass="1.5" material="mat_metal" contype="0" conaffinity="0"/>

        <body name="reach_boom" pos="0.14 0 0" gravcomp="1">
          <joint name="reach_x" type="slide" axis="1 0 0" range="{REACH_MIN} {REACH_MAX}" damping="12"/>
          <geom name="boom" type="box" pos="-0.11 0 0" size="0.12 0.022 0.018" mass="0.8" material="mat_metal" contype="0" conaffinity="0"/>

          <body name="wrist_body" pos="0 0 0" gravcomp="1">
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
    <exclude body1="craft_base" body2="craft_plunger"/>
    <exclude body1="tree_trunk" body2="tree_strike_pad"/>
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
    <position name="act_lf" joint="left_finger" kp="900" kv="40" forcerange="-45 45"/>
    <position name="act_rf" joint="right_finger" kp="900" kv="40" forcerange="-45 45"/>
  </actuator>
</mujoco>
"""


class IslandWorld:
    def __init__(self, seed: int, rules_off: Iterable[str] = (), timestep: float = STEP_S, recorder=None):
        self.seed = seed
        self.layout = make_layout(seed)
        self.game = Game(off=rules_off)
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
        self.item_names = list(FORAGE_NAMES) + list(WOOD_NAMES) + ["flimsy_axe", "wooden_chair"]
        self._init_ids()
        self._init_cmd_from_qpos()
        mujoco.mj_forward(self.model, self.data)

        self.craft_held = Held(start_s=0.06, end_s=0.08)
        self.tree_held = Held(start_s=0.05, end_s=0.08)
        self.patio_held = Held(start_s=self.game.number["settle_s"], end_s=0.10)
        self._last_record_t = -1.0
        self._renderer = None

    def _init_ids(self) -> None:
        names = (
            "base_x", "base_y", "base_yaw", "lift_z", "reach_x",
            "left_finger", "right_finger", "craft_slide", "tree_slide",
        )
        self.j_ids = {n: mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, n) for n in names}
        self.q_adr = {k: int(self.model.jnt_qposadr[v]) for k, v in self.j_ids.items()}
        self.item_bodies = {
            n: mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, n)
            for n in self.item_names
        }

    def _init_cmd_from_qpos(self) -> None:
        rx, ry, ryaw = self.layout["robot"]
        self.data.qpos[self.q_adr["base_x"]] = rx
        self.data.qpos[self.q_adr["base_y"]] = ry
        self.data.qpos[self.q_adr["base_yaw"]] = ryaw
        self.data.qpos[self.q_adr["lift_z"]] = CARRY_Z - WRIST_BASE_Z
        self.data.qpos[self.q_adr["reach_x"]] = 0.0
        self.data.qpos[self.q_adr["left_finger"]] = FINGER_OPEN
        self.data.qpos[self.q_adr["right_finger"]] = FINGER_OPEN
        self.ctrl_cmd[:] = [rx, ry, ryaw, CARRY_Z - WRIST_BASE_Z, 0.0, FINGER_OPEN, FINGER_OPEN]
        self.data.ctrl[:] = self.ctrl_cmd

    def joint(self, name: str) -> float:
        return float(self.data.qpos[self.q_adr[name]])

    def item_pos(self, name: str) -> Tuple[float, float, float]:
        p = self.data.xpos[self.item_bodies[name]]
        return float(p[0]), float(p[1]), float(p[2])

    def start_state(self) -> dict:
        return {
            "robot": [round(self.joint("base_x"), 3), round(self.joint("base_y"), 3), round(self.joint("base_yaw"), 3)],
            "items": {n: [round(v, 3) for v in self.item_pos(n)] for n in sorted(self.item_names)},
            "axe_pad_slots": {k: [round(v, 3) for v in p] for k, p in sorted(self.layout["axe_pad_slots"].items())},
            "wood_pad_slots": {k: [round(v, 3) for v in p] for k, p in sorted(self.layout["wood_pad_slots"].items())},
            "craft_btn": [round(v, 3) for v in self.layout["craft_btn"]],
            "patio_xy": [round(v, 3) for v in self.layout["patio_xy"]],
        }

    def _gripper_xy(self) -> Tuple[float, float]:
        rx, ry, ryaw = self.joint("base_x"), self.joint("base_y"), self.joint("base_yaw")
        off = GRIP_BASE_OFFSET_X + self.joint("reach_x")
        return rx + off * math.cos(ryaw), ry + off * math.sin(ryaw)

    def _holding_axe(self) -> bool:
        ax, ay, az = self.item_pos("flimsy_axe")
        gx, gy = self._gripper_xy()
        return (
            math.hypot(ax - gx, ay - gy) <= 0.10
            and az >= 0.22
            and self.joint("left_finger") <= ITEM_DIMS["flimsy_axe"][1] + 0.005
        )

    def _pad_items(self, names: Tuple[str, ...], center_xy: Tuple[float, float], half_xy: Tuple[float, float]) -> List[str]:
        present: List[str] = []
        gx, gy = self._gripper_xy()
        for name in names:
            px, py, pz = self.item_pos(name)
            near_grip = math.hypot(px - gx, py - gy) <= 0.10
            released = (not near_grip) or (self.joint("left_finger") > max(ITEM_DIMS[name][0], ITEM_DIMS[name][1]) + 0.004)
            if (
                released
                and inside_xy((px, py), center_xy, half_xy)
                and BENCH_Z - 0.02 <= pz <= BENCH_Z + ITEM_DIMS[name][2] + 0.03
            ):
                present.append(name)
        return present

    def step_ctrl(self, target_x, target_y, target_yaw, target_z, target_reach, target_finger):
        tx = _slew(self.ctrl_cmd[0], target_x, MAX_VX, self.dt)
        ty = _slew(self.ctrl_cmd[1], target_y, MAX_VX, self.dt)
        dyaw = _wrap_angle(target_yaw - self.ctrl_cmd[2])
        tyaw = self.ctrl_cmd[2] + max(-MAX_YAW * self.dt, min(MAX_YAW * self.dt, dyaw))
        t_lift = max(LIFT_MIN, min(LIFT_MAX, target_z - WRIST_BASE_Z))
        lift = _slew(self.ctrl_cmd[3], t_lift, MAX_LIFT, self.dt)
        reach = _slew(self.ctrl_cmd[4], max(REACH_MIN, min(REACH_MAX, target_reach)), MAX_REACH, self.dt)
        finger = _slew(self.ctrl_cmd[5], max(0.0, min(0.055, target_finger)), MAX_FINGER, self.dt)
        self.ctrl_cmd[:] = [tx, ty, tyaw, lift, reach, finger, finger]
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

        # 1. Craft button press detector.
        craft_ev = self.craft_held.step(self.dt, self.joint("craft_slide") <= -self.game.number["button_press_m"])
        if craft_ev == "began":
            axe_pad = self._pad_items(FORAGE_NAMES, AXE_PAD_CENTER, AXE_PAD_HALF)
            wood_pad = self._pad_items(WOOD_NAMES, WOOD_PAD_CENTER, WOOD_PAD_HALF)
            self.game.happen("craft_pressed", axe_pad=axe_pad, wood_pad=wood_pad)
            if self.game.over:
                return

        # 2. Tree strike pad detector.
        tree_ev = self.tree_held.step(self.dt, self.joint("tree_slide") >= self.game.number["tree_strike_m"])
        if tree_ev == "began":
            self.game.happen("tree_struck", holding_axe=self._holding_axe())

        # 3. Patio delivery detector for wooden_chair.
        cx, cy, cz = self.item_pos("wooden_chair")
        gx, gy = self._gripper_xy()
        near_grip = math.hypot(cx - gx, cy - gy) <= 0.12
        released = (not near_grip) or (self.joint("left_finger") > ITEM_DIMS["wooden_chair"][1] + 0.004)
        on_patio = (
            released
            and inside_xy((cx, cy), tuple(self.layout["patio_xy"]), PATIO_HALF)
            and cz <= PATIO_Z + ITEM_DIMS["wooden_chair"][2] + 0.03
        )
        if self.patio_held.step(self.dt, on_patio) == "began":
            self.game.happen("chair_on_patio")

    # ---------- Shared physical skills ----------

    def _move_until(
        self, tx, ty, yaw, z, reach, finger,
        tol_xy=0.018, tol_z=0.008, tol_reach=0.010, tol_finger=0.006,
        hold_steps=2, max_steps=900,
    ) -> Generator[None, None, None]:
        done = 0
        for _ in range(max_steps):
            if self.game.over:
                return
            self.step_ctrl(tx, ty, yaw, z, reach, finger)
            yield
            ok = (
                abs(self.joint("base_x") - tx) <= tol_xy
                and abs(self.joint("base_y") - ty) <= tol_xy
                and abs(_wrap_angle(self.joint("base_yaw") - yaw)) <= 0.06
                and abs(self.joint("lift_z") + WRIST_BASE_Z - z) <= tol_z
                and abs(self.joint("reach_x") - reach) <= tol_reach
                and abs(self.joint("left_finger") - finger) <= tol_finger
            )
            done = done + 1 if ok else 0
            if done >= hold_steps:
                return

    def wait_s(self, seconds: float, label: str = "wait") -> Generator[None, None, None]:
        self.active_action = label
        cur = self.ctrl_cmd
        for _ in range(max(1, round(seconds / self.dt))):
            if self.game.over:
                return
            self.step_ctrl(cur[0], cur[1], cur[2], cur[3] + WRIST_BASE_Z, cur[4], cur[5])
            yield

    def _stand_for(self, tx: float, ty: float, side: str) -> Tuple[float, float, float, float]:
        if side == "north":  # station north of robot (workbench)
            sx, sy, yaw = tx, ty - 0.46, math.pi * 0.5
        elif side == "south":  # station south of robot (meadow foraging)
            sx, sy, yaw = tx, ty + 0.46, -math.pi * 0.5
        elif side == "west":  # station west of robot (stump rack / tree)
            sx, sy, yaw = tx + 0.46, ty, math.pi
        else:  # "east": station east of robot (patio)
            sx, sy, yaw = tx - 0.46, ty, 0.0
        dist = math.hypot(tx - sx, ty - sy)
        reach = max(REACH_MIN, min(REACH_MAX, dist - GRIP_BASE_OFFSET_X))
        return sx, sy, yaw, reach

    def drive_to(self, x: float, y: float, yaw: float) -> Generator[None, None, None]:
        """Routes between stations through the open clearing center (0, 0) when switching quadrants."""
        self.active_action = "drive"
        finger = self.ctrl_cmd[5]
        cx, cy = self.joint("base_x"), self.joint("base_y")
        if self.joint("reach_x") >= 0.015 or abs(self.joint("lift_z") + WRIST_BASE_Z - CARRY_Z) >= 0.025:
            yield from self._move_until(
                self.ctrl_cmd[0], self.ctrl_cmd[1], self.ctrl_cmd[2],
                CARRY_Z, 0.0, finger, tol_xy=0.05, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=2,
            )
            cx, cy = self.joint("base_x"), self.joint("base_y")

        same_band = abs(cx - x) < 0.90 and abs(cy - y) < 0.35
        if not same_band and math.hypot(cx - x, cy - y) > 0.70 and math.hypot(cx, cy) > 0.35 and math.hypot(x, y) > 0.35:
            yield from self._move_until(
                0.0, 0.0, yaw, CARRY_Z, 0.0, finger,
                tol_xy=0.08, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=1,
            )

        yield from self._move_until(
            x, y, yaw, CARRY_Z, 0.0, finger,
            tol_xy=0.02, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=2,
        )

    def pick_item(self, name: str, side: str) -> Generator[None, None, None]:
        self.active_action = f"grasp:{name}"
        ix, iy, iz = self.item_pos(name)
        sx, sy, yaw, reach = self._stand_for(ix, iy, side)
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, iz + 0.070, reach, FINGER_OPEN, tol_z=0.008, tol_reach=0.008, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, iz, reach, FINGER_OPEN, tol_z=0.005, tol_reach=0.006, hold_steps=3)
        self.active_action = f"close:{name}"
        for _ in range(28):
            if self.game.over:
                return
            self.step_ctrl(sx, sy, yaw, iz, reach, FINGER_CLOSE)
            yield
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, FINGER_CLOSE, tol_finger=0.04, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, FINGER_CLOSE, tol_finger=0.04, hold_steps=2)

    def place_on_bench(self, name: str, tx: float, ty: float) -> Generator[None, None, None]:
        self.active_action = f"place:{name}"
        tz = BENCH_Z + ITEM_DIMS[name][2]
        sx, sy, yaw, reach = self._stand_for(tx, ty, "north")
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, FINGER_CLOSE, tol_finger=0.04, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, tz + 0.008, reach, FINGER_CLOSE, tol_z=0.008, tol_finger=0.04, hold_steps=3)
        for _ in range(18):
            if self.game.over:
                return
            self.step_ctrl(sx, sy, yaw, tz + 0.008, reach, FINGER_OPEN)
            yield
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, FINGER_OPEN, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, FINGER_OPEN, hold_steps=2)

    def place_on_patio(self, name: str) -> Generator[None, None, None]:
        self.active_action = f"place:{name}"
        tx, ty = self.layout["patio_xy"]
        tz = PATIO_Z + ITEM_DIMS[name][2]
        sx, sy, yaw, reach = self._stand_for(tx, ty, "east")
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, 0.18, reach, FINGER_CLOSE, tol_finger=0.04, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, tz + 0.008, reach, FINGER_CLOSE, tol_z=0.008, tol_finger=0.04, hold_steps=3)
        for _ in range(24):
            if self.game.over:
                return
            self.step_ctrl(sx, sy, yaw, tz + 0.008, reach, FINGER_OPEN)
            yield
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, FINGER_OPEN, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, FINGER_OPEN, hold_steps=2)

    def press_craft_button(self) -> Generator[None, None, None]:
        self.active_action = "press_craft"
        bx, by = self.layout["craft_btn"]
        sx, sy, yaw, reach = self._stand_for(bx, by, "north")
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, BENCH_Z + 0.120, reach, FINGER_PLUNGER, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, BENCH_Z + 0.054, reach, FINGER_PLUNGER, tol_z=0.012, hold_steps=10, max_steps=300)
        yield from self.wait_s(0.14, label="press_craft")
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, FINGER_OPEN, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, FINGER_OPEN, hold_steps=2)

    def chop_tree(self, strikes: int = 3) -> Generator[None, None, None]:
        self.active_action = "chop_tree"
        tx, ty = self.layout["tree_xy"]
        sx, sy, yaw = tx + 0.66, ty, math.pi  # (-0.96, 0.32, pi)
        finger = FINGER_CLOSE if self._holding_axe() else FINGER_OPEN
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, 0.34, 0.02, finger, tol_z=0.015, tol_reach=0.015, tol_finger=0.04, hold_steps=2)
        for _ in range(strikes):
            if self.game.over:
                return
            self.active_action = "chop_tree"
            yield from self._move_until(
                sx, sy, yaw, 0.34, 0.185, finger,
                tol_z=0.018, tol_reach=0.045, tol_finger=0.04, hold_steps=10, max_steps=240,
            )
            yield from self.wait_s(0.08, label="chop_tree")
            yield from self._move_until(
                sx, sy, yaw, 0.34, 0.02, finger,
                tol_z=0.018, tol_reach=0.015, tol_finger=0.04, hold_steps=6, max_steps=200,
            )
            yield from self.wait_s(0.10, label="chop_tree")
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, finger, tol_finger=0.04, hold_steps=2)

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
            "q": [round(self.joint(k), 4) for k in ("base_x", "base_y", "base_yaw", "lift_z", "reach_x", "left_finger", "craft_slide", "tree_slide")],
            "axe_crafted": self.game.axe_crafted,
            "wood_harvested": self.game.wood_harvested,
            "chair_crafted": self.game.chair_crafted,
            "chair_delivered": self.game.chair_delivered,
            "items": {n: [round(float(v), 4) for v in self.item_pos(n)] for n in self.item_names},
            "score": self.game.score,
            "benchmark_score": self.game.benchmark_score,
        }
