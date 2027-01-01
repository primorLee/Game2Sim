"""Decode both films, check the HUD against the logged events and inspect native-size stills."""

import argparse
import hashlib
import json
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageStat

from analysis.audit import OUT, ROOT, check
from env.hud import scorebar
from env.recording import read
from env.render import Track
from env.shots import Edit

DOWNLOADS = ROOT / "downloads"
MEDIA = ("whole_scene", "objects_closeup", "robot_at_work", "robot_camera")
WIDTH, HEIGHT, FPS = 1280, 720, 24


def probe(path):
    data = subprocess.check_output(
        ["ffprobe", "-loglevel", "error", "-show_streams", "-of", "json", str(path)]
    )
    streams = json.loads(data)["streams"]
    check(len(streams) == 1, "expected one silent video stream")
    stream = streams[0]
    check((stream["width"], stream["height"]) == (WIDTH, HEIGHT), "bad dimensions")
    check((stream["codec_name"], stream["pix_fmt"]) == ("h264", "yuv420p"), "codec")
    check(stream["avg_frame_rate"] == f"{FPS}/1", "unexpected frame rate")
    # Inspect top-level ISO-BMFF boxes instead of searching for strings in the bitstream.
    boxes = []
    with path.open("rb") as f:
        while header := f.read(8):
            size = int.from_bytes(header[:4], "big")
            boxes.append(header[4:])
            if size == 1:
                size = int.from_bytes(f.read(8), "big")
                check(size >= 16, "invalid extended box")
                f.seek(size - 16, 1)
            elif size == 0:
                break
            else:
                check(size >= 8, "invalid box")
                f.seek(size - 8, 1)
    check(boxes.index(b"moov") < boxes.index(b"mdat"), "missing fast start")
    return int(stream["nb_frames"]), float(stream["duration"])


def audit_film(key, pages=False):
    path = DOWNLOADS / (key + ".mp4")
    count, duration = probe(path)
    track = Track(read(OUT / "games" / (key + "-0.json.gz")))
    edit = Edit(track)
    times = list(edit.times(FPS))
    check(
        count == len(times) + 2 * FPS and abs(duration - count / FPS) < 1e-5,
        key + " timing",
    )
    moments = (
        [0.0]
        + [(a + b) / 2 for a, b in zip(edit.starts, edit.starts[1:] + [track.end])]
        + [track.end]
    )
    indices = {
        min(range(len(times)), key=lambda n: abs(times[n][0] - s)) for s in moments
    }
    pos = 0
    errors = []
    pip = []
    stamps = []
    args = [
        "ffmpeg",
        "-nostdin",
        "-xerror",
        "-loglevel",
        "error",
        "-i",
        str(path),
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-",
    ]
    with subprocess.Popen(args, stdout=subprocess.PIPE) as decoder:
        while raw := decoder.stdout.read(WIDTH * HEIGHT * 3):
            check(len(raw) == WIDTH * HEIGHT * 3, "truncated frame")
            rgb = np.frombuffer(raw, dtype=np.uint8).reshape((HEIGHT, WIDTH, 3))
            t, rate = times[min(pos, len(times) - 1)]
            frame = track.sample(t)
            expected = Image.new("RGB", (WIDTH, 80))
            scorebar(ImageDraw.Draw(expected, "RGBA"), frame["hud"], track, rate)
            # Luma is more stable than chroma for small coloured glyphs after 4:2:0 encoding.
            target = np.asarray(expected.convert("L")).astype(float)
            observed = rgb[:80].astype(float) @ [0.299, 0.587, 0.114]
            delta = np.abs(target - observed)
            # Check each field separately so a missing timer or a stale
            # score cannot hide behind a much larger unchanged text area.
            fields = (
                (36, 251),
                (252, 427),
                (429, 669),
                (671, 871),
                (873, 1024),
                (1026, 1160),
                (1162, 1240),
            )
            errors.append(
                max(
                    float(delta[:, a:b][target[:, a:b] > 110].mean()) for a, b in fields
                )
            )
            for x in (19, 1037):
                pip.append(float(rgb[575:701, x : x + 224].std()))
            if pages and pos in indices:
                im = Image.fromarray(rgb).resize((512, 288), Image.Resampling.LANCZOS)
                stamps.append(
                    (im, f"{pos:04}   {t:.3f} s   {edit.cuts[edit.scene(t)[0]][1]}")
                )
            pos += 1
        check(decoder.wait() == 0 and pos == count, key + " decode")
    print(
        f"{key}: {count} frames, {duration:.3f} s, {len(errors)} HUD checks, max glyph error {max(errors):.2f}, min inset contrast {min(pip):.2f}"
    )
    if pages:
        directory = ROOT / "recordings" / "inspection"
        directory.mkdir(parents=True, exist_ok=True)
        for i in range(0, len(stamps), 8):
            group = stamps[i : i + 8]
            page = Image.new("RGB", (1024, 310 * ((len(group) + 1) // 2)), "#132026")
            for j, (picture, caption) in enumerate(group):
                x, y = 512 * (j % 2), 310 * (j // 2)
                page.paste(picture, (x, y))
                ImageDraw.Draw(page).text((x + 10, y + 293), caption, fill="white")
            page.save(directory / f"{key}-{i // 8}.jpg", quality=95)
    check(
        max(errors) < 12,
        key
        + " HUD mismatch. Verify that Pillow uses the same font layout engine as at render time (RAQM for the release).",
    )
    check(min(pip) > 7, key + " blank inset")
    return {
        "width": WIDTH,
        "height": HEIGHT,
        "fps": FPS,
        "codec": "h264",
        "pixel_format": "yuv420p",
        "faststart": True,
        "bytes": path.stat().st_size,
        "frames": count,
        "seconds": duration,
        "checks": len(errors),
        "max_hud_mae": round(max(errors), 3),
        "min_inset_std": round(min(pip), 3),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def stills():
    report = {}
    for i, name in enumerate(MEDIA, 1):
        path = DOWNLOADS / f"issue_{i:02}_{name}.png"
        with Image.open(path) as picture:
            check(
                picture.format == "PNG" and picture.size == (WIDTH, HEIGHT), path.name
            )
            picture.load()
            report[path.name] = {
                "width": picture.width,
                "height": picture.height,
                "bytes": path.stat().st_size,
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
            check(min(ImageStat.Stat(picture.convert("RGB")).stddev) > 8, "flat still")
            print(
                path.name,
                picture.size,
                hashlib.sha256(path.read_bytes()).hexdigest()[:12],
            )
    webp = OUT / "win.webp"
    with Image.open(webp) as im:
        check(
            webp.stat().st_size < 2_000_000 and im.is_animated and im.n_frames >= 36,
            "bad preview",
        )
        ids = set()
        for i in range(im.n_frames):
            im.seek(i)
            ids.add(hashlib.sha256(im.convert("RGB").tobytes()).digest())
        check(len(ids) >= im.n_frames - 2, "duplicate highlights")
        report[webp.name] = {
            "width": im.width,
            "height": im.height,
            "frames": im.n_frames,
            "bytes": webp.stat().st_size,
            "sha256": hashlib.sha256(webp.read_bytes()).hexdigest(),
        }
        print(webp.name, im.size, im.n_frames, "frames", webp.stat().st_size, "bytes")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pages",
        action="store_true",
        help="write a contact sheet at the middle of every shot",
    )
    parser.add_argument("--only", choices=["win", "lose"])
    parser.add_argument(
        "--write",
        action="store_true",
        help="record verified media metadata and digests",
    )
    args = parser.parse_args()
    if args.only and args.write:
        parser.error("verify both movies before writing the report")
    report = {}
    for key in [args.only] if args.only else ["win", "lose"]:
        report[key + ".mp4"] = audit_film(key, args.pages)
    if not args.only:
        report.update(stills())
    if args.write:
        (OUT / "media.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8"
        )
