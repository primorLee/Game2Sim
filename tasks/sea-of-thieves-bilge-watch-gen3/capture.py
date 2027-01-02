"""Play an online RGB client or render measured PhysX states."""

import argparse
import json
from pathlib import Path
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


def _receive(stream):
    size = stream.read(4)
    if len(size) != 4:
        raise EOFError("Camera connection closed")
    n = int.from_bytes(size, "big")
    if n > 2**21:
        raise ValueError("Unexpected camera message size")
    msg = stream.read(n)
    if len(msg) != n:
        raise EOFError("Short camera message")
    return msg


def _send(sock, msg):
    sock.sendall(len(msg).to_bytes(4, "big") + msg)


def _render(fd):
    """Own the RTX app here. The physics stage never sees a renderer update."""
    import socket
    from io import BytesIO

    with socket.socket(fileno=fd) as sock, sock.makefile("rb") as src:
        app = launch()
        try:
            import numpy as np
            from cameras import Cameras

            view = Cameras(app, {"head": (640, 360)})
            try:
                view.arrange(json.loads(_receive(src)))
                _send(sock, b"ready")
                while True:
                    msg = _receive(src)
                    if not msg:
                        break
                    with np.load(BytesIO(msg), allow_pickle=False) as sample:
                        image = view.draw(
                            sample["links"],
                            sample["names"],
                            sample["fixtures"],
                            sample["xyz"],
                            sample["sealed"],
                            float(sample["water"]),
                            float(sample["time"]),
                            6,
                            sample.get("rotor"),
                        )["head"]
                    _send(sock, image.tobytes())
            finally:
                view.close()
        finally:
            app.close()


def play_agent(agent, seed=16000, record=None):
    """Run the normal CPU trial. Only rendered RGB crosses back from the viewer."""
    from io import BytesIO
    import socket
    import subprocess
    from env.kit import boot
    from env.trial import Watch
    from policies.plans import sketch

    from env import hand as tool

    local, peer = socket.socketpair()
    with local, peer, local.makefile("rb") as src:
        # Start before Kit initializes in this process. Pass a private Unix
        # socket, never a listening address or a shared simulation object.
        proc = subprocess.Popen(
            [
                sys.executable,
                str(Path(__file__).resolve()),
                "--viewer",
                str(peer.fileno()),
                *(["--dex3"] if tool.DEX3 else []),
            ],
            pass_fds=(peer.fileno(),),
        )
        peer.close()
        try:
            boot()
            import numpy as np

            e = Watch(seed, record=record)

            def call(robot, chart):
                _send(local, json.dumps(e.s).encode())
                if _receive(src) != b"ready":
                    raise RuntimeError("Camera did not initialize")

                def observe():
                    b = e.b
                    with BytesIO() as buf:
                        np.savez(
                            buf,
                            links=b.links()
                            if hasattr(b, "links")
                            else b.art.get_link_transforms()[0],
                            names=b.names,
                            fixtures=e.r.state,
                            xyz=e.r.loads(),
                            sealed=e.r.armed,
                            water=e.level.level,
                            time=e.now,
                            **({"rotor": b.rotor} if hasattr(b, "rotor") else {}),
                        )
                        _send(local, buf.getvalue())
                    rgb = np.frombuffer(_receive(src), dtype=np.uint8).reshape(360, 640, 3).copy()
                    goal = e.s
                    task = (
                        f"Seal both breaches and reach {goal['goal']:g} units by {goal['deadline']:g} seconds. "
                        f"At {goal['capacity']:g} the ship sinks."
                    )
                    return dict(rgb=rgb, instruction=task, chart=sketch(chart), **robot.read())

                agent(observe, robot)

            result = e.play(call)
            _send(local, b"")
            if proc.wait(timeout=90):
                raise RuntimeError("Camera exited with an error")
            return result
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def capture(app, args):
    import numpy as np
    from PIL import Image
    from cameras import Cameras
    from playback import read

    viewer = Cameras(
        app,
        {
            n: (
                tuple(args.small)
                if args.movie and n not in ("player", "service", "pour", "spill", "glass")
                else tuple(args.size)
            )
            for n in args.cameras
        },
    )
    try:
        for path in args.log:
            d, report = read(path)
            index = d["frames"]
            t, links, names, parts = [d[n] for n in ("t", "links", "names", "fixtures")]
            out = args.out / path.stem
            out.mkdir(parents=True, exist_ok=True)
            viewer.arrange(report["start"])
            if args.movie:
                sel = list(range(0, len(index), args.stride))
                if sel[-1] != len(index) - 1:
                    sel.append(len(index) - 1)
                if args.inserts:
                    moments = [e["t"] for e in report["events"] if e["event"] == "tipped"]
                    sel = [
                        j for j in sel if any(-0.16 <= t[index[j]] - t0 <= 1.52 for t0 in moments)
                    ]
                if args.window:
                    lo, hi = args.window
                    sel = [j for j in sel if lo <= t[index[j]] <= hi]
                if args.frames:
                    sel = sel[: args.frames]
            else:
                times = args.times or (0.0, 8.78, 9.03, 19.6, t[-1])
                sel = [int(np.argmin(abs(t[index] - s))) for s in times]
            rows = [int(index[j]) for j in sel]
            (out / ("inserts.json" if args.inserts else "rows.json")).write_text(json.dumps(rows))
            for i, j in enumerate(sel):
                k = int(index[j])
                imgs = viewer.draw(
                    links[j],
                    names,
                    parts[k],
                    d["balls"][k],
                    d["sealed"][k],
                    d["water"][k],
                    t[k],
                    args.samples,
                    d["rotor"][k] if "rotor" in d else None,
                )
                for n, a in imgs.items():
                    if not i and a.std() < 2:
                        raise ValueError("empty " + n)
                    Image.fromarray(a).save(
                        out / (n + "-%04d.jpg" % (j if args.inserts else i)),
                        quality=95,
                        subsampling=0,
                    )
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
    if len(sys.argv) == 3 and sys.argv[1] == "--viewer":
        _render(int(sys.argv[2]))
        sys.exit(0)
    p = argparse.ArgumentParser()
    p.add_argument("log", nargs="+", type=Path)
    p.add_argument("--out", type=Path, default=Path("rendered"))
    p.add_argument("--movie", action="store_true")
    p.add_argument(
        "--inserts",
        action="store_true",
        help="save only the frames around bucket tips, using the original frame index",
    )
    p.add_argument("--frames", type=int)
    p.add_argument("--times", nargs="+", type=float)
    p.add_argument("--window", nargs=2, type=float)
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--cameras", nargs="+", default=["player", "head", "service"])
    p.add_argument("--size", type=int, nargs=2, default=(1280, 720))
    p.add_argument("--small", type=int, nargs=2, default=(512, 288))
    p.add_argument("--stride", type=int, default=1)
    args = p.parse_args()
    if args.inserts and (not args.movie or args.stride != 1):
        p.error("--inserts requires --movie and stride 1")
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
