"""Renders a video from a recording of tools/record.py: the view of a player who stands behind and beside the robot
and watches what its hand works on, with the robot's own head camera as a small picture in the corner, a close view
of the inspection pad from above while a passport lies there, and the date, the bulletin, the shift clock, credits,
citations, the passport in the booth, the action, the plan, the seed, and the speed factor on the screen.

    MUJOCO_GL=egl python tools/render.py recordings/win-0.npz videos/win-0.mp4
    MUJOCO_GL=egl python tools/render.py recordings/win-0.npz videos/win-0.mp4 --view fixed    the fixed camera "player"
    MUJOCO_GL=egl python tools/render.py recordings/lose-0.npz frames/lose-0.png --still 45 70 97   pictures, no video

Long drives and waits run faster. The video goes back to 1x around every event that matters, and the fast speed
grows until the video is at most 5 minutes long. The stamp marks on a passport show from the recording.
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

W_, H_ = 1280, 720
PIP = (384, 216)
FPS = 30
FAST, SLOW = 6.0, 1.0
LONGEST_S = 290.0          # of video, below 5 minutes with the two seconds of the last frame
BEFORE, AFTER = 1.5, 1.5   # s of the trial at 1x before and after a key event
KEY = {"stamped", "handed_back", "processed_correctly", "citation", "dropped", "stamped_both", "unstamped_accepted",
       "shift_complete", "shift_failed", "booth_closed", "own_time_limit"}
# the view that follows the work: it looks at the point REACH in front of the base, at WORK_Z, from DISTANCE away,
# from behind the robot and SIDE degrees to one side. MuJoCo's azimuth is the direction the camera looks in,
# so azimuth = yaw puts the camera behind the robot
WORK_Z = 0.95
DISTANCE, ELEVATION, SIDE = 1.9, -30.0, 35.0
SMOOTH_S = 0.8              # s of the trial: time constant of the low pass on where the camera looks and from where
PAD_VIEW = (320, 180)       # the close view of the pad, shown while a passport lies on it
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


def pad_camera():
    cam = mujoco.MjvCamera()
    cam.type = mujoco.mjtCamera.mjCAMERA_FREE
    cam.lookat[:] = (L.PAD[0], L.PAD[1], L.COUNTER_Z)
    cam.distance, cam.elevation, cam.azimuth = 0.42, -70.0, 180.0
    return cam


def said(e):
    """One event as a short line."""
    facts = [f"{v}" for k, v in e.items() if k in ("entrant", "thing", "stamp", "why", "rule_off")]
    return f"{e['t']:6.1f} s  {e['event']}" + (f"  {', '.join(facts)}" if facts else "")


def main(src, dst, view="track", stills=()):
    src, dst = Path(src), Path(dst)
    rec = np.load(src)
    meta = json.loads(src.with_suffix(".json").read_text(encoding="utf-8"))
    lay = L.plan(meta["seed"])
    model = W.model(lay, look=True)
    data = mujoco.MjData(model)
    main_r, pip_r = mujoco.Renderer(model, H_, W_), mujoco.Renderer(model, PIP[1], PIP[0])
    pad_r = mujoco.Renderer(model, PAD_VIEW[1], PAD_VIEW[0])
    pad_cam = pad_camera()
    opt = mujoco.MjvOption()
    opt.geomgroup[:] = [1, 1, 1, 0, 0, 0]
    fixed = "player" if mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, "player") >= 0 else "overview"
    follow = Follow()
    gid = lambda n: mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, n)
    marks = [(gid(f"mark{e['n']}_approve"), gid(f"mark{e['n']}_deny")) for e in lay["entrants"]]
    t = rec["t"]
    events = meta["events"]
    key_times = [e["t"] for e in events if e["event"] in KEY]
    fast = FAST
    frames = timeline(float(t[0]), float(t[-1]), key_times, fast)
    while len(frames) / FPS > LONGEST_S:      # a long trial runs faster, so that no video is longer than 5 minutes
        fast *= 1.25
        frames = timeline(float(t[0]), float(t[-1]), key_times, fast)
    big, small = font(26), font(20)
    from env.rules import NUMBERS
    shift_s = NUMBERS["shift_s"][1]
    objects = meta["objects"]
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
        for (ga, gd), m in zip(marks, rec["marks"][i]):
            model.geom_rgba[ga, 3] = 1.0 if int(m) & 1 else 0.0
            model.geom_rgba[gd, 3] = 1.0 if int(m) & 2 else 0.0
        main_r.update_scene(data, camera=cam, scene_option=opt)
        frame = Image.fromarray(main_r.render())
        pip_r.update_scene(data, camera="robot_head", scene_option=opt)
        frame.paste(Image.fromarray(pip_r.render()), (W_ - PIP[0] - 16, H_ - PIP[1] - 16))
        on_pad = [o for o, p in zip(objects, rec["obj_pos"][i]) if o.startswith("passport")
                  and abs(p[0] - L.PAD[0]) < L.PAD[2] + 0.03 and abs(p[1] - L.PAD[1]) < L.PAD[3] + 0.03 and p[2] < L.COUNTER_Z + 0.2]
        gx, gy = W_ - PAD_VIEW[0] - 16, 156
        if on_pad:
            pad_r.update_scene(data, camera=pad_cam, scene_option=opt)
            frame.paste(Image.fromarray(pad_r.render()), (gx, gy))
        shade = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(shade)
        sd.rectangle((0, 0, W_, 140), fill=(0, 0, 0, 170))
        sd.rectangle((0, H_ - 130, 700, H_), fill=(0, 0, 0, 150))
        frame = Image.alpha_composite(frame.convert("RGBA"), shade).convert("RGB")
        draw = ImageDraw.Draw(frame)
        draw.rectangle((W_ - PIP[0] - 18, H_ - PIP[1] - 18, W_ - 14, H_ - 14), outline=(255, 255, 255), width=2)
        draw.text((W_ - PIP[0] - 8, H_ - PIP[1] - 12), "robot head camera", font=small, fill=(255, 255, 255))
        if on_pad:
            draw.rectangle((gx - 2, gy - 2, gx + PAD_VIEW[0] + 1, gy + PAD_VIEW[1] + 1), outline=(255, 255, 255), width=2)
            draw.text((gx + 8, gy + 4), "inspection pad", font=small, fill=(255, 255, 255))
        cur = int(rec["current"][i])
        if cur >= 0:
            e = lay["entrants"][cur]
            booth = f"in booth: #{cur + 1} {e['name']}, {e['country']}, expires {e['expires']}"
        else:
            booth = "in booth: nobody"
        off = meta["rules_off"]
        lines = [
            (f"Papers, Please: inspection booth  |  plan: {meta['plan']}{' (rule off: ' + ', '.join(off) + ')' if off else ''}"
             f"  |  seed {meta['seed']}  |  speed x{speed:.3g}", big, (255, 255, 255)),
            (f"date {lay['date']}   banned: {lay['banned']}  clock {float(rec['clock'][i]):5.1f} / {shift_s:.0f} s   "
             f"credits {int(rec['credits'][i])}   citations {int(rec['citations'][i])}", big, (255, 235, 120)),
            (f"{booth}   |   processed correctly {int(rec['score'][i])}/6", small, (170, 255, 170)),
            (f"robot: {R.NAME}  |  {rec['action'][i]}   sim time {float(t[i]):6.1f} s", small, (255, 255, 255)),
        ]
        y = 8
        for text, f, colour in lines:
            draw.text((16, y), text, font=f, fill=colour)
            y += 34 if f is big else 28
        last = events[:int(rec["events_n"][i])][-4:]
        draw.text((16, H_ - 124), "recent events", font=small, fill=(200, 200, 200))
        for k, e in enumerate(last):
            draw.text((16, H_ - 98 + 24 * k), said(e)[:60], font=small, fill=(255, 255, 255))
        if n == len(frames) - 1:
            outcome = "SHIFT COMPLETE" if meta["completed"] else ("BOOTH CLOSED" if meta["timed_out"] else "LOST: " + events[-1]["event"])
            draw.text((W_ // 2 - 220, H_ // 2 - 30), outcome, font=font(48), fill=(255, 80, 60) if not meta["completed"] else (120, 255, 120))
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
