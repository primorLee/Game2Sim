"""Lossless intermediate and a reproducible, silent H.264 delivery copy."""

import json
import os
import subprocess
from contextlib import contextmanager
from pathlib import Path

from .timing import need


@contextmanager
def master(path, size, fps):
    import imageio_ffmpeg

    width, height = size
    args = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        f"{width}x{height}",
        "-framerate",
        str(fps),
        "-i",
        "pipe:0",
        "-an",
        "-map_metadata",
        "-1",
        "-c:v",
        "libx264rgb",
        "-threads",
        "4",
        "-preset",
        "ultrafast",
        "-crf",
        "0",
        str(path),
    ]
    ff = subprocess.Popen(args, stdin=subprocess.PIPE)
    try:

        def write(frame):
            need(
                frame.size == tuple(size) and frame.mode == "RGB", "Inconsistent master format"
            )
            ff.stdin.write(frame.tobytes())

        yield write
    finally:
        ff.stdin.close()
        if ff.wait() != 0:
            raise RuntimeError("Master encoder failed")


def compress(folder, mb=29, preset="slow", threads=5):
    import imageio_ffmpeg

    folder = Path(folder)
    spec = json.loads((folder / "edit.json").read_text())
    duration = spec["frames"] / spec["fps"]
    need(0 < duration <= 300, "Duration outside the five-minute limit")
    need(mb >= 1, "Supply at least one megabyte")
    rate = int((mb * 0.992 * 8000 - 580) / duration)
    common = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-y",
        "-loglevel",
        "error",
        "-i",
        str(folder / "master.mkv"),
        "-an",
        "-map_metadata",
        "-1",
        "-c:v",
        "libx264",
        "-threads",
        str(threads),
        "-vf",
        "scale=iw:ih:out_color_matrix=bt709:flags=lanczos,format=yuv420p",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_primaries",
        "bt709",
        "-g",
        str(3 * spec["fps"]),
        "-b:v",
        f"{min(rate, 17000)}k",
        "-preset",
        preset,
        "-passlogfile",
        str(folder / "passes"),
    ]
    subprocess.run(common + ["-pass", "1", "-f", "null", os.devnull], check=True)
    subprocess.run(
        common + ["-pass", "2", "-movflags", "+faststart", str(folder / "film.mp4")], check=True
    )
    return (folder / "film.mp4").stat().st_size


def save(path, value):
    path = Path(path)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def line(f, row):
    f.write(json.dumps(row, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n")
