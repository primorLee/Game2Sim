"""Fetch the upstream Panda and Allegro hand at a fixed Git commit (public, no account)."""

import shutil
import subprocess
import tempfile
from pathlib import Path

PIN = "75baad4273c9baa79bbafd158a96098831a96b3a"
MODEL = "franka_emika_panda"
URL = "https://github.com/google-deepmind/mujoco_menagerie.git"


def fetch(model, xml):
    target = Path(__file__).resolve().parent / "downloads" / model
    if (target / xml).exists():
        return
    target.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:

        def git(*args):
            subprocess.run(["git", "-C", tmp, *args], check=True)

        git("init", "--quiet")
        git("remote", "add", "origin", URL)
        git("sparse-checkout", "init", "--cone")
        git("sparse-checkout", "set", model)
        git("fetch", "--depth=1", "--filter=blob:none", "origin", PIN)
        git("checkout", "--detach", "FETCH_HEAD")
        shutil.move(str(Path(tmp) / model), str(target))


if __name__ == "__main__":
    fetch(MODEL, "panda.xml")
    fetch("wonik_allegro", "right_hand.xml")
