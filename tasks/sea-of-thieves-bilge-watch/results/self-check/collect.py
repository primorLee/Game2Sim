"""Summarize the full states written by run_trials.py with G2S_RECORD enabled."""
import csv
import hashlib
import json
from pathlib import Path
import sys


def digest(events):
    raw = json.dumps(events, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def receipts(events):
    """Read only the event stream. Rebuild the score without importing the judge."""
    fixed, tipped, delivered, released = set(), set(), set(), []
    for e in events:
        key = e["event"]
        if key in {"sealed", "tipped"}:
            assert e["hand_ms"] >= 18 and sum(e["impulse_Ns"][:3]) >= 0.04 - 2e-6
        if key == "sealed":
            assert e["station"] in {"near", "far"} - fixed
            assert e["held_ms"] >= 240 and e["mm"] >= 55 and e["loaded"] >= .024
            fixed.add(e["station"])
        if key == "tipped":
            assert e["batch"] in {1, 2, 3, 4} - tipped
            assert e["degrees"] >= 60 and e["loaded"] >= 18
            tipped.add(e["batch"])
        if key == "outboard":
            assert e["batch"] in tipped
            for k in e["ids"]:
                assert k not in delivered and k // 9 == e["batch"] - 1
                delivered.add(k)
        if key == "bail":
            assert e["retained"] == sum(k // 9 == e["batch"] - 1 for k in delivered)
        if key == "released":
            assert e["back_m"] >= .205
            released.append({"near": "N", "far": "F", "pail": "B"}[e["station"]])
        points = 20 * len(fixed) + 40 * len(delivered) // 36
        if key == "safe":
            assert len(fixed) == 2 and e["water"] <= 8
            points = 100
        assert e["points"] == points, e
    return len(fixed), len(tipped), len(delivered), "".join(released) or "-"


def read(p):
    import numpy as np

    with np.load(p, allow_pickle=False) as z:
        report = json.loads(str(z["report"]))
        events = report["events"]
        last = events[-1]
        fixed, tips, caught, order = receipts(events)
        assert last["event"] == report["notes"]
        assert last["t"] == report["seconds"]
        assert last["points"] == report["benchmark_score"] == z["points"][-1]
        assert int(report["completed"]) == report["source_score"] == int(last["event"] == "safe")
        assert bool(report["timed_out"]) == (last["event"] == "bell")
        assert int(z["caught"][-1]) == caught
        assert int(sum(z["sealed"][-1])) == fixed
        assert abs(float(z["water"][-1]) - last["water"]) < 3e-6
        assert len(z["rack"]) == round(500 * report["seconds"])
        rack = z["rack"]
        angle = round(float(rack[:, 2].max()), 4)
        near, far = (round(max(0., float(q)) * 1000, 3) for q in rack[:, :2].max(axis=0))
        first = next((e["t"] for e in events if e["event"] == "outboard"), "")
        return dict(robot=p.parts[-3], call=p.parts[-2], file=p.name,
                    seed=events[0]["seed"], end=last["event"], seconds=last["t"],
                    points=last["points"], water=last["water"], seals=fixed,
                    tips=tips, caught=caught, releases=order, first_receipt_s=first,
                    peak_deg=angle, near_mm=near, far_mm=far, events_sha256=digest(events),
                    sha256=hashlib.sha256(p.read_bytes()).hexdigest())


def main():
    files = sorted(Path(sys.argv[1]).glob("*/*/*.npz"))
    if not files:
        raise SystemExit("Expected robot/call/trial.npz below the supplied path")
    out = None
    for p in files:
        try:
            row = read(p)
        except Exception:
            print(p, file=sys.stderr)
            raise
        if out is None:
            out = csv.DictWriter(sys.stdout, fieldnames=list(row), lineterminator="\n")
            out.writeheader()
        out.writerow(row)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions for receipt checks")
    main()
