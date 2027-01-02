"""Films one trial from its recording: python -m pilot.demo win 42. Needs imageio and imageio-ffmpeg.

Nothing is played again. The pictures are drawn from the states that the trial left in recordings/, 20 for each second, and
the places between two states are filled in. Nothing is changed, repeated, or left out. Only the speed and the camera follow
what happens. SHEET=<file> draws a few pictures instead of the film.
"""

import json
import math
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from env.record import FOLDER
from env.rules import Game

FPS, WIDE, HIGH, RATE = 30, 1920, 1080, 20
TITLE_S, END_S = 5.0, 6.0  # s of film on a stopped clock: the first card, the last card
OUT = Path(os.environ.get("OUT", FOLDER.parent / "downloads"))
ROBOT = {"": "TidyBot base, Kinova Gen3 arm", "panda": "TidyBot base, Franka Panda arm", "ur5e": "TidyBot base, UR5e arm"}[FOLDER.parent.name.removeprefix("moles-world-kitchen").strip("-")]
INK, LINE_, CREAM, GOLD, GREEN, RED, BLUE, GRAY = (22, 27, 31), (126, 160, 158), (240, 240, 232), (246, 206, 110), (140, 214, 150), (255, 132, 110), (126, 176, 255), (150, 156, 160)
PLANS = {"win": ("WINNING PLAN", "Save the pot that goes cold first."), "lose": ("LOSING PLAN", "Always do what is nearest.")}
COLORS = {"raw": BLUE, "warm": GREEN, "cold": RED, "spoiled": RED}
font = {n: ImageFont.load_default(n) for n in (20, 24, 28, 34, 46, 52, 84)}


def room(side):
    """The view along the aisle, as `room` in env/world.py: a point to look at, a distance, and two angles."""
    at, to = (2.88 * side, -.66, 2.52), (-.10 * side, -.50, .55)
    v = [b - a for a, b in zip(at, to)]
    far = math.hypot(*v)
    return (*to, far, math.degrees(math.atan2(v[1], v[0])) % 360, math.degrees(math.asin(v[2] / far)))


class Trial:
    """A recording, and the rules played again from its events, so that the film can show the clock of every pot."""

    def __init__(self, name):
        file = np.load(FOLDER / f"{name}.npz")
        self.rows = {key: file[key] for key in file.files if key != "about"}
        self.about = json.loads(str(file["about"]))
        self.events, self.t, self.q = self.about["events"], self.rows["t"], self.rows["qpos"]
        self.seconds = float(self.t[-1])

    def game(self, t):
        g = Game(self.about["layout"]["dishes"], self.about["rules_off"])
        for e in self.events:
            if e["t"] > t + 1e-6:
                break
            if e["event"] == "opened":
                g.over = True
            elif "pot" in e:
                g.seconds = e["t"]
                g.happen("served" if "served" in e["event"] else e["event"], e["pot"])
        g.seconds = t
        return g

    def state(self, t):
        """The joints at a time between two rows."""
        k = min(max(int(np.searchsorted(self.t, t, "right")) - 1, 0), len(self.t) - 2)
        share = min(max((t - self.t[k]) / max(self.t[k + 1] - self.t[k], 1e-6), 0), 1)
        return self.q[k] * (1 - share) + self.q[k + 1] * share, self.rows["job"][k], self.rows["lamps"][k]


def direct(trial):
    """The time, the speed, and the camera for each picture of the film."""
    events = trial.events
    first = {}
    for e in events:
        first.setdefault(e["event"], e["t"])
    slow = []  # (from, to, speed, camera)
    if "started" in first:
        slow += [(first["started"] - 12.5, first["started"] - 2.2, 4, "near"), (first["started"] - 2.2, first["started"] + 1.2, 1, "near")]
    if "fridge_opened" in first:
        slow.append((first["fridge_opened"] - 5, first["fridge_opened"] + 1.5, 2, "fridge"))
    if "taken" in first:
        slow.append((first["taken"] - 2.5, first["taken"] + 1.5, 2, "near"))
    if "served" in first:
        slow.append((first["served"] - 3.5, first["served"] + .8, 2, "window"))
    decisive = next((e for e in events if e["event"] == "taken" and e["state"] == "cold"), None) or max((e for e in events if e["event"] == "taken"), key=lambda e: e["t"])
    slow += [(decisive["t"] - 2.5, decisive["t"] + 2, 1, "near"), (events[-1]["t"] - 2.5, events[-1]["t"] + .1, 1, "last")]
    rows, t = [(0.0, 0, "room")] * int(TITLE_S * FPS), 0.0
    while t < trial.seconds:
        speed, shot = next(((v, c) for a, b, v, c in slow if a <= t <= b), (8, "room"))
        if speed == 8 and any(0 < a - t < 2 for a, *_ in slow):
            speed = 4
        rows.append((t, speed, shot))
        t += speed / FPS
    rows += [(trial.seconds, 0, "last")] * int(1.5 * FPS) + [(trial.seconds, 0, "room")] * int(END_S * FPS)
    start = trial.about["layout"]["start"]

    side, cold = trial.about["layout"]["side"], trial.about["layout"]["cold"]

    def camera(t, shot):
        """All from the end of the aisle with the doorway, so that no arch stands before the robot."""
        x = np.interp(t, trial.t, trial.rows["ctrl"][:, trial.about["actuators"].index("x")]) + start[0]
        return {"room": room(side), "near": (x, -.05, .90, 1.45, 90 + side * 50, -27.0), "window": (x, -1.10, .84, 1.30, 90 + side * 48, -33.0),
                "last": (x, -1.0, .90, 1.5, 90 + side * 135, -30.0),  # from the aisle, with all pots in a row
                "fridge": (cold, -.20, 1.05, 1.70, 90 + side * 62, -16.0)}[shot]

    cams = np.array([camera(t, shot) for t, _, shot in rows])
    half = 14  # pictures before and after a change of camera, for a soft move
    window = np.hanning(2 * half + 3)[1:-1]
    padded = np.vstack([cams[:1].repeat(half, 0), cams, cams[-1:].repeat(half, 0)])
    cams = np.stack([np.convolve(padded[:, c], window / window.sum(), "valid") for c in range(6)], 1)
    return [(t, v, c) for (t, v, _), c in zip(rows, cams)]


def caption(trial, t, job, g):
    """What the robot does, in words, and its color."""
    last = next((e for e in reversed(trial.events) if e["t"] <= t + 1e-6 and ("pot" in e or e["event"] == "fridge_opened")), None)
    if last and job != "open":
        a, b = np.searchsorted(trial.t, (last["t"], t), "right")
        if (trial.rows["job"][max(a - 1, 0):b] == job).all():
            job = "drive"  # the event ended this job, and the next one has not begun
    if last and last["event"] == "fridge_opened" and t - last["t"] < 1.4:
        return "The fridge is open", GREEN
    if last and "pot" in last and t - last["t"] < 1.4:
        dish = last.get("dish", "")
        text, color = {"started": (f"Button pressed: the {dish} cooks", BLUE), "taken": (f"The {dish} leaves the stove {last.get('state')}", COLORS.get(last.get("state"), CREAM)),
                       "served": (f"{dish.capitalize()} served {last.get('state')}: +{g.gives(last['pot'], last.get('state'))} portions", COLORS.get(last.get("state"), CREAM))}.get(last["event"], ("", CREAM))
        if text:
            return text, color
    after = next((e for e in trial.events if e["t"] > t and "pot" in e), None)
    if after is None:
        return "All pots are in the window", CREAM
    dish = after["dish"]
    if after["event"] == "started":
        return {"open": "Opening the fridge for the next pot", "take": f"Taking the next pot: {dish}", "put": f"Setting the {dish} on its stove", "press": "Pressing the start button"}.get(job, f"Going on with the next pot: {dish}"), CREAM
    if after["event"] == "taken":
        if g.state(after["pot"]) == "raw":
            return f"Waiting for the {dish} to cook", CREAM
        left = g.cold_at(after["pot"]) - t
        others = [i for i in range(len(g.dishes)) if i != after["pot"] and g.start[i] is not None and not g.taken[i] and g.state(i) == "warm" and g.cold_at(i) < g.cold_at(after["pot"])]
        if trial.about["plan"] == "lose" and others:
            return f"Nearest first: the {dish}, while the {g.dishes[min(others, key=g.cold_at)]} goes cold sooner", GOLD
        return (f"Fetching the {dish}: cold in {math.ceil(left)} s" if left > 0 else f"Fetching the {dish}: it is cold already"), CREAM if left > 0 else RED
    return f"Carrying the {dish} to the serving window", CREAM


class Film:
    def __init__(self, trial):
        import mujoco

        from env import look
        from env.world import World
        self.mujoco, self.trial, seed = mujoco, trial, trial.about["seed"]
        self.w = World(seed, look=look)
        self.w.m.vis.global_.fovy = 62
        self.stage, self.cam = look.Stage(self.w), mujoco.MjvCamera()

    def pose(self, t):
        q, job, lamps = self.trial.state(t)
        w = self.w
        w.d.qpos[:] = q
        g = self.trial.game(t)
        g.seconds = t
        on = {w.stove_of[i]: i for i in range(len(g.dishes)) if g.start[i] is not None and not g.taken[i]}
        w.show([on.get(s) for s in range(len(w.button))], g)
        self.mujoco.mj_forward(w.m, w.d)
        return job

    def picture(self, t, speed, cam, card=None):
        job = self.pose(t)
        self.cam.lookat[:], self.cam.distance, self.cam.azimuth, self.cam.elevation = cam[:3], cam[3], cam[4], cam[5]
        img = Image.fromarray(self.stage.picture(self.cam, WIDE, HIGH)).convert("RGBA")
        x0, y0 = WIDE - 480 - 28, HIGH - 320 - 28
        img.paste(Image.fromarray(self.stage.picture("wrist", 480, 320)), (x0, y0))
        over = Image.new("RGBA", (WIDE, HIGH))
        draw = ImageDraw.Draw(over)
        draw.rounded_rectangle((x0 - 4, y0 - 4, WIDE - 24, HIGH - 24), 8, None, (*LINE_, 255), 4)
        draw.rounded_rectangle((x0 + 10, y0 + 10, x0 + 30 + draw.textlength("Camera at the wrist", font[20]), y0 + 42), 8, (*INK, 215))
        draw.text((x0 + 20, y0 + 26), "Camera at the wrist", fill=CREAM, font=font[20], anchor="lm")
        g = self.trial.game(t)
        self.panel(draw, g, speed)
        if card:
            self.card(draw, card)
        else:
            text, color = caption(self.trial, t, job, g)
            half = draw.textlength(text, font[34]) / 2 + 30
            middle = (WIDE - 480) / 2 + 20
            draw.rounded_rectangle((middle - half, 980, middle + half, 1044), 16, (*INK, 225), (*(LINE_ if color == CREAM else color), 255), 3)
            draw.text((middle, 1012), text, fill=color, font=font[34], anchor="mm")
        return np.asarray(Image.alpha_composite(img, over).convert("RGB"))

    def panel(self, draw, g, speed):
        """The clock, the portions, and one line for each pot with what is left of its time."""
        about, total = self.trial.about, g.number["opening_seconds"]
        draw.rounded_rectangle((28, 24, 520, 512), 16, (*INK, 226), (*LINE_, 255), 4)
        draw.text((52, 62), "Opens in", fill=CREAM, font=font[28], anchor="lm")
        draw.text((496, 62), f"{max(0, total - g.seconds):.0f} s", fill="white", font=font[46], anchor="rm")
        draw.rounded_rectangle((52, 96, 496, 108), 6, (52, 60, 66, 255))
        draw.rounded_rectangle((52, 96, 52 + 444 * max(.03, min(g.seconds / total, 1)), 108), 6, (*GOLD, 255))
        draw.text((52, 140), "Portions", fill=GOLD, font=font[28], anchor="lm")
        draw.text((496, 140), f"{g.score} / {g.target}", fill=GOLD, font=font[28], anchor="rm")
        for i, dish in enumerate(g.dishes):
            y = 184 + 38 * i
            share, color, text = 0, GRAY, "waiting"
            if g.served[i]:
                share, color, text = 1, COLORS[g.served[i]], f"served {g.served[i]}"
            elif g.taken[i]:
                share, color, text = 1, COLORS[g.taken[i]], f"carried, {g.taken[i]}"
            elif g.start[i] is not None:
                state = g.state(i)
                if state == "raw":
                    share, text = (g.seconds - g.start[i]) / g.cook[i], f"cooks, {math.ceil(g.ready_at(i) - g.seconds)} s"
                elif state == "warm":
                    share, text = (g.cold_at(i) - g.seconds) / (g.number["keep_warm"] * g.cook[i]), f"cold in {math.ceil(g.cold_at(i) - g.seconds)} s"
                else:
                    share, text = 1, "cold on the stove"
                color = GOLD if state == "warm" and g.cold_at(i) - g.seconds < 15 else COLORS[state]
            draw.text((52, y), dish, fill="white" if color != GRAY else GRAY, font=font[24], anchor="lm")
            draw.rounded_rectangle((200, y - 7, 300, y + 7), 7, (52, 60, 66, 255))
            if share > .06:
                draw.rounded_rectangle((200, y - 7, 200 + 100 * min(share, 1), y + 7), 7, (*color, 255))
            draw.text((496, y), text, fill=color, font=font[24], anchor="rm")
        draw.line((52, 410, 496, 410), (*LINE_, 160), 2)
        draw.text((52, 442), f"Plan: {about['plan']}", fill=CREAM, font=font[24], anchor="lm")
        draw.text((200, 442), f"Seed: {about['seed']}", fill=CREAM, font=font[24], anchor="lm")
        draw.text((52, 482), ROBOT, fill=CREAM, font=font[24], anchor="lm")
        draw.text((496, 442), f"Speed {speed:g}x" if speed else "Paused", fill=GOLD, font=font[28], anchor="rm")

    def card(self, draw, lines):
        """Lines of text in the middle: text, size, color."""
        tall = sum(size * 1.5 for _, size, _ in lines)
        y, middle = 560 - tall / 2, WIDE / 2 + 130
        wide = max(draw.textlength(t, font[size]) for t, size, _ in lines) / 2 + 50
        draw.rounded_rectangle((middle - wide, y - 30, middle + wide, y + tall + 30), 26, (*INK, 232), (*LINE_, 255), 5)
        for text, size, color in lines:
            draw.text((middle, y + size * .75), text, fill=color, font=font[size], anchor="mm")
            y += size * 1.5

    def cards(self):
        name, rule = PLANS[self.trial.about["plan"]]
        g, won = self.trial.game(self.trial.seconds), self.trial.about["completed"]
        color = GREEN if name.startswith("WIN") else RED
        opening = [("Six pots before opening", 34, GOLD), (name, 52, color), (rule, 52, "white"), ("Cook six pots on three stoves. Each dish stays warm for five times its cooking time.", 24, CREAM),
                   ("Both plans have the same robot, kitchen, and skills. Only this decision differs.", 24, CREAM)]
        cold = g.served.count("cold")
        closing = [("ALL SERVED WARM", 84, GREEN)] if won else [(f"{cold} DISH{'ES' if cold != 1 else ''} WENT COLD", 84, RED)]
        closing += [(f"{g.score} of {g.target} portions after {self.trial.seconds:.0f} s", 46, GOLD), (f"Benchmark score {100 * g.served.count('warm') / len(g.dishes):.0f}: the share of the six dishes served warm", 28, "white"), (f"{g.served.count('warm')} warm     {cold} cold     {name.lower()}: {rule[0].lower() + rule[1:]}", 28, CREAM)]
        return opening, closing


def draw_share(job):
    """One process draws every so many pictures of the film into a file of its own."""
    import imageio.v2 as imageio
    name, first, last, path = job
    trial = Trial(name)
    film, rows = Film(trial), direct(trial)
    opening, closing = film.cards()
    a, b = int(TITLE_S * FPS), len(rows) - int(END_S * FPS) + int(.5 * FPS)
    out = imageio.get_writer(path, fps=FPS, codec="libx264", quality=None, pixelformat="yuv420p", macro_block_size=8, output_params=["-crf", "12", "-preset", "veryfast"])
    for k in range(first, last):
        t, speed, cam = rows[k]
        out.append_data(film.picture(t, speed, cam, opening if k < a else closing if k >= b else None))
    out.close()
    return path


def joined(paths, target, rate, tall=None):
    """Puts the shares together, in two passes, so that the file has the wanted size."""
    import imageio_ffmpeg
    with tempfile.TemporaryDirectory() as folder:
        names = os.path.join(folder, "names.txt")
        with open(names, "w", encoding="utf-8") as file:
            file.writelines(f"file '{str(p).replace(os.sep, '/')}'\n" for p in paths)
        scale = ["-vf", f"scale=-2:{tall}:flags=lanczos"] if tall else []
        for number, end in ((1, ["-f", "null", os.devnull]), (2, ["-movflags", "+faststart", str(target)])):
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", names, *scale, "-c:v", "libx264", "-preset", "slow", "-pix_fmt", "yuv420p",
                            "-b:v", str(int(rate)), "-pass", str(number), "-passlogfile", os.path.join(folder, "log"), "-an", *end], check=True)


if __name__ == "__main__":
    plan, seed = sys.argv[1], int(sys.argv[2])
    name = f"{plan}-{seed}"
    trial = Trial(name)
    rows = direct(trial)
    if os.environ.get("SHEET"):
        film, sheet = Film(trial), Image.new("RGB", (1920, 1620))
        opening, closing = film.cards()
        at = lambda s: next(k for k, r in enumerate(rows) if k > TITLE_S * FPS and r[0] >= s)
        when = {name: next(e["t"] for e in trial.events if e["event"] == name) for name in ("started", "fridge_opened", "served")}
        picks = [20, at(when["started"] + .3), at(when["fridge_opened"] - 1), at(when["served"] + .2), at(trial.seconds * .6), len(rows) - 5]
        for n, k in enumerate(picks):
            picture = film.picture(*rows[k], opening if k == 20 else closing if n == 5 else None)
            sheet.paste(Image.fromarray(picture).resize((960, 540)), (n % 2 * 960, n // 2 * 540))
        sheet.save(os.environ["SHEET"])
        sys.exit(print(len(rows) / FPS, "s of film"))
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        cuts = np.linspace(0, len(rows), 5).astype(int)
        with ProcessPoolExecutor(4) as pool:
            paths = list(pool.map(draw_share, [(name, int(a), int(b), os.path.join(folder, f"{n}.mp4")) for n, (a, b) in enumerate(zip(cuts, cuts[1:]))]))
        length = len(rows) / FPS
        joined(paths, OUT / f"{plan}.mp4", float(os.environ.get("MB", 9.3)) * 8e6 / length, 1080)
    print(plan, seed, "completed", trial.about["completed"], round(trial.seconds, 2), "s", trial.events[-1]["score"], f"portions, film {length:.1f} s")
