"""Make a compact animated figure from the published seed-zero film, in time order."""

import io
import subprocess
from pathlib import Path

from PIL import Image

from env.recording import read
from env.render import Track
from env.shots import Edit

ROOT = Path(__file__).resolve().parents[1]
BUDGET = 3_870_000
# Intervals are measured in the simulation clock, then mapped to video frames.
# Stay on one lens for each excerpt. Hold the terminal HUD for reading.
CLIPS = [
    (0.0, 1.28),  # six chambers
    (5.42, 7.57),  # both hands close and lift the first pair
    (20.01, 21.05),  # loaded passage
    (27.70, 28.71),  # return plate
    (50.48, 51.83),  # both first releases and bed support
    (63.78, 64.78),  # lever
    (79.07, 81.06),  # guarded wings
    (86.22, 88.16),  # sapphire
    (127.10, 128.10),  # bumper contact
    (166.04, 168.04),  # last ruby in transit
    (195.62, 196.62),  # third gate
    (208.34, 209.89),  # both final releases
    (217.80, 218.80),  # simultaneous exit
]
VARIANTS = ((736, 4), (704, 4), (672, 4), (608, 4))


def selection(step):
    track = Track(read(ROOT / "results/games/win-0.json.gz"))
    timeline = list(Edit(track).times(24))
    picks = []
    for start, end in CLIPS:
        excerpt = [n for n, (t, _) in enumerate(timeline) if start <= t <= end]
        if not excerpt:
            raise ValueError(f"missing film interval {start} to {end}")
        picks.extend(excerpt[::step])
    if picks[-1] != len(timeline) - 1:
        picks.append(len(timeline) - 1)
    if picks != sorted(set(picks)):
        raise ValueError("overlapping excerpts")
    return picks


def frames(picks, width, movie=ROOT / "downloads/win.mp4"):
    height = width * 9 // 16
    # Keep the expression tree shallow on FFmpeg builds that cap parser depth.
    tests = [f"eq(n\\,{n})" for n in picks]
    select = "+".join(
        "(" + "+".join(tests[i : i + 8]) + ")" for i in range(0, len(tests), 8)
    )
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-threads",
            "4",
            "-filter_threads",
            "1",
            "-i",
            str(movie),
            "-threads",
            "1",
            "-vf",
            f"select={select},scale={width}:{height}:flags=lanczos",
            "-fps_mode",
            "passthrough",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ]
    )
    stride = width * height * 3
    if len(raw) != len(picks) * stride:
        raise RuntimeError("film and state-log timing differ")
    return [
        Image.frombytes("RGB", (width, height), raw[i : i + stride])
        for i in range(0, len(raw), stride)
    ]


def encode(images, quality, step):
    buf = io.BytesIO()
    durations = [round(1000 * step / 24)] * (len(images) - 1) + [1250]
    images[0].save(
        buf,
        "WEBP",
        save_all=True,
        append_images=images[1:],
        loop=0,
        duration=durations,
        quality=quality,
        method=4,
        minimize_size=True,
        allow_mixed=False,
    )
    return buf.getvalue()


def main():
    out = ROOT / "results/win.webp"
    for width, step in VARIANTS:
        picks = selection(step)
        images = frames(picks, width)
        for quality in (72, 68, 64, 60, 56):
            data = encode(images, quality, step)
            print(width, len(picks), quality, len(data), flush=True)
            if len(data) <= BUDGET:
                with Image.open(io.BytesIO(data)) as preview:
                    if preview.n_frames != len(picks) or preview.info["loop"] != 0:
                        raise RuntimeError("preview lost animation")
                    preview.seek(preview.n_frames - 1)
                    preview.load()
                out.write_bytes(data)
                return
    raise RuntimeError("could not meet the size budget")


if __name__ == "__main__":
    main()
