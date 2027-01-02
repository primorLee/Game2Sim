"""MuJoCo island clearing world for Animal Crossing: New Horizons DIY bench task using Hello Robot Stretch 3."""

import math
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Generator, Iterable, List, Tuple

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
SUBSTEPS = 5  # 100 Hz control updates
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
# 0.026 gives ~0.12 m inner fingertip gap; rubber_tip boxes span +/-0.020 m vertically around link_grasp_center.
FINGER_OPEN = 0.026
FINGER_CLOSE = -0.015
FINGER_PLUNGER = -0.020
CARRY_Z = 0.800
STRIKE_Z = 0.580
HEAD_PAN_WORK = -1.5708
HEAD_TILT_WORK = -0.82

MAX_VX = 1.15
MAX_YAW = 3.0
MAX_LIFT = 0.65
MAX_REACH = 0.80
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


def _item_visual(name: str, hx: float, hy: float, hz: float) -> str:
    if name.startswith("branch"):
        return (
            f'<geom name="{name}_twig" type="cylinder" pos="0 0 -0.002" euler="0 1.5708 0.10" size="0.009 {hx * 1.18:.4f}" material="mat_bark" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="{name}_fork" type="cylinder" pos="0.014 0.014 0.002" euler="0 1.45 0.72" size="0.006 0.022" material="mat_bark" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="{name}_stub" type="cylinder" pos="-0.018 -0.010 0.001" euler="0 1.50 -0.62" size="0.005 0.014" rgba="0.44 0.28 0.16 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="{name}_bud" type="ellipsoid" pos="0.028 0.026 0.006" euler="0 0.3 0.6" size="0.012 0.006 0.003" rgba="0.28 0.66 0.22 1" contype="0" conaffinity="0" mass="0" group="2"/>'
        )
    if name == "stone_1":
        return (
            f'<geom name="{name}_lobe1" type="ellipsoid" pos="0 0 -0.001" size="{hx} {hy * 0.90:.4f} {hz * 0.92:.4f}" rgba="0.50 0.52 0.54 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="{name}_lobe2" type="ellipsoid" pos="0.010 -0.008 0.002" euler="0.1 0.2 0.5" size="{hx * 0.72:.4f} {hy * 0.66:.4f} {hz * 0.78:.4f}" rgba="0.60 0.61 0.62 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="{name}_lobe3" type="ellipsoid" pos="-0.012 0.008 -0.002" euler="0 -0.15 -0.4" size="{hx * 0.64:.4f} {hy * 0.60:.4f} {hz * 0.70:.4f}" rgba="0.42 0.44 0.46 1" contype="0" conaffinity="0" mass="0" group="2"/>'
        )
    if name.startswith("wood_"):
        return (
            f'<geom name="{name}_bark" type="cylinder" pos="0 0 0" euler="0 1.5708 0" size="{hz * 0.96:.4f} {hx * 0.96:.4f}" material="mat_bark" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="{name}_end_p" type="cylinder" pos="{hx * 0.94:.4f} 0 0" euler="0 1.5708 0" size="{hz * 0.76:.4f} 0.003" rgba="0.84 0.68 0.46 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="{name}_ring_p" type="cylinder" pos="{hx * 0.98:.4f} 0 0" euler="0 1.5708 0" size="{hz * 0.40:.4f} 0.002" rgba="0.62 0.42 0.22 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="{name}_end_n" type="cylinder" pos="{-hx * 0.94:.4f} 0 0" euler="0 1.5708 0" size="{hz * 0.76:.4f} 0.003" rgba="0.84 0.68 0.46 1" contype="0" conaffinity="0" mass="0" group="2"/>'
        )
    if name == "flimsy_axe":
        return (
            f'<geom name="{name}_shaft" type="cylinder" pos="0.006 0 -0.001" euler="0 1.5708 0" size="0.009 0.036" rgba="0.62 0.40 0.20 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="{name}_head" type="box" pos="-0.022 0 0.004" size="0.015 0.026 0.013" rgba="0.52 0.56 0.60 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="{name}_edge" type="box" pos="-0.035 0 0.004" size="0.004 0.024 0.011" rgba="0.78 0.80 0.82 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="{name}_lash1" type="box" pos="-0.011 0 0.003" euler="0.35 0 0" size="0.008 0.016 0.014" rgba="0.86 0.72 0.46 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="{name}_lash2" type="box" pos="-0.011 0 0.003" euler="-0.35 0 0" size="0.008 0.016 0.014" rgba="0.78 0.62 0.36 1" contype="0" conaffinity="0" mass="0" group="2"/>'
        )
    # wooden_chair (4 grounded legs + plank seat + twin rails + slatted backrest)
    return (
        f'<geom name="{name}_seat" type="box" pos="0 0 -0.002" size="{hx * 0.94:.4f} {hy * 0.94:.4f} 0.007" rgba="0.72 0.48 0.24 1" contype="0" conaffinity="0" mass="0" group="2"/>'
        f'<geom name="{name}_post_l" type="box" pos="{-hx * 0.72:.4f} {hy * 0.72:.4f} 0.020" size="0.006 0.006 0.024" rgba="0.58 0.36 0.18 1" contype="0" conaffinity="0" mass="0" group="2"/>'
        f'<geom name="{name}_post_r" type="box" pos="{-hx * 0.72:.4f} {-hy * 0.72:.4f} 0.020" size="0.006 0.006 0.024" rgba="0.58 0.36 0.18 1" contype="0" conaffinity="0" mass="0" group="2"/>'
        f'<geom name="{name}_slat1" type="box" pos="{-hx * 0.72:.4f} 0 0.022" size="0.005 {hy * 0.70:.4f} 0.006" rgba="0.68 0.44 0.22 1" contype="0" conaffinity="0" mass="0" group="2"/>'
        f'<geom name="{name}_slat2" type="box" pos="{-hx * 0.72:.4f} 0 0.038" size="0.005 {hy * 0.70:.4f} 0.006" rgba="0.68 0.44 0.22 1" contype="0" conaffinity="0" mass="0" group="2"/>'
        f'<geom name="{name}_fl" type="box" pos="{hx * 0.68:.4f} {hy * 0.68:.4f} -0.015" size="0.006 0.006 0.009" rgba="0.52 0.34 0.16 1" contype="0" conaffinity="0" mass="0" group="2"/>'
        f'<geom name="{name}_fr" type="box" pos="{hx * 0.68:.4f} {-hy * 0.68:.4f} -0.015" size="0.006 0.006 0.009" rgba="0.52 0.34 0.16 1" contype="0" conaffinity="0" mass="0" group="2"/>'
        f'<geom name="{name}_bl" type="box" pos="{-hx * 0.68:.4f} {hy * 0.68:.4f} -0.015" size="0.006 0.006 0.009" rgba="0.52 0.34 0.16 1" contype="0" conaffinity="0" mass="0" group="2"/>'
        f'<geom name="{name}_br" type="box" pos="{-hx * 0.68:.4f} {-hy * 0.68:.4f} -0.015" size="0.006 0.006 0.009" rgba="0.52 0.34 0.16 1" contype="0" conaffinity="0" mass="0" group="2"/>'
    )


def _scene_fragment(layout: dict) -> Tuple[str, str, str]:
    cbx, cby = layout["craft_btn"]
    tx, ty = layout["tree_xy"]
    px, py = layout["patio_xy"]
    apx, apy = AXE_PAD_CENTER
    ahx, ahy = AXE_PAD_HALF
    wpx, wpy = WOOD_PAD_CENTER
    whx, why = WOOD_PAD_HALF
    phx, phy = PATIO_HALF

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
            friction="1.2 0.005 0.001" solref="0.004 1" group="3" rgba="0 0 0 0"/>
      {vis}
    </body>"""
        )

    decor_geoms: List[str] = []
    # Solid cedar fence posts along all 4 perimeter sides (zero shadow acne / clear spacing)
    for k, fx_p in enumerate((-1.80, -1.08, -0.36, 0.36, 1.08, 1.80)):
        decor_geoms.append(
            f'<geom name="fpost_n_{k}" type="box" pos="{fx_p:.2f} 1.80 0.44" size="0.052 0.052 0.44" material="mat_fence"/>'
            f'<geom name="fcap_n_{k}" type="box" pos="{fx_p:.2f} 1.80 0.895" size="0.064 0.064 0.016" rgba="0.62 0.44 0.24 1" contype="0" conaffinity="0" group="2"/>'
            f'<geom name="fpost_s_{k}" type="box" pos="{fx_p:.2f} -1.75 0.22" size="0.052 0.052 0.22" material="mat_fence"/>'
            f'<geom name="fcap_s_{k}" type="box" pos="{fx_p:.2f} -1.75 0.455" size="0.064 0.064 0.015" rgba="0.62 0.44 0.24 1" contype="0" conaffinity="0" group="2"/>'
        )
    for k, fy_p in enumerate((-1.40, -0.70, 0.0, 0.70, 1.40)):
        decor_geoms.append(
            f'<geom name="fpost_w_{k}" type="box" pos="-2.15 {fy_p:.2f} 0.44" size="0.052 0.052 0.44" material="mat_fence"/>'
            f'<geom name="fpost_e_{k}" type="box" pos="2.15 {fy_p:.2f} 0.44" size="0.052 0.052 0.44" material="mat_fence"/>'
        )
    # Wildflowers and stepping stones in the sunny meadow
    for k, (fx_p, fy_p, col) in enumerate((
        (-1.05, 1.38, "0.96 0.84 0.22 1"), (-0.98, 1.24, "0.96 0.96 0.94 1"),
        (1.66, 1.22, "0.94 0.44 0.56 1"), (1.76, 1.02, "0.96 0.84 0.22 1"),
        (1.78, 0.34, "0.96 0.96 0.94 1"), (1.68, 0.16, "0.94 0.44 0.56 1"),
        (-1.02, -1.28, "0.96 0.84 0.22 1"), (0.58, -1.28, "0.96 0.96 0.94 1"),
        (0.76, -1.18, "0.94 0.44 0.56 1"), (-1.45, -1.24, "0.96 0.96 0.94 1"),
    )):
        decor_geoms.append(
            f'<geom name="fl_s_{k}" type="cylinder" pos="{fx_p:.2f} {fy_p:.2f} 0.032" size="0.008 0.032" rgba="0.24 0.56 0.22 1" contype="0" conaffinity="0" group="2"/>'
            f'<geom name="fl_p_{k}" type="ellipsoid" pos="{fx_p:.2f} {fy_p:.2f} 0.068" size="0.028 0.024 0.018" rgba="{col}" contype="0" conaffinity="0" group="2"/>'
        )
    for k, (sx_p, sy_p) in enumerate(((-0.55, 0.28), (-0.20, 0.16), (0.18, 0.02), (0.54, -0.22), (0.86, -0.44))):
        decor_geoms.append(
            f'<geom name="path_st_{k}" type="cylinder" pos="{sx_p:.2f} {sy_p:.2f} 0.004" size="{0.10 + (k % 2) * 0.015:.3f} 0.004" material="mat_stone" contype="0" conaffinity="0" group="2"/>'
        )

    assets_xml = """
    <texture name="tex_sky" type="skybox" builtin="gradient" rgb1="0.46 0.76 0.96" rgb2="0.88 0.94 0.98" width="512" height="512"/>
    <texture name="tex_grass" type="2d" file="island_grass.png"/>
    <material name="mat_grass" texture="tex_grass" texrepeat="9 8" roughness="0.96" specular="0.02"/>
    <material name="mat_meadow" texture="tex_grass" texrepeat="3 1" roughness="0.96" specular="0.02"/>
    <texture name="tex_fence" type="2d" file="cedar_fence.png"/>
    <material name="mat_fence" texture="tex_fence" texrepeat="4 1" roughness="0.84" specular="0.04"/>
    <texture name="tex_bench" type="2d" file="workbench_wood.png"/>
    <material name="mat_wood" texture="tex_bench" texrepeat="2 1" roughness="0.72" specular="0.08"/>
    <texture name="tex_bark" type="2d" file="tree_bark.png"/>
    <material name="mat_bark" texture="tex_bark" texrepeat="2 2" roughness="0.90" specular="0.04"/>
    <texture name="tex_leaf" type="2d" file="leaf_canopy.png"/>
    <material name="mat_leaf" texture="tex_leaf" texrepeat="2 2" roughness="0.88" specular="0.04"/>
    <texture name="tex_stone" type="2d" file="flagstone.png"/>
    <material name="mat_stone" texture="tex_stone" texrepeat="2 2" roughness="0.88" specular="0.03"/>
    <texture name="tex_sand" type="2d" file="sand_beach.png"/>
    <material name="mat_sand" texture="tex_sand" texrepeat="8 3" roughness="0.96" specular="0.02"/>
    <material name="mat_metal" rgba="0.68 0.71 0.74 1" roughness="0.28" specular="0.58"/>
    <material name="mat_brass" rgba="0.88 0.70 0.20 1" roughness="0.22" specular="0.74"/>
    """

    worldbody_xml = f"""
    <light name="sun_key" directional="true" pos="2.2 -1.9 4.5" dir="-0.40 0.36 -0.84" diffuse="0.78 0.75 0.68"
           specular="0.14 0.13 0.11" castshadow="true"/>
    <light name="sky_fill" directional="true" pos="-1.8 1.5 3.4" dir="0.32 -0.22 -0.92" diffuse="0.24 0.29 0.36"
           specular="0.04 0.04 0.04" castshadow="false"/>

    <camera name="overview_cam" pos="0.06 -3.82 3.55" xyaxes="1 0 0 0 0.68 0.73" fovy="50"/>
    <camera name="closeup_cam" pos="0.18 -0.02 1.12" xyaxes="1 0 0 0 0.44 0.90" fovy="62"/>
    <camera name="work_cam" pos="-0.22 -0.68 1.48" xyaxes="0.82 0.57 0 -0.22 0.32 0.92" fovy="50"/>

    <geom name="ground" type="plane" size="16.0 16.0 0.05" material="mat_grass" friction="1.0 0.005 0.001"/>

    <!-- Beach sand strip and turquoise ocean shoreline visible outside south & north backdrop -->
    <geom name="beach_s" type="box" pos="0.0 -2.65 0.010" size="10.0 0.85 0.005" material="mat_sand" contype="0" conaffinity="0" group="2"/>
    <geom name="ocean_s" type="box" pos="0.0 -5.20 0.006" size="12.0 1.72 0.003" rgba="0.14 0.48 0.60 1" contype="0" conaffinity="0" group="2"/>
    <geom name="foam_s" type="box" pos="0.0 -3.48 0.018" size="10.5 0.06 0.002" rgba="0.92 0.96 0.98 0.85" contype="0" conaffinity="0" group="2"/>
    <geom name="beach_n" type="box" pos="0.0 2.75 0.010" size="10.0 0.90 0.005" material="mat_sand" contype="0" conaffinity="0" group="2"/>
    <geom name="ocean_n" type="box" pos="0.0 5.40 0.006" size="12.0 1.78 0.003" rgba="0.14 0.48 0.60 1" contype="0" conaffinity="0" group="2"/>

    <!-- Spaced cedar split-rail perimeter fence (solid rails + posts, low south rail for clear framing) -->
    <geom name="wall_west_b" type="box" pos="-2.15 0.025 0.24" size="0.036 1.82 0.055" material="mat_fence"/>
    <geom name="wall_west_t" type="box" pos="-2.15 0.025 0.62" size="0.036 1.82 0.065" material="mat_fence"/>
    <geom name="wall_east_b" type="box" pos="2.15 0.025 0.24" size="0.036 1.82 0.055" material="mat_fence"/>
    <geom name="wall_east_t" type="box" pos="2.15 0.025 0.62" size="0.036 1.82 0.065" material="mat_fence"/>
    <geom name="wall_north_b" type="box" pos="0.0 1.80 0.24" size="2.20 0.036 0.055" material="mat_fence"/>
    <geom name="wall_north_t" type="box" pos="0.0 1.80 0.62" size="2.20 0.036 0.065" material="mat_fence"/>
    <geom name="wall_south" type="box" pos="0.0 -1.75 0.22" size="2.20 0.036 0.055" material="mat_fence"/>
    {"".join(decor_geoms)}

    <!-- DIY Workbench (North) with pegboard backboard, vise, hanging tools, and recipe mats -->
    <geom name="bench_base" type="box" pos="0.22 {BENCH_Y} {BENCH_Z * 0.5 - 0.01:.4f}"
          size="1.10 0.10 {BENCH_Z * 0.5 - 0.01:.4f}" material="mat_fence"/>
    <geom name="bench_top" type="box" pos="0.22 {BENCH_Y} {BENCH_Z - 0.01:.4f}"
          size="1.12 0.115 0.01" material="mat_wood" friction="1.1 0.005 0.001"/>
    <geom name="bench_trim_f" type="box" pos="0.22 {BENCH_Y - 0.119:.4f} {BENCH_Z - 0.024:.4f}" size="1.13 0.006 0.014" rgba="0.44 0.28 0.14 1" contype="0" conaffinity="0" group="2"/>
    <geom name="bench_vise" type="box" pos="-0.60 {BENCH_Y - 0.128:.4f} 0.36" size="0.07 0.022 0.04" rgba="0.30 0.34 0.38 1" contype="0" conaffinity="0" group="2"/>
    <geom name="bench_vise_h" type="cylinder" pos="-0.60 {BENCH_Y - 0.160:.4f} 0.36" euler="0 1.5708 0" size="0.008 0.09" material="mat_metal" contype="0" conaffinity="0" group="2"/>
    <geom name="bench_pegboard" type="box" pos="0.22 {BENCH_Y + 0.133:.4f} 0.90" size="1.08 0.018 0.34" rgba="0.72 0.56 0.38 1"/>
    <geom name="peg_frame" type="box" pos="0.22 {BENCH_Y + 0.153:.4f} 0.90" size="1.11 0.010 0.37" rgba="0.46 0.30 0.16 1" contype="0" conaffinity="0" group="2"/>
    <geom name="peg_saw_blade" type="box" pos="-0.48 {BENCH_Y + 0.110:.4f} 0.96" size="0.14 0.006 0.028" material="mat_metal" contype="0" conaffinity="0" group="2"/>
    <geom name="peg_saw_grip" type="box" pos="-0.64 {BENCH_Y + 0.110:.4f} 0.96" size="0.036 0.010 0.042" rgba="0.78 0.34 0.18 1" contype="0" conaffinity="0" group="2"/>
    <geom name="peg_bp" type="box" pos="0.16 {BENCH_Y + 0.110:.4f} 0.98" size="0.18 0.005 0.13" rgba="0.20 0.44 0.68 1" contype="0" conaffinity="0" group="2"/>
    <geom name="peg_bp_l1" type="box" pos="0.16 {BENCH_Y + 0.103:.4f} 1.01" size="0.13 0.002 0.010" rgba="0.92 0.94 0.98 1" contype="0" conaffinity="0" group="2"/>
    <geom name="peg_bp_l2" type="box" pos="0.16 {BENCH_Y + 0.103:.4f} 0.95" size="0.10 0.002 0.010" rgba="0.92 0.94 0.98 1" contype="0" conaffinity="0" group="2"/>
    <geom name="peg_mallet_h" type="cylinder" pos="0.72 {BENCH_Y + 0.110:.4f} 0.92" size="0.012 0.08" rgba="0.62 0.40 0.22 1" contype="0" conaffinity="0" group="2"/>
    <geom name="peg_mallet_hd" type="box" pos="0.72 {BENCH_Y + 0.110:.4f} 1.01" size="0.055 0.022 0.028" rgba="0.48 0.30 0.16 1" contype="0" conaffinity="0" group="2"/>
    <geom name="pad_axe_vis" type="box" pos="{apx} {apy} {BENCH_Z + 0.002:.4f}"
          size="{ahx} {min(ahy, 0.10):.3f} 0.002" rgba="0.26 0.58 0.38 0.92" contype="0" conaffinity="0" group="2"/>
    <geom name="pad_wood_vis" type="box" pos="{wpx} {wpy} {BENCH_Z + 0.002:.4f}"
          size="{whx} {min(why, 0.10):.3f} 0.002" rgba="0.78 0.56 0.26 0.92" contype="0" conaffinity="0" group="2"/>
    <geom name="rack_axe_vis" type="box" pos="-0.74 {BENCH_Y} {BENCH_Z + 0.002:.4f}"
          size="0.10 0.10 0.002" rgba="0.34 0.44 0.54 0.92" contype="0" conaffinity="0" group="2"/>
    <geom name="rack_chair_vis" type="box" pos="1.12 {BENCH_Y} {BENCH_Z + 0.002:.4f}"
          size="0.10 0.10 0.002" rgba="0.72 0.42 0.30 0.92" contype="0" conaffinity="0" group="2"/>

    <!-- Spring-loaded DIY craft button -->
    <body name="craft_base" pos="{cbx:.4f} {cby:.4f} 0.0">
      <geom name="craft_post" type="cylinder" pos="0 0 {(BENCH_Z + 0.026) * 0.5:.4f}" size="0.038 {(BENCH_Z + 0.026) * 0.5:.4f}" material="mat_stone" contype="0" conaffinity="0" group="2"/>
      <body name="craft_plunger" pos="0 0 {BENCH_Z:.4f}">
        <joint name="craft_slide" type="slide" axis="0 0 1" range="-0.024 0.0" stiffness="200" damping="8"/>
        <geom name="craft_cap" type="cylinder" pos="0 0 0.042" size="0.050 0.016" mass="0.10" material="mat_brass"/>
        <geom name="craft_knob" type="cylinder" pos="0 0 0.064" size="0.022 0.008" mass="0.02" rgba="0.86 0.24 0.18 1"/>
      </body>
    </body>

    <!-- Hardwood tree with solid trunk, flared roots, layered canopy, and horizontal spring strike pad -->
    <body name="tree_trunk" pos="{tx:.4f} {ty:.4f} 0.0">
      <geom name="trunk_col" type="cylinder" pos="0 0 0.58" size="0.16 0.58" material="mat_bark"/>
      <geom name="root_1" type="box" pos="0.10 0.10 0.05" euler="0 0 0.78" size="0.11 0.05 0.05" material="mat_bark" contype="0" conaffinity="0" group="2"/>
      <geom name="root_2" type="box" pos="-0.10 0.10 0.05" euler="0 0 -0.78" size="0.11 0.05 0.05" material="mat_bark" contype="0" conaffinity="0" group="2"/>
      <geom name="root_3" type="box" pos="-0.10 -0.10 0.05" euler="0 0 0.78" size="0.11 0.05 0.05" material="mat_bark" contype="0" conaffinity="0" group="2"/>
      <geom name="canopy_main" type="ellipsoid" pos="0 0 1.24" size="0.40 0.38 0.30" material="mat_leaf" contype="0" conaffinity="0" group="2"/>
      <geom name="canopy_l" type="sphere" pos="-0.18 0.22 1.12" size="0.24" material="mat_leaf" contype="0" conaffinity="0" group="2"/>
      <geom name="canopy_r" type="sphere" pos="0.14 -0.22 1.14" size="0.24" material="mat_leaf" contype="0" conaffinity="0" group="2"/>
      <geom name="canopy_top" type="sphere" pos="-0.02 0.02 1.46" size="0.21" material="mat_leaf" contype="0" conaffinity="0" group="2"/>
      <body name="tree_strike_pad" pos="0.20 0.0 {STRIKE_Z:.4f}">
        <joint name="tree_slide" type="slide" axis="-1 0 0" range="0.0 0.026" stiffness="220" damping="10"/>
        <geom name="strike_plate" type="box" size="0.025 0.080 0.080" mass="0.18" rgba="0.86 0.66 0.34 1"
              friction="0.6 0.005 0.001"/>
        <geom name="strike_bullseye" type="cylinder" pos="0.027 0 0" euler="0 1.5708 0" size="0.044 0.003"
              mass="0" rgba="0.84 0.24 0.18 1" contype="0" conaffinity="0" group="2"/>
      </body>
    </body>

    <!-- Stump wood rack (West, south of tree) -->
    <geom name="stump_base" type="box" pos="{STUMP_X} -0.42 {STUMP_Z * 0.5 - 0.01:.4f}"
          size="0.095 0.32 {STUMP_Z * 0.5 - 0.01:.4f}" material="mat_bark"/>
    <geom name="stump_top" type="box" pos="{STUMP_X} -0.42 {STUMP_Z - 0.01:.4f}"
          size="0.105 0.34 0.01" material="mat_wood" friction="1.1 0.005 0.001"/>
    <geom name="stump_trim" type="box" pos="{STUMP_X} -0.42 {STUMP_Z - 0.028:.4f}" size="0.112 0.348 0.010" rgba="0.38 0.24 0.14 1" contype="0" conaffinity="0" group="2"/>

    <!-- Raised meadow foraging bed (South) with low cedar border for Stretch 3 wrist clearance -->
    <geom name="meadow_patch" type="box" pos="-0.26 -1.10 {MEADOW_Z * 0.5:.4f}"
          size="0.48 0.10 {MEADOW_Z * 0.5:.4f}" material="mat_grass" friction="1.1 0.005 0.001"/>
    <geom name="meadow_rim_n" type="box" pos="-0.26 -0.985 0.060" size="0.50 0.016 0.060" material="mat_bark"/>
    <geom name="meadow_rim_s" type="box" pos="-0.26 -1.215 0.060" size="0.50 0.016 0.060" material="mat_bark"/>
    <geom name="meadow_rim_w" type="box" pos="-0.756 -1.10 0.060" size="0.016 0.131 0.060" material="mat_bark"/>
    <geom name="meadow_rim_e" type="box" pos="0.236 -1.10 0.060" size="0.016 0.131 0.060" material="mat_bark"/>

    <!-- Raised sandstone flagstone terrace patio (South-East) with solid planter & garden lantern -->
    <geom name="patio_mat" type="box" pos="{px:.4f} {py:.4f} {PATIO_Z * 0.5:.4f}"
          size="{phx} {phy} {PATIO_Z * 0.5:.4f}" material="mat_stone" friction="1.1 0.005 0.001"/>
    <geom name="planter_ne" type="cylinder" pos="1.84 -0.26 0.11" size="0.088 0.11" rgba="0.74 0.36 0.22 1"/>
    <geom name="planter_ne_l" type="sphere" pos="1.84 -0.26 0.26" size="0.096" material="mat_leaf" contype="0" conaffinity="0" group="2"/>
    <geom name="lantern_post" type="cylinder" pos="1.84 -1.06 0.22" size="0.028 0.22" material="mat_bark"/>
    <geom name="lantern_glow" type="box" pos="1.84 -1.06 0.48" size="0.044 0.044 0.050" rgba="1.0 0.88 0.58 1" contype="0" conaffinity="0" group="2"/>
    <geom name="lantern_cap" type="box" pos="1.84 -1.06 0.548" size="0.070 0.070 0.016" rgba="0.30 0.22 0.14 1" contype="0" conaffinity="0" group="2"/>

    {"".join(item_bodies)}
    """

    contact_xml = (
        '<exclude body1="craft_base" body2="craft_plunger"/>'
        '<exclude body1="tree_trunk" body2="tree_strike_pad"/>'
    )
    return assets_xml, worldbody_xml, contact_xml


def build_model(layout: dict, timestep: float = STEP_S) -> mujoco.MjModel:
    """Combines Hello Robot Stretch 3 MJCF with the textured island clearing."""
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
    hl.set("ambient", "0.14 0.16 0.15")
    hl.set("diffuse", "0.14 0.14 0.13")
    hl.set("specular", "0.04 0.04 0.04")
    qual = vis.find("quality")
    if qual is None:
        qual = ET.SubElement(vis, "quality")
    qual.set("shadowsize", "2048")
    vmap = vis.find("map")
    if vmap is None:
        vmap = ET.SubElement(vis, "map")
    vmap.set("znear", "0.0015")
    vmap.set("zfar", "1.5")
    vmap.set("shadowclip", "0.14")
    rgba_el = vis.find("rgba")
    if rgba_el is None:
        rgba_el = ET.SubElement(vis, "rgba")
    rgba_el.set("haze", "0.72 0.86 0.94 1")

    # Replace Stretch 3 freejoint with planar (base_x, base_y, base_yaw) joints bounded by position actuators.
    world = root.find("worldbody")
    base = world.find("body[@name='base_link']")
    fj = base.find("freejoint")
    if fj is not None:
        base.remove(fj)
    base.insert(0, ET.Element("joint", name="base_yaw", type="hinge", axis="0 0 1", limited="false", damping="20"))
    base.insert(0, ET.Element("joint", name="base_y", type="slide", axis="0 1 0", range="-1.30 1.25", damping="40"))
    base.insert(0, ET.Element("joint", name="base_x", type="slide", axis="1 0 0", range="-1.55 1.55", damping="40"))
    for g in list(base.findall("geom")):
        if g.get("class") == "caster":
            base.remove(g)

    # Keep published Stretch 3 force limits (-70/70 N lift, -56/56 N arm) with unit-gain PD tracking.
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


class IslandWorld:
    def __init__(self, seed: int, rules_off: Iterable[str] = (), timestep: float = STEP_S, recorder=None):
        self.seed = seed
        self.layout = make_layout(seed)
        self.game = Game(off=rules_off)
        self.timestep = timestep
        self.substeps = max(1, round(CTRL_DT / timestep))
        self.dt = self.timestep * self.substeps
        self.model = build_model(self.layout, timestep=timestep)
        self.data = mujoco.MjData(self.model)
        self.recorder = recorder
        self.active_action = "idle"
        self.ctrl_cmd = np.zeros(6, dtype=float)  # [base_x, base_y, base_yaw, lift, arm, gripper]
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
            "base_x", "base_y", "base_yaw",
            "joint_lift", "joint_arm_l0", "joint_arm_l1", "joint_arm_l2", "joint_arm_l3",
            "joint_wrist_yaw", "joint_wrist_pitch", "joint_wrist_roll",
            "joint_gripper_slide", "joint_gripper_finger_left_open", "joint_gripper_finger_right_open",
            "joint_head_pan", "joint_head_tilt",
            "craft_slide", "tree_slide",
        )
        self.j_ids = {n: mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, n) for n in names}
        self.q_adr = {k: int(self.model.jnt_qposadr[v]) for k, v in self.j_ids.items()}
        self.act_ids = {
            mujoco.mj_id2name(self.model, mujoco.mjtObj.mjOBJ_ACTUATOR, i): i
            for i in range(self.model.nu)
        }
        self.item_bodies = {
            n: mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, n)
            for n in self.item_names
        }
        self.robot_body_id = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, "base_link")
        self.robot_body_set = {
            b for b in range(self.model.nbody)
            if self.model.body_rootid[b] == self.model.body_rootid[self.robot_body_id]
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
        self.ctrl_cmd[:] = [rx, ry, ryaw, lift0, 0.0, FINGER_OPEN]
        self._apply_ctrl()

    def _apply_ctrl(self) -> None:
        self.data.ctrl[self.act_ids["act_x"]] = self.ctrl_cmd[0]
        self.data.ctrl[self.act_ids["act_y"]] = self.ctrl_cmd[1]
        self.data.ctrl[self.act_ids["act_yaw"]] = self.ctrl_cmd[2]
        self.data.ctrl[self.act_ids["lift"]] = self.ctrl_cmd[3]
        self.data.ctrl[self.act_ids["arm"]] = self.ctrl_cmd[4]
        self.data.ctrl[self.act_ids["wrist_yaw"]] = 0.0
        self.data.ctrl[self.act_ids["wrist_pitch"]] = 0.0
        self.data.ctrl[self.act_ids["wrist_roll"]] = 0.0
        self.data.ctrl[self.act_ids["gripper"]] = self.ctrl_cmd[5]
        self.data.ctrl[self.act_ids["head_pan"]] = HEAD_PAN_WORK
        self.data.ctrl[self.act_ids["head_tilt"]] = HEAD_TILT_WORK

    def joint(self, name: str) -> float:
        return float(self.data.qpos[self.q_adr[name]])

    def arm_ext(self) -> float:
        return sum(self.joint(f"joint_arm_l{i}") for i in range(4))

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
        p = self.data.xpos[self.gc_body]
        return float(p[0]), float(p[1])

    def _holding_axe(self) -> bool:
        ax, ay, az = self.item_pos("flimsy_axe")
        gx, gy = self._gripper_xy()
        return (
            math.hypot(ax - gx, ay - gy) <= 0.12
            and az >= 0.42
            and self.joint("joint_gripper_slide") <= 0.015
        )

    def _pad_items(self, names: Tuple[str, ...], center_xy: Tuple[float, float], half_xy: Tuple[float, float]) -> List[str]:
        present: List[str] = []
        gx, gy = self._gripper_xy()
        grip_val = self.joint("joint_gripper_slide")
        for name in names:
            px, py, pz = self.item_pos(name)
            near_grip = math.hypot(px - gx, py - gy) <= 0.12
            released = (not near_grip) or (grip_val > 0.014)
            if (
                released
                and inside_xy((px, py), center_xy, half_xy)
                and BENCH_Z - 0.02 <= pz <= BENCH_Z + ITEM_DIMS[name][2] + 0.035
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
        finger = _slew(self.ctrl_cmd[5], max(-0.02, min(0.04, target_finger)), MAX_FINGER, self.dt)
        self.ctrl_cmd[:] = [tx, ty, tyaw, lift, reach, finger]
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
        released = (not near_grip) or (self.joint("joint_gripper_slide") > 0.014)
        on_patio = (
            released
            and inside_xy((cx, cy), tuple(self.layout["patio_xy"]), PATIO_HALF)
            and cz <= PATIO_Z + ITEM_DIMS["wooden_chair"][2] + 0.035
        )
        if self.patio_held.step(self.dt, on_patio) == "began":
            self.game.happen("chair_on_patio")

    # ---------- Shared physical skills (Hello Robot Stretch 3, arm along -Y_local) ----------

    def _stand_for(self, tx: float, ty: float, side: str) -> Tuple[float, float, float, float]:
        if side == "north":  # station north of robot (workbench), arm reaches +Y
            sx, sy, yaw = tx + GC_LOCAL_X, ty - 0.62, math.pi
            reach = (ty - sy) - GC_BASE_Y
        elif side == "south":  # station south of robot (meadow bed), arm reaches -Y
            sx, sy, yaw = tx - GC_LOCAL_X, ty + 0.62, 0.0
            reach = (sy - ty) - GC_BASE_Y
        elif side == "west":  # station west of robot (stump / tree), arm reaches -X
            sx, sy, yaw = tx + 0.62, ty + GC_LOCAL_X, -math.pi * 0.5
            reach = (sx - tx) - GC_BASE_Y
        else:  # "east": station east of robot (patio), arm reaches +X
            sx, sy, yaw = tx - 0.62, ty - GC_LOCAL_X, math.pi * 0.5
            reach = (tx - sx) - GC_BASE_Y
        return sx, sy, yaw, max(REACH_MIN, min(REACH_MAX, reach))

    def _move_until(
        self, tx, ty, yaw, z, reach, finger,
        tol_xy=0.018, tol_yaw=0.022, tol_z=0.010, tol_reach=0.014, tol_finger=0.006,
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
                and abs(_wrap_angle(self.joint("base_yaw") - yaw)) <= tol_yaw
                and abs(self.joint("joint_lift") + WRIST_BASE_Z - z) <= tol_z
                and abs(self.arm_ext() - reach) <= tol_reach
                and abs(self.joint("joint_gripper_slide") - finger) <= tol_finger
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

    def drive_to(self, x: float, y: float, yaw: float) -> Generator[None, None, None]:
        """Routes between stations through the open clearing center (0, 0) when switching quadrants."""
        self.active_action = "drive"
        finger = self.ctrl_cmd[5]
        cx, cy = self.joint("base_x"), self.joint("base_y")
        if self.arm_ext() >= 0.016 or abs(self.joint("joint_lift") + WRIST_BASE_Z - CARRY_Z) >= 0.025:
            yield from self._move_until(
                self.ctrl_cmd[0], self.ctrl_cmd[1], self.ctrl_cmd[2],
                CARRY_Z, 0.0, finger, tol_xy=0.05, tol_yaw=0.06, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=2,
            )
            cx, cy = self.joint("base_x"), self.joint("base_y")

        same_band = abs(cx - x) < 0.90 and abs(cy - y) < 0.35
        if not same_band and math.hypot(cx - x, cy - y) > 0.70 and math.hypot(cx, cy) > 0.35 and math.hypot(x, y) > 0.35:
            yield from self._move_until(
                0.0, 0.0, yaw, CARRY_Z, 0.0, finger,
                tol_xy=0.08, tol_yaw=0.06, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=1,
            )

        yield from self._move_until(
            x, y, yaw, CARRY_Z, 0.0, finger,
            tol_xy=0.018, tol_yaw=0.03, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=2,
        )

    def _surface_z(self, side: str) -> float:
        if side == "north":
            return BENCH_Z
        if side == "south":
            return MEADOW_Z
        if side == "west":
            return STUMP_Z
        return PATIO_Z

    def pick_item(self, name: str, side: str) -> Generator[None, None, None]:
        self.active_action = f"grasp:{name}"
        ix, iy, iz = self.item_pos(name)
        grasp_z = max(self._surface_z(side) + 0.022, iz)
        sx, sy, yaw, reach = self._stand_for(ix, iy, side)
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, grasp_z + 0.080, reach, FINGER_OPEN, tol_xy=0.012, tol_yaw=0.022, tol_z=0.010, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, grasp_z, reach, FINGER_OPEN, tol_xy=0.010, tol_yaw=0.022, tol_z=0.008, hold_steps=3)
        self.active_action = f"close:{name}"
        for _ in range(36):
            if self.game.over:
                return
            self.step_ctrl(sx, sy, yaw, grasp_z, reach, FINGER_CLOSE)
            yield
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, FINGER_CLOSE, tol_finger=0.04, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, FINGER_CLOSE, tol_finger=0.04, hold_steps=2)

    def place_on_bench(self, name: str, tx: float, ty: float) -> Generator[None, None, None]:
        self.active_action = f"place:{name}"
        drop_z = BENCH_Z + max(0.042, ITEM_DIMS[name][2] + 0.022)
        sx, sy, yaw, reach = self._stand_for(tx, ty, "north")
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, FINGER_CLOSE, tol_xy=0.014, tol_yaw=0.022, tol_finger=0.04, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, drop_z, reach, FINGER_CLOSE, tol_xy=0.012, tol_yaw=0.022, tol_z=0.012, tol_finger=0.04, hold_steps=3)
        for _ in range(22):
            if self.game.over:
                return
            self.step_ctrl(sx, sy, yaw, drop_z, reach, FINGER_OPEN)
            yield
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, FINGER_OPEN, tol_finger=0.02, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, FINGER_OPEN, tol_finger=0.02, hold_steps=2)

    def place_on_patio(self, name: str) -> Generator[None, None, None]:
        self.active_action = f"place:{name}"
        tx, ty = self.layout["patio_xy"]
        drop_z = PATIO_Z + max(0.060, ITEM_DIMS[name][2] + 0.022)
        sx, sy, yaw, reach = self._stand_for(tx, ty, "east")
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, drop_z + 0.080, reach, FINGER_CLOSE, tol_xy=0.014, tol_yaw=0.022, tol_finger=0.04, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, drop_z, reach, FINGER_CLOSE, tol_xy=0.012, tol_yaw=0.022, tol_z=0.012, tol_finger=0.04, hold_steps=3)
        for _ in range(24):
            if self.game.over:
                return
            self.step_ctrl(sx, sy, yaw, drop_z, reach, FINGER_OPEN)
            yield
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, FINGER_OPEN, tol_finger=0.02, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, FINGER_OPEN, tol_finger=0.02, hold_steps=2)

    def press_craft_button(self) -> Generator[None, None, None]:
        self.active_action = "press_craft"
        bx, by = self.layout["craft_btn"]
        sx, sy, yaw, reach = self._stand_for(bx, by, "north")
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, BENCH_Z + 0.130, reach, FINGER_PLUNGER, tol_xy=0.010, tol_yaw=0.020, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, BENCH_Z + 0.060, reach, FINGER_PLUNGER, tol_xy=0.010, tol_yaw=0.020, tol_z=0.012, hold_steps=10, max_steps=320)
        yield from self.wait_s(0.14, label="press_craft")
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, FINGER_OPEN, tol_xy=0.02, tol_yaw=0.04, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, FINGER_OPEN, tol_xy=0.02, tol_yaw=0.04, hold_steps=2)

    def chop_tree(self, strikes: int = 3) -> Generator[None, None, None]:
        self.active_action = "chop_tree"
        tx, ty = self.layout["tree_xy"]
        sx, sy, yaw = tx + 0.78, ty + GC_LOCAL_X, -math.pi * 0.5
        finger = FINGER_CLOSE if self._holding_axe() else FINGER_OPEN
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, STRIKE_Z, 0.02, finger, tol_xy=0.016, tol_yaw=0.025, tol_z=0.015, tol_reach=0.016, tol_finger=0.04, hold_steps=2)
        for _ in range(strikes):
            if self.game.over:
                return
            self.active_action = "chop_tree"
            yield from self._move_until(
                sx, sy, yaw, STRIKE_Z, 0.215, finger,
                tol_xy=0.020, tol_yaw=0.030, tol_z=0.018, tol_reach=0.050, tol_finger=0.04, hold_steps=10, max_steps=240,
            )
            yield from self.wait_s(0.08, label="chop_tree")
            yield from self._move_until(
                sx, sy, yaw, STRIKE_Z, 0.02, finger,
                tol_xy=0.020, tol_yaw=0.030, tol_z=0.018, tol_reach=0.018, tol_finger=0.04, hold_steps=6, max_steps=200,
            )
            yield from self.wait_s(0.10, label="chop_tree")
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, finger, tol_finger=0.04, hold_steps=2)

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
            "q": [
                round(self.joint(k), 4)
                for k in ("base_x", "base_y", "base_yaw", "joint_lift")
            ] + [round(self.arm_ext(), 4)] + [
                round(self.joint(k), 4)
                for k in ("joint_gripper_slide", "craft_slide", "tree_slide")
            ],
            "axe_crafted": self.game.axe_crafted,
            "wood_harvested": self.game.wood_harvested,
            "chair_crafted": self.game.chair_crafted,
            "chair_delivered": self.game.chair_delivered,
            "items": {n: [round(float(v), 4) for v in self.item_pos(n)] for n in self.item_names},
            "score": self.game.score,
            "benchmark_score": self.game.benchmark_score,
        }
