"""Export the simulated robot, optics and scene poses for the RGB renderer."""

import gzip
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import mujoco as mj
import numpy as np
from PIL import Image

from .hearth import OUT, TASK, scene
from .layout import MEATS

CACHE = OUT / "cache"


def mesh_geometry(m, mesh_id):
    def segment(array, start, count):
        return array[start[mesh_id] : start[mesh_id] + count[mesh_id]]

    verts = segment(m.mesh_vert, m.mesh_vertadr, m.mesh_vertnum)
    faces = segment(m.mesh_face, m.mesh_faceadr, m.mesh_facenum)
    uv = None
    if m.mesh_texcoordadr[mesh_id] >= 0:
        coords = segment(m.mesh_texcoord, m.mesh_texcoordadr, m.mesh_texcoordnum)
        indices = segment(m.mesh_facetexcoord, m.mesh_faceadr, m.mesh_facenum)
        uv = coords[indices].reshape(-1, 2).copy()
        uv[:, 1] = 1 - uv[:, 1]
    return verts, faces, uv


def transforms_for(model, data, meta):
    mj.mj_forward(model, data)
    poses = [
        np.r_[data.geom_xpos[p["id"]], data.geom_xmat[p["id"]]] for p in meta["parts"]
    ]
    for name in meta["meat"]:
        poses.append(np.r_[data.body(name).xpos, data.body(name).xmat])
    cam = data.cam(meta["head"])
    poses.append(np.r_[cam.xpos, cam.xmat])
    return np.asarray(poses)


def observe(model, data, states, width=1280, samples=12):
    """Return an upright RGB observation from the current D435i. Slow offline path."""
    meta = json.loads((CACHE / "scene.json").read_text())
    meta["boxes"] = static_boxes(model)
    with tempfile.TemporaryDirectory(prefix="hearth-capture-") as folder:
        frame = Path(folder) / "observation.npy"
        (Path(folder) / "scene.json").write_text(json.dumps(meta))
        np.save(frame, transforms_for(model, data, meta))
        blender = TASK / "downloads" / "blender" / "blender"
        script = TASK / "env" / "render.py"
        subprocess.run(
            [
                str(blender),
                "-b",
                "--python-exit-code",
                "1",
                "-P",
                str(script),
                "--",
                "--width",
                str(width),
                "--samples",
                str(samples),
                "--sensor-pose",
                str(frame),
                "--states",
                *states,
                "--out",
                folder,
                "--only",
                "04-head",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        with Image.open(Path(folder) / "04-head.png") as source:
            return np.array(source.convert("RGB"))


def static_boxes(m):
    boxes = []
    for i in range(m.ngeom):
        if m.geom_bodyid[i] == 0 and m.geom(i).name:
            boxes.append(
                (m.geom(i).name, m.geom_pos[i].tolist(), (2 * m.geom_size[i]).tolist())
            )
    return boxes


def export(path):
    CACHE.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "rt") as f:
        trial = json.load(f)
    m = scene(trial["seed"])
    d = mj.MjData(m)
    frames = trial["frames"]
    mesh = {}
    parts = []
    for i in range(m.ngeom):
        if m.geom_group[i] != 2 or m.geom_type[i] != mj.mjtGeom.mjGEOM_MESH:
            continue
        ident = str(i)
        verts, faces, uv = mesh_geometry(m, m.geom_dataid[i])
        mesh[ident + "_v"] = verts
        mesh[ident + "_f"] = faces
        material = m.geom_matid[i]
        texture = ""
        if material >= 0 and uv is not None:
            tid = m.mat_texid[material, mj.mjtTextureRole.mjTEXROLE_RGB]
            if tid >= 0:
                mesh[ident + "_uv"] = uv
                texture = m.tex(tid).name + ".png"
        parts.append(
            {
                "id": i,
                "name": m.body(m.geom_bodyid[i]).name,
                "material": m.mat(material).name if material >= 0 else "",
                "rgb": m.mat_rgba[material, :3].tolist()
                if material >= 0
                else m.geom_rgba[i, :3].tolist(),
                "texture": texture,
            }
        )
    np.savez(CACHE / "robot.npz", **mesh)
    camera_name = "d435i_camera_rgb"
    meta = {
        "parts": parts,
        "head": camera_name,
        "fovy": float(m.cam(camera_name).fovy[0]),
        "labels": trial["labels"],
        "states": [f["states"] for f in frames],
        "meat": [row[0] for row in MEATS],
    }
    meta["boxes"] = static_boxes(m)
    (CACHE / "scene.json").write_text(json.dumps(meta))
    transforms = []
    for frame in frames:
        d.qpos[:] = frame["qpos"]
        transforms.append(transforms_for(m, d, meta))
    np.save(CACHE / "world.npy", np.array(transforms))


if __name__ == "__main__":
    export(sys.argv[1])
