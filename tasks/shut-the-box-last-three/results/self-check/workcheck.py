"""Run from the Game2Sim root after fetching each robot. Only copies are changed."""

import json
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

# In each disposable task append plans and run a fresh process for each trial.
# The public actions bundle several strokes. For the fault tests we substitute
# only motor commands, leaving the physics, sensors, rules and scoring intact.
HELPERS = """
from env.control import Motor

def bank_after_roll(obs, *nums):
    return ("press",) if obs["total"] is None else ("bank", *nums)

def omit(obs, action, score=0):
    if obs["score"] == score:
        setattr(Motor, action, lambda *args: None)
    return win(obs)

def misdirect(obs, fault):
    if obs["seconds"] == 0:
        move, flip = Motor.move, Motor.flip

        def modified(self, label, xyz, *args):
            x, y, z = xyz
            if fault == "beside" and label in ("approach", "press", "retract"):
                y -= 0.070
            if fault == "high" and label in ("hook", "pull"):
                z += 0.080
            if fault == "hold_key" and label in ("retract", "survey"):
                return
            if fault == "hold_bar" and label in ("release", "survey"):
                return
            move(self, label, (x, y, z), *args)

        def target(self, n):
            if fault != "neighbor":
                flip(self, n)
            if fault in ("neighbor", "extra"):
                flip(self, n - 1)

        Motor.move, Motor.flip = modified, target
    return win(obs)
"""

# Seed 100 starts with 3 + 3. Each tuple gives the plan expression, expected
# end, expected benchmark points, and optionally one disabled rule.
CASES = {
    "nothing": (None, "watchdog", 0),
    "idle_after_roll": (
        '("press",) if obs["total"] is None else ("wait",)',
        "watchdog",
        0,
    ),
    "idle_after_close": ('win(obs) if not obs["score"] else ("wait",)', "watchdog", 6),
    "reroll": ('("press",)', "unrequested_roll", 0),
    "before_roll": ('("bank", 6)', "wrong_sum", 0),
    "empty": ("bank_after_roll(obs)", "not_open", 0),
    "invalid": ("bank_after_roll(obs, 10)", "not_open", 0),
    "duplicate": ("bank_after_roll(obs, 3, 3)", "not_open", 0),
    "reuse": ("bank_after_roll(obs, 6)", "not_open", 6),
    "under": ("bank_after_roll(obs, 5)", "wrong_sum", 0),
    "over": ("bank_after_roll(obs, 7)", "wrong_sum", 0),
    "all_tiles": ("bank_after_roll(obs, *range(1, 10))", "wrong_sum", 0),
    "no_press": ('omit(obs, "press")', "missed_press", 0),
    "no_flip": ('omit(obs, "flip")', "missed_flip", 0),
    "beside": ('misdirect(obs, "beside")', "missed_press", 0),
    "neighbor": ('misdirect(obs, "neighbor")', "missed_flip", 0),
    "high": ('misdirect(obs, "high")', "missed_pull", 0),
    "hold_key": ('misdirect(obs, "hold_key")', "missed_press", 0),
    "hold_bar": ('misdirect(obs, "hold_bar")', "missed_pull", 0),
    "extra": ('misdirect(obs, "extra")', "rack_disturbed", 0),
    "exhaust": (
        'bank_after_roll(obs, 1, 5) if not obs["score"] else win(obs)',
        "rolls_exhausted",
        37,
        "stop_on_miss",
    ),
    "shortcut": (None, "shut", 45, "exact_sum"),
}
for turn, score in enumerate((0, 6, 9, 17, 24, 27, 36, 40), 1):
    CASES[f"no_pull_{turn}"] = (f'omit(obs, "pull", {score})', "missed_pull", score)


def check_log(file, name, ending, score, off):
    with np.load(file, allow_pickle=False) as data:
        events = json.loads(data["events"].item())
        assert data["penalty"][-1] == 45 - score
        angles = data["qpos"][-1, -9:]
    remaining = set(range(1, 10))
    total, flipped = None, []
    for i, e in enumerate(events):
        if e["event"] == "roll":
            assert events[i - 1]["event"] == "press"
            total = sum(e["dice"])
        elif e["event"] == "flip":
            flipped.append(e["tile"])
        elif e["event"] == "close":
            assert events[i - 1]["event"] == "pull"
            assert flipped == e["tiles"] and flipped and set(flipped) <= remaining
            assert len(set(flipped)) == len(flipped)
            assert sum(flipped) == total or off == ["exact_sum"]
            remaining.difference_update(flipped)
            total, flipped = None, []
        assert e["penalty"] == sum(remaining), e
    assert events[-1]["event"] == ending and sum(remaining) == 45 - score
    # Count closed hinges in the saved physical state, including rejected sets.
    down = set(range(1, 10)) - remaining | set(flipped)
    if name in ("neighbor", "extra"):
        down.add(5)
    expected = [np.pi if n in down else 0.79 for n in range(1, 10)]
    np.testing.assert_allclose(angles, expected, atol=0.04)
    if name.startswith("hold_"):
        assert events[-1]["contact"] and not events[-1]["rest_samples"]
    if name.startswith("idle_") or name == "nothing":
        assert events[-1]["t"] == 120
    if name == "all_tiles":
        assert len(flipped) == 9 and events[-2]["event"] == "pull"
    if name.startswith("no_pull_"):
        assert flipped and sum(flipped) == total


def run(source):
    with tempfile.TemporaryDirectory() as tmp:
        task = Path(tmp) / source.name
        task.mkdir()
        shutil.copy(source / "task.json", task)
        for folder in ("env", "policies"):
            shutil.copytree(
                source / folder,
                task / folder,
                ignore=shutil.ignore_patterns("__pycache__"),
            )
        (task / "downloads").symlink_to(
            (source / "downloads").resolve(), target_is_directory=True
        )
        with (task / "policies/plans.py").open("a") as f:
            f.write(HELPERS)
            for name, (expr, *_) in CASES.items():
                if expr:
                    f.write(f"\ndef {name}(obs):\n    return {expr}\n")
        print(source, flush=True)

        def probe(name):
            _, ending, score, *off = CASES[name]
            cmd = [
                sys.executable,
                "skills/game2sim/scripts/run_trials.py",
                task,
                "--try",
                name,
                "--seeds",
                "100",
            ]
            if off:
                cmd.extend(["--off", *off])
            line = subprocess.check_output(cmd, text=True).strip()

            status = "completed" if ending == "shut" else "not completed"
            assert " ".join(line.split("100", 1)[1].split()).startswith(
                f"{status} score {score},"
            )
            suffix = "".join("_no_" + rule for rule in off)
            check_log(
                task / "recordings" / f"{name}{suffix}-100.npz",
                name,
                ending,
                score,
                off,
            )
            return line

        with ThreadPoolExecutor(max_workers=6) as workers:
            for result in workers.map(probe, CASES):
                print(result, flush=True)


if __name__ == "__main__":
    for suffix in ("", "-ur5e", "-iiwa"):
        run(Path("tasks/shut-the-box-last-three" + suffix))
