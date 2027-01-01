"""Record a run at 20 Hz and export its two CPU camera views."""

import argparse
import gzip
import json
from contextlib import ExitStack, closing
from pathlib import Path

from env.rules import HZ
from env.trial import run

FPS = 20


def sample(session):
    world, game = session.world, session.game
    b = world.b
    return {
        "tick": game.tick,
        "joints": [b.getJointState(world.robot, i)[:2] for i in range(5)],
        "targets": world.target,
        "camera_mount": [0.075, -0.153, 0.080],
        "cover": b.getJointState(world.lid, 0)[:2],
        "cover_contact_n": sum(c[9] for c in b.getContactPoints(world.lid, world.robot)),
        "opened": game.opened,
        "action": next((e for e in reversed(game.events) if "args" in e), None),
        "poses": {name: b.getBasePositionAndOrientation(body) for name, body in world.items.items()},
        "finger_forces": {
            name: [(c[4], c[9]) for c in b.getContactPoints(body, world.robot)]
            for name, body in world.items.items()
        },
        "on_table": [name for name, body in world.items.items() if b.getContactPoints(body, world.desk)],
        "placed": sorted(game.valid),
    }


def frame(session, plan, seed, speed, action):
    from view.film import compose

    game = session.game
    end = (
        ""
        if game.outcome == "playing"
        else ("Complete" if game.outcome == "complete" else "Incomplete arrangement")
    )
    if not game.opened and action != "reset":
        action = "Opening the moving carton"
    return compose(
        session.picture(1280, 720),
        session.picture(288, 162, wrist=True),
        "Study   /   Unpacking",
        plan,
        seed,
        speed,
        f"{len(game.valid)} / 5 placed",
        f"{game.seconds:.1f} s",
        action,
        end,
    )


def record(plan, seed, trace=None, video=None, off=()):
    with ExitStack() as stack:
        stream = None
        writer = None
        if trace:
            trace.parent.mkdir(parents=True, exist_ok=True)
            stream = stack.enter_context(gzip.open(trace, "wt", encoding="utf-8"))
        if video:
            import imageio_ffmpeg

            video.parent.mkdir(parents=True, exist_ok=True)
            writer = stack.enter_context(
                closing(
                    imageio_ffmpeg.write_frames(
                        str(video), (1280, 720), fps=FPS, codec="libx264", quality=7
                    )
                )
            )
            writer.send(None)

        next_tick = 0

        def observe(session):
            nonlocal next_tick
            game = session.game
            final = game.outcome != "playing"
            if stream and (game.tick % 6 == 0 or final):
                print(json.dumps(sample(session), separators=(",", ":")), file=stream)
            if writer:
                action = next((e["event"] for e in reversed(game.events) if "args" in e), "reset")
                speed = 1 if game.seconds < 3 or action in ("lower", "release", "pinch", "submit") else 3
                if final or game.tick >= next_tick:
                    next_tick = game.tick + speed * HZ // FPS
                    pixels = frame(session, plan, seed, speed, action)
                    for _ in range(FPS if final else 1):
                        writer.send(pixels)

        result = run(plan, seed, off, observe=observe)
        if stream:
            print(json.dumps({"result": result}, separators=(",", ":")), file=stream)
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", choices=("reserve", "first_free", "hover_last", "nothing"))
    parser.add_argument("seed", type=int)
    parser.add_argument("--off", choices=("fit", "release"), action="append", default=[])
    parser.add_argument("--video", type=Path)
    parser.add_argument("--trace", type=Path)
    result = record(**vars(parser.parse_args()))
    print({k: result[k] for k in ("completed", "timed_out", "seconds", "benchmark_score")})
