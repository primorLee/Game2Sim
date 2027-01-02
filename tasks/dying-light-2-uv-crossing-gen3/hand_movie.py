"""Compare both measured runs on one simulation clock. Slow passages repeat real frames on both sides."""

import argparse
import json
from functools import lru_cache
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
SEED, FPS, TASK = 12000, 25, "UV crossing"
CLIPS = [
    ("Approach the first bar", "player", 1.00, 2.88),
    ("Push the first bar", "hand", 2.88, 5.96),
    ("Recharge in the UV pool", "player", 7.76, 10.92),
    ("Push the second bar", "hand", 15.40, 18.88),
]
TIPS = ("Thumb", "Middle", "Index")
INK, SOFT, GRID, PANEL = "#F0F3F5", "#ADBDC9", "#334851", "#132630"
COLORS = ("#FFBF70", "#5EE2BB", "#9BADFF")


@lru_cache(maxsize=24)
def font(size, bold=False, mono=False):
    return ImageFont.truetype(
        "DejaVuSans" + ("Mono" if mono else "") + ("-Bold" if bold else "") + ".ttf", size
    )


def contacts(a, time):
    """Trailing 20 ticks of impulse per finger divided by 40 ms."""
    hits = a["contacts"]
    hits = hits[hits[:, 1] >= 4]
    names = list(a["names"])

    def label(i):
        return next(
            (k for k, f in enumerate(TIPS) if "_hand_" + f.lower() + "_" in names[int(i)]), 3
        )

    columns = np.array([label(i) for i in hits[:, 2]], int)
    impulse = hits[:, 3] * 0.002
    trace = np.zeros((int(np.ceil(500 * time[-1])) + 2, 4))
    np.add.at(trace, (hits[:, 0].astype(int), columns), impulse)
    x = np.cumsum(np.pad(trace[:, :3], ((1, 0), (0, 0))), axis=0)
    return 25 * (x[1:] - x[np.maximum(np.arange(len(trace)) - 19, 0)])


class Take:
    def __init__(self, folder, hand):
        self.folder = folder
        src = (
            ROOT
            / "results"
            / ("hand" if hand else "states")
            / (("paired-" if hand else "") + f"win-{SEED}.npz")
        )
        with np.load(src, allow_pickle=False) as a:
            self.report = json.loads(str(a["report"]))
            t = a["t"]
            if hand:
                self.load = contacts(a, t)
            rows = np.array(json.loads((folder / "rows.json").read_text()), int)
            self.times = t[rows]
        if (
            not self.report["completed"]
            or self.times[0] > 0.01
            or abs(self.report["seconds"] - self.times[-1]) > 0.003
            or np.max(np.abs(np.diff(self.times) - 1 / FPS)[:-1]) > 0.003
        ):
            raise ValueError("need both full length renders at the native rate")

    def image(self, t, cam):
        i = int(np.argmin(abs(self.times - t)))
        if abs(float(self.times[i]) - t) > 1 / FPS:
            raise ValueError("outside either video")
        with Image.open(self.folder / f"{cam}-{i:04d}.jpg") as image:
            return image.convert("RGB").resize((608, 342), Image.Resampling.LANCZOS)


def hold(index):
    t = index / FPS
    return 4 if 3.24 <= t < 3.96 or 16.04 <= t < 16.84 else 1


def render(a, b, clip, index):
    title, cam, begin, end = CLIPS[clip]
    t = index / FPS
    image = Image.new("RGB", (1280, 720), "#08161E")
    d = ImageDraw.Draw(image)

    def label(x, y, txt, size, color=INK, bold=False, mono=False, anchor="lm"):
        d.text((x, y), str(txt), font=font(size, bold, mono), fill=color, anchor=anchor)

    label(26, 29, "RIDGEBACK   /   GEN3     •     " + TASK.upper(), 16, SOFT, True)
    label(26, 72, title, 32, INK, True)
    label(1252, 27, f"SEED  {SEED}     /     PHYSX   500 Hz", 15, SOFT, True, True, "rm")
    label(1252, 72, f"{t:05.2f} s", 29, INK, True, True, "rm")
    for x, take, tool, n, color in [
        (26, a, "Franka Hand", "2 fingers", COLORS[0]),
        (646, b, "Dex3-1", "3 fingers   /   7 joints", COLORS[1]),
    ]:
        image.paste(take.image(t, cam), (x, 113))
        d.rectangle((x, 455, x + 607, 499), PANEL)
        d.rectangle((x, 455, x + 4, 499), color)
        label(x + 19, 477, tool, 19, INK, True)
        label(x + 590, 477, n, 16, SOFT, False, False, "rm")
    label(26, 528, "Dex3-1    /    Finger contact force", 18, INK, True)
    label(1252, 528, "40 ms trailing mean   •   N", 16, SOFT, False, False, "rm")
    lo, hi = round(begin * 500), round(end * 500)
    x0, x1 = 274, 1252
    peak = max(1, np.max(b.load[lo:hi]))
    max_n = int(np.ceil(peak / 5)) * 5
    marker = x0 + round((x1 - x0) * (t - begin) / (end - begin))
    for lane, (finger, color) in enumerate(zip(TIPS, COLORS)):
        y = 566 + lane * 42
        label(26, y, finger, 17, color, True)
        label(245, y, f"{b.load[round(t * 500), lane]:5.1f} N", 17, INK, False, True, "rm")
        d.line((x0, y + 16, x1, y + 16), GRID, 1)
        value = b.load[lo:hi, lane]
        xs = np.linspace(0, len(value) - 1, x1 - x0 + 1).astype(int)
        d.line([(x0 + j, y + 15 - int(30 * value[k] / max_n)) for j, k in enumerate(xs)], color, 2)
    d.line((marker, 547, marker, 669), INK, 2)
    label(26, 695, f"EXCERPT   {clip + 1} / {len(CLIPS)}", 14, SOFT, True, True)
    label(x0, 695, f"{begin:.2f} s", 14, SOFT, False, True)
    label(
        (x0 + x1) // 2,
        695,
        f"Shared clock   •   {1 / hold(index):g}×   •   each trace 0–{max_n} N",
        15,
        SOFT,
        False,
        False,
        "mm",
    )
    label(x1, 695, f"{end:.2f} s", 14, SOFT, False, True, "rm")
    return image


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("original", type=Path)
    p.add_argument("dex", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--crf", type=int, default=20)
    p.add_argument("--preview", type=float, help="one frame at this time in seconds")
    o = p.parse_args()
    a, b = Take(o.original, False), Take(o.dex, True)
    if a.report["start"] != b.report["start"]:
        raise ValueError("mismatched reset")
    if o.preview is not None:
        clip = next(i for i, row in enumerate(CLIPS) if row[2] <= o.preview < row[3])
        render(a, b, clip, round(o.preview * FPS)).save(o.out)
        return
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-nostdin",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x720",
        "-r",
        str(FPS),
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        str(o.crf),
        "-movflags",
        "+faststart",
        str(o.out),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as ff:
        for i, (_, _, start, stop) in enumerate(CLIPS):
            for j in range(round(start * FPS), round(stop * FPS)):
                rgb = render(a, b, i, j).tobytes()
                for _ in range(hold(j)):
                    ff.stdin.write(rgb)
    if ff.returncode:
        raise RuntimeError("encoder failed")


if __name__ == "__main__":
    main()
