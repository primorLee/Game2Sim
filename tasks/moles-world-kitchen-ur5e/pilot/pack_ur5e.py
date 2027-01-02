"""Packs the UR5e of a checkout of MuJoCo Menagerie: python pilot/pack_ur5e.py <menagerie folder>

Its shapes are text files of 32 MB. This writes the same corners, directions, and triangles in the binary format of MuJoCo.
Nothing is left out or moved.
"""
import shutil
import sys
from pathlib import Path

import numpy as np

src, out = Path(sys.argv[1]) / "universal_robots_ur5e", Path(__file__).resolve().parent.parent / "env" / "ur5e"


def packed(text):
    rows = {"v": [], "vn": [], "f": []}
    for line in text.splitlines():
        kind, *rest = line.split() or [""]
        if kind in rows:
            rows[kind].append(rest)
    corners, place = {}, []
    for face in rows["f"]:
        assert len(face) == 3
        for corner in face:
            v, _, n = corner.split("/")
            place.append(corners.setdefault((int(v) - 1, int(n) - 1), len(corners)))
    at = np.array(list(corners))
    v, n = np.array(rows["v"], np.float32)[at[:, 0]], np.array(rows["vn"], np.float32)[at[:, 1]]
    return np.array([len(v), len(n), 0, len(place) // 3], np.int32).tobytes() + v.tobytes() + n.tobytes() + np.array(place, np.int32).tobytes()


if __name__ == "__main__":
    out.mkdir(exist_ok=True)
    for file in sorted((src / "assets").glob("*.obj")):
        (out / f"{file.stem}.msh").write_bytes(packed(file.read_text(encoding="utf-8")))
    (out / "ur5e.xml").write_text((src / "ur5e.xml").read_text(encoding="utf-8").replace('.obj"', '.msh"'), encoding="utf-8", newline="\n")
    shutil.copy(src / "LICENSE", out / "LICENSE")
    print(sum(p.stat().st_size for p in out.iterdir()) / 1e6, "MB")
