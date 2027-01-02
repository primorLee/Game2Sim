"""From each task, run with the film directory as argv[1] and FW_REAL set to the assets.

Needs Pillow, NumPy and OpenCV. Times are encoded seconds, including the end hold.
Every frame is compared to its expected score strip and two pre-encode luma grids.
"""
import gzip
import hashlib
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path.cwd()))
from env.hud import scorebar
from env.recording import read
from env.render import Track
from env.shots import Edit

cv.setNumThreads(1)


def scan(plan):
    file = Path(sys.argv[1]) / (plan + ".mp4")
    manifest = json.loads(Path("results/release.json").read_text())
    digest = next(f["sha256"] for f in manifest["files"] if f["path"] == file.name)
    assert hashlib.sha256(file.read_bytes()).hexdigest() == digest
    track = Track(read(Path("results/games") / (plan + "-0.json.gz")))
    edit = Edit(track)
    stream = cv.VideoCapture(str(file), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 2])
    assert stream.get(cv.CAP_PROP_FPS) == 24
    times = list(edit.times(24)) + [(track.end, 1)] * 48
    with gzip.open(f"results/{plan}-eyes.gz") as f:
        grids = np.frombuffer(f.read(), np.uint8).reshape(len(times), 2, 6, 12)
    stats = []
    for i, (t, rate) in enumerate(times):
        ok, bgr = stream.read()
        assert ok and bgr.shape == (720, 1280, 3)
        img = Image.fromarray(cv.cvtColor(bgr, cv.COLOR_BGR2RGB)).convert("L")
        expected = Image.new("RGB", (1280, 72))
        scorebar(ImageDraw.Draw(expected), track.sample(t)["hud"], track, rate)
        hud = np.asarray(img.crop((0, 0, 1280, 72)), float)
        errors = [abs(hud - np.asarray(expected.convert("L"))).mean()]
        scene = np.asarray(img.crop((0, 72, 896, 650)))
        signal = [scene.mean(), scene.std()]
        for k, y in enumerate((100, 312)):
            inset = img.crop((900, y, 1280, y + 180))
            grid = np.asarray(inset.resize((12, 6), Image.Resampling.BOX), float)
            errors.append(abs(grid - grids[i, k]).mean())
            pixels = np.asarray(inset)
            signal.extend([pixels.mean(), pixels.std()])
        stats.append(errors + signal)
    assert not stream.read()[0]
    stream.release()
    data = np.array(stats)
    return dict(task=Path.cwd().name, film=plan, frames=len(stats), fps=24,
                shots=len(edit.cuts), seconds=round(len(times) / 24, 5),
                max_mae_hud_fire_water=data[:, :3].max(0).round(4).tolist(),
                min_mean_main_fire_water=data[:, 3::2].min(0).round(3).tolist(),
                min_mean_at_s=(data[:, 3::2].argmin(0) / 24).round(3).tolist(),
                min_std_main_fire_water=data[:, 4::2].min(0).round(3).tolist())


if __name__ == "__main__":
    for name in ("win", "lose"):
        print(json.dumps(scan(name)), flush=True)
