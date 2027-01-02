"""Build render/assets/panda_visual.xml and render/scene.xml from the committed manifest and downloads.

    python tools/make_render_scene.py

Requires downloads/generated (tools/make_textures.py, tools/make_meshes.py) and
downloads/menagerie (tools/get_assets.py). The resulting render scene is only for pictures, previews
and the wrist camera; the physics scene env/scene.xml stays authoritative for trials.
"""

import argparse
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def look_at(pos, target, up=(0.0, 0.0, 1.0)):
    """MuJoCo xyaxes for a fixed camera at `pos` looking at `target` (camera looks along -z)."""
    px, py, pz = pos
    tx, ty, tz = target
    fx, fy, fz = tx - px, ty - py, tz - pz
    fn = math.sqrt(fx * fx + fy * fy + fz * fz)
    fx, fy, fz = fx / fn, fy / fn, fz / fn
    ux, uy, uz = up
    rx, ry, rz = fy * uz - fz * uy, fz * ux - fx * uz, fx * uy - fy * ux
    rn = math.sqrt(rx * rx + ry * ry + rz * rz)
    rx, ry, rz = rx / rn, ry / rn, rz / rn
    ux2, uy2, uz2 = ry * fz - rz * fy, rz * fx - rx * fz, rx * fy - ry * fx
    # camera z axis points backward = -forward; MuJoCo xyaxes lists x and y axes
    return f"{rx:.6f} {ry:.6f} {rz:.6f} {ux2:.6f} {uy2:.6f} {uz2:.6f}"


def quat_from_axes(x_axis, y_axis, z_axis):
    """Quaternion (w x y z) from the images of the local x, y, z axes."""
    m = [[x_axis[0], y_axis[0], z_axis[0]],
         [x_axis[1], y_axis[1], z_axis[1]],
         [x_axis[2], y_axis[2], z_axis[2]]]
    trace = m[0][0] + m[1][1] + m[2][2]
    if trace > 0:
        s = math.sqrt(trace + 1.0) * 2
        w = 0.25 * s
        x = (m[2][1] - m[1][2]) / s
        y = (m[0][2] - m[2][0]) / s
        z = (m[1][0] - m[0][1]) / s
    elif m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        s = math.sqrt(1.0 + m[0][0] - m[1][1] - m[2][2]) * 2
        w = (m[2][1] - m[1][2]) / s
        x = 0.25 * s
        y = (m[0][1] + m[1][0]) / s
        z = (m[0][2] + m[2][0]) / s
    elif m[1][1] > m[2][2]:
        s = math.sqrt(1.0 + m[1][1] - m[0][0] - m[2][2]) * 2
        w = (m[0][2] - m[2][0]) / s
        x = (m[0][1] + m[1][0]) / s
        y = 0.25 * s
        z = (m[1][2] + m[2][1]) / s
    else:
        s = math.sqrt(1.0 + m[2][2] - m[0][0] - m[1][1]) * 2
        w = (m[1][0] - m[0][1]) / s
        x = (m[0][2] + m[2][0]) / s
        y = (m[1][2] + m[2][1]) / s
        z = 0.25 * s
    return f"{w:.6f} {x:.6f} {y:.6f} {z:.6f}"


def label_axes(facing):
    """Local axes for a label plane facing one of the room walls or the front."""
    up = (0.0, 0.0, 1.0)
    if facing == "back":      # faces -y
        z = (0.0, -1.0, 0.0)
    elif facing == "front":   # faces +y
        z = (0.0, 1.0, 0.0)
    elif facing == "right":   # on the +x wall, faces -x
        z = (-1.0, 0.0, 0.0)
    elif facing == "left":    # on the -x wall, faces +x
        z = (1.0, 0.0, 0.0)
    else:
        raise ValueError(facing)
    x = (up[1] * z[2] - up[2] * z[1], up[2] * z[0] - up[0] * z[2], up[0] * z[1] - up[1] * z[0])
    y = (z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0])
    return x, y, z


def build_panda_visual(source_xml, target_xml):
    tree = ET.parse(source_xml)
    root = tree.getroot()
    assets = root.find("asset")
    meshes = {}
    for mesh in assets.findall("mesh"):
        key = mesh.get("name") or Path(mesh.get("file")).stem
        meshes[key] = mesh.get("file")
    used = []
    for body in root.findall(".//body"):
        for geom in body.findall("geom"):
            if geom.get("class") == "visual" and geom.get("mesh"):
                used.append(geom.get("mesh"))
    used = sorted(set(used))
    out = ['<mujoco model="panda_visual">', "  <asset>"]
    for material in assets.findall("material"):
        attrs = {k: v for k, v in material.attrib.items() if k != "class"}
        name = "pm_" + attrs.pop("name")
        attr_text = " ".join(f'{k}="{v}"' for k, v in attrs.items())
        out.append(f'    <material name="{name}" {attr_text}/>')
    used_files = {}
    for name in used:
        file_name = meshes[name]
        new_name = "pv_" + Path(file_name).stem
        used_files[name] = new_name
        out.append(f'    <mesh name="{new_name}" file="../downloads/menagerie/franka_emika_panda/assets/{file_name}"/>')
    out.append("  </asset>")
    out.append("  <worldbody>")

    def emit_body(body, indent):
        pad = "  " * indent
        attrs = " ".join(f'{k}="{v}"' for k, v in body.attrib.items())
        if body.get("name") == "link0":
            attrs = 'name="link0" pos="0 0 0.40"'
        out.append(f"{pad}<body {attrs}>")
        for child in body:
            if child.tag == "inertial":
                attr = " ".join(f'{k}="{v}"' for k, v in child.attrib.items())
                out.append(f"{pad}  <inertial {attr}/>")
            elif child.tag == "joint":
                attrs = {k: v for k, v in child.attrib.items() if k != "class"}
                if child.get("class") == "finger":
                    attrs.setdefault("type", "slide")
                    attrs.setdefault("axis", "0 1 0")
                    attrs.setdefault("range", "0 0.04")
                else:
                    attrs.setdefault("type", "hinge")
                    attrs.setdefault("axis", "0 0 1")
                    attrs.setdefault("range", "-2.8973 2.8973")
                attr = " ".join(f'{k}="{v}"' for k, v in attrs.items())
                out.append(f"{pad}  <joint {attr}/>")
            elif child.tag == "geom" and child.get("class") == "visual":
                mesh_name = used_files[child.get("mesh")]
                mat_name = "pm_" + child.get("material", "white")
                out.append(f'{pad}  <geom type="mesh" mesh="{mesh_name}" material="{mat_name}" contype="0" conaffinity="0" group="2"/>')
            elif child.tag == "body":
                emit_body(child, indent + 1)
        if body.get("name") == "hand":
            out.append(f'{pad}  <camera name="wrist" pos="0 0 0.075" quat="0 0 1 0" fovy="78"/>')
        out.append(f"{pad}</body>")

    for body in root.findall("worldbody/body"):
        emit_body(body, 2)
    out.append("  </worldbody>")
    out.append("</mujoco>\n")
    target_xml.write_text("\n".join(out), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.parse_args()
    tex = json.loads((ROOT / "downloads" / "generated" / "textures_manifest.json").read_text())
    meshes = json.loads((ROOT / "downloads" / "generated" / "meshes_manifest.json").read_text())
    panda_src = ROOT / "downloads" / "menagerie" / "franka_emika_panda" / "panda.xml"
    (ROOT / "render" / "assets").mkdir(parents=True, exist_ok=True)
    build_panda_visual(panda_src, ROOT / "render" / "assets" / "panda_visual.xml")

    lines = []
    add = lines.append
    add('<mujoco model="moon_sweepers_render">')
    add('  <compiler angle="radian" autolimits="true"/>')
    add('  <visual>')
    add('    <headlight diffuse="0.78 0.78 0.8" ambient="0.56 0.56 0.6" specular="0.12 0.12 0.12"/>')
    add('    <global offwidth="1920" offheight="1080"/>')
    add('    <quality shadowsize="2048" offsamples="2"/>')
    add('  </visual>')
    add('  <asset>')
    for item in tex["textures"]:
        name = item["name"]
        add(f'    <texture name="tx_{name}" type="2d" file="{Path(item["committed"]).relative_to("render").as_posix()}"/>')
        repeat = "3 3" if item["family"] in ("lunar_regolith", "brushed_steel", "grille_mesh", "weld_seam") else "1 1"
        add(f'    <material name="t_{name}" texture="tx_{name}" texrepeat="{repeat}" texuniform="true" '
            f'specular="0.25" shininess="0.2" reflectance="0.03"/>')
    for label in tex["labels"]:
        slug = label["name"]
        add(f'    <texture name="lb_{slug}" type="2d" file="{Path(label["file"]).relative_to("render").as_posix()}"/>')
        add(f'    <material name="lm_{slug}" texture="lb_{slug}" specular="0.1" shininess="0.1"/>')
    add('    <material name="mat_glass" rgba="0.55 0.72 0.82 0.22" specular="0.9" shininess="0.9" reflectance="0.4"/>')
    add('    <material name="mat_floor_dark" rgba="0.13 0.14 0.16 1" specular="0.2" shininess="0.2"/>')
    add('    <material name="mat_sky" rgba="0.015 0.018 0.03 1" specular="0"/>')
    add('    <material name="mat_moon_dust" rgba="0.56 0.54 0.5 1" specular="0.02" shininess="0.02"/>')
    add('    <material name="mat_brush_handle" rgba="0.24 0.38 0.55 1" specular="0.3" shininess="0.25"/>')
    add('    <material name="mat_bristle" rgba="0.84 0.76 0.58 1" specular="0.05" shininess="0.05"/>')
    add('    <material name="mat_latch" rgba="0.9 0.36 0.12 1" specular="0.5" shininess="0.5"/>')
    add('    <material name="mat_canister" rgba="0.33 0.37 0.42 1" specular="0.5" shininess="0.45"/>')
    add('    <material name="mat_steel_dark" rgba="0.2 0.22 0.25 1" specular="0.35" shininess="0.35"/>')
    for item in meshes["assets"]:
        add(f'    <mesh name="m_{item["name"]}" file="../{item["file"]}"/>')
    add('  </asset>')
    add('  <include file="assets/panda_visual.xml"/>')
    add('  <worldbody>')

    # ---- cameras (same view as the committed previews) ----
    cameras = [
        ("player", (1.06, -0.56, 1.47), (0.42, 0.04, 0.86), 52),
        ("whole_room", (-0.05, -1.72, 1.52), (0.22, 0.45, 0.95), 70),
        ("handles_closeup", (0.66, -0.46, 0.99), (0.52, -0.15, 0.82), 42),
        ("robot_at_work", (0.92, -0.50, 1.06), (0.57, -0.04, 0.82), 48),
        ("lunar_window", (0.02, 0.58, 1.20), (0.02, 3.2, 0.86), 58),
        ("canister_latch", (0.80, 0.02, 1.04), (0.56, 0.28, 0.80), 42),
    ]
    for name, pos, target, fovy in cameras:
        add(f'    <camera name="{name}" mode="fixed" pos="{pos[0]} {pos[1]} {pos[2]}" '
            f'xyaxes="{look_at(pos, target)}" fovy="{fovy}"/>')

    # ---- lights (12 visible luminaires) ----
    lights = [
        ("sun_lunar", "directional", (0.4, 2.5, 2.6), (-0.25, -1.0, -0.55), "1.45 1.36 1.22", "0.6 0.55 0.48"),
        ("key_overhead", "point", (0.48, -0.15, 1.58), (0, 0, -1), "1.35 1.28 1.15", "0.4 0.35 0.3"),
        ("fill_console", "point", (1.00, 0.62, 1.25), (-0.3, -0.2, -1), "0.85 1.05 1.3", "0.3 0.35 0.4"),
        ("rim_window", "directional", (0.1, 1.6, 1.8), (0.2, -1.0, -0.7), "0.85 1.0 1.2", "0.25 0.28 0.32"),
        ("work_lamp_a", "spot", (0.18, 0.80, 1.50), (0.52, -0.12, 0.78), "1.45 1.24 0.9", "0.35 0.26 0.15"),
        ("work_lamp_b", "spot", (0.92, 0.68, 1.46), (0.60, 0.10, 0.78), "1.4 1.26 1.0", "0.35 0.28 0.19"),
        ("work_lamp_c", "spot", (0.50, -0.70, 1.36), (0.52, -0.15, 0.80), "1.35 1.28 1.1", "0.33 0.3 0.22"),
        ("tank_accent", "point", (-0.55, 0.35, 1.2), (0, -1, -0.2), "0.75 0.95 1.25", "0.22 0.26 0.34"),
        ("airlock_accent", "point", (0.25, 0.68, 1.25), (0, -1, -0.2), "1.2 1.05 0.78", "0.26 0.22 0.16"),
        ("console_glow", "point", (1.02, 0.54, 0.98), (-0.46, -0.26, -0.18), "0.85 1.35 1.65", "0.2 0.3 0.38"),
        ("underbench", "point", (0.68, 0.18, 0.64), (0.0, 0.6, 0.3), "0.9 0.96 1.05", "0.16 0.18 0.2"),
        ("lunar_bounce", "directional", (0.2, 2.2, 0.7), (0.0, -1.0, 0.15), "0.6 0.66 0.78", "0.18 0.2 0.26"),
        ("latch_worklight", "point", (0.72, 0.44, 1.06), (-0.3, -0.3, -0.6), "1.15 1.0 0.8", "0.25 0.22 0.18"),
    ]
    ambient_by_light = {"sun_lunar": "0.16 0.16 0.17", "key_overhead": "0.12 0.12 0.13",
                        "fill_console": "0.08 0.09 0.1", "rim_window": "0.08 0.09 0.1"}
    for name, kind, pos, direction, diffuse, specular in lights:
        extra = ""
        if kind == "spot":
            extra = ' cutoff="42" exponent="4" attenuation="0.35 0.02 0.0"'
        elif kind == "point":
            extra = ' attenuation="0.45 0.04 0.0"'
            if name == "latch_worklight":
                extra = ' attenuation="0.28 0.02 0.0"'
        ambient = ambient_by_light.get(name, "")
        if ambient:
            extra += f' ambient="{ambient}"'
        add(f'    <light name="{name}" type="{kind}" pos="{pos[0]} {pos[1]} {pos[2]}" '
            f'dir="{direction[0]} {direction[1]} {direction[2]}" diffuse="{diffuse}" specular="{specular}"{extra}/>')

    # ---- room shell: floor, walls, ceiling, lunar window and exterior ----
    add('    <geom name="room_floor" type="plane" size="3.2 3.2 0.05" pos="0 0 0" material="mat_floor_dark" contype="0" conaffinity="0" group="1"/>')
    add('    <geom name="room_ceiling" type="box" size="1.75 1.75 0.04" pos="0.05 0.25 1.78" material="t_anodized_plate_01" contype="0" conaffinity="0" group="1"/>')
    add('    <geom name="room_wall_back_low" type="box" size="1.75 0.05 0.34" pos="0.05 1.16 0.34" material="t_anodized_plate_02" contype="0" conaffinity="0" group="1"/>')
    add('    <geom name="room_wall_back_side_l" type="box" size="0.28 0.05 0.65" pos="-1.42 1.16 1.32" material="t_anodized_plate_03" contype="0" conaffinity="0" group="1"/>')
    add('    <geom name="room_wall_back_side_r" type="box" size="0.48 0.05 0.65" pos="1.25 1.16 1.32" material="t_anodized_plate_03" contype="0" conaffinity="0" group="1"/>')
    add('    <geom name="room_wall_left" type="box" size="0.05 1.75 0.9" pos="-1.68 0.25 0.9" material="t_anodized_plate_00" contype="0" conaffinity="0" group="1"/>')
    add('    <geom name="room_wall_right" type="box" size="0.05 1.75 0.9" pos="1.78 0.25 0.9" material="t_anodized_plate_00" contype="0" conaffinity="0" group="1"/>')
    add('    <geom name="lunar_sky" type="box" size="8.0 8.0 0.05" pos="0.0 5.5 -0.3" material="mat_sky" contype="0" conaffinity="0" group="1"/>')
    add('    <geom name="lunar_far_plane" type="box" size="7.0 0.05 2.8" pos="0.0 9.5 2.2" material="mat_sky" contype="0" conaffinity="0" group="1"/>')

    # ---- bench, chutes, canister, dock and latch geometry matching env/scene.xml ----
    add('    <geom name="pedestal_render" type="box" size="0.10 0.10 0.20" pos="0 0 0.20" material="t_anodized_plate_02" contype="0" conaffinity="0" group="1"/>')
    add('    <geom name="pedestal_plate_render" type="box" size="0.14 0.14 0.012" pos="0 0 0.012" material="mat_steel_dark" contype="0" conaffinity="0" group="1"/>')
    add('    <geom name="table_top_render" type="box" size="0.12 0.24 0.008" pos="0.54 0 0.732" material="t_brushed_steel_00" contype="0" conaffinity="0" group="1"/>')
    for i, (y, half_y) in enumerate(((-0.216, 0.024), (-0.120, 0.008), (-0.040, 0.008), (0.040, 0.008), (0.120, 0.008), (0.216, 0.024))):
        add(f'    <geom name="gate_rail_render_{i}" type="box" size="0.023 {half_y} 0.008" pos="0.6825 {y} 0.732" material="t_brushed_steel_01" contype="0" conaffinity="0" group="1"/>')
        add(f'    <geom name="rail_cover_{i}" type="box" size="0.023 0.003 0.001" pos="0.6825 {y} 0.7405" material="t_hazard_stripe_00" contype="0" conaffinity="0" group="1"/>')
    add('    <geom name="canister_floor_render" type="box" size="0.0565 0.24 0.010" pos="0.6935 0 0.590" material="mat_canister" contype="0" conaffinity="0" group="1"/>')
    add('    <geom name="canister_front_render" type="box" size="0.003 0.24 0.025" pos="0.642 0 0.625" material="mat_canister" contype="0" conaffinity="0" group="1"/>')
    add('    <geom name="chute_back_render" type="box" size="0.004 0.24 0.090" pos="0.744 0 0.660" material="mat_canister" contype="0" conaffinity="0" group="1"/>')
    add('    <geom name="dock_shelf_render" type="box" size="0.06 0.04 0.008" pos="0.50 -0.28 0.732" material="mat_steel_dark" contype="0" conaffinity="0" group="1"/>')
    for name, size, pos in [
        ("dock_xp", (0.002, 0.030, 0.021), (0.521, -0.28, 0.761)),
        ("dock_xm", (0.002, 0.030, 0.021), (0.479, -0.28, 0.761)),
        ("dock_yp", (0.019, 0.002, 0.021), (0.50, -0.252, 0.761)),
        ("dock_ym", (0.019, 0.002, 0.021), (0.50, -0.308, 0.761)),
    ]:
        add(f'    <geom name="{name}_render" type="box" size="{size[0]} {size[1]} {size[2]}" pos="{pos[0]} {pos[1]} {pos[2]}" material="mat_steel_dark" contype="0" conaffinity="0" group="1"/>')
    add('    <geom name="latch_console_render" type="box" size="0.030 0.020 0.045" pos="0.56 0.305 0.755" material="t_anodized_plate_02" contype="0" conaffinity="0" group="1"/>')
    add('    <geom name="latch_guide_render" type="box" size="0.040 0.004 0.018" pos="0.5475 0.294 0.80" material="mat_steel_dark" contype="0" conaffinity="0" group="1"/>')

    # ---- dynamic bodies: same names, joints and geometry as env/scene.xml ----
    add('    <body name="latch" pos="0.54 0.28 0.80">')
    add('      <joint name="latch_joint" type="slide" axis="1 0 0" range="0 0.015"/>')
    add('      <geom name="latch_geom" type="box" size="0.012 0.010 0.012" material="mat_latch" contype="0" conaffinity="0" group="1"/>')
    add('    </body>')
    for i, lane_y in enumerate((-0.16, -0.08, 0.0, 0.08, 0.16)):
        add(f'    <body name="dust_{i}" pos="0.55 {lane_y} 0.755">')
        add(f'      <freejoint name="dust_joint_{i}"/>')
        add(f'      <geom name="dust_geom_{i}" type="cylinder" size="0.018 0.015" material="mat_moon_dust" contype="0" conaffinity="0" group="1"/>')
        add('    </body>')
    add('    <body name="brush" pos="0.50 -0.28 0.86">')
    add('      <freejoint name="brush_joint"/>')
    add('      <geom name="brush_handle" type="box" size="0.012 0.007 0.055" pos="0 0 -0.045" material="mat_brush_handle" contype="0" conaffinity="0" group="1"/>')
    add('      <geom name="brush_head" type="box" size="0.012 0.020 0.010" pos="0 0 -0.110" material="mat_bristle" contype="0" conaffinity="0" group="1"/>')
    add('    </body>')

    # ---- original equipment meshes ----
    hidden_props = {"lunar_boulder_a", "lunar_boulder_b", "wall_panel_d"}
    for item in meshes["assets"]:
        if item["name"] in hidden_props:
            continue
        pos = " ".join(str(v) for v in item["pos"])
        euler = " ".join(str(v) for v in item["euler"])
        add(f'    <geom name="prop_{item["name"]}" type="mesh" mesh="m_{item["name"]}" '
            f'pos="{pos}" euler="{euler}" material="t_{item["material"]}" '
            f'contype="0" conaffinity="0" group="1"/>')

    # ---- readable labels and signs (36) ----
    labels = tex["labels"]
    label_places = [
        (0, (-1.20, 1.04, 1.66), "back", 0.14, 0.048),
        (1, (0.60, -0.242, 0.56), "back", 0.12, 0.042),
        (2, (-0.50, 1.105, 0.55), "back", 0.11, 0.038),
        (3, (-0.25, 1.105, 0.55), "back", 0.11, 0.038),
        (4, (0.00, 1.105, 0.55), "back", 0.11, 0.038),
        (5, (0.25, 1.105, 0.55), "back", 0.11, 0.038),
        (6, (0.50, 1.105, 0.55), "back", 0.11, 0.038),
        (7, (1.70, -0.62, 1.42), "right", 0.18, 0.058),
        (8, (0.95, 1.105, 1.15), "back", 0.20, 0.062),
        (9, (0.50, -0.323, 0.775), "back", 0.075, 0.026),
        (10, (0.56, 0.283, 0.725), "back", 0.07, 0.025),
        (11, (0.50, -0.242, 0.52), "back", 0.16, 0.05),
        (12, (-1.61, 0.55, 1.45), "left", 0.14, 0.05),
        (13, (-1.61, 0.25, 1.25), "left", 0.10, 0.04),
        (14, (-1.61, -0.10, 1.25), "left", 0.10, 0.04),
        (15, (1.455, -0.10, 0.82), "right", 0.10, 0.038),
        (16, (0.02, 1.108, 1.585), "back", 0.16, 0.045),
        (17, (-0.55, 1.105, 0.40), "back", 0.11, 0.038),
        (18, (-0.27, 1.105, 0.40), "back", 0.11, 0.038),
        (19, (0.01, 1.105, 0.40), "back", 0.11, 0.038),
        (20, (0.29, 1.105, 0.40), "back", 0.11, 0.038),
        (21, (0.57, 1.105, 0.40), "back", 0.11, 0.038),
        (22, (-0.55, 0.312, 0.75), "back", 0.12, 0.044),
        (23, (-0.55, -0.238, 0.75), "back", 0.12, 0.044),
        (24, (1.70, -0.28, 0.76), "right", 0.14, 0.048),
        (25, (1.455, 0.40, 0.55), "right", 0.12, 0.04),
        (26, (0.95, 1.105, 1.58), "back", 0.10, 0.034),
        (27, (1.24, 1.105, 1.58), "back", 0.10, 0.034),
        (28, (1.70, 0.55, 1.15), "right", 0.16, 0.052),
        (29, (0.95, 1.105, 1.32), "back", 0.12, 0.042),
        (30, (1.70, -0.15, 1.30), "right", 0.16, 0.05),
        (31, (0.647, 0.0, 0.625), "left", 0.09, 0.032),
        (32, (0.957, 0.0, 0.35), "left", 0.10, 0.035),
        (33, (0.40, -0.686, 0.34), "front", 0.11, 0.038),
        (34, (-0.78, 1.105, 1.02), "back", 0.11, 0.04),
        (35, (1.70, 0.85, 1.45), "right", 0.12, 0.04),
    ]
    for idx, pos, facing, hx, hz in label_places:
        label = labels[idx]
        xa, ya, za = label_axes(facing)
        add(f'    <geom name="label_{label["name"]}" type="plane" size="{hx} {hz} 0.002" '
            f'pos="{pos[0]} {pos[1]} {pos[2]}" quat="{quat_from_axes(xa, ya, za)}" '
            f'material="lm_{label["name"]}" contype="0" conaffinity="0" group="1"/>')

    add('  </worldbody>')
    add('</mujoco>\n')
    out = ROOT / "render" / "scene.xml"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {out} with {len(meshes['assets'])} meshes, {len(tex['textures'])} textures, {len(lights)} lights, {len(label_places)} labels")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
