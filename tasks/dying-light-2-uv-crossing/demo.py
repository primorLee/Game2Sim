"""Live RGB and body-feedback smoke run with the same velocity controller."""

from pathlib import Path
import argparse
import sys
import json

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capture import launch, play_agent


def agent(observe, body, beacons):
    from PIL import Image
    from policies.plans import win

    obs = observe()
    assert obs["rgb"].shape == (360, 640, 3) and obs["rgb"].std() > 2
    Image.fromarray(obs["rgb"]).save(out / "head.png")
    q = obs["q"]
    body.curl(0.75, 0.18, 0.24)
    again = observe()
    assert again["seconds"] > obs["seconds"] and abs(q[29:] - again["q"][29:]).max() > 0.02
    Image.fromarray(again["rgb"]).save(out / "second.png")
    body.curl(0.35, 0.35, 0.24)
    print("Observations at", obs["seconds"], again["seconds"], flush=True)
    # Use the public map, left-hand contact and odometry for the rest.
    win(body, beacons)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=Path("rendered/demo"))
    p.add_argument("--seed", type=int, default=12000)
    opts = p.parse_args()
    out = opts.out
    out.mkdir(exist_ok=True, parents=True)
    app = launch()
    try:
        result = play_agent(app, agent, seed=opts.seed, record=out / "online.npz")
        (out / "report.json").write_text(json.dumps(result, indent=2) + "\n")
        if not result["completed"]:
            raise RuntimeError(result["notes"])
        print("RGB_DEMO_OK", result["seconds"], flush=True)
    except BaseException:
        import traceback

        traceback.print_exc()
        raise
    finally:
        app.close()
