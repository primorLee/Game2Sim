"""Portable 20 Hz state log. The event stream retains substep timestamps."""

import gzip
import json
import subprocess
from pathlib import Path


def revision():
    try:
        return subprocess.check_output(
            ["git", "log", "-1", "--format=%H", "--", "env", "policies", "task.json"],
            cwd=Path(__file__).resolve().parents[1],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def read(path):
    with gzip.open(path, "rt", encoding="utf-8") as file:
        return json.load(file)


def save(path, data):
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    draft = path.with_suffix(".part")
    with (
        draft.open("wb") as output,
        gzip.GzipFile(
            filename="", fileobj=output, mode="wb", compresslevel=6, mtime=0
        ) as zipped,
    ):
        zipped.write(json.dumps(data, allow_nan=False, separators=(",", ":")).encode())
    draft.replace(path)


def sample_hud(previous, events, t):
    """Make the clock continuous and apply discrete changes at the original substep."""
    hud = dict(previous, clock=t, gems=list(previous["gems"]))
    for e in events:
        if not previous["clock"] < e["t"] <= t:
            continue
        hud["score"] = e["score"]
        if e["event"] == "gem_collected":
            hud["gems"].append(e["gem"])
            hud["gems"].sort()
        if e["event"] in (
            "gem_collected",
            "gate_a_crossed",
            "lever_flipped",
            "completed",
        ):
            hud["milestones"] += 1
        if e["event"] in (
            "completed",
            "timed_out",
            "goo_contact",
            "overheat",
            "short_circuit",
            "wrong_element_gem",
            "gate_wedged",
            "through_a_wall",
            "safety_ceiling",
        ):
            hud.update(ended=True, result=e["event"])
    return hud
