"""Cross-check every official recording against its CSV row and event trace.

Run on files in recordings/, or use --archives downloads to read both released ZIPs.
This never unpickles objects, extracts ZIP members or changes any recorded trial.
"""

import argparse
import csv
import io
import json
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
CARD = json.loads((ROOT / "task.json").read_text(encoding="utf-8"))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def arrays(row, folder):
    tag = row["plan"]
    if row["condition"] == "lose_rule_off":
        tag += "-" + CARD["tested_rule"]
    name = f"{tag}-{row['seed']}.npz"
    if folder is None:
        src = ROOT / "recordings" / name
    else:
        kind = "evaluation" if int(row["seed"]) in CARD["seeds"] else "heldout"
        with zipfile.ZipFile(folder / (kind + ".zip")) as pack:
            src = io.BytesIO(pack.read(name))
    with np.load(src, allow_pickle=False) as f:
        info = json.loads(str(f["info"]))
        require(info["seed"] == int(row["seed"]) and info["condition"] == tag, "file identity")
        return info, {k: f[k] for k in f.files if k != "info"}


def inspect(row, info, a):
    path = ROOT / row["trace_ref"]
    events = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    require(events == info["events"], "events differ")
    require(info["hz"] == 20 and info["version"] == 2, "unsupported recording")
    for key in ("completed", "timed_out"):
        require(int(info[key]) == int(row[key]), key + " differs")
    t = a["t"].astype(float)
    n = len(t)
    require(t[0] == 0 and abs(t[-1] - float(row["seconds"])) < 0.0001, "start or end")
    require(
        np.all(np.diff(t) > 0)
        and np.allclose(t[:-1], np.arange(n - 1) / 20, atol=0.00001, rtol=0)
        and t[-1] - t[-2] < 0.0501,
        "recording cadence",
    )
    for key, values in a.items():
        require(np.isfinite(values).all(), key + " not finite")
        if key not in ("contact_offsets", "contacts"):
            require(len(values) == n, key + " frame count")
    require(
        a["cameras"].shape == (n, 3, 10) and list(info["views"]) == ["player", "robot", "wrist"],
        "cameras",
    )
    require(a["actions"].max() < len(info["actions"]), "action code")
    require(a["ctrl"].shape == (n, 8), "control length")
    require(np.allclose(np.linalg.norm(a["xquat"], axis=-1), 1.0, atol=1e-5), "body rotations")
    shape = info["setup"]
    size = len(shape["stock"])
    start = 9 + len(shape["buttons"])
    q = a["qpos"][:, start:].reshape(n, size, 7)
    objects = a["xpos"][:, -size:]
    require(np.allclose(q[:, :, :3], objects, atol=1e-6), "free joints and bodies disagree")
    require(np.allclose(q[:, :, 3:], a["xquat"][:, -size:], atol=1e-6), "rotation and bodies disagree")
    contacts = a["contacts"]
    offsets = a["contact_offsets"]
    require(
        len(offsets) == n + 1
        and offsets[0] == 0
        and offsets[-1] == len(contacts)
        and np.all(np.diff(offsets) >= 0),
        "contact offsets",
    )
    require(contacts.min() >= 0 and contacts.max() < len(info["geoms"]), "geometry index")
    arm = [i for i, name in enumerate(info["geoms"]) if name.startswith(("link", "hand"))]
    touches = np.isin(contacts, arm).any(axis=1)
    hand_frames = np.count_nonzero(np.diff(np.r_[0, touches.cumsum()][offsets]))
    held = np.zeros_like(a["held"])
    score = np.zeros(n)
    previous = 0
    for event in events:
        require(previous <= event["t"] <= t[-1] + 0.0001, "event outside recording")
        previous = event["t"]
        j = np.searchsorted(t, previous - 0.0001)
        score[j:] = event["score"]
        if event["event"] in ("grasp", "release"):
            held[j:, event["item"]] = event["event"] == "grasp"
        if event["event"] in ("bell", "cooking", "incomplete_start"):
            require(event["stroke_mm"] >= 6, "short stroke")
    require(np.array_equal(held, a["held"]), "grasp state")
    require(np.array_equal(score, a["score"]) and score[-1] == float(row["source_score"]), "score")
    dist = np.linalg.norm(np.diff(objects, axis=0), axis=2)
    ratio = np.abs(a["qvel"][:, :7]) / np.array([2.175] * 4 + [2.61] * 3)
    return dict(
        seed=row["seed"],
        condition=row["condition"],
        frames=n,
        seconds=row["seconds"],
        score=row["source_score"],
        events=len(events),
        grasps=sum(e["event"] == "grasp" for e in events),
        lifts=sum(e["event"] == "lifted" for e in events),
        placements=sum(e["event"] == "placed" for e in events),
        presses=sum(e["event"] in ("bell", "cooking", "incomplete_start") for e in events),
        contact_pairs=len(contacts),
        link_or_palm_contact_frames=hand_frames,
        peak_joint_speed_ratio=round(float(ratio.max()), 5),
        greatest_object_step_mm=round(float(dist.max()) * 1000, 3),
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--archives", type=Path)
    ap.add_argument("--out", type=Path, help="optional per-recording CSV")
    args = ap.parse_args()
    with (ROOT / "results/trials.csv").open(encoding="utf-8") as file:
        rows = sorted(csv.DictReader(file), key=lambda r: (int(r["seed"]), r["condition"]))
    summary = []
    seed, setup, loss = None, None, None
    unchanged = 0
    for row in rows:
        name = row["condition"] + "-" + row["seed"]
        try:
            info, a = arrays(row, args.archives)
            if row["seed"] != seed:
                seed, setup, loss = row["seed"], info["setup"], None
            require(info["setup"] == setup, "unpaired reset")
            entry = inspect(row, info, a)
            if row["condition"] == "lose":
                loss = a
            if row["condition"] == "lose_rule_off":
                require(loss is not None, "no corresponding loss")
                # Rule ablation can alter scores and dish events, never the executed motions.
                for k in a:
                    if k != "score":
                        require(np.array_equal(a[k], loss[k]), "different physical trace in " + k)
                unchanged += 1
            summary.append(entry)
        except (OSError, ValueError, KeyError) as exc:
            raise ValueError(f"{name} · {exc}") from exc
    require(unchanged == len(CARD["seeds"]), "missing loss / ablation pairs")
    print(f"{len(summary)} validated recordings, {unchanged} identical loss / ablation trajectories")
    print("Frames with arm-link or palm contact", sum(r["link_or_palm_contact_frames"] for r in summary))
    print("Peak sampled joint speed / limit", max(r["peak_joint_speed_ratio"] for r in summary))
    print("Largest sampled object step (mm)", max(r["greatest_object_step_mm"] for r in summary))
    if args.out:
        with args.out.open("w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=list(summary[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(summary)


if __name__ == "__main__":
    main()
