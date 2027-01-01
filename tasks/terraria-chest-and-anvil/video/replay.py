"""Render selected simulation samples in Cycles, including the robot camera."""

import argparse
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "env"))
import render
from render import scene, setup_camera


def external(cam, loc, aim, lens=40, aperture=0):
    cam.data.clip_start = 0.01
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.sensor_width = 36
    cam.location = loc
    cam.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.dof.use_dof = bool(aperture)
    if aperture:
        cam.data.dof.focus_distance = (Vector(aim) - Vector(loc)).length
        cam.data.dof.aperture_fstop = aperture


def render_frame(dest, width, samples):
    scene.render.resolution_x = width
    scene.render.resolution_y = width * 9 // 16
    scene.cycles.samples = samples
    stage = dest.with_name("writing-" + dest.name)
    scene.render.filepath = str(stage)
    bpy.ops.render.render(write_still=True)
    stage.replace(dest)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cache", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--queue", type=Path, required=True)
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--inset", type=int, default=416)
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--view", choices=("pair", "main", "head"), default="pair")
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--stop", type=int)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    render.settings(args.samples)
    if scene.cycles.device == "GPU":
        scene.cycles.denoiser = "OPTIX"
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.sample_clamp_indirect = 4.0
    scene.render.image_settings.compression = 10
    scene.cycles.use_animated_seed = False
    args.out.mkdir(exist_ok=True, parents=True)
    meta = json.loads((args.cache / "scene.json").read_text())
    frames = np.load(args.cache / "world.npy", mmap_mode="r")
    queue = json.loads(args.queue.read_text())
    render.CACHE = args.cache
    moving, variants, cam = render.build(meta)
    flames = [o for o in scene.objects if o.name.split(".")[0] == "Flame"]
    sparks = [
        (o, o.location.copy()) for o in scene.objects if o.name.split(".")[0] == "Spark"
    ]
    lights = [
        (o, o.data.energy)
        for o in scene.objects
        if o.name.split(".")[0] in ("Bed of coals", "Hot coals", "Fire spill")
    ]
    for n, job in enumerate(queue):
        if n < args.start or (args.stop is not None and n >= args.stop):
            continue
        i = job["index"]
        start = time.monotonic()
        source = frames[i]
        main_path = args.out / f"m{n:05}.png"
        head_path = args.out / f"h{n:05}.png"
        m = args.view != "head" and not main_path.exists()
        h = args.view != "main" and not head_path.exists()
        if not (m or h):
            continue
        render.update(
            moving, variants, source, meta["states"][i] if "states" in meta else None
        )
        t = (i + 1) / 20
        for j, o in enumerate(flames):
            o.scale.z = (
                0.90
                + 0.156 * math.sin(7.3 * t + j * 2.37)
                + 0.13 * math.sin(13.1 * t + j * 0.87)
            )
            o.rotation_euler[2] = 0.25 * math.sin(4.1 * t + j * 3.34)
        for j, (o, loc) in enumerate(sparks):
            u = (0.69 * t + 0.3481 * j) % 1
            o.location.z = loc.z + 0.12 * (u - 0.50)
            o.location.x = loc.x + 0.012 * math.sin(j + 7 * u)
            o.scale.z = math.sin(math.pi * u) ** 2
        for j, (o, power) in enumerate(lights):
            o.data.energy = power * (
                1 + 0.048 * math.sin(j * 1.8 + 6.8 * t) + 0.024 * math.sin(14 * t + j)
            )
        if m:
            external(cam, *job["cam"])
            render_frame(main_path, args.width, args.samples)
        if h:
            setup_camera("04-head", cam, source[-1], meta)
            render_frame(head_path, args.inset, max(5, args.samples // 2))
        print("Sample", n, i, round(time.monotonic() - start, 3), flush=True)


if __name__ == "__main__":
    main()
