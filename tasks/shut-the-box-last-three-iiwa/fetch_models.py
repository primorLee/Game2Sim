"""Check out only the relevant, pinned Menagerie models, including their licenses."""

import subprocess
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory

from env.variant import ROBOT

REV = "75baad4273c9baa79bbafd158a96098831a96b3a"
URL = "https://github.com/google-deepmind/mujoco_menagerie.git"
FOLDERS = {
    "panda": ["franka_emika_panda"],
    "ur5e": ["universal_robots_ur5e", "franka_emika_panda"],
    "iiwa": ["kuka_iiwa_14", "wonik_allegro"],
}


def install():
    root = Path(__file__).resolve().parent / "downloads"
    root.mkdir(exist_ok=True)
    folders = FOLDERS[ROBOT]
    if all(
        (root / k / ".revision").is_file()
        and (root / k / ".revision").read_text() == REV
        for k in folders
    ):
        return
    with TemporaryDirectory(dir=root) as tmp:

        def git(*args):
            subprocess.run(["git", *args], cwd=tmp, check=True)

        git("init", "-q")
        git("remote", "add", "origin", URL)
        git("config", "remote.origin.promisor", "true")
        git("config", "remote.origin.partialclonefilter", "blob:none")
        git("fetch", "--depth=1", "--filter=blob:none", "origin", REV)
        git("sparse-checkout", "init", "--cone")
        git("sparse-checkout", "set", *folders)
        git("checkout", "--detach", "FETCH_HEAD")
        for name in folders:
            copytree(Path(tmp) / name, root / name, dirs_exist_ok=True)
            (root / name / ".revision").write_text(REV)


if __name__ == "__main__":
    install()
