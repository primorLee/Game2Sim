"""Check the bilateral no-push intervention against the commands and the contacts."""

import csv
import json
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np

from env.arm import MODEL
from env.motion import Request, routes, schedule
from policies import plans


def measure(path, seed):
    nominal, _, _, _ = schedule(seed, plans.win(Request))
    abstain, moves, _, _ = schedule(seed, plans.no_push(Request))
    phases = routes(seed)[0][1][0][2]
    start, end = phases["line_up"][0], phases["raise"][1]
    assert not any(start <= tick < end for tick in moves)
    base = nominal.copy()
    base[start:end] = base[start]
    # Compare both complete 12-channel action streams, including all later trips.
    np.testing.assert_array_equal(abstain, base)
    with np.load(path, allow_pickle=False) as tape:
        meta = json.loads(str(tape["meta"]))
        assert (
            meta["robot"] == MODEL
            and meta["seed"] == seed
            and meta["plan"] == "no_push"
        )
        assert not meta["interrupted"] and not meta["disabled"]
        k = tape["k"]
        assert k[0] == 0 and k[-1] * meta["dt"] == meta["deadline"]
        np.testing.assert_array_equal(
            tape["action"], abstain[np.minimum(k, len(abstain) - 1)]
        )
        inside = (k >= start) & (k < end)
        actions = tape["action"][inside]
        assert len(actions) > 100
        # The event stream records contact changes every 2 ms. Also check sampled touch.
        events = meta["events"]
        assert not any(
            e["event"] == "cabinet_push" or e.get("phase") == "push" for e in events
        )
        contacts = [
            e
            for e in events
            if e.get("item") == "cabinet" and e["event"] in ("contact", "clear")
        ]
        assert contacts[0]["event"] == "contact" and contacts[-1]["event"] == "clear"
        assert contacts[-1]["t"] < start * meta["dt"]
        assert not tape["touch"][k >= start, meta["items"].index("cabinet")].any()
        y = tape["xyz"][inside, meta["bodies"].index("cabinet"), 1]
        assert np.ptp(y) < 0.001
        last = events[-1]
        assert last["event"] == "deadline" and last["missing"] == ["cabinet"]
        assert meta["summary"]["benchmark_score"] == 80
        return {
            "model": MODEL,
            "seed": seed,
            "start_tick": start,
            "stop_tick_exclusive": end,
            "held_ticks": end - start,
            "left_max_joint_change_rad": np.ptp(actions[:, :7], axis=0).max(),
            "right_max_joint_change_rad": np.ptp(actions[:, 12:19], axis=0).max(),
            "last_cabinet_clear_s": contacts[-1]["t"],
            "cabinet_y_range_mm": round(float(np.ptp(y)) * 1000, 6),
            "score": 80,
            "missing": last["missing"][0],
            "tape_sha256": sha256(path.read_bytes()).hexdigest(),
        }


def main():
    root = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parent / "recordings"
    )
    rows = [measure(root / f"no_push-{s}-on.npz", s) for s in range(5400, 5404)]
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    main()
