"""MuJoCo garden world for Untitled Goose Game picnic heist using Hello Robot Stretch 3."""

import math
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Generator, Iterable, List, Tuple

import mujoco
import numpy as np

from env.detect import CrossingTracker, Held, inside_xy, seen
from env.gardener import GardenerFSM
from env.layout import (
    BENCH_Z,
    BLANKET_CENTER,
    BLANKET_HALF,
    BLANKET_Z,
    GATE_HALF_Y,
    HEDGE_X,
    ITEM_DIMS,
    ITEM_MASS,
    LOW_HEDGE_H,
    TALL_HEDGE_H,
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
FAUCET_POST_Z = 0.560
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


def _scene_fragment(layout: dict) -> Tuple[str, str, str]:
    """Returns (assets_xml, worldbody_xml, contact_xml) for the sunlit English garden scene."""
    fx, fy = layout["faucet"]
    sx, sy = layout["sprinkler"]
    bcx, bcy = BLANKET_CENTER
    bhx, bhy = BLANKET_HALF

    item_bodies: List[str] = []
    for name, (ix, iy, iz) in layout["items"].items():
        hx, hy, hz = ITEM_DIMS[name]
        mass = ITEM_MASS[name]
        if name == "sandwich":
            vis = (
                f'<geom name="{name}_b1" type="box" pos="0 0 {-hz * 0.58:.4f}" size="{hx} {hy} {hz * 0.36:.4f}" rgba="0.86 0.72 0.46 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_crust1" type="box" pos="0 0 {-hz * 0.58:.4f}" size="{hx + 0.002:.4f} {hy + 0.002:.4f} {hz * 0.24:.4f}" rgba="0.58 0.36 0.16 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_lettuce" type="box" pos="0.002 0.001 {-hz * 0.10:.4f}" euler="0 0 0.18" size="{hx * 1.08:.4f} {hy * 1.06:.4f} {hz * 0.16:.4f}" rgba="0.30 0.70 0.26 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_tomato" type="cylinder" pos="-0.003 0 {hz * 0.10:.4f}" size="{hx * 0.88:.4f} {hz * 0.12:.4f}" rgba="0.86 0.18 0.15 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_cheese" type="box" pos="0 -0.002 {hz * 0.24:.4f}" euler="0 0 -0.14" size="{hx * 1.04:.4f} {hy * 1.04:.4f} {hz * 0.10:.4f}" rgba="0.96 0.78 0.16 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_b2" type="box" pos="0 0 {hz * 0.62:.4f}" size="{hx} {hy} {hz * 0.36:.4f}" rgba="0.89 0.76 0.50 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_crust2" type="box" pos="0 0 {hz * 0.62:.4f}" size="{hx + 0.002:.4f} {hy + 0.002:.4f} {hz * 0.24:.4f}" rgba="0.58 0.36 0.16 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            )
        elif name == "apple":
            vis = (
                f'<geom name="{name}_body" type="ellipsoid" pos="0 0 {-0.001}" size="{hx} {hy} {hz * 0.96:.4f}" rgba="0.82 0.14 0.13 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_blush" type="ellipsoid" pos="0.005 -0.004 0.002" size="{hx * 0.76:.4f} {hy * 0.76:.4f} {hz * 0.80:.4f}" rgba="0.92 0.30 0.20 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_stem" type="cylinder" pos="0 0 {hz * 0.95:.4f}" euler="0.16 0.10 0" size="0.0032 0.009" rgba="0.34 0.22 0.10 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_leaf" type="ellipsoid" pos="0.011 0.003 {hz * 1.15:.4f}" euler="0.2 0.5 0.4" size="0.012 0.006 0.002" rgba="0.22 0.60 0.20 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            )
        elif name == "carrot":
            vis = (
                f'<geom name="{name}_c1" type="cylinder" pos="0 -0.006 0" euler="1.5708 0 0" size="{hz * 0.92:.4f} {hy * 0.55:.4f}" rgba="0.92 0.44 0.08 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_c2" type="ellipsoid" pos="0 0.012 0" size="{hz * 0.76:.4f} {hy * 0.68:.4f} {hz * 0.76:.4f}" rgba="0.95 0.48 0.10 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_tip" type="ellipsoid" pos="0 -0.022 0" size="{hz * 0.54:.4f} {hy * 0.34:.4f} {hz * 0.54:.4f}" rgba="0.88 0.38 0.06 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_f1" type="cylinder" pos="0 {hy * 1.05:.4f} 0.003" euler="1.25 0 0" size="0.004 0.014" rgba="0.22 0.58 0.20 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_f2" type="cylinder" pos="-0.008 {hy * 1.00:.4f} 0.001" euler="1.35 0 0.38" size="0.0038 0.013" rgba="0.26 0.64 0.22 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_f3" type="cylinder" pos="0.008 {hy * 1.00:.4f} 0.001" euler="1.35 0 -0.38" size="0.0038 0.013" rgba="0.20 0.54 0.18 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            )
        elif name == "jam":
            vis = (
                f'<geom name="{name}_glass" type="cylinder" pos="0 0 -0.002" size="{hx * 0.94:.4f} {hz * 0.88:.4f}" rgba="0.60 0.12 0.32 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_label" type="cylinder" pos="0 0 -0.003" size="{hx * 0.97:.4f} {hz * 0.40:.4f}" rgba="0.95 0.91 0.80 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_stripe" type="cylinder" pos="0 0 -0.003" size="{hx * 0.985:.4f} 0.003" rgba="0.72 0.16 0.28 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_ring" type="cylinder" pos="0 0 {hz * 0.72:.4f}" size="{hx * 0.90:.4f} 0.003" material="mat_brass" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_cloth" type="cylinder" pos="0 0 {hz * 0.86:.4f}" size="{hx * 1.04:.4f} 0.006" material="mat_blanket" contype="0" conaffinity="0" mass="0" group="2"/>'
            )
        else:  # thermos
            vis = (
                f'<geom name="{name}_body" type="cylinder" pos="0 0 -0.002" size="{hx * 0.92:.4f} {hz * 0.84:.4f}" rgba="0.18 0.40 0.64 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_band" type="cylinder" pos="0 0 -0.002" size="{hx * 0.94:.4f} 0.004" rgba="0.88 0.90 0.92 1" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_neck" type="cylinder" pos="0 0 {hz * 0.72:.4f}" size="{hx * 0.86:.4f} 0.006" material="mat_metal" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_cap" type="cylinder" pos="0 0 {hz * 0.88:.4f}" size="{hx * 0.95:.4f} 0.008" material="mat_metal" contype="0" conaffinity="0" mass="0" group="2"/>'
                f'<geom name="{name}_handle" type="box" pos="{hx * 1.04:.4f} 0 0.0" size="0.006 0.006 {hz * 0.48:.4f}" rgba="0.14 0.14 0.16 1" contype="0" conaffinity="0" mass="0" group="2"/>'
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

    decor_geoms: List[str] = []
    # Foliage tufts along divider hedges & perimeter hedges (visual only over solid hedge collision boxes)
    for k, hy_p in enumerate((-1.48, -1.24, -1.00, -0.76, -0.56)):
        r = 0.085 + (k % 2) * 0.015
        decor_geoms.append(
            f'<geom name="hs_tuft_{k}" type="ellipsoid" pos="{HEDGE_X} {hy_p:.2f} {TALL_HEDGE_H + 0.02:.3f}" size="0.075 {r:.3f} 0.068" material="mat_hedge" contype="0" conaffinity="0" group="2"/>'
        )
    for k, hy_p in enumerate((0.60, 0.84, 1.08, 1.32, 1.56)):
        decor_geoms.append(
            f'<geom name="hn_tuft_{k}" type="ellipsoid" pos="{HEDGE_X} {hy_p:.2f} {LOW_HEDGE_H + 0.01:.3f}" size="0.066 0.095 0.036" material="mat_hedge" contype="0" conaffinity="0" group="2"/>'
        )
    for k, hx_p in enumerate((-1.80, -1.20, -0.60, 0.0, 0.60, 1.20, 1.75)):
        decor_geoms.append(
            f'<geom name="wn_tuft_{k}" type="ellipsoid" pos="{hx_p:.2f} 1.82 1.08" size="0.24 0.11 0.08" material="mat_hedge" contype="0" conaffinity="0" group="2"/>'
        )
    # Cobblestone stepping path leading through the gate doorway (textured Poly Haven cobble)
    for k, sx_p in enumerate((-0.78, -0.44, -0.10, 0.22, 0.58, 0.90, 1.22, 1.54)):
        decor_geoms.append(
            f'<geom name="step_stone_{k}" type="cylinder" pos="{sx_p:.2f} {0.10 + (k % 2) * 0.05:.2f} 0.004" size="{0.11 + (k % 3) * 0.012:.3f} 0.004" material="mat_cobble" contype="0" conaffinity="0" group="2"/>'
        )
    # Solid cabbages in the west raised bed (clear of gardener patrol x ~ -1.04)
    for k, gy_p in enumerate((-0.62, -0.36, -0.10, 0.16, 0.42)):
        decor_geoms.append(
            f'<geom name="cabbage_{k}" type="sphere" pos="-1.86 {gy_p:.2f} 0.22" size="0.072" rgba="{0.26 + (k % 2) * 0.05:.2f} 0.60 0.26 1"/>'
            f'<geom name="cabbage_leaf_{k}" type="ellipsoid" pos="-1.86 {gy_p:.2f} 0.20" euler="0 0 {k * 0.7:.2f}" size="0.095 0.075 0.036" rgba="0.20 0.50 0.22 1" contype="0" conaffinity="0" group="2"/>'
        )
    # Tulips along north timber bed (x in [-1.42, -0.70], y=1.60 — clear of robot rear & gardener)
    for k, tx_p in enumerate((-1.32, -1.16, -1.00, -0.84)):
        col = "0.88 0.22 0.22 1" if k % 2 == 0 else "0.94 0.78 0.18 1"
        decor_geoms.append(
            f'<geom name="stem_{k}" type="cylinder" pos="{tx_p:.2f} 1.60 0.24" size="0.008 0.08" rgba="0.22 0.52 0.20 1" contype="0" conaffinity="0" group="2"/>'
            f'<geom name="tulip_{k}_a" type="ellipsoid" pos="{tx_p:.2f} 1.60 0.34" size="0.022 0.022 0.032" rgba="{col}" contype="0" conaffinity="0" group="2"/>'
            f'<geom name="tulip_{k}_b" type="ellipsoid" pos="{tx_p + 0.014:.2f} 1.60 0.34" euler="0 0.35 0" size="0.014 0.016 0.028" rgba="{col}" contype="0" conaffinity="0" group="2"/>'
        )

    assets_xml = """
    <texture name="tex_sky" type="skybox" builtin="gradient" rgb1="0.54 0.76 0.96" rgb2="0.88 0.93 0.96" width="512" height="512"/>
    <texture name="tex_grass" type="2d" file="lawn_grass.png"/>
    <material name="mat_grass" texture="tex_grass" texrepeat="9 8" roughness="0.95" specular="0.03"/>
    <texture name="tex_blanket" type="2d" file="gingham.png"/>
    <material name="mat_blanket" texture="tex_blanket" texrepeat="3 4" roughness="0.88" specular="0.05"/>
    <texture name="tex_hedge" type="2d" file="hedge_leaf.png"/>
    <material name="mat_hedge" texture="tex_hedge" texrepeat="3 2" roughness="0.94" specular="0.04"/>
    <texture name="tex_wood" type="2d" file="timber_wood.png"/>
    <material name="mat_wood" texture="tex_wood" texrepeat="2 2" roughness="0.72" specular="0.10"/>
    <material name="mat_gate" texture="tex_wood" texrepeat="2 1" rgba="0.96 0.90 0.80 1" roughness="0.68"/>
    <material name="mat_deck" texture="tex_wood" texrepeat="2 3" rgba="0.84 0.76 0.64 1" roughness="0.76" specular="0.08"/>
    <texture name="tex_stone" type="2d" file="stone_wall.png"/>
    <material name="mat_stone" texture="tex_stone" texrepeat="3 2" roughness="0.88" specular="0.06"/>
    <texture name="tex_cobble" type="2d" file="cobble.png"/>
    <material name="mat_cobble" texture="tex_cobble" texrepeat="1 1" roughness="0.86" specular="0.08"/>
    <texture name="tex_soil" type="2d" file="soil_bed.png"/>
    <material name="mat_soil" texture="tex_soil" texrepeat="2 3" roughness="0.96" specular="0.02"/>
    <material name="mat_metal" rgba="0.68 0.71 0.74 1" roughness="0.28" specular="0.58"/>
    <material name="mat_brass" rgba="0.86 0.68 0.22 1" roughness="0.22" specular="0.74"/>
    """

    worldbody_xml = f"""
    <light name="sun_key" pos="2.2 -2.0 4.4" dir="-0.40 0.36 -0.84" diffuse="1.00 0.95 0.85"
           specular="0.22 0.20 0.18" castshadow="true"/>
    <light name="sky_fill" pos="-1.8 1.6 3.4" dir="0.34 -0.22 -0.92" diffuse="0.38 0.44 0.54"
           specular="0.06 0.06 0.06" castshadow="false"/>

    <camera name="overview_cam" pos="0.08 -3.42 3.68" xyaxes="1 0 0 0 0.72 0.69" fovy="49"/>
    <camera name="closeup_cam" pos="-0.46 1.07 0.94" xyaxes="0 -1 0 0.48 0 0.88" fovy="52"/>
    <camera name="work_cam" pos="-1.18 -0.18 1.38" xyaxes="0.58 -0.81 0 0.34 0.24 0.91" fovy="48"/>

    <geom name="ground" type="plane" size="16.0 16.0 0.05" material="mat_grass" friction="1.0 0.005 0.001"/>

    <!-- Garden boundary hedges and stone east wall with coping -->
    <geom name="wall_west" type="box" pos="-2.15 0.09 0.525" size="0.08 1.77 0.525" material="mat_hedge"/>
    <geom name="wall_north" type="box" pos="-0.05 1.82 0.525" size="2.18 0.08 0.525" material="mat_hedge"/>
    <geom name="wall_south" type="box" pos="-0.05 -1.64 0.36" size="2.18 0.08 0.36" material="mat_hedge"/>
    <geom name="wall_east" type="box" pos="2.05 0.09 0.525" size="0.08 1.77 0.525" material="mat_stone"/>
    <geom name="wall_east_cap" type="box" pos="2.05 0.09 1.084" size="0.11 1.79 0.032" rgba="0.74 0.71 0.65 1" contype="0" conaffinity="0" group="2"/>

    <!-- Garden tool shed in NW corner (solid body) -->
    <geom name="shed" type="box" pos="-1.75 1.15 0.62" size="0.28 0.38 0.62" material="mat_wood"/>
    <geom name="shed_roof_l" type="box" pos="-1.90 1.15 1.32" euler="0 -0.45 0" size="0.22 0.43 0.03" rgba="0.44 0.22 0.16 1" contype="0" conaffinity="0" group="2"/>
    <geom name="shed_roof_r" type="box" pos="-1.60 1.15 1.32" euler="0 0.45 0" size="0.22 0.43 0.03" rgba="0.44 0.22 0.16 1" contype="0" conaffinity="0" group="2"/>
    <geom name="shed_door" type="box" pos="-1.466 1.05 0.50" size="0.008 0.15 0.46" rgba="0.34 0.22 0.14 1" contype="0" conaffinity="0" group="2"/>
    <geom name="shed_knob" type="sphere" pos="-1.450 1.15 0.48" size="0.018" material="mat_brass" contype="0" conaffinity="0" group="2"/>
    <geom name="shed_win_f" type="box" pos="-1.466 1.36 0.84" size="0.010 0.10 0.10" rgba="0.90 0.88 0.84 1" contype="0" conaffinity="0" group="2"/>
    <geom name="shed_win_g" type="box" pos="-1.462 1.36 0.84" size="0.006 0.080 0.080" rgba="0.56 0.72 0.82 1" contype="0" conaffinity="0" group="2"/>
    <geom name="pot_1" type="cylinder" pos="-1.40 0.68 0.09" size="0.072 0.09" rgba="0.72 0.36 0.22 1"/>
    <geom name="pot_1_plant" type="sphere" pos="-1.40 0.68 0.22" size="0.074" material="mat_hedge" contype="0" conaffinity="0" group="2"/>
    <geom name="can_body" type="cylinder" pos="-1.40 1.56 0.11" size="0.070 0.11" rgba="0.48 0.56 0.58 1"/>
    <geom name="can_spout" type="cylinder" pos="-1.32 1.56 0.15" euler="0 0.9 0" size="0.014 0.08" rgba="0.48 0.56 0.58 1" contype="0" conaffinity="0" group="2"/>

    <!-- Solid raised timber garden beds (west & north, clear of gardener patrol & Stretch 3) -->
    <geom name="bed_w_frame" type="box" pos="-1.86 -0.10 0.09" size="0.18 0.72 0.09" material="mat_wood"/>
    <geom name="bed_w_soil" type="box" pos="-1.86 -0.10 0.172" size="0.148 0.68 0.012" material="mat_soil" contype="0" conaffinity="0" group="2"/>
    <geom name="bed_n_frame" type="box" pos="-1.06 1.60 0.09" size="0.36 0.14 0.09" material="mat_wood"/>
    <geom name="bed_n_soil" type="box" pos="-1.06 1.60 0.172" size="0.33 0.11 0.012" material="mat_soil" contype="0" conaffinity="0" group="2"/>

    <!-- Coiled garden hose connecting faucet standpipe under hedge to sprinkler -->
    <geom name="hose_e" type="cylinder" pos="{(fx + 0.40) * 0.5:.3f} {fy:.3f} 0.018" euler="0 1.5708 0" size="0.018 {abs(fx - 0.40) * 0.5:.3f}" rgba="0.18 0.50 0.24 1" contype="0" conaffinity="0" group="2"/>
    <geom name="hose_w" type="cylinder" pos="{(0.40 + sx) * 0.5:.3f} {(fy + sy) * 0.5:.3f} 0.018" euler="0 1.5708 0" size="0.018 {abs(0.40 - sx) * 0.5:.3f}" rgba="0.18 0.50 0.24 1" contype="0" conaffinity="0" group="2"/>
    {"".join(decor_geoms)}

    <!-- Divider along X = 0.40: tall hedge south, hinged gate center, low hedge north -->
    <geom name="hedge_south" type="box" pos="{HEDGE_X} -1.03 {TALL_HEDGE_H * 0.5:.4f}"
          size="0.05 0.57 {TALL_HEDGE_H * 0.5:.4f}" material="mat_hedge"/>
    <geom name="low_hedge_north" type="box" pos="{HEDGE_X} 1.11 {LOW_HEDGE_H * 0.5:.4f}"
          size="0.05 0.65 {LOW_HEDGE_H * 0.5:.4f}" material="mat_hedge"/>
    <geom name="gate_post_s" type="box" pos="{HEDGE_X} -0.46 0.34" size="0.06 0.03 0.34" material="mat_wood"/>
    <geom name="gate_post_n" type="box" pos="{HEDGE_X} 0.46 0.34" size="0.06 0.03 0.34" material="mat_wood"/>
    <geom name="post_cap_s" type="box" pos="{HEDGE_X} -0.46 0.695" size="0.075 0.044 0.018" material="mat_wood" contype="0" conaffinity="0" group="2"/>
    <geom name="post_cap_n" type="box" pos="{HEDGE_X} 0.46 0.695" size="0.075 0.044 0.018" material="mat_wood" contype="0" conaffinity="0" group="2"/>

    <!-- Physical hinged garden gate (hinge on inner face of south post so it swings cleanly >90 deg) -->
    <body name="garden_gate" pos="{HEDGE_X - 0.025:.3f} -0.41 0.0">
      <joint name="gate_hinge" type="hinge" axis="0 0 1" range="0.0 1.65" damping="1.2" frictionloss="0.45"/>
      <geom name="gate_leaf" type="box" pos="0.0 0.41 0.34" size="0.025 0.365 0.30" mass="2.2"
            material="mat_gate" friction="0.6 0.005 0.001"/>
      <geom name="gate_rail_top" type="box" pos="0.0 0.41 0.56" size="0.034 0.365 0.026" mass="0" rgba="0.46 0.30 0.16 1" contype="0" conaffinity="0" group="2"/>
      <geom name="gate_rail_mid" type="box" pos="0.0 0.41 0.34" size="0.034 0.365 0.022" mass="0" rgba="0.46 0.30 0.16 1" contype="0" conaffinity="0" group="2"/>
      <geom name="gate_rail_bot" type="box" pos="0.0 0.41 0.12" size="0.034 0.365 0.026" mass="0" rgba="0.46 0.30 0.16 1" contype="0" conaffinity="0" group="2"/>
      <geom name="gate_brace" type="box" pos="0.0 0.41 0.34" euler="0.50 0 0" size="0.028 0.34 0.020" mass="0" rgba="0.44 0.28 0.14 1" contype="0" conaffinity="0" group="2"/>
      <geom name="gate_hinge_t" type="box" pos="0.0 0.04 0.56" size="0.036 0.060 0.016" mass="0" rgba="0.22 0.22 0.24 1" contype="0" conaffinity="0" group="2"/>
      <geom name="gate_hinge_b" type="box" pos="0.0 0.04 0.12" size="0.036 0.060 0.016" mass="0" rgba="0.22 0.22 0.24 1" contype="0" conaffinity="0" group="2"/>
    </body>

    <!-- Garden potting bench holding the 5 picnic items -->
    <geom name="bench_base" type="box" pos="0.18 1.07 {BENCH_Z * 0.5 - 0.01:.4f}"
          size="0.12 0.47 {BENCH_Z * 0.5 - 0.01:.4f}" material="mat_wood"/>
    <geom name="bench_top" type="box" pos="0.18 1.07 {BENCH_Z - 0.01:.4f}"
          size="0.14 0.50 0.01" material="mat_wood" friction="1.1 0.005 0.001"/>
    <geom name="bench_trim" type="box" pos="0.18 1.07 {BENCH_Z - 0.028:.4f}" size="0.148 0.508 0.010" rgba="0.40 0.26 0.14 1" contype="0" conaffinity="0" group="2"/>

    <!-- Raised timber patio deck + woven red-and-cream gingham picnic blanket on east lawn -->
    <geom name="picnic_deck" type="box" pos="{bcx + 0.01:.4f} {bcy:.4f} {(BLANKET_Z - 0.012) * 0.5:.4f}"
          size="0.33 0.62 {(BLANKET_Z - 0.012) * 0.5:.4f}" material="mat_deck" friction="1.0 0.005 0.001"/>
    <geom name="picnic_deck_trim" type="box" pos="{bcx + 0.01:.4f} {bcy:.4f} {BLANKET_Z - 0.022:.4f}" size="0.342 0.632 0.012" rgba="0.42 0.30 0.18 1" contype="0" conaffinity="0" group="2"/>
    <geom name="picnic_blanket" type="box" pos="{bcx:.4f} {bcy:.4f} {BLANKET_Z - 0.006:.4f}"
          size="{bhx} {bhy} 0.006" material="mat_blanket" friction="1.1 0.005 0.001"/>
    <!-- Woven picnic basket on deck NE corner (solid body with grounded handle struts) -->
    <geom name="picnic_basket_prop" type="box" pos="1.70 1.46 {BLANKET_Z + 0.10:.4f}" size="0.095 0.125 0.10" material="mat_wood"/>
    <geom name="picnic_basket_lid" type="box" pos="1.70 1.46 {BLANKET_Z + 0.21:.4f}" size="0.105 0.135 0.016" rgba="0.68 0.48 0.26 1" contype="0" conaffinity="0" group="2"/>
    <geom name="picnic_basket_post1" type="box" pos="1.70 1.38 {BLANKET_Z + 0.255:.4f}" size="0.012 0.012 0.036" rgba="0.46 0.30 0.16 1" contype="0" conaffinity="0" group="2"/>
    <geom name="picnic_basket_post2" type="box" pos="1.70 1.54 {BLANKET_Z + 0.255:.4f}" size="0.012 0.012 0.036" rgba="0.46 0.30 0.16 1" contype="0" conaffinity="0" group="2"/>
    <geom name="picnic_basket_handle" type="box" pos="1.70 1.46 {BLANKET_Z + 0.292:.4f}" size="0.014 0.092 0.012" rgba="0.46 0.30 0.16 1" contype="0" conaffinity="0" group="2"/>

    <!-- Sprinkler target in SW yard -->
    <geom name="sprinkler_base" type="cylinder" pos="{sx} {sy} 0.04" size="0.085 0.04" rgba="0.22 0.52 0.78 1"/>
    <geom name="sprinkler_nozzle" type="cylinder" pos="{sx} {sy} 0.095" size="0.022 0.025" material="mat_brass" contype="0" conaffinity="0" group="2"/>
    <geom name="sprinkler_ring" type="cylinder" pos="{sx} {sy} 0.006" size="0.24 0.004" rgba="0.30 0.66 0.90 0.45" contype="0" conaffinity="0" group="2"/>

    <!-- Spring-loaded brass hose faucet standpipe outside south tall hedge -->
    <body name="faucet_base" pos="{fx:.4f} {fy:.4f} 0.0">
      <geom name="faucet_post" type="cylinder" pos="0 0 {FAUCET_POST_Z * 0.5:.4f}" size="0.058 {FAUCET_POST_Z * 0.5:.4f}" material="mat_stone"/>
      <geom name="faucet_spigot" type="cylinder" pos="-0.068 0 {FAUCET_POST_Z - 0.12:.4f}" euler="0 1.5708 0" size="0.016 0.048" material="mat_brass" contype="0" conaffinity="0" group="2"/>
      <body name="faucet_plunger" pos="0 0 {FAUCET_POST_Z:.4f}">
        <joint name="faucet_slide" type="slide" axis="0 0 1" range="-0.024 0.0" stiffness="200" damping="8"/>
        <geom name="faucet_cap" type="cylinder" pos="0 0 0.016" size="0.050 0.016" mass="0.10" material="mat_brass"/>
        <geom name="faucet_knob" type="cylinder" pos="0 0 0.038" size="0.020 0.008" mass="0.02" rgba="0.18 0.52 0.86 1"/>
      </body>
    </body>

    <!-- Multi-part patrolling gardener (~1.48 m tall, solid body controlled by GardenerFSM) -->
    <body name="gardener" pos="0.0 0.0 0.0">
      <joint name="gard_x" type="slide" axis="1 0 0" range="-1.95 -0.60" damping="40"/>
      <joint name="gard_y" type="slide" axis="0 1 0" range="-1.45 1.35" damping="40"/>
      <joint name="gard_yaw" type="hinge" axis="0 0 1" limited="false" damping="12"/>
      <geom name="gard_boot_l" type="box" pos="0.02 0.075 0.05" size="0.095 0.052 0.05" mass="3.0" rgba="0.22 0.16 0.11 1"/>
      <geom name="gard_boot_r" type="box" pos="0.02 -0.075 0.05" size="0.095 0.052 0.05" mass="3.0" rgba="0.22 0.16 0.11 1"/>
      <geom name="gard_leg_l" type="cylinder" pos="0 0.075 0.36" size="0.068 0.28" mass="10.0" rgba="0.20 0.34 0.52 1"/>
      <geom name="gard_leg_r" type="cylinder" pos="0 -0.075 0.36" size="0.068 0.28" mass="10.0" rgba="0.20 0.34 0.52 1"/>
      <geom name="gard_torso" type="cylinder" pos="0 0 0.86" size="0.155 0.26" mass="32.0" rgba="0.26 0.46 0.28 1"/>
      <geom name="gard_bib" type="box" pos="0.13 0 0.78" size="0.036 0.11 0.16" rgba="0.20 0.34 0.52 1" contype="0" conaffinity="0" group="2"/>
      <geom name="gard_strap_l" type="box" pos="0.11 0.075 0.99" size="0.024 0.022 0.11" rgba="0.20 0.34 0.52 1" contype="0" conaffinity="0" group="2"/>
      <geom name="gard_strap_r" type="box" pos="0.11 -0.075 0.99" size="0.024 0.022 0.11" rgba="0.20 0.34 0.52 1" contype="0" conaffinity="0" group="2"/>
      <geom name="gard_arm_l" type="cylinder" pos="0.03 0.20 0.84" euler="0.14 -0.18 0" size="0.052 0.20" rgba="0.26 0.46 0.28 1" contype="0" conaffinity="0" group="2"/>
      <geom name="gard_arm_r" type="cylinder" pos="0.03 -0.20 0.84" euler="-0.14 -0.18 0" size="0.052 0.20" rgba="0.26 0.46 0.28 1" contype="0" conaffinity="0" group="2"/>
      <geom name="gard_hand_l" type="sphere" pos="0.06 0.22 0.64" size="0.044" rgba="0.88 0.72 0.56 1" contype="0" conaffinity="0" group="2"/>
      <geom name="gard_hand_r" type="sphere" pos="0.06 -0.22 0.64" size="0.044" rgba="0.88 0.72 0.56 1" contype="0" conaffinity="0" group="2"/>
      <geom name="gard_head" type="sphere" pos="0 0 1.24" size="0.115" mass="4.5" rgba="0.90 0.74 0.58 1"/>
      <geom name="gard_nose" type="ellipsoid" pos="0.125 0 1.22" size="0.034 0.026 0.024" rgba="0.86 0.56 0.40 1" contype="0" conaffinity="0" group="2"/>
      <geom name="gard_stache" type="box" pos="0.115 0 1.185" size="0.022 0.056 0.016" rgba="0.42 0.30 0.20 1" contype="0" conaffinity="0" group="2"/>
      <geom name="gard_hat_brim" type="cylinder" pos="0 0 1.32" size="0.225 0.016" rgba="0.86 0.74 0.42 1" contype="0" conaffinity="0" group="2"/>
      <geom name="gard_hat_band" type="cylinder" pos="0 0 1.345" size="0.132 0.016" rgba="0.58 0.22 0.16 1" contype="0" conaffinity="0" group="2"/>
      <geom name="gard_hat_top" type="cylinder" pos="0 0 1.39" size="0.128 0.048" rgba="0.82 0.68 0.36 1" contype="0" conaffinity="0" group="2"/>
      <geom name="gard_cone_l" type="box" pos="0.36 0.24 0.012" euler="0 0 0.56" size="0.34 0.014 0.004" rgba="0.94 0.42 0.16 0.52" contype="0" conaffinity="0" group="2"/>
      <geom name="gard_cone_r" type="box" pos="0.36 -0.24 0.012" euler="0 0 -0.56" size="0.34 0.014 0.004" rgba="0.94 0.42 0.16 0.52" contype="0" conaffinity="0" group="2"/>
    </body>

    {"".join(item_bodies)}
    """

    contact_xml = '<exclude body1="faucet_base" body2="faucet_plunger"/>'
    return assets_xml, worldbody_xml, contact_xml


def build_model(layout: dict, timestep: float = STEP_S) -> mujoco.MjModel:
    """Combines Hello Robot Stretch 3 MJCF with the textured English garden."""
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
    hl.set("ambient", "0.14 0.16 0.14")
    hl.set("diffuse", "0.24 0.24 0.22")
    hl.set("specular", "0.06 0.06 0.06")
    qual = vis.find("quality")
    if qual is None:
        qual = ET.SubElement(vis, "quality")
    qual.set("shadowsize", "2048")
    rgba_el = vis.find("rgba")
    if rgba_el is None:
        rgba_el = ET.SubElement(vis, "rgba")
    rgba_el.set("haze", "0.68 0.80 0.88 1")

    # Replace Stretch 3 freejoint with planar (base_x, base_y, base_yaw) joints bounded by position actuators.
    world = root.find("worldbody")
    base = world.find("body[@name='base_link']")
    fj = base.find("freejoint")
    if fj is not None:
        base.remove(fj)
    base.insert(0, ET.Element("joint", name="base_yaw", type="hinge", axis="0 0 1", limited="false", damping="20"))
    base.insert(0, ET.Element("joint", name="base_y", type="slide", axis="0 1 0", range="-1.42 1.60", damping="40"))
    base.insert(0, ET.Element("joint", name="base_x", type="slide", axis="1 0 0", range="-0.85 1.75", damping="40"))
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
    act.append(ET.Element("position", name="act_gx", joint="gard_x", kp="450", kv="85", forcerange="-180 180"))
    act.append(ET.Element("position", name="act_gy", joint="gard_y", kp="450", kv="85", forcerange="-180 180"))
    act.append(ET.Element("position", name="act_gyaw", joint="gard_yaw", kp="160", kv="30", forcerange="-60 60"))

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


class GardenWorld:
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
        self.gard_cmd = np.zeros(3, dtype=float)  # [gard_x, gard_y, gard_yaw]
        self.gardener_fsm = GardenerFSM(
            patrol_x=self.layout["gardener_patrol_x"],
            start_y=self.layout["gardener_start_y"],
            sprinkler_xy=tuple(self.layout["sprinkler"]),
            distract_s=self.game.number["distract_s"],
        )
        self._init_ids()
        self._init_cmd_from_qpos()
        mujoco.mj_forward(self.model, self.data)

        self.item_names = list(self.layout["items"].keys())
        self.item_body_set = {self.item_bodies[n] for n in self.item_names}
        self.crossings = {n: CrossingTracker(HEDGE_X, GATE_HALF_Y) for n in self.item_names}
        self.placed_held = {n: Held(start_s=self.game.number["settle_s"], end_s=0.10) for n in self.item_names}
        self.faucet_held = Held(start_s=0.06, end_s=0.10)
        self.spot_held = Held(start_s=self.game.number["spot_hold_s"], end_s=0.10)
        self._last_record_t = -1.0
        self._renderer = None

    def _init_ids(self) -> None:
        names = (
            "base_x", "base_y", "base_yaw",
            "joint_lift", "joint_arm_l0", "joint_arm_l1", "joint_arm_l2", "joint_arm_l3",
            "joint_wrist_yaw", "joint_wrist_pitch", "joint_wrist_roll",
            "joint_gripper_slide", "joint_gripper_finger_left_open", "joint_gripper_finger_right_open",
            "joint_head_pan", "joint_head_tilt",
            "gate_hinge", "faucet_slide",
            "gard_x", "gard_y", "gard_yaw",
        )
        self.j_ids = {n: mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, n) for n in names}
        self.q_adr = {k: int(self.model.jnt_qposadr[v]) for k, v in self.j_ids.items()}
        self.act_ids = {
            mujoco.mj_id2name(self.model, mujoco.mjtObj.mjOBJ_ACTUATOR, i): i
            for i in range(self.model.nu)
        }
        self.item_bodies = {
            n: mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, n)
            for n in self.layout["items"].keys()
        }
        self.robot_body_id = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, "base_link")
        self.robot_body_set = {
            b for b in range(self.model.nbody)
            if self.model.body_rootid[b] == self.model.body_rootid[self.robot_body_id]
        }
        self.gardener_body_id = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, "gardener")
        self.gc_body = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, "link_grasp_center")

    def _init_cmd_from_qpos(self) -> None:
        rx, ry, ryaw = self.layout["robot"]
        lift0 = CARRY_Z - WRIST_BASE_Z
        gx, gy, gyaw = self.gardener_fsm.x, self.gardener_fsm.y, self.gardener_fsm.yaw
        self.data.qpos[self.q_adr["base_x"]] = rx
        self.data.qpos[self.q_adr["base_y"]] = ry
        self.data.qpos[self.q_adr["base_yaw"]] = ryaw
        self.data.qpos[self.q_adr["joint_lift"]] = lift0
        self.data.qpos[self.q_adr["joint_gripper_slide"]] = FINGER_OPEN
        self.data.qpos[self.q_adr["joint_gripper_finger_left_open"]] = FINGER_OPEN * 10.0
        self.data.qpos[self.q_adr["joint_gripper_finger_right_open"]] = FINGER_OPEN * 10.0
        self.data.qpos[self.q_adr["joint_head_pan"]] = HEAD_PAN_WORK
        self.data.qpos[self.q_adr["joint_head_tilt"]] = HEAD_TILT_WORK
        self.data.qpos[self.q_adr["gard_x"]] = gx
        self.data.qpos[self.q_adr["gard_y"]] = gy
        self.data.qpos[self.q_adr["gard_yaw"]] = gyaw
        self.ctrl_cmd[:] = [rx, ry, ryaw, lift0, 0.0, FINGER_OPEN]
        self.gard_cmd[:] = [gx, gy, gyaw]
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
        self.data.ctrl[self.act_ids["act_gx"]] = self.gard_cmd[0]
        self.data.ctrl[self.act_ids["act_gy"]] = self.gard_cmd[1]
        self.data.ctrl[self.act_ids["act_gyaw"]] = self.gard_cmd[2]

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
            "gardener": [round(self.joint("gard_x"), 3), round(self.joint("gard_y"), 3)],
            "items": {n: [round(v, 3) for v in self.item_pos(n)] for n in sorted(self.item_names)},
            "blanket_slots": {k: [round(v, 3) for v in p] for k, p in sorted(self.layout["blanket_slots"].items())},
            "faucet": [round(v, 3) for v in self.layout["faucet"]],
        }

    def _update_gardener(self) -> None:
        gx, gy, gyaw = self.gardener_fsm.step(self.dt)
        self.gard_cmd[0] = gx
        self.gard_cmd[1] = gy
        dyaw = _wrap_angle(gyaw - self.gard_cmd[2])
        self.gard_cmd[2] += max(-4.0 * self.dt, min(4.0 * self.dt, dyaw))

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
        self._update_gardener()
        self._apply_ctrl()
        for _ in range(self.substeps):
            mujoco.mj_step(self.model, self.data)
        self.game.tick(self.dt)
        self._run_detectors()
        if self.recorder is not None and (self.game.seconds - self._last_record_t >= 0.049 or self.game.over):
            self._last_record_t = self.game.seconds
            self.recorder(self)

    def _gardener_sees_robot(self) -> Tuple[bool, float]:
        rx, ry = self.joint("base_x"), self.joint("base_y")
        if rx >= 0.34:  # robot is outside the garden yard (public lawn or faucet area)
            return False, 99.0
        gx, gy, gyaw = self.joint("gard_x"), self.joint("gard_y"), self.joint("gard_yaw")
        eye = np.array([gx, gy, 1.24], dtype=float)
        target = np.array([rx, ry, 0.85], dtype=float)
        diff = target - eye
        dist = float(np.linalg.norm(diff))
        if dist < 1e-6:
            return True, 0.0
        facing = (math.cos(gyaw), math.sin(gyaw), 0.0)
        unit = diff / dist
        geomid = np.array([-1], dtype=np.int32)
        hit_dist = mujoco.mj_ray(
            self.model, self.data, eye, unit, None, 1, self.gardener_body_id, geomid
        )
        blocked = False
        if hit_dist >= 0.0 and hit_dist < dist - 0.05:
            hit_body = int(self.model.geom_bodyid[int(geomid[0])])
            if hit_body not in self.robot_body_set and hit_body not in self.item_body_set:
                blocked = True
        spotted = seen(
            tuple(eye), facing, tuple(target),
            self.game.number["gardener_sight_m"],
            self.game.number["gardener_fov_half_deg"],
            blocked=blocked,
        )
        return spotted, dist

    def _run_detectors(self) -> None:
        if self.game.over:
            return

        # 1. Gate hinged open detector.
        if not self.game.gate_opened and math.degrees(self.joint("gate_hinge")) >= self.game.number["gate_open_deg"]:
            self.game.happen("gate_opened", angle_deg=round(math.degrees(self.joint("gate_hinge")), 1))

        # 2. Hose faucet spring button lure.
        faucet_ev = self.faucet_held.step(self.dt, self.joint("faucet_slide") <= -self.game.number["faucet_press_m"])
        if faucet_ev == "began":
            self.gardener_fsm.lure()
            self.game.happen("hose_turned_on", distract_s=self.game.number["distract_s"])

        # 3. Gardener line-of-sight detection inside the garden yard.
        spotted, dist = self._gardener_sees_robot()
        if self.spot_held.step(self.dt, spotted) == "began":
            self.game.happen("gardener_spotted", distance_m=round(dist, 2), state=self.gardener_fsm.state)
            if self.game.over:
                return

        # 4. Crossing & picnic blanket delivery checks.
        gc_p = self.data.xpos[self.gc_body]
        grip_xy = (float(gc_p[0]), float(gc_p[1]))
        grip_val = self.joint("joint_gripper_slide")
        for name in self.item_names:
            px, py, pz = self.item_pos(name)
            cross = self.crossings[name].step(px, py, self.game.gate_opened)
            if cross == "over_hedge_pass":
                self.game.happen("over_hedge_pass", item=name, cross_y=round(py, 3))

            near_gripper = math.hypot(px - grip_xy[0], py - grip_xy[1]) <= 0.12
            released = (not near_gripper) or (grip_val > 0.014)
            on_blanket = (
                inside_xy((px, py), BLANKET_CENTER, BLANKET_HALF)
                and pz <= BLANKET_Z + ITEM_DIMS[name][2] + 0.022
                and released
            )
            ev = self.placed_held[name].step(self.dt, on_blanket)
            if ev == "began":
                self.game.happen("item_delivered", item=name)
            elif ev == "ended":
                self.game.happen("item_removed", item=name)

    # ---------- Shared physical skills (Hello Robot Stretch 3, arm along -Y_local) ----------

    def _stand_for(self, tx: float, ty: float, side: str, stand_x: float) -> Tuple[float, float, float, float]:
        if side == "west":  # stands east of target, reaches -X
            yaw = -math.pi * 0.5
            sy = ty + GC_LOCAL_X
            reach = (stand_x - tx) - GC_BASE_Y
        else:  # "east": stands west of target, reaches +X
            yaw = math.pi * 0.5
            sy = ty - GC_LOCAL_X
            reach = (tx - stand_x) - GC_BASE_Y
        return stand_x, sy, yaw, max(REACH_MIN, min(REACH_MAX, reach))

    def _move_until(
        self, tx, ty, yaw, z, reach, finger,
        tol_xy=0.018, tol_yaw=0.020, tol_z=0.008, tol_reach=0.014, tol_finger=0.006,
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
        """Corridor router: crosses the divider hedge nose-first through the doorway and keeps arm clear on east lawn."""
        self.active_action = "drive"
        finger = self.ctrl_cmd[5]
        cx, cy = self.joint("base_x"), self.joint("base_y")
        if self.arm_ext() >= 0.016 or abs(self.joint("joint_lift") + WRIST_BASE_Z - CARRY_Z) >= 0.025:
            yield from self._move_until(
                self.ctrl_cmd[0], self.ctrl_cmd[1], self.ctrl_cmd[2],
                CARRY_Z, 0.0, finger, tol_xy=0.05, tol_yaw=0.06, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=2,
            )
            cx, cy = self.joint("base_x"), self.joint("base_y")

        # Opposite sides of hedge divider X=0.40 -> align in Y on current side first, then cross straight through doorway.
        if (cx < HEDGE_X < x) or (x < HEDGE_X < cx):
            going_west = cx > HEDGE_X
            entry_x = 0.84 if going_west else -0.44
            exit_x = -0.44 if going_west else 0.84
            cross_y = 0.04 if going_west else 0.08
            cross_yaw = -math.pi * 0.5 if going_west else math.pi * 0.5
            if going_west:
                # Travel along east aisle with yaw=0 (arm pointing south along aisle, clear of hedge & deck).
                if abs(cx - entry_x) > 0.08 and cy > 0.35:
                    yield from self._move_until(entry_x, cy, 0.0, CARRY_Z, 0.0, finger, tol_xy=0.04, tol_yaw=0.06, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=1)
                if abs(cy - cross_y) > 0.08:
                    yield from self._move_until(entry_x, cross_y, 0.0, CARRY_Z, 0.0, finger, tol_xy=0.04, tol_yaw=0.06, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=1)
                yield from self._move_until(entry_x, cross_y, cross_yaw, CARRY_Z, 0.0, finger, tol_xy=0.04, tol_yaw=0.04, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=1)
            else:
                if abs(cx - entry_x) > 0.08 or abs(cy - cross_y) > 0.08:
                    yield from self._move_until(entry_x, cross_y, cross_yaw, CARRY_Z, 0.0, finger, tol_xy=0.04, tol_yaw=0.04, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=1)
            yield from self._move_until(exit_x, cross_y, cross_yaw, CARRY_Z, 0.0, finger, tol_xy=0.04, tol_yaw=0.04, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=1)
            cx, cy = self.joint("base_x"), self.joint("base_y")
            if not going_west and y > 0.35:
                # Clear the doorway and turn arm parallel to east aisle before heading north to the blanket.
                yield from self._move_until(exit_x, 0.16, 0.0, CARRY_Z, 0.0, finger, tol_xy=0.04, tol_yaw=0.06, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=1)
                yield from self._move_until(0.76, y, 0.0, CARRY_Z, 0.0, finger, tol_xy=0.04, tol_yaw=0.06, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=1)
        elif cx > HEDGE_X and x > HEDGE_X and ((cy > 0.38 and y < 0.38) or (cy < 0.38 and y > 0.38)):
            # Moving past the gate posts along east lawn: stay in x=0.82 aisle with yaw=0 (arm pointing south).
            yield from self._move_until(0.82, max(0.08, min(cy, 0.62)), 0.0, CARRY_Z, 0.0, finger, tol_xy=0.04, tol_yaw=0.06, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=1)
            yield from self._move_until(0.82, y, 0.0, CARRY_Z, 0.0, finger, tol_xy=0.04, tol_yaw=0.06, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=1)
        elif cx > HEDGE_X and x > HEDGE_X and cy > 0.38 and y > 0.38 and abs(yaw - math.pi * 0.5) < 0.3 and self.joint("base_yaw") < -0.5:
            # Flipping from west-reach (pass_over_hedge) to east-reach (place_on_blanket): tuck arm south at x=0.80.
            yield from self._move_until(0.80, cy, 0.0, CARRY_Z, 0.0, finger, tol_xy=0.04, tol_yaw=0.08, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=1)

        yield from self._move_until(x, y, yaw, CARRY_Z, 0.0, finger, tol_xy=0.018, tol_yaw=0.03, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=2)

    def open_gate(self) -> Generator[None, None, None]:
        """Physically pushes the hinged garden gate open from the east lawn flat against hedge_south."""
        self.active_action = "open_gate"
        # Approach along east aisle with arm pointing south, then turn west at closed gate (y=0.08).
        sx, sy, yaw, _ = self._stand_for(0.49, 0.08, "west", 1.04)
        yield from self._move_until(sx, sy, 0.0, CARRY_Z, 0.0, FINGER_PLUNGER, tol_xy=0.04, tol_yaw=0.06, tol_z=0.02, tol_reach=0.02, tol_finger=0.02, hold_steps=1)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, FINGER_PLUNGER, tol_xy=0.03, tol_yaw=0.04, tol_z=0.02, tol_reach=0.02, tol_finger=0.02, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, 0.54, 0.22, FINGER_PLUNGER, tol_z=0.02, tol_reach=0.02, tol_finger=0.02, hold_steps=2)
        # Push west and sweep south so the hinged leaf swings wide (>82 deg) clear of the doorway.
        yield from self._move_until(0.32, sy, yaw, 0.54, 0.22, FINGER_PLUNGER, tol_xy=0.04, tol_yaw=0.05, tol_z=0.03, tol_reach=0.03, tol_finger=0.02, hold_steps=2, max_steps=450)
        yield from self._move_until(0.28, -0.32, yaw, 0.54, 0.24, FINGER_PLUNGER, tol_xy=0.04, tol_yaw=0.05, tol_z=0.03, tol_reach=0.03, tol_finger=0.02, hold_steps=2, max_steps=400)
        # Retract arm and step back out onto the east lawn cleanly.
        yield from self._move_until(0.32, 0.08, yaw, CARRY_Z, 0.0, FINGER_OPEN, tol_xy=0.04, tol_yaw=0.05, tol_z=0.02, tol_reach=0.02, tol_finger=0.02, hold_steps=2)
        yield from self._move_until(0.92, 0.08, yaw, CARRY_Z, 0.0, FINGER_OPEN, tol_xy=0.04, tol_yaw=0.05, tol_z=0.02, tol_reach=0.02, tol_finger=0.02, hold_steps=2)

    def press_faucet(self) -> Generator[None, None, None]:
        """Physically depresses the spring-loaded garden hose faucet outside the south tall hedge."""
        self.active_action = "press_faucet"
        fx, fy = self.layout["faucet"]
        sx, sy, yaw, reach = self._stand_for(fx, fy, "west", fx + 0.62)
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, FAUCET_POST_Z + 0.10, reach, FINGER_PLUNGER, tol_xy=0.010, tol_yaw=0.020, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, FAUCET_POST_Z + 0.036, reach, FINGER_PLUNGER, tol_xy=0.010, tol_yaw=0.020, tol_z=0.012, hold_steps=10, max_steps=320)
        yield from self.wait_s(0.15, label="press_faucet")
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, FINGER_OPEN, tol_xy=0.02, tol_yaw=0.04, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, FINGER_OPEN, tol_xy=0.02, tol_yaw=0.04, hold_steps=2)

    def pick_item(self, name: str, from_side: str = "west") -> Generator[None, None, None]:
        self.active_action = f"grasp:{name}"
        ix, iy, iz = self.item_pos(name)
        grasp_z = max(BENCH_Z + 0.022, iz)
        if from_side == "west":  # stands in yard west of bench, reaches +X
            sx, sy, yaw, reach = self._stand_for(ix, iy, "east", -0.44)
        else:  # east shortcut reaching -X straight over the low hedge
            sx, sy, yaw, reach = self._stand_for(ix, iy, "west", 0.80)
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

    def place_on_blanket(self, name: str) -> Generator[None, None, None]:
        self.active_action = f"place:{name}"
        tx, ty = self.layout["blanket_slots"][name]
        drop_z = BLANKET_Z + max(0.042, ITEM_DIMS[name][2] + 0.022)
        sx, sy, yaw, reach = self._stand_for(tx, ty, "east", 0.78)
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, drop_z + 0.080, reach, FINGER_CLOSE, tol_xy=0.014, tol_yaw=0.022, tol_finger=0.04, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, drop_z, reach, FINGER_CLOSE, tol_xy=0.012, tol_yaw=0.022, tol_z=0.012, tol_finger=0.04, hold_steps=3)
        for _ in range(22):
            if self.game.over:
                return
            self.step_ctrl(sx, sy, yaw, drop_z, reach, FINGER_OPEN)
            yield
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, FINGER_OPEN, tol_finger=0.02, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, FINGER_OPEN, tol_finger=0.02, hold_steps=2)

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
                for k in ("joint_gripper_slide", "gate_hinge", "faucet_slide", "gard_x", "gard_y", "gard_yaw")
            ],
            "gardener_state": self.gardener_fsm.state,
            "items": {n: [round(float(v), 4) for v in self.item_pos(n)] for n in self.item_names},
            "delivered": sorted(self.game.delivered),
            "gate_opened": self.game.gate_opened,
            "score": self.game.score,
            "benchmark_score": self.game.benchmark_score,
        }
