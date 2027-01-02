"""Run a camera client using only displayed instruments and a coarse chart."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capture import play_agent
from env.kit import stop


def play(out, period=0):
    from PIL import Image
    from policies.plans import choose, visit

    def agent(observe, robot):
        reads = []

        def snap():
            o = observe()
            img = o["rgb"]
            if img.shape != (360, 640, 3) or img.std() <= 2:
                raise RuntimeError("Invalid onboard RGB")
            n = len(reads)
            Image.fromarray(img).save(out / f"sensor{n}.png")
            reads.append(o["seconds"])
            print("SENSOR", n, o["seconds"], o["points"], o["level"], flush=True)
            return o

        class Sampled:
            def __getattr__(self, name):
                return getattr(robot, name)

            def command(self, *args, **kwargs):
                p = robot.command(*args, **kwargs)
                if period and p["seconds"] >= reads[-1] + period * 0.02 - 1e-9:
                    snap()
                return p

        initial = snap()
        deck = dict(initial["chart"], leaks=initial["leaks"])
        # This checks the real sensor path. Instruments and odometry drive
        # the example. The controller does not interpret the image.
        body = Sampled()
        for job in choose(deck):
            visit(body, deck, job)
            if not period:
                snap()
        while body.read()["seconds"] < 64.0:
            body.wait(4.0)

    return agent


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("recordings/online"))
    p.add_argument("--seed", type=int, default=16000)
    p.add_argument(
        "--every",
        type=int,
        default=0,
        help="sample every N commands, or at the start and between visits for 0",
    )
    a = p.parse_args()
    if a.every < 0:
        p.error("negative sampling period")
    a.out.mkdir(exist_ok=True, parents=True)
    try:
        result = play_agent(play(a.out, a.every), seed=a.seed, record=a.out / "online.npz")
        (a.out / "report.json").write_text(json.dumps(result, indent=2) + "\n")
        print("RGB_CLIENT", result["notes"], result["seconds"], flush=True)
    finally:
        stop()
