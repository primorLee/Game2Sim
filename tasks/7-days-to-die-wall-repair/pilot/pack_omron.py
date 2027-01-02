"""Packs the meshes of the Omron LD-60 base of robosuite into env/omron: python -m pilot.pack_omron <folder of a robosuite checkout>"""
import sys
from pathlib import Path

import numpy as np

from env.real import pack

COLORS = {0: "steel", 1: "carbon", 2: "grey", 3: "midgrey", 4: "grey", 5: "shell", 6: "pale", 7: "dark"}  # the materials of omron_mobile_base.xml, by mesh


def read(path):
    points, normals, corners = [], [], []
    for line in path.read_text().splitlines():
        word, *rest = line.split() or [""]
        if word == "v":
            points.append([float(a) for a in rest[:3]])
        elif word == "vn":
            normals.append([float(a) for a in rest[:3]])
        elif word == "f":
            each = [tuple(int(a) if a else 0 for a in (c.split("/") + ["", ""])[:3]) for c in rest]
            corners += [(each[0], each[k], each[k + 1]) for k in range(1, len(each) - 1)]
    points, normals, corners = np.array(points), np.array(normals), np.array(corners)
    pairs, index = np.unique(corners[:, :, [0, 2]].reshape(-1, 2), axis=0, return_inverse=True)
    v, n = points[pairs[:, 0] - 1], normals[pairs[:, 1] - 1]
    return v, n, np.zeros((len(v), 2)), index.reshape(-1, 3)


if __name__ == "__main__":
    folder = Path(sys.argv[1]) / "robosuite/models/assets/bases/meshes/omron_mobile_base"
    for k in COLORS:
        part = read(folder / f"omron_{k}.obj")
        Path(f"env/omron/omron_{k}.msh").write_bytes(pack(part))
        print(k, len(part[0]), "points", len(part[3]), "triangles", part[0].min(0).round(3), part[0].max(0).round(3))
