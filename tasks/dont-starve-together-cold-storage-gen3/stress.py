"""Make the contact failure cases visible without changing the scoring rules."""

from pathlib import Path
import argparse
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from env.kit import boot, stop
from env.rules import BOARD, PRESS, TOP, FOOD
from env.trial import Episode


def attempt(name, seed, out):
    import numpy as np
    from env.skills import Skills

    path = out / f"{name}-{seed}.npz"
    ep = Episode(seed, record=path)

    def policy(motion, panel):
        skill = Skills(motion)
        target = (*BOARD[0], 0.034)
        if name != "timeout":
            motion.drive_to(0.0)
        if name == "unsealed":
            skill.open_lid()
        if name in ("center", "offset", "unsealed"):
            skill.press((PRESS[0], PRESS[1] + (0.058 if name == "offset" else 0.0)), TOP)
        elif name in ("carry", "weak", "slip"):
            skill.pick(target, force=0.10 if name == "weak" else 6.0)
            if name == "slip":
                # Same closed jaw target under reduced motor force, no release.
                motion.grip(0.0, force=0.06, duration=0.36)
            motion.wait(0.60)
        elif name == "timeout":
            motion.wait(75.0)
        else:
            raise ValueError(name)

    result = ep.play(policy)
    with np.load(path, allow_pickle=False) as data:
        item = next(iter(result["start"]["percent"]))
        z = data["samples"][:, FOOD.index(item), 2]
        report = dict(
            case=name,
            seed=seed,
            item=item,
            end=result["notes"],
            max_height_mm=round(1000 * float(z.max()), 3),
            terminal_height_mm=round(1000 * float(z[-1]), 3),
            final_lid_mm=round(1000 * float(data["rail"][-1, 0]), 3),
            peak_button_mm=round(1000 * float(data["button"][:, 0].max()), 3),
            peak_normal_N=round(float(data["button"][:, 1].max()), 3),
            events=[e["event"] for e in result["events"]],
        )
    print("CONTACT", json.dumps(report), flush=True)
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("recordings/stress"))
    p.add_argument("--start", type=int, default=100)
    p.add_argument("--count", type=int, default=2)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    try:
        boot()
        rows = [
            attempt(c, s, a.out)
            for s in range(a.start, a.start + a.count)
            for c in ("carry", "weak", "slip", "center", "offset", "unsealed")
        ]
        rows.append(attempt("timeout", a.start, a.out))
        (a.out / "summary.json").write_text(json.dumps(rows, indent=2) + "\n")
        print("STRESS_DONE", flush=True)
    finally:
        stop()
