"""Read the two scores and the six countdown digits from every decoded film frame.

Layout-specific check for 1600 x 900 films with this scoreboard design.
Uses the digit shapes in DejaVu Sans Mono Bold, without reading a HUD value
until after classification. A missing or ambiguous display fails the check.
"""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

X, Y, W, H = 1392, 32, 176, 118


def masks(y, size, patterns):
    font = ImageFont.truetype("DejaVuSansMono-Bold.ttf", size)
    data = []
    for pattern in patterns:
        layer = Image.new("L", (W, H))
        ImageDraw.Draw(layer).text(
            (1553 - X, y - Y), pattern, anchor="rm", font=font, fill=255
        )
        data.append(np.asarray(layer).reshape(-1))
    pixels = np.stack(data).astype(float)
    # Restrict recognition to the bounding rectangle of a field.
    # Preserve antialiasing so 0 and 8 remain separable after compression.
    yy, xx = np.nonzero(pixels.max(0).reshape(H, W) > 4)
    select = (
        np.arange(W * H)
        .reshape(H, W)[yy.min() : yy.max() + 1, xx.min() : xx.max() + 1]
        .reshape(-1)
    )
    pixels = pixels[:, select]
    pixels -= pixels.mean(1, keepdims=True)
    return select, pixels / np.linalg.norm(pixels, axis=1, keepdims=True)


def templates():
    yield masks(55, 26, [f"{k} / 5" for k in range(6)])
    yield masks(92, 21, [f"{k * 20} / 100" for k in range(6)])
    for j in (0, 1, 3, 4, 6, 7):
        yield masks(129, 19, [" " * j + str(k) + " " * (7 - j) for k in range(10)])


def classify(frame, fields):
    values = []
    margins = []
    for select, choices in fields:
        seen = frame[select].astype(float)
        seen -= seen.mean()
        scores = choices @ seen / max(1.0, np.linalg.norm(seen))
        winner = int(np.argmax(scores))
        second, first = np.partition(scores, -2)[-2:]
        if first < 0.75 or first - second < 0.01:
            raise ValueError(f"Indistinct field {len(values)}, correlations {scores}")
        margins.append(round(float(first - second), 5))
        values.append(winner)
    minute, second, centi = [a * 10 + b for a, b in zip(values[2::2], values[3::2])]
    if second >= 60:
        raise ValueError("Invalid countdown")
    return [values[0], values[1] * 20, (minute * 60 + second) * 100 + centi], margins


def read(folder):
    m = json.loads((folder / "trial.json").read_text())
    if m["hz"] != 100 or m["fps"] != 20:
        raise ValueError("Unexpected clock")
    film = folder / "film.mp4"
    sha = hashlib.sha256(film.read_bytes()).hexdigest()
    report = json.loads((folder / "verified.json").read_text())
    if (
        report["sha256"] != sha
        or report["size"] != [1600, 900]
        or report["id"] != m["trial"]
    ):
        raise ValueError("First run video/verify.py on this film")
    fields = list(templates())
    cmd = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-loglevel",
        "error",
        "-nostdin",
        "-threads",
        "2",
        "-i",
        str(film),
        "-vf",
        f"crop={W}:{H}:{X}:{Y},format=gray",
        "-threads",
        "1",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "gray",
        "pipe:1",
    ]
    n = 0
    transitions = []
    worst = []
    prev = None
    process_args = {"stdout": subprocess.PIPE}
    with (
        (folder / "frames.jsonl").open() as lines,
        subprocess.Popen(cmd, **process_args) as process,
    ):
        try:
            for line in lines:
                chunk = process.stdout.read(W * H)
                if len(chunk) != W * H:
                    raise ValueError(f"Missing frame {n}")
                got, margins = classify(np.frombuffer(chunk, dtype=np.uint8), fields)
                meta = json.loads(line)
                expected = [meta["score"], meta["points"], m["limit"] - meta["tick"]]
                if meta["index"] != n or got != expected:
                    raise ValueError(
                        f"Image {n} shows {got}, manifest requires {expected}"
                    )
                if prev != got[:2]:
                    transitions.append(dict(frame=n, score=got[0], points=got[1]))
                prev = got[:2]
                worst.append(margins)
                n += 1
            if process.stdout.read(1):
                raise ValueError("More pictures than records")
        except BaseException:
            process.kill()
            raise
    if process.returncode or not n or n != report["frames"] or n != len(worst):
        raise RuntimeError("Decoding failed")
    return {
        "trial": m["trial"],
        "sha256": sha,
        "frames": n,
        "fields": [
            "score",
            "points",
            "minutes tens",
            "minutes units",
            "seconds tens",
            "seconds units",
            "hundredths tens",
            "hundredths units",
        ],
        "minimum_correlation_margin": np.min(worst, axis=0).tolist(),
        "mismatches": 0,
        "score_transitions": transitions,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("film_folder", type=Path)
    print(json.dumps(read(parser.parse_args().film_folder), indent=2))
