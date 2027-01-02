"""Repeat the trial table, controls and calibration with separate CPU Isaac processes.

Run this on the simulation host with the original table, its code and recordings
present. The replay stage compares each gzip in addition to the runner's own
row and event comparison. The other two stages are independent.
"""

import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from analysis.audit import OUT, ROOT, TASK, check, file_name
from env.calibrate_robot import CASES

RECORDS = ROOT / "recordings"
RUNNER = ROOT.parents[1] / "skills" / "game2sim" / "scripts" / "run_trials.py"


def invoke(name, *args):
    log = RECORDS / f"{name}.log"
    with log.open("wb") as f:
        process = subprocess.run(
            [sys.executable, *args],
            cwd=ROOT,
            stdout=f,
            stderr=subprocess.STDOUT,
            check=False,
        )
    text = log.read_text(encoding="utf-8", errors="replace")
    check(process.returncode == 0, f"{name} failed\n{text[-2000:]}")
    print(f"{name} passed", flush=True)
    return text


def fingerprint(key):
    path = RECORDS / file_name(*key)
    return hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_mtime_ns


def replay(pool, workers):
    with (OUT / "trials.csv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    keys = [(r["condition"], int(r["seed"])) for r in rows]
    check(len(keys) == len(set(keys)) == 68, "expected all 68 recordings")
    before = {key: fingerprint(key) for key in keys}
    reference = RECORDS / "before-replay.json"
    reference.write_text(
        json.dumps({file_name(*k): v[0] for k, v in before.items()}, indent=2) + "\n"
    )

    def compare(i):
        part = f"{i}/{workers}"
        text = invoke(f"replay-{i}", RUNNER, ROOT, "--replay", "--part", part)
        matched = re.findall(
            r"^\s*(\w+)\s+seed\s+(\d+)\s+the same$", text, re.MULTILINE
        )
        check(
            f"All {len(matched)} trials came out the same." in text,
            f"missing replay summary {part}",
        )
        return {(condition, int(seed)): part for condition, seed in matched}

    shares = {}
    for subset in pool.map(compare, range(1, workers + 1)):
        check(not (shares.keys() & subset.keys()), "duplicate part")
        shares.update(subset)
    check(shares.keys() == set(keys), "replay missing rows")
    receipts = []
    for key in keys:
        old, timestamp = before[key]
        new, updated = fingerprint(key)
        check(
            old == new and updated != timestamp, f"missing or changed recording {key}"
        )
        receipts.append((*key, shares[key], 1, 1, new))
    with (OUT / "replay.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            ("condition", "seed", "part", "same_row_and_events", "same_bytes", "sha256")
        )
        writer.writerows(receipts)
    (OUT / "games").mkdir(exist_ok=True)
    for key in ("win", "lose"):
        shutil.copyfile(RECORDS / file_name(key, 0), OUT / "games" / f"{key}-0.json.gz")
    print(
        f"{len(keys)}/{len(keys)} fresh, byte-identical recordings and identical event streams.",
        flush=True,
    )


def controls(pool):
    def run(seed):
        invoke(
            f"bypass-{seed}",
            RUNNER,
            ROOT,
            "--try",
            "cross_goo_bypass",
            "--off",
            "goo_fatal",
            "--seeds",
            str(seed),
        )
        invoke(f"idle-{seed}", RUNNER, ROOT, "--try", "nothing", "--seeds", str(seed))

    list(pool.map(run, TASK["seeds"]))


def probes(pool):
    jobs = [(case, dt, 0) for dt in (0.005, 0.0025) for case in (*CASES, "bench")]
    jobs += [("reset", dt, 1) for dt in (0.005, 0.0025)]
    # Start the long carry tests first so neither becomes a final serial stage.
    jobs.sort(key=lambda job: (job[0] != "mechanisms", job[1]))

    def probe(job):
        case, dt, repeat = job
        label = f"probe-{case}-{dt}-{repeat}"
        path = RECORDS / (label + ".json")
        invoke(
            label,
            "-m",
            "env.calibrate_robot",
            "--case",
            case,
            "--dt",
            str(dt),
            "--seed",
            "20",
            "--out",
            path,
        )
        result = json.loads(path.read_text())
        check(result["passed"] and result["case"] == case and result["dt"] == dt, label)
        return result

    data = list(pool.map(probe, jobs))
    results = {(r["case"], r["dt"]): r for r in data}
    for dt in (0.005, 0.0025):
        starts = [r["start"] for r in data if r["case"] == "reset" and r["dt"] == dt]
        check(
            len(starts) == 2 and starts[0] == starts[1] == results["idle", dt]["start"],
            "repeated reset diverged",
        )
        results["reset", dt]["equal_fresh_starts"] = True
    for r in results.values():
        r.pop("start", None)
    order = sorted(results.values(), key=lambda r: (-r["dt"], r["case"]))
    (OUT / "calibration.json").write_text(
        json.dumps(order, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("replay", "controls", "probes"))
    parser.add_argument("--workers", type=int, default=1, choices=range(1, 9))
    options = parser.parse_args()
    RECORDS.mkdir(exist_ok=True)
    with ThreadPoolExecutor(options.workers) as pool:
        if options.stage == "replay":
            replay(pool, options.workers)
        elif options.stage == "controls":
            controls(pool)
        else:
            probes(pool)
