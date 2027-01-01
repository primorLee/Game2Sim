"""MuJoCo garden world for Untitled Goose Game picnic heist."""

import math
from pathlib import Path
from typing import Dict, Generator, Iterable, List, Optional, Tuple

import mujoco
import numpy as np

from env.detect import CrossingTracker, Held, inside_xy, seen
from env.gardener import GardenerFSM
from env.layout import (
    BENCH_Z,
    BLANKET_CENTER,
    BLANKET_HALF,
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
BLANKET_Z = 0.006
FAUCET_POST_Z = 0.280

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


def build_xml(layout: dict, timestep: float = STEP_S) -> str:
    fx, fy = layout["faucet"]
    sx, sy = layout["sprinkler"]
    gx, gy = layout["gardener_patrol_x"], layout["gardener_start_y"]

    item_bodies: List[str] = []
    for name, (ix, iy, iz) in layout["items"].items():
        hx, hy, hz = ITEM_DIMS[name]
        mass = ITEM_MASS[name]
        if name == "sandwich":
            vis = (
                f'<geom name="{name}_b1" type="box" pos="0 0 {-hz * 0.55:.4f}" size="{hx} {hy} {hz * 0.40:.4f}" rgba="0.86 0.72 0.46 1" contype="0" conaffinity="0"/>'
                f'<geom name="{name}_fill" type="box" pos="0 0 0" size="{hx * 0.96:.4f} {hy * 0.96:.4f} {hz * 0.22:.4f}" rgba="0.28 0.68 0.26 1" contype="0" conaffinity="0"/>'
                f'<geom name="{name}_b2" type="box" pos="0 0 {hz * 0.55:.4f}" size="{hx} {hy} {hz * 0.40:.4f}" rgba="0.88 0.74 0.48 1" contype="0" conaffinity="0"/>'
            )
        elif name == "apple":
            vis = (
                f'<geom name="{name}_vis" type="ellipsoid" size="{hx} {hy} {hz * 1.05:.4f}" rgba="0.84 0.16 0.14 1" contype="0" conaffinity="0"/>'
                f'<geom name="{name}_stem" type="cylinder" pos="0 0 {hz * 1.0:.4f}" size="0.003 0.008" rgba="0.34 0.22 0.10 1" contype="0" conaffinity="0"/>'
            )
        elif name == "carrot":
            vis = (
                f'<geom name="{name}_vis" type="box" size="{hx} {hy} {hz}" rgba="0.94 0.46 0.10 1" contype="0" conaffinity="0"/>'
                f'<geom name="{name}_leaf" type="box" pos="0 {hy * 0.95:.4f} 0" size="0.012 0.010 0.006" rgba="0.24 0.62 0.22 1" contype="0" conaffinity="0"/>'
            )
        elif name == "jam":
            vis = (
                f'<geom name="{name}_vis" type="cylinder" size="{hx * 0.95:.4f} {hz}" rgba="0.62 0.14 0.34 1" contype="0" conaffinity="0"/>'
                f'<geom name="{name}_lid" type="cylinder" pos="0 0 {hz * 0.85:.4f}" size="{hx * 0.98:.4f} 0.005" rgba="0.92 0.88 0.78 1" contype="0" conaffinity="0"/>'
            )
        else:  # thermos
            vis = (
                f'<geom name="{name}_vis" type="cylinder" size="{hx * 0.92:.4f} {hz}" rgba="0.22 0.44 0.68 1" contype="0" conaffinity="0"/>'
                f'<geom name="{name}_cap" type="cylinder" pos="0 0 {hz * 0.85:.4f}" size="{hx * 0.96:.4f} 0.006" rgba="0.80 0.82 0.85 1" contype="0" conaffinity="0"/>'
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

    bcx, bcy = BLANKET_CENTER
    bhx, bhy = BLANKET_HALF
    # Visual-only foliage tufts along hedges, cobblestone path, and garden bed plantings.
    decor_geoms: List[str] = []
    for k, hy in enumerate((-1.48, -1.24, -1.00, -0.76, -0.56)):
        r = 0.08 + (k % 2) * 0.015
        decor_geoms.append(
            f'<geom name="hs_tuft_{k}" type="ellipsoid" pos="{HEDGE_X} {hy:.2f} {TALL_HEDGE_H + 0.01:.3f}" size="0.075 {r:.3f} 0.065" material="mat_hedge" contype="0" conaffinity="0"/>'
        )
    for k, hy in enumerate((0.60, 0.84, 1.08, 1.32, 1.56)):
        decor_geoms.append(
            f'<geom name="hn_tuft_{k}" type="ellipsoid" pos="{HEDGE_X} {hy:.2f} {LOW_HEDGE_H + 0.005:.3f}" size="0.068 0.095 0.036" material="mat_hedge" contype="0" conaffinity="0"/>'
        )
    for k, hx_p in enumerate((-1.80, -1.20, -0.60, 0.0, 0.60, 1.20, 1.75)):
        decor_geoms.append(
            f'<geom name="wn_tuft_{k}" type="ellipsoid" pos="{hx_p:.2f} 1.82 0.85" size="0.22 0.11 0.08" material="mat_hedge" contype="0" conaffinity="0"/>'
        )
    # Cobblestone stepping path leading through the open doorway (Y=0.12)
    for k, sx_p in enumerate((-0.78, -0.46, -0.14, 0.18, 0.56, 0.88, 1.20, 1.50)):
        decor_geoms.append(
            f'<geom name="step_stone_{k}" type="cylinder" pos="{sx_p:.2f} {0.10 + (k % 2) * 0.05:.2f} 0.003" size="{0.11 + (k % 3) * 0.01:.3f} 0.003" material="mat_stone" contype="0" conaffinity="0"/>'
        )
    # Raised garden bed cabbages & tulips along west wall (clear of gardener patrol & shed)
    for k, gy_p in enumerate((-0.62, -0.36, -0.10, 0.16, 0.42)):
        decor_geoms.append(
            f'<geom name="cabbage_{k}" type="sphere" pos="-1.86 {gy_p:.2f} 0.17" size="0.068" rgba="{0.28 + (k % 2) * 0.05:.2f} 0.62 0.28 1" contype="0" conaffinity="0"/>'
        )
    for k, ty_p in enumerate((0.92, 1.12, 1.32, 1.52)):
        col = "0.88 0.22 0.22 1" if k % 2 == 0 else "0.94 0.78 0.18 1"
        decor_geoms.append(
            f'<geom name="stem_{k}" type="cylinder" pos="-0.60 {ty_p:.2f} 0.14" size="0.008 0.06" rgba="0.22 0.52 0.20 1" contype="0" conaffinity="0"/>'
            f'<geom name="tulip_{k}" type="sphere" pos="-0.60 {ty_p:.2f} 0.21" size="0.028" rgba="{col}" contype="0" conaffinity="0"/>'
        )

    return f"""<mujoco model="untitled_goose_game_picnic">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="{timestep}" gravity="0 0 -9.81" cone="elliptic" impratio="10" integrator="implicitfast"/>

  <visual>
    <global offwidth="1280" offheight="720"/>
    <headlight ambient="0.14 0.16 0.14" diffuse="0.30 0.29 0.26" specular="0.12 0.12 0.12"/>
    <quality shadowsize="2048"/>
    <rgba haze="0.68 0.80 0.88 1"/>
  </visual>

  <asset>
    <texture name="tex_sky" type="skybox" builtin="gradient" rgb1="0.58 0.78 0.96" rgb2="0.90 0.94 0.96" width="512" height="512"/>
    <texture name="tex_grass" type="2d" file="lawn_grass.png"/>
    <material name="mat_grass" texture="tex_grass" texrepeat="6 5" roughness="0.94" specular="0.04"/>
    <texture name="tex_blanket" type="2d" file="gingham.png"/>
    <material name="mat_blanket" texture="tex_blanket" texrepeat="3 4" roughness="0.88" specular="0.06"/>
    <texture name="tex_hedge" type="2d" file="hedge_leaf.png"/>
    <material name="mat_hedge" texture="tex_hedge" texuniform="true" texrepeat="2 2" roughness="0.94" specular="0.04"/>
    <texture name="tex_wood" type="2d" file="timber_wood.png"/>
    <material name="mat_wood" texture="tex_wood" texuniform="true" texrepeat="2 2" roughness="0.72" specular="0.12"/>
    <material name="mat_gate" texture="tex_wood" texuniform="true" texrepeat="2 2" rgba="0.96 0.90 0.82 1" roughness="0.66"/>
    <texture name="tex_stone" type="2d" file="stone_wall.png"/>
    <material name="mat_stone" texture="tex_stone" texuniform="true" texrepeat="2 2" roughness="0.86" specular="0.08"/>
    <texture name="tex_soil" type="2d" file="soil_bed.png"/>
    <material name="mat_soil" texture="tex_soil" texuniform="true" texrepeat="2 2" roughness="0.96" specular="0.02"/>
    <material name="mat_robot" rgba="0.92 0.92 0.90 1" roughness="0.30" specular="0.45"/>
    <material name="mat_robot_trim" rgba="0.92 0.54 0.14 1" roughness="0.35"/>
    <material name="mat_metal" rgba="0.66 0.69 0.72 1" roughness="0.28" specular="0.6"/>
    <material name="mat_brass" rgba="0.86 0.68 0.22 1" roughness="0.20" specular="0.78"/>
  </asset>

  <worldbody>
    <light name="sun_key" pos="1.9 -1.8 3.6" dir="-0.40 0.36 -0.84" diffuse="1.02 0.96 0.84"
           specular="0.26 0.24 0.22" castshadow="true"/>
    <light name="sky_fill" pos="-1.6 1.4 2.8" dir="0.32 -0.22 -0.92" diffuse="0.38 0.44 0.54"
           specular="0.08 0.08 0.08" castshadow="false"/>

    <camera name="overview_cam" pos="0.15 -3.45 3.12" xyaxes="1 0 0 0 0.67 0.74" fovy="47"/>

    <geom name="ground" type="plane" size="10.0 10.0 0.05" material="mat_grass" friction="1.0 0.005 0.001"/>

    <!-- Garden boundary walls -->
    <geom name="wall_west" type="box" pos="-2.15 0.09 0.42" size="0.08 1.77 0.42" material="mat_hedge"/>
    <geom name="wall_north" type="box" pos="-0.05 1.82 0.42" size="2.18 0.08 0.42" material="mat_hedge"/>
    <geom name="wall_south" type="box" pos="-0.05 -1.64 0.42" size="2.18 0.08 0.42" material="mat_hedge"/>
    <geom name="wall_east" type="box" pos="2.05 0.09 0.42" size="0.08 1.77 0.42" material="mat_stone"/>
    <geom name="wall_east_cap" type="box" pos="2.05 0.09 0.86" size="0.11 1.79 0.03" rgba="0.72 0.69 0.63 1" contype="0" conaffinity="0"/>

    <!-- Detailed garden shed in NW corner (visual-only roof, door, window, pots) -->
    <geom name="shed" type="box" pos="-1.75 1.15 0.42" size="0.28 0.38 0.42" material="mat_wood"/>
    <geom name="shed_roof_l" type="box" pos="-1.90 1.15 0.90" euler="0 -0.45 0" size="0.22 0.43 0.03" rgba="0.44 0.22 0.16 1" contype="0" conaffinity="0"/>
    <geom name="shed_roof_r" type="box" pos="-1.60 1.15 0.90" euler="0 0.45 0" size="0.22 0.43 0.03" rgba="0.44 0.22 0.16 1" contype="0" conaffinity="0"/>
    <geom name="shed_door" type="box" pos="-1.466 1.05 0.34" size="0.008 0.14 0.32" rgba="0.34 0.22 0.14 1" contype="0" conaffinity="0"/>
    <geom name="shed_knob" type="sphere" pos="-1.452 1.14 0.33" size="0.016" material="mat_brass" contype="0" conaffinity="0"/>
    <geom name="shed_win_f" type="box" pos="-1.466 1.36 0.56" size="0.010 0.09 0.09" rgba="0.90 0.88 0.84 1" contype="0" conaffinity="0"/>
    <geom name="shed_win_g" type="box" pos="-1.462 1.36 0.56" size="0.006 0.072 0.072" rgba="0.56 0.72 0.82 1" contype="0" conaffinity="0"/>
    <geom name="pot_1" type="cylinder" pos="-1.38 0.72 0.07" size="0.065 0.07" rgba="0.72 0.36 0.22 1" contype="0" conaffinity="0"/>
    <geom name="pot_1_plant" type="sphere" pos="-1.38 0.72 0.17" size="0.068" material="mat_hedge" contype="0" conaffinity="0"/>
    <geom name="can_body" type="cylinder" pos="-1.38 1.56 0.09" size="0.065 0.09" rgba="0.48 0.56 0.58 1" contype="0" conaffinity="0"/>
    <geom name="can_spout" type="cylinder" pos="-1.31 1.56 0.13" euler="0 0.9 0" size="0.012 0.07" rgba="0.48 0.56 0.58 1" contype="0" conaffinity="0"/>

    <!-- Raised timber garden beds (visual-only along west & north walls) -->
    <geom name="bed_w_frame" type="box" pos="-1.86 -0.10 0.07" size="0.18 0.72 0.07" material="mat_wood" contype="0" conaffinity="0"/>
    <geom name="bed_w_soil" type="box" pos="-1.86 -0.10 0.132" size="0.145 0.68 0.012" material="mat_soil" contype="0" conaffinity="0"/>
    <geom name="bed_n_frame" type="box" pos="-0.60 1.22 0.06" size="0.12 0.44 0.06" material="mat_wood" contype="0" conaffinity="0"/>
    <geom name="bed_n_soil" type="box" pos="-0.60 1.22 0.112" size="0.09 0.40 0.012" material="mat_soil" contype="0" conaffinity="0"/>

    <!-- Visual garden hose leading under hedge from faucet to sprinkler -->
    <geom name="hose_e" type="cylinder" pos="{(fx + 0.40) * 0.5:.3f} {fy:.3f} 0.016" euler="0 1.5708 0" size="0.016 {abs(fx - 0.40) * 0.5:.3f}" rgba="0.18 0.50 0.24 1" contype="0" conaffinity="0"/>
    <geom name="hose_w" type="cylinder" pos="{(0.40 + sx) * 0.5:.3f} {(fy + sy) * 0.5:.3f} 0.016" euler="0 1.5708 0" size="0.016 {abs(0.40 - sx) * 0.5:.3f}" rgba="0.18 0.50 0.24 1" contype="0" conaffinity="0"/>
    {"".join(decor_geoms)}

    <!-- Divider along X = 0.40: tall hedge south, hinged gate center, low hedge north -->
    <geom name="hedge_south" type="box" pos="{HEDGE_X} -1.03 {TALL_HEDGE_H * 0.5:.4f}"
          size="0.05 0.57 {TALL_HEDGE_H * 0.5:.4f}" material="mat_hedge"/>
    <geom name="low_hedge_north" type="box" pos="{HEDGE_X} 1.11 {LOW_HEDGE_H * 0.5:.4f}"
          size="0.05 0.65 {LOW_HEDGE_H * 0.5:.4f}" material="mat_hedge"/>
    <geom name="gate_post_s" type="box" pos="{HEDGE_X} -0.46 0.22" size="0.06 0.03 0.22" material="mat_wood"/>
    <geom name="gate_post_n" type="box" pos="{HEDGE_X} 0.46 0.22" size="0.06 0.03 0.22" material="mat_wood"/>
    <geom name="post_cap_s" type="box" pos="{HEDGE_X} -0.46 0.455" size="0.072 0.042 0.015" material="mat_wood" contype="0" conaffinity="0"/>
    <geom name="post_cap_n" type="box" pos="{HEDGE_X} 0.46 0.455" size="0.072 0.042 0.015" material="mat_wood" contype="0" conaffinity="0"/>

    <!-- Physical hinged garden gate (swings west into the yard when pushed from east lawn) -->
    <body name="garden_gate" pos="{HEDGE_X} -0.42 0.0">
      <joint name="gate_hinge" type="hinge" axis="0 0 1" range="0.0 1.65" damping="1.2" frictionloss="0.45"/>
      <geom name="gate_leaf" type="box" pos="0.0 0.42 0.24" size="0.025 0.39 0.20" mass="1.8"
            material="mat_gate" friction="0.6 0.005 0.001"/>
      <geom name="gate_rail_top" type="box" pos="0.0 0.42 0.38" size="0.032 0.39 0.022" mass="0" rgba="0.48 0.32 0.18 1" contype="0" conaffinity="0"/>
      <geom name="gate_rail_bot" type="box" pos="0.0 0.42 0.10" size="0.032 0.39 0.022" mass="0" rgba="0.48 0.32 0.18 1" contype="0" conaffinity="0"/>
      <geom name="gate_brace" type="box" pos="0.0 0.42 0.24" euler="0.34 0 0" size="0.028 0.36 0.018" mass="0" rgba="0.46 0.30 0.16 1" contype="0" conaffinity="0"/>
      <geom name="gate_hinge_t" type="box" pos="0.0 0.05 0.38" size="0.035 0.055 0.014" mass="0" rgba="0.22 0.22 0.24 1" contype="0" conaffinity="0"/>
      <geom name="gate_hinge_b" type="box" pos="0.0 0.05 0.10" size="0.035 0.055 0.014" mass="0" rgba="0.22 0.22 0.24 1" contype="0" conaffinity="0"/>
    </body>

    <!-- Garden bench holding the 5 picnic items -->
    <geom name="bench_base" type="box" pos="0.18 1.02 {BENCH_Z * 0.5 - 0.01:.4f}"
          size="0.14 0.48 {BENCH_Z * 0.5 - 0.01:.4f}" material="mat_wood"/>
    <geom name="bench_top" type="box" pos="0.18 1.02 {BENCH_Z - 0.01:.4f}"
          size="0.16 0.50 0.01" material="mat_wood" friction="1.1 0.005 0.001"/>
    <geom name="bench_trim" type="box" pos="0.18 1.02 {BENCH_Z - 0.025:.4f}" size="0.168 0.508 0.008" rgba="0.40 0.26 0.14 1" contype="0" conaffinity="0"/>

    <!-- Woven red-and-cream gingham picnic blanket on east lawn -->
    <geom name="picnic_blanket" type="box" pos="{bcx} {bcy} {BLANKET_Z * 0.5:.4f}"
          size="{bhx} {bhy} {BLANKET_Z * 0.5:.4f}" material="mat_blanket" friction="1.1 0.005 0.001"/>
    <geom name="picnic_basket_prop" type="box" pos="1.78 1.38 0.11" size="0.12 0.16 0.11" material="mat_wood" contype="0" conaffinity="0"/>
    <geom name="picnic_basket_lid" type="box" pos="1.78 1.38 0.225" size="0.13 0.17 0.018" rgba="0.68 0.48 0.26 1" contype="0" conaffinity="0"/>

    <!-- Sprinkler target in SW yard -->
    <geom name="sprinkler_base" type="cylinder" pos="{sx} {sy} 0.03" size="0.08 0.03" rgba="0.22 0.52 0.78 1" contype="0" conaffinity="0"/>
    <geom name="sprinkler_ring" type="cylinder" pos="{sx} {sy} 0.006" size="0.22 0.004" rgba="0.30 0.66 0.90 0.45" contype="0" conaffinity="0"/>

    <!-- Spring-loaded hose faucet outside south tall hedge -->
    <body name="faucet_base" pos="{fx:.4f} {fy:.4f} 0.0">
      <geom name="faucet_post" type="cylinder" pos="0 0 {FAUCET_POST_Z * 0.5:.4f}" size="0.055 {FAUCET_POST_Z * 0.5:.4f}" material="mat_stone"/>
      <body name="faucet_plunger" pos="0 0 {FAUCET_POST_Z:.4f}">
        <joint name="faucet_slide" type="slide" axis="0 0 1" range="-0.024 0.0" stiffness="200" damping="8"/>
        <geom name="faucet_cap" type="cylinder" pos="0 0 0.016" size="0.050 0.016" mass="0.10" material="mat_brass"/>
        <geom name="faucet_knob" type="cylinder" pos="0 0 0.038" size="0.020 0.008" mass="0.02" rgba="0.18 0.52 0.86 1"/>
      </body>
    </body>

    <!-- Patrolling gardener (mass-bearing body controlled by GardenerFSM) -->
    <body name="gardener" pos="0.0 0.0 0.0">
      <joint name="gard_x" type="slide" axis="1 0 0" range="-1.95 -0.60" damping="40"/>
      <joint name="gard_y" type="slide" axis="0 1 0" range="-1.45 1.35" damping="40"/>
      <joint name="gard_yaw" type="hinge" axis="0 0 1" limited="false" damping="12"/>
      <geom name="gard_body" type="cylinder" pos="0 0 0.28" size="0.14 0.26" mass="65.0" rgba="0.22 0.44 0.26 1"/>
      <geom name="gard_head" type="sphere" pos="0 0 0.60" size="0.10" mass="4.0" rgba="0.90 0.74 0.58 1"/>
      <geom name="gard_hat_brim" type="cylinder" pos="0 0 0.66" size="0.19 0.015" rgba="0.86 0.74 0.42 1" contype="0" conaffinity="0"/>
      <geom name="gard_hat_top" type="cylinder" pos="0 0 0.71" size="0.11 0.05" rgba="0.82 0.68 0.36 1" contype="0" conaffinity="0"/>
      <geom name="gard_nose" type="box" pos="0.12 0 0.58" size="0.04 0.03 0.03" rgba="0.88 0.52 0.32 1" contype="0" conaffinity="0"/>
      <geom name="gard_cone_l" type="box" pos="0.72 0.42 0.012" euler="0 0 0.52" size="0.72 0.018 0.004" rgba="0.94 0.42 0.16 0.65" contype="0" conaffinity="0"/>
      <geom name="gard_cone_r" type="box" pos="0.72 -0.42 0.012" euler="0 0 -0.52" size="0.72 0.018 0.004" rgba="0.94 0.42 0.16 0.65" contype="0" conaffinity="0"/>
    </body>

    <!-- Wheeled gripper robot ("goosebot") -->
    <body name="goosebot" pos="0.0 0.0 0.0">
      <joint name="base_x" type="slide" axis="1 0 0" range="-0.85 1.75" damping="40"/>
      <joint name="base_y" type="slide" axis="0 1 0" range="-1.42 1.60" damping="40"/>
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
    <exclude body1="faucet_base" body2="faucet_plunger"/>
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
    <position name="act_gx" joint="gard_x" kp="450" kv="85" forcerange="-180 180"/>
    <position name="act_gy" joint="gard_y" kp="450" kv="85" forcerange="-180 180"/>
    <position name="act_gyaw" joint="gard_yaw" kp="160" kv="30" forcerange="-60 60"/>
  </actuator>
</mujoco>
"""


class GardenWorld:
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
            "base_x", "base_y", "base_yaw", "lift_z", "reach_x",
            "left_finger", "right_finger", "gate_hinge", "faucet_slide",
            "gard_x", "gard_y", "gard_yaw",
        )
        self.j_ids = {n: mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, n) for n in names}
        self.q_adr = {k: int(self.model.jnt_qposadr[v]) for k, v in self.j_ids.items()}
        self.item_bodies = {
            n: mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, n)
            for n in self.layout["items"].keys()
        }
        self.robot_body_id = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, "goosebot")
        self.gardener_body_id = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, "gardener")

    def _init_cmd_from_qpos(self) -> None:
        rx, ry, ryaw = self.layout["robot"]
        gx, gy, gyaw = self.gardener_fsm.x, self.gardener_fsm.y, self.gardener_fsm.yaw
        self.data.qpos[self.q_adr["base_x"]] = rx
        self.data.qpos[self.q_adr["base_y"]] = ry
        self.data.qpos[self.q_adr["base_yaw"]] = ryaw
        self.data.qpos[self.q_adr["lift_z"]] = CARRY_Z - WRIST_BASE_Z
        self.data.qpos[self.q_adr["reach_x"]] = 0.0
        self.data.qpos[self.q_adr["left_finger"]] = FINGER_OPEN
        self.data.qpos[self.q_adr["right_finger"]] = FINGER_OPEN
        self.data.qpos[self.q_adr["gard_x"]] = gx
        self.data.qpos[self.q_adr["gard_y"]] = gy
        self.data.qpos[self.q_adr["gard_yaw"]] = gyaw
        self.ctrl_cmd[:] = [rx, ry, ryaw, CARRY_Z - WRIST_BASE_Z, 0.0, FINGER_OPEN, FINGER_OPEN, gx, gy, gyaw]
        self.data.ctrl[:] = self.ctrl_cmd

    def joint(self, name: str) -> float:
        return float(self.data.qpos[self.q_adr[name]])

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
        self.ctrl_cmd[7] = gx
        self.ctrl_cmd[8] = gy
        dyaw = _wrap_angle(gyaw - self.ctrl_cmd[9])
        self.ctrl_cmd[9] += max(-4.0 * self.dt, min(4.0 * self.dt, dyaw))

    def step_ctrl(self, target_x, target_y, target_yaw, target_z, target_reach, target_finger):
        tx = _slew(self.ctrl_cmd[0], target_x, MAX_VX, self.dt)
        ty = _slew(self.ctrl_cmd[1], target_y, MAX_VX, self.dt)
        dyaw = _wrap_angle(target_yaw - self.ctrl_cmd[2])
        tyaw = self.ctrl_cmd[2] + max(-MAX_YAW * self.dt, min(MAX_YAW * self.dt, dyaw))
        t_lift = max(LIFT_MIN, min(LIFT_MAX, target_z - WRIST_BASE_Z))
        lift = _slew(self.ctrl_cmd[3], t_lift, MAX_LIFT, self.dt)
        reach = _slew(self.ctrl_cmd[4], max(REACH_MIN, min(REACH_MAX, target_reach)), MAX_REACH, self.dt)
        finger = _slew(self.ctrl_cmd[5], max(0.0, min(0.055, target_finger)), MAX_FINGER, self.dt)
        self.ctrl_cmd[:7] = [tx, ty, tyaw, lift, reach, finger, finger]
        self._update_gardener()
        self.data.ctrl[:] = self.ctrl_cmd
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
        eye = np.array([gx, gy, 0.56], dtype=float)
        target = np.array([rx, ry, 0.32], dtype=float)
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
            if hit_body != self.robot_body_id and hit_body not in self.item_body_set:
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
        rx, ry, ryaw = self.joint("base_x"), self.joint("base_y"), self.joint("base_yaw")
        grip_off = GRIP_BASE_OFFSET_X + self.joint("reach_x")
        grip_xy = (rx + grip_off * math.cos(ryaw), ry + grip_off * math.sin(ryaw))
        for name in self.item_names:
            px, py, pz = self.item_pos(name)
            cross = self.crossings[name].step(px, py, self.game.gate_opened)
            if cross == "over_hedge_pass":
                self.game.happen("over_hedge_pass", item=name, cross_y=round(py, 3))

            near_gripper = math.hypot(px - grip_xy[0], py - grip_xy[1]) <= 0.12
            released = (not near_gripper) or (self.joint("left_finger") > ITEM_DIMS[name][1] + 0.004)
            on_blanket = (
                inside_xy((px, py), BLANKET_CENTER, BLANKET_HALF)
                and pz <= BLANKET_Z + ITEM_DIMS[name][2] + 0.020
                and released
            )
            ev = self.placed_held[name].step(self.dt, on_blanket)
            if ev == "began":
                self.game.happen("item_delivered", item=name)
            elif ev == "ended":
                self.game.happen("item_removed", item=name)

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

    def drive_to(self, x: float, y: float, yaw: float) -> Generator[None, None, None]:
        """Corridor router: crosses the divider hedge through the doorway at Y=0.12 and skirts the blanket."""
        self.active_action = "drive"
        finger = self.ctrl_cmd[5]
        cx, cy = self.joint("base_x"), self.joint("base_y")
        if self.joint("reach_x") >= 0.015 or abs(self.joint("lift_z") + WRIST_BASE_Z - CARRY_Z) >= 0.025:
            yield from self._move_until(
                self.ctrl_cmd[0], self.ctrl_cmd[1], self.ctrl_cmd[2],
                CARRY_Z, 0.0, finger, tol_xy=0.05, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=2,
            )
            cx, cy = self.joint("base_x"), self.joint("base_y")

        # Opposite sides of hedge divider X=0.40 -> cross straight through doorway at Y=0.12.
        if (cx < HEDGE_X < x) or (x < HEDGE_X < cx):
            entry_x = 0.76 if cx > HEDGE_X else -0.32
            exit_x = -0.32 if cx > HEDGE_X else 0.76
            cross_yaw = math.pi if cx > HEDGE_X else 0.0
            if abs(cy - 0.12) > 0.12:
                yield from self._move_until(entry_x, 0.12, cross_yaw, CARRY_Z, 0.0, finger, tol_xy=0.05, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=1)
            yield from self._move_until(exit_x, 0.12, cross_yaw, CARRY_Z, 0.0, finger, tol_xy=0.05, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=1)
        elif cx > HEDGE_X and x > HEDGE_X and ((cy > 0.35 and y < 0.25) or (cy < 0.25 and y > 0.35)):
            yield from self._move_until(0.74, 0.20, yaw, CARRY_Z, 0.0, finger, tol_xy=0.05, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=1)

        yield from self._move_until(x, y, yaw, CARRY_Z, 0.0, finger, tol_xy=0.02, tol_z=0.02, tol_reach=0.02, tol_finger=0.04, hold_steps=2)

    def open_gate(self) -> Generator[None, None, None]:
        """Physically pushes the hinged garden gate open from the east lawn flat into the yard."""
        self.active_action = "open_gate"
        yield from self._move_until(0.84, 0.06, math.pi, CARRY_Z, 0.0, FINGER_PLUNGER, tol_xy=0.03, tol_z=0.02, tol_reach=0.02, tol_finger=0.02, hold_steps=2)
        yield from self._move_until(0.84, 0.06, math.pi, 0.28, 0.16, FINGER_PLUNGER, tol_z=0.02, tol_reach=0.02, tol_finger=0.02, hold_steps=2)
        # Push west then sweep south so the hinged leaf swings flat to its stop.
        yield from self._move_until(0.06, 0.06, math.pi, 0.28, 0.16, FINGER_PLUNGER, tol_xy=0.04, tol_z=0.03, tol_reach=0.03, tol_finger=0.02, hold_steps=2, max_steps=450)
        yield from self._move_until(0.06, -0.18, math.pi, 0.28, 0.16, FINGER_PLUNGER, tol_xy=0.04, tol_z=0.03, tol_reach=0.03, tol_finger=0.02, hold_steps=2, max_steps=350)
        yield from self._move_until(0.06, 0.12, math.pi, CARRY_Z, 0.0, FINGER_OPEN, tol_xy=0.04, tol_z=0.02, tol_reach=0.02, tol_finger=0.02, hold_steps=2)
        # Step back out onto the east lawn cleanly.
        yield from self._move_until(0.80, 0.12, 0.0, CARRY_Z, 0.0, FINGER_OPEN, tol_xy=0.04, tol_z=0.02, tol_reach=0.02, tol_finger=0.02, hold_steps=2)

    def press_faucet(self) -> Generator[None, None, None]:
        """Physically depresses the spring-loaded garden hose faucet outside the south tall hedge."""
        self.active_action = "press_faucet"
        fx, fy = self.layout["faucet"]
        sx, sy, yaw = fx + 0.44, fy, math.pi
        reach = abs(fx - sx) - GRIP_BASE_OFFSET_X
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, FAUCET_POST_Z + 0.095, reach, FINGER_PLUNGER, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, FAUCET_POST_Z + 0.028, reach, FINGER_PLUNGER, tol_z=0.012, hold_steps=10, max_steps=300)
        yield from self.wait_s(0.15, label="press_faucet")
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, FINGER_OPEN, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, FINGER_OPEN, hold_steps=2)

    def pick_item(self, name: str, from_side: str = "west") -> Generator[None, None, None]:
        self.active_action = f"grasp:{name}"
        ix, iy, iz = self.item_pos(name)
        if from_side == "west":
            sx, sy, yaw = -0.32, iy, 0.0
            reach = abs(ix - sx) - GRIP_BASE_OFFSET_X
        else:  # east shortcut reaching straight over the 0.22 m low hedge
            sx, sy, yaw = 0.72, iy, math.pi
            reach = abs(sx - ix) - GRIP_BASE_OFFSET_X
        reach = max(REACH_MIN, min(REACH_MAX, reach))
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, iz + 0.065, reach, FINGER_OPEN, tol_z=0.008, tol_reach=0.008, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, iz, reach, FINGER_OPEN, tol_z=0.005, tol_reach=0.006, hold_steps=3)
        self.active_action = f"close:{name}"
        for _ in range(28):
            if self.game.over:
                return
            self.step_ctrl(sx, sy, yaw, iz, reach, FINGER_CLOSE)
            yield
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, FINGER_CLOSE, tol_finger=0.04, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, FINGER_CLOSE, tol_finger=0.04, hold_steps=2)

    def place_on_blanket(self, name: str) -> Generator[None, None, None]:
        self.active_action = f"place:{name}"
        tx, ty = self.layout["blanket_slots"][name]
        tz = BLANKET_Z + ITEM_DIMS[name][2]
        sx, sy, yaw = tx - 0.44, ty, 0.0
        reach = max(REACH_MIN, min(REACH_MAX, abs(tx - sx) - GRIP_BASE_OFFSET_X))
        yield from self.drive_to(sx, sy, yaw)
        yield from self._move_until(sx, sy, yaw, 0.16, reach, FINGER_CLOSE, tol_finger=0.04, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, tz + 0.006, reach, FINGER_CLOSE, tol_z=0.008, tol_finger=0.04, hold_steps=3)
        for _ in range(18):
            if self.game.over:
                return
            self.step_ctrl(sx, sy, yaw, tz + 0.006, reach, FINGER_OPEN)
            yield
        yield from self._move_until(sx, sy, yaw, CARRY_Z, reach, FINGER_OPEN, hold_steps=2)
        yield from self._move_until(sx, sy, yaw, CARRY_Z, 0.0, FINGER_OPEN, hold_steps=2)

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
            "q": [round(self.joint(k), 4) for k in ("base_x", "base_y", "base_yaw", "lift_z", "reach_x", "left_finger", "gate_hinge", "faucet_slide", "gard_x", "gard_y", "gard_yaw")],
            "gardener_state": self.gardener_fsm.state,
            "items": {n: [round(float(v), 4) for v in self.item_pos(n)] for n in self.item_names},
            "delivered": sorted(self.game.delivered),
            "gate_opened": self.game.gate_opened,
            "score": self.game.score,
            "benchmark_score": self.game.benchmark_score,
        }
