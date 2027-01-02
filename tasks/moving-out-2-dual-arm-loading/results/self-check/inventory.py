"""Run from a task directory with python -c or this file and the task as argument."""

import csv
import sys
from pathlib import Path

import mujoco as mj
import numpy as np


def summary(task, out):
    sys.path.insert(0, str(Path(task).resolve()))
    from env.arm import MODEL
    from env.layout import ITEMS
    from env.scene import scene
    from env.tools import visible

    m = scene(True)
    p = scene(False)

    def masks(x):
        return [
            (
                x.body(int(x.geom_bodyid[g])).name,
                x.geom(g).name,
                int(x.geom_contype[g]),
                int(x.geom_conaffinity[g]),
                int(x.geom_type[g]),
                tuple(x.geom_size[g]),
            )
            for g in range(x.ngeom)
            if x.geom_contype[g] or x.geom_conaffinity[g]
        ]

    assert masks(p) == masks(m)
    assert np.array_equal(p.body_mass, m.body_mass)

    def fmt(values):
        return " ".join(f"{v:.7g}" for v in values)

    def joints(b):
        while b and not m.body_jntnum[b]:
            b = m.body_parentid[b]
        desc = []
        for j in range(m.body_jntadr[b], m.body_jntadr[b] + m.body_jntnum[b]):
            t = m.jnt_dofadr[j]
            ran = fmt(m.jnt_range[j]) if m.jnt_limited[j] else "free"
            desc.append(
                f"{m.joint(j).name} [{ran}] loss={m.dof_frictionloss[t]:g} damping={m.dof_damping[t]:g}"
            )
        return " / ".join(desc) or "fixed"

    group = visible().geomgroup
    seen = direct = loose = 0
    physical = {m.geom(g).name: g for g in range(m.ngeom) if m.geom(g).name}
    unpaired = {}
    with (out / (MODEL + "-shapes.csv")).open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            (
                "id",
                "shape",
                "body",
                "shown",
                "contact",
                "kind",
                "kg",
                "type",
                "affinity",
                "friction",
                "size",
                "joint range loss damping",
                "pair",
            )
        )
        for i in range(m.ngeom):
            b = m.geom_bodyid[i]
            part = m.body(b).name
            gid = m.geom(i).name
            shown = bool(group[m.geom_group[i]] and m.geom_rgba[i, 3] > 0)
            hit = bool(m.geom_contype[i] or m.geom_conaffinity[i])
            seen += shown
            direct += hit
            kind = mj.mjtGeom(int(m.geom_type[i])).name[8:]
            pair = physical.get(gid + "_hull")
            if pair is not None:
                assert m.geom_bodyid[pair] == b and m.geom_contype[pair]
                assert np.max(abs(m.geom_pos[i] - m.geom_pos[pair])) < 1e-5
                if kind == "BOX" or kind == "CYLINDER":
                    assert np.allclose(m.geom_size[i], m.geom_size[pair])
                elif kind == "MESH":
                    mid = m.geom_dataid[i]
                    verts = m.mesh_vert[
                        m.mesh_vertadr[mid] : m.mesh_vertadr[mid] + m.mesh_vertnum[mid]
                    ]

                    def rot(j):
                        r = np.empty(9)
                        mj.mju_quat2Mat(r, m.geom_quat[j])
                        return r.reshape(3, 3)

                    extent = np.max(abs(verts @ rot(i).T @ rot(pair)), axis=0)
                    assert np.allclose(extent, m.geom_size[pair], atol=1e-5)
                loose += 1
            if shown and not hit and pair is None:
                unpaired[part] = unpaired.get(part, 0) + 1
            w.writerow(
                (
                    i,
                    gid or f"geom{i}",
                    part,
                    int(shown),
                    int(hit),
                    kind,
                    f"{m.body_mass[b]:.7g}",
                    m.geom_contype[i],
                    m.geom_conaffinity[i],
                    fmt(m.geom_friction[i]),
                    fmt(m.geom_size[i]),
                    joints(b),
                    pair if pair is not None else "",
                )
            )
    print(
        MODEL,
        m.ngeom,
        seen,
        direct,
        loose,
        "on other solids",
        sum(unpaired.values()),
        unpaired,
    )
    print([m.body(t).mass[0].item() for t in ITEMS], m.neq, m.nbody)
    with np.load(Path(task) / "recordings/win-6101-on.npz", allow_pickle=False) as z:
        k = z["k"]
        xyz = z["xyz"][:, [p.body(t).id for t in ITEMS], :]
        span = np.linalg.norm(np.diff(xyz, axis=0), axis=2)
        print(
            "tape",
            len(k),
            "max displacement per frame",
            span.max(),
            "min centre height",
            xyz[:, :, 2].min(),
        )
        assert span.max() < 0.05 and xyz[:, :, 2].min() > 0.61
        print(
            "cabinet dual four-pad samples",
            np.all(z["fingers"][:, 0, :] == 3, axis=1).sum(),
        )
        for i, t in enumerate(ITEMS):
            print(t, "touch", z["touch"][:, i].sum(), "last", xyz[-1, i].round(4))
        assert z["credit"][-1].all() and not z["touch"][-1].any()


if __name__ == "__main__":
    summary(sys.argv[1], Path(__file__).resolve().parent)
