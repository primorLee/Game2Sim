"""Game2Sim entry points. Each trial owns its Kit process and its physics context."""

import gzip
import json
import os
import subprocess
import sys
from pathlib import Path

from env.layout import describe

__all__ = ["describe", "run"]

TASK = Path(__file__).resolve().parents[1]
RECORDS = TASK / "recordings"
TRIES = 3


def run(plan, seed, rules_off=()):
    if not all(s.isidentifier() for s in (plan, *rules_off)):
        raise ValueError("plan and rule names must be identifiers")
    RECORDS.mkdir(exist_ok=True)
    name = "-".join([plan, str(int(seed)), *(f"no_{rule}" for rule in rules_off)])
    path = RECORDS / (name + ".json.gz")
    command = [
        sys.executable,
        "-m",
        "env.play",
        plan,
        "--seed",
        str(seed),
        "--out",
        str(path),
    ]
    if rules_off:
        command += ["--off", *rules_off]
    for attempt in range(TRIES):
        log = RECORDS / (name + (f".retry{attempt}" if attempt else "") + ".log")
        before = path.stat().st_mtime_ns if path.exists() else 0
        with log.open("w", encoding="utf-8") as output:
            try:
                result = subprocess.run(
                    command,
                    cwd=TASK,
                    stdout=output,
                    stderr=subprocess.STDOUT,
                    timeout=3600,
                    check=False,
                    env={**os.environ, "PYTHONUNBUFFERED": "1"},
                )
            except subprocess.TimeoutExpired:
                continue
        if (
            not result.returncode
            and path.exists()
            and path.stat().st_mtime_ns != before
        ):
            with gzip.open(path, "rt", encoding="utf-8") as f:
                return json.load(f)["report"]
    raise RuntimeError(f"No complete recording, see recordings/{log.name}")
