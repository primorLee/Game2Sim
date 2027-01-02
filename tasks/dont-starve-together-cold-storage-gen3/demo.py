"""Online RGB smoke test with the reference planner, run with Isaac's python.sh."""

from pathlib import Path
import argparse
import sys
import json

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capture import launch, play_agent


def agent(observe, motion):
    from policies.plans import win
    from PIL import Image

    frames = []
    for camera in ("mast", "wrist"):
        obs = observe(camera)
        assert obs["rgb"].shape == (360, 640, 3) and obs["rgb"].std() > 2
        Image.fromarray(obs["rgb"]).save(out / (camera + ".png"))
        frames.append(obs["seconds"])
    assert frames[0] == frames[1]
    motion.wait(0.10)
    obs = observe()
    assert obs["seconds"] > frames[-1]
    print("Observations at", frames, obs["seconds"], flush=True)
    # The fixed baseline reads the on-screen inventory. An RGB agent can call
    # observe between any two primitives and choose different targets.
    win(motion, obs["inventory"])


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
