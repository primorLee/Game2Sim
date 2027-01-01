"""Makes a video of a trial from its recorded poses. Nothing is played again.

    MUJOCO_GL=egl python tools/video.py <plan> <seed> <out.mp4> [rule_off]

Needs pillow and ffmpeg besides the packages of env/requirements.txt.
"""

import json
import subprocess
import sys
from pathlib import Path

import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FOLDER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FOLDER))

from env.level import make  # noqa: E402
from env.scene import build  # noqa: E402
from env.trial import crates_of  # noqa: E402

FPS, FAST, TAIL_S = 20, 4, 6


def main(plan, seed, out, *off):
    seed = int(seed)
    name = "-".join([plan, str(seed), *(rule + "_off" for rule in off)])
    rows = np.load(FOLDER / "recordings" / f"{name}.npz")["rows"]
    condition = {"farthest_first": "win", "pull_it_back": "shortcut"}.get(plan, "lose_rule_off" if off else "lose")
    trace = next((FOLDER / "results" / "traces").glob(f"{condition}-{seed}*.jsonl"))
    events = [json.loads(line) for line in trace.read_text(encoding="utf-8").splitlines()]
    events = [e for e in events if "event" in e]
    last = next((e["t"] for e in events if e["event"] in ("completed", "the plan stops")), rows[-1, 0]) + TAIL_S
    model = build(make(seed, crates_of(seed)))
    data, view = mujoco.MjData(model), mujoco.MjvCamera()
    view.lookat[:], view.distance, view.azimuth, view.elevation = (3.3, 2.0, 0.2), 10.5, 90, -62
    font = ImageFont.load_default(26)
    film = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720", "-r", str(FPS), "-i", "-",
                             "-pix_fmt", "yuv420p", "-crf", "26", out], stdin=subprocess.PIPE)
    with mujoco.Renderer(model, 720, 1280) as renderer:
        for row in rows[rows[:, 0] <= last][::FAST]:
            data.qpos[:] = row[1:]
            mujoco.mj_forward(model, data)
            renderer.update_scene(data, view)
            picture = Image.fromarray(renderer.render())
            past = [e for e in events if e["t"] <= row[0] and e["event"] != "pushed"]
            told = f"{past[-1]['event']}{': ' + past[-1]['reason'] if 'reason' in past[-1] else ''}" if past else ""
            score = next((e["score"] for e in reversed(events) if e["t"] <= row[0]), 0)
            ImageDraw.Draw(picture).text((20, 16), f"{plan}, seed {seed}   {row[0]:5.1f} s   score {score}   speed x{FAST}\n{told}", fill="white", font=font,
                                         stroke_width=2, stroke_fill="black")
            film.stdin.write(np.asarray(picture).tobytes())
    film.stdin.close()
    sys.exit(film.wait())


if __name__ == "__main__":
    main(*sys.argv[1:])
