"""Download a versioned, local UR and Franka reference tree. Never commit these USDs."""

import hashlib
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1] / "assets"
UR = ROOT / "ur10e/ur10e.usd"
UR_URL = "https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/5.1/Isaac/Robots/UniversalRobots/"
PANDA = ROOT / "panda_instanceable.usd"
URL = "https://omniverse-content-production.s3-us-west-2.amazonaws.com/Assets/Isaac/5.1/Isaac/IsaacLab/Robots/FrankaEmika/"


def verify(download=False):
    for row in Path(__file__).with_name("asset.sha256").read_text().splitlines():
        digest, name = row.split()
        path = ROOT / name
        if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == digest:
            continue
        if not download:
            raise FileNotFoundError(f"Run python -m env.assets to install {name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(
            (UR_URL if name.startswith("ur") else URL) + name, timeout=90
        ) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Unexpected asset digest for {name}")
        path.write_bytes(data)


if __name__ == "__main__":
    verify(True)
