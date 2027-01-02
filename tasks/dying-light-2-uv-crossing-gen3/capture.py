"""Play an online RGB client or render full measured PhysX states."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))


def kit_args():
    # An optional user-owned cache for read-only container installations.
    import os
    root=os.environ.get("G2S_KIT_CACHE")
    return [] if not root else ["--portable-root",root,
                      "--/plugins/carb.tasking.plugin/threadCount=12",
                      "--/plugins/omni.tbb.globalcontrol/maxThreadCount=12"]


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
            physics_gpu=0,extra_args=kit_args(),
        )
    )


def play_agent(app, agent, seed=0, record=None, mirror=False):
    from cameras import Cameras
    from env.rules import GOAL
    from env.trial import Crossing
    import carb
    from omni.physx.bindings._physx import SETTING_NUM_THREADS

    carb.settings.get_settings().set(SETTING_NUM_THREADS, 0)
    cams = Cameras(app, {"head": (640, 360)})
    try:
        e = Crossing(seed, record=record, mirror=mirror)
        cams.arrange(e.start)

        def call(robot, points):
            def observe():
                b = e.robot
                rgb = cams.draw(
                    b.links(), b.names, [e.obstacle(i) for i in range(6)], 8, b.rotor
                )
                return dict(rgb=rgb["head"], goal=GOAL, **robot.read())

            # Static map only. No hidden transforms or adjudication flags.
            agent(observe, robot, dict(points))

        return e.play(call)
    finally:
        cams.close()


def capture(app, args):
    import numpy as np
    from PIL import Image
    from cameras import Cameras

    viewer = Cameras(
        app,
        {
            n: ((480, 270) if args.movie and n in ("head", "feet", "follow") else (1280, 720))
            for n in args.cameras
        },
    )
    try:
        for path in args.log:
            with np.load(path, allow_pickle=False) as log:
                report = json.loads(str(log["report"]))
                index = log["link_index"]
                rotor=log["rotor"]
                t, links, names, parts = (log[n] for n in ["t", "links", "names", "fixtures"])
            out = args.out / path.stem
            out.mkdir(parents=True, exist_ok=True)
            viewer.arrange(report["start"])
            if args.movie:
                sel = list(range(len(index)))
                if args.window:
                    lo, hi = args.window
                    sel = [j for j in sel if lo <= t[index[j]] <= hi]
                if args.frames:
                    sel = sel[: args.frames]
            else:
                times = args.times or (1.50, 3.88, 4.16, 10.46, t[-1])
                sel = [int(np.argmin(abs(t[index] - s))) for s in times]
            rows = [int(index[j]) for j in sel]
            (out / "rows.json").write_text(json.dumps(rows))
            for i, j in enumerate(sel):
                k = int(index[j])
                imgs = viewer.draw(links[j], names, parts[k], args.samples,rotor[k])
                for n, a in imgs.items():
                    if not i and a.std() < 2:
                        raise ValueError("empty " + n)
                    Image.fromarray(a).save(out / (n + "-%04d.jpg" % i), quality=95, subsampling=0)
                if not args.movie or i % 100 == 0:
                    print("RTX", path.stem, i, len(rows), t[k], flush=True)
        print("RENDERED", flush=True)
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
    p.add_argument("--movie", action="store_true")
    p.add_argument("--frames", type=int)
    p.add_argument("--times", nargs="+", type=float)
    p.add_argument("--window", nargs=2, type=float)
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--cameras", nargs="+", default=["player", "head", "follow", "hand"])
    args = p.parse_args()
    app = launch()
    try:
        capture(app, args)
        print("CAMERAS_DONE", flush=True)
    except BaseException:
        import traceback

        traceback.print_exc()
        raise
    finally:
        app.close()
