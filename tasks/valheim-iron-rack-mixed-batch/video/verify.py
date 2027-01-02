"""Check every frame's clock, action and entire HUD against the table + recording."""

import argparse
import sys
from pathlib import Path

from make import load_trial, markers
from pairview.movie import save
from pairview.review import inspect
from pairview.timing import check, digest, load, need, rows


def compare(root, folder, decode=True):
    sys.path.insert(0, str(root))
    spec = load(folder / "trial.json")
    plan = spec["plan"]
    seed = spec["seed"]
    t, row, sha = load_trial(root, plan, seed)
    need(spec["trial"] == f"{row['task_id']}/{plan}/{seed}", "Wrong task directory")
    need(sha == spec["source_sha256"], "The movie was made from another recording")
    need(spec["robot"] == t.meta["views"]["wrist"], "Wrong view")
    need(spec["model"] == t.meta["robot"], "Wrong robot")
    need(spec["events"] == markers(t), "Event markers do not match the trial")
    need(spec["end"] == int(t.ticks[-1]), "End tick")
    p = rows(folder / "player.jsonl")
    r = rows(folder / "robot.jsonl")
    timeline = check(spec, p, r, selected=True)
    edit = load(folder / "edit.json")
    need(edit["complete"] and edit["live"] == len(timeline), "Final movie required")
    need(edit["hold"] == spec["hold"] and edit["fps"] == spec["fps"], "Wrong presentation time")
    arm = rows(folder / "frames.jsonl")
    need(len(arm) == edit["frames"] == len(timeline) + edit["hold"], "Wrong frame count")
    changes = []
    fps = spec["fps"]
    prev = None
    for i, line in enumerate(arm):
        j = min(i, len(timeline) - 1)
        cut = timeline[j]
        h = t.hud[cut.frame]
        phase = t.phase(cut.frame)
        need(h == p[j]["hud"], f"HUD changed at {i}")
        need(round(h["clock"] * spec["hz"]) == cut.tick == line["tick"], "Clock mismatch")
        need(round(h["remaining"] * spec["hz"]) == spec["limit"] - cut.tick, "Wrong countdown")
        need(
            cut.frame == line["source"] and i == line["index"] and cut.speed == line["speed"],
            "Bad cut",
        )
        for track in (p[j], r[j], line):
            need(
                (track["score"], track["points"], track["phase"])
                == (h["score"], h["benchmark"], phase),
                f"Displayed result or action changed at output frame {i}",
            )
        current = (line["score"], line["points"], h["reason"])
        if current != prev:
            changes.append(
                dict(
                    seconds=i / fps,
                    frame=i,
                    sim_s=h["clock"],
                    score=line["score"],
                    points=line["points"],
                    reason=h["reason"],
                    phase=phase,
                )
            )
        prev = current
    need(
        (float(row["source_score"]), float(row["benchmark_score"]), row["notes"])
        == (spec["final_score"], spec["final_points"], spec["result"])
        == prev,
        "Ending differs from table",
    )
    if decode:
        measured = inspect(folder)
    else:
        measured = load(folder / "audit.json")
        need(
            measured["sha256"] == digest(folder / "film.mp4"), "Movie changed since inspection"
        )
    need(
        measured["frames"] == len(arm)
        and measured["pixels_checked"]
        and not measured["preview"],
        "Incomplete pixel audit",
    )
    report = dict(
        **measured, recording_sha256=sha, code=row["code"], start=row["start"], changes=changes
    )
    save(folder / "verified.json", report)
    print(f"{spec['trial']}: {len(arm)} frames match. Ending {prev}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--reuse-audit", action="store_true", help="Reuse a matching local decode report"
    )
    args = parser.parse_args()
    compare(Path(__file__).resolve().parents[1], args.folder, not args.reuse_audit)
