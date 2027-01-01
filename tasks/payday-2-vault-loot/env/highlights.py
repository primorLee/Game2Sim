"""Make a small animated README excerpt from the 24 fps seed-zero win film."""

import argparse
import subprocess
from io import BytesIO
from pathlib import Path

from PIL import Image

from env.recording import read
from env.render import Track
from env.shots import Edit

# Simulation time windows in the complete seed-zero edit, in chronological order.
RANGES = (
    (0.38, 2.45),
    (3.15, 4.92),
    (9.45, 11.76),
    (12.04, 12.63),
    (21.73, 24.23),
    (24.67, 27.03),
    (38.52, 41.13),
    (51.19, 57.89),
    (71.55, 74.13),
    (150.15, 151.08),
    (269.19, 270.59),
    (340.93, 342.79),
    (344.98, 346.73),
)


def select_frames(movie, track, every=6):
    indices = {
        i
        for i, (t, _) in enumerate(Edit(track).times(24))
        if i % every == 0 and any(a <= t <= b for a, b in RANGES)
    }
    indices.add(len(list(Edit(track).times(24))) - 1)
    w, h = 896, 504
    select = "+".join(f"eq(n,{i})" for i in sorted(indices))
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-threads",
        "4",
        "-filter_threads",
        "1",
        "-i",
        str(movie),
        "-vf",
        f"select='{select}',scale={w}:{h}:flags=lanczos",
        "-fps_mode",
        "passthrough",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    ]
    frames = []
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as reader:
        while buf := reader.stdout.read(w * h * 3):
            frames.append(Image.frombytes("RGB", (w, h), buf))
        if reader.wait() or len(frames) != len(indices):
            raise ValueError("expected the complete 24 fps win film")
    return frames


def encode(frames, out):
    """Use a fixed byte budget even if the renderer or libwebp changes."""
    for width, quality in ((896, 82), (896, 73), (832, 68), (768, 63), (704, 60), (640, 57)):
        some = [im.resize((width, width * 9 // 16), Image.Resampling.LANCZOS) for im in frames]
        data = BytesIO()
        some[0].save(
            data,
            "WEBP",
            save_all=True,
            append_images=some[1:],
            loop=0,
            method=5,
            duration=[142] * (len(some) - 1) + [1350],
            quality=quality,
        )
        if data.tell() < 4_000_000:
            out.parent.mkdir(exist_ok=True, parents=True)
            out.write_bytes(data.getvalue())
            print(f"{out}  {len(some)} frames  {width}px  quality {quality}  {data.tell()} bytes")
            return
    raise RuntimeError("could not reach the README byte budget")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", type=Path, default=Path("results/games/win-0.json.gz"))
    parser.add_argument("--movie", type=Path, default=Path("downloads/win.mp4"))
    parser.add_argument("--out", type=Path, default=Path("results/win.webp"))
    parser.add_argument("--every", type=int, default=6, help="spacing in frames of the 24 fps edit")
    args = parser.parse_args()
    if args.every < 1:
        parser.error("--every must be positive")
    track = Track(read(args.record))
    if (track.plan, track.seed) != ("wait_in_cover_and_haul", 0):
        raise ValueError("the excerpt times are for the seed-zero win")
    encode(select_frames(args.movie, track, args.every), args.out)


if __name__ == "__main__":
    main()
