"""Independently audit crop conservation, paired decisions and archived traces."""

import csv
import json
from pathlib import Path

import numpy as np

from env.layout import layout


def audit_one(row, folder):
    condition = row["condition"]
    seed = int(row["seed"])
    events = [
        json.loads(line)
        for line in Path(row["trace_ref"]).read_text(encoding="utf-8").splitlines()
    ]
    cfg = events[0]
    blueprint = layout(seed)
    assert cfg["preload"] == blueprint["preload"]
    assert cfg["event"] == "initial" and cfg["wheat"] + cfg["corn"] == 2
    w, c, n = cfg["wheat"], cfg["corn"], 0
    received = set()
    lifted = set()
    order = []
    presses = 0
    capacity = condition != "lose_rule_off"
    for e in events:
        action = e["event"]
        if action == "lift":
            lifted.add(e["slot"])
        if action == "admit":
            assert e["slot"] in lifted and e["slot"] not in received
            assert 0 <= e["slot"] < 5 and e["crop"] == blueprint["crops"][e["slot"]]
            received.add(e["slot"])
            order.append(e["crop"])
            w += 2 * (e["crop"] == "W")
            c += 2 * (e["crop"] == "C")
            assert not capacity or w + c <= 4
        if action == "button":
            assert e["travel_mm"] >= 6
            presses += 1
        if action == "enqueue":
            assert w >= 2 and c >= 1 and presses == n + 1
            w -= 2
            c -= 1
            n += 1
        assert action != "unreleased_credit"
        assert (w, c, n) == (e["wheat"], e["corn"], e["queued"])
    assert n == int(float(row["source_score"]))
    assert int(float(row["benchmark_score"])) == n * 25
    if condition == "lose":
        assert events[-1]["event"] == "silo_deadlock" and (w, c, n) == (4, 0, 2)
    elif condition == "shortcut":
        assert n == 3 and any(e["event"] == "held_on_scale" for e in events)
    else:
        assert n == 4 and len(received) == 5 and events[-1]["event"] == "success"
    if condition == "win":
        path = folder / f"win-{seed}.npz"
        with np.load(path, allow_pickle=False) as data:
            assert str(data["plan"]) == "win" and int(data["seed"]) == seed
            assert json.loads(str(data["events"])) == events
            assert data["bilateral"].any(axis=0).all()
            rows = data["sensors"]
            for event in events:
                if event["event"] not in {"lift", "button", "admit"}:
                    continue
                column, count = {"lift": (2, 12), "admit": (4, 32), "button": (5, 8)}[
                    event["event"]
                ]
                tick = round(event["t"] * 400)
                evidence = rows[
                    (rows[:, 1] == event.get("slot", -1)) & (rows[:, 0] <= tick)
                ][-count:]
                np.testing.assert_array_equal(
                    evidence[:, 0], np.arange(tick - count + 1, tick + 1)
                )
                assert np.all(evidence[:, column] >= np.arange(1, count + 1))
            assert len(data["tick"]) == len(data["qpos"]) == len(data["ctrl"])
            assert data["contact_offsets"][-1] == len(data["contact_pairs"])
            assert data["queued"][-1] == 4 and data["admitted"][-1].all()
            assert np.isfinite(data["qpos"]).all()
    return "".join(order)


def main():
    folder = Path("dataset") if Path("dataset").is_dir() else Path("recordings")
    with open("results/trials.csv", encoding="utf-8") as table:
        rows = list(csv.DictReader(table))
    seeds = json.loads(Path("task.json").read_text(encoding="utf-8"))["seeds"]
    for seed in seeds:
        group = [r for r in rows if int(r["seed"]) == seed]
        assert len(group) == 4 and len({r["start"] for r in group}) == 1
        orders = {r["condition"]: audit_one(r, folder) for r in group}
        good, bad = orders["win"], orders["lose_rule_off"]
        assert good[:3] == bad[:3] and good[3:] == "CW" and bad[3:] == "WC"
        assert orders["lose"] == bad[:4] and orders["shortcut"] == good[:4]
    print(f"{len(seeds)} matched sets, traces and winning archives consistent")


if __name__ == "__main__":
    main()
