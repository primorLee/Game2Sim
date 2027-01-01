"""Audit RGB policy recordings and report contact/drive measurements separately."""

from audit import rows
from env.rules import layout, by, X, TARGET
import csv
from statistics import mean
from pathlib import Path
from zipfile import ZipFile
import argparse


def evidence(plan, seed):
    frames = rows(plan, seed)
    events = [e for frame in frames for e in frame["events"]]
    target = [
        e["target"] for e in events if e["event"] == "drive" and e["target"][1] > 0.08
    ]
    end = frames[-1]
    placed = [end["slots"].get(str(i)) for i in range(6)]
    books = layout(seed)
    expected = by(books, "height")
    initial_error = max(
        (
            max(abs(q[0] - books[i]["x"]), abs(q[1] - books[i]["y"]))
            for q, i in zip(target, expected)
        ),
        default=None,
    )
    final_error = max(
        (
            max(
                abs(end["q"][end["book_offset"] + 7 * i] - X[j]),
                abs(end["q"][end["book_offset"] + 7 * i + 1] - TARGET),
            )
            for j, i in enumerate(placed)
            if i is not None
        ),
        default=None,
    )
    contacts = [r for r in frames if r["action"] == "carry" and r["held"]]

    def speed(phase):
        return max(abs(r["v"][0]) for r in frames if r["action"] == phase)

    return dict(
        plan=plan,
        seed=seed,
        completed=end["score"],
        seconds=end["t"],
        correct_order=int(placed == expected),
        worst_pick_axis_mm=round(initial_error * 1000, 3)
        if initial_error is not None
        else "",
        worst_placement_axis_mm=round(final_error * 1000, 3)
        if final_error is not None
        else "",
        all_books_target_axis_mm=round(
            1000
            * max(
                max(
                    abs(end["q"][end["book_offset"] + 7 * i] - X[j]),
                    abs(end["q"][end["book_offset"] + 7 * i + 1] - TARGET),
                )
                for j, i in enumerate(expected)
            ),
            3,
        ),
        lifted_books=len(
            {
                i
                for r in frames
                for i in r["held"]
                if r["q"][r["book_offset"] + 7 * i + 2] > 0.1
            }
        ),
        filled_bays=len(end["slots"]),
        peak_tilt_deg=max(r["tilt_deg"] for r in frames),
        peak_lateral_mm=max(abs(r["lateral_mm"]) for r in frames),
        samples_under_four=sum(r["grounded"] < 4 for r in frames),
        samples=len(frames),
        min_grounded=min(r["grounded"] for r in frames),
        free_peak_m_s=round(speed("drive"), 4),
        loaded_peak_m_s=round(speed("carry"), 4) if contacts else "",
        min_pad_force_carry_N=round(min(min(r["force_N"]) for r in contacts), 3)
        if contacts
        else "",
        max_axle_Nm=max(max(abs(x) for x in r["axle_Nm"]) for r in frames),
    )


def main(archive=None):
    results = []
    for plan, ids in [
        ("win", range(16)),
        ("agent", range(200, 216)),
        ("agent", range(300, 316)),
        ("single", range(200, 216)),
        ("single", range(300, 316)),
    ]:
        group = [evidence(plan, i) for i in ids]
        print(
            plan,
            sum(r["completed"] for r in group),
            "of",
            len(group),
            "mean s",
            mean(r["seconds"] for r in group),
        )
        for k in list(group[0])[5:]:
            seq = [r[k] for r in group if r[k] != ""]
            if seq:
                print(k, min(seq), max(seq))
        results.extend(group)
    with open("results/diagnostics.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    if archive:
        with ZipFile(archive, "w") as z:
            for i in range(16):
                for stem in [
                    f"win-{i}",
                    f"lose-{i}",
                    f"lose-{i}-off-order",
                    f"shortcut-{i}",
                    f"alternate-{i}",
                    f"agent-{200 + i}",
                    f"agent-{300 + i}",
                    f"single-{200 + i}",
                    f"single-{300 + i}",
                ]:
                    z.write(Path("recordings") / (stem + ".jsonl.gz"))
            for file in [
                "results/vision.csv",
                "results/trials.csv",
                "results/diagnostics.csv",
                "results/physical-audit.csv",
                "README.md",
                "NOTES.md",
                "RULES.md",
                "ASSETS.md",
                "task.json",
            ]:
                z.write(file)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive")
    main(parser.parse_args().archive)
