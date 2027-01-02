"""Scan every 20 Hz frame of each seed-0 win, from the repository root."""
import csv
import gzip
import json
import sys
from math import dist
from pathlib import Path


def measure(task):
    with gzip.open(task / "results/games/win-0.json.gz") as stream:
        data = json.load(stream)
    frames, events = data["frames"], data["report"]["events"]
    bodies = data["objects"]
    layout = data["report"]["start"]["layout"]
    for i, name in enumerate(bodies):
        p = [f["bodies"][i][:3] for f in frames]
        shifts = [dist(a, b) for a, b in zip(p, p[1:])]
        peak = max(shifts)
        z = [x[2] for x in p]
        row = dict(folder=task.name, body=name, n=len(p),
                   max_step_mm=round(1000 * peak, 4), at_s=frames[shifts.index(peak)+1]["t"],
                   min_z_m=min(z), max_z_m=max(z),
                   peak_abs_vz_m_s=max(abs(f["velocities"][i][2]) for f in frames),
                   min_deg=min(f["lever"] for f in frames) if name == "temple_lever" else "",
                   max_deg=max(f["lever"] for f in frames) if name == "temple_lever" else "",
                   lift_to_release_frames="",
                   missing_grip="", min_support_N="", bed_z_error_mm="")
        if "_gem_" in name:
            lift, release, deposit = [e for e in events if e.get("gem") == name and
                                      e["event"] in ("gem_lifted", "gem_released", "gem_deposited")]
            held = [f for f in frames if lift["t"] <= f["t"] < release["t"]]
            placed = [f for f in frames if f["t"] >= deposit["t"]]
            col = data["contact_columns"].index(deposit["basin"])
            row.update(lift_to_release_frames=len(held),
                       missing_grip=sum(name not in f.get("bilateral", f.get("three_finger"))[lift["robot"]] for f in held),
                       min_support_N=min(f["contacts"][i][col] for f in placed),
                       bed_z_error_mm=round(1000 * max(abs(f["bodies"][i][2] - .725) for f in placed), 4))
            assert dist(p[-1][:2], layout["stations"][deposit["basin"]]) < .003
        yield row


if __name__ == "__main__":
    result = [row for d in sorted(Path("tasks").glob("fireboy-watergirl-temple-gate*"))
              for row in measure(d)]
    out = csv.DictWriter(sys.stdout, fieldnames=list(result[0]), lineterminator="\n")
    out.writeheader()
    out.writerows(result)
