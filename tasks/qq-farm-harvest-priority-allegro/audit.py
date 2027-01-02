"""Cross-check the full table, released data, and (optionally) the live replays."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from env.compliance import LOBES
from env.layout import layout


def index_trials(entries, seeds, plans):
    rows = {}
    for row in entries:
        key = (row["condition"], int(row["seed"]))
        if int(row["trial"]) != 0 or key in rows:
            raise ValueError(f"unexpected repeat for {key}")
        rows[key] = row
    expected = {(p, seed) for p in plans for seed in seeds}
    if expected != set(rows):
        raise ValueError(f"missing or unexpected trials: {expected ^ set(rows)}")
    return rows


def check_ledger(row, events, lifts, deliveries, visit):
    """Reconstruct the reward without invoking the game's scoring logic."""
    prices = [b[2] for b in layout(int(row["seed"]))]
    exposed = sorted(e["plot"] for e in lifts if e["t"] >= 14.1)
    assert visit["t"] == 14.1 and visit["exposed"] == exposed
    charged = [] if row["condition"] == "lose_rule_off" else exposed
    units = [4 if i in charged else 5 for i in range(5)]
    assert visit["units"] == units
    assert all(e["units"] == units[e["plot"]] for e in lifts)
    lifted_at = {e["plot"]: e["t"] for e in lifts}
    value = 0
    for e in events:
        if e["event"] == "delivery":
            i = e["plot"]
            assert e["t"] > lifted_at[i]
            value += prices[i] * units[i]
            assert e["score"] == value
    assert int(row["source_score"]) == sum(units[i] for i in deliveries)
    assert int(row["benchmark_score"]) == value
    assert bool(int(row["completed"])) == (len(deliveries) == 5 and value >= 32)
    assert events[-1]["t"] == float(row["seconds"])


def check_file(path, row):
    with np.load(path, allow_pickle=False) as f:
        ticks = f["tick"]
        assert int(f["seed"]) == int(row["seed"]) and str(f["plan"]) == row["plan"]
        assert len(ticks) == len(f["qpos"]) == len(f["ctrl"]) == len(f["score"])
        assert ticks[0] == 0 and ticks[-1] == round(float(row["seconds"]) * 100)
        assert np.all((np.diff(ticks) > 0) & (np.diff(ticks) <= 5))
        offsets = f["contact_offsets"]
        assert len(offsets) == len(ticks) + 1 and offsets[0] == 0
        assert np.all(np.diff(offsets) >= 0) and offsets[-1] == len(f["contact_pairs"])
        assert np.all(
            (f["contact_pairs"] >= 0) & (f["contact_pairs"] < len(f["geom_names"]))
        )
        np.testing.assert_array_equal(f["beds"], layout(int(row["seed"])))
        assert np.isfinite(f["qpos"]).all() and np.isfinite(f["qvel"]).all()
        assert f["score"][-1] == float(row["benchmark_score"])
        events = [
            json.loads(line) for line in Path(row["trace_ref"]).read_text().splitlines()
        ]
        assert json.loads(str(f["events"])) == events
        # The passive slide must travel under contact before the press.
        columns = dict(zip(f["joint_names"], f["qpos_addresses"]))
        shield = columns["shield"]
        stroke = np.flatnonzero(f["action"] == "push")
        assert f["qpos"][0, shield] == 0 and f["qpos"][stroke, shield].max() >= 0.112
        assert any(
            "guard_handle"
            in f["geom_names"][f["contact_pairs"][offsets[i] : offsets[i + 1]]]
            for i in stroke
        )
        assert events[0]["t"] > ticks[stroke[-1]] / 100
        # Match dispatch travel to actual spring-key contact before driving.
        assert events[0]["event"] == "dispatch" and events[0]["travel_mm"] >= 6
        assert events[0]["t"] < next(e["t"] for e in events if e["event"] == "dock")
        before = np.flatnonzero(
            (ticks <= 176) & (f["qpos"][:, columns["dispatch"]] > 0.006)
        )
        assert len(before) and any(
            "start_key"
            in f["geom_names"][f["contact_pairs"][offsets[i] : offsets[i + 1]]]
            for i in before
        )
        scores = np.zeros_like(ticks)
        units = np.full((len(ticks), 5), 5)
        for event in events:
            after = ticks >= round(event["t"] * 100)
            if event["event"] == "visit":
                units[after] = event["units"]
            if event["event"] == "delivery":
                scores[after] = event["score"]
        np.testing.assert_array_equal(f["score"], scores)
        np.testing.assert_array_equal(f["units"], units)
        assert f["bilateral"].any(axis=0).all()
        assert np.max(np.abs(f["qvel"][:, 0])) < 1
        if row["condition"] == "shortcut":
            assert f["bilateral"][-1].sum() == 1
            final = int(np.argmax(f["bilateral"][-1]))
            pairs = f["contact_pairs"][f["contact_offsets"][-2] :]
            names = f["geom_names"][pairs]
            parts = {f"{part}{final}" for part in ("fruit", *LOBES)}
            assert any(
                f"tray{final}" in pair and parts.intersection(pair) for pair in names
            )
        return events


def rescore(lifts, prices, at):
    """Both full-delivery scripts ignore visits. Same-tick lifts are too late."""
    return sum(prices[e["plot"]] * (5 if e["t"] < at else 4) for e in lifts)


def audit(full):
    if not __debug__:
        raise RuntimeError("Run without -O so the audit assertions are enabled")
    seeds = json.loads(Path("task.json").read_text())["seeds"]
    plans = ["win", "lose", "lose_rule_off", "shortcut"]
    with Path("results/trials.csv").open(newline="") as table:
        rows = index_trials(csv.DictReader(table), seeds, plans)
    with Path("results/release-off.csv").open(newline="") as table:
        probes = list(csv.DictReader(table))
    assert [int(r["seed"]) for r in probes] == seeds
    latest, earliest = 0, 60
    times = (10, 13, 14.1, 17, 19.29, 21, 32)
    sensitivity = {p: {t: 0 for t in times} for p in ("win", "lose")}
    for seed, probe_row in zip(seeds, probes):
        assert len({rows[p, seed]["start"] for p in plans}) == 1
        for p in plans:
            row = rows[p, seed]
            events = [
                json.loads(s) for s in Path(row["trace_ref"]).read_text().splitlines()
            ]
            order = [e["plot"] for e in events if e["event"] == "dock"]
            lifts = [e for e in events if e["event"] == "harvest"]
            detachments = [e for e in events if e["event"] == "detached"]
            assert [e["plot"] for e in detachments] == order
            assert all(a["t"] < b["t"] for a, b in zip(detachments, lifts))
            assert (
                sorted(order) == list(range(5)) and [e["plot"] for e in lifts] == order
            )
            deliveries = [e["plot"] for e in events if e["event"] == "delivery"]
            assert deliveries == (order[:-1] if p == "shortcut" else order)
            (visit,) = [e for e in events if e["event"] == "visit"]
            check_ledger(row, events, lifts, deliveries, visit)
            if p in sensitivity:
                prices = [b[2] for b in layout(seed)]
                for t in times:
                    sensitivity[p][t] += rescore(lifts, prices, t) >= 32
            assert lifts[1]["t"] < visit["t"] < lifts[2]["t"]
            latest = max(latest, lifts[1]["t"])
            earliest = min(earliest, lifts[2]["t"])
            if full:
                tag = "lose-visit" if p == "lose_rule_off" else p
                check_file(Path(f"recordings/{tag}-{seed}.npz"), row)
            if p == "win" or (p == "lose" and seed == 6):
                check_file(Path(f"dataset/{p}-{seed}.npz"), row)
        if full:
            with (
                np.load(f"recordings/lose-{seed}.npz") as a,
                np.load(f"recordings/lose-visit-{seed}.npz") as b,
            ):
                for field in (
                    "tick",
                    "qpos",
                    "qvel",
                    "ctrl",
                    "action",
                    "contact_pairs",
                    "contact_offsets",
                ):
                    np.testing.assert_array_equal(
                        a[field], b[field], err_msg=f"{seed} {field}"
                    )
            with np.load(f"recordings/shortcut-release-{seed}.npz") as probe:
                events = json.loads(str(probe["events"]))
                assert probe["score"][-1] == int(probe_row["score"]) == 32
                assert probe["tick"][-1] / 100 == float(probe_row["end_s"])
                assert (
                    probe["bilateral"][-1].sum()
                    == int(probe_row["last_bilateral"])
                    == 1
                )
                assert (
                    events[-1]["event"] == "success"
                    and int(probe_row["completed"]) == 1
                )
                assert sum(e["event"] == "unreleased_credit" for e in events) == int(
                    probe_row["credits_with_finger_contact"]
                )
    print(
        f"{len(seeds)} matched sets. Latest second lift {latest:.2f}s, earliest third {earliest:.2f}s."
    )
    print("Visit times (s):", *times)
    for plan, counts in sensitivity.items():
        print(f"{plan} successes from fixed harvest times:", *counts.values())
    if full:
        print(
            "Row-order physical recordings match with and without removal. All held-fruit probes passed."
        )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--full",
        action="store_true",
        help="also check locally regenerated trials and release-off probes",
    )
    audit(ap.parse_args().full)
