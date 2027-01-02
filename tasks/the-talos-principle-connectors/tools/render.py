"""Renders a video from a recording of tools/record.py: the view of a player who stands behind and beside the robot and
watches what its hand works on, the robot's own head camera as a small picture in the corner, a view of the whole
courtyard from above in the other corner, the beams drawn as red lines between the lenses they link, and the round
clock, the score, what is lit, the gate, the action, the plan, the seed, and the speed factor on the screen.

    MUJOCO_GL=egl python tools/render.py recordings/win-0.npz videos/win-0.mp4
    MUJOCO_GL=egl python tools/render.py recordings/lose-0.npz frames/lose-0.png --still 45 70 97   pictures, no video

Long drives and waits run faster. The video goes back to 1x around every event that matters, and the fast speed
grows until the video is at most 5 minutes long. Needs MuJoCo, numpy, imageio with ffmpeg, and Pillow.
Nothing that is drawn here changes a trial.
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
TOP = (352, 198)
FPS = 30
FAST, SLOW = 6.0, 1.0
LONGEST_S = 290.0          # of video, below 5 minutes with the two seconds of the last frame
BEFORE, AFTER = 1.5, 1.5   # s of the trial at 1x before and after a key event
KEY = {"picked_up", "set_down", "dropped", "pressed", "linked", "link_failed", "connector_lit", "receiver_lit", "gate_opened",
       "barrier_drops", "carried_through_barrier", "sigil_taken", "puzzle_solved", "own_time_limit", "unlinked"}
WORK_Z = 0.7
DISTANCE, ELEVATION, SIDE = 3.2, -32.0, 35.0
SMOOTH_S = 0.8
BEAM_W = 0.012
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
        out.append((t1, out[-1][1]))
    return out


class Follow:
    """A free camera that follows the work of the robot, smoothed over time so that it does not jerk."""

    def __init__(self):
        self.cam = mujoco.MjvCamera()
        self.cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        self.cam.distance, self.cam.elevation = DISTANCE, ELEVATION
        self.lookat, self.azimuth, self.side = None, None, 1.0

    def _margin(self, lookat, azimuth):
        a, e = math.radians(azimuth), math.radians(ELEVATION)
        x = lookat[0] - DISTANCE * math.cos(e) * math.cos(a)
        y = lookat[1] - DISTANCE * math.cos(e) * math.sin(a)
        x0, x1, y0, y1 = L.ROOM
        return min(x - x0, x1 - x, y - y0, y1 - y)

    def update(self, base, dt):
        x, y, yaw = base
        work = np.array([x + L.REACH * math.cos(yaw), y + L.REACH * math.sin(yaw), WORK_Z])
        behind = math.degrees(yaw)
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


def add_beams(scene, pts, beams, lit_any):
    """Red capsules from lens to lens for every link of this frame."""
    for s, t in beams:
        if s < 0 or scene.ngeom >= scene.maxgeom:
            continue
        g = scene.geoms[scene.ngeom]
        mujoco.mjv_initGeom(g, mujoco.mjtGeom.mjGEOM_CAPSULE, np.zeros(3), np.zeros(3), np.zeros(9),
                            np.array([1.0, 0.15, 0.1, 0.9], dtype=np.float32))
        mujoco.mjv_connector(g, mujoco.mjtGeom.mjGEOM_CAPSULE, BEAM_W, np.asarray(pts[s], float), np.asarray(pts[t], float))
        g.emission = 1.0
        scene.ngeom += 1


def said(e):
    facts = [f"{v}" for k, v in e.items() if k in ("connector", "receiver", "source", "target", "why", "rule_off")]
    return f"{e['t']:6.1f} s  {e['event']}" + (f"  {', '.join(facts)}" if facts else "")


def main(src, dst, stills=()):
    src, dst = Path(src), Path(dst)
    rec = np.load(src)
    meta = json.loads(src.with_suffix(".json").read_text(encoding="utf-8"))
    model = W.model(L.plan(meta["seed"]), look=True)
    data = mujoco.MjData(model)
    main_r, pip_r, top_r = (mujoco.Renderer(model, H_, W_), mujoco.Renderer(model, PIP[1], PIP[0]),
                            mujoco.Renderer(model, TOP[1], TOP[0]))
    opt = mujoco.MjvOption()
    opt.geomgroup[:] = [1, 1, 1, 0, 0, 0]
    gate = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "gate")
    gate_rgba = model.geom_rgba[gate].copy()
    follow = Follow()
    t = rec["t"]
    events = meta["events"]
    lenses = meta["lenses"]
    key_times = [e["t"] for e in events if e["event"] in KEY]
    fast = FAST
    frames = timeline(float(t[0]), float(t[-1]), key_times, fast)
    while len(frames) / FPS > LONGEST_S:
        fast *= 1.25
        frames = timeline(float(t[0]), float(t[-1]), key_times, fast)
    big, small = font(26), font(20)
    try:
        from env.rules import NUMBERS
        round_s = NUMBERS["round_s"][1]
    except (ImportError, KeyError):
        round_s = 300.0
    dst.parent.mkdir(parents=True, exist_ok=True)
    wanted = {min(range(len(frames)), key=lambda n: abs(frames[n][0] - s)): s for s in stills}
    writer = None if stills else imageio.get_writer(dst, fps=FPS, codec="libx264", quality=7, macro_block_size=8)
    frame = None
    for n, (now, speed) in enumerate(frames):
        i = min(int(np.searchsorted(t, now)), len(t) - 1)
        cam = follow.update(rec["base"][i], speed / FPS)
        if stills and n not in wanted:
            continue
        data.qpos[:] = rec["qpos"][i]
        mujoco.mj_forward(model, data)
        model.geom_rgba[gate] = (0, 0, 0, 0) if rec["gate_open"][i] else gate_rgba
        pts, beams = rec["lens_pos"][i], rec["beams"][i]
        main_r.update_scene(data, camera=cam, scene_option=opt)
        add_beams(main_r.scene, pts, beams, True)
        frame = Image.fromarray(main_r.render())
        pip_r.update_scene(data, camera="robot_head", scene_option=opt)
        add_beams(pip_r.scene, pts, beams, True)
        frame.paste(Image.fromarray(pip_r.render()), (W_ - PIP[0] - 16, H_ - PIP[1] - 16))
        top_r.update_scene(data, camera="overview", scene_option=opt)
        add_beams(top_r.scene, pts, beams, True)
        tx, ty = W_ - TOP[0] - 16, 150
        frame.paste(Image.fromarray(top_r.render()), (tx, ty))
        shade = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(shade)
        sd.rectangle((0, 0, W_, 140), fill=(0, 0, 0, 170))
        sd.rectangle((0, H_ - 130, 700, H_), fill=(0, 0, 0, 150))
        frame = Image.alpha_composite(frame.convert("RGBA"), shade).convert("RGB")
        draw = ImageDraw.Draw(frame)
        draw.rectangle((W_ - PIP[0] - 18, H_ - PIP[1] - 18, W_ - 14, H_ - 14), outline=(255, 255, 255), width=2)
        draw.text((W_ - PIP[0] - 8, H_ - PIP[1] - 12), "robot head camera", font=small, fill=(255, 255, 255))
        draw.rectangle((tx - 2, ty - 2, tx + TOP[0] + 1, ty + TOP[1] + 1), outline=(255, 255, 255), width=2)
        draw.text((tx + 6, ty + 4), "courtyard from above", font=small, fill=(255, 255, 255))
        lit = [n for n, on in zip(lenses, rec["lit"][i]) if on and n != "emitter"]
        lines = [
            (f"The Talos Principle, connectors  |  plan: {meta['plan']}"
             f"{' (rule off: ' + ', '.join(meta['rules_off']) + ')' if meta['rules_off'] else ''}"
             f"  |  seed {meta['seed']}  |  speed x{speed:.3g}", big, (255, 255, 255)),
            (f"clock {float(rec['clock'][i]):5.1f} / {round_s:.0f} s   score {int(rec['score'][i])} / 6   "
             f"gate {'OPEN' if rec['gate_open'][i] else 'shut'}", big, (255, 235, 120)),
            (f"lit: {', '.join(lit) if lit else 'nothing yet'}", small, (255, 150, 140)),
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
            outcome = "PUZZLE SOLVED" if meta["completed"] else ("OWN TIME LIMIT" if meta["timed_out"] else "ENDED: " + events[-1]["event"])
            draw.text((W_ // 2 - 220, H_ // 2 - 30), outcome, font=font(48), fill=(255, 80, 60) if not meta["completed"] else (120, 255, 120))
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
    print(f"{dst}: {len(frames)} frames, {len(frames) / FPS + 2:.0f} s, fast speed x{fast:.3g}")


if __name__ == "__main__":
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("recording")
    ask.add_argument("video")
    ask.add_argument("--still", nargs="*", type=float, default=[], help="write pictures at these times of the trial instead of a video")
    a = ask.parse_args()
    main(a.recording, a.video, a.still)
