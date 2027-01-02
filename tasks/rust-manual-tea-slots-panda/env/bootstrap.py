"""Get only the pinned public files needed for the single arm and its scene."""

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

BENCH = "1e313bc96bced531e7f5cf82579a72e714c12e36"
ASSETS = "96936831ea7d782a9c35d5e459920cb9ecc0fde1"
DEFAULT = Path(__file__).resolve().parents[1] / "downloads" / ("bench-" + BENCH[:10])
FILES = json.loads(Path(__file__).with_name("bench.json").read_text())


MENAGERIE = "75baad4273c9baa79bbafd158a96098831a96b3a"
MANIFEST = Path(__file__).with_name("robot.json")
ROBOT_FILES = json.loads(MANIFEST.read_text()) if MANIFEST.is_file() else {}
FILES.update({"menagerie/" + k: v for k, v in ROBOT_FILES.items()})


def verify(root):
    for rel, expected in FILES.items():
        if hashlib.sha256((root / rel).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Unexpected file contents in {rel}")


def checkout(directory, repository, revision, paths):
    def git(*args):
        subprocess.run(
            ["git", "-c", "credential.helper=", *args],
            cwd=directory,
            check=True,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_LFS_SKIP_SMUDGE": "1"},
        )

    directory.mkdir()
    git("init", "-q")
    git("remote", "add", "origin", f"https://github.com/{repository}.git")
    git("fetch", "--quiet", "--depth=1", "--filter=blob:none", "origin", revision)
    git("checkout", "--quiet", revision, "--", *paths)


def install():
    if not DEFAULT.exists():
        DEFAULT.parent.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=DEFAULT.parent) as tmp:
            scratch = Path(tmp)
            checkout(
                scratch / "bench",
                "LLM4Robot/LLM4Robot-Bench",
                BENCH,
                [p for p in FILES if not p.startswith(("assets/", "menagerie/"))],
            )
            checkout(
                scratch / "bench/assets",
                "PhysLadder-Benchmark/PhysLadder-Assets",
                ASSETS,
                [p[7:] for p in FILES if p.startswith("assets/")],
            )
            if ROBOT_FILES:
                checkout(
                    scratch / "bench/menagerie",
                    "google-deepmind/mujoco_menagerie",
                    MENAGERIE,
                    list(ROBOT_FILES),
                )
            for rel in FILES:
                target = scratch / "bundle" / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(scratch / "bench" / rel, target)
            verify(scratch / "bundle")
            (scratch / "bundle").rename(DEFAULT)
    verify(DEFAULT)
    print(f"Checked {len(FILES)} files for Bench {BENCH} and assets {ASSETS}")


if __name__ == "__main__":
    install()
