"""Film a recorded temple run using RTX for all five views and Pillow for the score strip."""

import argparse
import gzip
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from env.floorplan import Floorplan
from env.hud import PANEL, WHITE, composite, text
from env.recording import read
from env.render import Projection, Track
from env.shots import Edit
from env.temple_env import CAMERAS

# Supersample the main lens at exactly 896:648. Both robot rigs stay native.
FILM_CAMERAS = {**CAMERAS, "overview": (1344, 972)}


@contextmanager
def encoder(path, fps):
    draft = path.with_suffix(".partial.mp4")
    args = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x720",
        "-framerate",
        str(fps),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "15",
        "-preset",
        "medium",
        "-threads",
        "6",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(draft),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as child:
        try:
            yield child.stdin
        finally:
            child.stdin.close()
            child.wait()
        if child.returncode:
            raise subprocess.CalledProcessError(child.returncode, args)
    draft.replace(path)


def storyboard(edit, projector, out, settle=24, edges=False):
    """A contact sheet and individually inspectable frames at every cut."""
    floorplan = Floorplan(edit.track)
    sheet = None
    shots = [0.0] + [
        (s + e) * 0.5 for s, e in zip(edit.starts, edit.starts[1:] + [edit.track.end])
    ]
    shots.append(edit.track.end)
    if edges:
        shots = sorted(
            [*edit.starts, *(t - 0.01 for t in edit.starts[1:]), edit.track.end]
        )
    for i, t in enumerate(shots):
        cut, view, eyes = edit.scene(t)
        name = edit.cuts[cut][1]
        frame = edit.track.sample(t)
        views = projector.show(frame, view, max(48, settle) if i == 0 else settle)
        rate = edit.rate(t)
        image = composite(views, frame, floorplan, eyes, rate)
        tag = f"{i:02d}_{name}_{t:.2f}"
        print(tag, flush=True)
        image.save(out / (tag + ".png"))
        small = image.resize((480, 270), Image.Resampling.LANCZOS)
        d = ImageDraw.Draw(small, "RGBA")
        d.rectangle((8, 35, 156, 56), fill=PANEL)
        text(d, 13, 46, tag, 14, WHITE)
        if i % 8 == 0:
            sheet = Image.new("RGB", (960, 270 * ((min(8, len(shots) - i) + 1) // 2)))
        sheet.paste(small, (480 * (i % 2), 270 * ((i % 8) // 2)))
        if i % 8 == 7 or i == len(shots) - 1:
            sheet.save(out / f"page{i // 8}.jpg", quality=94)


def lens_samples(views, eyes):
    """A small uncompressed luma grid per selected RTX image, before the compositor.

    Omit the top 28 display rows reserved for the lens name. The media audit
    can then check both decoded panels against the original sensors on every
    frame, including time-lapse and the terminal pause.
    """
    samples = bytearray()
    for role, code in zip(("fire", "water"), eyes):
        key = role + ("_wrist" if code == "w" else "_head")
        gray = Image.fromarray(views[key]).convert("L")
        panel = ImageOps.fit(gray, (380, 208), Image.Resampling.LANCZOS)
        samples.extend(
            panel.crop((0, 28, 380, 208))
            .resize((12, 6), Image.Resampling.BOX)
            .tobytes()
        )
    return samples


def film(edit, projector, path, times, fps, settle, sensors=None):
    floorplan = Floorplan(edit.track)
    beginning = time.monotonic()
    grids = bytearray()
    previous = None
    tail = 0
    with encoder(path, fps) as pipe:
        for n, (t, rate) in enumerate(times):
            cut, view, eyes = edit.scene(t)
            frame = edit.track.sample(t)
            samples = (
                max(settle, 48 if previous is None else 22)
                if cut != previous
                else settle
            )
            views = projector.show(frame, view, samples)
            if sensors:
                grids.extend(lens_samples(views, eyes))
            rgb = composite(views, frame, floorplan, eyes, rate).tobytes()
            pipe.write(rgb)
            if n % 50 == 0 or cut != previous:
                elapsed = time.monotonic() - beginning
                print(
                    f"{n + 1}/{len(times)}  t={t:.3f}  {edit.cuts[cut][1]}  {eyes}  "
                    f"{elapsed:.1f}s elapsed, {(n + 1) / elapsed:.2f} fps",
                    flush=True,
                )
            previous = cut
        if frame["hud"]["ended"]:
            tail = fps * 2
            for _ in range(tail):
                pipe.write(rgb)
    if sensors:
        sensors.parent.mkdir(parents=True, exist_ok=True)
        grids.extend(grids[-144:] * tail)
        sensors.write_bytes(gzip.compress(bytes(grids), mtime=0))
    print(
        f"{path}: {len(times) + tail} frames, {(len(times) + tail) / fps:.3f} s, "
        f"{time.monotonic() - beginning:.1f}s rendering",
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("--name", default=None)
    parser.add_argument(
        "--sensors", type=Path, help="save gzipped 12×6 luma references for both insets"
    )
    parser.add_argument("--out", type=Path, default=Path("downloads"))
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--samples", type=int, choices=(2, 4), default=4)
    parser.add_argument(
        "--settle", type=int, default=6, help="RTX updates per delivered frame"
    )
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument(
        "--duration", type=float, help="interval to film in simulation seconds"
    )
    parser.add_argument(
        "--realtime", action="store_true", help="disable labelled fast forward"
    )
    parser.add_argument(
        "--storyboard", action="store_true", help="render a full-size still per shot"
    )
    parser.add_argument(
        "--edges", action="store_true", help="sample both ends of each storyboard shot"
    )
    args = parser.parse_args()
    track = Track(read(args.record))
    args.out.mkdir(exist_ok=True, parents=True)
    edit = Edit(track)
    stop = None if args.duration is None else args.start + args.duration
    times = list(edit.times(args.fps, args.start, stop, args.realtime))
    name = args.name or args.record.name.split("-")[0]
    projector = Projection(track.layout, FILM_CAMERAS, args.samples)
    if args.storyboard:
        storyboard(edit, projector, args.out, max(args.settle, 14), args.edges)
    else:
        film(
            edit,
            projector,
            args.out / (name + ".mp4"),
            times,
            args.fps,
            args.settle,
            args.sensors,
        )


if __name__ == "__main__":
    main()
