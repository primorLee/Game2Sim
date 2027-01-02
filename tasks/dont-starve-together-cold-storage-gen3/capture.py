"""Display recorded states using Isaac RTX, or evaluate an interactive RGB caller."""

from pathlib import Path
import argparse
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))


def kit_args():
    # An optional user-owned cache for read-only container installations.
    import os

    root = os.environ.get("G2S_KIT_CACHE")
    return (
        []
        if not root
        else [
            "--portable-root",
            root,
            "--/plugins/carb.tasking.plugin/threadCount=12",
            "--/plugins/omni.tbb.globalcontrol/maxThreadCount=12",
        ]
    )


def launch():
    from isaacsim import SimulationApp

    return SimulationApp(
        dict(
            headless=True,
            multi_gpu=False,
            renderer="RaytracedLighting",
            width=1280,
            height=720,
            active_gpu=0,
            physics_gpu=0,
            extra_args=kit_args(),
        )
    )


def play_agent(app, agent, seed=12000, record=None, twin=False):
    """Supply agent(observe, motion). No world object is passed to the policy."""
    from cameras import Cameras
    from env.rules import FOOD, TASK
    from env.trial import Episode
    import carb
    from omni.physx.bindings._physx import SETTING_NUM_THREADS

    carb.settings.get_settings().set(SETTING_NUM_THREADS, 0)
    cams = Cameras(app, dict(mast=(640, 360), wrist=(640, 360)))
    try:
        e = Episode(seed, twin=twin, record=record)

        def call(motion, panel):
            def observe(camera="mast"):
                if camera not in ("mast", "wrist"):
                    raise ValueError(camera)
                w = e.world
                images = cams.draw(
                    w.arm.get_link_transforms()[0],
                    w.links,
                    w.pose,
                    FOOD,
                    w.stroke,
                    8,
                    slide=w.slide,
                )
                return dict(rgb=images[camera], goal=TASK, inventory=panel, **motion.read())

            agent(observe, motion)

        return e.play(call)
    finally:
        cams.close()


def capture(app, options):
    import numpy as np
    from PIL import Image
    from cameras import Cameras

    viewer = Cameras(
        app,
        {
            n: ((448, 252) if n == "wrist" and options.movie else (1280, 720))
            for n in options.cameras
        },
    )
    try:
        for file in options.log:
            data = np.load(file, allow_pickle=False)
            frames = {
                k: data[k]
                for k in ("links", "food", "link_names", "food_names", "stroke", "step", "rail")
            }
            report = json.loads(str(data["report"]))
            folder = options.out / file.stem
            folder.mkdir(parents=True, exist_ok=True)
            t = frames["step"] * 0.002
            choose = lambda s: int(np.argmin(abs(t - s)))
            if options.movie:
                # Every regular sample and the exact terminal pose. Additional
                # state captures at detector events stay in the archive.
                rows = np.flatnonzero(frames["step"] % 25 == 0).tolist()
                if rows[-1] != len(t) - 1:
                    rows.append(len(t) - 1)
                if options.frames:
                    rows = rows[: options.frames]
                (folder / "rows.json").write_text(json.dumps(rows))
            else:
                events = {
                    key: next((e["t"] for e in report["events"] if e["event"] == key), t[-1] - 0.3)
                    for key in ("lift", "press", "opened", "sealed")
                }
                rows = [
                    choose(s)
                    for s in (
                        1.6,
                        events["lift"] + 0.13,
                        events["press"] + 0.04,
                        t[-1],
                        0.02,
                        2.90,
                        events["lift"] - 0.55,
                        events["opened"] - 0.9,
                        events["sealed"] - 0.8,
                    )
                ]
            for i, k in enumerate(rows):
                images = viewer.draw(
                    frames["links"][k],
                    frames["link_names"],
                    frames["food"][k],
                    frames["food_names"],
                    frames["stroke"][k],
                    options.samples,
                    slide=frames["rail"][frames["step"][k] - 1, 0] if frames["step"][k] else 0.0,
                )
                for n, arr in images.items():
                    dest = folder / (n + "-%04d" % i)
                    if options.movie:
                        Image.fromarray(arr).save(
                            dest.with_suffix(".jpg"), quality=96, subsampling=0
                        )
                    else:
                        if arr.std() < 2:
                            raise ValueError("Empty " + n)
                        Image.fromarray(arr).save(dest.with_suffix(".png"))
                if not options.movie or not i % 100:
                    print("RTX", file.stem, i, len(rows), t[k], flush=True)
            data.close()
    finally:
        viewer.close()


if __name__ == "__main__":
    import sys

    if "--dex3" in sys.argv:
        from env.hand import select_dex3

        select_dex3()
        sys.argv.remove("--dex3")
    p = argparse.ArgumentParser()
    p.add_argument("log", nargs="+", type=Path)
    p.add_argument("--out", type=Path, default=Path("rendered"))
    p.add_argument("--frames", type=int, help="Limit a movie to its first N frames")
    p.add_argument("--movie", action="store_true")
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--cameras", nargs="+", default=["player", "wrist"])
    a = p.parse_args()
    app = launch()
    try:
        capture(app, a)
        print("CAMERAS_DONE", flush=True)
    except BaseException:
        import traceback

        traceback.print_exc()
        raise
    finally:
        app.close()
