"""Fetch the pinned Panda MJCF and its meshes. Standard library only."""

import re
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from http.client import HTTPException
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import sleep
from urllib.request import urlopen
from xml.etree import ElementTree

TASK = Path(__file__).resolve().parent
ROOT = TASK / "downloads" / "franka_emika_panda"
REVISION = "0b8773ab17a2472e819ac366cd9f73d4df352435"
BASE = (
    "https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/"
    f"{REVISION}/franka_emika_panda/"
)


def manifest():
    hashes = {}
    for line in (TASK / "panda.sha256").read_text(encoding="ascii").splitlines():
        match = re.fullmatch(
            r"([a-f0-9]{64})  (LICENSE|panda\.xml|assets/\w+\.(?:stl|obj))", line
        )
        if not match or match[2] in hashes:
            raise ValueError(f"Invalid or duplicate Panda manifest entry: {line}")
        hashes[match[2]] = match[1]
    return hashes


def fetch(entry):
    name, digest = entry
    target = ROOT / name
    if target.is_file() and sha256(target.read_bytes()).hexdigest() == digest:
        return 0
    for attempt in range(4):
        try:
            with urlopen(BASE + name, timeout=45) as response:
                data = response.read()
            if sha256(data).hexdigest() != digest:
                raise ValueError("SHA-256 mismatch")
            break
        except (HTTPException, OSError, ValueError) as error:
            if attempt == 3:
                raise RuntimeError(
                    f"Could not verify {BASE + name}: {error}"
                ) from error
            sleep(2**attempt)

    # Never leave a partial download where the simulator might read it.
    with NamedTemporaryFile(dir=target.parent, delete=False) as handle:
        tmp = Path(handle.name)
        handle.write(data)
    try:
        tmp.replace(target)
    finally:
        if tmp.exists():
            tmp.unlink()
    return len(data)


def main():
    hashes = manifest()
    (ROOT / "assets").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        size = sum(pool.map(fetch, hashes.items()))
    model = ElementTree.parse(ROOT / "panda.xml")
    meshes = {"assets/" + node.attrib["file"] for node in model.findall("./asset/mesh")}
    if set(hashes) != meshes | {"LICENSE", "panda.xml"}:
        raise ValueError("The manifest does not match the Panda mesh references")
    print(f"Panda {REVISION}: verified {len(hashes)} files ({size:,} bytes downloaded)")


if __name__ == "__main__":
    main()
