"""Shows all 64 trials of the table at the same time, from their recordings: python -m pilot.wall. Needs imageio and imageio-ffmpeg.

Four blocks, one for each condition, with the 16 seeds in each. A trial that has ended keeps its last picture, with a frame in
the color of how it ended. The words come from results/trials.csv. SHEET=<file> draws three pictures instead of the film.
"""

import csv
import json
import os
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from env.layout import layout
from env.record import FOLDER
from env.rules import Game
from pilot.demo import CREAM, GOLD, GREEN, INK, OUT, RED, Film, Trial, joined

SPEED, FPS, HOLD_S = 12, 30, 5
CELL = (230, 129)
NEAR = (0.0, -.45, .78, 2.95, 94.0, -30.0)  # closer than in the films of one trial, because no panel hides a table
BLOCKS = {"win": "Winning plan: save the pot that goes cold first", "lose": "Losing plan: always do what is nearest",
          "lose_rule_off": "Losing plan, cold dishes count in full", "shortcut": "Shortcut: never use the stoves"}
NAMES = {"win": "win-{}", "lose": "lose-{}", "lose_rule_off": "lose-{}-no_cold_dish", "shortcut": "shortcut-{}"}
font = {n: ImageFont.load_default(n) for n in (16, 20, 30)}


def draw_one(job):
    """Draws the small pictures of one trial into a file of its own."""
    name, path, times = job
    trial = Trial(name)
    film = Film(trial)
    out = imageio.get_writer(path, fps=FPS, codec="libx264", quality=None, pixelformat="yuv444p", macro_block_size=1, output_params=["-crf", "8", "-preset", "veryfast"])
    last = None
    for t in times:
        if last is None or t <= trial.seconds + SPEED / FPS:
            film.pose(min(t, trial.seconds))
            film.cam.lookat[:], film.cam.distance, film.cam.azimuth, film.cam.elevation = NEAR[:3], NEAR[3], NEAR[4], NEAR[5]
            last = np.asarray(Image.fromarray(film.stage.picture(film.cam, CELL[0] * 2, CELL[1] * 2)).resize(CELL, Image.LANCZOS))
        out.append_data(last)
    out.close()
    return name


if __name__ == "__main__":
    folder_of_task = FOLDER.parent
    seeds = json.loads((folder_of_task / "task.json").read_text(encoding="utf-8"))["seeds"]
    with open(folder_of_task / "results" / "trials.csv", encoding="utf-8") as file:
        table = {(r["condition"], int(r["seed"])): r for r in csv.DictReader(file)}
    end = max(float(r["seconds"]) for r in table.values())
    times = list(np.arange(0, end + SPEED / FPS, SPEED / FPS)) + [end + 1] * (HOLD_S * FPS)
    if os.environ.get("SHEET"):
        times = [60.0, 180.0, end + 1]
    gap, top = (1920 - 8 * CELL[0]) // 3, 40
    with tempfile.TemporaryDirectory() as folder:
        jobs = [(NAMES[c].format(s), os.path.join(folder, f"{c}-{s}.mkv"), times) for c in BLOCKS for s in seeds]
        with ProcessPoolExecutor(5) as pool:
            for k, name in enumerate(pool.map(draw_one, jobs)):
                print(k + 1, name, flush=True)
        readers = [imageio.get_reader(path) for _, path, _ in jobs]
        films = [reader.iter_data() for reader in readers]
        master = os.path.join(folder, "wall.mp4")
        out = imageio.get_writer(master, fps=FPS, codec="libx264", quality=None, pixelformat="yuv420p", macro_block_size=8, output_params=["-crf", "10", "-preset", "veryfast"])
        pages = []
        for t in times:
            page = Image.new("RGB", (1920, 1080), INK)
            draw = ImageDraw.Draw(page)
            draw.text((gap, 20), f"Six pots before opening: 64 trials at the same time, {len(seeds)} kitchens in each block", fill="white", font=font[30], anchor="lm")
            draw.text((1920 - gap, 20), f"{min(t, end):.0f} s   Speed {SPEED}x", fill=GOLD, font=font[30], anchor="rm")
            for n, (condition, title) in enumerate(BLOCKS.items()):
                x0, y0 = gap + n % 2 * (4 * CELL[0] + gap), top + n // 2 * 520
                rows = [table[condition, s] for s in seeds]
                ended = [float(r["seconds"]) <= t for r in rows]
                won = sum(e and r["completed"] == "1" for e, r in zip(ended, rows))
                draw.text((x0, y0 + 12), title, fill=CREAM, font=font[20], anchor="lm")
                draw.text((x0 + 4 * CELL[0], y0 + 12), f"{won}/16 completed", fill=CREAM if not all(ended) else GREEN if won == 16 else RED, font=font[20], anchor="rm")
                for k, (seed, row) in enumerate(zip(seeds, rows)):
                    x, y = x0 + k % 4 * CELL[0], y0 + 25 + k // 4 * (CELL[1] - 7)
                    cell = Image.fromarray(np.asarray(next(films[n * 16 + k]))).crop((0, 4, CELL[0], CELL[1] - 3))
                    page.paste(cell, (x, y))
                    draw.rectangle((x, y, x + 32, y + 18), fill=INK)
                    draw.text((x + 16, y + 9), str(seed), fill="white", font=font[16], anchor="mm")
                    if ended[k]:
                        good = row["completed"] == "1"
                        color, text = GREEN if good else RED, f"{float(row['source_score']):.0f} of {Game(layout(seed)['dishes']).target}"
                        draw.rectangle((x, y, x + CELL[0] - 1, y + CELL[1] - 8), outline=color, width=3)
                        wide = draw.textlength(text, font[16]) + 14
                        draw.rectangle((x + CELL[0] - wide, y + CELL[1] - 29, x + CELL[0] - 1, y + CELL[1] - 8), fill=color)
                        draw.text((x + CELL[0] - wide / 2, y + CELL[1] - 18), text, fill=INK, font=font[16], anchor="mm")
            pages.append(page) if len(times) == 3 else out.append_data(np.asarray(page))
        out.close()
        for reader in readers:
            reader.close()
        if os.environ.get("SHEET"):
            sheet = Image.new("RGB", (1920, 3240))
            for k, page in enumerate(pages):
                sheet.paste(page, (0, 1080 * k))
            sys.exit(sheet.save(os.environ["SHEET"]))
        length = len(times) / FPS
        joined([master], OUT / "all-64-trials.mp4", 9.3 * 8e6 / length)
    print(f"all-64-trials.mp4, {length:.1f} s")
