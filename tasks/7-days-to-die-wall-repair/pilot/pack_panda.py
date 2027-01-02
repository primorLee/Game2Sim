"""Packs the drawn meshes of the Franka Panda from text (.obj) into MuJoCo's own binary form (.msh), without changing a shape.

    python -m pilot.pack_panda <folder mujoco_menagerie/franka_emika_panda>

Run once to make env/panda/. What can be touched keeps its original files. See ASSETS.md.
"""
import re
import shutil
import sys
from pathlib import Path

import numpy as np

source, target = Path(sys.argv[1]), Path(__file__).resolve().parent.parent / "env" / "panda"


def pack(path):
    places, normals, corners = [], [], []
    for line in path.read_text().splitlines():
        kind, *rest = line.split() or [""]
        if kind == "v":
            places.append(rest[:3])
        elif kind == "vn":
            normals.append(rest[:3])
        elif kind == "f":
            marks = [(int(c.split("/")[0]) - 1, int(c.split("/")[2]) - 1) for c in rest]
            corners += [[marks[0], marks[k], marks[k + 1]] for k in range(1, len(marks) - 1)]
    places, normals = np.array(places, float), np.array(normals, float)
    pairs, faces = np.unique(np.array(corners).reshape(-1, 2), axis=0, return_inverse=True)
    head = np.array([len(pairs), len(pairs), 0, len(corners)], "<i4")
    return head.tobytes() + places[pairs[:, 0]].astype("<f4").tobytes() + normals[pairs[:, 1]].astype("<f4").tobytes() + faces.reshape(-1, 3).astype("<i4").tobytes()


target.mkdir(exist_ok=True)
text = (source / "panda.xml").read_text(encoding="utf-8")
touched = set(re.findall(r'<geom mesh="(\w+)" class="collision"', text))
for line in re.findall(r"<mesh [^>]*/>", text):
    file = re.search(r'file="([\w.]+)"', line).group(1)
    name = re.search(r'name="(\w+)"', line)
    if (name.group(1) if name else file[:-4]) in touched:
        shutil.copy(source / "assets" / file, target / file)
    else:
        (target / file.replace(".obj", ".msh")).write_bytes(pack(source / "assets" / file))
        text = text.replace(f'file="{file}"', f'file="{file.replace(".obj", ".msh")}"')
(target / "panda.xml").write_text(text, encoding="utf-8", newline="\n")
shutil.copy(source / "LICENSE", target / "LICENSE")
