"""Overlay the recording's instruments on full-length, real-time 25 Hz RGB."""

import argparse
import json
from pathlib import Path
import subprocess
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
import numpy as np

PAPER = "#F5F6F2"
MUTED = "#B5C5C9"
DARK = "#071C24"
LINE = "#34434B"
MINT = "#68F6CA"
GOLD = "#FFD77F"
RED = "#FF8979"
BLUE = "#8FDBFF"
FPS = 25
WIDTH = 1280
HEIGHT = 720


@lru_cache(maxsize=32)
def font(size, bold=False, mono=False):
    return ImageFont.truetype(
        "DejaVuSans" + ("Mono" if mono else "") + ("-Bold" if bold else "") + ".ttf", size
    )


class Frame:
    def __init__(self, folder, index, camera):
        self.index = index
        self.folder = folder
        self.image = self.view(camera)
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


def label(task):
    key = task["id"]
    if key.endswith("gen3"):
        return "RIDGEBACK  /  GEN3", "WRIST CAMERA"
    if key.endswith("panda"):
        return "RIDGEBACK  /  PANDA", "WRIST CAMERA"
    return "UNITREE G1  /  DEX3", "HEAD CAMERA"


def track(report, t):
    action = None
    recent = None
    newest = -1.0
    close = False
    for e in report["events"]:
        at = e["t"]
        kind = e["event"]
        if kind == "contact" and t < at <= t + 1.23:
            close = True
        if at > t:
            continue
        if kind == "contact":
            action = e["station"]
            recent = None
        if kind == "released":
            action = None
        if kind in ("sealed", "tipped", "outboard", "bail"):
            recent = e
            newest = at
    if recent is not None and t - newest > 1.65:
        recent = None
    return (
        ("player" if action or close or (recent and t - newest < 0.67) else "service"),
        action,
        recent,
    )


def decorate(frame, data, report, task, plan, k, action, event, done):
    s = report["start"]
    seed = report["events"][0]["seed"]
    model, sensor = label(task)
    level = data["water"][k]
    caught = int(data["caught"][k])
    score = int(data["points"][k])
    t = float(data["t"][k])
    sealed = data["sealed"][k]
    size = s["capacity"]
    goal = s["goal"]
    rate = sum(v for v, m in zip(s["leaks"], sealed) if not m)
    col = MINT if level <= goal else (RED if level > size - 3.0 else BLUE)
    f = frame
    # Ship instruments. The plan name is for the viewer only.
    f.panel(18, 16, 640, 56, "ee", 9)
    f.d.rounded_rectangle((32, 29, 37, 59), radius=2, fill=GOLD)
    f.text(50, 44, "BILGE WATCH", 22, GOLD, True)
    f.text(232, 44, model, 15, PAPER, True)
    f.text(642, 44, f"{plan.upper()}  /  {seed}", 17, PAPER, True, True, anchor="rm")
    f.panel(716, 16, 546, 56, "ee", 9)
    f.text(731, 44, "CLOCK", 13, MUTED, True)
    f.text(802, 44, f"{t:05.2f} / {s['deadline']:g} s", 19, PAPER, True, True)
    f.text(978, 44, "1x", 16, MINT, True, True)
    f.text(1056, 44, "SCORE", 14, MUTED, True)
    f.text(
        1244, 44, f"{score:3} / 100", 20, MINT if score == 100 else PAPER, True, True, anchor="rm"
    )
    f.pip("head", 953, 84, 296, sensor)
    f.panel(18, 610, 1244, 92, "f3", 10)
    f.text(36, 635, "WATER", 15, MUTED, True)
    f.text(112, 635, f"{level:.2f} / {size:g}", 21, col, True, True)
    f.text(432, 635, f"+{rate:.3f} /s", 15, MUTED, True, True, anchor="rm")
    f.bar(36, 657, 396, 9, level / size, col)
    pos = 36 + int(396 * goal / size)
    f.d.line((pos, 651, pos, 670), fill=MINT, width=3)
    f.text(36, 685, f"TARGET  ≤ {goal:g}", 13, MINT, True)
    f.text(433, 685, f"SINK AT {size:g}", 13, RED, True, anchor="rm")
    for i, x in enumerate((468, 635)):
        live = not sealed[i]
        tone = GOLD if live else MINT
        f.text(x, 635, ("01    NEAR", "02    FAR")[i], 15, MUTED, True)
        f.text(x, 672, f"+{s['leaks'][i]:.3f}/s" if live else "SEALED", 19, tone, True, True)
    f.text(802, 635, "OUTBOARD", 15, MUTED, True)
    f.text(1243, 635, f"{caught:02} / 36", 19, PAPER, True, True, anchor="rm")
    for j in range(36):
        x = 802 + j * 11 + (j // 9) * 16
        f.d.rounded_rectangle((x, 658, x + 7, 681), radius=2, fill=MINT if j < caught else LINE)
    if done:
        safe = report["completed"]
        accent = MINT if safe else RED
        title = {
            "safe": "Sloop saved",
            "sank": "Water reached the rim",
            "bell": "Time ran out",
            "body_push": "Body strike",
            "inboard": "Missed the collector",
        }.get(report["notes"], report["notes"])
        f.panel(18, 474, 620, 122, "f8", 10)
        f.text(36, 512, title, 30, accent, True)
        f.text(
            36,
            563,
            f"{int(sum(sealed))}/2 repairs    {caught} caught    Water {report['events'][-1]['water']:.5f}    Survival {int(safe)}",
            17,
            PAPER,
            True,
        )
    elif event:
        caption = {
            "sealed": "Board locked",
            "tipped": "Bucket tipped",
            "outboard": "Load in collector",
            "bail": "Bucket released",
        }[event["event"]]
        detail = ""
        if event["event"] == "sealed":
            detail = f"{event['mm']:.1f} mm  /  {event['held_ms']} ms"
        elif event["event"] == "tipped":
            detail = f"{event['degrees']:.1f}°  /  load {event['batch']}"
        elif event["event"] == "outboard":
            detail = f"−{event['removed']:g} water"
        else:
            detail = f"{event['retained']} of 9 caught"
        f.panel(18, 548, 511, 49, "ec", 9)
        f.text(36, 573, caption, 19, MINT, True)
        f.text(509, 573, detail, 17, PAPER, True, True, anchor="rm")
    elif action:
        i = ("near", "far", "pail").index(action)
        reading = data["rack"][max(0, int(data["step"][k]) - 1), i]
        detail = f"{reading:.1f}°" if i == 2 else f"{reading * 1000:.1f} mm"
        f.panel(18, 548, 399, 49, "ec", 9)
        f.text(
            36, 573, ("Pressing board 01", "Pressing board 02", "Turning bucket")[i], 19, GOLD, True
        )
        f.text(396, 573, detail, 18, PAPER, True, True, anchor="rm")
    elif t < 3.5:
        f.panel(18, 548, 554, 49, "ed", 9)
        f.text(36, 573, f"Seal both breaches and lower water to {goal:g} or less.", 18, PAPER, True)
    elif rate and (size - level) / rate < 4 and not done:
        f.panel(18, 548, 394, 49, "ed", 9)
        f.text(36, 573, f"Flooding in {(size - level) / rate:.2f} s at this rate", 18, RED, True)
    elif not rate and level <= goal:
        f.panel(18, 548, 394, 49, "ed", 9)
        f.text(36, 573, "Withdraw and hold clear", 18, MINT, True)


def produce(source, folder, dest, limit, crf, inserts=None):
    from playback import read

    task = json.loads((Path(__file__).parent / "task.json").read_text())
    data, report = read(source)
    plan = source.stem.split("-")[0]
    seed = report["events"][0]["seed"]
    if source.stem != f"{plan}-{seed}":
        raise ValueError("unexpected source name")
    rows = json.loads((folder / "rows.json").read_text())
    expected = data["frames"].tolist()
    if rows != expected[: len(rows)] or (not limit and len(rows) != len(expected)):
        raise ValueError("not a continuous recording")
    closeups = set()
    if inserts:
        closeups = set(json.loads((inserts / "inserts.json").read_text()))
        if not closeups.issubset(set(rows)):
            raise ValueError("inserts must share the original timeline")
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
        "slow",
        "-threads",
        "6",
        "-movflags",
        "+faststart",
        str(dest),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as video:
        for j, k in enumerate(rows[:limit]):
            camera, action, event = track(report, data["t"][k])
            frame = Frame(folder, j, camera)
            if k in closeups:
                with Image.open(inserts / f"pour-{j:04d}.jpg") as view:
                    if view.size != frame.image.size:
                        raise ValueError("insert dimensions")
                    frame.image.paste(view, (0, 0))
            decorate(frame, data, report, task, plan, k, action, event, k == expected[-1])
            encoded = frame.image.tobytes()
            video.stdin.write(encoded)
        if not limit:
            for _ in range(2 * FPS):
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
    p.add_argument(
        "--inserts", type=Path, help="folder with inserts.json and full-resolution pour views"
    )
    args = p.parse_args()
    produce(args.record, args.folder, args.dest, args.limit, args.crf, args.inserts)
