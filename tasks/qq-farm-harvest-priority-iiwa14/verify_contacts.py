"""Recompute every saved greenhouse contact on the headless model."""

import argparse
import csv
from pathlib import Path

import mujoco as mj
import numpy as np

from env.layout import layout
from env.scene import build


def check(full):
    with open("results/trials.csv", encoding="utf8") as table:
        rows = list(csv.DictReader(table))
    count = frames = 0
    for row in rows:
        seed = int(row["seed"])
        tag = "lose-visit" if row["condition"] == "lose_rule_off" else row["plan"]
        if not full and not (tag == "win" or (tag == "lose" and seed == 6)):
            continue
        path = Path("recordings" if full else "dataset") / f"{tag}-{seed}.npz"
        m = build(layout(seed))
        d = mj.MjData(m)
        with np.load(path, allow_pickle=False) as f:
            poses = f["qpos"]
            if poses.shape[1] != m.nq or f["qvel"].shape != (len(poses), m.nv):
                raise ValueError(f"{path} uses an incompatible joint layout")
            np.testing.assert_array_equal(
                f["joint_names"], [m.joint(k).name for k in range(m.njnt)]
            )
            np.testing.assert_array_equal(f["qpos_addresses"], m.jnt_qposadr)
            if poses.dtype != np.float64:
                raise ValueError(f"{path} needs full precision")
            np.testing.assert_array_equal(
                f["geom_names"], [m.geom(i).name for i in range(m.ngeom)]
            )
            np.testing.assert_array_equal(f["geom_bodies"], m.geom_bodyid)
            np.testing.assert_array_equal(f["camera_parent"], m.cam_bodyid)
            np.testing.assert_allclose(f["camera_quat"], m.cam_quat, atol=1e-12)
            np.testing.assert_allclose(f["camera_pos"], m.cam_pos, atol=1e-12)
            offsets, pairs = f["contact_offsets"], f["contact_pairs"]
            for i, pose in enumerate(poses):
                d.qpos[:] = pose
                mj.mj_fwdPosition(m, d)
                if not np.array_equal(
                    d.contact.geom, pairs[offsets[i] : offsets[i + 1]]
                ):
                    raise ValueError(f"{path} contact mismatch at {i}")
            count += 1
            frames += len(poses)
    if count != (64 if full else 17):
        raise ValueError(f"unexpected archive count {count}")
    print(count, "archives,", frames, "poses verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true")
    check(parser.parse_args().full)
