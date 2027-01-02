"""Renders a video from a recording of tools/record.py: the view of a player who stands behind and beside the robot and
watches the bomb, with the robot's own head camera as a small picture in the corner, and the countdown, the strikes,
the disarmed modules, the serial number (once read), the action, the plan, the seed, and the speed factor on the screen.

    MUJOCO_GL=egl python tools/render.py recordings/win-0.npz videos/win-0.mp4
    MUJOCO_GL=egl python tools/render.py recordings/win-0.npz videos/win-0.mp4 --view fixed    the fixed camera "player"
    MUJOCO_GL=egl python tools/render.py recordings/lose-0.npz frames/lose-0.png --still 20 40   pictures, no video

Long drives run faster. The video goes back to 1x around every pulled wire, and the fast speed grows until the video
is at most 5 minutes long. The lights of the modules, the digits of the timer, and the strike lamps are lit from the
recording. Needs MuJoCo, numpy, imageio with ffmpeg, and Pillow. Nothing that is drawn here changes a trial.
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

W_, H_ = 1280, 720
PIP = (384, 216)
FPS = 30
FAST, SLOW = 6.0, 1.0
LONGEST_S = 290.0          # of video, below 5 minutes with the two seconds of the last frame
BEFORE, AFTER = 1.5, 1.5   # s of the trial at 1x before and after a key event
FAST = 4.0
KEY = {"serial_read", "wire_pulled", "module_disarmed", "wrong_wire_cut", "strike", "exploded", "exploded_timer", "bomb_defused", "own_time_limit"}
# the view that follows the work: it looks at the point REACH in front of the base, at WORK_Z, from DISTANCE away,
# from behind the robot and SIDE degrees to one side. MuJoCo's azimuth is the direction the camera looks in,
# so azimuth = yaw puts the camera behind the robot
WORK_Z = 1.0
DISTANCE, ELEVATION, SIDE = 1.6, -42.0, 40.0
SMOOTH_S = 0.8              # s of the trial: time constant of the low pass on where the camera looks and from where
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
        # it watches the bomb, from behind the robot: the direction from the base to the bomb
        work = np.array([L.BOMB[0], L.BOMB[1], WORK_Z])
        behind = math.degrees(math.atan2(L.BOMB[1] - y, L.BOMB[0] - x))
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
    facts = [f"{k} {v}" for k, v in e.items() if k in ("module", "wire", "color", "right_wire", "serial", "why", "rule_off")]
    return f"{e['t']:6.1f} s  {e['event']}" + (f"  {', '.join(facts)}" if facts else "")


def light(model, data_rec, i, names):
    """Sets the colours of the module lights, the timer digits, and the strike lamps from frame i of the recording."""
    from env.world import DIGIT_SEGS

    for k, done in enumerate(data_rec["disarmed"][i]):
        model.geom_rgba[names[f"led{k + 1}"]] = (0.1, 0.95, 0.2, 1) if done else (0.9, 0.08, 0.05, 1)
    left = int(math.ceil(float(data_rec["time_left"][i])))
    text = f"{left // 60}{left % 60:02d}"
    for d, ch in enumerate(text):
        for seg in "abcdefg":
            model.geom_rgba[names[f"seg{d}{seg}"]] = (1.0, 0.1, 0.05, 1) if seg in DIGIT_SEGS[ch] else (0.22, 0.02, 0.02, 1)
    for k in (1, 2):
        model.geom_rgba[names[f"strike{k}"]] = (1.0, 0.1, 0.05, 1) if int(data_rec["strikes"][i]) >= k else (0.2, 0.05, 0.05, 1)


def main(src, dst, view="track", stills=()):
    src, dst = Path(src), Path(dst)
    rec = np.load(src)
    meta = json.loads(src.with_suffix(".json").read_text(encoding="utf-8"))
    model = W.model(L.plan(meta["seed"]), look=True)
    data = mujoco.MjData(model)
    names = {model.geom(g).name: g for g in range(model.ngeom) if model.geom(g).name}
    main_r, pip_r = mujoco.Renderer(model, H_, W_), mujoco.Renderer(model, PIP[1], PIP[0])
    opt = mujoco.MjvOption()
    opt.geomgroup[:] = [1, 1, 1, 0, 0, 0]
    fixed = "player"
    follow = Follow()
    t = rec["t"]
    events = meta["events"]
    key_times = [e["t"] for e in events if e["event"] in KEY]
    fast = FAST
    frames = timeline(float(t[0]), float(t[-1]), key_times, fast)
    while len(frames) / FPS > LONGEST_S:
        fast *= 1.25
        frames = timeline(float(t[0]), float(t[-1]), key_times, fast)
    big, small = font(26), font(20)
    dst.parent.mkdir(parents=True, exist_ok=True)
    wanted = {min(range(len(frames)), key=lambda n: abs(frames[n][0] - s)): s for s in stills}
    writer = None if stills else imageio.get_writer(dst, fps=FPS, codec="libx264", quality=7, macro_block_size=8)
    frame = None
    limit = 3
    for n, (now, speed) in enumerate(frames):
        i = min(int(np.searchsorted(t, now)), len(t) - 1)
        cam = follow.update(rec["base"][i], speed / FPS) if view == "track" else fixed
        if stills and n not in wanted:
            continue
        data.qpos[:] = rec["qpos"][i]
        mujoco.mj_forward(model, data)
        light(model, rec, i, names)
        main_r.update_scene(data, camera=cam, scene_option=opt)
        frame = Image.fromarray(main_r.render())
        pip_r.update_scene(data, camera="robot_head", scene_option=opt)
        pip = Image.fromarray(pip_r.render())
        frame.paste(pip, (W_ - PIP[0] - 16, H_ - PIP[1] - 16))
        shade = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(shade)
        sd.rectangle((0, 0, W_, 140), fill=(0, 0, 0, 170))
        sd.rectangle((0, H_ - 130, 760, H_), fill=(0, 0, 0, 150))
        frame = Image.alpha_composite(frame.convert("RGBA"), shade).convert("RGB")
        draw = ImageDraw.Draw(frame)
        draw.rectangle((W_ - PIP[0] - 18, H_ - PIP[1] - 18, W_ - 14, H_ - 14), outline=(255, 255, 255), width=2)
        draw.text((W_ - PIP[0] - 8, H_ - PIP[1] - 12), "robot head camera", font=small, fill=(255, 255, 255))
        left = float(rec["time_left"][i])
        strikes = int(rec["strikes"][i])
        disarmed = [k + 1 for k, d in enumerate(rec["disarmed"][i]) if d]
        serial = meta["serial"] if bool(rec["serial_seen"][i]) else "not read"
        mods = "  ".join(f"[{'x' if k in disarmed else ' '}] {k}" for k in range(1, 6))
        lines = [
            (f"Keep Talking and Nobody Explodes, Wires  |  plan: {meta['plan']}{' (rule off: ' + ', '.join(meta['rules_off']) + ')' if meta['rules_off'] else ''}"
             f"  |  seed {meta['seed']}  |  speed x{speed:.3g}", big, (255, 255, 255)),
            (f"timer {int(math.ceil(left)) // 60}:{int(math.ceil(left)) % 60:02d}   strikes {strikes}/{limit}   score {int(rec['score'][i])}/5   serial: {serial}", big, (255, 235, 120)),
            (f"modules disarmed:  {mods}", small, (170, 255, 170)),
            (f"robot: {R.NAME}  |  {rec['action'][i]}   sim time {float(t[i]):6.1f} s", small, (255, 255, 255)),
        ]
        y = 8
        for text, f, colour in lines:
            draw.text((16, y), text, font=f, fill=colour)
            y += 34 if f is big else 28
        last = events[:int(rec["events_n"][i])][-4:]
        draw.text((16, H_ - 124), "recent events", font=small, fill=(200, 200, 200))
        for k, e in enumerate(last):
            draw.text((16, H_ - 98 + 24 * k), said(e)[:68], font=small, fill=(255, 255, 255))
        if n == len(frames) - 1:
            outcome = "BOMB DEFUSED" if meta["completed"] else ("TIME RAN OUT: EXPLODED" if meta["timed_out"] else "EXPLODED: " + events[-1]["event"])
            draw.text((W_ // 2 - 240, H_ // 2 - 30), outcome, font=font(48), fill=(255, 80, 60) if not meta["completed"] else (120, 255, 120))
        if stills:
            out = dst.with_name(f"{dst.stem}-t{wanted[n]:g}{dst.suffix or '.png'}")
            frame.save(out)
            print(out)
            continue
        writer.append_data(np.asarray(frame))
    if stills:
        return
    for _ in range(FPS * 2):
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
