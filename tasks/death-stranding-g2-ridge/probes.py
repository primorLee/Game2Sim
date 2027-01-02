"""Compare one decision at a time from reset on layout zero."""

import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from env.sim import Tools, play
from policies.plans import win


def probe(label):
    class Test(Tools):
        def cross(self, lane, scan, speed, **options):
            if self.station == 1 and label == "dodge":
                options["dodge"] = 1 if scan["board"][0][0] == 0 else -1
                lane = 1
            if label == "no_trim":
                options["balance"] = False
            if label == "no_ladder":
                options["deploy"] = False
            if self.station == 2 and label.startswith("bt_"):
                lane = 1
                speed = 0.91 if label == "bt_fast" else 0.46
            super().cross(lane, scan, speed, **options)

        def connect(self):
            if label != "no_network":
                super().connect()

    def test(api):
        win(Test(api._trip))

    r = play(test, 0, record=False)
    events = r["events"]
    return dict(
        plan=label,
        end=events[-1]["event"],
        seconds=round(r["seconds"], 3),
        encounters="/".join(e["region"] for e in events if e["event"] == "detected"),
        **r["metrics"],
    )


if __name__ == "__main__":
    names = [
        "reference",
        "no_trim",
        "no_ladder",
        "bt_fast",
        "bt_slow",
        "no_network",
        "dodge",
    ]
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(probe, names))
    with Path("results/probes.csv").open("w", newline="") as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)
    for row in rows:
        print(row)
