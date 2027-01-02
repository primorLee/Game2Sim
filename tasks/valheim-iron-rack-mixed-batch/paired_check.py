"""Compare each delayed retrieval to the same motion without charring.

Use the complete local replays with --all, or the seed-zero tapes from
fetch_recordings.py. No new simulation or action resampling occurs here.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from env.pipeline.tape import Tape

ROOT = Path(__file__).resolve().parent
CHANNELS = (
    "tick",
    "action",
    "held",
    "qpos",
    "qvel",
    "ctrl",
    "xpos",
    "xquat",
    "cam_xpos",
    "cam_xmat",
    "vertices",
    "offset",
    "pair",
    "contact",
    "flex",
)


def check_pair(folder, seed, model):
    a = Tape(folder / f"lose-{seed}.npz")
    b = Tape(folder / f"lose_rule_off-{seed}.npz")
    if not (
        a.meta["seed"] == b.meta["seed"] == seed
        and a.meta["robot"] == b.meta["robot"] == model
        and a.meta["start"] == b.meta["start"]
        and a.meta["scale"] == b.meta["scale"]
        and a.meta["phases"] == b.meta["phases"]
        and a.meta["plan"] == b.meta["plan"] == "lose"
        and a.meta["off"] == []
        and b.meta["off"] == ["burn"]
        and a.meta["notes"] == "coal"
        and b.meta["notes"] == "complete"
    ):
        raise ValueError(f"Seed {seed} has incompatible runs")
    for key in CHANNELS:
        if not np.array_equal(a.frames[key], b.frames[key]):
            raise ValueError(f"Seed {seed} does not match on {key}")
    burn = [e for e in a.meta["events"] if e["event"] == "burn"]
    if len(burn) != 1 or burn[0]["item"] != "B1" or burn[0]["exposure"] != 5000:
        raise ValueError(f"Unexpected source of loss on seed {seed}")
    on = a.hud[-1]
    off = b.hud[-1]
    if not (
        (on["score"], off["score"]) == (4, 5)
        and (on["benchmark"], off["benchmark"]) == (80, 100)
        and on["state"]["B1"] == "coal"
        and off["state"]["B1"] == "cooked"
        and on["plated"] == off["plated"]
        and set(off["delivered"]) - set(on["delivered"]) == {"B1"}
    ):
        raise ValueError(f"Unexpected delivery on seed {seed}")
    return {
        "seed": seed,
        "frames": len(a.ticks),
        "contact_rows": len(a.frames["pair"]),
        "burn_s": burn[0]["t"],
        "exposure_without_burn_s": off["heat"]["B1"],
        "edible": [on["score"], off["score"]],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=ROOT / "recordings")
    parser.add_argument("--all", action="store_true", help="check every matched seed")
    args = parser.parse_args()
    model = json.loads((ROOT / "env/variant.json").read_text())["model"]
    seeds = json.loads((ROOT / "task.json").read_text())["seeds"] if args.all else [0]
    pairs = [check_pair(args.folder, seed, model) for seed in seeds]
    print(
        json.dumps(
            {
                "model": model,
                "condition_order": ["lose", "lose_rule_off"],
                "matched_at_recorded_precision": CHANNELS,
                "frames_per_condition": sum(r["frames"] for r in pairs),
                "contacts_per_condition": sum(r["contact_rows"] for r in pairs),
                "pairs": pairs,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
