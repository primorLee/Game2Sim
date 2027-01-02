"""Show both hand contacts and the matched actuator replay on the same clock."""

import argparse
import csv
import json
from pathlib import Path
import subprocess
import numpy as np
from movie import Frame, Image, ImageDraw, DARK, PAPER, MINT, BLUE, LINE, MUTED, GOLD

FPS = 25


def plot(frame, series, limits, bounds, now):
    left, top, right, bottom = bounds
    low, high = limits

    def x(t):
        return int(left + (right - left) * (t + 200) / 720)

    def y(n):
        v = min(1.0, max(0.0, (n - low) / (high - low)))
        return int(bottom - (bottom - top) * v)

    draw = frame.d
    for level in (low, (low + high) / 2, high):
        draw.line((left, y(level), right, y(level)), fill=LINE, width=1)
        frame.text(left - 8, y(level), f"{level:.1f}", 12, MUTED, False, True, "rm")
    for value in [0, 200, 400]:
        draw.line((x(value), top, x(value), bottom), fill=MUTED if value == 0 else LINE, width=1)
        frame.text(
            x(value), bottom + 15, "0" if not value else f"+{value}", 12, MUTED, False, True, "mm"
        )
    frame.text(right, bottom + 15, "ms", 12, MUTED, False, False, "rm")
    for values, color in series:
        path = [(x(t), y(v)) for t, v in values]
        draw.line(path, fill=color, width=3, joint="curve")
        if values[0][0] <= now <= values[-1][0]:
            item = min(values, key=lambda p: abs(p[0] - now))
            px, py = x(item[0]), y(item[1])
            draw.ellipse((px - 5, py - 5, px + 5, py + 5), fill=color, outline=PAPER, width=1)
    if -200 <= now <= 520:
        draw.line((x(now), top, x(now), bottom), fill=PAPER + "AB", width=1)


class Detail(Frame):
    def __init__(self, path):
        self.image = Image.open(path).convert("RGB")
        if self.image.size != (1280, 720):
            raise ValueError("Use the 720p hand camera")
        self.d = ImageDraw.Draw(self.image, "RGBA")


def painted(folder, j, k, d, table, hit, number):
    f = Detail(folder / f"hand-{j:04d}.jpg")
    t = float(d["t"][k])
    rel = round(1000 * (t - hit))
    g = d["fixtures"][k, number * 2 - 1]
    angle = np.degrees(2 * np.arctan2(abs(float(g[5])), abs(float(g[6]))))
    f.panel(20, 18, 474, 80, "f2", 8)
    f.text(38, 43, "G1    /    LEFT HAND      •      GATE  0" + str(number), 19, PAPER, True)
    f.text(38, 76, f"WIN    SEED 12000    0.25×    t = {t:05.2f} s", 16, MINT, True, True)
    f.panel(844, 18, 416, 683, "f8", 12)
    f.text(870, 53, "Same motor targets", 24, PAPER, True)
    f.text(870, 85, "Only this gate’s collisions change", 16, MUTED)
    f.text(870, 136, "Torso speed along the deck", 17, PAPER, True)
    f.text(1234, 136, "m/s", 15, MUTED, True, True, "rm")
    data = lambda key: [(int(a["offset_ms"]), float(a[key])) for a in table]
    plot(f, [(data("vx_free"), GOLD), (data("vx"), MINT)], (-0.1, 0.5), (909, 168, 1230, 305), rel)
    for x, label, color in [(876, "Contact", MINT), (1039, "Gate disabled", GOLD)]:
        f.d.line((x, 361, x + 22, 361), fill=color, width=4)
        f.text(x + 32, 361, label, 16, color, True)
    f.text(870, 416, "Hand load over 20 ms", 17, PAPER, True)
    f.text(1234, 416, "N", 15, MUTED, True, True, "rm")
    plot(f, [(data("hand_N"), BLUE)], (0, 40), (909, 446, 1230, 550), rel)
    f.text(870, 609, "0 ms = first hand contact", 15, MUTED)
    if rel < 0:
        f.text(870, 658, "Approach", 22, MUTED, True)
    else:
        now = next((a for a in table if int(a["offset_ms"]) == rel), None)
        if now:
            dv = float(now["dv"])
            f.text(870, 658, f"Δv   {dv:+.3f} m/s", 22, MINT, True, True)
        else:
            f.text(870, 658, "Follow-through", 22, PAPER, True)
    f.panel(20, 596, 800, 105, "f0", 9)
    for x, label, val, unit, color in [
        (42, "FROM CONTACT", f"{rel:+d}", "ms", PAPER),
        (240, "HAND LOAD", f"{d['hand_N'][k]:.1f}", "N", BLUE),
        (418, "PLATE TRAVEL", f"{max(0, d['stroke_mm'][k, number - 1]):.1f}", "mm", MINT),
        (627, "HINGE ANGLE", f"{angle:.1f}", "°", PAPER),
    ]:
        f.text(x, 624, label, 14, MUTED, True)
        f.text(x, 665, val + " " + unit, 25, color, True, True)
    return f.image


def make(log, folder, paired, out):
    with np.load(log, allow_pickle=False) as z:
        d = {key: z[key] for key in z.files}
    report = json.loads(str(d["report"]))
    assert report["completed"] and report["events"][0]["seed"] == 12000
    rows = json.loads((folder / "rows.json").read_text())
    assert rows == d["link_index"].tolist()
    command = [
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
        "19",
        "-preset",
        "medium",
        "-threads",
        "5",
        "-movflags",
        "+faststart",
        str(out),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as video:
        for number in (1, 2):
            with paired.open() as f:
                table = [
                    row
                    for row in csv.DictReader(f)
                    if (row["profile"], row["seed"], row["gate"]) == ("nominal", "12000", str(number))
                ]
            if len(table) != 36:
                raise ValueError("Missing seed 12000 nominal contact data")
            hit = next(
                e["t"]
                for e in report["events"]
                if e.get("part") == "gate" + str(number) and e["event"] == "hand_contact"
            )
            for j, k in enumerate(rows):
                if -0.62 <= float(d["t"][k]) - hit <= 1.18:
                    shot = painted(folder, j, k, d, table, hit, number).tobytes()
                    video.stdin.write(shot * 4)
    if video.returncode:
        raise RuntimeError("ffmpeg failed")
    print(out, out.stat().st_size)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ["log", "frames", "paired", "output"]:
        parser.add_argument(key, type=Path)
    a = parser.parse_args()
    make(a.log, a.frames, a.paired, a.output)
