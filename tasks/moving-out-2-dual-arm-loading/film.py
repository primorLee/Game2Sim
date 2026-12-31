"""Render a complete trial at 1x, with a brief labeled hold on its last state.

    python film.py win 4101 win.mp4
    python film.py lose 4101 lose.mp4
    python film.py win 4101 preview.png --at 6.5

Requires Pillow, DejaVu fonts and (for movies) ffmpeg with libx264. Set
MUJOCO_GL before starting Python if rendering on a headless machine.
"""

import argparse
import math
import subprocess
from functools import lru_cache
from pathlib import Path

import mujoco as mj
from env.trial import simulate
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT, HEADER, VIEW = 1280, 860, 80, 676
FPS, HOLD = 25, 40
BG, WHITE, GRAY = "#101b28", "#f2f7fc", "#b2c3d4"
LINE, GREEN, CORAL = "#34495b", "#65e2bf", "#ff9b7d"
PLANS = {"win": "Overlapping moves", "lose": "Serial moves"}


@lru_cache(None)
def font(size, face):
    name = {
        "bold": "DejaVuSans-Bold.ttf",
        "mono": "DejaVuSansMono.ttf",
        "regular": "DejaVuSans.ttf",
    }[face]
    path = Path("/usr/share/fonts/truetype/dejavu") / name
    return ImageFont.truetype(str(path) if path.is_file() else name, size)


def hud(rgb, plan, seed, result, t):
    """The count comes from scoring events, including loss of prior credit."""
    delivered = set()
    for event in result["events"]:
        if event["t"] > t + 1e-9:
            continue
        if event["event"] == "credit":
            delivered.add(event["item"])
        elif event["event"] == "revoke":
            delivered.discard(event["item"])
    done = t >= result["seconds"] - 1e-9
    deadline = result["deadline"]
    remaining = max(0, deadline - t)
    if done:
        state = (
            "Complete"
            if result["completed"]
            else "Time up"
            if remaining < 1e-9
            else "Incomplete"
        )
        color = GREEN if result["completed"] else CORAL
    else:
        state = "In progress"
        color = WHITE

    frame = Image.new("RGB", (WIDTH, HEIGHT), BG)
    frame.paste(Image.fromarray(rgb), (0, HEADER))
    draw = ImageDraw.Draw(frame)

    def label(x, y, text, size, fill=WHITE, face="regular", anchor="lm"):
        draw.text((x, y), text, fill=fill, font=font(size, face), anchor=anchor)

    label(28, 39, "Dual Panda loading", 32, face="bold")
    draw.line((398, 23, 398, 57), fill=LINE, width=2)
    label(424, 40, PLANS[plan], 27, GREEN if plan == "win" else "#c1baff", "bold")
    playback = "Final frame held" if done else "1× speed"
    label(1250, 40, f"MuJoCo   /   Seed {seed}   /   {playback}", 21, GRAY, anchor="rm")

    label(30, 786, "Delivered", 20, GRAY)
    label(28, 826, f"{len(delivered)} / 5", 32, face="bold")
    for i in range(5):
        x = 138 + i * 27
        draw.rounded_rectangle(
            (x, 817, x + 20, 834), radius=3, fill=GREEN if i < len(delivered) else LINE
        )
    draw.line((296, 778, 296, 840), fill=LINE, width=2)
    label(332, 787, f"{t:.3f} s elapsed", 21, GRAY, "mono")
    label(935, 787, f"{deadline:g} s limit", 21, GRAY, "mono", "rm")
    draw.rounded_rectangle((332, 819, 935, 831), radius=6, fill=LINE)
    progress = round(603 * min(1, t / deadline))
    if progress:
        draw.rounded_rectangle(
            (332, 819, 332 + progress, 831),
            radius=min(6, progress // 2),
            fill=color if done else "#85bfe4",
        )
    draw.line((973, 778, 973, 840), fill=LINE, width=2)
    label(1250, 785, state, 23, color, "bold", "rm")
    label(
        1251,
        826,
        f"{remaining:.3f} s left",
        29,
        CORAL if not done and remaining < 3 else color,
        "mono",
        "rm",
    )
    return frame


def encode(path, render, seconds):
    """Frame n samples t=n/FPS. Show the terminal tick even between frames."""
    command = [
        "ffmpeg",
        "-nostdin",
        "-loglevel",
        "error",
        "-y",
        "-filter_threads",
        "1",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s:v",
        f"{WIDTH}x{HEIGHT}",
        "-framerate",
        str(FPS),
        "-i",
        "pipe:0",
        "-an",
        "-vf",
        "scale=out_color_matrix=bt709",
        "-pix_fmt",
        "yuv420p",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-c:v",
        "libx264",
        "-threads:v",
        "2",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-maxrate",
        "2400k",
        "-bufsize",
        "3600k",
        "-movflags",
        "+faststart",
        str(path),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as writer:
        for n in range(math.ceil(seconds * FPS - 1e-9)):
            writer.stdin.write(render(n / FPS).tobytes())
        last = render(seconds).tobytes()
        for _ in range(HOLD):
            writer.stdin.write(last)
        writer.stdin.close()
        if writer.wait():
            raise RuntimeError(f"ffmpeg returned {writer.returncode}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", choices=PLANS)
    parser.add_argument("seed", type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--at", type=float, help="save a single PNG at this simulation time (s)"
    )
    args = parser.parse_args()
    suffix = ".mp4" if args.at is None else ".png"
    if args.output.suffix.lower() != suffix:
        parser.error(f"expected a {suffix} path")
    result = simulate(args.plan, args.seed, (), record=True)
    model, states = result["model"], result["qpos"]
    dt, seconds = model.opt.timestep, result["seconds"]
    if len(states) != round(seconds / dt) + 1:
        raise ValueError(
            "Expected one state per simulation tick, including reset and terminal states"
        )
    if args.at is not None and not 0 <= args.at <= seconds:
        parser.error(f"choose a time from 0 to {seconds} s")

    # These settings affect only the view of the completed simulation.
    model.vis.global_.fovy = 31
    model.vis.global_.offwidth = max(WIDTH, model.vis.global_.offwidth)
    model.vis.global_.offheight = max(VIEW, model.vis.global_.offheight)
    model.vis.headlight.ambient[:] = [0.29, 0.29, 0.32]
    model.vis.headlight.diffuse[:] = [0.30, 0.30, 0.30]
    if model.nlight >= 2:
        model.light_diffuse[0] = [0.355, 0.345, 0.327]
        model.light_diffuse[1] = [0.12, 0.13, 0.175]
    camera = mj.MjvCamera()
    mj.mjv_defaultCamera(camera)
    camera.lookat[:] = [0, 0.01, 0.22]
    camera.azimuth, camera.elevation, camera.distance = 90, -52, 2.08
    options = mj.MjvOption()
    options.geomgroup[3:] = 0
    data = mj.MjData(model)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with mj.Renderer(model, height=VIEW, width=WIDTH) as renderer:

        def render(t):
            index = round(t / dt)
            data.qpos[:] = states[index]
            mj.mj_forward(model, data)
            renderer.update_scene(data, camera=camera, scene_option=options)
            return hud(renderer.render(), args.plan, args.seed, result, index * dt)

        if args.at is None:
            encode(args.output, render, seconds)
        else:
            render(args.at).save(args.output)
    print(f"{args.output}  {args.output.stat().st_size:,} bytes  trial {seconds:.3f} s")


if __name__ == "__main__":
    main()
