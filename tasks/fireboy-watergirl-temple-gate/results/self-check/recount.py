"""Item 1. Read task files and the URL check receipts. No simulator or web access."""
import csv
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIRST = HERE.parents[1]
SIBLINGS = ("", "-kinova-jaco2", "-kuka-allegro")


def table(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def trace(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def actions(events):
    counts, pending = Counter(), Counter()
    for e in events:
        if e["event"] != "skill":
            continue
        verb, _, target = e["action"].partition(" ")
        if verb in {"grasp", "deposit"} or (verb == "hold" and target.endswith("_exit")):
            continue
        if verb in {"press", "hold"}:
            key = (e["robot"], target)
            if verb == "press":
                pending[key] += 1
            else:
                assert pending[key] > 0
                pending[key] -= 1
                counts["press & hold"] += 1
        else:
            counts[verb] += 1
    assert not +pending
    return counts


def recount(folder, receipts):
    task = json.loads((folder / "task.json").read_text())
    seeds = set(task["seeds"])
    assert len(seeds) == len(task["seeds"])
    results = folder / "results"
    rows = table(results / "trials.csv")
    pairs = {(r["condition"], int(r["seed"])) for r in rows}
    assert len(pairs) == len(rows)
    required = {(c, s) for c in (*task["plans"], "lose_rule_off") for s in seeds}
    assert required <= pairs
    assert len({r["trace_ref"] for r in rows}) == len(rows)
    assert all((folder / r["trace_ref"]).is_file() for r in rows)
    print(task["id"], "seeds", sorted(seeds), "rows", len(rows), "extra", sorted(pairs - required))
    print("versions", sorted({(r["commit"], r["code"]) for r in rows}))

    wins = [r for r in rows if r["condition"] == "win"]
    coverage = Counter()
    for row in wins:
        events = trace(folder / row["trace_ref"])
        changes = [b for a, b in zip(events, events[1:]) if b["milestones"] > a["milestones"]]
        assert [e["milestones"] for e in changes] == list(range(1, events[-1]["milestones"] + 1))
        assert events[-1]["event"] == "completed" and row["completed"] == "1"
        coverage[(len(changes), len(actions(events)))] += 1
        if int(row["seed"]) == 0:
            print("seed 0", Counter(e["event"] for e in changes), actions(events))
    print("(milestones, action kinds) across wins", coverage)

    release = json.loads((results / "release.json").read_text())
    base = f"https://huggingface.co/datasets/{release['dataset']}/resolve/{release['revision']}/"
    if release.get("subdirectory"):
        base += release["subdirectory"] + "/"
    files = {f["path"]: f for f in release["files"]}
    assert {base + p for p in files} == {u for u in receipts if u.startswith(base)}
    recordings = {f"recordings/{task['plans']['win']}-{s}.json.gz" for s in seeds}
    assert recordings == {p for p in files if p.endswith(".json.gz")}
    print("public files", Counter(Path(p).suffix for p in files))

    data = (results / "games/win-0.json.gz").read_bytes()
    name = f"recordings/{task['plans']['win']}-0.json.gz"
    digest = hashlib.sha256(data).hexdigest()
    assert digest == files[name]["sha256"] == receipts[base + name]["download_sha256"]
    game = json.loads(gzip.decompress(data))
    assert game["plan"] == task["plans"]["win"] and game["seed"] == 0
    assert game["report"]["events"] == trace(results / "traces/win-0-0.jsonl")
    n, m, p = len(game["joints"]), len(game["objects"]), len(game["contact_columns"])
    for f in game["frames"]:
        assert all(len(f[k]) == len(game["robots"]) for k in ("q", "dq", "targets", "actions"))
        assert all(len(v) == n for k in ("q", "dq") for v in f[k])
        for key, width in (("contacts", p), ("bodies", 7), ("velocities", 6)):
            assert len(f[key]) == m and all(len(v) == width for v in f[key])
        assert "score" in f["hud"] and "milestones" in f["hud"]
    print("frames, joints, bodies, channels, events", len(game["frames"]), n, m, p,
          len(game["report"]["events"]))
    # Four mobile base/lift axes precede the arm. Exclude all fingers.
    arm = tuple(game["joints"][4:11])
    print("arm", arm)
    return len(rows), arm


if __name__ == "__main__":
    observations = table(HERE / "urls.csv")
    receipts = {r["url"]: r for r in observations}
    assert len(receipts) == len(observations)
    assert all(r["final_http"] == "200" for r in observations)
    sizes, arms = zip(*(recount(FIRST.with_name(FIRST.name + s), receipts) for s in SIBLINGS))
    print("distinct arms", len(set(arms)), "rows", sum(sizes), "public URLs", len(receipts))
