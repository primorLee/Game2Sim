"""Encode synchronized game and onboard views with measured trial telemetry.

Run on the rendered folder after capture.py --movie. Requires NumPy, Pillow,
FFmpeg with libx264, and the DejaVu Sans and DejaVu Sans Mono fonts.
"""

import argparse
import json
from pathlib import Path
import subprocess
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
import numpy as np

PAPER = "#F5F6F2"
MUTED = "#B5C5C9"
DARK = "#101A23"
LINE = "#34434B"
MINT = "#68F6CA"
GOLD = "#FFCF74"
RED = "#FF8979"
BLUE = "#8FDBFF"
VIOLET = "#CFACFF"
WIDTH = 1280
HEIGHT = 720


@lru_cache(maxsize=32)
def font(size, bold=False, mono=False):
    return ImageFont.truetype(
        "DejaVuSans" + ("Mono" if mono else "") + ("-Bold" if bold else "") + ".ttf", size
    )


class Frame:
    def __init__(self, folder, index, plan):
        self.index = index
        self.folder = folder
        # Cut between the same simulated instant on all cameras.
        t = index / FPS
        broad = t < (0.65 if plan == "slip" else 2.2)
        bench = plan != "slip" and (t < 5.0 or 19.5 <= t < 23.2 or 38 <= t < 41.0)
        self.camera = "wide" if broad else "bench" if bench else "player"
        self.image = self.view(self.camera)
        if self.image.size != (WIDTH, HEIGHT):
            raise ValueError("Expected 1280 by 720 player image")
        self.d = ImageDraw.Draw(self.image, "RGBA")

    def view(self, key):
        with Image.open(self.folder / f"{key}-{self.index:04d}.jpg") as i:
            return i.convert("RGB")

    def panel(self, x, y, w, h, alpha="eb", radius=10):
        self.d.rounded_rectangle(
            (x, y, x + w, y + h), radius, fill=DARK + alpha, outline="#FFFFFF26", width=1
        )

    def text(self, x, y, label, size=17, color=PAPER, bold=False, mono=False, anchor="lm"):
        self.d.text((x, y), str(label), fill=color, font=font(size, bold, mono), anchor=anchor)

    def bar(self, x, y, w, h, value, color):
        self.d.rounded_rectangle((x, y, x + w, y + h), radius=h // 2, fill=LINE)
        n = int(w * np.clip(value, 0, 1))
        if n:
            self.d.rounded_rectangle((x, y, x + n, y + h), radius=h // 2, fill=color)

    def pip(self, camera, x, y, width, title):
        h = width * 9 // 16
        self.panel(x, y, width + 12, h + 38, "fc", 8)
        self.image.paste(
            self.view(camera).resize((width, h), Image.Resampling.LANCZOS), (x + 6, y + 6)
        )
        self.d.ellipse((x + 13, y + h + 19, x + 20, y + h + 26), fill=MINT)
        self.text(x + 30, y + h + 22, title, 13, MUTED, True)
        self.text(x + width - 2, y + h + 22, "RGB", 13, MINT, True, True, anchor="rm")

    def head(self, title, subtitle, plan, seed, score, t, duration, accent):
        self.panel(20, 17, 398, 88)
        self.d.rounded_rectangle((35, 31, 39, 88), radius=2, fill=accent)
        self.text(54, 45, title, 24, PAPER, True)
        self.text(54, 78, subtitle, 16, accent, True)
        self.panel(436, 17, 394, 88)
        for x, k, v in [
            (454, "PLAN", plan.upper()),
            (548, "SEED", str(seed)),
            (644, "SPEED", "1.0×"),
            (741, "SCORE", str(score)),
        ]:
            self.text(x, 43, k, 13, MUTED, True)
            self.text(x, 76, v, 23, PAPER, True, True)
        self.bar(0, HEIGHT - 5, WIDTH, 5, t / duration, accent)


FPS = 20
FOOD = {
    "monster": "Monster meat",
    "meat": "Meat",
    "pumpkin": "Pumpkin",
    "carrot": "Carrot",
    "berries": "Berries",
}


def sample_indices(data):
    rows = np.flatnonzero(data["step"] % 25 == 0).tolist()
    if rows[-1] != len(data["step"]) - 1:
        rows.append(len(data["step"]) - 1)
    return rows


def draw(frame, d, r, plan, seed, k):
    t = float(d["step"][k]) * 0.002
    final = k == len(d["step"]) - 1
    events = [e for e in r["events"] if e["t"] <= t + 1e-6]
    stored = {e["item"]: e["slot"] for e in events if e["event"] == "stored"}
    lifted = {e["item"] for e in events if e["event"] == "lift"} - set(stored)
    score = r["benchmark_score"] if final else 0
    stress = plan == "slip"
    subtitle = (
        "Reduce grip force at height"
        if stress
        else "Rank by " + ("remaining days" if plan == "win" else "freshness percent")
    )
    if frame.camera == "wide":
        frame.panel(20, 17, 353, 80)
        frame.text(39, 43, "COLD STORAGE", 21, PAPER, True)
        frame.text(39, 74, subtitle, 16, GOLD, True)
        frame.panel(985, 17, 275, 80)
        frame.text(1004, 43, "IIWA 14   /   " + plan.upper(), 17, PAPER, True)
        frame.text(1004, 74, f"Seed {seed}    {t:05.2f} s", 15, MUTED, False, True)
        frame.bar(0, HEIGHT - 5, WIDTH, 5, t / r["seconds"], GOLD)
        return
    frame.head("COLD STORAGE", subtitle, plan, seed, score, t, r["seconds"], GOLD)
    frame.pip("wrist", 926, 17, 320, "IIWA 14   /   WRIST")
    frame.panel(20, 114, 280, 104)
    frame.text(35, 137, "GRIP TEST" if stress else "DEPARTURE", 13, MUTED, True)
    frame.text(283, 137, f"{t:05.2f} s", 16, PAPER, False, True, "rm")
    if stress:
        first = next(iter(r["start"]["percent"]))
        z = d["food"][k, list(d["food_names"]).index(first), 2]
        frame.text(35, 168, f"{1000 * z:.1f} mm center height", 18, PAPER, True)
        frame.text(35, 199, "Close at 6 N, then 0.06 N", 15, GOLD, True)
        if z < 0.05 and first in lifted:
            lifted.remove(first)
    else:
        frame.text(35, 168, f"{len(stored)} of 5 packed", 20, PAPER, True)
        frame.text(35, 199, "Salt  ×0.25", 15, GOLD, True)
        frame.text(160, 199, "Ice  ×0.50", 15, BLUE, True)
    frame.panel(926, 243, 332, 101)
    clamp = d["touch"][k].sum(axis=0)
    slide = d["rail"][max(0, int(d["step"][k]) - 1), 0]
    if not d["step"][k]:
        slide = 0.0
    frame.text(942, 320, "Lid travel", 14, MUTED, True)
    frame.text(1241, 320, f"{max(0, slide * 1000):.1f} mm", 15, GOLD, False, True, "rm")
    frame.text(942, 264, "Finger force", 14, MUTED, True)
    frame.text(1241, 264, f"{clamp[0]:.1f} / {clamp[1]:.1f} N", 15, PAPER, False, True, "rm")
    mm = max(0.0, 1000 * float(d["stroke"][k]))
    frame.text(942, 292, "Switch travel", 14, MUTED, True)
    frame.text(1241, 292, f"{mm:.1f} mm", 15, GOLD, False, True, "rm")
    if final and stress:
        frame.panel(20, 233, 355, 90, "fb")
        frame.text(36, 258, "FORCE REDUCED", 14, MUTED, True)
        frame.text(36, 295, "Grip lost", 24, RED, True)
    if final and not stress:
        day = next(e for e in events if e["event"] == "day_four")
        frame.panel(20, 233, 355, 90, "fb")
        frame.text(36, 258, "DAY 4    /    CHECKPOINT", 14, MUTED, True)
        color = MINT if score == 100 else RED
        outcome = "5 preserved" if score == 100 else "4 preserved, 1 rot"
        frame.text(36, 295, outcome, 24, color, True)
    frame.panel(20, 598, 1238, 102, "f2")
    for i, (name, pct) in enumerate(r["start"]["percent"].items()):
        x = 39 + 244 * i
        if i:
            frame.d.line((x - 15, 611, x - 15, 686), fill=LINE, width=2)
        slot = stored.get(name)
        target = "RACK" if slot is None else ("SALT" if slot < 2 else "ICE")
        color = MUTED if slot is None else (GOLD if slot < 2 else BLUE)
        if name in lifted:
            target, color = "LIFT", MINT
        frame.text(x, 622, f"{i + 1:02d}", 14, MUTED, True, True)
        frame.text(x + 32, 622, FOOD[name], 17, PAPER, True)
        frame.text(x, 650, f"{pct}% fresh at reset", 14, MUTED)
        frame.text(x, 678, target, 15, color, True)
        if final and not stress:
            margin = day["margin_days"][name]
            frame.text(
                x + 208,
                678,
                f"{margin:+.2f} days",
                15,
                MINT if margin > 0 else RED,
                True,
                True,
                "rm",
            )
        else:
            frame.bar(x + 70, 674, 138, 6, pct / 100.0, color)


def produce(source, folder, dest, limit=None, crf=20):
    with np.load(source, allow_pickle=False) as log:
        data = {key: log[key] for key in log.files}
    report = json.loads(str(data["report"]))
    seed = report["events"][0]["seed"]
    plan = source.stem.split("-")[0]
    if plan not in ("win", "lose", "slip") or source.stem != f"{plan}-{seed}":
        raise ValueError("Use a win-N, lose-N or slip-N recording")
    rows = json.loads((folder / "rows.json").read_text())
    if rows != sample_indices(data)[: len(rows)] or (
        not limit and len(rows) != len(sample_indices(data))
    ):
        raise ValueError("Frame indices differ from the recording")
    dest.parent.mkdir(exist_ok=True, parents=True)
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-r",
        str(FPS),
        "-s",
        "1280x720",
        "-i",
        "pipe:0",
        "-an",
        "-vcodec",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        str(crf),
        "-preset",
        "medium",
        "-threads",
        "6",
        "-movflags",
        "+faststart",
        str(dest),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as video:
        for j, k in enumerate(rows[:limit]):
            frame = Frame(folder, j, plan)
            draw(frame, data, report, plan, seed, k)
            encoded = frame.image.tobytes()
            video.stdin.write(encoded)
        if not limit:
            for _ in range(3 * FPS):
                video.stdin.write(encoded)
    if video.returncode:
        raise RuntimeError("FFmpeg failed")
    print(dest, len(rows), report["benchmark_score"], dest.stat().st_size)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("record", type=Path)
    p.add_argument("folder", type=Path, help="Directory with rows.json and rendered frames")
    p.add_argument("dest", type=Path)
    p.add_argument("--limit", type=int, help="Encode a short preview")
    p.add_argument("--crf", type=int, default=20)
    args = p.parse_args()
    produce(args.record, args.folder, args.dest, args.limit, args.crf)
