"""Download and check pinned Menagerie robot files. No account or simulator needed."""

import re
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from hashlib import sha256
from http.client import HTTPException
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import sleep
from urllib.request import urlopen
from xml.etree import ElementTree

TASK = Path(__file__).resolve().parent
REVISION = "0b8773ab17a2472e819ac366cd9f73d4df352435"
BASE = f"https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{REVISION}/"


def manifest(path):
    hashes = {}
    for line in path.read_text(encoding="ascii").splitlines():
        match = re.fullmatch(
            r"([a-f0-9]{64})  (LICENSE|\w+\.xml|assets/\w+\.(?:stl|obj))", line
        )
        if not match or match[2] in hashes:
            raise ValueError(f"Invalid manifest entry {line}")
        hashes[match[2]] = match[1]
    return hashes


def fetch(entry, root, base):
    name, digest = entry
    target = root / name
    if target.is_file() and sha256(target.read_bytes()).hexdigest() == digest:
        return 0
    for attempt in range(4):
        try:
            with urlopen(base + name, timeout=45) as response:
                data = response.read()
            if sha256(data).hexdigest() != digest:
                raise ValueError("SHA-256 mismatch")
            break
        except (HTTPException, OSError, ValueError) as error:
            if attempt == 3:
                raise RuntimeError(
                    f"Could not verify {base + name}: {error}"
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


def verify(directory, model):
    root = TASK / "downloads" / directory
    (root / "assets").mkdir(parents=True, exist_ok=True)
    hashes = manifest(TASK / f"{model}.sha256")
    job = partial(fetch, root=root, base=BASE + directory + "/")
    with ThreadPoolExecutor(max_workers=4) as pool:
        size = sum(pool.map(job, hashes.items()))
    tree = ElementTree.parse(root / f"{model}.xml")
    meshes = {"assets/" + node.attrib["file"] for node in tree.findall("./asset/mesh")}
    if set(hashes) != meshes | {"LICENSE", f"{model}.xml"}:
        raise ValueError("Unexpected model manifest")
    print(
        f"{directory} {REVISION} verified {len(hashes)} files ({size} bytes downloaded)"
    )


if __name__ == "__main__":
    verify("franka_emika_panda", "panda")
    for directory, arm in [("kuka_iiwa_14", "iiwa14"), ("kinova_gen3", "gen3")]:
        if (TASK / (arm + ".sha256")).is_file():
            verify(directory, arm)
