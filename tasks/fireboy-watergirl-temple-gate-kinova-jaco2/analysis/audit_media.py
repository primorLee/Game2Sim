"""Decode both films, check the HUD against the logged events and inspect native-size stills."""

import argparse
import gzip
import hashlib
import json
import subprocess
from fractions import Fraction
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageStat

from analysis.audit import OUT, ROOT, check
from analysis.highlights import VARIANTS, frames, selection
from env.fixtures import INDEX
from env.floorplan import Floorplan
from env.hud import inset, scorebar, ticker
from env.recording import read
from env.render import Track
from env.robot import pads
from env.rules import GATES, GEMS, MILESTONES, PLATES, ROBOTS, value
from env.shots import Edit

DOWNLOADS = ROOT / "downloads"
MEDIA = ("whole_scene", "objects_closeup", "robot_at_work", "robot_camera")
WIDTH, HEIGHT, FPS = 1280, 720, 24


def probe(path):
    data = subprocess.check_output(
        [
            "ffprobe",
            "-loglevel",
            "error",
            "-show_entries",
            "stream=codec_name,width,height,avg_frame_rate,r_frame_rate,pix_fmt,time_base,nb_frames,duration:frame=best_effort_timestamp",
            "-of",
            "json",
            str(path),
        ]
    )
    info = json.loads(data)
    streams = info["streams"]
    check(len(streams) == 1, "expected one silent video stream")
    stream = streams[0]
    check((stream["width"], stream["height"]) == (WIDTH, HEIGHT), "bad dimensions")
    check((stream["codec_name"], stream["pix_fmt"]) == ("h264", "yuv420p"), "codec")
    check(
        stream["r_frame_rate"] == stream["avg_frame_rate"] == f"{FPS}/1",
        "unexpected frame rate",
    )
    tick = Fraction(stream["time_base"])
    check(
        len(info["frames"]) == int(stream["nb_frames"])
        and all(
            row["best_effort_timestamp"] * tick * FPS == i
            for i, row in enumerate(info["frames"])
        ),
        "missing, repeated or shifted video timestamp",
    )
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


# Check each field separately. A wrong score must not be averaged away by
# the much wider dark background. Use luma for thin glyphs encoded at 4:2:0.
HEADER = (
    (12, 246),
    (250, 391),
    (398, 634),
    (642, 890),
    (896, 1033),
    (1036, 1162),
    (1169, 1274),
)


def contrast_mae(reference, decoded, mask):
    return float(np.abs(reference.astype(np.int16) - decoded)[mask].mean())


def read_marks(im, track, frame):
    """Read individual marks back from pixels without invoking the compositor.

    A single bad crystal, gate or dial can be invisible to a regional average.
    Use discrete log events for scores and interpolated mechanism travel for
    map indicators. All 25 marks must be correct on every decoded frame.
    """
    t = frame["t"]
    seated = set()
    for event in track.events:
        if event["t"] > t:
            break
        if event["event"] == "gem_deposited":
            seated.add(event["gem"])
        if event["event"] == "gem_removed":
            seated.discard(event["gem"])
        last = event
    for j in range(MILESTONES):
        lit = im.getpixel((665 + 16 * j, 45))[1] > 145
        check(lit == (j < last["milestones"]), f"milestone {j + 1} at {t}")
    for j, gem in enumerate(GEMS):
        x = 485 + 23 * j + 6 * (j // 2)
        lit = max(im.getpixel((x, 41))) > 130
        check(lit == (gem in seated), f"crystal {gem} at {t}")
    for j, gate in enumerate(GATES):
        x = 984 + 96 * j
        patch = im.crop((x - 3, 503, x + 9, 516))
        red, green, _ = ImageStat.Stat(patch).median
        decoded = "open" if green > red else "moving" if green > 150 else "closed"
        height = frame["bodies"][INDEX[gate]][2] - 0.003
        state = (
            "closed"
            if height <= 0.005
            else ("open" if height >= value("gate_travel") - 0.005 else "moving")
        )
        check(decoded == state, f"{gate} at {t} shows {decoded}, expected {state}")
    for j, plate in enumerate(PLATES):
        x = 994 + 119 * j
        red = np.asarray(im.crop((x, 706, x + 24, 709)))[:, :, 0]
        pixels = int(np.sum(red.mean(axis=0) > 148))
        travel = -frame["bodies"][INDEX[plate]][2] / value("button_travel")
        check(
            abs(pixels - 24 * max(0, min(1, travel))) <= 1.5, f"{plate} stroke at {t}"
        )
    check(last["score"] == frame["hud"]["score"], f"substep score at {t}")


def inspect_frame(im, track, plan, t, rate, eyes, lenses):
    frame = track.sample(t)
    hud = frame["hud"]
    read_marks(im, track, frame)
    expected = Image.new("RGB", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(expected, "RGBA")
    scorebar(draw, hud, track, rate)
    ticker(draw, track, hud)
    expected.paste(plan.show(frame), (900, 496))
    # The two lens indicators are translucent over an unknown camera image.
    # Compare their bright glyphs to a matte, and check the images separately.
    blank = np.zeros((208, 380, 3), dtype=np.uint8)
    dummy = {
        f"{role}_{k}": blank for role in ("fire", "water") for k in ("head", "wrist")
    }
    for i, lens in enumerate(eyes):
        inset(expected, draw, dummy, i, lens)
    ref = np.asarray(expected.convert("L"))
    gray = im.convert("L")
    decoded = np.asarray(gray)

    def glyphs(region, threshold=125):
        target = ref[region]
        return contrast_mae(target, decoded[region], target > threshold)

    hud_mae = max(glyphs(np.s_[4:66, x:y]) for x, y in HEADER)
    ticker_mae = max(
        glyphs(np.s_[663:695, x:y]) for x, y in ((27, 133), (150, 760), (766, 872))
    )
    badge_mae = max(glyphs(np.s_[y : y + 27, 907:1037]) for y in (72, 284))
    # Test gate states, geometry and the three load displays. Also evaluate
    # the ink around each current robot, including heading and carried gem.
    map_mae = max(
        glyphs(np.s_[a:b, 900:1280], 92)
        for a, b in ((496, 523), (523, 693), (693, 720))
    )
    moving = []
    for q in frame["q"]:
        from env.floorplan import S, xy

        u, v = xy(*q[:2])
        x, y = 900 + round(u / S), 496 + round(v / S)
        moving.append(glyphs(np.s_[y - 7 : y + 8, x - 7 : x + 8], 99))
    panel_mae, contrast = [], []
    for i, y in enumerate((100, 312)):
        region = gray.crop((900, y, 1280, y + 180))
        observed = np.asarray(region.resize((12, 6), Image.Resampling.BOX))
        panel_mae.append(float(np.abs(observed.astype(np.int16) - lenses[i]).mean()))
        contrast.append(float(np.asarray(region).std()))
    return (
        hud_mae,
        ticker_mae,
        badge_mae,
        map_mae,
        max(moving),
        max(panel_mae),
        min(contrast),
        float(
            np.asarray(
                gray.crop((0, 72, 896, 650)).resize((56, 36), Image.Resampling.BOX)
            ).std()
        ),
    )


def wrist_windows(track, edit, times):
    """Index each manipulation in the film, from contact through lift or release through rest."""
    windows = []
    for item in track.events:
        event = item["event"]
        if event not in ("gem_lifted", "gem_released"):
            continue
        gem, t = item["gem"], item["t"]
        role = ROBOTS.index(item["robot"])
        first = t
        if event == "gem_lifted":
            # Include the close before the qualifying lift, using the first
            # simultaneous three-tip reading from the archived 20 Hz trace.
            first = next(
                f["t"]
                for f in track.frames
                if min(f["contacts"][INDEX[gem]][pads(role)]) > value("finger_contact")
            )
            check(first < t, f"missing grasp before lift of {gem}")
        lo, hi = first - 0.20, t + 0.35
        frames = [n for n, (s, _) in enumerate(times) if lo <= s <= hi]
        check(
            frames
            and times[frames[0]][0] - lo <= 1 / FPS + 1e-6
            and hi - times[frames[-1]][0] <= 1 / FPS + 1e-6
            and all(
                times[n][1] == 1 and edit.scene(times[n][0])[2][role] == "w"
                for n in frames
            ),
            f"missing real-time wrist coverage for {event} of {gem}",
        )
        windows.append(
            dict(
                event=event,
                gem=gem,
                camera=item["robot"].removeprefix("jaco_") + "_wrist",
                time_s=t,
                event_frame=min(frames, key=lambda n: abs(times[n][0] - t)),
                first_frame=frames[0],
                last_frame=frames[-1],
            )
        )
    expected = GEMS if track.report["completed"] else GEMS[:2]
    for event in ("gem_lifted", "gem_released"):
        wanted = expected if event == "gem_lifted" or track.report["completed"] else ()
        actual = [w["gem"] for w in windows if w["event"] == event]
        check(sorted(actual) == sorted(wanted), f"missing {event} windows")
    return windows


def audit_film(key, pages=False, source=DOWNLOADS):
    path = source / (key + ".mp4")
    count, duration = probe(path)
    track = Track(read(OUT / "games" / (key + "-0.json.gz")))
    edit = Edit(track)
    plan = Floorplan(track)
    times = list(edit.times(FPS))
    check(
        count == len(times) + 2 * FPS and abs(duration - count / FPS) < 1e-5,
        key + " timing",
    )
    check(0 < duration <= 240 if key == "win" else 20 <= duration <= 35, "running time")
    sensor_file = OUT / f"{key}-eyes.gz"
    grids = np.frombuffer(gzip.decompress(sensor_file.read_bytes()), np.uint8).reshape(
        count, 2, 6, 12
    )
    moments = (
        [0.0]
        + [(a + b) / 2 for a, b in zip(edit.starts, edit.starts[1:] + [track.end])]
        + [
            event["t"]
            for event in track.events
            if event["event"]
            in (
                "button_pressed",
                "button_released",
                "gate_closed",
                "gem_lifted",
                "gem_released",
                "plate_latched",
                "lever_flipped",
            )
        ]
        + [track.end]
    )
    indices = {
        min(range(len(times)), key=lambda n: abs(times[n][0] - s)) for s in moments
    }
    windows = wrist_windows(track, edit, times)
    for window in windows:
        indices.update((window["first_frame"], window["last_frame"]))
    measurements, stamps = [], []
    seen = {}
    args = [
        "ffmpeg",
        "-nostdin",
        "-xerror",
        "-threads",
        "4",
        "-filter_threads",
        "1",
        "-loglevel",
        "error",
        "-i",
        str(path),
        "-threads",
        "1",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-",
    ]
    with subprocess.Popen(args, stdout=subprocess.PIPE) as decoder:
        while raw := decoder.stdout.read(WIDTH * HEIGHT * 3):
            check(len(raw) == WIDTH * HEIGHT * 3, "truncated frame")
            im = Image.frombytes("RGB", (WIDTH, HEIGHT), raw)
            pos = len(measurements)
            t, rate = times[min(pos, len(times) - 1)]
            cut, _, eyes = edit.scene(t)
            seen[eyes] = seen.get(eyes, 0) + 1
            measurements.append(
                inspect_frame(im, track, plan, t, rate, eyes, grids[pos])
            )
            if pages and pos in indices:
                stamps.append(
                    (
                        im.resize((512, 288), Image.Resampling.LANCZOS),
                        f"{pos:04}   {t:.3f} s   {edit.cuts[cut][1]}",
                    )
                )
        check(decoder.wait() == 0 and len(measurements) == count, key + " decode")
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
    values = np.array(measurements)
    metrics = {}
    for j, (label, limit) in enumerate(
        [
            ("hud", 12),
            ("ticker", 14),
            ("lens_label", 14),
            ("map", 10),
            ("pose", 13),
            ("inset", 4),
        ]
    ):
        worst = int(values[:, j].argmax())
        peak = float(values[worst, j])
        metrics["max_" + label + "_mae"] = round(peak, 3)
        check(peak < limit, f"{key} frame {worst} {label} luma error {peak:.3f}")
    check(values[:, 6].min() > 7, key + " blank sensor")
    check(values[:, 7].min() > 8, key + " blank main viewport")
    check("ww" in seen and "hh" in seen, key + " missing camera mode")
    print(f"{key}  {count} frames  {duration:.3f} s  {metrics}", flush=True)
    return {
        "width": WIDTH,
        "height": HEIGHT,
        "fps": FPS,
        "codec": "h264",
        "pixel_format": "yuv420p",
        "faststart": True,
        "constant_frame_timestamps": True,
        "audio_streams": 0,
        "bytes": path.stat().st_size,
        "frames": count,
        "seconds": duration,
        "checks": len(measurements),
        "individually_verified_marks": len(measurements)
        * (MILESTONES + len(GEMS) + len(GATES) + len(PLATES)),
        "shots": len(edit.cuts),
        "camera_pairs": seen,
        "realtime_wrist_windows": windows,
        "min_main_std": round(float(values[:, 7].min()), 3),
        **metrics,
        "min_inset_std": round(float(values[:, 6].min()), 3),
        "lens_grid_sha256": hashlib.sha256(sensor_file.read_bytes()).hexdigest(),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def verify_native(picture):
    live = json.loads((OUT / "live.json").read_text())
    track = Track(read(OUT / "games" / "win-0.json.gz"))
    check(
        len(live) >= 15
        and all(
            e["hud_matches"]
            and max(e["max_joint_delta"], e["max_body_translation_delta_m"]) < 0.003
            for e in live.values()
        ),
        "live vs headless",
    )
    point = live["release"]
    f = track.sample(point["t"])
    check(all(a.startswith("deposit ") for a in f["actions"]), "not depositing")
    for i, role in enumerate(("fire", "water")):
        for j, lens in enumerate(("head", "wrist")):
            patch = picture.crop((640 * j, 360 * i, 640 * (j + 1), 360 * (i + 1)))
            digest = hashlib.sha256(patch.tobytes()).hexdigest()
            check(
                point["rgb_sha256"][f"{role}_{lens}"] == digest,
                "modified native camera",
            )
    return {
        "native_pixel_hashes_verified": 4,
        "time_s": point["t"],
        "live_checkpoints": len(live),
    }


def stills(source=DOWNLOADS):
    report = {}
    for i, name in enumerate(MEDIA, 1):
        path = source / f"issue_{i:02}_{name}.png"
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
            if name == "robot_camera":
                report[path.name].update(verify_native(picture))
            check(min(ImageStat.Stat(picture.convert("RGB")).stddev) > 8, "flat still")
            print(
                path.name,
                picture.size,
                hashlib.sha256(path.read_bytes()).hexdigest()[:12],
            )
    webp = OUT / "win.webp"
    with Image.open(webp) as im:
        check(
            webp.stat().st_size < 4_000_000 and im.is_animated and im.n_frames >= 36,
            "bad preview",
        )
        step = dict(VARIANTS)[im.width]
        picks = selection(step)
        check(len(picks) == im.n_frames and im.info.get("loop") == 0, "preview timing")
        originals = frames(picks, im.width, source / "win.mp4")
        ids = set()
        errors = []
        for i in range(im.n_frames):
            im.seek(i)
            error = np.abs(
                np.array(im.convert("L"), dtype=np.int16)
                - np.asarray(originals[i].convert("L"))
            ).mean()
            errors.append(float(error))
            expected_ms = 1250 if i == im.n_frames - 1 else round(1000 * step / FPS)
            check(im.info["duration"] == expected_ms, f"preview timing at {i}")
            ids.add(hashlib.sha256(im.convert("RGB").tobytes()).digest())
        check(len(ids) >= im.n_frames - 2, "duplicate highlights")
        check(max(errors) < 12, "preview differs from the selected movie frames")
        report[webp.name] = {
            "max_excerpt_mae": round(max(errors), 3),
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
    parser.add_argument(
        "--source",
        type=Path,
        default=DOWNLOADS,
        help="folder containing both movies and four plates (default: downloads)",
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
        report[key + ".mp4"] = audit_film(key, args.pages, args.source)
    if not args.only:
        report.update(stills(args.source))
    if args.write:
        (OUT / "media.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8"
        )
