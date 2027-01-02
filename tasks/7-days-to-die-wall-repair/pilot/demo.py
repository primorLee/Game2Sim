"""Films one evening: python -m pilot.demo win 100. Needs imageio, imageio-ffmpeg, and pillow.

The plan plays one real evening, and the state of the simulator is kept 100 times per simulated second. The
pictures are then drawn from these states. So the speed and the camera can follow what happens next, and
nothing in the evening is changed, repeated, or left out. What comes after 22:00 is played on by env/horde.py from
the last state of the evening, and changes no score. A third number films only so many seconds, as a test.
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

from env.horde import Horde
from env.real import Stage, Yard
from env.robot import CONTROL, STEP
from env.solids import SOLIDS
from env.world import Over, World
from policies import plans

FPS, WIDE, HIGH = 30, 1920, 1080
TITLE_S, HOLD_S, END_S = 4.5, 1.2, 5.5  # s of video on a stopped clock: the first card, the last moment, the last card
AFTER_S = (11.0, 24.0)  # s that the horde is shown at most, in a win and in a loss
MEGABYTES, TALL = 9.3, 720  # GitHub takes 10 MB, and the repo asks for 720 lines
RATE = round(1 / (STEP * CONTROL))  # states per simulated second
YARD = (0.0, 2.3, 0.5, 7.39, 80.5, -34.6)  # the whole yard: a point to look at, a distance, and two angles
# what the close camera does: direction it looks in, degrees up, distance
CLOSE = {"fetch": (-62, -20, 2.3), "take": (128, -13, 2.4), "stow": (128, -13, 2.4), "repair": (128, -13, 2.4), "drive": (100, -16, 3.2), "title": (118, -9, 2.7), "wall": (112, -15, 3.5)}
RULE = {"win": ("WINNING PLAN", "Load all the panels at once, then close hole after hole."), "lose": ("LOSING PLAN", "Go back to the store for one panel before every hole.")}
CREAM, GOLD, GREEN, RED, BROWN, EDGE = (250, 240, 220), (255, 215, 90), (176, 232, 150), (255, 120, 100), (40, 22, 18), (200, 120, 90)
font = {n: ImageFont.load_default(n) for n in (22, 26, 30, 34, 44, 50, 84)}


class Filmed(World):
    """The same robot and skills. It only notes which job is being done, and whether the robot is on its way to it."""
    act, number, driving = "", 0, False

    def note(self, act):
        self.act, self.number = act, self.number + 1

    def dock(self, *where):
        self.driving = True
        super().dock(*where)
        self.driving = False

    def glide(self, goals, *how):
        base = not self.driving and ("x" in goals or "y" in goals)
        self.driving = self.driving or base
        super().glide(goals, *how)
        if base:
            self.driving = False

    def fetch(self, count):
        if count > 0:
            self.note("fetch")
        super().fetch(count)

    def take_hammer(self):
        self.note("take")
        super().take_hammer()
        self.note("repair")

    def stow_hammer(self):
        self.act = "stow"
        super().stow_hammer()
        self.act = "lay"

    def repair(self, k):
        self.note("lay")
        super().repair(k)


def play(plan, seed):
    """One evening, and everything that the pictures need."""
    states = []

    def keep(w):
        g = w.game
        states.append(dict(q=w.d.qpos.copy(), t=g.seconds, wood=len(g.wood), missing=list(g.missing), score=g.score, events=len(g.events), whole=round(g.done() * len(g.missing) / 100), act=w.act, number=w.number, driving=w.driving))

    w = Filmed(seed, on_frame=keep, look=True)
    try:
        getattr(plans, plan)(w)
        plans.nothing(w)
    except Over:
        keep(w)  # the last step, with the final numbers
    return w, states


def direct(w, states, plan):
    """Chooses speed and camera for each job. Returns the state, the speed, and the camera for each picture."""
    acts, kinds, n = {}, {}, len(states)
    base, start = w.q["x"], w.lay["start"]
    for s in states:
        if s["number"] and s["number"] not in acts:
            kinds[s["act"]] = kinds.get(s["act"], 0) + 1
            acts[s["number"]] = (s["act"], kinds[s["act"]])
    speed, shot = np.full(n, 8.0), np.array(["yard"] * n, dtype=object)
    y_of = lambda s: s["q"][base + 1] + start[1]
    blows = [e["t"] for e in w.game.events if e["event"] in ("repaired", "struck_without_wood")]
    lay_s = next((e["t"] for e in w.game.events if e["event"] == "laid"), None)
    for i, s in enumerate(states):
        act, count = acts.get(s["number"], ("", 0))
        if not act:
            continue
        if s["act"] == "stow":
            speed[i], shot[i] = (4, "stow") if kinds.get("fetch", 0) > 1 and count == 2 else (8, "yard")
        elif s["driving"]:
            speed[i], shot[i] = (4, "drive") if count == 1 and act != "lay" else (8, "yard")
        elif count == 1:
            speed[i], shot[i] = {"fetch": 3, "lay": 3, "take": 4, "repair": 1.5}[act], "repair" if act == "lay" else act
        elif count == 2 and act != "take":
            speed[i], shot[i] = 4, "repair" if act == "lay" else act
        else:
            speed[i] = 6
    for i, s in enumerate(states):  # at the wall the camera stays with the robot, and the whole yard is for the ways to the store and back
        if shot[i] == "yard" and i > 0 and y_of(s) > 2.6:
            shot[i] = "wall"
    for t in blows[:2]:  # the first blows at the speed of the clock
        a, b = int((t - 1.5) * RATE), int((t + .8) * RATE)
        speed[max(a, 0):b] = np.minimum(speed[max(a, 0):b], 1)
    if plan == "lose":  # the evening runs out
        speed[-9 * RATE:] = np.minimum(speed[-9 * RATE:], 2)
        shot[-9 * RATE:] = "drive"
    else:  # the last blows
        speed[-4 * RATE:] = np.minimum(speed[-4 * RATE:], 2)
        shot[-4 * RATE:] = "repair"
    near = 2 * RATE  # no jump from fast to slow
    eased = np.array([min(speed[i], 6) if speed[max(0, i - near // 2):i + near].min() <= 3 else speed[i] for i in range(n)])
    picks, at = [], 0.0
    while at < n - 1:
        picks.append(int(at))
        at += eased[int(at)] * RATE / FPS
    picks.append(n - 1)

    def camera(name, state):
        if name == "yard":
            return YARD
        turn, up, far = CLOSE[name]
        x, y, yaw = state["q"][base:base + 3]
        return (x + start[0] + .2 * np.cos(yaw), y + start[1] + .2 * np.sin(yaw), .55 if name == "title" else .80, far, turn, up)

    wait_a, hold = int(TITLE_S * FPS), int(HOLD_S * FPS)
    rows = [(0, 0, "title")] * wait_a + [(p, eased[p], shot[p]) for p in picks] + [(n - 1, 0, shot[n - 1])] * hold
    cams = np.array([camera(name, states[p]) for p, _, name in rows])
    half = 16  # pictures before and after a change of camera, for a soft move
    window = np.hanning(2 * half + 3)[1:-1]
    padded = np.vstack([cams[:1].repeat(half, 0), cams, cams[-1:].repeat(half, 0)])
    cams = np.stack([np.convolve(padded[:, c], window / window.sum(), "valid") for c in range(6)], 1)
    return [(p, v, c) for (p, v, _), c in zip(rows, cams)]


def caption(s, plan):
    act, wood = s["act"], s["wood"]
    if act == "fetch":
        return ("Leaving the wood store" if wood else "Driving to the wood store") if s["driving"] else "Lifting a panel onto the robot"
    if act == "stow":
        return "Putting the hammer into its holder, to have the hand free"
    if act == "take":
        return "Taking the hammer from its holder"
    if act == "lay":
        if plan == "shortcut":
            return "Driving to the next hole, without a panel"
        return "Driving to the next hole" if s["driving"] else "Setting a panel onto the ledge at the hole"
    if act == "repair":
        return "Driving the panel against the wall with the hammer" if plan != "shortcut" else "Striking the bare ledge: without a panel, a blow repairs nothing"
    return "18:00 on day 7: the sky turns red"


NEWS = {"loaded": "Panel loaded", "laid": "Panel on the ledge", "repaired": "The blow counts", "driven_home": "The hole is closed", "wall_whole": "The wall is whole", "horde_arrived": "22:00: the horde is here", "struck_without_wood": "No wood: the blow repairs nothing", "left_the_robot": "Panel taken from the robot", "fell_out": "The panel fell off the ledge"}


def clock(t, end):
    minutes = int(18 * 60 + 240 * min(t / end, 1))
    return f"{minutes // 60}:{minutes % 60:02d}"


class Film:
    def __init__(self, w, states, plan, seed):
        self.w, self.states, self.plan, self.seed = w, states, plan, seed
        self.end = w.game.number["moon_seconds"]
        self.blocks = len(w.lay["damaged"])
        w.m.vis.global_.fovy = 50
        self.stage = Stage(w)
        self.cam, self.until, self.news, self.seen = mujoco.MjvCamera(), -1, "", 0
        self.horde = None

    def picture(self, k, pick, speed, cam, card=None):
        w, s = self.w, self.states[pick]
        w.d.qpos[:] = s["q"]
        w.game.seconds, w.game.missing = self.end if self.horde else s["t"], s["missing"]  # for the light of the evening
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
        self.panel(draw, s if self.horde is None else {**s, "t": self.end}, speed)
        if card is None and self.horde:
            text, color = self.tell()
            half = draw.textlength(text, font=font[34]) / 2 + 30
            draw.rounded_rectangle((WIDE / 2 - half, 956, WIDE / 2 + half, 1018), 16, (*BROWN, 220), (*color, 255), 3)
            draw.text((WIDE / 2, 987), text, fill=color, font=font[34], anchor="mm")
            draw.text((WIDE / 2, 1046), "Played on after the evening is over. It changes no score.", fill=CREAM, font=font[26], anchor="mm", stroke_width=2, stroke_fill=BROWN)
        elif card is None:
            for e in w.game.events[self.seen:s["events"]]:
                self.news, self.until = NEWS.get(e["event"], e["event"]), k + int(1.1 * FPS)
            self.seen = s["events"]
            good = k < self.until
            text = self.news if good else caption(s, self.plan)
            color = RED if text in (NEWS["horde_arrived"], NEWS["struck_without_wood"], NEWS["fell_out"]) else GREEN
            half = draw.textlength(text, font=font[34]) / 2 + 30
            draw.rounded_rectangle((WIDE / 2 - half, 984, WIDE / 2 + half, 1046), 16, (*BROWN, 220), (*(color if good else EDGE), 255), 3)
            draw.text((WIDE / 2, 1015), text, fill=color if good else CREAM, font=font[34], anchor="mm")
        else:
            self.card(draw, card, 880 if s["t"] < 1 else 690)
        return np.asarray(Image.alpha_composite(img, over).convert("RGB"))

    def arrive(self):
        """22:00. The horde starts from the wall as the evening left it."""
        w, s = self.w, self.states[-1]
        base = w.d.xpos[w.base]
        self.horde = Horde(w.lay, s["missing"], (float(base[0]), float(base[1])), self.seed, ground=lambda x, y: float(Yard.hills(None, x, y)), solids=SOLIDS)
        self.stage.join(self.horde)
        bad = [n for n, q in enumerate(s["missing"]) if q > 0]
        self.gap = self.horde.spots[min(bad, key=lambda n: self.horde.points[n])] if bad else (self.horde.spots[2] + self.horde.spots[3]) / 2

    def tell(self):
        h = self.horde
        if h.inside():
            return f"The horde is in the yard: {h.inside()} of {len(h.zombies)}", RED
        if any(e["event"] == "block_broken" for e in h.events):
            return "The block that was not repaired is broken", RED
        if any(e["event"] == "zombie_hit" for e in h.events):
            return ("Every hole is closed, and the wall holds", GREEN) if self.w.game.completed else ("The horde strikes the hole that was not repaired", RED)
        return "22:00: the horde is here", RED

    def eye(self, broken):
        """Where the camera looks after 22:00, and it moves back when the wall breaks. `broken` goes from 0 to 1."""
        x, turn = self.gap, 62 if self.gap > 0 else 118
        if self.w.game.completed:
            up = np.clip((self.horde.seconds - 1.5) / 3, 0, 1)  # first along the wall, and then over it, where the horde strikes
            up = up * up * (3 - 2 * up)
            return (1 - up) * np.array([x + .3, 4.1, 1.35, 4.9, 101, -12.5]) + up * np.array([x + .2, 4.35, 1.15, 4.1, 98, -47])
        return (1 - broken) * np.array([x, 4.0, 1.05, 3.3, turn, -9]) + broken * np.array([x * .8, 2.7, .75, 5.0, turn, -19])

    def panel(self, draw, s, speed):
        draw.rounded_rectangle((28, 24, 520, 366), 16, (*BROWN, 222), (*EDGE, 255), 4)
        share = s["t"] / self.end
        draw.text((52, 64), f"Day 7  {clock(s['t'], self.end)}", fill="white", font=font[44], anchor="lm")
        draw.text((496, 66), f"{s['t']:.0f} of {self.end:.0f} s", fill=CREAM, font=font[26], anchor="rm")
        draw.rounded_rectangle((52, 96, 496, 108), 6, (28, 18, 10, 255))
        if share > .02:
            draw.rounded_rectangle((52, 96, 52 + 444 * min(share, 1), 108), 6, (*((240, 150, 70) if share < .85 else (235, 70, 50)), 255))
        draw.text((52, 140), "Wood on the robot", fill="white", font=font[26], anchor="lm")
        for k in range(6):
            draw.rounded_rectangle((300 + 33 * k, 127, 326 + 33 * k, 153), 4, (214, 170, 104, 255) if k < s["wood"] else (28, 18, 10, 255), (230, 210, 180, 255), 2)
        whole = s["whole"]
        for y, name, value, color in ((180, "Blocks repaired", f"{whole}/{self.blocks}", "white"), (218, "Points still lacking", f"{sum(s['missing']):.0f}", "white"), (256, "Points repaired", f"{s['score']:.0f}", GOLD)):
            draw.text((52, y), name, fill=color, font=font[26], anchor="lm")
            draw.text((496, y), value, fill=color, font=font[26], anchor="rm")
        draw.line((52, 282, 496, 282), (*EDGE, 160), 2)
        draw.text((52, 320), f"Plan: {self.plan}", fill=CREAM, font=font[22], anchor="lm")
        draw.text((210, 320), f"Seed: {self.seed}", fill=CREAM, font=font[22], anchor="lm")
        draw.text((496, 320), f"Speed {speed:g}x" if speed else "Paused", fill=GOLD, font=font[30], anchor="rm")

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
        opening = [(name, 50, GREEN if self.plan == "win" else RED), (rule, 50, "white"), (f"The job: repair {self.blocks} blocks of the wall that have holes before the horde comes at 22:00, {self.end:.0f} s from now.", 30, CREAM),
                   ("Both plans have the same robot, yard, and skills. Only this decision differs.", 30, CREAM)]
        trips = sum(1 for a, b in zip([None, *g.events], g.events) if b["event"] == "loaded" and (a is None or a["event"] != "loaded"))
        whole = round(g.done() * len(g.missing) / 100)
        if g.completed:
            closing = [("THE WALL IS WHOLE", 84, GREEN), (f"after {g.seconds:.0f} s, {self.end - g.seconds:.0f} s before the horde", 44, "white")]
        else:
            closing = [("THE HORDE IS HERE", 84, RED), (f"after {g.seconds:.0f} s: {self.blocks - whole} block{'s' * (self.blocks - whole != 1)} still damaged", 44, "white")]
        closing += [(f"{whole}/{self.blocks} blocks repaired     {g.score:.0f} of {g.start:.0f} points", 44, GOLD), (f"{trips} trip{'s' * (trips != 1)} to the store.  Plan: {rule[0].lower() + rule[1:]}", 30, CREAM)]
        return opening, closing


def film(w, states, plan, seed, path, seconds=None):
    rows, movie = direct(w, states, plan), Film(w, states, plan, seed)
    (opening, closing), a = movie.cards(), int(TITLE_S * FPS)
    with tempfile.TemporaryDirectory() as folder:  # a large copy first, and then one that fits the limit
        master = os.path.join(folder, "master.mp4")
        out = imageio.get_writer(master, fps=FPS, codec="libx264", quality=None, pixelformat="yuv420p", macro_block_size=8, ffmpeg_params=["-crf", "10", "-preset", "ultrafast"])
        for k, (pick, speed, cam) in enumerate(rows[:int(seconds * FPS) if seconds else None]):
            out.append_data(movie.picture(k, pick, speed, cam, opening if k < a else None))
        shown = len(rows)
        if not seconds:
            last, broken = len(states) - 1, 0.0
            movie.arrive()
            h, since = movie.horde, 0.0
            while h.seconds < AFTER_S[plan == "lose"] and since < 3.0:  # at the speed of the clock, until three of them have been in the yard for a while
                until = h.seconds + 1 / FPS
                while h.seconds < until:
                    h.step()
                since += (h.inside() >= 4) / FPS
                broken = min(1.0, broken + any(e["event"] == "block_broken" for e in h.events) / (2.2 * FPS))
                soft = broken * broken * (3 - 2 * broken)
                out.append_data(movie.picture(shown, last, 1, movie.eye(soft)))
                shown += 1
            still = movie.picture(shown, last, 0, movie.eye(broken), closing)
            for _ in range(int(END_S * FPS)):
                out.append_data(still)
                shown += 1
            print("after 22:00", round(h.seconds, 1), "s, in the yard", h.inside(), [(e["t"], e["event"], e["block"]) for e in h.events if e["event"] == "block_broken"], "points", h.points)
        out.close()
        rate = int(MEGABYTES * 8e6 / (shown / FPS))
        for number, target in ((1, ["-f", "null", os.devnull]), (2, ["-movflags", "+faststart", path])):
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-v", "error", "-i", master, "-vf", f"scale=-2:{TALL}:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-pix_fmt", "yuv420p",
                            "-b:v", str(rate), "-pass", str(number), "-passlogfile", os.path.join(folder, "log"), "-an", *target], check=True)
        if os.environ.get("KEEP_MASTER"):
            os.replace(master, os.environ["KEEP_MASTER"])
    return shown / FPS


if __name__ == "__main__":
    plan, seed = sys.argv[1], int(sys.argv[2])
    seconds = float(sys.argv[3]) if len(sys.argv) > 3 else None
    w, states = play(plan, seed)
    final = dict(seconds=w.game.seconds, missing=list(w.game.missing))
    if os.environ.get("SHEET"):  # a few pictures to look at before the whole film
        rows, movie = direct(w, states, plan), Film(w, states, plan, seed)
        first = lambda f, more: next(k for k, (p, _, _) in enumerate(rows) if k > TITLE_S * FPS and f(states[p])) + more
        firsts = [first(lambda q: q["act"] == "fetch" and not q["driving"], 90), first(lambda q: q["act"] == "take", 40), first(lambda q: q["act"] == "repair" and not q["driving"], 100),
                  first(lambda q: q["score"] > 0, 12), len(rows) - 50]
        sheet = Image.new("RGB", (1920, 1620))
        for n, k in enumerate((20, *firsts)):
            p, v, c = rows[k]
            sheet.paste(Image.fromarray(movie.picture(k, p, v, c, movie.cards()[0] if k < 30 else None)).resize((960, 540)), (n % 2 * 960, n // 2 * 540))
        sheet.save(os.environ["SHEET"])
        sys.exit(print(len(rows) / FPS, "s of video", w.game.completed, final))
    length = film(w, states, plan, seed, "downloads/demo-test.mp4" if seconds else f"downloads/demo-{plan}.mp4", seconds)
    g = w.game
    print(plan, seed, "completed", g.completed, "timed out", g.timed_out, round(final["seconds"], 2), "s", g.score, "points, lacking", final["missing"], f"video {length:.1f} s")
