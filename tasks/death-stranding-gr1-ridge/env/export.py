"""Export simulator geometry, body poses and calibrated cameras to Isaac Sim."""

import itertools
import os
import shutil
import tempfile
import time
from pathlib import Path

import mujoco as mj
import numpy as np


class Batch:
    """Index the shape once. Moving vertices reference a MuJoCo geom transform."""

    def __init__(self):
        self.parts = []
        self.faces = []
        self.count = 0

    def add(self, points, faces, color, material=0, geom=-1):
        data = np.empty((len(points), 8), np.float32)
        data[:, :3] = points
        data[:, 3] = geom
        data[:, 4:7] = color
        data[:, 7] = material
        self.parts.append(data)
        self.faces.append(np.asarray(faces, dtype=np.int32).ravel() + self.count)
        self.count += len(points)

    def instances(self, points, faces, color, material):
        n, v, _ = points.shape
        faces = np.asarray(faces).ravel() + np.arange(n)[:, None] * v
        colors = np.broadcast_to(color, points.shape).reshape(-1, 3)
        self.add(points.reshape(-1, 3), faces, colors, material)


def cylinder(r, h):
    a = np.arange(16) * np.pi / 8
    points = np.column_stack([r * np.cos(a), r * np.sin(a), a * 0])
    vertices = np.vstack([points - [0, 0, h], points + [0, 0, h]])
    faces = []
    for i in range(16):
        j = (i + 1) % 16
        faces.extend(
            [[i, j, i + 16], [i + 16, j, j + 16], [0, j, i], [16, i + 16, j + 16]]
        )
    return vertices, faces


def cables(m):
    for i in range(m.ntendon):
        start = m.tendon_adr[i]
        sites = m.wrap_objid[start : start + m.tendon_num[i]]
        for a, b in itertools.pairwise(sites):
            yield i, a, b


def geometry(m, mid):
    from env.valley import valley

    batch = Batch()
    cube = np.array([[x, y, z] for z in [-1, 1] for y in [-1, 1] for x in [-1, 1]])
    quads = np.array(
        [
            [0, 1, 3, 2],
            [4, 5, 7, 6],
            [0, 1, 5, 4],
            [2, 3, 7, 6],
            [0, 2, 6, 4],
            [1, 3, 7, 5],
        ]
    )
    quads[[0, 3, 4]] = quads[[0, 3, 4], ::-1]
    triangles = quads[:, [0, 1, 2, 2, 3, 0]]
    for i in range(m.ngeom):
        name = m.geom(i).name
        if m.geom_group[i] == 3 or name == "ground":
            continue
        kind = m.geom_type[i]
        size = m.geom_size[i]
        code = 0
        if kind == mj.mjtGeom.mjGEOM_MESH:
            if name.startswith("basalt"):
                code = 2
            elif "@" in m.mesh(m.geom_dataid[i]).name:
                # Keep each link finish separate, even on multipart housings.
                code = 100 + int(m.geom_dataid[i])
            j = m.geom_dataid[i]
            addr = m.mesh_vertadr[j]
            points = m.mesh_vert[addr : addr + m.mesh_vertnum[j]]
            addr = m.mesh_faceadr[j]
            faces = m.mesh_face[addr : addr + m.mesh_facenum[j]]
        elif kind == mj.mjtGeom.mjGEOM_SPHERE:
            rings, segments = 12, 20
            p, a = np.mgrid[0 : np.pi : 13j, 0 : 2 * np.pi : 21j]
            points = size[0] * np.column_stack(
                [
                    (np.sin(p) * np.cos(a)).flatten(),
                    (np.sin(p) * np.sin(a)).flatten(),
                    np.cos(p).flatten(),
                ]
            )
            stride = segments + 1
            faces = [
                [i, i + stride, i + 1, i + 1, i + stride, i + stride + 1]
                for i in range(rings * stride)
                if i % stride < segments
            ]
        elif kind == mj.mjtGeom.mjGEOM_BOX:
            points, faces = cube * size, triangles
            if name.startswith(("road", "hill")):
                code = 5 if name.startswith("hill3_") else 1
            elif name.startswith(("shale", "stone")):
                code = 2
            elif name.startswith("stripe"):
                code = 9
        elif kind in (mj.mjtGeom.mjGEOM_CAPSULE, mj.mjtGeom.mjGEOM_CYLINDER):
            points, faces = cylinder(*size[:2])
        else:
            raise ValueError(f"unknown shape on {name}: {kind}")
        batch.add(points, faces, [1, 1, 1], code, i)
    # Visual cables between the moving latches and the rack.
    for slot, (i, _, _) in enumerate(cables(m)):
        batch.add(*cylinder(m.tendon_width[i], 1), [1, 1, 1], 0, m.ngeom + slot)
    valley(batch, mid)
    return batch


def basis(forward):
    z = -np.asarray(forward, dtype=float)
    z /= np.linalg.norm(z)
    x = np.cross([0, 0, 1], z)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z])


class Stage:
    def __init__(self, m, mid, width, height):
        self.model = m
        self.mid = mid
        self.links = list(cables(m))
        self.folder = None

    def save(self, path):
        m = self.model
        batch = geometry(m, self.mid)
        groups = {}
        offset = 0
        for part, indices in zip(batch.parts, batch.faces):
            indices = indices - offset
            offset += len(part)
            i = int(part[0, 3])
            key = int(part[0, 7])
            b = 0
            xyz = part[:, :3]
            color = part[:, 4:7]
            if i >= m.ngeom:
                slot = i - m.ngeom
                b = m.nbody + slot
                color[:] = m.tendon_rgba[self.links[slot][0], :3]
            elif i >= 0:
                if m.geom_rgba[i, 3] < 0.01:
                    continue
                b = m.geom_bodyid[i]
                rot = np.empty(9)
                mj.mju_quat2Mat(rot, m.geom_quat[i])
                xyz = xyz @ rot.reshape(3, 3).T + m.geom_pos[i]
                color[:] = m.geom_rgba[i, :3]
            group = groups.setdefault((b, key), Batch())
            group.add(xyz, indices, color)
        data = {}
        for (b, key), g in groups.items():
            label = f"{b}_{key}"
            v = np.vstack(g.parts)
            if key >= 100 and m.mesh(key - 100).name.startswith("gr1t2/"):
                from env.fetch import ROOT

                # Each Fourier OBJ has a material seam at distinct corner UVs.
                # MuJoCo stores T from the top. USD reads from the bottom.
                mesh = key - 100
                first = m.mesh_faceadr[mesh]
                ids = m.mesh_facetexcoord[first : first + m.mesh_facenum[mesh]].ravel()
                uv = m.mesh_texcoord[m.mesh_texcoordadr[mesh] + ids].copy()
                uv[:, 1] = 1 - uv[:, 1]
                data["uv" + label] = uv
                if "albedo" not in data:
                    data["albedo"] = np.fromfile(
                        ROOT / "gr1t2/textures/base_color.png", dtype="u1"
                    )
            data["p" + label] = v[:, :3]
            data["c" + label] = np.clip(v[:, 4:7], 0, 1) ** 2.2
            data["f" + label] = np.concatenate(g.faces)
        np.savez_compressed(path, **data)

    def pose(self, d, camera):
        m = self.model
        buf = np.tile(np.eye(4), (m.nbody + len(self.links) + 2, 1, 1))
        buf[: m.nbody, :3, :3] = d.xmat.reshape(-1, 3, 3)
        buf[: m.nbody, :3, 3] = d.xpos
        for j, (_, a, b) in enumerate(self.links):
            s, t = d.site_xpos[[a, b]]
            axis = t - s
            if np.linalg.norm(axis) < 1e-5:
                axis = np.array([0, 0, 1e-5])
            right = np.cross(axis, np.eye(3)[np.argmin(abs(axis))])
            right /= np.linalg.norm(right)
            up = np.cross(axis, right)
            buf[m.nbody + j, :3] = np.column_stack(
                [right, up / np.linalg.norm(up), axis * 0.5, (s + t) * 0.5]
            )
        if isinstance(camera, str):
            i = m.camera(camera).id
            axes = d.cam_xmat[i].reshape(3, 3).T
            eye = d.cam_xpos[i]
        else:
            a, e = np.deg2rad([camera.azimuth, camera.elevation])
            axes = basis([np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)])
            eye = camera.lookat + axes[2] * camera.distance
        # A translating curtain of short droplets in the timefall band.
        buf[-2, 2, 3] = -(d.time * 4.2 % 2)
        buf[-1, :3, :3] = axes.T
        buf[-1, :3, 3] = eye
        return buf.transpose(0, 2, 1).copy()

    def observe(self, d, camera):
        if self.folder is None:
            if "RIDGE_RTX" not in os.environ:
                raise RuntimeError(
                    "Start env/isaac.py and set RIDGE_RTX to its queue directory"
                )
            self.folder = Path(
                tempfile.mkdtemp(dir=os.environ["RIDGE_RTX"], prefix="view-")
            )
            self.save(self.folder / "scene.npz")
        f = self.folder
        np.save(f / "pose.npy", self.pose(d, camera))
        (f / "request").touch()
        timeout = time.monotonic() + 150
        while not (f / "result.npz").exists():
            if time.monotonic() > timeout:
                raise TimeoutError("Isaac Sim sensor did not respond")
            time.sleep(0.02)
        with np.load(f / "result.npz") as arr:
            self.depth = arr["depth"]
            rgb = arr["rgb"]
        (f / "result.npz").unlink()
        return rgb

    def close(self):
        if self.folder:
            shutil.rmtree(self.folder)
