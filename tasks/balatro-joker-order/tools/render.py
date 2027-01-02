"""Renders a video from a recording of tools/record.py: a view from behind and beside the robot on what its hand works on,
with the robot's own camera and the view of a player on the card table as small pictures, and the score, the clock, the cards,
the Jokers, the action, the plan, the seed, and the speed factor on the screen.

    MUJOCO_GL=egl python tools/render.py recordings/win-0.npz videos/win-0.mp4
    MUJOCO_GL=egl python tools/render.py recordings/win-0.npz videos/win-0.mp4 --view fixed    the fixed camera "player"
    MUJOCO_GL=egl python tools/render.py recordings/lose-0.npz frames/lose-0.png --still 45 70 97   pictures, no video

Long drives run faster. The video goes back to 1x around every event that matters, and the fast speed
grows until the video is at most 5 minutes long.
Needs MuJoCo, numpy, imageio with ffmpeg, and Pillow. Nothing that is drawn here changes a trial.
"""

import argparse
import json
import math
import os
import sys
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")

import imageio.v2 as imageio  # noqa: E402
import mujoco  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

TASK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TASK))

from env import layout as L  # noqa: E402
from env import robot as R  # noqa: E402
from env import world as W  # noqa: E402
from env.rules import NUMBERS  # noqa: E402
from env.trial import says  # noqa: E402

W_, H_ = 1280, 720
PIP = (384, 216)
FPS = 30
FAST, SLOW = 6.0, 1.0
LONGEST_S = 290.0          # of video, below 5 minutes with the two seconds of the last frame
BEFORE, AFTER = 1.5, 1.5   # s of the trial at 1x before and after a key event
KEY = {"joker_placed", "card_laid", "refused", "hand_scored", "dropped", "played_discarded_card", "blind_beaten", "blind_missed",
       "round_clock_ended", "own_time_limit"}
# the view that follows the work: it looks at the point REACH in front of the base, at WORK_Z, from DISTANCE away,
# from behind the robot and SIDE degrees to one side. MuJoCo's azimuth is the direction the camera looks in,
# so azimuth = yaw puts the camera behind the robot
WORK_Z = 0.95
DISTANCE, ELEVATION, SIDE = 1.6, -36.0, 32.0
SMOOTH_S = 0.8              # s of the trial: time constant of the low pass on where the camera looks and from where
TABLE_VIEW = (384, 216)      # the view of a player who looks down on the table, always shown
BOLD = ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf")


def font(size):
    for path in BOLD:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def timeline(t0, t1, key_times, fast):
    """The trial time of every video frame, and the speed at it."""
    out, now = [], t0
    while now <= t1:
        speed = SLOW if any(-BEFORE <= k - now <= AFTER for k in key_times) else fast
        out.append((now, speed))
        now += speed / FPS
    if out[-1][0] < t1:
        out.append((t1, out[-1][1]))    # the last frame is the last of the recording, where the round ended
    return out


class Follow:
    """A free camera that follows the work of the robot, smoothed over time so that it does not jerk."""

    def __init__(self):
        self.cam = mujoco.MjvCamera()
        self.cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        self.cam.distance, self.cam.elevation = DISTANCE, ELEVATION
        self.lookat, self.azimuth, self.side = None, None, 1.0

    def _margin(self, lookat, azimuth):
        """How far the camera would be from the nearest wall, in m."""
        a, e = math.radians(azimuth), math.radians(ELEVATION)
        x = lookat[0] - DISTANCE * math.cos(e) * math.cos(a)
        y = lookat[1] - DISTANCE * math.cos(e) * math.sin(a)
        x0, x1, y0, y1 = L.ROOM
        return min(x - x0, x1 - x, y - y0, y1 - y)

    def update(self, base, dt):
        x, y, yaw = base
        work = np.array([x + L.REACH * math.cos(yaw), y + L.REACH * math.sin(yaw), WORK_Z])
        behind = math.degrees(yaw)
        # stay on one side, and change side only when the other one is clearly further from the walls
        if self._margin(work, behind - SIDE * self.side) > self._margin(work, behind + SIDE * self.side) + 0.3:
            self.side = -self.side
        want = behind + SIDE * self.side
        if self.lookat is None:
            self.lookat, self.azimuth = work, want
        else:
            k = 1.0 - math.exp(-dt / SMOOTH_S)
            self.lookat = self.lookat + (work - self.lookat) * k
            self.azimuth += ((want - self.azimuth + 180) % 360 - 180) * k
        self.cam.lookat[:] = self.lookat
        self.cam.azimuth = self.azimuth
        return self.cam


def said(e):
    """One event as a short line."""
    facts = [f"{k} {v}" if k in ("slot", "chips", "mult") else f"{v}" for k, v in e.items() if k in ("item", "slot", "hand", "card", "joker", "chips", "mult", "why", "rule_off")]
    return f"{e['t']:6.1f} s  {e['event']}" + (f"  {', '.join(facts)}" if facts else "")


def main(src, dst, view="track", stills=()):
    src, dst = Path(src), Path(dst)
    rec = np.load(src)
    meta = json.loads(src.with_suffix(".json").read_text(encoding="utf-8"))
    model = W.model(L.plan(meta["seed"]), look=True)
    data = mujoco.MjData(model)
    main_r, pip_r = mujoco.Renderer(model, H_, W_), mujoco.Renderer(model, PIP[1], PIP[0])
    table_r = mujoco.Renderer(model, TABLE_VIEW[1], TABLE_VIEW[0])
    opt = mujoco.MjvOption()
    opt.geomgroup[:] = [1, 1, 1, 0, 0, 0]
    fixed = "player"
    follow = Follow()
    t = rec["t"]
    events = meta["events"]
    key_times = [e["t"] for e in events if e["event"] in KEY]
    fast = FAST
    frames = timeline(float(t[0]), float(t[-1]), key_times, fast)
    while len(frames) / FPS > LONGEST_S:      # a long trial runs faster, so that no video is longer than 5 minutes
        fast *= 1.25
        frames = timeline(float(t[0]), float(t[-1]), key_times, fast)
    big, small = font(26), font(20)
    round_s, goal = NUMBERS["round_s"][1], meta["blind"]
    dst.parent.mkdir(parents=True, exist_ok=True)
    # for pictures: the frame nearest to each time asked for. The camera still runs through every frame before it
    wanted = {min(range(len(frames)), key=lambda n: abs(frames[n][0] - s)): s for s in stills}
    writer = None if stills else imageio.get_writer(dst, fps=FPS, codec="libx264", quality=7, macro_block_size=8)
    frame = None
    for n, (now, speed) in enumerate(frames):
        i = min(int(np.searchsorted(t, now)), len(t) - 1)
        cam = follow.update(rec["base"][i], speed / FPS) if view == "track" else fixed
        if stills and n not in wanted:
            continue
        data.qpos[:] = rec["qpos"][i]
        mujoco.mj_forward(model, data)
        main_r.update_scene(data, camera=cam, scene_option=opt)
        frame = Image.fromarray(main_r.render())
        pip_r.update_scene(data, camera="robot_head", scene_option=opt)
        pip = Image.fromarray(pip_r.render())
        frame.paste(pip, (W_ - PIP[0] - 16, H_ - PIP[1] - 16))
        table_r.update_scene(data, camera="player", scene_option=opt)
        gx, gy = W_ - TABLE_VIEW[0] - 16, 156
        frame.paste(Image.fromarray(table_r.render()), (gx, gy))
        # the last four events, and all steps of the hand once it has been played
        last = events[:int(rec["events_n"][i])]
        last = last[-9:] if int(rec["mult"][i]) else last[-4:]
        top = H_ - 34 - 24 * max(4, len(last))
        # the panels are half dark, so that the room stays visible behind them
        shade = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(shade)
        sd.rectangle((0, 0, W_, 140), fill=(0, 0, 0, 170))
        sd.rectangle((0, top, 620, H_), fill=(0, 0, 0, 150))
        frame = Image.alpha_composite(frame.convert("RGBA"), shade).convert("RGB")
        draw = ImageDraw.Draw(frame)
        draw.rectangle((W_ - PIP[0] - 18, H_ - PIP[1] - 18, W_ - 14, H_ - 14), outline=(255, 255, 255), width=2)
        draw.text((W_ - PIP[0] - 8, H_ - PIP[1] - 12), "robot head camera", font=small, fill=(255, 255, 255))
        draw.rectangle((gx - 2, gy - 2, gx + TABLE_VIEW[0] + 1, gy + TABLE_VIEW[1] + 1), outline=(255, 255, 255), width=2)
        draw.text((gx + 8, gy + 4), "the card table, from above", font=small, fill=(255, 255, 255))
        jokers = [str(j) for j in rec["jokers"][i]]
        row = "   ".join(says(j).split(" if ")[0] if j else "[  ]" for j in jokers)
        played = "   ".join(str(c) or "[  ]" for c in rec["played"][i])
        chips, mult = int(rec["chips"][i]), int(rec["mult"][i])
        lines = [
            (f"Balatro, Joker order  |  plan: {meta['plan']}{' (rule off: ' + ', '.join(meta['rules_off']) + ')' if meta['rules_off'] else ''}"
             f"  |  seed {meta['seed']}  |  speed x{speed:.3g}", big, (255, 255, 255)),
            (f"score {int(rec['score'][i]):,} / {goal:,} chips" + (f"  =  {chips} x {mult}" if mult else "") + f"   clock {float(rec['clock'][i]):5.1f} / {round_s:.0f} s", big, (255, 235, 120)),
            (f"Jokers, left to right:   {row}", small, (170, 255, 170)),
            (f"played:   {played}      robot ({R.SHORT}): {rec['action'][i]}", small, (255, 255, 255)),
        ]
        y = 8
        for text, f, colour in lines:
            draw.text((16, y), text, font=f, fill=colour)
            y += 34 if f is big else 28
        draw.text((16, top + 4), "recent events", font=small, fill=(200, 200, 200))
        for k, e in enumerate(last):
            draw.text((16, top + 30 + 24 * k), said(e)[:58], font=small, fill=(255, 255, 255))
        if n == len(frames) - 1:
            outcome = "BLIND BEATEN" if meta["completed"] else ("TIME IS UP" if meta["timed_out"] else "LOST: " + events[-1]["event"].replace("_", " "))
            draw.text((60, 170), outcome, font=font(48), fill=(255, 80, 60) if not meta["completed"] else (120, 255, 120))
        if stills:
            out = dst.with_name(f"{dst.stem}-t{wanted[n]:g}{dst.suffix or '.png'}")
            frame.save(out)
            print(out)
            continue
        writer.append_data(np.asarray(frame))
    if stills:
        return
    for _ in range(FPS * 2):              # hold the last frame for two seconds
        writer.append_data(np.asarray(frame))
    writer.close()
    print(f"{dst}: {len(frames)} frames, {len(frames) / FPS + 2:.0f} s, fast speed x{fast:.3g}, view {view if view == 'track' else fixed}")


if __name__ == "__main__":
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("recording")
    ask.add_argument("video")
    ask.add_argument("--view", choices=["track", "fixed"], default="track", help="track: follows the work (default). fixed: the camera player")
    ask.add_argument("--still", nargs="*", type=float, default=[], help="write pictures at these times of the trial instead of a video")
    a = ask.parse_args()
    main(a.recording, a.video, a.view, a.still)
