"""Shared editor for simulator callbacks and stored frame streams."""

import base64
import hashlib
import time
from collections import Counter
from pathlib import Path

from PIL import Image

from .frame import generic, image_from_row
from .movie import line, master, save
from .timing import check, check_windows, digest, need, stamp, timeline


def fingerprint(image):
    tiny = image.resize((16, 9), Image.Resampling.BOX)
    return base64.b64encode(tiny.tobytes()).decode("ascii")


def record(m, cut, role, image, rect):
    info = stamp(m, role, cut, image.size, rect)
    info["rgb_sha256"] = hashlib.sha256(image.tobytes()).hexdigest()
    return info


def edit(folder, m, render, compose=generic, *, limit=None):
    """The two buffers and timestamps in render(cut) must describe the same solve."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    cuts = timeline(m)
    check_windows(m, cuts)
    n = len(cuts) if limit is None else min(len(cuts), limit)
    need(n > 0, "Empty sequence")
    final = n == len(cuts)
    hold = m.get("hold", 0) if final else 0
    size = m["canvas"]
    need(size[0] >= 1280 and size[1] >= 720, "Provide a 720p or larger canvas")
    need((n + hold) / m["fps"] <= 300, "Over five minutes after retiming")
    save(folder / "trial.json", m)
    start = time.monotonic()
    tracks = [[], []]
    act = Counter()
    with (
        master(folder / "master.mkv", size, m["fps"]) as store,
        (folder / "frames.jsonl").open("w", encoding="utf-8") as log,
    ):
        for i, cut in enumerate(cuts[:n]):
            a, b, p, r = render(cut)
            need(a.mode == b.mode == "RGB", "Expected RGB data for both views")
            need(
                p.get("score") == r.get("score") and p.get("score") is not None,
                "Score missing or unsynchronized",
            )
            for index, (row, im) in enumerate(((p, a), (r, b))):
                if "rgb_sha256" in row:
                    need(
                        row["rgb_sha256"] == hashlib.sha256(im.tobytes()).hexdigest(),
                        "RGB bytes disagree with their source row",
                    )
                tracks[index].append(row)
            img = compose(m, cut, a, b, p, r)
            x, y, w, h = r["rect"]
            result = dict(
                index=i,
                source=cut.frame,
                tick=cut.tick,
                speed=cut.speed,
                score=p["score"],
                points=p.get("points"),
                phase=p.get("phase", ""),
                main=fingerprint(img),
                inset=fingerprint(img.crop((x, y, x + w, y + h))),
            )
            act[cut.speed] += 1
            store(img)
            line(log, result)
            if i % 400 == 0 or i == n - 1:
                print(f"{i + 1}/{n} frames in {time.monotonic() - start:.1f} s", flush=True)
        for j in range(hold):
            store(img)
            line(log, dict(result, index=n + j))
    if final:
        check(m, *tracks, selected=True)
    for name, track in zip(("player", "robot"), tracks):
        with (folder / (name + ".jsonl")).open("w", encoding="utf-8") as f:
            for row in track:
                line(f, row)
    summary = dict(
        trial=m["trial"],
        complete=final,
        canvas=size,
        fps=m["fps"],
        frames=n + hold,
        live=n,
        hold=hold,
        speed_counts=dict(sorted(act.items())),
        seconds=(n + hold) / m["fps"],
        events=len(m["events"]),
    )
    save(folder / "edit.json", summary)
    return summary


def from_files(folder, manifest, player, robot, paths):
    """Check full-rate tracks before taking any frame from them."""
    check(manifest, player, robot)

    def render(cut):
        p, r = player[cut.frame], robot[cut.frame]
        for row, root in zip((p, r), paths):
            if "sha256" in row:
                f = (root / row["image"]).resolve()
                need(root.resolve() in f.parents, "Frame outside the track directory")
                need(digest(f) == row["sha256"], "Source image digest mismatch")
        return image_from_row(paths[0], p), image_from_row(paths[1], r), p, r

    return edit(folder, manifest, render)
