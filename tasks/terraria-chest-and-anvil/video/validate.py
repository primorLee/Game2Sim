"""Check the timeline, trial table, H.264 metadata and 24 decoded frame pairs."""

import argparse
import csv
import gzip
import itertools
import json
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from compose import H, W, compose
from PIL import Image
from timeline import FPS, timeline

ROOT = Path(__file__).resolve().parents[1]


def audit_timeline(trial, plan, queue):
    frames = trial["frames"]
    assert queue == json.loads(json.dumps(timeline(trial, plan)))
    assert queue[0]["index"] == 0 and queue[-1]["index"] == len(frames) - 1
    steps = {job["index"]: job["speed"] for job in queue}
    for x, y in itertools.pairwise(queue):
        assert x["speed"] in (1, 5, 10)
        assert x["index"] + x["speed"] == y["index"]
    with (ROOT / "results/trials.csv").open(newline="") as f:
        row = next(
            r
            for r in csv.DictReader(f)
            if int(r["seed"]) == trial["seed"] and r["condition"] == plan
        )
    events = [
        json.loads(line)
        for line in (ROOT / row["trace_ref"]).read_text().splitlines()
        if line
    ]
    assert trial["events"] == events
    assert events[-1]["t"] == float(row["seconds"])
    assert 0 <= events[-1]["t"] - frames[-1]["t"] < 1 / FPS
    assert frames[-1]["score"] == float(row["source_score"])
    assert frames[-1]["benchmark_score"] == float(row["benchmark_score"])
    for event in events:
        if event["event"] in {"reset", "end", "placed"}:
            continue
        i = round(event["t"] * FPS) - 1
        assert all(steps.get(j) == 1 for j in range(max(0, i - 2 * FPS), i + 1))
    return row


def verify_video(filename, trial, plan, folder, queue):
    total = len(queue) + FPS * 3
    count, duration = imageio_ffmpeg.count_frames_and_secs(str(filename))
    assert count == total and abs(duration - total / FPS) < 0.051 and duration <= 300
    sample = np.rint(np.linspace(0, total - 1, 24)).astype(int).tolist()
    extract = "+".join(f"eq(n\\,{i})" for i in sample)
    decoder = imageio_ffmpeg.read_frames(
        str(filename),
        output_params=["-vf", "select=" + extract, "-fps_mode", "passthrough"],
    )
    info = next(decoder)
    assert info["fps"] == FPS and info["size"] == (W, H) and info["codec"] == "h264"
    sheet = Image.new("RGB", (1600, 1350))
    errors = []
    for n, (data, j) in enumerate(zip(decoder, sample, strict=True)):
        decoded = Image.frombytes("RGB", (W, H), data)
        sheet.paste(
            decoded.resize((400, 225), Image.Resampling.LANCZOS),
            ((n % 4) * 400, (n // 4) * 225),
        )
        idx = min(j, len(queue) - 1)
        job = queue[idx]
        pair = folder / "frames"
        view = compose(
            trial["frames"][job["index"]],
            job["speed"],
            pair / f"m{idx:05}.png",
            pair / f"h{idx:05}.png",
            trial,
            plan,
            j >= len(queue),
        )
        delta = np.abs(
            np.asarray(view, dtype=np.int16) - np.asarray(decoded, dtype=np.int16)
        )
        # Test the header, camera inset, scene and numerical overlay separately.
        for region in [
            delta[:115, :580],
            delta[28:262, 1153:1569],
            delta[260:700],
            delta[718:],
        ]:
            errors.append(float(region.mean()))
    assert len(errors) == 96 and max(errors) < 14, max(errors)
    sheet.save(folder / "contact.png")
    return {
        "frames": count,
        "fps": FPS,
        "seconds": total / FPS,
        "samples": sample,
        "worst_mean_channel_error_8bit": round(max(errors), 3),
    }


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("recording", type=Path)
    p.add_argument("plan", choices=("win", "lose"))
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    with gzip.open(a.recording, "rt") as stream:
        trial = json.load(stream)
    queue = json.loads((a.folder / "queue.json").read_text())
    row = audit_timeline(trial, a.plan, queue)
    report = verify_video(a.output, trial, a.plan, a.folder, queue)
    print(
        json.dumps(
            {
                "file": a.output.name,
                "condition": row["condition"],
                "seed": trial["seed"],
                "score": float(row["source_score"]),
                "benchmark": float(row["benchmark_score"]),
                **report,
            },
            indent=2,
        )
    )
