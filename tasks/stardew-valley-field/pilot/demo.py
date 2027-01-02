"""Films one day for the proposal: python -m pilot.demo win 100. Needs imageio, imageio-ffmpeg, and pillow.

The plan plays one real day, and the state of the simulator is kept 100 times per simulated second. The
pictures are then drawn from these states. So the speed and the camera can follow what happens next, and
nothing in the day is changed, repeated, or left out. A third number films only so many seconds, as a test.
"""
import os
import subprocess
import sys
import tempfile

import imageio.v2 as imageio
import imageio_ffmpeg
import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from env import look
from env.real import Stage
from env.world import CONTROL, STEP, DayOver, World
from policies import plans

FPS, WIDE, HIGH = 30, 1920, 1080
TITLE_S, HOLD_S, END_S = 4.5, 1.2, 5.5  # s of video on a stopped clock: the first card, the last moment, the last card
MEGABYTES, TALL = 9.3, 720  # GitHub takes 10 MB, and the repo asks for 720 lines
RATE = round(1 / (STEP * CONTROL))  # states per simulated second
FARM = (0.0, 2.25, 0.5, 9.6, 90.0, -27.0)  # the whole farm: a point to look at, a distance, and two angles
# what the close camera does: direction it looks in, degrees up, distance
CLOSE = {"take": (120, -14, 3.0), "stow": (120, -14, 3.0), "refill": (116, -13, 2.9), "water": (52, -15, 2.9), "pick": (50, -17, 2.8), "carry": (70, -17, 3.6), "ship": (54, -19, 3.1), "title": (171, -10, 3.5)}
RULE = {"win": ("WINNING PLAN", "Refill the watering can only when it is empty."), "lose": ("LOSING PLAN", "Refill the watering can before every plot.")}
CREAM, GOLD, GREEN, RED, BROWN, EDGE = (250, 240, 220), (255, 215, 90), (176, 232, 150), (255, 150, 120), (52, 34, 22), (214, 170, 104)
font = {n: ImageFont.load_default(n) for n in (22, 26, 30, 34, 44, 50, 84)}


class Filmed(World):
    """The same robot and skills. It only notes which job is being done, and whether the robot is on its way to it."""
    job, number, driving = "", 0, False

    def go(self, x, y):
        self.driving = True
        super().go(x, y)
        self.driving = False

    def note(self, job):
        self.job, self.number = job, self.number + 1

    def take_can(self):
        self.note("take")
        super().take_can()

    def stow_can(self):
        self.note("stow")
        super().stow_can()

    def refill(self):
        self.note("refill")
        super().refill()

    def water(self, plot):
        self.note("water")
        super().water(plot)

    def harvest(self, crop):
        self.note("pick")
        return super().harvest(crop)

    def ship(self, slot):
        self.note("ship")
        super().ship(slot)


def play(plan, seed):
    """One day, and everything that the pictures need."""
    states, paints = [], []

    def keep(w):
        g = w.game
        if not paints or paints[-1] != w.wet:  # wet soil is darker
            paints.append(set(w.wet))
        states.append(dict(q=w.d.qpos.copy(), t=g.seconds, can=g.can, wet=6 - len(g.dry), shipped=3 - len(g.ripe), gold=g.score, paint=len(paints) - 1,
                           events=len(g.events), job=w.job, number=w.number, driving=w.driving, pressed=w.d.qpos[w.q["button"]] > .025))

    w = Filmed(seed, on_frame=keep, look=True)
    try:
        getattr(plans, plan)(w)
        plans.nothing(w)
    except DayOver:
        keep(w)  # the last step, with the final numbers
    return w, states, paints


def direct(w, states, plan):
    """Chooses speed and camera for each job. Returns the state, the speed, and the camera for each picture."""
    jobs, kinds, n = {}, {}, len(states)
    base, start = w.q["x"], w.lay["start"]
    for s in states:
        if s["number"] and s["number"] not in jobs:
            kinds[s["job"]] = kinds.get(s["job"], 0) + 1
            jobs[s["number"]] = (s["job"], kinds[s["job"]])
    last = max(jobs)
    speed, shot = np.full(n, 16.0), np.array(["farm"] * n, dtype=object)
    for i, s in enumerate(states):
        job, count = jobs.get(s["number"], ("", 0))
        if s["driving"] or not job:
            if job == "ship" and count == 1:
                speed[i], shot[i] = 8, "carry"
            continue
        speed[i] = 8
        if count == 1:
            speed[i], shot[i] = .5 if s["pressed"] else 4 if job in ("take", "stow") else 1 if job == "pick" else 2, job  # the filling and the pull are short, so they are shown slower
        elif job == "refill" and count == 2 or job == "ship" and s["number"] == last:
            speed[i], shot[i] = 4, job
    if plan == "lose":  # the day runs out
        speed[-10 * RATE:] = np.minimum(speed[-10 * RATE:], 2)
        shot[-10 * RATE:] = "carry"
    near = 2 * RATE  # no jump from fast to slow
    eased = np.array([min(speed[i], 8) if speed[max(0, i - near // 2):i + near].min() <= 4 else speed[i] for i in range(n)])
    picks, at = [], 0.0
    while at < n - 1:
        picks.append(int(at))
        at += eased[int(at)] * RATE / FPS
    picks.append(n - 1)

    def camera(name, state, k):
        if name == "farm":
            return FARM
        turn, up, far = CLOSE[name]
        x, y, yaw = state["q"][base:base + 3]
        ahead = 0.0 if name == "title" else .3
        return (x + start[0] + ahead * np.cos(yaw), y + start[1] + ahead * np.sin(yaw), .22 if name == "title" else .68, far, turn, up)

    wait_a, hold, wait_b = int(TITLE_S * FPS), int(HOLD_S * FPS), int(END_S * FPS)
    rows = [(0, 0, "title")] * wait_a + [(p, eased[p], shot[p]) for p in picks] + [(n - 1, 0, shot[n - 1])] * hold + [(n - 1, 0, "farm")] * wait_b
    cams = np.array([camera(name, states[p], k) for k, (p, _, name) in enumerate(rows)])
    half = 16  # pictures before and after a change of camera, for a soft move
    window = np.hanning(2 * half + 3)[1:-1]
    padded = np.vstack([cams[:1].repeat(half, 0), cams, cams[-1:].repeat(half, 0)])
    cams = np.stack([np.convolve(padded[:, c], window / window.sum(), "valid") for c in range(6)], 1)
    return [(p, v, c) for (p, v, _), c in zip(rows, cams)]


def caption(s, plan):
    job, can = s["job"], s["can"]
    if job == "refill" and s["driving"]:
        return "The can is empty: drive to the pump" if can == 0 else f"The can still has water for {can} plots, but it drives back to the pump"
    if job == "refill" and can == 3:
        return "The can is full: pick it up again"
    if job == "refill" and not s["pressed"]:
        return "Setting the can down under the spout"
    return {("take", False): "Taking the watering can from its holder", ("stow", False): "Putting the empty can back on its holder", ("refill", False): "Pressing the pump button: the can fills up", ("water", True): "Driving to the next dry plot", ("water", False): "Watering the plot with the can",
            ("pick", True): "Driving to a ripe parsnip", ("pick", False): "Gripping the parsnip and lifting it", ("ship", True): "Carrying the parsnip to the shipping bin",
            ("ship", False): "Placing the parsnip in the bin"}.get((job, s["driving"]), "The day begins")


NEWS = {"watered": "Plot watered", "refilled": "Can full: water for 3 plots", "harvested": "Parsnip harvested", "shipped": "Parsnip shipped, +35 g", "field_done": "Field done", "day_over": "The day is over"}


class Film:
    def __init__(self, w, states, paints, plan, seed):
        self.w, self.states, self.paints, self.plan, self.seed = w, states, paints, plan, seed
        self.day = w.game.number["day_seconds"]
        w.wet, w.m.vis.global_.fovy = set(), 37
        self.stage = Stage(w)
        self.cam, self.until, self.news, self.seen = mujoco.MjvCamera(), -1, "", 0


    def picture(self, k, pick, speed, cam, card=None):
        w, s = self.w, self.states[pick]
        w.d.qpos[:] = s["q"]
        w.wet, w.game.seconds, w.game.can = self.paints[s["paint"]], s["t"] + k / 1000, s["can"]  # only for the drops that are drawn
        mujoco.mj_forward(w.m, w.d)
        self.cam.lookat[:], self.cam.distance, self.cam.azimuth, self.cam.elevation = cam[:3], cam[3], cam[4], cam[5]
        img = Image.fromarray(self.stage.picture(self.cam, WIDE, HIGH)).convert("RGBA")
        for row, name in enumerate(("head", "hand")):
            img.paste(Image.fromarray(self.stage.picture(name, 384, 216)), (WIDE - 384 - 28, 604 + 232 * row))
        over = Image.new("RGBA", (WIDE, HIGH))
        draw = ImageDraw.Draw(over)
        x0 = WIDE - 384 - 28
        for row, name in enumerate(("Camera on the mast", "Camera at the gripper")):
            y = 604 + 232 * row
            draw.rounded_rectangle((x0 - 5, y - 5, WIDE - 23, y + 221), 8, None, (*EDGE, 255), 5)
            draw.rounded_rectangle((x0 + 8, y + 178, x0 + 28 + draw.textlength(name, font=font[22]), y + 208), 8, (*BROWN, 210))
            draw.text((x0 + 18, y + 193), name, fill=CREAM, font=font[22], anchor="lm")
        self.panel(draw, s, speed)
        if card is None:
            for e in w.game.events[self.seen:s["events"]]:
                self.news, self.until = NEWS.get(e["event"], e["event"]), k + int(1.1 * FPS)
            self.seen = s["events"]
            good = k < self.until
            text = self.news if good else caption(s, self.plan)
            color = RED if text == NEWS["day_over"] else GREEN
            half = draw.textlength(text, font=font[34]) / 2 + 30
            draw.rounded_rectangle((WIDE / 2 - half, 984, WIDE / 2 + half, 1046), 16, (*BROWN, 220), (*(color if good else EDGE), 255), 3)
            draw.text((WIDE / 2, 1015), text, fill=color if good else CREAM, font=font[34], anchor="mm")
        else:
            self.card(draw, card, 880 if s["t"] < 1 else 690)
        return np.asarray(Image.alpha_composite(img, over).convert("RGB"))

    def panel(self, draw, s, speed):
        draw.rounded_rectangle((28, 24, 500, 366), 16, (*BROWN, 222), (*EDGE, 255), 4)
        share = s["t"] / self.day
        draw.text((52, 64), look.clock(share), fill="white", font=font[44], anchor="lm")
        draw.text((476, 66), f"{s['t']:.0f} of {self.day:.0f} s", fill=CREAM, font=font[26], anchor="rm")
        draw.rounded_rectangle((52, 96, 476, 108), 6, (28, 18, 10, 255))
        if share > .02:
            draw.rounded_rectangle((52, 96, 52 + 424 * min(share, 1), 108), 6, (*((240, 180, 70) if share < .85 else (235, 100, 70)), 255))
        draw.text((52, 140), "Water", fill="white", font=font[26], anchor="lm")
        for k in range(3):
            draw.rounded_rectangle((150 + 54 * k, 126, 196 + 54 * k, 154), 5, (80, 170, 235, 255) if k < s["can"] else (28, 18, 10, 255), (200, 220, 235, 255), 2)
        draw.text((476, 140), f"{s['can']}/3", fill="white", font=font[26], anchor="rm")
        for y, name, value, color in ((180, "Plots watered", f"{s['wet']}/6", "white"), (218, "Parsnips shipped", f"{s['shipped']}/3", "white"), (256, "Gold", f"{s['gold']:.0f} g", GOLD)):
            draw.text((52, y), name, fill=color, font=font[26], anchor="lm")
            draw.text((476, y), value, fill=color, font=font[26], anchor="rm")
        draw.line((52, 282, 476, 282), (*EDGE, 160), 2)
        draw.text((52, 320), f"Plan: {self.plan}", fill=CREAM, font=font[22], anchor="lm")
        draw.text((210, 320), f"Seed: {self.seed}", fill=CREAM, font=font[22], anchor="lm")
        draw.text((476, 320), f"Speed {speed:g}x" if speed else "Paused", fill=GOLD, font=font[30], anchor="rm")

    def card(self, draw, lines, middle):
        """Lines of text in the middle: text, size, color."""
        tall = sum(size * 1.5 for _, size, _ in lines)
        y = middle - tall / 2
        wide = max(draw.textlength(t, font=font[size]) for t, size, _ in lines) / 2 + 60
        draw.rounded_rectangle((WIDE / 2 - wide, y - 34, WIDE / 2 + wide, y + tall + 34), 26, (*BROWN, 226), (*EDGE, 255), 5)
        for text, size, color in lines:
            draw.text((WIDE / 2, y + size * .75), text, fill=color, font=font[size], anchor="mm")
            y += size * 1.5

    def cards(self):
        g, (name, rule) = self.w.game, RULE[self.plan]
        opening = [(name, 50, GREEN if self.plan == "win" else RED), (rule, 50, "white"), (f"The job: water 6 plots, harvest and ship 3 parsnips in a day of {self.day:.0f} s.", 30, CREAM),
                   ("Both plans have the same robot, farm, and skills. Only this decision differs.", 30, CREAM)]
        trips = sum(e["event"] == "refilled" for e in g.events)
        if g.completed:
            closing = [("FIELD DONE", 84, GREEN), (f"in {g.seconds:.0f} s, with {self.day - g.seconds:.0f} s of the day left", 44, "white")]
        else:
            left = [f"{n} {word}{'s' * (n != 1)} not {what}" for n, word, what in ((len(g.dry), "plot", "watered"), (len(g.ripe), "parsnip", "shipped")) if n]
            closing = [("THE DAY IS OVER", 84, RED), (f"after {g.seconds:.0f} s: {', '.join(left)}", 44, "white")]
        closing += [(f"{6 - len(g.dry)}/6 watered     {3 - len(g.ripe)}/3 shipped     {g.score:.0f} g", 44, GOLD), (f"{trips} trips to the pump.  Plan: {rule[0].lower() + rule[1:]}", 30, CREAM)]
        return opening, closing


def film(w, states, paints, plan, seed, path, seconds=None):
    rows, movie = direct(w, states, plan), Film(w, states, paints, plan, seed)
    (opening, closing), a, b = movie.cards(), int(TITLE_S * FPS), len(rows) - int((END_S - .5) * FPS)
    with tempfile.TemporaryDirectory() as folder:  # a large copy first, and then one that fits the limit
        master = os.path.join(folder, "master.mp4")
        out = imageio.get_writer(master, fps=FPS, codec="libx264", quality=None, pixelformat="yuv420p", macro_block_size=8, ffmpeg_params=["-crf", "10", "-preset", "ultrafast"])
        for k, (pick, speed, cam) in enumerate(rows[:int(seconds * FPS) if seconds else None]):
            out.append_data(movie.picture(k, pick, speed, cam, opening if k < a else closing if k >= b else None))
        out.close()
        rate = int(MEGABYTES * 8e6 / (len(rows) / FPS))
        for number, target in ((1, ["-f", "null", os.devnull]), (2, ["-movflags", "+faststart", path])):
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-v", "error", "-i", master, "-vf", f"scale=-2:{TALL}:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-pix_fmt", "yuv420p",
                            "-b:v", str(rate), "-pass", str(number), "-passlogfile", os.path.join(folder, "log"), "-an", *target], check=True)
        if os.environ.get("KEEP_MASTER"):
            os.replace(master, os.environ["KEEP_MASTER"])
    return len(rows) / FPS


if __name__ == "__main__":
    plan, seed = sys.argv[1], int(sys.argv[2])
    seconds = float(sys.argv[3]) if len(sys.argv) > 3 else None
    w, states, paints = play(plan, seed)
    if os.environ.get("SHEET"):  # a few pictures to look at before the whole film
        rows, movie = direct(w, states, plan), Film(w, states, paints, plan, seed)
        firsts = [next(k for k, (p, _, _) in enumerate(rows) if k > TITLE_S * FPS and f(states[p])) + more for f, more in (
            (lambda q: q["job"] == "take", 45), (lambda q: q["pressed"], 8), (lambda q: q["job"] == "water" and not q["driving"], 75), (lambda q: q["job"] == "pick" and not q["driving"], 80),
            (lambda q: q["job"] == "ship" and not q["driving"], 130))]
        sheet = Image.new("RGB", (1920, 1620))
        for n, k in enumerate((20, *firsts)):
            p, v, c = rows[k]
            sheet.paste(Image.fromarray(movie.picture(k, p, v, c, movie.cards()[0] if k < 30 else None)).resize((960, 540)), (n % 2 * 960, n // 2 * 540))
        sheet.save(os.environ["SHEET"]); print(len(rows) / FPS, "s", g_ := w.game.completed, w.game.seconds); sys.exit()
    day_s = w.game.seconds  # the film moves this clock a little, for the drops
    length = film(w, states, paints, plan, seed, "pilot/demo-test.mp4" if seconds else f"pilot/demo-{plan}.mp4", seconds)
    g = w.game
    print(plan, seed, "completed", g.completed, "timed out", g.timed_out, round(day_s, 2), "s", g.score, "g, plots left", sorted(g.dry), "parsnips left", sorted(g.ripe), f"video {length:.1f} s")
