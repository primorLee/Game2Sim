"""Downloads what the task needs and does not hold: the robot of env/robot.py from MuJoCo Menagerie, and, with --look, textures.

    python env/fetch_assets.py            the arm and the 2F-85, needed for every trial
    python env/fetch_assets.py --look     also the CC0 textures for the videos (about 10 MB)

Files go into downloads/, which git ignores. Each file is checked against its SHA-256 in env/assets.json,
so everybody plays with the same model. Needs Python 3.9 or later and nothing else.
"""

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = HERE.parent


def fetch(url, path, sha256):
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == sha256:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=120) as answer:
        data = answer.read()
    found = hashlib.sha256(data).hexdigest()
    if found != sha256:
        sys.exit(f"{url} has SHA-256 {found}, and {sha256} was expected. Nothing was written")
    path.write_bytes(data)
    return True


def main():
    manifest = json.loads((HERE / "assets.json").read_text(encoding="utf-8"))
    for folder, files in manifest["folders"].items():
        base = f"https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/{manifest['commit']}/{folder}/"
        where = TASK / "downloads" / "mujoco_menagerie" / folder
        new = sum(fetch(base + name, where / name, sha) for name, sha in files.items())
        print(f"{folder} from MuJoCo Menagerie at {manifest['commit'][:10]}: {len(files)} files, {new} downloaded")
    if "--look" in sys.argv[1:]:
        for name, (url, sha) in manifest.get("textures", {}).items():
            fetch(url, TASK / "downloads" / "textures" / name, sha)
        print(f"textures: {len(manifest.get('textures', {}))} files")


if __name__ == "__main__":
    main()
