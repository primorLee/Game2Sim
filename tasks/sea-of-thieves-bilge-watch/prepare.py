"""Fetch the frozen velocity controller from Unitree, or verify an offline copy."""

from argparse import ArgumentParser
from pathlib import Path
from hashlib import sha256
from urllib.request import urlopen
import os

PIN = "4960b84732b0c2ec593dccbfe963fda1bcd7b1e3"
URL = (
    f"https://raw.githubusercontent.com/unitreerobotics/unitree_rl_lab/{PIN}/"
    "deploy/robots/g1_29dof/config/policy/velocity/v0/exported/policy.onnx"
)
EXPECTED = "610c27e463a8f666aa50a06346678c00b4df3859f10b54bcc1f817c28251406f"
DEFAULT = Path(__file__).resolve().parent / "downloads/policy.onnx"


def check(data):
    if sha256(data).hexdigest() != EXPECTED:
        raise ValueError("Wrong policy file. Refusing to use or overwrite it.")


def prepare(target, offline):
    if target.exists() or offline:
        check(target.read_bytes())
        return
    with urlopen(URL, timeout=45) as reply:
        data = reply.read(2_000_000)
    check(data)
    target.parent.mkdir(exist_ok=True, parents=True)
    with target.open("xb") as out:
        out.write(data)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--target", type=Path, default=Path(os.environ.get("G1_POLICY", DEFAULT)))
    args = parser.parse_args()
    prepare(args.target, args.offline)
    print("Verified G1 policy", EXPECTED)
