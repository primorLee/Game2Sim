"""Take the issue camera plate directly from the policy interface in a live run."""

import argparse
from itertools import islice
from pathlib import Path

import numpy as np
from PIL import Image

from env.bank_env import BankEnv
from env.recording import read
from env.render import Track, camera_times
from env.robot import CONTROL_S
from policies.plans import haul


def capture(track):
    if track.seed != 0 or track.plan != "wait_in_cover_and_haul":
        raise ValueError("the camera plate uses the seed-zero win")
    bank = BankEnv(track.seed, render=True)
    commands = haul(bank.tools, True)
    pairs = []
    for t in camera_times(track):
        bank.run(islice(commands, round((t - bank.hud()["clock"]) / CONTROL_S)))
        expected = track.frames[track.times.index(t)]
        actual = bank._frames[-1]
        for key in ("t", "q", "dq", "bodies", "security", "hud", "fingers"):
            if actual[key] != expected[key]:
                raise ValueError(f"live and recorded {key} differ at t={t}")
        # Let loose textures and the denoiser settle. No physics steps during a read.
        for _ in range(8):
            obs = bank.observe(render=True)
        rgb = obs["rgb"]
        pairs.append(np.hstack([rgb["robot_head"], rgb["robot_wrist"]]))
        print(f"Matched state and read two native 640x360 sensors at {t:.2f} s", flush=True)
    return np.vstack(pairs)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("record", type=Path)
    ap.add_argument("--out", type=Path, default=Path("downloads"))
    args = ap.parse_args()
    output = args.out / "issue_04_robot_camera.png"
    image = capture(Track(read(args.record)))
    if output.exists():
        old = np.array(Image.open(output))
        if old.shape == image.shape:
            error = np.abs(old.astype(float) - image)
            print(f"Mean absolute difference from previous plate in 8-bit RGB {error.mean():.3f}")
    args.out.mkdir(exist_ok=True, parents=True)
    Image.fromarray(image).save(output)


if __name__ == "__main__":
    main()
