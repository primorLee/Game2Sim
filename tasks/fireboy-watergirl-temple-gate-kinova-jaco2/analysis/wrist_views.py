"""Check all 60 live onboard images before pairing the first carry with measured loads."""

import hashlib
import json

from PIL import Image, ImageDraw

from analysis.audit import OUT, ROOT, check
from env.floorplan import COLORS, GOLD, PAPER
from env.hud import EDGE, LIGHT, WHITE, text
from env.recording import read
from env.robot import BED_START, pads
from env.rules import value

NATIVE = ROOT / "recordings/native"
COLUMNS = (("approach", "Open"), ("transfer", "Carrying"), ("release", "In the tray"))


def verified_views():
    live = json.loads((OUT / "live.json").read_text())
    check(len(live) == 15, "incomplete live run")
    wrists = {}
    for name, mark in live.items():
        path = "issue_04_robot_camera" if name == "release" else name + "_eyes"
        with Image.open(NATIVE / (path + ".png")) as image:
            check(image.mode == "RGB" and image.size == (1280, 720), "bad sensor grid")
            for row, role in enumerate(("fire", "water")):
                for col, lens in enumerate(("head", "wrist")):
                    x, y = 640 * col, 360 * row
                    pixels = image.crop((x, y, x + 640, y + 360))
                    digest = hashlib.sha256(pixels.tobytes()).hexdigest()
                    check(
                        digest == mark["rgb_sha256"][role + "_" + lens],
                        f"changed pixels in {path} {role} {lens}",
                    )
                    if lens == "wrist":
                        wrists[name, row] = pixels
    print("60 onboard images match the live RGB arrays.")
    return live, wrists


def draw():
    live, wrists = verified_views()
    frames = read(OUT / "games/win-0.json.gz")["frames"]
    by_time = {f["t"]: f for f in frames}
    canvas = Image.new("RGB", (1280, 600), PAPER)
    pen = ImageDraw.Draw(canvas)
    for col, (name, label) in enumerate(COLUMNS):
        t = live[name]["t"]
        frame = by_time[t]
        x = 16 + col * 424
        if col:
            pen.line((x - 12, 15, x - 12, 583), fill=EDGE, width=1)
        text(pen, x, 26, label, 22, WHITE, "Bold")
        text(pen, x + 400, 26, f"{t:.2f} s", 19, GOLD, align="r")
        for row, role in enumerate(("FIRE", "WATER")):
            y = 50 + 274 * row
            image = wrists[name, row].resize((400, 225), Image.Resampling.LANCZOS)
            canvas.paste(image, (x, y))
            forces = frame["contacts"][row]
            readings = forces[pads(row)]
            bed = forces[BED_START + row]
            check(
                (min(readings) > value("finger_contact")) == (name == "transfer"),
                "unexpected grip",
            )
            check(
                (bed >= value("support_N")) == (name == "release"),
                "unexpected bed contact",
            )
            text(pen, x, y + 246, role, 16, COLORS[row], "Bold")
            loads = " / ".join(f"{n:.2f}" for n in readings)
            text(pen, x + 74, y + 246, f"Tips   {loads} N", 15, WHITE)
            text(pen, x + 400, y + 246, f"Bed   {bed:.2f} N", 15, LIGHT, align="r")
    canvas.save(OUT / "wrists.webp", quality=90, method=6)


if __name__ == "__main__":
    draw()
