"""Decode every output frame. Compare both images and produce indexed evidence."""

import base64
from pathlib import Path
from statistics import mean

from PIL import Image, ImageDraw

from .frame import ACCENT, INK, WHITE, write
from .movie import save
from .timing import check, digest, load, need, rows, timeline


def residual(image, expected):
    raw = image.resize((16, 9), Image.Resampling.BOX).tobytes()
    truth = base64.b64decode(expected, validate=True)
    need(len(truth) == len(raw), "Invalid reference fingerprint")
    return sum(abs(a - b) for a, b in zip(raw, truth)) / len(raw)


def inspect(folder, *, complete=True, check_pixels=True):
    import imageio_ffmpeg as ff

    folder = Path(folder)
    manifest = load(folder / "trial.json")
    edited = load(folder / "edit.json")
    record = rows(folder / "frames.jsonl")
    player = rows(folder / "player.jsonl")
    robot = rows(folder / "robot.jsonl")
    movie = folder / "film.mp4"
    if complete:
        need(edited["complete"], "Only a preview was rendered")
        cuts = check(manifest, player, robot, selected=True)
    else:
        cuts = timeline(manifest)[: edited["live"]]
    n = len(record)
    need(n == edited["frames"] == len(cuts) + edited["hold"], "Wrong number of source rows")
    fps = manifest["fps"]
    need(n >= 24, "At least 24 frames needed for the contact sheet")
    movie_frames = ff.read_frames(str(movie), pix_fmt="rgb24", output_params=["-threads", "2"])
    video = next(movie_frames)
    need(list(video["size"]) == manifest["canvas"], "Encoded resolution differs from manifest")
    need(abs(video["fps"] - fps) < 0.001, "Frame rate differs from manifest")
    need(not video.get("audio_codec"), "This workflow expects a silent export")
    grid = [round(i * (n - 1) / 23) for i in range(24)]
    contacts = [
        i
        for i, row in enumerate(record)
        if row["phase"].endswith("• grip")
        and (i == n - 1 or row["phase"] != record[i + 1]["phase"])
    ]
    extras = sorted(set(contacts + list(range(0, n, 10 * fps)) + [n - 1]))
    thumbs = {}
    metrics = [[], []]
    seen = 0
    for i, data in enumerate(movie_frames):
        need(i < n, "More decoded frames than source rows")
        row = record[i]
        j = min(i, len(cuts) - 1)
        cut = cuts[j]
        need(
            (row["source"], row["tick"], row["speed"], row["index"])
            == (cut.frame, cut.tick, cut.speed, i),
            f"Edit decision mismatch at {i}",
        )
        need(
            row["score"] == player[j]["score"] == robot[j]["score"], f"Score drift at frame {i}"
        )
        need(
            row["points"] == player[j].get("points") == robot[j].get("points"),
            f"Points drift at {i}",
        )
        img = Image.frombytes("RGB", video["size"], data)
        if check_pixels:
            x, y, w, h = robot[j]["rect"]
            for v, (image, key) in enumerate(
                ((img, "main"), (img.crop((x, y, x + w, y + h)), "inset"))
            ):
                error = residual(image, row[key])
                need(error < 14.0, f"Large decoded {key} difference {error:.2f} at frame {i}")
                metrics[v].append(error)
        if i in grid or i in extras:
            thumbs[i] = img.resize(
                (480, round(480 * img.height / img.width)), Image.Resampling.LANCZOS
            )
        seen += 1
    need(seen == n, f"Expected {n} encoded frames, decoded {seen}")
    for name, indices in (("sheet", grid), ("grips", extras)):
        w, h = thumbs[0].size
        sheet = Image.new(
            "RGB", ((w + 6) * 4 + 6, (h + 37) * ((len(indices) + 3) // 4) + 6), INK
        )
        d = ImageDraw.Draw(sheet)
        index = []
        for j, i in enumerate(indices):
            x, y = (j % 4) * (w + 6) + 6, (j // 4) * (h + 37) + 6
            sheet.paste(thumbs[i], (x, y))
            row = record[i]
            info = {
                "tile": j + 1,
                "frame": i,
                "video_s": i / fps,
                "source_s": row["tick"] / manifest["hz"],
                "score": row["score"],
                "points": row["points"],
                "phase": row["phase"],
            }
            index.append(info)
            write(
                d,
                x + 6,
                y + h + 15,
                f"{j + 1:02}    film {info['video_s']:6.2f}s    sim {info['source_s']:6.2f}s",
                15,
                WHITE,
                "mono",
            )
            write(
                d,
                x + w - 6,
                y + h + 15,
                f"Score {info['score']}",
                15,
                ACCENT,
                "bold",
                "rm",
                111,
            )
        sheet.save(folder / (name + ".jpg"), quality=93, subsampling=0)
        save(folder / (name + ".json"), index)
    report = dict(
        id=manifest["trial"],
        sha256=digest(movie),
        frames=n,
        size=list(video["size"]),
        fps=fps,
        duration=n / fps,
        preview=not complete,
        grips=len(contacts),
        timed_sheet=len(grid),
        extra_samples=len(extras),
        checked_key_events=sum(e["tick"] <= cuts[-1].tick for e in manifest["events"]),
        pixels_checked=check_pixels,
    )
    if check_pixels:
        report["decoded_mean_absolute_rgb_error"] = {
            k: {"mean": round(mean(v), 4), "maximum": round(max(v), 4)}
            for k, v in zip(("player", "robot"), metrics)
        }
    save(folder / "audit.json", report)
    return report
