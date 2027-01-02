"""Builds the 3D Potion Craft medieval apothecary workshop and attaches Panda or Stretch 3 in MuJoCo 4.2."""

import math

from env.layout import PANDA_BASE, STRETCH_AISLE_Y, WORKBENCH_Z, XARM7_BASE
from env.robot_loader import robot_mjcf_path
from env.textures import register_apothecary_materials

CHART_CENTER_X = 0.00
CHART_FACE_Y = -0.875
CHART_CENTER_Z = 1.190
MAP_M_PER_UNIT = 0.021


def map_to_chart_xz(mx, my):
    return (CHART_CENTER_X + mx * MAP_M_PER_UNIT, CHART_CENTER_Z + my * MAP_M_PER_UNIT)


def _look_at_xyaxes(eye, target, up_hint=(0.0, 0.0, 1.0)):
    """Compute MuJoCo camera `xyaxes` so `-Z_cam` points straight from `eye` to `target`."""
    fx, fy, fz = target[0] - eye[0], target[1] - eye[1], target[2] - eye[2]
    fl = math.sqrt(fx * fx + fy * fy + fz * fz) or 1.0
    fx, fy, fz = fx / fl, fy / fl, fz / fl
    ux, uy, uz = up_hint
    # right = forward x up_hint
    rx = fy * uz - fz * uy
    ry = fz * ux - fx * uz
    rz = fx * uy - fy * ux
    rl = math.sqrt(rx * rx + ry * ry + rz * rz)
    if rl < 1e-6:
        rx, ry, rz = 1.0, 0.0, 0.0
    else:
        rx, ry, rz = rx / rl, ry / rl, rz / rl
    # cam_up = right x forward (so right x cam_up = -forward => -Z_cam = +forward)
    cx = ry * fz - rz * fy
    cy = rz * fx - rx * fz
    cz = rx * fy - ry * fx
    return [rx, ry, rz, cx, cy, cz]


def _add_vis_box(body, mujoco, name, pos, size, material=None, rgba=None, euler=None):
    kw = dict(
        name=name,
        type=mujoco.mjtGeom.mjGEOM_BOX,
        pos=list(pos),
        size=list(size),
        mass=0.0,
        contype=0,
        conaffinity=0,
        group=2,
    )
    if material:
        kw["material"] = material
    if rgba is not None:
        kw["rgba"] = list(rgba)
    if euler is not None:
        kw["euler"] = list(euler)
    return body.add_geom(**kw)


def _add_vis_cyl(body, mujoco, name, pos, size, material=None, rgba=None, euler=None):
    kw = dict(
        name=name,
        type=mujoco.mjtGeom.mjGEOM_CYLINDER,
        pos=list(pos),
        size=list(size),
        mass=0.0,
        contype=0,
        conaffinity=0,
        group=2,
    )
    if material:
        kw["material"] = material
    if rgba is not None:
        kw["rgba"] = list(rgba)
    if euler is not None:
        kw["euler"] = list(euler)
    return body.add_geom(**kw)


def _add_vis_sphere(body, mujoco, name, pos, radius, material=None, rgba=None):
    kw = dict(
        name=name,
        type=mujoco.mjtGeom.mjGEOM_SPHERE,
        pos=list(pos),
        size=[radius, 0, 0],
        mass=0.0,
        contype=0,
        conaffinity=0,
        group=2,
    )
    if material:
        kw["material"] = material
    if rgba is not None:
        kw["rgba"] = list(rgba)
    return body.add_geom(**kw)


def _add_col_box(body, mujoco, name, pos, size, euler=None, mass=None, grip=False):
    kw = dict(
        name=name,
        type=mujoco.mjtGeom.mjGEOM_BOX,
        pos=list(pos),
        size=list(size),
        rgba=[0.5, 0.5, 0.5, 0.0],
        group=3,
    )
    if euler is not None:
        kw["euler"] = list(euler)
    if mass is not None:
        kw["mass"] = float(mass)
    if grip:
        kw["condim"] = 6
        kw["friction"] = [2.2, 0.03, 0.02]
        kw["solref"] = [0.004, 1.0]
        kw["priority"] = 1
    else:
        kw["condim"] = 4
        kw["friction"] = [1.0, 0.01, 0.005]
    return body.add_geom(**kw)


def _build_room_and_decor(wb, mujoco):
    """Enclosed medieval apothecary workshop: cobblestone floor, plaster walls, timber beams, window, shelves."""
    # Cobblestone floor (visual + thick solid contact plane)
    wb.add_geom(
        name="floor_contact",
        type=mujoco.mjtGeom.mjGEOM_PLANE,
        pos=[0, 0, 0],
        size=[3.0, 3.0, 0.1],
        material="mat_cobblestone",
        friction=[1.1, 0.01, 0.005],
    )

    # Back plaster wall with window cut-out built from panels so real outdoor garden stands behind the window!
    # Window opening spans x in [-1.14, -0.50], z in [0.96, 1.72] at y = -0.94.
    _add_vis_box(wb, mujoco, "wall_back_lower", [0.0, -0.94, 0.48], [1.55, 0.03, 0.48], material="mat_lime_plaster")
    _add_vis_box(wb, mujoco, "wall_back_upper", [0.0, -0.94, 2.08], [1.55, 0.03, 0.36], material="mat_lime_plaster")
    _add_vis_box(wb, mujoco, "wall_back_left", [-1.345, -0.94, 1.34], [0.205, 0.03, 0.38], material="mat_lime_plaster")
    _add_vis_box(wb, mujoco, "wall_back_right", [0.525, -0.94, 1.34], [1.025, 0.03, 0.38], material="mat_lime_plaster")
    # Thick hidden contact backing behind the back wall (scene.md recommendation)
    _add_col_box(wb, mujoco, "wall_back_col", [0.0, -1.20, 1.20], [1.70, 0.25, 1.25])

    # Outdoor sunlit apothecary herb garden backdrop behind the window opening (y = -1.16)
    _add_vis_box(
        wb,
        mujoco,
        "window_garden_backdrop",
        [-0.82, -1.14, 1.34],
        [0.42, 0.008, 0.46],
        material="mat_garden_window",
    )
    # Stone window sill & dark-oak window frame + mullions
    _add_vis_box(wb, mujoco, "window_sill", [-0.82, -0.91, 0.95], [0.35, 0.055, 0.022], material="mat_granite_stone")
    _add_vis_box(wb, mujoco, "window_lintel", [-0.82, -0.91, 1.73], [0.35, 0.05, 0.028], material="mat_dark_oak")
    _add_vis_box(wb, mujoco, "window_jamb_l", [-1.14, -0.92, 1.34], [0.026, 0.045, 0.38], material="mat_dark_oak")
    _add_vis_box(wb, mujoco, "window_jamb_r", [-0.50, -0.92, 1.34], [0.026, 0.045, 0.38], material="mat_dark_oak")
    _add_vis_box(wb, mujoco, "window_mullion_v", [-0.82, -0.925, 1.34], [0.012, 0.02, 0.37], material="mat_dark_oak")
    _add_vis_box(wb, mujoco, "window_mullion_h", [-0.82, -0.925, 1.34], [0.31, 0.02, 0.012], material="mat_dark_oak")

    # Side plaster walls with stone wainscoting dado, timber posts, and oak-beamed ceiling
    _add_vis_box(wb, mujoco, "wall_left", [-1.52, -0.05, 1.48], [0.03, 1.15, 0.96], material="mat_lime_plaster")
    _add_vis_box(wb, mujoco, "wall_left_dado", [-1.51, -0.05, 0.26], [0.035, 1.15, 0.26], material="mat_granite_stone")
    _add_vis_box(wb, mujoco, "wall_left_rail", [-1.50, -0.05, 0.53], [0.042, 1.15, 0.022], material="mat_dark_oak")
    _add_vis_box(wb, mujoco, "wall_right", [1.52, -0.05, 1.48], [0.03, 1.15, 0.96], material="mat_lime_plaster")
    _add_vis_box(wb, mujoco, "wall_right_dado", [1.51, -0.05, 0.26], [0.035, 1.15, 0.26], material="mat_granite_stone")
    _add_vis_box(wb, mujoco, "wall_right_rail", [1.50, -0.05, 0.53], [0.042, 1.15, 0.022], material="mat_dark_oak")
    _add_col_box(wb, mujoco, "wall_left_col", [-1.75, -0.05, 1.22], [0.22, 1.20, 1.25])
    _add_col_box(wb, mujoco, "wall_right_col", [1.75, -0.05, 1.22], [0.22, 1.20, 1.25])
    _add_vis_box(wb, mujoco, "ceiling_planks", [0.0, -0.05, 2.44], [1.55, 1.15, 0.03], material="mat_dark_oak")

    for px in (-1.42, -0.38, 0.42, 1.42):
        _add_vis_box(wb, mujoco, f"timber_post_{px:+.2f}", [px, -0.90, 1.22], [0.038, 0.038, 1.22], material="mat_dark_oak")
    for by in (-0.82, -0.32, 0.22):
        _add_vis_box(wb, mujoco, f"ceiling_beam_{by:+.2f}", [0.0, by, 2.38], [1.52, 0.048, 0.052], material="mat_dark_oak")

    # Apothecary wall shelves on back-right wall with colored glass flasks and leather recipe tomes
    for idx, sz in enumerate((1.14, 1.48)):
        _add_vis_box(wb, mujoco, f"wall_shelf_{idx}", [0.88, -0.83, sz], [0.36, 0.085, 0.016], material="mat_oak_planks")
        _add_vis_box(wb, mujoco, f"shelf_brk_l_{idx}", [0.60, -0.86, sz - 0.045], [0.018, 0.055, 0.04], material="mat_dark_oak")
        _add_vis_box(wb, mujoco, f"shelf_brk_r_{idx}", [1.16, -0.86, sz - 0.045], [0.018, 0.055, 0.04], material="mat_dark_oak")

    flask_specs = [
        ("ruby", [0.64, -0.82, 1.205], [0.82, 0.16, 0.20, 0.88]),
        ("sapphire", [0.76, -0.82, 1.205], [0.18, 0.46, 0.86, 0.88]),
        ("emerald", [0.89, -0.82, 1.205], [0.16, 0.72, 0.44, 0.88]),
        ("amber", [1.02, -0.82, 1.205], [0.90, 0.62, 0.16, 0.88]),
        ("violet", [0.70, -0.82, 1.545], [0.58, 0.24, 0.78, 0.88]),
        ("cyan", [0.84, -0.82, 1.545], [0.20, 0.78, 0.82, 0.88]),
    ]
    for fname, fpos, frgba in flask_specs:
        _add_vis_sphere(wb, mujoco, f"flask_belly_{fname}", fpos, 0.036, rgba=frgba)
        _add_vis_cyl(wb, mujoco, f"flask_neck_{fname}", [fpos[0], fpos[1], fpos[2] + 0.042], [0.013, 0.018], rgba=frgba)
        _add_vis_cyl(wb, mujoco, f"flask_cork_{fname}", [fpos[0], fpos[1], fpos[2] + 0.064], [0.011, 0.008], material="mat_cork_grip")

    # Leather alchemy recipe tomes on upper shelf
    for b_idx, (bx, tilt, col) in enumerate(((1.00, 0.06, "mat_tooled_leather"), (1.05, 0.08, "mat_dark_oak"), (1.10, 0.12, "mat_tooled_leather"))):
        _add_vis_box(wb, mujoco, f"shelf_tome_{b_idx}", [bx, -0.82, 1.565], [0.018, 0.058, 0.068], material=col, euler=[0, tilt, 0])

    # Visible wrought-iron & brass chandelier fixture above the workbench + wall sconce
    _add_vis_cyl(wb, mujoco, "chandelier_rod", [0.02, -0.38, 2.15], [0.012, 0.24], material="mat_cast_iron")
    _add_vis_cyl(wb, mujoco, "chandelier_hub", [0.02, -0.38, 1.90], [0.16, 0.018], material="mat_aged_brass")
    for a_idx, ang in enumerate((0.0, 1.57, 3.14, 4.71)):
        lx = 0.02 + 0.16 * math.cos(ang)
        ly = -0.38 + 0.16 * math.sin(ang)
        _add_vis_sphere(wb, mujoco, f"chandelier_globe_{a_idx}", [lx, ly, 1.88], 0.032, rgba=[1.0, 0.88, 0.62, 0.95])
    _add_vis_box(wb, mujoco, "wall_sconce_arm", [1.38, -0.25, 1.58], [0.08, 0.02, 0.02], material="mat_aged_brass")
    _add_vis_sphere(wb, mujoco, "wall_sconce_globe", [1.30, -0.25, 1.62], 0.034, rgba=[1.0, 0.85, 0.56, 0.95])


def _build_lighting(wb, spec, mujoco, cauldron_xy):
    """Illuminate from visible chandelier, garden window, wall sconce, and glowing hearth coals."""
    spec.visual.global_.offwidth = 1920
    spec.visual.global_.offheight = 1080
    spec.visual.quality.shadowsize = 4096
    spec.visual.quality.offsamples = 4
    spec.visual.headlight.active = 1
    spec.visual.headlight.ambient = [0.13, 0.12, 0.10]
    spec.visual.headlight.diffuse = [0.08, 0.07, 0.06]
    spec.visual.headlight.specular = [0.04, 0.04, 0.03]

    wb.add_light(
        name="chandelier_key",
        pos=[0.05, -0.22, 1.86],
        dir=[0.0, -0.28, -0.96],
        castshadow=1,
        bulbradius=0.09,
        cutoff=130.0,
        exponent=1.5,
        attenuation=[0.85, 0.08, 0.03],
        diffuse=[0.66, 0.56, 0.44],
        specular=[0.32, 0.28, 0.20],
        ambient=[0.05, 0.045, 0.04],
    )
    wb.add_light(
        name="window_daylight",
        pos=[-0.82, -0.78, 1.48],
        dir=[0.55, 0.36, -0.75],
        castshadow=1,
        bulbradius=0.14,
        cutoff=130.0,
        exponent=1.4,
        attenuation=[0.90, 0.07, 0.02],
        diffuse=[0.42, 0.48, 0.56],
        specular=[0.18, 0.20, 0.24],
        ambient=[0.03, 0.035, 0.04],
    )
    wb.add_light(
        name="sconce_fill",
        pos=[1.15, 0.28, 1.62],
        dir=[-0.64, -0.52, -0.56],
        castshadow=0,
        cutoff=140.0,
        exponent=1.4,
        attenuation=[0.95, 0.08, 0.03],
        diffuse=[0.26, 0.22, 0.17],
        specular=[0.10, 0.09, 0.07],
    )
    wb.add_light(
        name="hearth_ember_light",
        pos=[cauldron_xy[0], cauldron_xy[1] + 0.08, WORKBENCH_Z + 0.065],
        dir=[0.0, 0.2, 0.98],
        castshadow=0,
        cutoff=160.0,
        exponent=1.1,
        attenuation=[0.80, 0.20, 0.08],
        diffuse=[0.62, 0.28, 0.09],
        specular=[0.28, 0.12, 0.04],
    )


def _build_workbench(wb, mujoco):
    """Carved oak apothecary workbench with separated plank visuals and matching contact slabs."""
    # Tabletop at z = 0.740 m (44 mm thick oak slab)
    _add_vis_box(wb, mujoco, "bench_top_vis", [0.0, -0.61, WORKBENCH_Z - 0.022], [0.68, 0.275, 0.022], material="mat_oak_planks")
    _add_vis_box(wb, mujoco, "bench_trim_f", [0.0, -0.332, WORKBENCH_Z - 0.024], [0.685, 0.008, 0.026], material="mat_dark_oak")
    _add_col_box(wb, mujoco, "bench_top_col", [0.0, -0.61, WORKBENCH_Z - 0.022], [0.68, 0.275, 0.022])

    # Four carved oak legs and lower storage shelf (contact matches visible geometry)
    leg_h = (WORKBENCH_Z - 0.044) * 0.5
    for lx in (-0.61, 0.61):
        for ly in (-0.83, -0.39):
            _add_vis_box(wb, mujoco, f"bench_leg_v_{lx:+.2f}_{ly:+.2f}", [lx, ly, leg_h], [0.036, 0.036, leg_h], material="mat_dark_oak")
            _add_col_box(wb, mujoco, f"bench_leg_c_{lx:+.2f}_{ly:+.2f}", [lx, ly, leg_h], [0.036, 0.036, leg_h])
    _add_vis_box(wb, mujoco, "bench_lower_shelf", [0.0, -0.61, 0.20], [0.60, 0.22, 0.016], material="mat_dark_oak")
    _add_vis_box(wb, mujoco, "under_crate_l", [-0.36, -0.62, 0.295], [0.11, 0.12, 0.08], material="mat_oak_planks")
    _add_vis_cyl(wb, mujoco, "under_jar_r", [0.34, -0.60, 0.295], [0.065, 0.08], material="mat_granite_stone")


def _build_alchemy_chart(wb, mujoco, layout):
    """Framed parchment Alchemy Map behind cauldron with 3D skull hazard, target rings, and live sliding pin."""
    # Oak frame + vellum parchment face
    _add_vis_box(wb, mujoco, "chart_frame", [CHART_CENTER_X, CHART_FACE_Y - 0.018, CHART_CENTER_Z], [0.305, 0.016, 0.305], material="mat_dark_oak")
    _add_vis_box(wb, mujoco, "chart_parchment", [CHART_CENTER_X, CHART_FACE_Y, CHART_CENTER_Z], [0.278, 0.004, 0.278], material="mat_alchemy_parchment")
    _add_vis_cyl(wb, mujoco, "chart_origin_rose", [CHART_CENTER_X, CHART_FACE_Y + 0.005, CHART_CENTER_Z], [0.011, 0.003], material="mat_aged_brass", euler=[1.5708, 0, 0])

    # 3D Ivory Skull & Crossed-Bones Hazard Zone at layout["bone_xy"]
    bx, bz = map_to_chart_xz(*layout["bone_xy"])
    br = layout["bone_radius"] * MAP_M_PER_UNIT
    _add_vis_cyl(wb, mujoco, "chart_bone_zone", [bx, CHART_FACE_Y + 0.005, bz], [br, 0.002], rgba=[0.74, 0.18, 0.14, 0.36], euler=[1.5708, 0, 0])
    _add_vis_sphere(wb, mujoco, "chart_skull_cranium", [bx, CHART_FACE_Y + 0.012, bz + 0.005], 0.013, material="mat_bone_ivory")
    _add_vis_box(wb, mujoco, "chart_skull_jaw", [bx, CHART_FACE_Y + 0.011, bz - 0.007], [0.007, 0.006, 0.005], material="mat_bone_ivory")
    _add_vis_sphere(wb, mujoco, "chart_skull_eye_l", [bx - 0.0045, CHART_FACE_Y + 0.022, bz + 0.005], 0.003, rgba=[0.12, 0.08, 0.08, 1.0])
    _add_vis_sphere(wb, mujoco, "chart_skull_eye_r", [bx + 0.0045, CHART_FACE_Y + 0.022, bz + 0.005], 0.003, rgba=[0.12, 0.08, 0.08, 1.0])
    _add_vis_box(wb, mujoco, "chart_crossbone_1", [bx, CHART_FACE_Y + 0.008, bz - 0.002], [0.024, 0.003, 0.003], material="mat_bone_ivory", euler=[0, 0.55, 0])
    _add_vis_box(wb, mujoco, "chart_crossbone_2", [bx, CHART_FACE_Y + 0.008, bz - 0.002], [0.024, 0.003, 0.003], material="mat_bone_ivory", euler=[0, -0.55, 0])

    # 3D Concentric Target Effect Node (Tier I, II, III rings) at layout["target_xy"]
    tx, tz = map_to_chart_xz(*layout["target_xy"])
    effect_colors = {
        "Frost": [0.22, 0.72, 0.96, 0.92],
        "Fire": [0.96, 0.42, 0.14, 0.92],
        "Poisoning": [0.56, 0.84, 0.18, 0.92],
        "Healing": [0.92, 0.24, 0.34, 0.92],
    }
    ecol = effect_colors.get(layout["effect"], [0.22, 0.78, 0.88, 0.92])
    _add_vis_cyl(wb, mujoco, "chart_tier1_ring", [tx, CHART_FACE_Y + 0.005, tz], [1.48 * MAP_M_PER_UNIT, 0.0018], rgba=[ecol[0], ecol[1], ecol[2], 0.26], euler=[1.5708, 0, 0])
    _add_vis_cyl(wb, mujoco, "chart_tier2_ring", [tx, CHART_FACE_Y + 0.0065, tz], [0.75 * MAP_M_PER_UNIT, 0.0022], rgba=[0.95, 0.78, 0.24, 0.50], euler=[1.5708, 0, 0])
    _add_vis_cyl(wb, mujoco, "chart_tier3_bullseye", [tx, CHART_FACE_Y + 0.008, tz], [0.40 * MAP_M_PER_UNIT, 0.003], rgba=ecol, euler=[1.5708, 0, 0])

    # Live 2-DOF sliding glass potion-bottle pin on the Alchemy Map (actuated visual gauge)
    pin = wb.add_body(name="chart_potion_pin", pos=[CHART_CENTER_X, CHART_FACE_Y + 0.016, CHART_CENTER_Z])
    pin.mass = 0.02
    pin.inertia = [1e-5, 1e-5, 1e-5]
    pin.add_joint(name="chart_pin_x", type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[1, 0, 0], range=[-0.26, 0.26], damping=6.0)
    pin.add_joint(name="chart_pin_z", type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, 0, 1], range=[-0.26, 0.26], damping=6.0)
    _add_vis_sphere(pin, mujoco, "chart_pin_flask", [0, 0, 0], 0.012, rgba=[0.20, 0.94, 0.78, 0.98])
    _add_vis_cyl(pin, mujoco, "chart_pin_neck", [0, 0, 0.013], [0.0045, 0.005], material="mat_aged_brass")


def _build_cauldron_and_spoon(wb, mujoco, cauldron_xy):
    """Stone hearth with glowing embers, cast-iron cauldron basin, and hinged wooden stirring spoon."""
    cx, cy = cauldron_xy
    z0 = WORKBENCH_Z

    # Stone hearth box & incandescent coal bed
    _add_vis_box(wb, mujoco, "hearth_stone", [cx, cy, z0 + 0.014], [0.095, 0.095, 0.014], material="mat_granite_stone")
    _add_vis_cyl(wb, mujoco, "hearth_coals", [cx, cy, z0 + 0.029], [0.076, 0.004], material="mat_glowing_coals")
    _add_col_box(wb, mujoco, "hearth_base_col", [cx, cy, z0 + 0.022], [0.090, 0.090, 0.022])

    # Cast-iron cauldron tripod legs, outer belly visuals, and hollow 4-walled contact basin
    for idx, ang in enumerate((0.6, 2.54, 4.71)):
        lx, ly = cx + 0.078 * math.cos(ang), cy + 0.078 * math.sin(ang)
        _add_vis_cyl(wb, mujoco, f"caul_leg_{idx}", [lx, ly, z0 + 0.036], [0.010, 0.022], material="mat_cast_iron")

    # Cauldron basin floor at z0 + 0.046 = 0.786 m, rim at z0 + 0.115 = 0.855 m
    _add_col_box(wb, mujoco, "caul_floor_col", [cx, cy, z0 + 0.042], [0.082, 0.082, 0.006])
    wall_offsets = (
        ("n", [cx, cy - 0.084, z0 + 0.080], [0.088, 0.008, 0.035]),
        ("s", [cx, cy + 0.084, z0 + 0.080], [0.088, 0.008, 0.035]),
        ("e", [cx + 0.084, cy, z0 + 0.080], [0.008, 0.080, 0.035]),
        ("w", [cx - 0.084, cy, z0 + 0.080], [0.008, 0.080, 0.035]),
    )
    for tag, wpos, wsize in wall_offsets:
        _add_col_box(wb, mujoco, f"caul_wall_c_{tag}", wpos, wsize)

    # Hollow 12-sided sculpted cast-iron cauldron belly + rim ring revealing the glowing emerald potion brew inside!
    for seg in range(12):
        ang = seg * (2.0 * math.pi / 12.0)
        rx, ry = cx + 0.092 * math.cos(ang), cy + 0.092 * math.sin(ang)
        _add_vis_box(
            wb,
            mujoco,
            f"caul_stave_{seg}",
            [rx, ry, z0 + 0.078],
            [0.011, 0.027, 0.036],
            material="mat_cast_iron",
            euler=[0.0, 0.0, ang],
        )
        _add_vis_box(
            wb,
            mujoco,
            f"caul_lip_{seg}",
            [cx + 0.096 * math.cos(ang), cy + 0.096 * math.sin(ang), z0 + 0.113],
            [0.013, 0.028, 0.006],
            material="mat_cast_iron",
            euler=[0.0, 0.0, ang],
        )
    _add_vis_box(wb, mujoco, "caul_ear_l", [cx - 0.110, cy, z0 + 0.095], [0.010, 0.022, 0.008], material="mat_aged_brass")
    _add_vis_box(wb, mujoco, "caul_ear_r", [cx + 0.110, cy, z0 + 0.095], [0.010, 0.022, 0.008], material="mat_aged_brass")
    _add_vis_cyl(wb, mujoco, "caul_liquid_vis", [cx, cy, z0 + 0.086], [0.084, 0.004], material="mat_potion_liquid")
    # Floating potion bubbles on the liquid surface
    for b_i, (bx_o, by_o, br_o) in enumerate(((-0.025, 0.018, 0.007), (0.028, -0.012, 0.006), (0.005, 0.032, 0.005))):
        _add_vis_sphere(wb, mujoco, f"caul_bubble_{b_i}", [cx + bx_o, cy + by_o, z0 + 0.090], br_o, rgba=[0.62, 0.98, 0.86, 0.85])

    # Hinged wooden stirring spoon at back-center of cauldron (cx, cy - 0.045, z0 + 0.115)
    # Hinges around X (forward/back ±Y sweep parallel to ±X finger pads so handle never pries gripper open)
    spoon = wb.add_body(name="stirring_spoon", pos=[cx, cy - 0.045, z0 + 0.115])
    spoon.add_joint(
        name="spoon_joint",
        type=mujoco.mjtJoint.mjJNT_HINGE,
        axis=[1, 0, 0],
        range=[-0.62, 0.62],
        stiffness=0.22,
        damping=0.18,
    )
    # Lower paddle dipping into potion liquid + turned oak handle with brass ferrules
    _add_vis_box(spoon, mujoco, "spoon_paddle_vis", [0.0, 0.010, -0.036], [0.014, 0.005, 0.028], material="mat_oak_planks")
    _add_vis_cyl(spoon, mujoco, "spoon_shaft_vis", [0.0, 0.0, 0.016], [0.0075, 0.034], material="mat_oak_planks")
    _add_vis_cyl(spoon, mujoco, "spoon_ferrule_low", [0.0, 0.0, 0.022], [0.013, 0.004], material="mat_aged_brass")
    _add_vis_cyl(spoon, mujoco, "spoon_grip_vis", [0.0, 0.0, 0.045], [0.015, 0.022], material="mat_cork_grip")
    _add_vis_sphere(spoon, mujoco, "spoon_pommel_vis", [0.0, 0.0, 0.069], 0.015, material="mat_dark_oak")
    spoon_col = spoon.add_geom(
        name="spoon_grip_col",
        type=mujoco.mjtGeom.mjGEOM_CYLINDER,
        pos=[0.0, 0.0, 0.045],
        size=[0.014, 0.016, 0.0],
        euler=[0.0, 1.5707963, 0.0],
        mass=0.08,
        rgba=[0.5, 0.5, 0.5, 0.0],
        group=3,
        condim=3,
        friction=[2.4, 0.005, 0.001],
        solref=[0.004, 1.0],
        priority=2,
    )


def _build_bellows(wb, mujoco, bellows_xy):
    """Spring-loaded leather-and-brass hearth bellows."""
    bx, by = bellows_xy
    z0 = WORKBENCH_Z

    _add_vis_box(wb, mujoco, "bellows_bottom_oak", [bx, by, z0 + 0.010], [0.046, 0.054, 0.010], material="mat_dark_oak")
    _add_col_box(wb, mujoco, "bellows_bottom_col", [bx, by, z0 + 0.010], [0.046, 0.054, 0.010])
    _add_vis_cyl(
        wb,
        mujoco,
        "bellows_nozzle",
        [bx + 0.068, by - 0.030, z0 + 0.024],
        [0.009, 0.032],
        material="mat_aged_brass",
        euler=[0.4, 1.45, 0],
    )
    _add_vis_cyl(wb, mujoco, "bellows_leather_low", [bx, by, z0 + 0.034], [0.042, 0.016], material="mat_tooled_leather")

    top = wb.add_body(name="bellows_top", pos=[bx, by, z0 + 0.085])
    top.add_joint(
        name="bellows_joint",
        type=mujoco.mjtJoint.mjJNT_SLIDE,
        axis=[0, 0, -1],
        range=[0.0, 0.044],
        stiffness=180.0,
        damping=8.0,
    )
    _add_vis_cyl(top, mujoco, "bellows_leather_up", [0.0, 0.0, -0.022], [0.040, 0.018], material="mat_tooled_leather")
    _add_vis_box(top, mujoco, "bellows_top_oak", [0.0, 0.0, 0.0], [0.044, 0.052, 0.009], material="mat_oak_planks")
    _add_vis_cyl(top, mujoco, "bellows_brass_boss", [0.0, 0.0, 0.010], [0.024, 0.003], material="mat_aged_brass")
    _add_col_box(top, mujoco, "bellows_top_col", [0.0, 0.0, 0.002], [0.044, 0.052, 0.010], mass=0.14)


def _build_water_ewer(wb, mujoco, ewer_xy):
    """Free-body brass water ewer on an oak coaster, with flat-sided 32 mm grip collar and pouring spout."""
    wx, wy = ewer_xy
    z0 = WORKBENCH_Z

    # Shallow oak coaster (4 mm tall)
    _add_vis_cyl(wb, mujoco, "ewer_coaster_vis", [wx, wy, z0 + 0.002], [0.042, 0.002], material="mat_dark_oak")
    _add_col_box(wb, mujoco, "ewer_coaster_col", [wx, wy, z0 + 0.002], [0.036, 0.036, 0.002])

    ewer = wb.add_body(name="water_ewer", pos=[wx, wy, z0 + 0.0041])
    ewer.add_freejoint(name="water_ewer_joint")
    # Flat brass foot (z_local in [0, 0.014]) + bulbous brass belly + spout along +X + 32 mm flat grip collar
    _add_col_box(ewer, mujoco, "ewer_foot_col", [0.0, 0.0, 0.008], [0.026, 0.026, 0.008], mass=0.075)
    _add_col_box(ewer, mujoco, "ewer_grip_col", [0.0, 0.0, 0.074], [0.016, 0.017, 0.024], mass=0.060, grip=True)

    _add_vis_cyl(ewer, mujoco, "ewer_foot_vis", [0.0, 0.0, 0.007], [0.028, 0.007], material="mat_aged_brass")
    _add_vis_sphere(ewer, mujoco, "ewer_belly_vis", [0.0, 0.0, 0.034], 0.030, material="mat_aged_brass")
    _add_vis_cyl(ewer, mujoco, "ewer_grip_vis", [0.0, 0.0, 0.074], [0.0155, 0.023], material="mat_cork_grip")
    _add_vis_cyl(ewer, mujoco, "ewer_rim_vis", [0.0, 0.0, 0.099], [0.021, 0.0035], material="mat_aged_brass")
    _add_vis_cyl(
        ewer,
        mujoco,
        "ewer_spout_vis",
        [0.034, 0.0, 0.056],
        [0.006, 0.024],
        material="mat_aged_brass",
        euler=[0.0, 0.85, 0.0],
    )
    ewer.add_site(name="ewer_spout", pos=[0.052, 0.0, 0.072], size=[0.006, 0, 0])

    # Visual water-pour stream (parked invisible until pouring occurs)
    stream = wb.add_body(name="water_pour_fx", pos=[0.0, 0.0, -1.0], mocap=True)
    _add_vis_cyl(stream, mujoco, "water_stream_vis", [0.0, 0.0, -0.045], [0.006, 0.045], rgba=[0.36, 0.82, 0.98, 0.78])


def _build_mortar_and_pestle(wb, mujoco, mortar_xy):
    """Chamfered granite mortar basin and counterbalanced spring-rocker apothecary pestle."""
    mx, my = mortar_xy
    z0 = WORKBENCH_Z

    # Granite mortar pedestal + wide flat basin floor at z0 + 0.016, with outer containment walls
    _add_col_box(wb, mujoco, "mortar_floor_col", [mx, my, z0 + 0.008], [0.062, 0.062, 0.008])
    _add_vis_cyl(wb, mujoco, "mortar_base_vis", [mx, my, z0 + 0.012], [0.066, 0.012], material="mat_granite_stone")

    mortar_walls = (
        ("n", [mx, my - 0.064, z0 + 0.021], [0.064, 0.005, 0.007]),
        ("s", [mx, my + 0.064, z0 + 0.021], [0.064, 0.005, 0.007]),
        ("e", [mx + 0.064, my, z0 + 0.021], [0.005, 0.060, 0.007]),
        ("w", [mx - 0.064, my, z0 + 0.021], [0.005, 0.060, 0.007]),
    )
    for tag, cpos, csize in mortar_walls:
        _add_col_box(wb, mujoco, f"mortar_wall_c_{tag}", cpos, csize)

    # 10-sided carved octagonal/round granite mortar bowl rim
    for seg in range(10):
        ang = seg * (2.0 * math.pi / 10.0)
        _add_vis_box(
            wb,
            mujoco,
            f"mortar_wall_vis_{seg}",
            [mx + 0.056 * math.cos(ang), my + 0.056 * math.sin(ang), z0 + 0.028],
            [0.010, 0.020, 0.020],
            material="mat_granite_stone",
            euler=[0.0, -0.35, ang],
        )

    # Oak-and-brass stamping pestle stanchion behind the mortar (mx, my - 0.160, low stanchion clear of fingers)
    _add_vis_box(wb, mujoco, "pestle_post_vis", [mx, my - 0.160, z0 + 0.058], [0.020, 0.020, 0.058], material="mat_dark_oak")
    _add_col_box(wb, mujoco, "pestle_post_col", [mx, my - 0.160, z0 + 0.058], [0.018, 0.018, 0.056])
    _add_vis_box(wb, mujoco, "pestle_collar_brass", [mx, my - 0.128, z0 + 0.112], [0.016, 0.036, 0.010], material="mat_aged_brass")

    # Vertical spring-return stamping pestle: grip handle sits 9.5 cm behind mortar center (mx, my - 0.095)
    # Stone pestle head stamps at (mx, my - 0.044) while herbs sit upright on the flat floor at (mx, my + 0.016)!
    stamper = wb.add_body(name="mortar_pestle", pos=[mx, my - 0.095, z0 + 0.155])
    stamper.add_joint(
        name="pestle_joint",
        type=mujoco.mjtJoint.mjJNT_SLIDE,
        axis=[0, 0, -1],
        range=[0.0, 0.056],
        stiffness=120.0,
        damping=6.5,
    )
    _add_vis_cyl(stamper, mujoco, "pestle_grip_vis", [0.0, 0.0, 0.0], [0.015, 0.022], material="mat_cork_grip")
    _add_vis_sphere(stamper, mujoco, "pestle_pommel_vis", [0.0, 0.0, 0.024], 0.015, material="mat_aged_brass")
    _add_col_box(stamper, mujoco, "pestle_grip_col", [0.0, 0.0, 0.0], [0.016, 0.016, 0.024], mass=0.06, grip=True)
    _add_vis_box(stamper, mujoco, "pestle_beam_vis", [0.0, 0.028, -0.020], [0.011, 0.032, 0.007], material="mat_aged_brass")
    _add_vis_cyl(stamper, mujoco, "pestle_club_vis", [0.0, 0.051, -0.040], [0.015, 0.020], material="mat_granite_stone")
    _add_vis_sphere(stamper, mujoco, "pestle_head_vis", [0.0, 0.051, -0.060], 0.017, material="mat_granite_stone")
    _add_col_box(stamper, mujoco, "pestle_head_col", [0.0, 0.051, -0.050], [0.014, 0.014, 0.016], mass=0.06)


def _build_herbs_and_bowls(wb, mujoco, herb_bowls):
    """Four shallow carved dark-oak bowls holding distinct sculpted 3D botanical herbs."""
    z0 = WORKBENCH_Z
    for herb, (hx, hy) in herb_bowls.items():
        # Shallow 4 mm oak saucer so fingers pinching at z0 + 0.034 m have 20 mm clearance
        _add_vis_cyl(wb, mujoco, f"bowl_base_{herb}", [hx, hy, z0 + 0.002], [0.036, 0.002], material="mat_dark_oak")
        _add_vis_cyl(wb, mujoco, f"bowl_rim_{herb}", [hx, hy, z0 + 0.0045], [0.040, 0.002], material="mat_oak_planks")
        _add_col_box(wb, mujoco, f"bowl_col_{herb}", [hx, hy, z0 + 0.002], [0.034, 0.034, 0.002])

        body = wb.add_body(name=f"herb_{herb}", pos=[hx, hy, z0 + 0.0041])
        body.add_freejoint(name=f"herb_{herb}_joint")
        # Low-CoM stable flat foot + 32 mm flat-sided cork/stem grip block (total mass 0.085 kg)
        _add_col_box(body, mujoco, f"{herb}_foot_col", [0.0, 0.0, 0.005], [0.021, 0.021, 0.005], mass=0.050)
        _add_col_box(body, mujoco, f"{herb}_grip_col", [0.0, 0.0, 0.028], [0.016, 0.016, 0.021], mass=0.035, grip=True)
        _add_vis_cyl(body, mujoco, f"{herb}_foot_vis", [0.0, 0.0, 0.005], [0.021, 0.005], material="mat_dark_oak")
        _add_vis_cyl(body, mujoco, f"{herb}_stem_vis", [0.0, 0.0, 0.026], [0.0155, 0.019], material="mat_cork_grip")
        _add_vis_cyl(body, mujoco, f"{herb}_band_vis", [0.0, 0.0, 0.043], [0.0165, 0.0025], material="mat_aged_brass")

        # Distinct multi-geom 3D botanical crown per herb species (Question 8: distinct real shapes)
        if herb == "waterbloom":
            for p_i, ang in enumerate((0.0, 1.57, 3.14, 4.71)):
                px, py = 0.009 * math.cos(ang), 0.009 * math.sin(ang)
                _add_vis_sphere(body, mujoco, f"{herb}_petal_{p_i}", [px, py, 0.054], 0.0095, material="mat_herb_waterbloom")
            _add_vis_sphere(body, mujoco, f"{herb}_stamen", [0.0, 0.0, 0.059], 0.006, material="mat_aged_brass")
        elif herb == "firebell":
            _add_vis_cyl(body, mujoco, f"{herb}_calyx", [0.0, 0.0, 0.054], [0.013, 0.010], material="mat_herb_firebell")
            _add_vis_sphere(body, mujoco, f"{herb}_dome", [0.0, 0.0, 0.064], 0.012, material="mat_herb_firebell")
            _add_vis_sphere(body, mujoco, f"{herb}_ember", [0.0, 0.0, 0.048], 0.006, rgba=[1.0, 0.82, 0.22, 1.0])
        elif herb == "terraria":
            _add_vis_sphere(body, mujoco, f"{herb}_tuber_main", [0.0, 0.0, 0.053], 0.013, material="mat_herb_terraria")
            _add_vis_sphere(body, mujoco, f"{herb}_tuber_l", [-0.009, 0.004, 0.060], 0.0075, material="mat_herb_terraria")
            _add_vis_sphere(body, mujoco, f"{herb}_tuber_r", [0.008, -0.005, 0.058], 0.007, material="mat_herb_terraria")
        elif herb == "windbloom":
            for p_i, ang in enumerate((0.4, 2.5, 4.6)):
                px, py = 0.008 * math.cos(ang), 0.008 * math.sin(ang)
                _add_vis_sphere(body, mujoco, f"{herb}_puff_{p_i}", [px, py, 0.056], 0.010, material="mat_herb_windbloom")


def _attach_robot(spec, wb, mujoco, robot_kind):
    """Attach published Franka Emika Panda or Hello Robot Stretch 3 with stiffened fingertip pads and cameras."""
    xml_path = robot_mjcf_path(robot_kind)
    robot_spec = mujoco.MjSpec.from_file(str(xml_path))
    for light in list(robot_spec.lights):
        light.active = 0

    if robot_kind == "panda":
        # Stiffen fingertip pads and set realistic 40 N per-finger pinch force (references/physics.md)
        for geom in robot_spec.geoms:
            parent_name = geom.parent.name if geom.parent else ""
            if parent_name in ("left_finger", "right_finger") and geom.type == mujoco.mjtGeom.mjGEOM_BOX:
                geom.condim = 6
                geom.friction = [2.4, 0.03, 0.02]
                geom.solref = [0.004, 1.0]
                geom.priority = 1
        act8 = robot_spec.actuator("actuator8")
        act8.ctrlrange = [-0.012, 0.040]
        act8.forcerange = [-80.0, 80.0]
        act8.gainprm[0] = 2200.0
        act8.biasprm[1] = -2200.0
        act8.biasprm[2] = -90.0
        # Add onboard wrist camera + housing on Panda hand looking directly between the two fingers
        hand_body = robot_spec.body("hand")
        _add_vis_box(hand_body, mujoco, "wrist_cam_housing", [0.048, 0.0, 0.028], [0.014, 0.022, 0.012], rgba=[0.16, 0.17, 0.19, 1.0])
        hand_body.add_camera(
            name="wrist_cam",
            pos=[0.056, 0.0, 0.026],
            xyaxes=_look_at_xyaxes([0.056, 0.0, 0.026], [0.0, 0.0, 0.112], up_hint=[-1.0, 0.0, 0.0]),
            fovy=64,
        )
        # Carved dark-oak & cast-iron robot mount pedestal in front of workbench
        bx, by, bz = PANDA_BASE
        _add_vis_cyl(wb, mujoco, "panda_pedestal_col_v", [bx, by, bz * 0.5], [0.088, bz * 0.5], material="mat_cast_iron")
        _add_vis_cyl(wb, mujoco, "panda_pedestal_flange", [bx, by, 0.022], [0.135, 0.022], material="mat_dark_oak")
        _add_col_box(wb, mujoco, "panda_pedestal_c", [bx, by, bz * 0.5], [0.085, 0.085, bz * 0.5])
        mount = wb.add_frame(pos=list(PANDA_BASE), euler=[0.0, 0.0, -1.5707963])
        spec.attach(robot_spec, prefix="robot_", frame=mount)
    elif robot_kind == "stretch3":
        base_body = robot_spec.body("base_link")
        for j in list(base_body.joints):
            robot_spec.delete(j)
        base_body.add_joint(
            name="base_x",
            type=mujoco.mjtJoint.mjJNT_SLIDE,
            axis=[1, 0, 0],
            range=[-1.15, 1.15],
            damping=65.0,
            armature=1.5,
        )
        base_body.add_joint(
            name="base_y",
            type=mujoco.mjtJoint.mjJNT_SLIDE,
            axis=[0, 1, 0],
            range=[-0.35, 0.35],
            damping=65.0,
            armature=1.5,
        )
        base_body.add_joint(
            name="base_yaw",
            type=mujoco.mjtJoint.mjJNT_HINGE,
            axis=[0, 0, 1],
            range=[-3.14, 3.14],
            damping=25.0,
            armature=0.8,
        )
        for aname, jtarget, gain, damp, frange, crange in (
            ("base_x_act", "base_x", 900.0, -115.0, [-150.0, 150.0], [-1.15, 1.15]),
            ("base_y_act", "base_y", 900.0, -115.0, [-150.0, 150.0], [-0.35, 0.35]),
            ("base_yaw_act", "base_yaw", 260.0, -35.0, [-60.0, 60.0], [-3.14, 3.14]),
        ):
            act = robot_spec.add_actuator(name=aname, target=jtarget, trntype=mujoco.mjtTrn.mjTRN_JOINT)
            act.dyntype = mujoco.mjtDyn.mjDYN_NONE
            act.gaintype = mujoco.mjtGain.mjGAIN_FIXED
            act.biastype = mujoco.mjtBias.mjBIAS_AFFINE
            act.gainprm[0] = gain
            act.biasprm[1] = -gain
            act.biasprm[2] = damp
            act.forcerange = frange
            act.ctrlrange = crange

        act_lift = robot_spec.actuator("lift")
        act_lift.gainprm[0] = 850.0
        act_lift.biasprm[1] = -850.0
        act_lift.forcerange = [-115.0, 115.0]

        act_arm = robot_spec.actuator("arm")
        act_arm.gainprm[0] = 720.0
        act_arm.biasprm[1] = -720.0
        act_arm.forcerange = [-95.0, 95.0]

        for geom in robot_spec.geoms:
            parent_name = geom.parent.name if geom.parent else ""
            if parent_name in ("rubber_tip_left", "rubber_tip_right") and geom.type == mujoco.mjtGeom.mjGEOM_BOX:
                geom.condim = 6
                geom.friction = [2.4, 0.03, 0.02]
                geom.solref = [0.004, 1.0]
                geom.priority = 1
        mount = wb.add_frame(pos=[0.0, STRETCH_AISLE_Y, 0.002], euler=[0.0, 0.0, 0.0])
        spec.attach(robot_spec, prefix="robot_", frame=mount)
    elif robot_kind == "xarm7":
        for geom in robot_spec.geoms:
            parent_name = geom.parent.name if geom.parent else ""
            if parent_name in ("left_finger", "right_finger") and geom.type == mujoco.mjtGeom.mjGEOM_BOX:
                geom.condim = 6
                geom.friction = [2.4, 0.03, 0.02]
                geom.solref = [0.004, 1.0]
                geom.priority = 1
        for i, lim in ((1, 70.0), (2, 70.0), (3, 50.0), (4, 50.0), (5, 50.0), (6, 32.0), (7, 32.0)):
            act_i = robot_spec.actuator(f"act{i}")
            act_i.forcerange = [-lim, lim]
        act_g = robot_spec.actuator("gripper")
        act_g.forcerange = [-75.0, 75.0]
        palm_body = robot_spec.body("xarm_gripper_base_link")
        _add_vis_box(palm_body, mujoco, "wrist_cam_housing", [0.044, 0.0, 0.032], [0.012, 0.020, 0.012], rgba=[0.16, 0.17, 0.19, 1.0])
        palm_body.add_camera(
            name="wrist_cam",
            pos=[0.052, 0.0, 0.032],
            xyaxes=_look_at_xyaxes([0.052, 0.0, 0.032], [0.0, 0.0, 0.160], up_hint=[1.0, 0.0, 0.0]),
            fovy=64,
        )
        bx, by, bz = XARM7_BASE
        ped_h = bz + 0.120
        _add_vis_cyl(wb, mujoco, "xarm7_pedestal_col_v", [bx, by, ped_h * 0.5], [0.082, ped_h * 0.5], material="mat_cast_iron")
        _add_vis_cyl(wb, mujoco, "xarm7_pedestal_flange", [bx, by, 0.022], [0.125, 0.022], material="mat_dark_oak")
        _add_col_box(wb, mujoco, "xarm7_pedestal_c", [bx, by, ped_h * 0.5], [0.080, 0.080, ped_h * 0.5])
        mount = wb.add_frame(pos=list(XARM7_BASE), euler=[0.0, 0.0, -1.5707963])
        spec.attach(robot_spec, prefix="robot_", frame=mount)
    else:
        raise ValueError(f"unsupported robot_kind: {robot_kind!r}")


def _add_scene_cameras(wb):
    """Player camera, inspection cameras, and close-up object camera — all rendered by the same live MuJoCo renderer."""
    # Main player view: elevated over-the-left-shoulder alchemist perspective seeing workbench + Alchemy Map
    wb.add_camera(
        name="player_cam",
        pos=[-0.64, 0.44, 1.38],
        xyaxes=_look_at_xyaxes([-0.64, 0.44, 1.38], [0.06, -0.64, 0.88]),
        fovy=52,
    )
    # Whole-room architectural view showing walls, window + outdoor garden, shelves, workbench, and robot
    wb.add_camera(
        name="whole_scene_cam",
        pos=[-0.92, 0.78, 1.50],
        xyaxes=_look_at_xyaxes([-0.92, 0.78, 1.50], [0.08, -0.62, 0.92]),
        fovy=58,
    )
    # Crisp unobstructed close-up of ALL workbench tools (water ewer, bellows, cauldron, mortar, pestle, and 4 herbs)
    wb.add_camera(
        name="closeup_cam",
        pos=[0.04, -0.39, 1.12],
        xyaxes=_look_at_xyaxes([0.04, -0.39, 1.12], [0.04, -0.53, 0.68]),
        fovy=64,
    )


def build_mj_model(layout):
    """Compile and return `(model, data)` for `layout` in MuJoCo 4.2."""
    import mujoco

    spec = mujoco.MjSpec()
    spec.modelname = f"potion_craft_{layout['robot_kind']}_seed_{layout['seed']}"
    spec.compiler.degree = False
    spec.option.timestep = 0.002
    spec.option.integrator = mujoco.mjtIntegrator.mjINT_IMPLICITFAST
    spec.option.cone = mujoco.mjtCone.mjCONE_ELLIPTIC
    spec.option.impratio = 10.0
    spec.option.noslip_iterations = 3

    register_apothecary_materials(spec, mujoco)
    wb = spec.worldbody
    _build_room_and_decor(wb, mujoco)
    _build_lighting(wb, spec, mujoco, layout["cauldron_xy"])
    _build_workbench(wb, mujoco)
    _build_alchemy_chart(wb, mujoco, layout)
    _build_cauldron_and_spoon(wb, mujoco, layout["cauldron_xy"])
    _build_bellows(wb, mujoco, layout["bellows_xy"])
    _build_water_ewer(wb, mujoco, layout["water_ewer_xy"])
    _build_mortar_and_pestle(wb, mujoco, layout["mortar_xy"])
    _build_herbs_and_bowls(wb, mujoco, layout["herb_bowls"])
    _attach_robot(spec, wb, mujoco, layout.get("robot_kind", "panda"))
    _add_scene_cameras(wb)

    # Actuators for the live 2D wall-chart potion-bottle indicator pin
    act_x = spec.add_actuator(
        name="act_chart_pin_x",
        target="chart_pin_x",
        trntype=mujoco.mjtTrn.mjTRN_JOINT,
    )
    act_x.dyntype = mujoco.mjtDyn.mjDYN_NONE
    act_x.gaintype = mujoco.mjtGain.mjGAIN_FIXED
    act_x.biastype = mujoco.mjtBias.mjBIAS_AFFINE
    act_x.gainprm[0] = 60.0
    act_x.biasprm[1] = -60.0
    act_x.ctrlrange = [-0.26, 0.26]

    act_z = spec.add_actuator(
        name="act_chart_pin_z",
        target="chart_pin_z",
        trntype=mujoco.mjtTrn.mjTRN_JOINT,
    )
    act_z.dyntype = mujoco.mjtDyn.mjDYN_NONE
    act_z.gaintype = mujoco.mjtGain.mjGAIN_FIXED
    act_z.biastype = mujoco.mjtBias.mjBIAS_AFFINE
    act_z.gainprm[0] = 60.0
    act_z.biasprm[1] = -60.0
    act_z.ctrlrange = [-0.26, 0.26]

    model = spec.compile()
    data = mujoco.MjData(model)
    reset_robot_pose(model, data, layout.get("robot_kind", "panda"), mujoco)
    mujoco.mj_forward(model, data)
    return model, data


def reset_robot_pose(model, data, robot_kind, mujoco):
    """Initialize robot joints AND motor targets so nothing jumps or drifts at t=0 (problems.md)."""
    if robot_kind == "panda":
        home_q = [0.0, -0.45, 0.0, -2.15, 0.0, 1.72, 0.785398, 0.04, 0.04]
        jnames = [f"robot_joint{i}" for i in range(1, 8)] + ["robot_finger_joint1", "robot_finger_joint2"]
        for jn, val in zip(jnames, home_q):
            adr = model.joint(jn).qposadr[0]
            data.qpos[adr] = val
        for i in range(7):
            data.ctrl[model.actuator(f"robot_actuator{i + 1}").id] = home_q[i]
        data.ctrl[model.actuator("robot_actuator8").id] = 0.040
    elif robot_kind == "stretch3":
        init_joints = {
            "robot_base_x": 0.02,
            "robot_base_y": 0.0,
            "robot_base_yaw": 0.0,
            "robot_joint_lift": 0.88,
            "robot_joint_arm_l0": 0.04,
            "robot_joint_arm_l1": 0.04,
            "robot_joint_arm_l2": 0.04,
            "robot_joint_arm_l3": 0.04,
            "robot_joint_wrist_yaw": 0.0,
            "robot_joint_wrist_pitch": -1.57,
            "robot_joint_wrist_roll": 0.0,
            "robot_joint_gripper_slide": 0.015,
            "robot_joint_head_pan": -1.57,
            "robot_joint_head_tilt": -0.62,
        }
        for jn, val in init_joints.items():
            adr = model.joint(jn).qposadr[0]
            data.qpos[adr] = val
        init_ctrl = {
            "robot_base_x_act": 0.02,
            "robot_base_y_act": 0.0,
            "robot_base_yaw_act": 0.0,
            "robot_left_wheel_vel": 0.0,
            "robot_right_wheel_vel": 0.0,
            "robot_lift": 0.88,
            "robot_arm": 0.16,
            "robot_wrist_yaw": 0.0,
            "robot_wrist_pitch": -1.57,
            "robot_wrist_roll": 0.0,
            "robot_gripper": 0.015,
            "robot_head_pan": -1.57,
            "robot_head_tilt": -0.62,
        }
        for an, val in init_ctrl.items():
            data.ctrl[model.actuator(an).id] = val
    elif robot_kind == "xarm7":
        home_q = [0.0, -0.35, 0.0, 1.05, 0.0, 1.40, 0.0]
        for i, val in enumerate(home_q):
            adr = model.joint(f"robot_joint{i + 1}").qposadr[0]
            data.qpos[adr] = val
            data.ctrl[model.actuator(f"robot_act{i + 1}").id] = val
        for jn in (
            "robot_left_driver_joint",
            "robot_left_finger_joint",
            "robot_left_inner_knuckle_joint",
            "robot_right_driver_joint",
            "robot_right_finger_joint",
            "robot_right_inner_knuckle_joint",
        ):
            data.qpos[model.joint(jn).qposadr[0]] = 0.0
        data.ctrl[model.actuator("robot_gripper").id] = 0.0
