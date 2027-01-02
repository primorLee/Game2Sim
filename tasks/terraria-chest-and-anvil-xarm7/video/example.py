"""Make two tiny, stamped RGB tracks to exercise Pairview on a clean checkout."""

import argparse
from pathlib import Path

from pairview.movie import line, save
from pairview.timing import digest, full, stamp
from PIL import Image, ImageDraw


def example(folder):
    folder.mkdir(parents=True, exist_ok=False)
    m = dict(
        version=1,
        trial="two-clocks",
        goal="Calibration run",
        plan="test",
        seed=0,
        player="table",
        robot="wrist",
        hz=100,
        fps=20,
        end=500,
        canvas=[1280, 720],
        events=[dict(tick=400, name="marker")],
    )
    save(folder / "trial.json", m)
    for role, size, box in [
        ("player", (448, 252), (0, 0, 1280, 720)),
        ("robot", (240, 180), (940, 460, 320, 240)),
    ]:
        with (folder / (role + ".jsonl")).open("w", encoding="utf-8") as file:
            for c in full(m):
                image = Image.new("RGB", size, "#203652" if role == "player" else "#923928")
                d = ImageDraw.Draw(image)
                x = 24 + round((size[0] - 48) * c.tick / m["end"])
                d.ellipse((x - 16, 80, x + 16, 112), fill="#d8fbe5")
                d.text((20, 125), f"{role}   {c.tick:03}", fill="white", font_size=19)
                name = f"{role}-{c.frame:04}.png"
                image.save(folder / name)
                entry = stamp(m, role, c, size, box)
                entry.update(score=int(c.tick >= 400), image=name, sha256=digest(folder / name))
                line(file, entry)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    example(parser.parse_args().destination)
