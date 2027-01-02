"""An RGB observation test. No pre-recording, no remote client, no trained model."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capture import play_agent


def sample(observe, team):
    from PIL import Image
    import numpy as np
    from env.layout import X, PICK
    from env.model import PX, PZ

    last = {}
    for tag in ("initial", "hover", "held", "lift"):
        if tag == "hover":
            team.move([(X - PX, 0, 0.660 - PZ)] * 2, 2.1)
            team.wait(0.20)
        if tag == "held":
            team.move([(X - PX, 0, PICK - PZ)] * 2, 0.89)
            team.wait(0.16)
            team.grip(0.0)
            team.wait(0.25)
        if tag == "lift":
            from env.layout import START, EYE, PAD

            for z, t in [(START + 0.007, 0.90), (0.343, 1.15)]:
                team.move(
                    [
                        (X - PX, 0, z + PAD + EYE + l * 0.001 - PZ)
                        for l in team.signs["lines"]
                    ],
                    t,
                )
            team.wait(0.5)
        state = team.look()
        item = observe()
        if team.look() != state:
            raise RuntimeError("camera advanced the world")
        if np.array_equal(item["left"], item["right"]):
            raise RuntimeError("duplicate view")
        for name in ("left", "right"):
            img = item[name]
            if (
                img.shape != (360, 640, 3)
                or img.std() < 12
                or np.array_equal(img, last.get(name))
            ):
                raise RuntimeError("stale image")
            last[name] = img
            Image.fromarray(img).save(
                directory / f"{tag}-{name}.jpg", quality=96, subsampling=0
            )
        print("RGB", tag, item["seconds"], flush=True)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", type=Path, default=Path("recordings/live"))
    args = parser.parse_args()
    del sys.argv[1:]
    directory = args.out
    directory.mkdir(parents=True, exist_ok=True)
    row = play_agent(sample, args.seed, directory / "probe.npz")
    if row["notes"] != "stopped" or not row["diagnostics"]["both_ticks"]:
        raise RuntimeError(row)
    print("RGB_DONE", flush=True)
