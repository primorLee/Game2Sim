import csv
import json
from pathlib import Path

import numpy as np

from env.trial import run


def main():
    rows = []
    for seed in json.loads(Path("task.json").read_text())["seeds"]:
        result = run("shortcut", seed, ("release",))
        with np.load(
            f"recordings/shortcut-release-{seed}.npz", allow_pickle=False
        ) as data:
            rows.append(
                [
                    seed,
                    result["seconds"],
                    result["benchmark_score"],
                    int(result["completed"]),
                    sum(e["event"] == "unreleased_credit" for e in result["events"]),
                    int(data["bilateral"][-1].sum()),
                ]
            )
    with open("results/release-off.csv", "w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(
            [
                "seed",
                "end_s",
                "score",
                "completed",
                "credits_with_finger_contact",
                "last_bilateral",
            ]
        )
        writer.writerows(rows)


if __name__ == "__main__":
    main()
