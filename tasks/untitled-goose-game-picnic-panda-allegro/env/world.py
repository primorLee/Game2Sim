"""MuJoCo garden world for Untitled Goose Game picnic heist (Franka Emika Panda + Wonik Allegro Hand (16-DoF dexterous))."""

import math
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Generator, Iterable, List, Tuple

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
from env.panda_allegro_rig import ALLEGRO_FIST, ALLEGRO_OPEN, ALLEGRO_PINCH_TIGHT, PANDA_DOWN_SEED, PandaAllegroRig, desired_ee_mat, load_panda_allegro_xml_root

STEP_S = 0.002
SUBSTEPS = 5  # 100 Hz control updates
CTRL_DT = STEP_S * SUBSTEPS
CARRY_Z = 0.800
FAUCET_POST_Z = 0.560

DOWNLOADS_DIR = Path(__file__).resolve().parents[1] / "downloads"
PANDA_XML = DOWNLOADS_DIR / "franka_emika_panda" / "panda_nohand.xml"
ALLEGRO_XML = DOWNLOADS_DIR / "wonik_allegro" / "right_hand.xml"
DOWN_SEED = PANDA_DOWN_SEED
GRIP_OPEN_ARR = ALLEGRO_OPEN.copy()
GRIP_CLOSE_ARR = ALLEGRO_PINCH_TIGHT.copy()
GRIP_PLUNGER_ARR = ALLEGRO_FIST.copy()
PLACE_RELEASE_ARR = GRIP_OPEN_ARR
PLACE_OPEN_SPEED = 6.0
CARRY_R = 0.36
MAX_ARM_V = 2.4
EMPTY_BASE_V = 1.05
EMPTY_YAW_V = 2.4
CARRY_BASE_V = 0.62
CARRY_YAW_V = 1.3
GRASP_Z_OFF = 0.025
GRASP_MIN_Z = 0.038
DROP_Z_OFF = 0.050
# Measured ALLEGRO_PINCH_TIGHT closed-hand item center relative to open grasp_site in tool-down frame at GRASP_Z_OFF=0.025.
PLACE_OFFSET_LOCAL = (0.016, 0.011)
GATE_PUSH_Z = 0.440
FAUCET_PRESS_Z = 0.032
PICK_WEST_DIST = 0.50
PICK_WEST_WP_X = -0.34
PICK_EAST_X = 0.76
BLANKET_DIST = 0.50
BLANKET_MAX_X = 0.90
CLOSE_STEPS = 55
OPEN_STEPS = 36


def _wrap_angle(angle: float) -> float:
    return math.atan2(math.sin(angle), math.cos(angle))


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
    """Combines Franka Emika Panda + Wonik Allegro Hand (16-DoF dexterous) MJCF with the exact same textured English garden."""
    root, _ = load_panda_allegro_xml_root(PANDA_XML, ALLEGRO_XML, base_x_range=(-0.85, 1.75), base_y_range=(-1.42, 1.60), timestep=timestep)
    vis = root.find("visual")
    if vis is None:
        vis = ET.SubElement(root, "visual")
    hl = vis.find("headlight")
    if hl is None:
        hl = ET.SubElement(vis, "headlight")
    hl.set("ambient", "0.14 0.16 0.14")
    hl.set("diffuse", "0.24 0.24 0.22")
    hl.set("specular", "0.06 0.06 0.06")
    rgba_el = vis.find("rgba")
    if rgba_el is None:
        rgba_el = ET.SubElement(vis, "rgba")
    rgba_el.set("haze", "0.68 0.80 0.88 1")

    act = root.find("actuator")
    act.append(ET.Element("position", name="act_gx", joint="gard_x", kp="450", kv="85", forcerange="-180 180"))
    act.append(ET.Element("position", name="act_gy", joint="gard_y", kp="450", kv="85", forcerange="-180 180"))
    act.append(ET.Element("position", name="act_gyaw", joint="gard_yaw", kp="160", kv="30", forcerange="-60 60"))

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
        self._carrying = False
        self._last_record_t = -1.0
        self._renderer = None

        self.rig = PandaAllegroRig(self.model, self.data)
        self.gardener_fsm = GardenerFSM(
            patrol_x=self.layout["gardener_patrol_x"],
            start_y=self.layout["gardener_start_y"],
            sprinkler_xy=tuple(self.layout["sprinkler"]),
            distract_s=self.game.number["distract_s"],
        )
        self._init_ids()

        rx, ry, ryaw = self.layout["robot"]
        gx, gy, gyaw = self.gardener_fsm.x, self.gardener_fsm.y, self.gardener_fsm.yaw
        self.data.qpos[self.q_adr["gard_x"]] = gx
        self.data.qpos[self.q_adr["gard_y"]] = gy
        self.data.qpos[self.q_adr["gard_yaw"]] = gyaw
        self.gard_cmd = np.array([gx, gy, gyaw], dtype=float)
        self._apply_gardener_ctrl()

        ee_init = np.array([rx + CARRY_R * math.cos(ryaw), ry + CARRY_R * math.sin(ryaw), CARRY_Z], dtype=float)
        q0, _, _ = self.rig.solve_ik(rx, ry, ryaw, ee_init, desired_ee_mat(ryaw), seed_q=DOWN_SEED, iters=120)
        self.ctrl_cmd = self.rig.reset_pose(rx, ry, ryaw, arm_q=q0, hand_q=ALLEGRO_OPEN)
        self._apply_gardener_ctrl()
        mujoco.mj_forward(self.model, self.data)

        self.crossings = {n: CrossingTracker(HEDGE_X, GATE_HALF_Y) for n in self.item_names}
        self.placed_held = {n: Held(start_s=self.game.number["settle_s"], end_s=0.10) for n in self.item_names}
        self.faucet_held = Held(start_s=0.06, end_s=0.10)
        self.spot_held = Held(start_s=self.game.number["spot_hold_s"], end_s=0.10)

        for _ in range(20):
            self.step_idle(record=False, tick=False)

    def _init_ids(self) -> None:
        self.j_ids = {
            n: mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, n)
            for n in ("base_x", "base_y", "base_yaw", "gate_hinge", "faucet_slide", "gard_x", "gard_y", "gard_yaw")
        }
        self.q_adr = {k: int(self.model.jnt_qposadr[v]) for k, v in self.j_ids.items()}
        self.act_gx = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_ACTUATOR, "act_gx")
        self.act_gy = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_ACTUATOR, "act_gy")
        self.act_gyaw = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_ACTUATOR, "act_gyaw")
        self.item_names = list(self.layout["items"].keys())
        self.item_bodies = {
            n: mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, n)
            for n in self.item_names
        }
        self.item_body_set = set(self.item_bodies.values())
        self.gardener_body_id = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, "gardener")

    def _apply_gardener_ctrl(self) -> None:
        self.data.ctrl[self.act_gx] = self.gard_cmd[0]
        self.data.ctrl[self.act_gy] = self.gard_cmd[1]
        self.data.ctrl[self.act_gyaw] = self.gard_cmd[2]

    def _update_gardener(self) -> None:
        gx, gy, gyaw = self.gardener_fsm.step(self.dt)
        self.gard_cmd[0] = gx
        self.gard_cmd[1] = gy
        dyaw = _wrap_angle(gyaw - self.gard_cmd[2])
        self.gard_cmd[2] += max(-4.0 * self.dt, min(4.0 * self.dt, dyaw))
        self._apply_gardener_ctrl()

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
            "gardener": [round(self.joint("gard_x"), 3), round(self.joint("gard_y"), 3)],
            "items": {n: [round(v, 3) for v in self.item_pos(n)] for n in sorted(self.item_names)},
            "blanket_slots": {k: [round(v, 3) for v in p] for k, p in sorted(self.layout["blanket_slots"].items())},
            "faucet": [round(v, 3) for v in self.layout["faucet"]],
        }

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
        if tick:
            self._update_gardener()
        else:
            self._apply_gardener_ctrl()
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

    def _gardener_sees_robot(self) -> Tuple[bool, float]:
        rx, ry, _ = self.base_pose()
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
            if hit_body not in self.rig.robot_bodies and hit_body not in self.item_body_set:
                blocked = True
        spotted = seen(
            tuple(eye), facing, tuple(target),
            self.game.number["gardener_sight_m"],
            self.game.number["gardener_fov_half_deg"],
            blocked=blocked,
        )
        return spotted, dist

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

        # 4. Crossing & picnic blanket delivery checks using physical gripper contact.
        in_hand = self._in_hand_bodies()
        for name in self.item_names:
            px, py, pz = self.item_pos(name)
            cross = self.crossings[name].step(px, py, self.game.gate_opened)
            if cross == "over_hedge_pass":
                self.game.happen("over_hedge_pass", item=name, cross_y=round(py, 3))

            released = self.item_bodies[name] not in in_hand
            on_blanket = (
                inside_xy((px, py), BLANKET_CENTER, BLANKET_HALF)
                and pz <= BLANKET_Z + ITEM_DIMS[name][2] + 0.025
                and released
            )
            ev = self.placed_held[name].step(self.dt, on_blanket)
            if ev == "began":
                self.game.happen("item_delivered", item=name)
            elif ev == "ended":
                self.game.happen("item_removed", item=name)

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
        yield from self._wait_cmd(tgt, tol_base=0.04, tol_yaw=0.08, tol_arm=0.08, hold=2, max_steps=180)

    def _drive_wp(self, x: float, y: float, yaw: float, tol_base: float = 0.05, tol_yaw: float = 0.08, hold: int = 1, max_steps: int = 420):
        bp = self.rig.base_pose()
        g = self.ctrl_cmd[10:].copy()
        tyaw = bp[2] + _wrap_angle(yaw - bp[2])
        ee = np.array([x + CARRY_R * math.cos(tyaw), y + CARRY_R * math.sin(tyaw), CARRY_Z], dtype=float)
        q, _, _ = self.rig.solve_ik(x, y, tyaw, ee, desired_ee_mat(tyaw), seed_q=DOWN_SEED, iters=90)
        yield from self._wait_cmd(
            np.concatenate([[x, y, tyaw], q, g]),
            tol_base=tol_base,
            tol_yaw=tol_yaw,
            tol_arm=0.08 if tol_base > 0.02 else 0.04,
            hold=hold,
            max_steps=max_steps,
        )

    def drive_to(self, x: float, y: float, yaw: float):
        """Corridor router avoiding faucet standpipe, divider hedge, gate posts, and picnic deck."""
        self.active_action = "drive"
        bp = self.rig.base_pose()
        cx, cy = float(bp[0]), float(bp[1])
        if math.hypot(cx - x, cy - y) > 0.06 or abs(_wrap_angle(bp[2] - yaw)) > 0.12:
            yield from self._retract()
            bp = self.rig.base_pose()
            cx, cy = float(bp[0]), float(bp[1])

        # Clear faucet standpipe at (0.84, -1.18) along south lawn before heading north or east/west.
        if cy < -0.80 and y >= -0.80:
            yield from self._drive_wp(max(cx, 1.16), -0.60, float(bp[2]))
            bp = self.rig.base_pose()
            cx, cy = float(bp[0]), float(bp[1])

        # Crossing divider hedge X=0.40 -> pass nose-first through the open doorway (y=0.04).
        if (cx < HEDGE_X < x) or (x < HEDGE_X < cx):
            going_west = cx > HEDGE_X
            if going_west:
                if cy > 0.30:
                    yield from self._drive_wp(0.84, cy, -math.pi * 0.5)
                yield from self._drive_wp(0.84, 0.04, math.pi)
                yield from self._drive_wp(-0.42, 0.04, math.pi)
                if y > 0.35:
                    yield from self._drive_wp(PICK_WEST_WP_X, y, 0.0)
            else:
                yield from self._drive_wp(PICK_WEST_WP_X, 0.04, 0.0)
                yield from self._drive_wp(0.84, 0.04, 0.0)
                if y < -0.80:
                    yield from self._drive_wp(max(x, 1.16), -0.60, -math.pi * 0.5)
        elif cx > HEDGE_X and x > HEDGE_X and ((cy > 0.25 and y < 0.25) or (cy < 0.25 and y > 0.25)):
            # Stay clear of gate_post_n and picnic_deck SW corner (1.16, 0.36).
            yield from self._drive_wp(0.84, 0.04, float(self.ctrl_cmd[2]))
            if y < -0.80:
                yield from self._drive_wp(max(x, 1.16), -0.60, -math.pi * 0.5)
        elif cx > HEDGE_X and x > HEDGE_X and cy > 0.30 and y > 0.30 and abs(_wrap_angle(bp[2] - yaw)) > 1.5:
            # Turn in the center of the east aisle before reversing between low hedge and picnic deck.
            yield from self._drive_wp(0.84, cy, -math.pi * 0.5)

        yield from self._drive_wp(x, y, yaw, tol_base=0.008, tol_yaw=0.018, hold=3, max_steps=520)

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

    def open_gate(self) -> Generator[None, None, None]:
        """Physically pushes the hinged garden gate west from the east lawn past 60 deg."""
        self.active_action = "open_gate"
        sx, sy, yaw = 0.94, 0.14, math.pi
        yield from self.drive_to(sx, sy, yaw)
        self.active_action = "open_gate"
        yield from self._move_ee(sx, sy, yaw, 0.45, 0.14, GATE_PUSH_Z, GRIP_PLUNGER_ARR, hold=2, max_steps=140)
        # Drive base west slightly while sweeping hand west & south to push gate leaf wide open.
        for bx_p, by_p, ex_p, ey_p in (
            (0.76, 0.12, 0.24, 0.12),
            (0.68, -0.02, 0.18, -0.18),
            (0.68, -0.06, 0.18, -0.32),
        ):
            g = GRIP_PLUNGER_ARR.copy()
            q, _, _ = self.rig.solve_ik(bx_p, by_p, yaw, np.array([ex_p, ey_p, GATE_PUSH_Z]), desired_ee_mat(yaw), seed_q=self.ctrl_cmd[3:10], iters=120)
            yield from self._wait_cmd(
                np.concatenate([[bx_p, by_p, yaw], q, g]),
                tol_base=0.03, tol_yaw=0.04, tol_arm=0.04, hold=2, max_steps=260, max_arm_v=1.8, max_base_v=0.45,
            )
        yield from self._move_ee(0.68, -0.06, yaw, 0.24, -0.26, CARRY_Z, GRIP_OPEN_ARR, hold=2, max_steps=140)
        yield from self._retract()
        yield from self._drive_wp(0.92, 0.04, math.pi, tol_base=0.03, tol_yaw=0.05, hold=1, max_steps=220)

    def press_faucet(self) -> Generator[None, None, None]:
        """Physically depresses the spring-loaded garden hose faucet outside the south tall hedge."""
        self.active_action = "press_faucet"
        fx, fy = self.layout["faucet"]
        sx, sy, yaw = fx + 0.50, fy, math.pi
        yield from self.drive_to(sx, sy, yaw)
        self.active_action = "press_faucet"
        yield from self._move_ee(sx, sy, yaw, fx, fy, FAUCET_POST_Z + 0.14, GRIP_PLUNGER_ARR, hold=2, max_steps=120)
        yield from self._move_ee(sx, sy, yaw, fx, fy, FAUCET_POST_Z + FAUCET_PRESS_Z, GRIP_PLUNGER_ARR, hold=10, max_steps=150, max_arm_v=1.5)
        yield from self.wait_s(0.15, label="press_faucet")
        yield from self._move_ee(sx, sy, yaw, fx, fy, CARRY_Z, GRIP_OPEN_ARR, hold=2, max_steps=120)
        yield from self._retract()

    def pick_item(self, name: str, from_side: str = "west") -> Generator[None, None, None]:
        self.active_action = f"grasp:{name}"
        ix, iy, iz = self.item_pos(name)
        grasp_z = max(iz + GRASP_Z_OFF, BENCH_Z + GRASP_MIN_Z)
        if from_side == "west":
            sx, sy, yaw = ix - PICK_WEST_DIST, iy, 0.0
        else:
            sx, sy, yaw = PICK_EAST_X, iy, math.pi
        yield from self.drive_to(sx, sy, yaw)
        self.active_action = f"grasp:{name}"
        yield from self._move_ee(sx, sy, yaw, ix, iy, grasp_z + 0.09, GRIP_OPEN_ARR, hold=3, max_steps=140)
        yield from self._move_ee(sx, sy, yaw, ix, iy, grasp_z, GRIP_OPEN_ARR, hold=4, max_steps=140, max_arm_v=1.4)
        self.active_action = f"close:{name}"
        yield from self._set_grip(GRIP_CLOSE_ARR, CLOSE_STEPS)
        self._carrying = True
        yield from self._move_ee(sx, sy, yaw, ix, iy, CARRY_Z, GRIP_CLOSE_ARR, hold=2, max_steps=140)
        yield from self._retract()

    def place_on_blanket(self, name: str) -> Generator[None, None, None]:
        self.active_action = f"place:{name}"
        tx, ty = self.layout["blanket_slots"][name]
        sx, sy, yaw = min(BLANKET_MAX_X, tx - BLANKET_DIST), ty, 0.0
        c, s = math.cos(yaw), math.sin(yaw)
        ox, oy = PLACE_OFFSET_LOCAL
        ex = tx - (c * ox - s * oy)
        ey = ty - (s * ox + c * oy)
        drop_z = BLANKET_Z + ITEM_DIMS[name][2] + DROP_Z_OFF
        yield from self.drive_to(sx, sy, yaw)
        self.active_action = f"place:{name}"
        yield from self._move_ee(sx, sy, yaw, ex, ey, max(CARRY_Z, drop_z + 0.12), GRIP_CLOSE_ARR, hold=2, max_steps=160, max_arm_v=1.0)
        yield from self._move_ee(sx, sy, yaw, ex, ey, drop_z, GRIP_CLOSE_ARR, hold=3, max_steps=180, max_arm_v=1.0)
        yield from self._set_grip(PLACE_RELEASE_ARR, OPEN_STEPS, max_hand_v=PLACE_OPEN_SPEED)
        self._carrying = False
        yield from self._move_ee(sx, sy, yaw, ex, ey, CARRY_Z, GRIP_OPEN_ARR, hold=2, max_steps=140)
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
                round(self.joint(k), 4) for k in ("gate_hinge", "faucet_slide", "gard_x", "gard_y", "gard_yaw")
            ],
            "gardener_state": self.gardener_fsm.state,
            "items": {n: [round(float(v), 4) for v in self.item_pos(n)] for n in self.item_names},
            "delivered": sorted(self.game.delivered),
            "gate_opened": self.game.gate_opened,
            "score": self.game.score,
            "benchmark_score": self.game.benchmark_score,
        }
