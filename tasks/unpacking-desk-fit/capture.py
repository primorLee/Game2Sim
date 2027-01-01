"""Record a run at 20 Hz and export its two CPU camera views."""
import argparse
import gzip
import json
from contextlib import ExitStack, closing
from pathlib import Path

from env.layout import NAMES
from env.rules import HZ
from env.trial import run
from env.world import COLORS

FPS = 15


def sample(session):
    world, game = session.world, session.game
    b = world.b
    return {
        "tick": game.tick,
        "joints": [b.getJointState(world.robot, i)[:2] for i in range(5)],
        "targets": world.target,
        "cover": b.getJointState(world.lid, 0)[:2],
        "cover_contact_n": sum(c[9] for c in b.getContactPoints(world.lid, world.robot)),
        "opened": game.opened,
        "action": next((e for e in reversed(game.events) if "args" in e), None),
        "poses": {name: b.getBasePositionAndOrientation(body) for name, body in world.items.items()},
        "finger_forces": {name: [(c[4], c[9]) for c in b.getContactPoints(body, world.robot)]
                          for name, body in world.items.items()},
        "on_table": [name for name, body in world.items.items() if b.getContactPoints(body, world.desk)],
        "placed": sorted(game.valid),
    }


def frame(session, plan, seed, speed, action):
    from PIL import Image, ImageDraw, ImageFont

    game = session.game
    page = Image.new("RGB", (1280, 720), "#142530")
    page.paste(Image.fromarray(session.picture(960, 540)).convert("RGB"), (0, 90))
    page.paste(Image.fromarray(session.picture(286, 162, wrist=True)).convert("RGB"), (977, 143))
    draw = ImageDraw.Draw(page)

    def label(x, y, message, size=21, color="#f0f4ec"):
        draw.text((x, y), message, fill=color, font=ImageFont.load_default(size=size))

    label(32, 23, "Desk placement", 33)
    label(460, 30, f"{plan}     /     Seed {seed}     /     {speed}x", 22, "#b0cbc7")
    label(979, 20, f"{len(game.valid)} / 5 placed", 34, "#8ee1bb")
    label(978, 101, "Gripper camera", 20)
    for i, (name, color) in enumerate(zip(NAMES, COLORS)):
        y = 348 + 52*i
        draw.rectangle((980, y+4, 995, y+19), fill=tuple(round(v*255) for v in color[:3]))
        label(1008, y, name.replace("_", " ").capitalize(), 20)
        if name in game.valid:
            label(1180, y, "Fits", 19, "#8ee1bb")
    if game.outcome == "playing":
        label(32, 657, f"Current action   /   {action}", 23)
    else:
        label(32, 657, "All items placed" if game.outcome == "complete" else "Arrangement incomplete", 23)
    label(978, 657, f"Elapsed    {game.seconds:.2f} s", 21, "#b0cbc7")
    return page.tobytes()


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
            writer = stack.enter_context(closing(imageio_ffmpeg.write_frames(
                str(video), (1280, 720), fps=FPS, codec="libx264", quality=7)))
            writer.send(None)

        def observe(session):
            game = session.game
            final = game.outcome != "playing"
            if stream and (game.tick % 6 == 0 or final):
                print(json.dumps(sample(session), separators=(",", ":")), file=stream)
            if writer:
                action = next((e["event"] for e in reversed(game.events) if "args" in e), "reset")
                speed = 1 if action in ("lower", "release", "pinch", "submit") else 4
                if final or game.tick % (speed * HZ // FPS) == 0:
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
