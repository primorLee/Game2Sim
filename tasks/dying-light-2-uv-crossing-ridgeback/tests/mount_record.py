"""Shared placement limits and a digest of the measured geometry and states."""

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def validate(height_error, margin, frames, tolerance):
    if not (frames > 0 and abs(height_error) <= tolerance and margin >= 0.020):
        raise ValueError("displaced mount or insufficient plate coverage")


def inputs_digest():
    h = hashlib.sha256()
    paths = [
        ROOT / part
        for part in ("assets/carrier.usdc", "assets/arm.usdc.gz", "env/platform.py")
    ]
    paths.extend(sorted((ROOT / "results/states").glob("*.npz")))
    for path in paths:
        h.update(path.relative_to(ROOT).as_posix().encode() + b"\0")
        h.update(hashlib.sha256(path.read_bytes()).digest())
    return h.hexdigest()
