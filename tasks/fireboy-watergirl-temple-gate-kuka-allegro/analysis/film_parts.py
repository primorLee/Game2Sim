"""Render the win in short Kit sessions with frame-exact resumable cuts.

Each part starts at a real camera cut. The 24 fps timeline is generated
once from the beginning before slicing, never restarted at a cut time.
The final part alone contains the two-second hold at the exit.
"""

import argparse
import gzip
import hashlib
import subprocess
from bisect import bisect_left

from analysis.audit import OUT, ROOT, check
from env.recording import read
from env.shots import Edit

STARTS = (
    "temple",
    "threshold",
    "escort",
    "approach",
    "sapphire",
    "second",
    "load",
    "alcove",
    "tandem",
    "sanctuary",
)


def parts(edit, fps):
    timeline = list(edit.times(fps))
    frames = [t for t, _ in timeline]
    cuts = {name: bisect_left(frames, t) for t, name in edit.cuts}
    check(all(name in cuts for name in STARTS), "missing start shot")
    first = [cuts[name] for name in STARTS]
    check(
        first[0] == 0 and first == sorted(set(first)) and first[-1] < len(frames),
        "invalid shot order",
    )
    return [timeline[a:b] for a, b in zip(first, first[1:] + [len(timeline)])]


def files(folder, index):
    return folder / f"part-{index}.mp4", folder / f"eyes-{index}.gz"


def decoded_hashes(path):
    """Hash the decoded YUV planes independently of container and packet order."""
    output = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-xerror",
            "-loglevel",
            "error",
            "-threads",
            "2",
            "-i",
            str(path),
            "-threads",
            "2",
            "-f",
            "framehash",
            "-hash",
            "sha256",
            "-",
        ],
        text=True,
    )
    return [
        line.rsplit(",", 1)[-1].strip()
        for line in output.splitlines()
        if line and not line.startswith("#")
    ]


def stitch(folder, groups, video, eyes):
    from analysis.audit_media import FPS, probe

    # State exact durations. The MP4 container's rounded milliseconds
    # would otherwise accumulate timestamp error at fractional cuts.
    manifest = ["ffconcat version 1.0"]
    samples = bytearray()
    original_frames = []
    count = 0
    for i, group in enumerate(groups, 1):
        clip, sensors = files(folder, i)
        n, _ = probe(clip)
        check(
            n == len(group) + (2 * FPS if i == len(groups) else 0), f"part {i} timing"
        )
        hashes = decoded_hashes(clip)
        check(len(hashes) == n, f"part {i} decode count")
        original_frames.extend(hashes)
        block = gzip.decompress(sensors.read_bytes())
        check(len(block) == n * 2 * 12 * 6, f"part {i} sensor count")
        samples.extend(block)
        count += n
        manifest.extend([f"file {clip.name}", f"duration {n / FPS:.9f}"])
    spec = folder / "win.ffconcat"
    spec.write_text("\n".join(manifest) + "\n", encoding="utf-8")
    draft = video.with_suffix(".partial.mp4")
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "concat",
            "-i",
            str(spec),
            "-map",
            "0:v",
            "-c:v",
            "copy",
            "-movflags",
            "+faststart",
            str(draft),
        ],
        check=True,
    )
    check(probe(draft)[0] == count, "wrong combined frame count")
    check(decoded_hashes(draft) == original_frames, "pixels changed across cuts")
    eyes.write_bytes(gzip.compress(bytes(samples), mtime=0))
    draft.replace(video)
    print(f"{video.name}: {count} frames, {count / FPS:.3f} s")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--part", type=int, choices=range(1, len(STARTS) + 1))
    action.add_argument("--join", action="store_true")
    args = cli.parse_args()
    from analysis.audit_media import FPS
    from env.film import FILM_CAMERAS, film
    from env.render import Projection, Track

    source = OUT / "games" / "win-0.json.gz"
    edit = Edit(Track(read(source)))
    groups = parts(edit, FPS)
    key = hashlib.sha256(source.read_bytes()).hexdigest()[:16]
    folder = ROOT / "recordings" / f"shots-{key}-{len(groups)}"
    folder.mkdir(parents=True, exist_ok=True)
    if args.join:
        stitch(folder, groups, ROOT / "downloads/win.mp4", OUT / "win-eyes.gz")
        return

    clip, sensors = files(folder, args.part)
    renderer = Projection(edit.track.layout, FILM_CAMERAS, 4)
    film(edit, renderer, clip, groups[args.part - 1], FPS, 10, sensors)


if __name__ == "__main__":
    main()
