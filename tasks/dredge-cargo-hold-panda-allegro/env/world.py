"""MuJoCo harbor dock & 6x2 trawler cargo hold world for DREDGE (Franka Emika Panda + Wonik Allegro Hand (16-DoF dexterous))."""

import math
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Generator, Iterable, List, Tuple

import mujoco
import numpy as np

from env.detect import Held, inside_xy
from env.layout import (
    CATCH_ITEMS,
    CELL_S,
    DOCK_Y,
    DOCK_Z,
    HANDLE_HALF,
    HANDLE_Z_OFFSET,
    HOLD_COLS,
    HOLD_HALF,
    HOLD_ROWS,
    HOLD_Y,
    HOLD_Z,
    ITEM_BASE_DIMS,
    ITEM_MASS,
    make_layout,
)
from env.rules import Game
from env.panda_allegro_rig import ALLEGRO_FIST, ALLEGRO_OPEN, ALLEGRO_RELEASE, PANDA_DOWN_SEED, PandaAllegroRig, desired_ee_mat, load_panda_allegro_xml_root

STEP_S = 0.002
SUBSTEPS = 5  # 100 Hz control updates
CTRL_DT = STEP_S * SUBSTEPS
CARRY_Z = 0.850

DOWNLOADS_DIR = Path(__file__).resolve().parents[1] / "downloads"
PANDA_XML = DOWNLOADS_DIR / "franka_emika_panda" / "panda_nohand.xml"
ALLEGRO_XML = DOWNLOADS_DIR / "wonik_allegro" / "right_hand.xml"
DOWN_SEED = PANDA_DOWN_SEED
# Inward-adducted 4-finger handle cage (ffj0=-0.35, mfj0=0.0, rfj0=+0.35) tuned for DREDGE's 48 mm elevated handles.
GRIP_OPEN_ARR = np.array([
    -0.35, 0.45, 0.45, 0.25,
     0.00, 0.45, 0.45, 0.25,
    +0.35, 0.45, 0.45, 0.25,
     1.38, 0.70, 0.20, 0.15,
], dtype=float)
GRIP_CLOSE_ARR = np.array([
    -0.35, 1.20, 0.96, 0.64,
     0.00, 1.20, 0.96, 0.64,
    +0.35, 1.20, 0.96, 0.64,
     1.38, 0.96, 1.08, 0.90,
], dtype=float)
GRIP_PLUNGER_ARR = ALLEGRO_FIST.copy()
# Pure X-axis release keeps thj0=1.38 and thj1=0.96 fixed so the thumb pulls straight back with zero sideways slap.
PLACE_RELEASE_ARR = np.array([
    -0.20, 0.05, 0.05, 0.00,
     0.00, 0.05, 0.05, 0.00,
    +0.20, 0.05, 0.05, 0.00,
     1.38, 0.96, -0.05, -0.05,
], dtype=float)
PLACE_OPEN_SPEED = 4.0
CARRY_R = 0.36
MAX_ARM_V = 2.4
CARRY_ARM_V = 1.1
EMPTY_BASE_V = 1.05
EMPTY_YAW_V = 2.4
CARRY_BASE_V = 0.45
CARRY_YAW_V = 0.38
EAST_AISLE_X = 1.24
STAND_DIST = 0.50
GRASP_Z_OFF = 0.044
DROP_Z_OFF = 0.050
GRASP_DX_LOCAL = -0.015
GRASP_DY_LOCAL = 0.008
PLACE_OFFSET_LOCAL = (0.040, -0.006)
LATCH_PRESS_Z = 0.060
HATCH_UNDER_Z = 0.060
HATCH_PUSH_Z = 0.022
HATCH_CLOSE_Z = 0.012
CLOSE_STEPS = 55
OPEN_STEPS = 42


def _wrap_angle(angle: float) -> float:
    return math.atan2(math.sin(angle), math.cos(angle))


def _item_visual(name: str, hx: float, hy: float, hz: float) -> str:
    # Handle visual cleat matches collision block (0.024 x 0.024 x 0.022 at z=+0.042)
    grip = (
        f'<geom name="{name}_grip" type="box" pos="0 0 {HANDLE_Z_OFFSET:.4f}" '
        f'size="0.022 0.022 0.019" material="mat_rope" contype="0" conaffinity="0" mass="0" group="2"/>'
        f'<geom name="{name}_grip_cap" type="box" pos="0 0 {HANDLE_Z_OFFSET + 0.019:.4f}" '
        f'size="0.024 0.024 0.004" material="mat_brass" contype="0" conaffinity="0" mass="0" group="2"/>'
    )
    if name == "crab_pot":
        slats = []
        for k, sx in enumerate((-0.095, -0.045, 0.045, 0.095)):
            slats.append(f'<geom name="cp_slat_{k}" type="box" pos="{sx:.3f} 0 0.019" size="0.008 {hy - 0.004:.3f} 0.003" rgba="0.56 0.38 0.22 1" contype="0" conaffinity="0" mass="0" group="2"/>')
        for k, sy in enumerate((-0.095, 0.095)):
            slats.append(f'<geom name="cp_rail_{k}" type="box" pos="0 {sy:.3f} 0.016" size="{hx - 0.004:.3f} 0.009 0.005" rgba="0.46 0.30 0.16 1" contype="0" conaffinity="0" mass="0" group="2"/>')
        return (
            f'<geom name="cp_base" type="box" pos="0 0 -0.008" size="{hx:.4f} {hy:.4f} 0.012" material="mat_deck" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="cp_mesh" type="box" pos="0 0 0.008" size="{hx - 0.008:.4f} {hy - 0.008:.4f} 0.010" rgba="0.24 0.28 0.30 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="cp_buoy" type="cylinder" pos="-0.082 0.072 0.022" size="0.020 0.016" rgba="0.86 0.28 0.18 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="cp_buoy_w" type="cylinder" pos="-0.082 0.072 0.035" size="0.021 0.005" rgba="0.94 0.92 0.86 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            + "".join(slats)
            + grip
        )
    if name == "barracuda":
        return (
            f'<geom name="bc_tray" type="box" pos="0 0 -0.006" size="{hx:.4f} {hy:.4f} 0.014" material="mat_pier" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="bc_ice" type="box" pos="0 0 0.008" size="{hx - 0.010:.4f} {hy - 0.010:.4f} 0.004" rgba="0.84 0.92 0.96 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="bc_rim_n" type="box" pos="0 {hy - 0.006:.4f} 0.014" size="{hx:.4f} 0.006 0.008" rgba="0.46 0.32 0.20 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="bc_rim_s" type="box" pos="0 {-hy + 0.006:.4f} 0.014" size="{hx:.4f} 0.006 0.008" rgba="0.46 0.32 0.20 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="bc_body" type="ellipsoid" pos="-0.010 0 0.018" size="0.140 0.024 0.010" rgba="0.34 0.48 0.62 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="bc_belly" type="ellipsoid" pos="-0.010 0 0.015" size="0.128 0.020 0.007" rgba="0.78 0.84 0.88 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="bc_tail" type="box" pos="-0.155 0 0.018" euler="0 0 0.52" size="0.018 0.020 0.003" rgba="0.28 0.40 0.54 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="bc_eye" type="sphere" pos="0.108 -0.012 0.024" size="0.004" rgba="0.95 0.86 0.24 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            + grip
        )
    if name == "cod":
        return (
            f'<geom name="cod_tray" type="box" pos="0 0 -0.006" size="{hx:.4f} {hy:.4f} 0.014" material="mat_pier" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="cod_ice" type="box" pos="0 0 0.008" size="{hx - 0.010:.4f} {hy - 0.010:.4f} 0.004" rgba="0.86 0.92 0.96 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="cod_rim_n" type="box" pos="0 {hy - 0.006:.4f} 0.014" size="{hx:.4f} 0.006 0.008" rgba="0.50 0.36 0.22 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="cod_rim_s" type="box" pos="0 {-hy + 0.006:.4f} 0.014" size="{hx:.4f} 0.006 0.008" rgba="0.50 0.36 0.22 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="cod_body" type="ellipsoid" pos="-0.006 0 0.019" size="0.088 0.028 0.012" rgba="0.52 0.56 0.38 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="cod_tail" type="box" pos="-0.095 0 0.018" euler="0 0 0.55" size="0.015 0.017 0.003" rgba="0.44 0.46 0.30 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="cod_fin" type="box" pos="0.010 0 0.028" size="0.026 0.003 0.006" rgba="0.62 0.64 0.44 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            + grip
        )
    if name == "tackle_box":
        return (
            f'<geom name="tb_body" type="box" pos="0 0 -0.003" size="{hx:.4f} {hy:.4f} 0.017" rgba="0.72 0.20 0.16 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="tb_lid" type="box" pos="0 0 0.016" size="{hx + 0.002:.4f} {hy + 0.002:.4f} 0.005" rgba="0.90 0.88 0.82 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="tb_clasp1" type="box" pos="-0.024 {-hy - 0.002:.4f} 0.010" size="0.007 0.003 0.007" material="mat_brass" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="tb_clasp2" type="box" pos="0.024 {-hy - 0.002:.4f} 0.010" size="0.007 0.003 0.007" material="mat_brass" contype="0" conaffinity="0" mass="0" group="2"/>'
            + grip
        )
    if name == "bait_bucket":
        return (
            f'<geom name="bb_pail" type="cylinder" pos="0 0 -0.001" size="{hx - 0.004:.4f} 0.019" rgba="0.34 0.42 0.48 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="bb_hoop1" type="cylinder" pos="0 0 0.011" size="{hx - 0.001:.4f} 0.003" rgba="0.22 0.24 0.26 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="bb_hoop2" type="cylinder" pos="0 0 -0.011" size="{hx - 0.001:.4f} 0.003" rgba="0.22 0.24 0.26 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            f'<geom name="bb_top" type="cylinder" pos="0 0 0.019" size="{hx - 0.010:.4f} 0.002" rgba="0.48 0.26 0.22 1" contype="0" conaffinity="0" mass="0" group="2"/>'
            + grip
        )
    # specimen_jar
    return (
        f'<geom name="sj_base" type="box" pos="0 0 -0.012" size="{hx:.4f} {hy:.4f} 0.008" material="mat_pier" contype="0" conaffinity="0" mass="0" group="2"/>'
        f'<geom name="sj_glass" type="cylinder" pos="0 0 0.004" size="0.036 0.016" rgba="0.80 0.56 0.20 0.92" contype="0" conaffinity="0" mass="0" group="2"/>'
        f'<geom name="sj_label" type="cylinder" pos="0 0 0.004" size="0.0375 0.007" rgba="0.92 0.88 0.76 1" contype="0" conaffinity="0" mass="0" group="2"/>'
        f'<geom name="sj_cork" type="cylinder" pos="0 0 0.022" size="0.026 0.006" rgba="0.62 0.44 0.24 1" contype="0" conaffinity="0" mass="0" group="2"/>'
        + grip
    )


def _scene_fragment(layout: dict) -> Tuple[str, str, str]:
    lbx, lby = layout["latch_btn"]
    hhx, hhy = HOLD_HALF

    item_bodies: List[str] = []
    for name in CATCH_ITEMS:
        ix, iy, iz = layout["dock_pos"][name]
        hx, hy, hz = ITEM_BASE_DIMS[name]
        mass = ITEM_MASS[name]
        hh_x, hh_y, hh_z = HANDLE_HALF
        vis = _item_visual(name, hx, hy, hz)
        item_bodies.append(
            f"""
    <body name="{name}" pos="{ix:.4f} {iy:.4f} {iz:.4f}">
      <freejoint name="{name}_free"/>
      <geom name="{name}_base" type="box" size="{hx} {hy} {hz}" mass="{mass * 0.88:.3f}"
            friction="1.2 0.005 0.001" solref="0.004 1" group="3" rgba="0 0 0 0"/>
      <geom name="{name}_handle" type="box" pos="0 0 {HANDLE_Z_OFFSET:.4f}" size="{hh_x} {hh_y} {hh_z}" mass="{mass * 0.12:.3f}"
            friction="1.4 0.005 0.001" solref="0.004 1" group="3" rgba="0 0 0 0"/>
      {vis}
    </body>"""
        )

    # Recessed brass grid inlays marking all 6x2 cells of the trawler cargo hold
    grid_geoms: List[str] = []
    for c in range(HOLD_COLS + 1):
        gx = (c - HOLD_COLS * 0.5) * CELL_S
        grid_geoms.append(
            f'<geom name="grid_x_{c}" type="box" pos="{gx:.4f} {HOLD_Y:.4f} {HOLD_Z + 0.0015:.4f}" '
            f'size="0.003 {hhy:.4f} 0.0015" material="mat_brass" contype="0" conaffinity="0" group="2"/>'
        )
    for r in range(HOLD_ROWS + 1):
        gy = HOLD_Y + (r - HOLD_ROWS * 0.5) * CELL_S
        grid_geoms.append(
            f'<geom name="grid_y_{r}" type="box" pos="0.0 {gy:.4f} {HOLD_Z + 0.0015:.4f}" '
            f'size="{hhx:.4f} 0.003 0.0015" material="mat_brass" contype="0" conaffinity="0" group="2"/>'
        )

    # Harbor pier pilings, bollards, coiled ropes, coastal rocks, and distant lighthouse
    decor: List[str] = []
    for k, (bx, by) in enumerate(((-1.95, 1.85), (1.95, 1.85), (-1.95, -1.78), (1.95, -1.78), (-0.75, 1.85), (0.75, 1.85))):
        decor.append(
            f'<geom name="piling_{k}" type="cylinder" pos="{bx:.2f} {by:.2f} 0.34" size="0.082 0.34" material="mat_pier"/>'
            f'<geom name="piling_cap_{k}" type="cylinder" pos="{bx:.2f} {by:.2f} 0.69" size="0.090 0.016" rgba="0.34 0.30 0.26 1" contype="0" conaffinity="0" group="2"/>'
        )
    for k, (rx, ry) in enumerate(((-1.82, 0.20), (-1.82, 0.90), (1.82, 0.22))):
        decor.append(
            f'<geom name="bollard_{k}" type="cylinder" pos="{rx:.2f} {ry:.2f} 0.16" size="0.056 0.16" rgba="0.22 0.24 0.26 1"/>'
            f'<geom name="bollard_top_{k}" type="cylinder" pos="{rx:.2f} {ry:.2f} 0.33" size="0.074 0.022" rgba="0.26 0.28 0.30 1" contype="0" conaffinity="0" group="2"/>'
            f'<geom name="rope_coil_{k}" type="cylinder" pos="{rx:.2f} {ry + 0.18:.2f} 0.028" size="0.095 0.028" rgba="0.60 0.45 0.26 1" contype="0" conaffinity="0" group="2"/>'
        )
    for k, (kx, ky, sx, sy, sz) in enumerate((
        (-2.95, 3.68, 0.72, 0.36, 0.22),
        (-2.15, 3.74, 0.48, 0.30, 0.16),
        (3.15, 3.70, 0.68, 0.34, 0.20),
    )):
        decor.append(
            f'<geom name="rock_{k}" type="box" pos="{kx:.2f} {ky:.2f} {sz - 0.18:.2f}" size="{sx:.2f} {sy:.2f} {sz:.2f}" material="mat_rock" contype="0" conaffinity="0" group="2"/>'
        )

    assets_xml = """
    <texture name="tex_sky" type="skybox" builtin="gradient" rgb1="0.34 0.48 0.60" rgb2="0.72 0.80 0.84" width="512" height="512"/>
    <texture name="tex_pier" type="2d" file="pier_planks.png"/>
    <material name="mat_pier" texture="tex_pier" texrepeat="6 5" roughness="0.88" specular="0.04"/>
    <texture name="tex_quay" type="2d" file="quay_stone.png"/>
    <material name="mat_quay" texture="tex_quay" texrepeat="5 2" roughness="0.90" specular="0.03"/>
    <texture name="tex_deck" type="2d" file="deck_timber.png"/>
    <material name="mat_deck" texture="tex_deck" texrepeat="2 1" roughness="0.80" specular="0.06"/>
    <texture name="tex_hull" type="2d" file="hull_paint.png"/>
    <material name="mat_hull" texture="tex_hull" texrepeat="3 1" roughness="0.76" specular="0.10"/>
    <texture name="tex_rock" type="2d" file="coastal_rock.png"/>
    <material name="mat_rock" texture="tex_rock" texrepeat="2 2" roughness="0.92" specular="0.04"/>
    <texture name="tex_rope" type="2d" file="burlap_rope.png"/>
    <material name="mat_rope" texture="tex_rope" rgba="0.86 0.72 0.48 1" texrepeat="2 2" roughness="0.94" specular="0.02"/>
    <material name="mat_brass" rgba="0.84 0.66 0.22 1" roughness="0.26" specular="0.68"/>
    <material name="mat_water" rgba="0.10 0.28 0.34 1" roughness="0.18" specular="0.52"/>
    """

    worldbody_xml = f"""
    <light name="sun_key" directional="true" pos="2.4 -2.2 4.8" dir="-0.34 0.26 -0.90" diffuse="0.80 0.78 0.72"
           specular="0.16 0.15 0.14" castshadow="true"/>
    <light name="sky_fill" directional="true" pos="-2.0 1.6 3.6" dir="0.34 -0.22 -0.91" diffuse="0.28 0.34 0.42"
           specular="0.04 0.04 0.05" castshadow="false"/>

    <camera name="overview_cam" pos="0.06 -4.05 3.60" xyaxes="1 0 0 0 0.70 0.71" fovy="50"/>
    <camera name="closeup_cam" pos="0.04 -0.02 1.10" xyaxes="1 0 0 0 0.45 0.89" fovy="60"/>
    <camera name="work_cam" pos="-1.05 -0.55 1.52" xyaxes="0.84 -0.54 0 0.24 0.37 0.90" fovy="54"/>

    <!-- Coastal harbor water plane + main timber pier deck + subtle waterline foam -->
    <geom name="harbor_water" type="plane" pos="0 0 -0.16" size="18.0 18.0 0.05" material="mat_water" contype="0" conaffinity="0"/>
    <geom name="pier_foam" type="box" pos="0.0 0.0 -0.154" size="2.66 2.28 0.004" rgba="0.54 0.72 0.78 0.65" contype="0" conaffinity="0" group="2"/>
    <geom name="pier_floor" type="box" pos="0.0 0.02 -0.08" size="2.35 1.98 0.08" material="mat_pier" friction="1.0 0.005 0.001"/>
    <geom name="quay_edge_s" type="box" pos="0.0 -2.06 -0.08" size="2.55 0.14 0.085" material="mat_quay"/>
    <geom name="quay_edge_n" type="box" pos="0.0 2.08 -0.08" size="2.55 0.12 0.085" material="mat_quay"/>

    <!-- Continuous stone harbor breakwater across the north channel + grounded lighthouse -->
    <geom name="breakwater_foam" type="box" pos="0.0 3.74 -0.154" size="6.50 0.12 0.004" rgba="0.62 0.78 0.84 0.75" contype="0" conaffinity="0" group="2"/>
    <geom name="breakwater_low" type="box" pos="0.0 4.38 -0.04" size="6.50 0.62 0.20" material="mat_quay" contype="0" conaffinity="0" group="2"/>
    <geom name="breakwater_cap" type="box" pos="1.95 4.30 0.20" size="2.20 0.44 0.08" material="mat_rock" contype="0" conaffinity="0" group="2"/>
    <geom name="lh_plinth" type="box" pos="1.95 4.25 0.31" size="0.34 0.34 0.07" material="mat_quay" contype="0" conaffinity="0" group="2"/>
    <geom name="lh_base" type="cylinder" pos="1.95 4.25 0.62" size="0.18 0.26" rgba="0.88 0.86 0.82 1" contype="0" conaffinity="0" group="2"/>
    <geom name="lh_band" type="cylinder" pos="1.95 4.25 0.66" size="0.186 0.09" rgba="0.72 0.20 0.16 1" contype="0" conaffinity="0" group="2"/>
    <geom name="lh_lamp" type="cylinder" pos="1.95 4.25 0.94" size="0.13 0.07" rgba="0.98 0.86 0.48 1" contype="0" conaffinity="0" group="2"/>
    <geom name="lh_roof" type="cylinder" pos="1.95 4.25 1.05" size="0.17 0.05" rgba="0.68 0.18 0.14 1" contype="0" conaffinity="0" group="2"/>

    <!-- Harbor lantern post (east pier) -->
    <geom name="lantern_post" type="cylinder" pos="1.96 -0.96 0.54" size="0.036 0.54" rgba="0.22 0.24 0.26 1"/>
    <geom name="lantern_glow" type="box" pos="1.96 -0.96 1.12" size="0.056 0.056 0.068" rgba="1.0 0.86 0.48 1" contype="0" conaffinity="0" group="2"/>
    <geom name="lantern_cap" type="box" pos="1.96 -0.96 1.20" size="0.088 0.088 0.020" rgba="0.20 0.22 0.24 1" contype="0" conaffinity="0" group="2"/>

    <!-- Side decorative wooden fish crates (solid) -->
    <geom name="decor_crate_w" type="box" pos="-1.86 -0.78 0.16" size="0.18 0.22 0.16" material="mat_deck"/>
    <geom name="decor_crate_w2" type="box" pos="-1.88 -0.76 0.40" euler="0 0 0.25" size="0.14 0.14 0.08" material="mat_pier"/>
    {"".join(decor)}

    <!-- Free-standing moored trawler cargo hold (6x2 grid, south and north sides both open for Stretch 3) -->
    <geom name="hold_hull" type="box" pos="0.0 {HOLD_Y:.4f} {(HOLD_Z - 0.02) * 0.5:.4f}"
          size="{hhx + 0.04:.4f} {hhy - 0.01:.4f} {(HOLD_Z - 0.02) * 0.5:.4f}" material="mat_hull"/>
    <geom name="hold_deck" type="box" pos="0.0 {HOLD_Y:.4f} {HOLD_Z - 0.01:.4f}"
          size="{hhx + 0.01:.4f} {hhy:.4f} 0.01" material="mat_deck" friction="1.15 0.005 0.001"/>
    <geom name="coaming_w" type="box" pos="{-hhx - 0.032:.4f} {HOLD_Y:.4f} {HOLD_Z + 0.024:.4f}"
          size="0.018 {hhy + 0.016:.4f} 0.044" material="mat_hull"/>
    <geom name="coaming_e" type="box" pos="{hhx + 0.032:.4f} {HOLD_Y:.4f} {HOLD_Z + 0.024:.4f}"
          size="0.018 {hhy + 0.016:.4f} 0.044" material="mat_hull"/>
    <geom name="coaming_s" type="box" pos="0.0 {HOLD_Y - hhy - 0.010:.4f} {HOLD_Z + 0.008:.4f}"
          size="{hhx + 0.04:.4f} 0.010 0.014" material="mat_hull"/>
    <geom name="coaming_n" type="box" pos="0.0 {HOLD_Y + hhy + 0.010:.4f} {HOLD_Z + 0.008:.4f}"
          size="{hhx + 0.04:.4f} 0.010 0.014" material="mat_hull"/>
    <geom name="coaming_trim_s" type="box" pos="0.0 {HOLD_Y - hhy - 0.022:.4f} {HOLD_Z - 0.012:.4f}"
          size="{hhx + 0.03:.4f} 0.004 0.012" material="mat_brass" contype="0" conaffinity="0" group="2"/>
    <geom name="coaming_trim_n" type="box" pos="0.0 {HOLD_Y + hhy + 0.022:.4f} {HOLD_Z - 0.012:.4f}"
          size="{hhx + 0.03:.4f} 0.004 0.012" material="mat_brass" contype="0" conaffinity="0" group="2"/>
    {"".join(grid_geoms)}

    <!-- Real-gravity vaulted hinged trawler cargo hatch cover (hinged on coaming_w, swings west) -->
    <body name="hatch_cover" pos="{-hhx - 0.032:.4f} {HOLD_Y:.4f} {HOLD_Z + 0.072:.4f}">
      <joint name="hatch_hinge" type="hinge" axis="0 -1 0" range="0.0 1.88" damping="0.8" frictionloss="0.10" armature="0.02"/>
      <!-- Top slatted timber panel: x_local in [0.024, 0.964], underside at world z=0.680 m (clears stacked crab_pot 0.664 m) -->
      <geom name="hatch_top" type="box" pos="0.494 0.0 0.056" size="0.470 {hhy + 0.016:.4f} 0.008" mass="0.22" material="mat_deck" friction="1.0 0.005 0.001"/>
      <geom name="hatch_cheek_s" type="box" pos="0.494 {-hhy - 0.008:.4f} 0.028" size="0.470 0.008 0.020" mass="0.025" material="mat_hull"/>
      <geom name="hatch_cheek_n" type="box" pos="0.494 {hhy + 0.008:.4f} 0.028" size="0.470 0.008 0.020" mass="0.025" material="mat_hull"/>
      <geom name="hatch_cheek_e" type="box" pos="0.956 0.0 0.028" size="0.008 {hhy + 0.008:.4f} 0.020" mass="0.015" material="mat_hull"/>
      <!-- Visual plank seams, iron hinge straps, and brass knuckles -->
      <geom name="hatch_slat_0" type="box" pos="0.494 -0.10 0.0655" size="0.460 0.012 0.002" rgba="0.34 0.24 0.16 1" contype="0" conaffinity="0" mass="0" group="2"/>
      <geom name="hatch_slat_1" type="box" pos="0.494 0.00 0.0655" size="0.460 0.012 0.002" rgba="0.34 0.24 0.16 1" contype="0" conaffinity="0" mass="0" group="2"/>
      <geom name="hatch_slat_2" type="box" pos="0.494 0.10 0.0655" size="0.460 0.012 0.002" rgba="0.34 0.24 0.16 1" contype="0" conaffinity="0" mass="0" group="2"/>
      <geom name="hatch_strap_w" type="box" pos="0.10 0.0 0.066" size="0.022 {hhy + 0.014:.4f} 0.003" rgba="0.18 0.20 0.22 1" contype="0" conaffinity="0" mass="0" group="2"/>
      <geom name="hatch_strap_e" type="box" pos="0.88 0.0 0.066" size="0.022 {hhy + 0.014:.4f} 0.003" rgba="0.18 0.20 0.22 1" contype="0" conaffinity="0" mass="0" group="2"/>
      <geom name="hatch_knuckle_s" type="cylinder" pos="0.0 -0.11 0.0" euler="1.5708 0 0" size="0.014 0.026" material="mat_brass" contype="0" conaffinity="0" mass="0" group="2"/>
      <geom name="hatch_knuckle_n" type="cylinder" pos="0.0 0.11 0.0" euler="1.5708 0 0" size="0.014 0.026" material="mat_brass" contype="0" conaffinity="0" mass="0" group="2"/>
      <!-- Protruding south brass handle peg (world y=0.475 m when closed, clear of coaming_s at 0.520 m) -->
      <geom name="hatch_peg_arm" type="box" pos="0.26 {-hhy - 0.032:.4f} 0.015" size="0.016 0.024 0.010" rgba="0.20 0.22 0.24 1" contype="0" conaffinity="0" mass="0" group="2"/>
      <geom name="hatch_peg" type="box" pos="0.26 {-hhy - 0.055:.4f} 0.015" size="0.022 0.028 0.016" mass="0.015" material="mat_brass" friction="1.1 0.005 0.001"/>
    </body>

    <!-- Spring-loaded brass cargo hatch latch (east end of trawler coaming) -->
    <body name="latch_base" pos="{lbx:.4f} {lby:.4f} 0.0">
      <geom name="latch_pedestal" type="box" pos="0 0 {(HOLD_Z + 0.026) * 0.5:.4f}" size="0.056 0.056 {(HOLD_Z + 0.026) * 0.5:.4f}" material="mat_hull" contype="0" conaffinity="0" group="2"/>
      <body name="latch_plunger" pos="0 0 {HOLD_Z:.4f}">
        <joint name="latch_slide" type="slide" axis="0 0 1" range="-0.024 0.0" stiffness="200" damping="8"/>
        <geom name="latch_cap" type="cylinder" pos="0 0 0.042" size="0.050 0.016" mass="0.10" material="mat_brass"/>
        <geom name="latch_knob" type="cylinder" pos="0 0 0.064" size="0.022 0.008" mass="0.02" rgba="0.82 0.22 0.16 1"/>
      </body>
    </body>

    <!-- South dock catch sorting bench (narrow 0.105 m half-depth for Stretch 3 wrist clearance) -->
    <geom name="dock_base" type="box" pos="0.0 {DOCK_Y:.4f} {(DOCK_Z - 0.02) * 0.5:.4f}"
          size="1.40 0.09 {(DOCK_Z - 0.02) * 0.5:.4f}" material="mat_hull"/>
    <geom name="dock_top" type="box" pos="0.0 {DOCK_Y:.4f} {DOCK_Z - 0.01:.4f}"
          size="1.46 0.115 0.01" material="mat_deck" friction="1.15 0.005 0.001"/>
    <geom name="dock_trim" type="box" pos="0.0 {DOCK_Y + 0.118:.4f} {DOCK_Z - 0.022:.4f}"
          size="1.46 0.006 0.014" rgba="0.34 0.24 0.16 1" contype="0" conaffinity="0" group="2"/>

    {"".join(item_bodies)}
    """

    contact_xml = (
        '<exclude body1="latch_base" body2="latch_plunger"/>'
        '<exclude body1="hatch_cover" body2="latch_base"/>'
    )
    return assets_xml, worldbody_xml, contact_xml


def build_model(layout: dict, timestep: float = STEP_S) -> mujoco.MjModel:
    """Combines Franka Emika Panda + Wonik Allegro Hand (16-DoF dexterous) MJCF with the exact same harbor dock and cargo hold."""
    root, _ = load_panda_allegro_xml_root(PANDA_XML, ALLEGRO_XML, base_x_range=(-1.68, 1.55), base_y_range=(-1.00, 1.65), timestep=timestep)
    vis = root.find("visual")
    if vis is None:
        vis = ET.SubElement(root, "visual")
    hl = vis.find("headlight")
    if hl is None:
        hl = ET.SubElement(vis, "headlight")
    hl.set("ambient", "0.15 0.17 0.19")
    hl.set("diffuse", "0.15 0.16 0.17")
    hl.set("specular", "0.04 0.04 0.04")
    vmap = vis.find("map")
    if vmap is None:
        vmap = ET.SubElement(vis, "map")
    vmap.set("znear", "0.0015")
    vmap.set("zfar", "1.5")
    vmap.set("shadowclip", "0.22")
    rgba_el = vis.find("rgba")
    if rgba_el is None:
        rgba_el = ET.SubElement(vis, "rgba")
    rgba_el.set("haze", "0.58 0.68 0.74 1")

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


class HarborWorld:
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

        self.hatch_held = Held(start_s=0.10, end_s=0.08)
        self.latch_held = Held(start_s=0.06, end_s=0.08)
        self.item_held = {n: Held(start_s=self.game.number["settle_s"], end_s=0.10) for n in self.item_names}

    def _init_ids(self) -> None:
        self.j_ids = {
            n: mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, n)
            for n in ("base_x", "base_y", "base_yaw", "hatch_hinge", "latch_slide")
        }
        self.q_adr = {k: int(self.model.jnt_qposadr[v]) for k, v in self.j_ids.items()}
        self.item_names = list(CATCH_ITEMS)
        self.item_bodies = {
            n: mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, n)
            for n in self.item_names
        }
        self.robot_body_id = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, "base_link")
        self.robot_body_set = {
            b for b in range(self.model.nbody)
            if self.model.body_rootid[b] == self.model.body_rootid[self.robot_body_id]
        }

    def joint(self, name: str) -> float:
        return float(self.data.qpos[self.q_adr[name]])

    def base_pose(self) -> Tuple[float, float, float]:
        p = self.rig.base_pose()
        return float(p[0]), float(p[1]), float(p[2])

    def item_pos(self, name: str) -> Tuple[float, float, float]:
        p = self.data.xpos[self.item_bodies[name]]
        return float(p[0]), float(p[1]), float(p[2])

    def hatch_deg(self) -> float:
        return math.degrees(self.joint("hatch_hinge"))

    def start_state(self) -> dict:
        bx, by, byaw = self.base_pose()
        return {
            "robot": [round(bx, 3), round(by, 3), round(byaw, 3)],
            "items": {n: [round(v, 3) for v in self.item_pos(n)] for n in sorted(self.item_names)},
            "win_slots": {k: [v[0], v[1]] for k, v in sorted(self.layout["win_slots"].items())},
            "latch_btn": [round(v, 3) for v in self.layout["latch_btn"]],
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

    def _item_supported(self, name: str) -> bool:
        bid = self.item_bodies[name]
        for i in range(self.data.ncon):
            c = self.data.contact[i]
            b1 = int(self.model.geom_bodyid[c.geom1])
            b2 = int(self.model.geom_bodyid[c.geom2])
            if b1 == bid and b2 not in self.robot_body_set:
                return True
            if b2 == bid and b1 not in self.robot_body_set:
                return True
        return False

    def _hold_status(self, in_hand: set) -> Tuple[List[str], List[str]]:
        packed: List[str] = []
        stacked: List[str] = []
        tol = self.game.number["flat_z_tol_m"]
        for name in self.item_names:
            px, py, pz = self.item_pos(name)
            flat_z = HOLD_Z + ITEM_BASE_DIMS[name][2]
            released = self.item_bodies[name] not in in_hand
            if released and inside_xy((px, py), (0.0, HOLD_Y), HOLD_HALF) and pz >= HOLD_Z - 0.02:
                packed.append(name)
                if pz > flat_z + tol:
                    stacked.append(name)
        return packed, stacked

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
        deg = self.hatch_deg()
        if self.hatch_held.step(self.dt, deg >= self.game.number["hatch_open_deg"]) == "began":
            self.game.happen("hatch_opened", angle_deg=deg)
        in_hand = self._in_hand_bodies()
        for name in self.item_names:
            px, py, pz = self.item_pos(name)
            released = self.item_bodies[name] not in in_hand
            in_hold = released and inside_xy((px, py), (0.0, HOLD_Y), HOLD_HALF) and pz >= HOLD_Z - 0.02
            if self.item_held[name].step(self.dt, in_hold) == "began":
                self.game.happen("item_packed", name=name)

        latch_ev = self.latch_held.step(self.dt, self.joint("latch_slide") <= -self.game.number["latch_press_m"])
        if latch_ev == "began":
            packed, stacked = self._hold_status(in_hand)
            self.game.happen("latch_pressed", packed=packed, stacked=stacked, hatch_deg=deg)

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
        g = self.ctrl_cmd[10:].copy()
        tyaw = float(self.ctrl_cmd[2]) + _wrap_angle(yaw - float(self.ctrl_cmd[2]))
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
        """Routes cleanly around the east end of the trawler hull, far from the west-hinged open hatch."""
        self.active_action = "drive"
        bp = self.rig.base_pose()
        cx, cy = float(bp[0]), float(bp[1])
        if math.hypot(cx - x, cy - y) > 0.06 or abs(_wrap_angle(bp[2] - yaw)) > 0.12:
            yield from self._retract()
            bp = self.rig.base_pose()
            cx, cy = float(bp[0]), float(bp[1])
        crossing_hold = (cy - HOLD_Y) * (y - HOLD_Y) < 0.0
        if crossing_hold:
            ex = EAST_AISLE_X
            yield from self._drive_wp(ex, cy, self.ctrl_cmd[2], tol_base=0.08, tol_yaw=0.25, hold=1, max_steps=950)
            yield from self._drive_wp(ex, y, yaw, tol_base=0.08, tol_yaw=0.14, hold=1, max_steps=950)
        yield from self._drive_wp(x, y, yaw, tol_base=0.008, tol_yaw=0.018, hold=3, max_steps=950)

    def _stand_for(self, tx: float, ty: float, side: str) -> Tuple[float, float, float]:
        if side == "north":  # station north of robot (reaches +Y)
            return tx, ty - STAND_DIST, math.pi * 0.5
        return tx, ty + STAND_DIST, -math.pi * 0.5

    def _move_ee(
        self,
        sx: float,
        sy: float,
        yaw: float,
        tx: float,
        ty: float,
        tz: float,
        grip: np.ndarray,
        hold: int = 3,
        max_steps: int = 160,
        max_arm_v: float = 1.6,
        tol_base: float = 0.008,
        tol_yaw: float = 0.018,
        tol_arm: float = 0.028,
        use_down_seed: bool = False,
    ):
        goal = np.array([tx, ty, tz], dtype=float)
        tyaw = float(self.ctrl_cmd[2]) + _wrap_angle(yaw - float(self.ctrl_cmd[2]))
        sq = DOWN_SEED if use_down_seed else self.ctrl_cmd[3:10]
        q_tgt, _, _ = self.rig.solve_ik(sx, sy, tyaw, goal, desired_ee_mat(tyaw), seed_q=sq, iters=120)
        tgt = np.concatenate([[sx, sy, tyaw], q_tgt, grip])
        yield from self._wait_cmd(tgt, tol_base=tol_base, tol_yaw=tol_yaw, tol_arm=tol_arm, hold=hold, max_steps=max_steps, max_arm_v=max_arm_v)

    def _set_grip(self, grip: np.ndarray, steps: int, max_hand_v: float = 9.0):
        tgt = self.ctrl_cmd.copy()
        tgt[10:] = grip
        for _ in range(steps):
            if self.game.over:
                return
            self._step_target(tgt, max_hand_v=max_hand_v)
            yield

    def _hatch_peg_target(self, deg: float) -> Tuple[float, float]:
        hx0, hz0 = -HOLD_HALF[0] - 0.032, HOLD_Z + 0.072
        rad = math.radians(deg)
        lx, lz = 0.26, 0.015
        wx = hx0 + lx * math.cos(rad) - lz * math.sin(rad)
        wz = hz0 + lx * math.sin(rad) + lz * math.cos(rad)
        return wx, wz

    def open_hatch(self):
        """Swings the real-gravity hinged cargo hatch open (>90 deg) via its south brass handle peg."""
        self.active_action = "open_hatch"
        py = HOLD_Y - HOLD_HALF[1] - 0.055
        wx0, wz0 = self._hatch_peg_target(0.0)
        sx0, sy, yaw = self._stand_for(wx0, py, "north")
        yield from self.drive_to(sx0, sy, yaw)
        self.active_action = "open_hatch"
        yield from self._move_ee(sx0, sy, yaw, wx0, py, wz0 - HATCH_UNDER_Z, GRIP_PLUNGER_ARR, hold=2, max_steps=160)
        for deg in (25.0, 50.0, 75.0, 95.0, 108.0):
            wx, wz = self._hatch_peg_target(deg)
            sx, _, _ = self._stand_for(wx, py, "north")
            yield from self._move_ee(sx, sy, yaw, wx, py, wz - HATCH_PUSH_Z, GRIP_PLUNGER_ARR, hold=1, max_steps=260, tol_base=0.022, tol_yaw=0.04, tol_arm=0.06)
        yield from self.wait_s(0.25, label="open_hatch")
        wx_end, _ = self._hatch_peg_target(108.0)
        sx_end, _, _ = self._stand_for(wx_end, py, "north")
        yield from self._move_ee(sx_end, sy, yaw, wx_end, py, CARRY_Z, GRIP_OPEN_ARR, hold=2, max_steps=160, tol_base=0.03, tol_yaw=0.06, tol_arm=0.06)
        yield from self._retract()

    def close_hatch(self):
        """Nudges the open hatch east past vertical so real gravity closes it smoothly onto coaming."""
        self.active_action = "close_hatch"
        py = HOLD_Y - HOLD_HALF[1] - 0.055
        wx_open, wz_open = self._hatch_peg_target(108.0)
        wx_start = wx_open - 0.090
        sx_w, sy, yaw = self._stand_for(wx_start, py, "north")
        yield from self.drive_to(sx_w, sy, yaw)
        self.active_action = "close_hatch"
        # Approach clearly south and west of the open peg so east-to-west transit never jams against the 108 deg stop.
        yield from self._move_ee(sx_w, sy, yaw, wx_start, py - 0.14, wz_open - HATCH_CLOSE_Z, GRIP_PLUNGER_ARR, hold=2, max_steps=160, tol_base=0.02, tol_arm=0.05)
        yield from self._move_ee(sx_w, sy, yaw, wx_start, py, wz_open - HATCH_CLOSE_Z, GRIP_PLUNGER_ARR, hold=2, max_steps=160, tol_base=0.02, tol_arm=0.05)
        wx_push, _ = self._hatch_peg_target(65.0)
        sx_e, _, _ = self._stand_for(wx_push, py, "north")
        yield from self._move_ee(sx_e, sy, yaw, wx_push, py, wz_open - HATCH_CLOSE_Z, GRIP_PLUNGER_ARR, hold=1, max_steps=260, tol_base=0.03, tol_yaw=0.06, tol_arm=0.08)
        yield from self._move_ee(sx_e, sy, yaw, wx_push, py - 0.14, 0.94, GRIP_OPEN_ARR, hold=1, max_steps=140, tol_base=0.04, tol_yaw=0.06, tol_arm=0.08)
        yield from self._retract()
        yield from self.wait_s(1.10, label="close_hatch")

    def pick_item(self, name: str, side: str = "south"):
        self.active_action = f"grasp:{name}"
        ix, iy, iz = self.item_pos(name)
        grasp_z = iz + GRASP_Z_OFF
        sx, sy, yaw = self._stand_for(ix, iy, side)
        c, s = math.cos(yaw), math.sin(yaw)
        gx = ix + GRASP_DX_LOCAL * c - GRASP_DY_LOCAL * s
        gy = iy + GRASP_DX_LOCAL * s + GRASP_DY_LOCAL * c
        yield from self.drive_to(sx, sy, yaw)
        self.active_action = f"grasp:{name}"
        yield from self._move_ee(sx, sy, yaw, gx, gy, grasp_z + 0.09, GRIP_OPEN_ARR, hold=3, max_steps=160)
        yield from self._move_ee(sx, sy, yaw, gx, gy, grasp_z, GRIP_OPEN_ARR, hold=4, max_steps=160, max_arm_v=1.4)
        self.active_action = f"close:{name}"
        yield from self._set_grip(GRIP_CLOSE_ARR, CLOSE_STEPS)
        self._carrying = True
        yield from self._move_ee(sx, sy, yaw, gx, gy, CARRY_Z, GRIP_CLOSE_ARR, hold=2, max_steps=180, max_arm_v=CARRY_ARM_V)
        yield from self._retract()

    def place_in_hold(self, name: str, tx: float, ty: float, side: str = "north"):
        self.active_action = f"place:{name}"
        sx, sy, yaw = self._stand_for(tx, ty, side)
        c, s = math.cos(yaw), math.sin(yaw)
        ox, oy = PLACE_OFFSET_LOCAL
        ex = tx - (c * ox - s * oy)
        ey = ty - (s * ox + c * oy)
        drop_z = HOLD_Z + ITEM_BASE_DIMS[name][2] + DROP_Z_OFF
        yield from self.drive_to(sx, sy, yaw)
        self.active_action = f"place:{name}"
        hi_z = max(CARRY_Z, drop_z + 0.12)
        yield from self._move_ee(sx, sy, yaw, ex, ey, hi_z, GRIP_CLOSE_ARR, hold=2, max_steps=180, max_arm_v=1.0)
        # Descend smoothly along straight vertical waypoints with contact guard stopping on touchdown.
        tyaw = float(self.ctrl_cmd[2]) + _wrap_angle(yaw - float(self.ctrl_cmd[2]))
        contact_steps = 0
        for z_wp in (hi_z - 0.05, hi_z - 0.10, hi_z - 0.15, drop_z):
            z_cur = max(drop_z, z_wp)
            goal = np.array([ex, ey, z_cur], dtype=float)
            q_tgt, _, _ = self.rig.solve_ik(sx, sy, tyaw, goal, desired_ee_mat(tyaw), seed_q=self.ctrl_cmd[3:10], iters=120)
            tgt = np.concatenate([[sx, sy, tyaw], q_tgt, GRIP_CLOSE_ARR])
            n_max = 120 if z_cur > drop_z + 1e-4 else 180
            touched = False
            for step in range(n_max):
                if self.game.over:
                    return
                self._step_target(tgt, max_arm_v=1.4)
                yield
                if step >= 4 and self._item_supported(name):
                    contact_steps += 1
                else:
                    contact_steps = 0
                if contact_steps >= 4:
                    touched = True
                    break
                if float(np.max(np.abs(self.rig.arm_q() - q_tgt))) <= 0.025:
                    break
            if touched or z_cur <= drop_z + 1e-4:
                break
        yield from self._set_grip(PLACE_RELEASE_ARR, OPEN_STEPS, max_hand_v=PLACE_OPEN_SPEED)
        self._carrying = False
        yield from self._move_ee(sx, sy, yaw, ex, ey, CARRY_Z, PLACE_RELEASE_ARR, hold=2, max_steps=150)
        yield from self._retract()

    def press_latch(self):
        self.active_action = "press_latch"
        bx, by = self.layout["latch_btn"]
        sx, sy, yaw = self._stand_for(bx, by, "north")
        yield from self.drive_to(sx, sy, yaw)
        self.active_action = "press_latch"
        yield from self._move_ee(sx, sy, yaw, bx, by, HOLD_Z + 0.15, GRIP_PLUNGER_ARR, hold=2, max_steps=140)
        yield from self._move_ee(sx, sy, yaw, bx, by, HOLD_Z + LATCH_PRESS_Z, GRIP_PLUNGER_ARR, hold=10, max_steps=180, max_arm_v=1.5)
        yield from self.wait_s(0.16, label="press_latch")
        yield from self._move_ee(sx, sy, yaw, bx, by, CARRY_Z, GRIP_OPEN_ARR, hold=2, max_steps=140)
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
                round(self.joint(k), 4) for k in ("hatch_hinge", "latch_slide")
            ],
            "hatch_opened": self.game.hatch_opened,
            "hatch_deg": round(self.hatch_deg(), 1),
            "packed_items": list(self.game.packed_items),
            "stacked_items": list(self.game.stacked_items),
            "hatch_latched": self.game.hatch_latched,
            "items": {n: [round(float(v), 4) for v in self.item_pos(n)] for n in self.item_names},
            "score": self.game.score,
            "benchmark_score": self.game.benchmark_score,
        }
