"""Cross-check physical contacts, trial rows and every reported event."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent


def verify(row, folder):
    seed = int(row["seed"])
    condition = row["condition"]
    suffix = "-scanner" if condition == "lose_rule_off" else ""
    path = folder / f"{row['plan']}{suffix}-{seed}.npz"
    events = [
        json.loads(line) for line in (ROOT / row["trace_ref"]).read_text().splitlines()
    ]
    names = [e["event"] for e in events]
    ok = condition in ("win", "lose_rule_off")
    assert names[0] == "reset" and names[-1] == ("success" if ok else "failure")
    assert np.all(np.diff([e["t"] for e in events]) >= 0)
    assert int(row["completed"]) == int(row["source_score"]) == int(ok)
    assert row["timed_out"] == "0" and events[-1]["t"] == float(row["seconds"])
    assert round(events[-1]["score"] * 100 / 12, 2) == float(row["benchmark_score"])
    assert row["prohibited_action"] == ("no_handoff" if condition == "shortcut" else "")
    with np.load(path, allow_pickle=False) as f:
        meta = json.loads(str(f["meta"]))
        assert meta["events"] == events and meta["reason"] == row["notes"]
        assert meta["plan"] == row["plan"] and meta["seed"] == seed
        assert meta["rules_off"] == (["scanner"] if suffix else [])
        t = f["time"]
        assert np.all(np.diff(t) > 0) and np.max(np.diff(t)) <= 0.05001
        assert abs(t[-1] - events[-1]["t"]) < 0.00001
        for key, width in (("qpos", 29), ("qvel", 28), ("ctrl", 18), ("view", 10)):
            assert f[key].shape == (len(t), width) and np.isfinite(f[key]).all()
        assert len(t) == len(f["held"]) == len(f["score"]) == len(f["action"])
        assert (
            np.all(np.diff(f["score"]) >= 0) and f["score"][-1] == events[-1]["score"]
        )
        geoms = meta["geoms"]
        contacts = [set() for _ in t]
        pairs = set()
        for i, a, b in f["contacts"][:, :3].astype(int):
            left, right = sorted((geoms[a], geoms[b]))
            pairs.add((left, right))
            contacts[i].add((left, right))
        assert ("B_hand", "bin") in pairs
        assert (
            names.index("bin_clear")
            < names.index("grille_open")
            < names.index("sender_lift")
        )
        assert f["qpos"][:, -1].max() > 0.235
        assert any(
            {("grille_handle", "left_finger"), ("grille_handle", "right_finger")} <= c
            for c in contacts
        )
        required = {
            ("left_finger", "west"),
            ("right_finger", "west"),
            ("B_left_finger", "east"),
            ("B_right_finger", "east"),
        }
        run = longest = 0
        for c in contacts:
            run = run + 1 if required <= c and ("shank", "sill") not in c else 0
            longest = max(run, longest)
        if ok:
            assert names.index("lookout_diverted") < names.index("sender_lift")
            for station, event in enumerate(("shared_grip", "bars_grip", "cell_grip")):
                j = np.argmin(abs(t - events[names.index(event)]["t"]))
                assert np.max(abs(f["qpos"][j, [0, 10]] - 1.5 * station)) < 0.015
            marks = [
                "bin_clear",
                "sender_lift",
                "presented",
                "shared_grip",
                "receiver_carry",
                "first_clear",
                "bars_grip",
                "return_carry",
                "second_clear",
                "cell_grip",
                "cell_carry",
                "delivered",
            ]
            assert [name for name in names if name in marks] == marks
            assert sum(n == "entered" for n in names) == 3
            for mark in ("shared_grip", "bars_grip", "cell_grip"):
                at = events[names.index(mark)]["t"]
                around = [c for c, sec in zip(contacts, t) if abs(sec - at) < 0.18]
                assert (
                    sum(required <= c and ("shank", "sill") not in c for c in around)
                    >= 2
                )
            assert (
                names.index("first_clear")
                < names.index("bars_grip")
                < names.index("second_clear")
            )
            assert (
                events[names.index("inspection_started")]["clear_port"]
                == [e["lane"] for e in events if e["event"] == "entered"][-1]
            )
            assert longest >= 3 and ("shank", "tray") in contacts[-1]
            assert not any("finger" in a or "finger" in b for a, b in contacts[-1])
            assert events[names.index("entered")]["lane"] == (
                "scanner" if suffix else "vent"
            )
        elif condition == "lose":
            assert "alarm" in names and f["view"][-1, 0] and not longest
        else:
            assert "sill_rest" in names and "no_handoff" in names and not longest
            assert ("shank", "sill") in pairs and "receiver_carry" not in names
        return (
            longest,
            float(
                np.abs(
                    f["qvel"][:, [1, 2, 3, 4, 5, 6, 7, 11, 12, 13, 14, 15, 16, 17]]
                ).max()
            ),
            float(f["contacts"][:, 6].min()),
            float(f["qpos"][:, 20].max()),
        )


def audit(folder, archive=False):
    rows = list(csv.DictReader((ROOT / "results/trials.csv").read_text().splitlines()))
    seeds = json.loads((ROOT / "task.json").read_text())["seeds"]
    counts = Counter((int(r["seed"]), r["condition"]) for r in rows)
    assert counts == Counter(
        (s, c) for s in seeds for c in ("win", "lose", "lose_rule_off", "shortcut")
    )
    results = np.array(
        [verify(r, folder) for r in rows if not archive or r["condition"] == "win"]
    )
    overlaps = results[results[:, 0] > 0, 0]
    print(f"Verified {len(results)} recordings and matching traces.")
    print(
        "Contiguous four-finger contact samples in successes",
        min(overlaps),
        max(overlaps),
    )
    print("Peak arm speed (rad/s)", results[:, 1].max())
    print("Minimum contact distance (mm)", results[:, 2].min() * 1000)
    print("Least peak bin travel (mm)", results[:, 3].min() * 1000)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    audit(args.archive or ROOT / "recordings", args.archive is not None)
