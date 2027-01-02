"""Verify the 22 public files against the audited media and the formal replay receipts."""

import argparse
import csv
import hashlib
import json
import shutil
from pathlib import Path

from analysis.audit import OUT, ROOT, TASK, check, file_name, verify_events, verify_game
from env.recording import read
from env.rules import GEMS

DOWNLOADS = ROOT / "downloads"
MANIFEST = OUT / "release.json"
MEDIA = (
    "win.mp4",
    "lose.mp4",
    "issue_01_whole_scene.png",
    "issue_02_objects_closeup.png",
    "issue_03_robot_at_work.png",
    "issue_04_robot_camera.png",
)


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def expected():
    # Only the declared winning seeds belong in the public recording set.
    media = json.loads((OUT / "media.json").read_text(encoding="utf-8"))
    wanted = {name: media[name]["sha256"] for name in MEDIA}
    with (OUT / "replay.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            seed = int(row["seed"])
            if row["condition"] != "win" or seed not in TASK["seeds"]:
                continue
            check(row["same_bytes"] == row["same_row_and_events"] == "1", "bad receipt")
            wanted["recordings/" + file_name("win", seed)] = row["sha256"]
    check(len(wanted) == 22 and len(set(wanted.values())) == 22, "release coverage")
    return wanted


def inventory(source=None):
    entries = []
    files = {}
    for name, digest in expected().items():
        # A downloaded revision has its own recordings subdirectory. A locally
        # reproduced revision keeps the simulator's recordings outside downloads.
        folder = source or DOWNLOADS
        if (folder / "kuka-allegro").is_dir():
            folder = folder / "kuka-allegro"
        path = folder / name
        if source is None and not path.is_file() and name.startswith("recordings/"):
            path = ROOT / name
        check(path.is_file(), f"missing {name}")
        check(sha256(path) == digest, f"changed {name}")
        files[name] = path
        entries.append({"path": name, "bytes": path.stat().st_size, "sha256": digest})
    return files, {
        "dataset": "lyang116/fireboy-watergirl-temple-gate",
        "revision": "v3",
        "subdirectory": "kuka-allegro",
        "files": entries,
    }


def check_wins(files):
    """Follow the six loads in every distributed state log without starting Kit."""
    with (OUT / "trials.csv").open(encoding="utf-8") as stream:
        rows = {
            int(r["seed"]): r for r in csv.DictReader(stream) if r["condition"] == "win"
        }
    with (OUT / "deliveries.csv").open(encoding="utf-8") as stream:
        measurements = {
            (int(r["seed"]), r["gem"]): r
            for r in csv.DictReader(stream)
            if r["condition"] == "win"
        }
    count = 0
    for seed in TASK["seeds"]:
        row = rows[seed]
        events = [
            json.loads(line)
            for line in (ROOT / row["trace_ref"])
            .read_text(encoding="utf-8")
            .splitlines()
        ]
        verify_events(row, events)
        data = read(files["recordings/" + file_name("win", seed)])
        for result in verify_game(data, row, events):
            logged = measurements[seed, result["gem"]]
            check(
                {k: str(v) for k, v in result.items()} == logged,
                f"delivery differs at seed {seed}",
            )
            count += 1
    check(count == len(TASK["seeds"]) * len(GEMS), "incomplete winning deliveries")
    print(f"Verified {count} deliveries from {len(TASK['seeds'])} winning recordings.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source", type=Path, help="verify this dataset directory instead"
    )
    parser.add_argument(
        "--write", action="store_true", help="record verified file sizes and hashes"
    )
    parser.add_argument(
        "--stage",
        action="store_true",
        help="copy only these files to a new recordings/release-v3",
    )
    args = parser.parse_args()
    files, report = inventory(args.source)
    check_wins(files)
    if args.write:
        MANIFEST.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    check(
        json.loads(MANIFEST.read_text(encoding="utf-8")) == report, "manifest differs"
    )
    if args.stage:
        folder = ROOT / "recordings" / "release-v3" / "kuka-allegro"
        folder.mkdir(parents=True, exist_ok=False)
        (folder / "recordings").mkdir()
        for name, src in files.items():
            shutil.copyfile(src, folder / name)
        check(inventory(folder)[1] == report, "staged copy differs")
    total = sum(r["bytes"] for r in report["files"])
    print(f"{len(files)} release files verified, {total:,} bytes.")


if __name__ == "__main__":
    main()
