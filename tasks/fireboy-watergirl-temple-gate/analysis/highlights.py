"""Make a compact animated figure from the published seed-zero film, in time order."""

import io
import subprocess
from pathlib import Path

from PIL import Image

from env.recording import read
from env.render import Track
from env.shots import Edit

ROOT = Path(__file__).resolve().parents[1]
BUDGET = 3_780_000
# Intervals are measured in the simulation clock, then mapped to video frames.
# Stay on one lens for each excerpt. Hold the terminal HUD for reading.
CLIPS = [
    (0.0, 1.28),  # six chambers
    (4.76, 5.76),  # first grip
    (17.99, 19.03),  # loaded passage
    (25.68, 26.69),  # return plate
    (47.14, 48.14),  # first deposit
    (56.02, 57.02),  # lever
    (69.41, 71.40),  # guarded wings
    (75.52, 76.52),  # sapphire
    (112.50, 113.50),  # bumper contact
    (149.42, 151.42),  # last ruby in transit
    (179.00, 180.00),  # third gate
    (190.82, 191.87),  # final reliquary
    (198.26, 199.26),  # simultaneous exit
]
VARIANTS = ((800, 3), (736, 3), (704, 3), (672, 4), (608, 4))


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


def frames(picks, width):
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
            "-i",
            str(ROOT / "downloads/win.mp4"),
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
        for quality in (76, 68, 60, 52):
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
