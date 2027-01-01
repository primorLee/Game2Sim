"""Record link/parcel poses, contact forces and events; optionally render CPU video."""
import argparse
import gzip
import json
from pathlib import Path

from env.interface import camera
from env.rules import DEADLINE_S
from env.trial import run
from env.world import HZ

FRAME_RATE = 15
VIDEO_INTERVAL = 32


def sample(world, game):
    b = world.b
    return {"tick": game.tick,
            "targets": [*world.goal, world.height, world.opening],
            "base": b.getBasePositionAndOrientation(world.robot),
            "joints": [b.getJointState(world.robot, index)[:2] for index in range(3)],
            "parcels": {name: b.getBasePositionAndOrientation(body)
                        for name, body in world.parcels.items()},
            "contacts": {name: [{"link": point[4], "normal_force_n": point[9]}
                                for point in b.getContactPoints(body, world.robot)]
                         for name, body in world.parcels.items()},
            "floor_parcels": [name for name, body in world.parcels.items()
                              if b.getContactPoints(body, world.floor)],
            "score": len(game.delivered)}


def make_frame(world, game, plan, seed, speed):
    from PIL import Image, ImageDraw, ImageFont

    def image(width, height, overhead):
        return Image.frombytes("RGBA", (width, height),
                               camera(world, width, height, overhead).tobytes()).convert("RGB")

    frame = image(1280, 720, True)
    draw = ImageDraw.Draw(frame)
    draw.rectangle((0, 0, 1280, 66), fill="#10212d")
    status = "Complete" if game.completed else "Time up" if game.timed_out else "Loading"
    font = ImageFont.load_default(size=23)
    draw.text((24, 19), f"{plan}    seed {seed}    {speed:g}x", fill="white", font=font)
    clock = f"{game.seconds:.1f} s" if "deadline" in game.rules_off else f"{game.seconds:.1f}/{DEADLINE_S} s"
    draw.text((760, 19), f"{len(game.delivered)}/{game.count} boxes   "
                         f"{clock}   {status}", fill="white", font=font)
    draw.rectangle((960, 476, 1264, 695), fill="#10212d")
    draw.text((969, 481), "Robot camera", fill="white", font=ImageFont.load_default(size=16))
    frame.paste(image(288, 180, False), (968, 507))
    return frame.tobytes()


def capture(plan, seed, trace, video, *, count=5, rules_off=()):
    if trace:
        trace.parent.mkdir(parents=True, exist_ok=True)
    if video:
        import imageio_ffmpeg
        video.parent.mkdir(parents=True, exist_ok=True)
        writer = imageio_ffmpeg.write_frames(str(video), (1280, 720),
                                            fps=FRAME_RATE, codec="libx264", quality=6)
        writer.send(None)
    else:
        writer = None
    recording = gzip.open(trace, "wt", encoding="utf-8") if trace else None

    def observe(world, game):
        if recording and (game.tick % 6 == 0 or game.over):
            print(json.dumps(sample(world, game), separators=(",", ":")), file=recording)
        if not writer:
            return
        unloading = game.events and game.events[-1]["event"] == "place"
        near_timeout = "deadline" not in game.rules_off and game.seconds >= DEADLINE_S - 2
        interval = HZ // FRAME_RATE if unloading or near_timeout else VIDEO_INTERVAL
        if game.tick % interval == 0 or game.over:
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
    parser.add_argument("plan", choices=["short_route", "detour_route", "carry_without_releasing_last_box"])
    parser.add_argument("seed", type=int)
    parser.add_argument("--count", type=int, choices=(1, 5), default=5)
    parser.add_argument("--trace", type=Path)
    parser.add_argument("--video", type=Path)
    parser.add_argument("--off", action="append", choices=("deadline", "delivery"), default=[])
    args = parser.parse_args()
    result = capture(args.plan, args.seed, args.trace, args.video, count=args.count, rules_off=args.off)
    print(json.dumps({key: result[key] for key in ("completed", "timed_out", "seconds", "source_score")}))


if __name__ == "__main__":
    main()
