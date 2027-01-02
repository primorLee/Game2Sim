"""Countercheck the difference between an open-thumb command and loss of opposition."""

from pathlib import Path
import sys, argparse, csv
from env import hand
from env.trial import episode
from policies.plans import open_thumb


class Abduct:
    """Keep the right thumb clear by changing its first joint, with the other targets fixed."""

    def __init__(self, team):
        self.team = team

    def __getattr__(self, key):
        return getattr(self.team, key)

    def fingers(self, angles):
        left, right = angles
        self.team.fingers([left, hand.check((1.0,) + tuple(right[1:]))])


def rotate(team):
    open_thumb(Abduct(team))


def measure(path, case):
    from playback import read
    import numpy as np

    d = read(path)
    r = d["report"]
    i = np.flatnonzero(d["time"] >= 4.10)[0]
    k = list(d["names"]).index("hand")
    t = list(d["dofs"]).index("right_hand_thumb_0_joint")
    off = d["items"][i, 2, 1] - d["links"][i, 1, k, 1]
    forces = d["finger_N"][i:, 1, 0].astype(float)
    h = d["finger_N"][i, 1].astype(float)
    return dict(
        seed=r["seed"],
        case=case,
        end=r["notes"],
        goals=r["goals"],
        t=d["time"][i],
        thumb_yaw_rad=round(d["q"][i, 1, t], 4),
        handle_dy_mm=round(1000 * float(off), 2),
        thumb_N=round(h[0], 3),
        middle_N=round(h[1], 3),
        index_N=round(h[2], 3),
        thumb_min_N=round(forces.min(), 3),
        thumb_max_N=round(forces.max(), 3),
        contact_samples=int((forces > 0.1).sum()),
        samples=len(forces),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=Path("recordings/thumb"))
    p.add_argument("--summary", action="store_true")
    args = p.parse_args()
    del sys.argv[1:]
    root = Path(__file__).resolve().parent
    if args.summary:
        data = []
        for n in (52000, 52001):
            for tag in ("win", "open_thumb", "abduct"):
                folder = root / "results" / ("states" if tag == "win" else "thumb")
                data.append(measure(folder / f"{tag}-{n}.npz", tag))
        with (root / "results/thumb.csv").open("w", newline="") as out:
            f = csv.DictWriter(out, fieldnames=list(data[0]))
            f.writeheader()
            f.writerows(data)
        for item in data:
            print(item)
    else:
        args.out.mkdir(exist_ok=True, parents=True)
        for n in (52000, 52001):
            file = args.out / f"abduct-{n}.npz"
            episode(n, [], rotate, record=file)
            print("THUMB", measure(file, "abduct"), flush=True)
        print("PROBE_DONE")
