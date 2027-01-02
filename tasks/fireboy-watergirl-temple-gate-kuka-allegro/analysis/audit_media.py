"""Decode both films, check the HUD against the logged events and inspect native-size stills."""

import argparse
import gzip
import hashlib
import json
import subprocess
from fractions import Fraction

import numpy as np
from PIL import Image, ImageDraw, ImageStat

from analysis.audit import OUT, ROOT, check
from analysis.highlights import VARIANTS, frames, selection
from env.fixtures import INDEX
from env.floorplan import Floorplan
from env.hud import inset, scorebar, ticker
from env.recording import read
from env.render import Track
from env.robot import HAND_TO_GRIP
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


def wrist_centre(camera, robot):
    """Project the nominal grip point into the crop used by the broadcaster."""
    direction = np.subtract(HAND_TO_GRIP, camera["eye_m"])
    right, up, back = direction @ np.array(camera["right_up_back_columns"])
    check(back < 0, "grip behind wrist camera")
    vfov = np.deg2rad(camera["vertical_fov_deg"])
    focal = camera["height"] / (2 * np.tan(vfov / 2))
    # ImageOps.fit scales uniformly before cropping symmetrically.
    scale = max(380 / camera["width"], 208 / camera["height"])
    x = round(190 - right / back * focal * scale)
    y = round(104 + up / back * focal * scale)
    check(12 <= x <= 368 and 40 <= y <= 196, "grip outside the unlabelled panel")
    return 900 + x, 72 + robot * 212 + y


def wrist_checks(track, cameras, times):
    """Select the quarter-second on each side of every qualified lift or release."""
    centres = [
        wrist_centre(cameras[name + "_wrist"], i)
        for i, name in enumerate(("fire", "water"))
    ]
    windows, by_frame = [], {}
    for event in track.events:
        if event["event"] not in ("gem_lifted", "gem_released"):
            continue
        robot = ROBOTS.index(event["robot"])
        check(GEMS.index(event["gem"]) % 2 == robot, "unexpected colour")
        selected = [
            n for n, (t, _) in enumerate(times) if -0.25 <= t - event["t"] < 0.25
        ]
        check(len(selected) == FPS // 2, "missing real-time wrist interval")
        row = {
            "gem": event["gem"],
            "event": event["event"],
            "t": event["t"],
            "first_frame": selected[0],
            "frames": len(selected),
            "min_colour_fraction": 1.0,
        }
        windows.append(row)
        for n in selected:
            by_frame.setdefault(n, []).append((robot, centres[robot], row))
    check(len(windows) == (12 if track.report["completed"] else 2), "wrist coverage")
    return windows, by_frame


def inspect_wrists(im, eyes, rate, scheduled):
    # A colour check detects a blank, occluded, misplaced or swapped feed.
    # The force detector and the geometric pad survey establish grip separately.
    for i, (x, y), row in scheduled:
        check(eyes[i] == "w" and rate == 1.0, "inactive wrist around " + row["gem"])
        patch = np.asarray(im.crop((x - 12, y - 12, x + 12, y + 12)), dtype=np.int16)
        colour = patch[:, :, 2 * i]
        other = np.maximum(patch[:, :, 1], patch[:, :, 2 - 2 * i])
        fraction = float(np.mean(colour - other >= 12))
        check(fraction > 0.5, "crystal colour missing in " + row["gem"] + " wrist view")
        row["min_colour_fraction"] = min(row["min_colour_fraction"], round(fraction, 4))


def audit_film(key, pages=False):
    path = DOWNLOADS / (key + ".mp4")
    count, duration = probe(path)
    data = read(OUT / "games" / (key + "-0.json.gz"))
    track = Track(data)
    edit = Edit(track)
    plan = Floorplan(track)
    times = list(edit.times(FPS))
    windows, scheduled = wrist_checks(track, data["cameras"], times)
    check(
        count == len(times) + 2 * FPS and abs(duration - count / FPS) < 1e-5,
        key + " timing",
    )
    check(0 < duration <= 240 if key == "win" else 20 <= duration <= 35, "running time")
    sensor_file = OUT / f"{key}-eyes.gz"
    source = np.frombuffer(gzip.decompress(sensor_file.read_bytes()), np.uint8).reshape(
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
    measurements, stamps = [], []
    seen = {}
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
            im = Image.frombytes("RGB", (WIDTH, HEIGHT), raw)
            pos = len(measurements)
            t, rate = times[min(pos, len(times) - 1)]
            cut, _, eyes = edit.scene(t)
            seen[eyes] = seen.get(eyes, 0) + 1
            inspect_wrists(im, eyes, rate, scheduled.get(pos, ()))
            measurements.append(
                inspect_frame(im, track, plan, t, rate, eyes, source[pos])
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
        "wrist_intervals": windows,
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
        originals = frames(picks, im.width)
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
