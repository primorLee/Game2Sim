"""Record link/parcel poses, contact forces and events; optionally render CPU video."""

import argparse
import gzip
import json
from pathlib import Path

from env.interface import camera
from env.rules import DEADLINE_S
from env.trial import run
from env.world import HZ

FRAME_RATE = 20
VIDEO_INTERVAL = 18


def sample(world, game):
    b = world.b
    return {
        "tick": game.tick,
        "targets": [*world.goal, world.height, world.opening],
        "action": game.events[-1] if game.events else None,
        "camera_mount": [0.213, -0.155, 0.53],
        "base": b.getBasePositionAndOrientation(world.robot),
        "joints": [b.getJointState(world.robot, index)[:2] for index in range(3)],
        "parcels": {name: b.getBasePositionAndOrientation(body) for name, body in world.parcels.items()},
        "contacts": {
            name: [
                {"link": point[4], "normal_force_n": point[9]}
                for point in b.getContactPoints(body, world.robot)
            ]
            for name, body in world.parcels.items()
        },
        "floor_parcels": [
            name for name, body in world.parcels.items() if b.getContactPoints(body, world.floor)
        ],
        "score": len(game.delivered),
    }


def make_frame(world, game, plan, seed, speed):
    from view.film import compose

    status = "Complete" if game.completed else "Time up" if game.timed_out else ""
    action = next(
        (
            e["event"]
            for e in reversed(game.events)
            if e["event"] in ("drive", "drive_loaded", "grasp", "place", "hold_in_bay")
        ),
        "Start",
    )
    clock = (
        f"{game.seconds:.1f} s"
        if "deadline" in game.rules_off
        else f"{game.seconds:.1f} / {DEADLINE_S} s"
    )
    return compose(
        camera(world, 1280, 720, True),
        camera(world, 288, 162),
        "Dock 04   /   Timed loading",
        plan,
        seed,
        speed,
        f"{len(game.delivered)} / {game.count} boxes",
        clock,
        action,
        status,
    )


def capture(plan, seed, trace, video, *, count=5, rules_off=()):
    if trace:
        trace.parent.mkdir(parents=True, exist_ok=True)
    if video:
        import imageio_ffmpeg

        video.parent.mkdir(parents=True, exist_ok=True)
        writer = imageio_ffmpeg.write_frames(
            str(video), (1280, 720), fps=FRAME_RATE, codec="libx264", quality=6
        )
        writer.send(None)
    else:
        writer = None
    recording = gzip.open(trace, "wt", encoding="utf-8") if trace else None

    next_tick = 0

    def observe(world, game):
        nonlocal next_tick
        if recording and (game.tick % 6 == 0 or game.over):
            print(json.dumps(sample(world, game), separators=(",", ":")), file=recording)
        if not writer:
            return
        unloading = game.events and game.events[-1]["event"] in ("place", "delivered")
        near_timeout = "deadline" not in game.rules_off and game.seconds >= DEADLINE_S - 2
        interval = HZ // FRAME_RATE if unloading or near_timeout else VIDEO_INTERVAL
        if game.tick >= next_tick or game.over:
            next_tick = game.tick + interval
            frame = make_frame(world, game, plan, seed, interval * FRAME_RATE / HZ)
            for _ in range(FRAME_RATE if game.over else 1):
                writer.send(frame)

    try:
        result = run(plan, seed, rules_off, count=count, observer=observe)
        if recording:
            print(json.dumps({"result": result}, separators=(",", ":")), file=recording)
        return result
    finally:
        if recording:
            recording.close()
        if writer:
            writer.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "plan", choices=["short_route", "detour_route", "carry_without_releasing_last_box"]
    )
    parser.add_argument("seed", type=int)
    parser.add_argument("--count", type=int, choices=(1, 5), default=5)
    parser.add_argument("--trace", type=Path)
    parser.add_argument("--video", type=Path)
    parser.add_argument("--off", action="append", choices=("deadline", "delivery"), default=[])
    args = parser.parse_args()
    result = capture(args.plan, args.seed, args.trace, args.video, count=args.count, rules_off=args.off)
    print(
        json.dumps({key: result[key] for key in ("completed", "timed_out", "seconds", "source_score")})
    )


if __name__ == "__main__":
    main()
