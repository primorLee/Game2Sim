"""Records a trial, and makes a video from the recording. Needs imageio and imageio-ffmpeg.

    python -m env.film record together 0 recordings/win-0.npz
    python -m env.film video recordings/win-0.npz recordings/win-0.mp4

A recording has 20 rows per second: the joints, the speeds, and the commands of everything, what each robot is
doing, what touches what, the score, and the events. The video is made from it afterward, so the camera and the speed can still change.
"""

import json
import sys

import numpy as np

from env.scene import TASKS, layout

ROWS, FRAMES = 20, 30  # rows and frames per second
FAST, BEFORE, AFTER = 4, 2.0, 1.0  # the speed of the long drives, and for how long it is normal around an event
BANNER = {"win": "side by side, then one scanner each", "lose": "one room each, to save time", "shortcut": "one robot does everything"}


def record(plan, seed, path, rules_off=()):
    from env.trial import run

    rows, steps = {name: [] for name in ("time", "qpos", "qvel", "ctrl", "score", "left", "arm_out", "doing", "touching")}, [0]
    about, start = {"plan": plan, "seed": seed, "rules_off": list(rules_off)}, layout(seed)
    places = {**{task: (x, TASKS[task]) for task, x in start["stations"].items()}, **{f"{wall} scanner": (x, wall) for wall, x in start["scanners"].items()}}

    def doing(robot):
        if robot.working:
            return min(places, key=lambda name: robot.far(robot.spot(*places[name])))
        return "drive" if robot.moving() else "stand"

    def watch(model, data, game, robots):
        steps[0] += 1
        about["events"] = game.events
        if (steps[0] * ROWS) % 50 < ROWS or game.over:
            left = game.left()
            pairs = {tuple(sorted(model.body(model.geom_bodyid[g]).name or "ship" for g in pair)) for pair in data.contact.geom[:data.ncon]}
            values = (game.seconds, data.qpos.copy(), data.qvel.copy(), data.ctrl.copy(), game.score, np.nan if left is None else left, [robot.working for robot in robots.values()], [doing(robot) for robot in robots.values()],
                      json.dumps(sorted(p for p in pairs if not all("wheel" in name or name == "ship" for name in p))))
            for store, value in zip(rows.values(), values):
                store.append(value)

    try:
        about.update(run(plan, seed, rules_off, watch))
    finally:  # a trial that crashes leaves a file too
        np.savez_compressed(path, about=json.dumps(about), **{name: np.array(values, np.float32 if name in ("qvel", "ctrl") else None) for name, values in rows.items()})
    return about


def frames(events, end):
    """The moments to show, with the speed at each: fast while nothing happens, and normal around every event."""
    marks = [event["t"] for event in events if event["event"] not in ("robots touch", "scanner released")]
    t, moments = 0.0, []
    while t < end:
        speed = 1 if any(mark - BEFORE <= t <= mark + AFTER for mark in marks) else FAST
        moments.append((t, speed))
        t += speed / FRAMES
    return moments


def video(source, path, still=None):
    """The whole ship from above, like in the game, and below it what red and blue see."""
    import imageio
    import mujoco
    from PIL import Image, ImageDraw, ImageFont

    from env.picture import Pictures, free
    from env.scene import build

    rows = np.load(source)
    about = json.loads(str(rows["about"]))
    start, events, time = layout(about["seed"]), about["events"], rows["time"]
    model = build(start, look=True)
    data = mujoco.MjData(model)
    above, inside = Pictures(model, 1280, 540, cut=True), Pictures(model, 400, 300)
    font = {size: ImageFont.load_default(size) for size in (18, 22, 34)}
    dark, white, grey, red, green = (14, 16, 18), (240, 240, 240), (150, 156, 160), (255, 92, 76), (110, 240, 150)
    kind = {"together": "win", "apart": "lose", "alone": "shortcut"}.get(about["plan"])
    last = events[-1]

    def draw(t, speed):
        k = min(int(np.searchsorted(time, t)), len(time) - 1)
        before = max(k - 1, 0)
        part = 0 if time[k] == time[before] else float(np.clip((t - time[before]) / (time[k] - time[before]), 0, 1))
        data.qpos[:], data.time = rows["qpos"][before] * (1 - part) + rows["qpos"][k] * part, t
        mujoco.mj_normalizeQuat(model, data.qpos)
        mujoco.mj_forward(model, data)
        left, over = rows["left"][k], t >= last["t"]
        alarm = bool(np.isfinite(left))
        picture = Image.new("RGB", (1280, 720), dark)
        picture.paste(Image.fromarray(above.take(data, free([4.62, -0.10, 0.3], 9.6, -66, 90), alarm=alarm)), (0, 0))
        pen = ImageDraw.Draw(picture)
        for robot, x in (("red", 0), ("blue", 1060)):  # each robot shows the camera that it needs at this moment
            works = rows["arm_out"][k][("red", "blue").index(robot)]
            seen = Image.fromarray(inside.take(data, f"{robot} {'d435i_camera_rgb' if works else 'nav_camera_rgb'}", alarm=alarm))
            seen = seen.rotate(90, expand=True).resize((135, 180)) if works else seen.resize((220, 165))
            picture.paste(seen, (x + (42 if works else 0), 540 if works else 548))
            pen.text((x + (8 if robot == "red" else 212), 518), f"{robot}: {'head' if works else 'navigation'} camera", font=font[18], fill=white, anchor="lt" if robot == "red" else "rt")
        done = {event["task"] for event in events if event["event"] == "task done" and event["t"] <= t}
        saved = any(event["event"] == "reactor nominal" and event["t"] <= t for event in events)
        if over:
            text, color = ("CREW WINS", green) if about["completed"] else ("REACTOR MELTDOWN" if about["timed_out"] else last["why"].upper(), red)
        elif alarm:
            text, color = f"REACTOR ALARM, MELTDOWN IN {left:.0f} s", red
        else:
            text, color = "TASKS", white
        pen.text((640, 562), text, font=font[34], fill=color, anchor="mt")
        x = 640 - 338
        for name, ticked in [(name, name in done) for name in TASKS] + [("reactor", saved)]:
            pen.rectangle([x, 614, x + 16, 630], outline=green if ticked else grey, width=2, fill=green if ticked else None)
            pen.text((x + 24, 612), name, font=font[22], fill=white if ticked else grey)
            x += 138
        pen.text((640, 650), f"score {rows['score'][k]:.0f} of 5   |   plan: {BANNER.get(kind, about['plan'])}", font=font[22], fill=white, anchor="mt")
        pen.text((640, 684), f"seed {about['seed']}   |   {t:5.1f} s   |   {speed}x speed   |   impostor: {start['impostor']}", font=font[18], fill=grey, anchor="mt")
        return np.asarray(picture)

    if still is not None:
        imageio.imwrite(path, draw(still, 1))
    else:
        moments = frames(events, last["t"])
        with imageio.get_writer(path, fps=FRAMES, codec="libx264", quality=None, output_params=["-crf", "24", "-pix_fmt", "yuv420p"], macro_block_size=8) as writer:
            for t, speed in moments:
                writer.append_data(draw(t, speed))
            final = draw(last["t"], 1)
            for _ in range(3 * FRAMES):
                writer.append_data(final)
        print(f"{path}: {len(moments) / FRAMES + 3:.0f} s")
    above.close()
    inside.close()


if __name__ == "__main__":
    job, *rest = sys.argv[1:]
    if job == "record":
        about = record(rest[0], int(rest[1]), rest[2])
        print(rest[2], "completed" if about["completed"] else "not completed", f"{about['seconds']:.1f} s")
    else:
        video(rest[0], rest[1], float(rest[2]) if len(rest) > 2 else None)
