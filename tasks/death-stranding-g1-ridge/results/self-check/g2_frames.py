"""Compare local joint frames in the two G2 descriptions, without loading FBX."""

import argparse
import hashlib
import xml.etree.ElementTree as ET
from pathlib import Path

GENIE_SHA256 = "76d056b159af5ffc1aa9a7d7b931f6221f6cff5818e10fe4af4b7552162f0aef"


def frames(file):
    out = {}
    for j in ET.parse(file).findall("joint"):
        origin = j.find("origin")
        axis = j.find("axis")
        out[j.get("name")] = (
            j.get("type"),
            j.find("parent").get("link"),
            j.find("child").get("link"),
            tuple(map(float, origin.get("xyz").split())),
            tuple(map(float, origin.get("rpy").split())),
            tuple(map(float, axis.get("xyz").split())) if axis is not None else (),
        )
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("genie", type=Path)
    args = parser.parse_args()
    if hashlib.sha256(args.genie.read_bytes()).hexdigest() != GENIE_SHA256:
        raise ValueError("Expected pinned Genie Sim G2_NO_GRIPPER.urdf")
    source = frames(args.genie)
    carrier = frames(Path("downloads/genie_robot/model.urdf"))
    for group in ("_arm_l_joint", "_arm_r_joint", "_body_joint", "_head_joint"):
        names = sorted(n for n in source if group in n)
        changed = [n for n in names if carrier.get(n) != source[n]]
        print(
            group,
            len(names) - len(changed),
            "of",
            len(names),
            "match. Changed",
            changed,
        )
        if "_arm_" in group and (len(names) != 7 or changed):
            raise ValueError("G2 arm frame divergence")
