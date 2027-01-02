"""Replay the twelve published pilot cases from a temporary working directory."""

import json
import os
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from env.watch import DAWN, run


def check(seed):
    for policy in ("guard", "nearest", "no-burn"):
        run(seed, policy)
        result = json.loads(Path(f"{policy}-{seed}.json").read_text())
        failed = policy == "nearest"
        assert result["lost"] == (0 if failed else -1)
        assert result["survivors"] == (4 if failed else 6)
        assert abs(result["end"] - (40 if failed else DAWN)) < 0.003
        if not failed:
            assert sorted(i for _, _, i in result["events"]) == list(range(6))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as scratch:
        os.chdir(scratch)
        with ProcessPoolExecutor(max_workers=4) as pool:
            list(pool.map(check, range(4)))
        print("12 simulations passed")
