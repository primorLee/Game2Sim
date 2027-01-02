"""Cross-check the recordings, event order and all reported scores. Only standard Python."""
import argparse
import csv
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def check(row, archive):
    plan, seed = row["plan"], row["seed"]
    suffix = "-exact_amount" if row["condition"] == "lose_rule_off" else ""
    path = ROOT / archive / f"{plan}-{seed}{suffix}.json.gz"
    with gzip.open(path, "rt") as source:
        run = json.load(source)
    trace = [json.loads(s) for s in (ROOT / row["trace_ref"]).read_text().splitlines()]
    assert trace == run["events"], path
    frames = run["frames"]
    assert frames[0]["t"] == 0 and frames[-1]["t"] == float(row["seconds"]), path
    assert all(0 < b["t"] - a["t"] <= .05001 for a, b in zip(frames, frames[1:])), path
    assert all(len(f["q"]) == 59 and len(f["v"]) == 53 and len(f["ctrl"]) == 5
               and f["contacts"] and f["action"] for f in frames), path
    assert frames[-1]["score"] == float(row["source_score"]) == trace[-1]["score"], path
    assert frames[-1]["events"] == len(trace), path
    count = lambda kind: sum(e["event"] == kind for e in trace)
    assert float(row["benchmark_score"]) == (count("scan") + count("paid")) * 12.5, path
    assert count("paid") * 5 == trace[-1]["score"], path
    assert (count("paid") == 2) == bool(int(row["completed"])), path
    assert count("benchmark_timeout") == int(row["timed_out"]), path
    if plan == "win":
        for event in ("lift", "scan", "pack"):
            assert [e["item"] for e in trace if e["event"] == event] == list(range(6)), path
        assert count("press") == 8 and count("paid") == 2, path
        assert trace[-1]["revenue"] == sum(run["start"]["prices"]), path
    if row["condition"] == "lose":
        assert count("amount_rejected") == 1 and count("paid") == 1, path
    if plan == "shortcut":
        assert count("missing_scan") == 1 and count("scan") == 0, path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="after full replay, check all local files")
    args = parser.parse_args()
    with (ROOT / "results/trials.csv").open(encoding="utf8") as src:
        rows = list(csv.DictReader(src))
    if not args.all:
        seeds = json.loads((ROOT / "task.json").read_text())["seeds"]
        rows = [r for r in rows if r["condition"] == "win" and int(r["seed"]) in seeds]
        assert len(rows) == len(seeds)
    for row in rows:
        check(row, "recordings" if args.all else "media/runs")
    print(f"{len(rows)} recordings agree with the trial table and traces.")
