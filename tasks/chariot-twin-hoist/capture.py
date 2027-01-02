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
    """A private child process hosts the renderer. It never advances physics."""
    import socket
    from io import BytesIO

    with socket.socket(fileno=fd) as sock, sock.makefile("rb") as src:
        msg = json.loads(_receive(src))
        if msg["parallel"]:
            from env.model import use_parallel

            use_parallel()
        app = launch()
        try:
            import numpy as np
            from cameras import Cameras

            view = Cameras(app, {"left": (640, 360), "right": (640, 360)})
            try:
                view.arrange(msg["s"])
                _send(sock, b"ready")
                while True:
                    frame = _receive(src)
                    if not frame:
                        break
                    with np.load(BytesIO(frame), allow_pickle=False) as data:
                        rgb = view.draw(
                            data["names"],
                            data["links"],
                            data["items"],
                            data["slide"],
                            6,
                        )
                    for eye in ("left", "right"):
                        _send(sock, rgb[eye].tobytes())
            finally:
                view.close()
        finally:
            app.close()


def scoreboard(row, score):
    """Numbers visible on the player HUD, with no object poses or future outcomes."""
    return dict(
        retained=bin(int(score.collected)).count("1"),
        hold_ms=[int(t) for t in score.total],
        supports=bin(int(row[9])).count("1"),
        travel_mm=abs(int(row[1])),
        axle_mm=[int(row[2]), int(row[3])],
    )


def play_agent(agent, seed=0, record=None):
    """agent(observe, team). RGB is sampled at the current physics tick on demand."""
    import socket, subprocess
    from io import BytesIO
    from env.model import LABEL, DEX3
    from env.layout import layout
    from env.trial import episode

    local, peer = socket.socketpair()
    with local, peer, local.makefile("rb") as src:
        proc = subprocess.Popen(
            [
                sys.executable,
                str(Path(__file__).resolve()),
                "--viewer",
                str(peer.fileno()),
            ],
            pass_fds=(peer.fileno(),),
        )
        peer.close()
        try:
            import numpy as np

            _send(
                local,
                json.dumps(
                    dict(s=layout(seed), parallel=LABEL == "Gen3" and not DEX3)
                ).encode(),
            )
            if _receive(src) != b"ready":
                raise RuntimeError("Camera did not initialize")

            def eyes(world, score):
                with BytesIO() as buf:
                    np.savez(
                        buf,
                        names=world.links,
                        links=world.bodies,
                        items=world.objects,
                        slide=world.slide,
                    )
                    _send(local, buf.getvalue())
                from env.detect import measure

                signals = measure(world.objects, world.slide, world.hits)
                images = {
                    key: np.frombuffer(_receive(src), dtype=np.uint8)
                    .reshape(360, 640, 3)
                    .copy()
                    for key in ("left", "right")
                }

                images["scoreboard"] = scoreboard(signals, score)
                return images

            def play(team):
                def observe():
                    return dict(
                        **team.camera(),
                        **team.look(),
                        signs=team.signs.copy(),
                        instruction="Catch all six gems and release the cart on the exit cradle. Hold both ends within 14 mm and the tray centre within 25 mm of each target for 0.60 s.",
                    )

                agent(observe, team)

            r = episode(seed, [], play, record=record, view=eyes)
            _send(local, b"")
            if proc.wait(timeout=90):
                raise RuntimeError("camera process exited with an error")
            return r
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def capture(app, args):
    from PIL import Image
    from playback import read

    d = read(args.log)
    from env import model

    if model.DEX3 and "left_finger" in d["names"]:
        model.use_parallel()
    from cameras import Cameras
    import numpy as np

    dims = {
        k: tuple(args.small if k in ("left", "right") else args.size)
        for k in args.cameras
    }
    viewer = Cameras(app, dims, len(d["ids"]))
    try:
        viewer.arrange(d["report"]["actual"])
        ts = d["time"]
        picks = (
            [int(np.argmin(np.abs(ts - v))) for v in args.times]
            if args.times
            else range(len(ts))
        )
        for count, k in enumerate(picks):
            if not args.window[0] <= ts[k] <= args.window[1]:
                continue
            images = viewer.draw(
                d["names"], d["links"][k], d["items"][k], d["slide"][k], args.samples
            )
            for name, image in images.items():
                Image.fromarray(image).save(
                    args.out / (name + "-%04d.jpg" % k), quality=95, subsampling=0
                )
            if args.times or k % 100 == 0:
                print("FRAME", k, ts[k], flush=True)
    finally:
        viewer.close()


if __name__ == "__main__":
    if sys.argv[1:2] == ["--viewer"]:
        fd = int(sys.argv[2])
        del sys.argv[1:]
        _render(fd)
        sys.exit(0)
    p = argparse.ArgumentParser()
    p.add_argument("log", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--times", nargs="+", type=float)
    p.add_argument("--window", nargs=2, type=float, default=[0.0, 91.0])
    p.add_argument("--samples", type=int, default=5)
    p.add_argument("--cameras", nargs="+", default=["player", "left"])
    p.add_argument("--size", nargs=2, type=int, default=[1280, 720])
    p.add_argument("--small", nargs=2, type=int, default=[448, 252])
    args = p.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    app = launch()
    try:
        capture(app, args)
        print("CAMERA_DONE", flush=True)
    finally:
        app.close()
