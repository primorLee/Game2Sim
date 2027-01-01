"""Render observations and external views from the same recorded MuJoCo state."""

import argparse
import json
import sys
from math import pi, radians
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lodge import architecture
from objects import item
from visuals import (
    CACHE,
    DOWNLOADS,
    TASK,
    light,
    link,
    material,
    mesh,
    node,
    obj,
    scene,
    shader,
)
from workshop import hearth


def settings(samples):
    scene.render.engine = "CYCLES"
    devices = bpy.context.preferences.addons["cycles"].preferences
    try:
        devices.compute_device_type = "OPTIX"
    except TypeError:
        devices.compute_device_type = "NONE"
    devices.refresh_devices()
    for device in devices.devices:
        device.use = device.type == "OPTIX"
    if any(d.use for d in devices.devices):
        scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.transparent_max_bounces = 12
    scene.cycles.sample_clamp_indirect = 5
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.18
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = True
    scene.world = bpy.data.worlds.new("Winter sky")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.16, 0.249, 0.4, 1)
    bg.inputs["Strength"].default_value = 0.37


def robot(meta):
    mats = {}
    moving = []
    with np.load(CACHE / "robot.npz") as data:
        for p in meta["parts"]:
            name = p["material"]
            if name not in mats:
                col = tuple(max(0.005, k**1.67) for k in p["rgb"])
                metal = 1 if name == "Reflective_Metal" else 0.14
                mat = material(
                    name,
                    col,
                    0.29 if metal == 1 else 0.414,
                    metal,
                    1.3 if "Glow" in name else 0,
                )
                if p["texture"]:
                    tex = node(mat, "TexImage")
                    tex.image = bpy.data.images.load(
                        str(
                            DOWNLOADS
                            / "hello_robot_stretch_3"
                            / "assets"
                            / p["texture"]
                        )
                    )
                    link(mat, tex.outputs[0], shader(mat).inputs["Base Color"])
                mats[name] = mat
            key = str(p["id"])
            part = mesh(
                p["name"],
                data[key + "_v"].tolist(),
                data[key + "_f"].tolist(),
                mats[name],
            )
            if p["texture"]:
                uv = part.data.uv_layers.new()
                uv.data.foreach_set("uv", data[key + "_uv"].astype(np.float32).ravel())
            moving.append(part)
    return moving


def pose(row):
    transform = Matrix(row[3:].reshape((3, 3))).to_4x4()
    transform.translation = Vector(row[:3])
    return transform


def setup_camera(name, camera, head, meta):
    camera.data.dof.use_dof = False
    camera.data.clip_start = 0.01
    camera.data.sensor_fit = "HORIZONTAL"
    camera.data.sensor_width = 36
    if name == "04-head":
        # D435i in the Menagerie model is mounted on its side. The optical axis
        # and projection centre stay fixed. Rotate sensor axes to return upright RGB.
        camera.matrix_world = pose(head) @ Matrix.Rotation(-pi / 2, 4, "Z")
        camera.data.angle = radians(meta["fovy"])
        return
    views = {
        "01-overview": ((1.795, 2.42, 1.845), (0.089, -0.428, 0.697), 33.5, 5.6),
        "02-detail": ((0.919, 0.017, 1.48), (0.61, -0.55, 0.739), 39, 8.3),
        "03-grasp": ((0.862, 0.148, 1.108), (0.274, -0.533, 0.922), 61, 4.8),
        "05-output": ((-1.019, -0.079, 1.097), (-0.55, -0.545, 0.772), 56, 9.5),
        "06-craft": ((-0.69, 0.055, 1.174), (-0.078, -0.528, 0.777), 50, 7.3),
        "07-box": ((-0.527, -0.103, 1.057), (-0.047, -0.546, 0.782), 69, 8.8),
        "08-iron": ((-0.503, -0.126, 1.07), (-0.057, -0.536, 0.768), 72, 9.5),
    }
    loc, target, lens, aperture = views[name]
    camera.location = loc
    camera.rotation_euler = (
        (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    )
    camera.data.lens = lens
    if aperture:
        camera.data.dof.use_dof = True
        camera.data.dof.focus_distance = (Vector(target) - Vector(loc)).length
        camera.data.dof.aperture_fstop = aperture


def build(meta):
    hearth(meta["boxes"])
    light("Key", (1, 1.5, 2.7), 81, (1, 0.784, 0.56), 2.1, (0, -0.5, 0.64))
    light("Rim", (-1.6, -1.76, 2.25), 170, (0.51, 0.706, 1), 1.5, (0, -0.43, 0.8))
    light("Bounce", (-2.1, 0.8, 1.25), 37, (0.82, 0.9, 1), 1.2, (0, -0.4, 0.6))
    light(
        "Skylight",
        (0.84, -0.932, 1.81),
        19,
        (0.62, 0.845, 1),
        0.67,
        (0.185, -0.32, 0.87),
    )
    light(
        "Window",
        (-0.719, -0.976, 1.55),
        13.2,
        (0.72, 0.84, 1),
        0.55,
        (-0.08, -0.07, 1.00),
    )
    light(
        "Bench softbox",
        (0.41, 0.04, 1.905),
        22,
        (1, 0.81, 0.631),
        0.64,
        (0.55, -0.56, 0.74),
    )
    light(
        "Soft silver",
        (1.07, -0.44, 1.543),
        10,
        (0.66, 0.85, 1),
        0.329,
        (0.55, -0.55, 0.71),
    )
    architecture()
    moving = robot(meta)
    moving.extend(item(name) for name in meta["items"])
    cam = obj("Camera", bpy.data.cameras.new("Lens"))
    scene.camera = cam
    return moving, None, cam


def update(moving, variants, frame, states):
    for part, transform in zip(moving, frame[:-1], strict=True):
        part.matrix_world = pose(transform)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--width", type=int, default=960)
    cli.add_argument("--samples", type=int, default=6)
    cli.add_argument("--only", nargs="+")
    cli.add_argument("--sensor-pose", type=Path)
    cli.add_argument("--out", default="draft")
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    settings(args.samples)
    meta = json.loads(
        (
            (args.sensor_pose.parent if args.sensor_pose else CACHE) / "scene.json"
        ).read_text()
    )
    frames = None if args.sensor_pose else np.load(CACHE / "world.npy")
    moving, _, cam = build(meta)
    scene.render.resolution_x = args.width
    scene.render.resolution_y = int(args.width * 9 / 16)
    shots = {
        "01-overview": "ore1_forge_carry",
        "02-detail": "look",
        "03-grasp": "Pb1_bench_lift",
        "04-head": "look",
        "05-output": None,
        "06-craft": "chest_output_ready",
        "07-box": "chest_output_ready",
        "08-iron": "anvil_output_ready",
    }
    folder = TASK / "preview" / args.out
    folder.mkdir(exist_ok=True)
    for key, phase in shots.items():
        if args.only and key not in args.only:
            continue
        if not args.sensor_pose and phase and phase not in meta["labels"]:
            continue
        frame = (
            np.load(args.sensor_pose)
            if args.sensor_pose
            else frames[meta["labels"][phase] if phase else -1]
        )
        update(moving, None, frame, None)
        setup_camera(key, cam, frame[-1], meta)
        if key == "03-grasp":
            target = frame[len(meta["parts"]) + meta["items"].index("Pb1")][:3]
            cam.location = Vector(target) + Vector((0.451, 0.518, 0.196))
            cam.rotation_euler = (
                (Vector(target) - Vector(cam.location))
                .to_track_quat("-Z", "Y")
                .to_euler()
            )
            cam.data.dof.focus_distance = (Vector(target) - Vector(cam.location)).length
        scene.render.filepath = str(folder / (key + ".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
