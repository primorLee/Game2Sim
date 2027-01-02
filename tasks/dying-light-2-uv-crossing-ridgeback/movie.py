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
    def __init__(self, folder, index):
        self.index = index
        self.folder = folder
        self.image = self.view("player")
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
            (630, "SPEED", "1.0×"),
            (733, "SCORE", str(score)),
        ]:
            self.text(x, 43, k, 13, MUTED, True)
            self.text(x, 76, v, 23, PAPER, True, True)
        self.bar(0, HEIGHT - 5, WIDTH, 5, t / duration, accent)


FPS = 25


def sample_indices(data):
    rows = list(range(0, len(data["t"]), 2))
    if rows[-1] != len(data["t"]) - 1:
        rows.append(len(data["t"]) - 1)
    return rows


def draw(frame, d, r, plan, seed, k):
    t = float(d["t"][k])
    final = k == len(d["t"]) - 1
    events = [e for e in r["events"] if e["t"] <= t + 0.0001]
    done = [e["part"] for e in events if e["event"] in ("press", "push")]
    score = r["benchmark_score"] if final else 20 * len(done)
    charge, health = float(d["immunity"][k]), float(d["health"][k])
    x, y = d["base"][k, :2]
    x0, y0 = r["start"]["uv"]
    lit = np.hypot(x - x0, y - y0) <= r["start"]["radius"]
    frame.head(
        "UV CROSSING",
        "Detour to the light" if plan == "win" else "Stay on the centerline",
        plan,
        seed,
        score,
        t,
        r["seconds"],
        VIOLET,
    )
    gate = min(("gate1", "gate2"), key=lambda n: abs(r["start"][n] - x))
    near = -0.52 < r["start"][gate] - x < 1.58
    if -0.11 < r["start"][gate] - x < 1.07:
        frame.pip("hand", 894, 17, 352, "ROVER   /   HAND DETAIL")
    else:
        frame.pip("follow", 894, 17, 352, "ROVER   /   SIDE" if near else "ROVER   /   CHASE")
    frame.pip("head", 974, 514, 272, "PANDA   /   WRIST")
    frame.panel(20, 117, 310, 126)
    color = VIOLET if lit else (RED if charge < 2.0 else MINT)
    frame.text(36, 141, "IN UV" if lit else "IMMUNITY", 14, color, True)
    frame.text(313, 141, f"{charge:05.2f} s", 18, PAPER, True, True, "rm")
    frame.bar(36, 159, 277, 10, charge / 13.4, color)
    frame.text(36, 192, "HEALTH", 14, MUTED, True)
    frame.text(312, 192, f"{health * 100:.0f}%", 17, PAPER, False, True, "rm")
    frame.bar(36, 211, 277, 9, health, RED if health < 1 else MINT)
    if not near:
        # Compact overhead map uses the same public beacons as the reference client.
        frame.panel(20, 554, 660, 143)
        frame.text(37, 580, "ROOFTOP   /   12.7 m", 14, MUTED, True)
        frame.text(657, 580, f"{t:05.2f} s", 16, PAPER, False, True, "rm")
        sx = lambda v: int(53 + 44.68 * v)
        sy = lambda v: int(630 - 16.0 * v)
        frame.d.rounded_rectangle((38, 597, 663, 663), radius=3, fill="#22323D", outline=LINE)
        for n in range(1, 14):
            frame.d.line((sx(n), 630, sx(n) + 10, 630), fill=MUTED, width=1)
        for n in ("pad1", "gate1", "pad2", "gate2"):
            px = sx(r["start"][n])
            ink = MINT if n in done else GOLD
            if "gate" in n:
                frame.d.line((px, 612, px, 648), fill=ink, width=4)
            else:
                frame.d.rectangle((px - 12, 624, px + 12, 636), fill=ink)
            frame.text(px, 679, n.upper(), 12, ink, True, anchor="mm")
        frame.d.ellipse(
            (sx(x0) - 19, sy(y0) - 9, sx(x0) + 19, sy(y0) + 9),
            fill="#9047CE",
            outline=VIOLET,
            width=2,
        )
        frame.text(sx(x0), 679, "UV", 12, VIOLET, True, anchor="mm")
        frame.d.line((sx(12.7), 606, sx(12.7), 654), fill=MINT, width=3)
        frame.text(sx(12.7), 679, "EXIT", 12, MINT, True, anchor="mm")
        path = [(sx(p[0]), sy(p[1])) for p in d["base"][: k + 1 : 3]]
        if len(path) > 1:
            frame.d.line(path, fill=PAPER, width=2)
        frame.d.ellipse(
            (sx(x) - 6, sy(y) - 6, sx(x) + 6, sy(y) + 6), fill=PAPER, outline=DARK, width=2
        )
    else:
        frame.panel(20, 638, 221, 53)
        frame.text(35, 665, gate.upper() + "    /    " + f"{t:05.2f} s", 17, PAPER, True, True)
    if near and not final:
        i = int(gate[-1]) - 1
        boom = d["fixtures"][k, 1 + 2 * i]
        angle = np.degrees(2 * np.arctan2(abs(float(boom[5])), abs(float(boom[6]))))
        stroke = max(0.0, d["stroke_mm"][k, i])
        contact = any(e.get("part") == gate and e["event"] == "hand_contact" for e in events)
        frame.panel(894, 266, 364, 91, "eb")
        status = "CLEARED" if gate in done else "PUSH" if contact else "REACH"
        frame.text(909, 287, "GRIPPER    /    " + status, 14, MINT if contact else GOLD, True)
        frame.text(1242, 287, f"{angle:.1f}°", 16, PAPER, True, True, "rm")
        frame.text(909, 315, f"Contact  {d['hand_N'][k]:.1f} N", 15, PAPER, False, True)
        frame.text(1243, 315, f"{stroke:.1f} mm", 15, PAPER, False, True, "rm")
        frame.bar(909, 332, 332, 7, stroke / 26.0, MINT)
    if final:
        frame.panel(20, 264, 399, 92, "fb")
        frame.text(36, 288, "LANDING" if r["completed"] else "DARKNESS", 14, MUTED, True)
        message = "Reached shelter" if r["completed"] else "Health exhausted"
        frame.text(36, 326, message, 24, MINT if r["completed"] else RED, True)


def produce(source, folder, dest, limit=None, crf=20):
    with np.load(source, allow_pickle=False) as log:
        data = {key: log[key] for key in log.files}
    report = json.loads(str(data["report"]))
    seed = report["events"][0]["seed"]
    plan = source.stem.split("-")[0]
    if plan not in ("win", "lose") or source.stem != f"{plan}-{seed}":
        raise ValueError("Use an official win-N or lose-N recording")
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
            frame = Frame(folder, j)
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
