"""Side-by-side normal and displaced collector. A fourfold slow view."""

import argparse
from pathlib import Path
import json
import subprocess
from PIL import Image, ImageDraw

from playback import read
from movie import DARK, GOLD, RED, PAPER, MINT, MUTED, font


def run(states, views, dest):
    records = []
    jobs = ("bail-15100", "spill-15100")
    for name in jobs:
        data, r = read(states / (name + ".npz"))
        initial = r["events"][0]
        if initial["seed"] != 15100 or initial["disabled"] != ["inflow"]:
            raise ValueError("wrong input")
        folder = views / name
        idx = json.loads((folder / "rows.json").read_text())
        records.append((data, r, folder, idx))
    a, b = records
    if a[3] != b[3] or dict(a[1]["start"], profile="miss_bin") != b[1]["start"]:
        raise ValueError("need identical starting mechanisms and render times")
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
        "25",
        "-s",
        "1600x900",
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
        "4",
        "-movflags",
        "+faststart",
        str(dest),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for n, k in enumerate(a[3]):
            t = a[0]["t"][k]
            speed = 4 if 8.2 <= t <= 9.85 else 1
            frame = Image.new("RGB", (1600, 900), DARK)
            d = ImageDraw.Draw(frame, "RGBA")

            def text(x, y, string, size=22, color=PAPER, bold=False, mono=False, anchor="lm"):
                d.text((x, y), string, font=font(size, bold, mono), fill=color, anchor=anchor)

            text(
                40,
                43,
                "BILGE WATCH    /    G1    /    BAIL TEST    /    SEED 15100",
                18,
                GOLD,
                True,
                True,
            )
            text(38, 100, "Does turning the handle count as bailing?", 40, PAPER, True)
            text(1560, 44, "INFLOW OFF     /     SAME CONTROL LAW", 18, MUTED, True, True, "rm")
            text(
                1560,
                99,
                f"{t:05.2f} s     " + ("0.25×" if speed > 1 else "1×"),
                30,
                PAPER,
                True,
                True,
                "rm",
            )
            for i, (data, r, folder, _) in enumerate(records):
                x = 38 + i * 771
                c = RED if i else MINT
                cap = "Collector moved 0.69 m" if i else "Collector below spout"
                d.rounded_rectangle((x, 161, x + 752, 786), radius=14, fill="#102F39")
                text(x + 24, 201, cap, 25, c, True)
                score = int(data["points"][k])
                text(x + 729, 201, f"{score} / 100", 22, PAPER, True, True, "rm")

                def grab(camera):
                    with Image.open(folder / f"{camera}-{n:04d}.jpg") as img:
                        return img.convert("RGB")

                frame.paste(grab("spill").resize((752, 423), Image.Resampling.LANCZOS), (x, 242))
                d.rectangle((x + 570, 250, x + 745, 366), fill=DARK)
                frame.paste(
                    grab("head").resize((170, 96), Image.Resampling.LANCZOS), (x + 573, 252)
                )
                text(x + 656, 357, "HEAD RGB", 12, PAPER, True, True, "mm")
                degrees = data["rack"][int(data["step"][k]) - 1, 2]
                for dx, label, value in [
                    (24, "ANGLE", f"{degrees:5.1f}°"),
                    (260, "COUNTED", f"{int(data['caught'][k])} / 9"),
                    (505, "WATER", f"{data['water'][k]:.1f} / 36"),
                ]:
                    text(x + dx, 700, label, 17, MUTED, True)
                    text(x + dx, 746, value, 29, c if dx == 260 else PAPER, True, True)
            text(
                40,
                842,
                "After a loaded tip, only distinct balls retained in the outboard box for 120 ms remove water.",
                24,
                PAPER,
                True,
            )
            raw = frame.tobytes()
            for _ in range(speed):
                proc.stdin.write(raw)
        for _ in range(64):
            proc.stdin.write(raw)
    if proc.returncode:
        raise RuntimeError("encoder error")
    print("ENCODED", dest, dest.stat().st_size)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("states", type=Path)
    p.add_argument("views", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    run(a.states, a.views, a.out)
