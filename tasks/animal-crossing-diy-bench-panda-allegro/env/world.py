"""MuJoCo island clearing world for Animal Crossing: New Horizons DIY bench (Franka Emika Panda + Wonik Allegro Hand (16-DoF dexterous))."""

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
from env.panda_allegro_rig import ALLEGRO_FIST, ALLEGRO_OPEN, ALLEGRO_PINCH_TIGHT, ALLEGRO_RELEASE, PANDA_DOWN_SEED, PandaAllegroRig, desired_ee_mat, load_panda_allegro_xml_root

STEP_S = 0.002
SUBSTEPS = 5  # 100 Hz control updates
CTRL_DT = STEP_S * SUBSTEPS
CARRY_Z = 0.800
STRIKE_Z = 0.580

DOWNLOADS_DIR = Path(__file__).resolve().parents[1] / "downloads"
PANDA_XML = DOWNLOADS_DIR / "franka_emika_panda" / "panda_nohand.xml"
ALLEGRO_XML = DOWNLOADS_DIR / "wonik_allegro" / "right_hand.xml"
DOWN_SEED = PANDA_DOWN_SEED
GRIP_OPEN_ARR = ALLEGRO_OPEN.copy()
GRIP_CLOSE_ARR = ALLEGRO_PINCH_TIGHT.copy()
GRIP_PLUNGER_ARR = ALLEGRO_FIST.copy()
PLACE_RELEASE_ARR = ALLEGRO_RELEASE.copy()
PLACE_OPEN_SPEED = 6.0
CARRY_R = 0.36
MAX_ARM_V = 2.4
CARRY_ARM_V = 1.1
EMPTY_BASE_V = 1.05
EMPTY_YAW_V = 2.4
CARRY_BASE_V = 0.45
CARRY_YAW_V = 0.75
GRASP_Z_OFF = 0.012
GRASP_MIN_Z = 0.028
DROP_Z_OFF = 0.050
# Measured ALLEGRO_PINCH_TIGHT closed-hand offset at GRASP_Z_OFF=0.012 with GRASP_DX_LOCAL=0.006 and ALLEGRO_RELEASE.
PLACE_OFFSET_LOCAL = (0.016, 0.0)
GRASP_DX_LOCAL = 0.006
STAND_DIST = 0.50
CRAFT_PRESS_Z = 0.060
STRIKE_Z_OFF = 0.025
STRIKE_AXE_DX = 0.258
STRIKE_BARE_DX = 0.238
CLOSE_STEPS = 55
OPEN_STEPS = 36


def _wrap_angle(angle: float) -> float:
    return math.atan2(math.sin(angle), math.cos(angle))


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
    """Combines Franka Emika Panda + Wonik Allegro Hand (16-DoF dexterous) MJCF with the exact same textured island clearing."""
    root, _ = load_panda_allegro_xml_root(PANDA_XML, ALLEGRO_XML, base_x_range=(-1.55, 1.55), base_y_range=(-1.30, 1.25), timestep=timestep)
    vis = root.find("visual")
    if vis is None:
        vis = ET.SubElement(root, "visual")
    hl = vis.find("headlight")
    if hl is None:
        hl = ET.SubElement(vis, "headlight")
    hl.set("ambient", "0.14 0.16 0.15")
    hl.set("diffuse", "0.14 0.14 0.13")
    hl.set("specular", "0.04 0.04 0.04")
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
        self._carrying = False
        self._last_record_t = -1.0
        self._renderer = None

        self.rig = PandaAllegroRig(self.model, self.data)
        self._init_ids()

        rx, ry, ryaw = self.layout["robot"]
        ee_init = np.array([rx + CARRY_R * math.cos(ryaw), ry + CARRY_R * math.sin(ryaw), CARRY_Z], dtype=float)
        q0, _, _ = self.rig.solve_ik(rx, ry, ryaw, ee_init, desired_ee_mat(ryaw), seed_q=DOWN_SEED, iters=120)
        self.ctrl_cmd = self.rig.reset_pose(rx, ry, ryaw, arm_q=q0, hand_q=ALLEGRO_OPEN)
        mujoco.mj_forward(self.model, self.data)

        self.craft_held = Held(start_s=0.06, end_s=0.10)
        self.tree_held = Held(start_s=0.05, end_s=0.10)
        self.patio_held = Held(start_s=self.game.number["settle_s"], end_s=0.10)

    def _init_ids(self) -> None:
        self.j_ids = {
            n: mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, n)
            for n in ("base_x", "base_y", "base_yaw", "craft_slide", "tree_slide")
        }
        self.q_adr = {k: int(self.model.jnt_qposadr[v]) for k, v in self.j_ids.items()}
        self.item_names = list(FORAGE_NAMES) + list(WOOD_NAMES) + ["flimsy_axe", "wooden_chair"]
        self.item_bodies = {
            n: mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, n)
            for n in self.item_names
        }

    def joint(self, name: str) -> float:
        return float(self.data.qpos[self.q_adr[name]])

    def base_pose(self) -> Tuple[float, float, float]:
        p = self.rig.base_pose()
        return float(p[0]), float(p[1]), float(p[2])

    def item_pos(self, name: str) -> Tuple[float, float, float]:
        p = self.data.xpos[self.item_bodies[name]]
        return float(p[0]), float(p[1]), float(p[2])

    def start_state(self) -> dict:
        bx, by, byaw = self.base_pose()
        return {
            "robot": [round(bx, 3), round(by, 3), round(byaw, 3)],
            "items": {n: [round(v, 3) for v in self.item_pos(n)] for n in sorted(self.item_names)},
            "axe_pad_slots": {k: [round(v, 3) for v in p] for k, p in sorted(self.layout["axe_pad_slots"].items())},
            "wood_pad_slots": {k: [round(v, 3) for v in p] for k, p in sorted(self.layout["wood_pad_slots"].items())},
            "craft_btn": [round(v, 3) for v in self.layout["craft_btn"]],
            "patio_xy": [round(v, 3) for v in self.layout["patio_xy"]],
        }

    def _in_hand_bodies(self) -> set:
        in_hand = set()
        for ci in range(self.data.ncon):
            con = self.data.contact[ci]
            g1, g2 = int(con.geom1), int(con.geom2)
            if self.rig.is_gripper_geom(g1):
                in_hand.add(int(self.model.geom_bodyid[g2]))
            elif self.rig.is_gripper_geom(g2):
                in_hand.add(int(self.model.geom_bodyid[g1]))
        return in_hand

    def _holding_axe(self) -> bool:
        return (
            self.item_bodies["flimsy_axe"] in self._in_hand_bodies()
            and self.item_pos("flimsy_axe")[2] >= 0.42
        )

    def _pad_items(self, names: Tuple[str, ...], center_xy: Tuple[float, float], half_xy: Tuple[float, float], in_hand: set) -> List[str]:
        present: List[str] = []
        for name in names:
            px, py, pz = self.item_pos(name)
            released = self.item_bodies[name] not in in_hand
            if (
                released
                and inside_xy((px, py), center_xy, half_xy)
                and BENCH_Z - 0.02 <= pz <= BENCH_Z + ITEM_DIMS[name][2] + 0.040
            ):
                present.append(name)
        return present

    def _transit_speeds(self) -> Tuple[float, float]:
        if self._carrying:
            return CARRY_BASE_V, CARRY_YAW_V
        return EMPTY_BASE_V, EMPTY_YAW_V

    def _step_target(
        self,
        tgt: np.ndarray,
        record: bool = True,
        tick: bool = True,
        max_arm_v: float = MAX_ARM_V,
        max_base_v: float = None,
        max_yaw_v: float = None,
        max_hand_v: float = 9.0,
    ) -> None:
        if max_base_v is None or max_yaw_v is None:
            bv, yv = self._transit_speeds()
            max_base_v = bv if max_base_v is None else max_base_v
            max_yaw_v = yv if max_yaw_v is None else max_yaw_v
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
        in_hand = self._in_hand_bodies()

        # 1. Craft button press detector.
        craft_ev = self.craft_held.step(self.dt, self.joint("craft_slide") <= -self.game.number["button_press_m"])
        if craft_ev == "began":
            axe_pad = self._pad_items(FORAGE_NAMES, AXE_PAD_CENTER, AXE_PAD_HALF, in_hand)
            wood_pad = self._pad_items(WOOD_NAMES, WOOD_PAD_CENTER, WOOD_PAD_HALF, in_hand)
            self.game.happen("craft_pressed", axe_pad=axe_pad, wood_pad=wood_pad)
            if self.game.over:
                return

        # 2. Tree strike pad detector (physical gripper contact check for axe).
        tree_ev = self.tree_held.step(self.dt, self.joint("tree_slide") >= self.game.number["tree_strike_m"])
        if tree_ev == "began":
            holding = self.item_bodies["flimsy_axe"] in in_hand and self.item_pos("flimsy_axe")[2] >= 0.42
            self.game.happen("tree_struck", holding_axe=holding)

        # 3. Patio delivery detector for wooden_chair.
        cx, cy, cz = self.item_pos("wooden_chair")
        released = self.item_bodies["wooden_chair"] not in in_hand
        on_patio = (
            released
            and inside_xy((cx, cy), tuple(self.layout["patio_xy"]), PATIO_HALF)
            and cz <= PATIO_Z + ITEM_DIMS["wooden_chair"][2] + 0.040
        )
        if self.patio_held.step(self.dt, on_patio) == "began":
            self.game.happen("chair_on_patio")

    def _wait_cmd(
        self,
        tgt: np.ndarray,
        tol_base: float = 0.015,
        tol_yaw: float = 0.04,
        tol_arm: float = 0.04,
        hold: int = 3,
        max_steps: int = 450,
        max_arm_v: float = MAX_ARM_V,
        max_base_v: float = None,
        max_yaw_v: float = None,
    ):
        done = 0
        for _ in range(max_steps):
            if self.game.over:
                return
            self._step_target(tgt, max_arm_v=max_arm_v, max_base_v=max_base_v, max_yaw_v=max_yaw_v)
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
        arm_v = CARRY_ARM_V if self._carrying else MAX_ARM_V
        yield from self._wait_cmd(tgt, tol_base=0.04, tol_yaw=0.08, tol_arm=0.08, hold=2, max_steps=220, max_arm_v=arm_v)

    def _drive_wp(self, x: float, y: float, yaw: float, tol_base: float = 0.06, tol_yaw: float = 0.08, hold: int = 1, max_steps: int = 560):
        bp = self.rig.base_pose()
        g = self.ctrl_cmd[10:].copy()
        tyaw = bp[2] + _wrap_angle(yaw - bp[2])
        ee = np.array([x + CARRY_R * math.cos(tyaw), y + CARRY_R * math.sin(tyaw), CARRY_Z], dtype=float)
        q, _, _ = self.rig.solve_ik(x, y, tyaw, ee, desired_ee_mat(tyaw), seed_q=DOWN_SEED, iters=90)
        arm_v = CARRY_ARM_V if self._carrying else MAX_ARM_V
        yield from self._wait_cmd(
            np.concatenate([[x, y, tyaw], q, g]),
            tol_base=tol_base,
            tol_yaw=tol_yaw,
            tol_arm=0.08 if tol_base > 0.02 else 0.04,
            hold=hold,
            max_steps=max_steps,
            max_arm_v=arm_v,
        )

    def drive_to(self, x: float, y: float, yaw: float):
        """Routes between stations through the open clearing center (0, 0) when switching quadrants."""
        self.active_action = "drive"
        bp = self.rig.base_pose()
        cx, cy = float(bp[0]), float(bp[1])
        if math.hypot(cx - x, cy - y) > 0.06 or abs(_wrap_angle(bp[2] - yaw)) > 0.12:
            yield from self._retract()
            bp = self.rig.base_pose()
            cx, cy = float(bp[0]), float(bp[1])
        same_band = abs(cx - x) < 0.90 and abs(cy - y) < 0.35
        if not same_band and math.hypot(cx - x, cy - y) > 0.70 and math.hypot(cx, cy) > 0.35 and math.hypot(x, y) > 0.35:
            yield from self._drive_wp(0.0, 0.0, yaw, tol_base=0.08, tol_yaw=0.08, hold=1, max_steps=640)
        yield from self._drive_wp(x, y, yaw, tol_base=0.008, tol_yaw=0.018, hold=3, max_steps=680)

    def _stand_for(self, tx: float, ty: float, side: str) -> Tuple[float, float, float]:
        if side == "north":
            return tx, ty - STAND_DIST, math.pi * 0.5
        if side == "south":
            return tx, ty + STAND_DIST, -math.pi * 0.5
        if side == "west":
            return tx + STAND_DIST, ty, math.pi
        return tx - STAND_DIST, ty, 0.0

    def _surface_z(self, side: str) -> float:
        if side == "north":
            return BENCH_Z
        if side == "south":
            return MEADOW_Z
        if side == "west":
            return STUMP_Z
        return PATIO_Z

    def _move_ee_mat(
        self,
        tx: float,
        ty: float,
        tz: float,
        mat: np.ndarray,
        grip: np.ndarray,
        hold: int = 3,
        max_steps: int = 160,
        max_arm_v: float = 1.6,
        use_down_seed: bool = False,
        stand_xy: Tuple[float, float] = None,
    ):
        goal = np.array([tx, ty, tz], dtype=float)
        bx, by = stand_xy if stand_xy is not None else self.base_pose()[:2]
        byaw = float(self.ctrl_cmd[2])
        sq = DOWN_SEED if use_down_seed else self.ctrl_cmd[3:10]
        q_tgt, _, _ = self.rig.solve_ik(bx, by, byaw, goal, mat, seed_q=sq, iters=120)
        tgt = np.concatenate([[bx, by, byaw], q_tgt, grip])
        yield from self._wait_cmd(tgt, tol_base=0.008, tol_yaw=0.015, tol_arm=0.025, hold=hold, max_steps=max_steps, max_arm_v=max_arm_v)

    def _move_ee(
        self,
        sx: float,
        sy: float,
        yaw: float,
        tx: float,
        ty: float,
        tz: float,
        grip: np.ndarray,
        roll: float = 0.0,
        pitch: float = 0.0,
        hold: int = 3,
        max_steps: int = 160,
        max_arm_v: float = 1.6,
        use_down_seed: bool = False,
    ):
        yield from self._move_ee_mat(
            tx, ty, tz,
            desired_ee_mat(yaw, pitch=pitch, roll=roll),
            grip, hold=hold, max_steps=max_steps, max_arm_v=max_arm_v,
            use_down_seed=use_down_seed, stand_xy=(sx, sy),
        )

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
        grasp_z = max(iz + GRASP_Z_OFF, self._surface_z(side) + GRASP_MIN_Z)
        sx, sy, yaw = self._stand_for(ix, iy, side)
        gx = ix + GRASP_DX_LOCAL * math.cos(yaw)
        gy = iy + GRASP_DX_LOCAL * math.sin(yaw)
        yield from self.drive_to(sx, sy, yaw)
        self.active_action = f"grasp:{name}"
        yield from self._move_ee(sx, sy, yaw, gx, gy, grasp_z + 0.09, GRIP_OPEN_ARR, hold=3, max_steps=140)
        yield from self._move_ee(sx, sy, yaw, gx, gy, grasp_z, GRIP_OPEN_ARR, hold=4, max_steps=140, max_arm_v=1.4)
        self.active_action = f"close:{name}"
        yield from self._set_grip(GRIP_CLOSE_ARR, CLOSE_STEPS)
        self._carrying = True
        if CARRY_Z - grasp_z > 0.25:
            mid_z = 0.5 * (grasp_z + CARRY_Z)
            yield from self._move_ee(sx, sy, yaw, gx, gy, mid_z, GRIP_CLOSE_ARR, hold=1, max_steps=180, max_arm_v=CARRY_ARM_V)
        yield from self._move_ee(sx, sy, yaw, gx, gy, CARRY_Z, GRIP_CLOSE_ARR, hold=2, max_steps=180, max_arm_v=CARRY_ARM_V)
        yield from self._retract()

    def _place_target(self, tx: float, ty: float, tz: float, side: str, name: str):
        self.active_action = f"place:{name}"
        sx, sy, yaw = self._stand_for(tx, ty, side)
        c, s = math.cos(yaw), math.sin(yaw)
        ox, oy = PLACE_OFFSET_LOCAL
        ex = tx - (c * ox - s * oy)
        ey = ty - (s * ox + c * oy)
        drop_z = tz + DROP_Z_OFF
        yield from self.drive_to(sx, sy, yaw)
        self.active_action = f"place:{name}"
        yield from self._move_ee(sx, sy, yaw, ex, ey, max(CARRY_Z, drop_z + 0.12), GRIP_CLOSE_ARR, hold=2, max_steps=180, max_arm_v=1.0)
        yield from self._move_ee(sx, sy, yaw, ex, ey, drop_z, GRIP_CLOSE_ARR, hold=3, max_steps=180, max_arm_v=1.0)
        yield from self._set_grip(PLACE_RELEASE_ARR, OPEN_STEPS, max_hand_v=PLACE_OPEN_SPEED)
        self._carrying = False
        yield from self._move_ee(sx, sy, yaw, ex, ey, CARRY_Z, PLACE_RELEASE_ARR, hold=2, max_steps=140)
        yield from self._retract()

    def place_on_bench(self, name: str, tx: float, ty: float):
        yield from self._place_target(tx, ty, BENCH_Z + ITEM_DIMS[name][2], "north", name)

    def place_on_patio(self, name: str):
        tx, ty = self.layout["patio_xy"]
        yield from self._place_target(tx, ty, PATIO_Z + ITEM_DIMS[name][2], "east", name)

    def press_craft_button(self):
        self.active_action = "press_craft"
        bx, by = self.layout["craft_btn"]
        sx, sy, yaw = self._stand_for(bx, by, "north")
        yield from self.drive_to(sx, sy, yaw)
        self.active_action = "press_craft"
        yield from self._move_ee(sx, sy, yaw, bx, by, BENCH_Z + 0.16, GRIP_PLUNGER_ARR, hold=2, max_steps=120)
        yield from self._move_ee(sx, sy, yaw, bx, by, BENCH_Z + CRAFT_PRESS_Z, GRIP_PLUNGER_ARR, hold=10, max_steps=150, max_arm_v=1.5)
        yield from self.wait_s(0.14, label="press_craft")
        yield from self._move_ee(sx, sy, yaw, bx, by, CARRY_Z, GRIP_OPEN_ARR, hold=2, max_steps=120)
        yield from self._retract()

    def chop_tree(self, strikes: int = 3):
        self.active_action = "chop_tree"
        tx, ty = self.layout["tree_xy"]
        sx, sy, yaw = tx + 0.72, ty, math.pi
        holding = self._holding_axe()
        grip = GRIP_CLOSE_ARR if holding else GRIP_PLUNGER_ARR
        in_dx = STRIKE_AXE_DX if holding else STRIKE_BARE_DX
        yield from self.drive_to(sx, sy, yaw)
        self.active_action = "chop_tree"
        yield from self._move_ee(sx, sy, yaw, tx + 0.34, ty, STRIKE_Z + STRIKE_Z_OFF, grip, hold=2, max_steps=160, max_arm_v=CARRY_ARM_V if holding else 1.8)
        for _ in range(strikes):
            if self.game.over:
                return
            self.active_action = "chop_tree"
            yield from self._move_ee(sx, sy, yaw, tx + in_dx, ty, STRIKE_Z + STRIKE_Z_OFF, grip, hold=8, max_steps=160, max_arm_v=1.4 if holding else 2.0)
            yield from self.wait_s(0.08, label="chop_tree")
            yield from self._move_ee(sx, sy, yaw, tx + 0.34, ty, STRIKE_Z + STRIKE_Z_OFF, grip, hold=4, max_steps=160, max_arm_v=1.4 if holding else 2.0)
            yield from self.wait_s(0.10, label="chop_tree")
        yield from self._move_ee(sx, sy, yaw, tx + 0.34, ty, CARRY_Z, grip, hold=2, max_steps=140, max_arm_v=CARRY_ARM_V if holding else 1.8)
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
            "q": [round(bx, 4), round(by, 4), round(byaw, 4)] + [round(float(v), 4) for v in self.rig.arm_q()] + [
                round(self.joint(k), 4) for k in ("craft_slide", "tree_slide")
            ],
            "axe_crafted": self.game.axe_crafted,
            "wood_harvested": self.game.wood_harvested,
            "chair_crafted": self.game.chair_crafted,
            "items": {n: [round(float(v), 4) for v in self.item_pos(n)] for n in self.item_names},
            "score": self.game.score,
            "benchmark_score": self.game.benchmark_score,
        }
