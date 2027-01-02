"""One-time conversion of the pinned Menagerie MJCF into portable rigid-body data.
The runtime uses only the compact asset and Isaac Sim. No reference motion is baked.
"""

from pathlib import Path
import gzip
import hashlib
import json
import shutil
import sys

import mujoco as mj
import numpy as np

ROOT = Path(__file__).resolve().parent
REV = "75baad4273c9baa79bbafd158a96098831a96b3a"


def export(src):
    xml = src / "panda.xml"
    model = mj.MjModel.from_xml_path(str(xml))
    data = mj.MjData(model)
    mj.mj_resetDataKeyframe(model, data, 0)
    mj.mj_forward(model, data)
    desc = dict(
        revision=REV,
        xml_sha256=hashlib.sha256(xml.read_bytes()).hexdigest(),
        home=data.qpos.tolist(),
        links={},
    )
    M = mj.mjtGeom
    for i in range(1, model.nbody):
        b = model.body(i)
        info = dict(
            parent=model.body(int(b.parentid[0])).name,
            offset=b.pos.tolist(),
            orientation=b.quat.tolist(),
            xyz=data.xpos[i].tolist(),
            quat=data.xquat[i].tolist(),
            mass=float(b.mass[0]),
            center=b.ipos.tolist(),
            inertia=b.inertia.tolist(),
            principal=b.iquat.tolist(),
            shapes=[],
        )
        if b.jntnum[0]:
            j = model.joint(int(b.jntadr[0]))
            assert not j.pos.any()
            info.update(joint=j.name, limits=j.range.tolist(), axis=j.axis.tolist())
        for k in np.where(model.geom_bodyid == i)[0]:
            g = model.geom(k)
            if not (g.contype[0] or g.conaffinity[0]):
                continue
            shape = dict(xyz=g.pos.tolist(), quat=g.quat.tolist())
            if g.type[0] == M.mjGEOM_BOX:
                shape.update(kind="box", size=(2 * g.size).tolist())
            else:
                assert g.type[0] == M.mjGEOM_MESH
                mesh = model.mesh(int(g.dataid[0]))
                start = int(mesh.vertadr[0])
                faces = int(mesh.faceadr[0])
                shape.update(
                    kind="hull",
                    vertices=model.mesh_vert[start : start + int(mesh.vertnum[0])]
                    .round(7)
                    .astype(float)
                    .round(7)
                    .tolist(),
                    faces=model.mesh_face[
                        faces : faces + int(mesh.facenum[0])
                    ].tolist(),
                )
            info["shapes"].append(shape)
        desc["links"][b.name] = info
    blob = json.dumps(desc, separators=(",", ":"), allow_nan=False).encode()
    (ROOT / "panda.json.gz").write_bytes(gzip.compress(blob, mtime=0))
    shutil.copyfile(src / "LICENSE", ROOT / "PANDA-LICENSE.txt")
    print(list(desc["links"]), len(blob), desc["xml_sha256"])


if __name__ == "__main__":
    export(Path(sys.argv[1]))
