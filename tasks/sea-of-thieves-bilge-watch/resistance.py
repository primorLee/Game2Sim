"""Show two measured approaches with different return loads, including a foul."""

import argparse
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw

from movie import DARK, GOLD, RED, PAPER, MINT, MUTED, LINE, font
from playback import read


def clip(normal, light, folder, dest):
    cases = []
    for file in (normal, light):
        d, r = read(file)
        if r["events"][0]["seed"] != 40003 or r["events"][0]["disabled"]:
            raise ValueError("expected seed 40003 with both inlets on")
        views = folder / file.stem
        index = json.loads((views / "rows.json").read_text())
        if index != [int(k) for k in d["frames"] if 29.10 <= d["t"][k] <= 34.46]:
            raise ValueError("wrong frame window")
        cases.append((views, d, r, index))
    left, right = cases
    foul = next(e for e in right[2]["events"] if e["event"] == "impact")
    if "left_hip_yaw_link" not in foul["actors"] or not left[2]["completed"]:
        raise ValueError("unexpected outcome")
    if right[2]["start"]["profile"] != "light" or left[2]["start"]["profile"] != "standard":
        raise ValueError("wrong profiles")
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
        "18",
        "-preset",
        "slow",
        "-threads",
        "4",
        "-movflags",
        "+faststart",
        str(dest),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for n, k in enumerate(left[3]):
            now = float(left[1]["t"][k])
            slow = 30.48 <= now <= 32.76
            image = Image.new("RGB", (1600, 900), DARK)
            pen = ImageDraw.Draw(image)

            def text(x, y, msg, size=23, color=PAPER, bold=False, mono=False, anchor="lm"):
                pen.text((x, y), msg, font=font(size, bold, mono), fill=color, anchor=anchor)

            text(
                34,
                35,
                "BILGE WATCH   /   G1   /   RESISTANCE TEST   /   SEED 40003",
                19,
                GOLD,
                True,
                True,
            )
            text(34, 91, "Can a softer mechanism cause a collision?", 42, PAPER, True)
            text(1565, 36, "SAME CONTROLLER     /     SECOND LOAD", 19, MUTED, True, True, "rm")
            text(
                1565,
                94,
                f"{now:05.2f} s     " + ("0.25×" if slow else "1.00×"),
                32,
                PAPER,
                True,
                True,
                "rm",
            )
            for i, (views, data, r, index) in enumerate(cases):
                j = min(n, len(index) - 1)
                row = index[j]
                done = i and n >= len(index) - 1
                t = float(data["t"][row])
                color = RED if done else (GOLD if i else MINT)
                x = 34 + 778 * i
                w = 754
                title = "70% return loads" if i else "Standard loads"
                text(x, 161, title, 27, color, True)
                text(
                    x + w, 161, f"{r['start']['torque']:.4f} N·m/rad", 22, MUTED, False, True, "rm"
                )
                with Image.open(views / f"side-{j:04d}.jpg") as pic:
                    image.paste(pic.resize((w, 424), Image.Resampling.LANCZOS), (x, 192))
                if done:
                    pen.rectangle((x, 192, x + w, 615), outline=RED, width=4)
                    pen.rectangle((x, 192, x + 257, 234), fill=RED)
                    text(x + 15, 213, f"HOLD    {t:06.3f} s", 22, DARK, True, True)
                hits = data["contacts"]
                group = hits[
                    (hits[:, 0] > 14550) & (hits[:, 0] <= data["step"][row]) & (hits[:, 1] == 2)
                ]
                hand = float(group[:, 2:5].astype(float).sum())
                body = float(group[:, 6].astype(float).sum())
                tilt = data["rack"][int(data["step"][row]) - 1, 2]
                if done and abs(body - foul["impulse_Ns"][4]) > 0.0001:
                    raise ValueError("wrong contact sum")
                values = [
                    ("BUCKET", f"{max(0.0, tilt):3.0f}°"),
                    ("HAND", f"{hand:.2f} N·s"),
                    ("BODY", f"{body:.3f} N·s"),
                    ("SCORE", f"{int(data['points'][row])} / 100"),
                ]
                for col, (label, value) in enumerate(values):
                    xx = x + (0, 155, 360, 577)[col]
                    text(xx, 653, label, 19, MUTED, True, True)
                    text(xx, 695, value, 26, color if col == 2 else PAPER, True, True)
                pen.line((x, 737, x + w, 737), fill=LINE, width=2)
                caption = (
                    "Left hip hit the bucket"
                    if done
                    else "Bucket tipped"
                    if any(
                        e["event"] == "tipped" and e["batch"] == 2 and e["t"] <= t
                        for e in r["events"]
                    )
                    else "Pushing by hand"
                    if hand > 0
                    else "Approaching"
                )
                if any(
                    e["event"] == "bail" and e["batch"] == 2 and e["t"] <= t for e in r["events"]
                ):
                    caption = "Released  /  9 caught"
                text(x, 781, caption, 30, color, True)
            text(
                34,
                857,
                "Both board springs and the bucket return torque change together. A body impulse over 0.05 N·s ends the trial.",
                22,
                MUTED,
            )
            frame = image.tobytes()
            for _ in range(4 if slow else 1):
                proc.stdin.write(frame)
        for _ in range(50):
            proc.stdin.write(frame)
    if proc.returncode:
        raise RuntimeError("FFmpeg failed")
    print("CONTACT_MOVIE", dest.stat().st_size)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for field in ("normal", "light", "folder", "dest"):
        p.add_argument(field, type=Path)
    clip(**vars(p.parse_args()))
