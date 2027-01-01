"""Reads the recordings of this folder and writes rounds.csv. These are single rounds from the building of the task, and no result table.

    python results/first_rounds/table.py [part/parts]    from the folder of the task, for a part of the recordings if it should take less time

looks_while_covered: rows of the recording, 20 a second, in which the passport lies flat on the permit and covers all 45 printed places of it.
permit_seen: the largest share of these places that one of the two cameras met with a ray in such a row. 0 means that no camera saw any of them.
"""

import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

import mujoco  # noqa: E402

from env import layout as lay  # noqa: E402
from env.recording import load  # noqa: E402
from env.rules import Game  # noqa: E402
from env.world import World  # noqa: E402

NAMES = ["recording", "plan", "rules_off", "seed", "layout_version", "completed", "seconds", "citations", "judged_right", "looks_while_covered", "permit_seen"]


def row_of(path):
    kept = load(path)
    about, last = kept["about"], kept["events"][-1]
    plan = lay.layout_of(about["seed"])
    level, looks, seen = World(plan, Game(plan["today"], plan["travellers"])), 0, 0.0
    for qpos in kept["qpos"]:
        level.data.qpos[:] = qpos
        mujoco.mj_kinematics(level.model, level.data)
        mujoco.mj_camlight(level.model, level.data)
        (x, y, z, turn), (px, py, pz, pturn) = level.pose_of("passport"), level.pose_of("permit")
        if z - pz < 0.008 and lay.covered((x, y, turn), (px, py, pturn)) == 45:
            looks += 1
            seen = max(seen, *(level.sees(camera, "permit", sharp=0) for camera in ("desk", "robot/wrist")))
    return [path.name, about["plan"], " ".join(about["rules_off"]), about["seed"], about["layout_version"], int(last["citations"] == 0), last["t"], last["citations"], last["right"], looks, round(float(seen), 4)]


if __name__ == "__main__":
    part, parts = map(int, (sys.argv[1] if len(sys.argv) > 1 else "1/1").split("/"))
    table = HERE / "rounds.csv"
    rows = {row["recording"]: [row[name] for name in NAMES] for row in csv.DictReader(table.open(encoding="utf-8"))} if table.is_file() else {}
    for path in sorted(HERE.glob("*.npz"))[part - 1 :: parts]:
        rows[path.name] = row_of(path)
        print(*rows[path.name], flush=True)
    with table.open("w", encoding="utf-8", newline="") as file:
        csv.writer(file, lineterminator="\n").writerows([NAMES, *(rows[name] for name in sorted(rows))])
