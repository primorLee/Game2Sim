"""Capture frozen PhysX states. All cameras use the same authored scene."""

import argparse
import gzip
import hashlib
import json
import time
from pathlib import Path
from types import SimpleNamespace

from env.kit import HEIGHT, WIDTH, quality, start


def select(frames):
    """Require a real elevated grasp in a successful trace, not a commanded pose."""
    work = []
    for i, frame in enumerate(frames):
        if (
            frame["action"] == "carry 0"
            and "/World/Rock0" in frame["held"]
            and frame["bodies"]["/World/Rock0"][2] > 0.11
        ):
            work.append(i)
    if not work or frames[-1]["panel"]["plates"] != 4:
        raise ValueError("Missing elevated two-finger grasp or completed product")
    # At the start of the traverse the raised rock is silhouetted
    # against the steel worktop, clear of the dark ingot tray.
    k = work[len(work) // 8]
    return {
        "whole": k,
        "detail": max(i for i in range(k) if frames[i]["action"] == "settle"),
        "work": k,
        "sensor": k,
        "wrist": k,
        "output": len(frames) - 1,
    }


def observe(seed, frame, view):
    print("Capture", view, frame["t"], flush=True)
    app = start()
    import numpy as np
    import omni.kit.app
    import omni.replicator.core as rep
    import omni.usd
    from pxr import UsdPhysics

    from env.stage import ARM, BODIES, build, pose

    context = omni.usd.get_context()
    context.new_stage()
    stage = context.get_stage()
    build(stage, seed, SimpleNamespace(**frame["panel"]))
    # This USD is for display only. Simulation takes place on an independent in-memory stage.
    stage.RemovePrim("/World/Physics")
    for path in BODIES:
        prim = stage.GetPrimAtPath(path)
        UsdPhysics.RigidBodyAPI(prim).CreateRigidBodyEnabledAttr(False)
        state = frame["bodies"][path]
        pose(prim, state[:3], state[3:])
    rep.orchestrator.set_capture_on_play(False)
    path = ARM + "/tool/panda_hand/wrist" if view == "wrist" else "/World/" + view
    product = rep.create.render_product(path, (WIDTH, HEIGHT))
    rgb = rep.AnnotatorRegistry.get_annotator("rgb")
    rgb.attach([product])
    try:
        for _ in range(5):
            app.update()
        quality(apply=True)
        started = time.monotonic()
        updates = 0

        def progress(_event):
            nonlocal updates
            updates += 1
            if updates % 16 == 0:
                print(
                    view,
                    "Kit updates",
                    updates,
                    "elapsed",
                    round(time.monotonic() - started, 1),
                    flush=True,
                )

        stream = omni.kit.app.get_app().get_update_event_stream()
        listener = stream.create_subscription_to_pop(
            progress, name="Camera capture progress"
        )
        try:
            rep.orchestrator.step(
                delta_time=0.0, pause_timeline=True, wait_for_render=True
            )
        finally:
            del listener
        print(view, "capture finished after", updates, "updates", flush=True)
        got = quality()
        data = np.asarray(rgb.get_data())[..., :3].copy()
        if data.shape != (HEIGHT, WIDTH, 3) or data.dtype != np.uint8 or data.std() < 5:
            raise RuntimeError("Invalid camera frame")
        return data, got
    finally:
        rgb.detach([product])
        product.destroy()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("recording", type=Path)
    parser.add_argument(
        "--view",
        nargs="+",
        choices=["whole", "detail", "work", "sensor", "wrist", "output"],
    )
    args = parser.parse_args()
    with gzip.open(args.recording, "rt") as stream:
        trial = json.load(stream)
    if not trial["result"]["completed"] or trial["rule_off"]:
        raise ValueError("Capture requires a normal successful trial")
    indices = select(trial["frames"])
    out = (
        Path(__file__).resolve().parents[1]
        / "captures"
        / args.recording.name.split(".")[0]
    )
    out.mkdir(parents=True, exist_ok=True)
    for view in args.view or list(indices):
        k = indices[view]
        frame = trial["frames"][k]
        data, settings = observe(trial["seed"], frame, view)
        from PIL import Image

        png = out / (view + ".png")
        Image.fromarray(data).save(png)
        meta = {
            "sha256": hashlib.sha256(png.read_bytes()).hexdigest(),
            "trace_sha256": hashlib.sha256(args.recording.read_bytes()).hexdigest(),
            "settings": settings,
            "seed": trial["seed"],
            "frame": k,
            "seconds": frame["t"],
            "view": view,
            "width": WIDTH,
            "height": HEIGHT,
        }
        if view == "output":
            from env.stage import VIEWS

            # This review camera can be reframed after recording a trial.
            eye, target, focal = VIEWS[view]
            meta["review_camera"] = {"eye": eye, "target": target, "focal_mm": focal}
        png.with_suffix(".json").write_text(json.dumps(meta, indent=2) + "\n")
        print(json.dumps(meta), flush=True)


if __name__ == "__main__":
    main()
