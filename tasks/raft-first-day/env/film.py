"""Records a trial, and makes a video from the recording. Needs imageio and imageio-ffmpeg.

    python -m env.film record protect 0 recordings/protect-0.npz
    python -m env.film video recordings/protect-0.npz recordings/protect-0.mp4
    python -m env.film video recordings/protect-0.npz picture.png 181.5       one moment of it

A recording has 20 rows per second: the joints, the speeds, and the commands of everything, the place of the shark, which
foundations are still held, what touches what, what the robot is doing, and the state of the game. The video is made from
it afterward, so the camera and the speed can still change.
"""

import json
import math
import sys

import numpy as np

from env.scene import TILE, TILES, at, corner, drawn, layout, turned

ROWS, FRAMES = 20, 30  # rows and frames per second
FAST, BEFORE, AFTER, LONGEST = 4, 1.5, 1.5, 290.0  # the speed while nothing happens, for how long it is normal around an event, and the length of a video in s
TITLE = "FIRST DAY ON THE RAFT"
WORDS = {"protect": "armor the purifier and the grill", "nearest": "armor what is closest to the tools", "loose": "plates without nails", "nothing": "stand still"}
SKILLS = {
    "take_cup": "takes the mug", "scoop": "scoops sea water", "pour": "pours into the {}", "set_cup": "puts the mug under the pipe", "take_plate": "takes plate {}", "lay_plate": "lays the plate: {}",
    "take_hammer": "takes the hammer", "nail": "nails the plate down: {}", "put_hammer": "puts the hammer back", "take_hook": "takes the hook", "catch_barrel": "pulls the barrel in", "put_hook": "puts the hook back",
    "take_potato": "takes the potato", "grill_potato": "puts the potato on the grill", "lift_potato": "takes the potato off the grill", "serve_potato": "serves the potato", "wait": "waits", "let_go": "lets go", "leave": "leaves: {}",
}
QUIET = ("plate moved", "potato off grill", "sank", "cup filled")  # events that are too small to slow the video down


def moment(game):
    """What a picture needs to know and the model does not, as plain numbers and words."""
    water, shark, state = getattr(game, "water", None), getattr(game, "shark", None), {"seconds": round(game.seconds, 3), "potato": game.potato}
    if water:
        state.update(cup=round(water.cup, 3), cup_kind=water.kind, basin=round(water.basin, 3), basin_kind="salt", stream=water.stream, tank=round(water.tank, 3), canteen=round(water.canteen, 3), cleaned=round(water.cleaned, 3))
    if shark:
        state["biting"] = bool(shark.biting)
    return state


def record(plan, seed, path, rules_off=()):
    """Plays a trial and keeps everything that a video needs. `plan` is the name of a plan, or a function that gets the robot."""
    from env.trial import run
    from policies import plans

    names = ("time", "qpos", "qvel", "ctrl", "mocap_pos", "mocap_quat", "held", "score", "thirst", "hunger", "doing", "state", "touching")
    rows, steps, doing, busy = {name: [] for name in names}, [0], ["waits"], [False]
    about = {"plan": plan if isinstance(plan, str) else plan.__name__, "seed": seed, "rules_off": list(rules_off), "events": []}

    def told(me):
        """The plan, with a robot that says which skill it is at."""
        def wrap(skill, words):
            def run_it(*what):
                outer, busy[0] = busy[0], True  # a skill may use another one, such as waiting
                if not outer:
                    doing[0] = words.format(*what) if what and skill != "wait" else words.replace(" {}", "")
                try:
                    yield from skill_of[skill](*what)
                finally:
                    busy[0] = outer
            return run_it

        skill_of = {name: getattr(me, name) for name in SKILLS if hasattr(me, name)}
        for name in skill_of:
            setattr(me, name, wrap(name, SKILLS[name]))
        return (plan if callable(plan) else getattr(plans, plan))(me)

    def watch(model, data, game, me, *_):
        steps[0] += 1
        about["events"] = game.events
        if (steps[0] * ROWS) % 50 < ROWS or game.over:
            pairs = {tuple(sorted(model.body(model.geom_bodyid[g]).name or "sea" for g in pair)) for pair in data.contact.geom[:data.ncon]}
            state = {**moment(game), "lost": sorted(game.lost), "armoured": sorted(game.armoured), "bitten": game.bitten, "cups": game.cups, "barrels": game.barrels, "cooked": round(game.cooked_s / game.number["cook"], 3)}
            values = (game.seconds, data.qpos.copy(), data.qvel.copy(), data.ctrl.copy(), data.mocap_pos.copy(), data.mocap_quat.copy(), data.eq_active.copy(), game.score, game.thirst, game.hunger, doing[0], json.dumps(state),
                      json.dumps(sorted(p for p in pairs if not all("wheel" in name or name.startswith("tile") or "base_link" in name for name in p))))
            for store, value in zip(rows.values(), values):
                store.append(value)

    try:
        about.update(run(told, seed, rules_off, watch))
    finally:  # a trial that crashes leaves a file too
        np.savez_compressed(path, about=json.dumps(about), **{name: np.array(values, np.float32 if name in ("qvel", "ctrl") else None) for name, values in rows.items()})
    return about


def frames(events, end):
    """The moments to show, with the speed at each: fast while nothing happens, and normal around every event. A day that gets too long goes faster."""
    marks = [event["t"] for event in events if event["event"] not in QUIET]
    for fast in range(FAST, 40, 2):
        t, moments = 0.0, []
        while t < end:
            speed = 1 if any(mark - BEFORE <= t <= mark + AFTER for mark in marks) else fast
            moments.append((t, speed))
            t += speed / FRAMES
        if len(moments) / FRAMES < LONGEST:
            return moments


class Recording:
    """The rows of a file, and the model in the state of any moment between them."""

    def __init__(self, source):
        import mujoco

        from env.scene import build

        with np.load(source) as file:
            self.rows = {name: file[name] for name in file.files}
        self.about = json.loads(str(self.rows["about"]))
        self.plan, self.time = layout(self.about["seed"]), self.rows["time"]
        self.model = build(self.plan, look=True)
        self.data = mujoco.MjData(self.model)
        # the camera follows the robot slowly, and turns to the shark when it bites
        joints = [self.model.joint(f"robot joint_{axis}").qposadr[0] for axis in "xy"]
        aims = np.array([drawn(self.plan, *row) for row in self.rows["qpos"][:, joints]])
        side, calm = self.plan["bench"], [-1.42, -2.45 * self.plan["bench"]]
        views = np.column_stack([np.tile(calm, (len(aims), 1)), 0.18 + 0.22 * aims[:, 0], 0.10 * side + 0.22 * aims[:, 1], np.full(len(aims), 0.56)])  # where it stands, and where it looks
        for k, state in enumerate(self.rows["state"]):
            if bitten := json.loads(str(state)).get("bitten"):
                x, y = corner(self.plan, bitten)
                near = y * side < 0
                views[k] = (*((-2.75, -2.05 * side) if near and x < 0 else (-1.42, -2.75 * side) if near else calm), *((0.50 * x * TILE, 0.80 * y * TILE, 0.36) if near else (0.35 * x * TILE, 0.7 * y * TILE, 0.35)))
        self.aims, share = views, 1 / (1.6 * ROWS)
        for _ in range(2):  # forward and back, so that it is not late
            for k in range(1, len(aims)):
                self.aims[k] = self.aims[k - 1] + share * (self.aims[k] - self.aims[k - 1])
            self.aims = self.aims[::-1]

    def at(self, t):
        """Puts the model into the state of this second, and returns the row and the state of the game."""
        import mujoco

        k = min(int(np.searchsorted(self.time, t)), len(self.time) - 1)
        before = max(k - 1, 0)
        part = 0.0 if self.time[k] == self.time[before] else float(np.clip((t - self.time[before]) / (self.time[k] - self.time[before]), 0, 1))
        for name in ("qpos", "mocap_pos", "mocap_quat"):
            a, b = self.rows[name][before], self.rows[name][k]
            way = np.where(np.abs(b - a) > 0.5, 0, b - a)  # the next barrel comes from far away at once
            getattr(self.data, name)[:] = a + way * part
        mujoco.mj_normalizeQuat(self.model, self.data.qpos)
        self.data.time = t
        mujoco.mj_forward(self.model, self.data)
        return k, {**json.loads(str(self.rows["state"][k])), "seconds": t}

    def eye(self, k):
        """A camera at the height of a person's eyes, beside the spare foundation. From there the whole raft lies in front of the sea."""
        from env.picture import free

        x, y, tx, ty, tz = self.aims[k]
        stand, look = np.array([*at(self.plan, x, y), 1.62]), np.array([*at(self.plan, tx, ty), tz])
        way = look - stand
        far = float(np.linalg.norm(way))
        return free(look, far, math.degrees(math.asin(way[2] / far)), math.degrees(math.atan2(way[1], way[0])))


# ---- what is written over the picture ---------------------------------------------------------------

INK, PALE, SEA_BLUE, AMBER, RED, GREEN, GLASS = (246, 242, 230), (176, 186, 186), (92, 196, 222), (242, 168, 66), (236, 84, 62), (128, 214, 140), (16, 34, 40, 176)


class Board:
    """The signs of the game, in our own design: two needs, the arc of the sun, the goals, and a warning."""

    def __init__(self, size):
        from PIL import Image, ImageDraw, ImageFont

        self.Image, self.Draw, self.size, self.fonts = Image, ImageDraw.Draw, size, {s: ImageFont.load_default(s) for s in (26, 30, 34, 44, 64)}

    def panel(self, picture, box, paint):
        """Draws at twice the size, so that edges look clean."""
        x0, y0, x1, y1 = box
        sheet = self.Image.new("RGBA", (2 * (x1 - x0), 2 * (y1 - y0)), (0, 0, 0, 0))
        pen = self.Draw(sheet)
        pen.rounded_rectangle([0, 0, sheet.width - 1, sheet.height - 1], 20, fill=GLASS)
        paint(pen, sheet.width, sheet.height)
        sheet = sheet.resize((x1 - x0, y1 - y0), self.Image.LANCZOS)
        picture.paste(sheet, (x0, y0), sheet)

    def needs(self, pen, w, h, thirst, hunger):
        for side, (value, color) in enumerate(((thirst, SEA_BLUE), (hunger, AMBER))):
            x, y, low = side * w // 2, h // 2, value < 20
            if side == 0:  # a drop
                pen.polygon([(x + 42, y - 32), (x + 60, y + 2), (x + 24, y + 2)], fill=color)
                pen.ellipse([x + 22, y - 12, x + 62, y + 26], fill=color)
                pen.arc([x + 30, y - 6, x + 54, y + 18], 60, 150, fill=INK, width=4)
            else:  # a potato on a stick
                pen.line([x + 42, y + 32, x + 42, y - 4], fill=INK, width=6)
                pen.ellipse([x + 18, y - 26, x + 66, y + 10], fill=color)
                for dx, dy in ((-10, -12), (6, -16), (10, -2)):
                    pen.ellipse([x + 42 + dx - 3, y + dy - 3, x + 42 + dx + 3, y + dy + 3], fill=(150, 92, 34))
            start, end = x + 84, x + w // 2 - 76
            pen.rounded_rectangle([start, y - 15, end, y + 15], 15, fill=(0, 0, 0, 120))
            long = (end - start) * max(0.0, min(1.0, value / 100))
            if long > 4:
                pen.rounded_rectangle([start, y - 15, start + max(long, 30), y + 15], 15, fill=RED if low else color)
            pen.text((x + w // 2 - 16, y), f"{max(value, 0):.0f}", font=self.fonts[34], fill=RED if low else INK, anchor="rm")

    def day(self, pen, w, h, t, day, score):
        """The sun goes along its arc from the morning to the sunset."""
        cx, cy, r = 130, 124, 92
        pen.arc([cx - r, cy - r, cx + r, cy + r], 180, 360, fill=(*PALE, 120), width=6)
        turn = math.pi * (1 - min(t / day, 1))
        pen.arc([cx - r, cy - r, cx + r, cy + r], 180, 360 - math.degrees(turn), fill=AMBER, width=6)
        pen.line([cx - r - 18, cy + 6, cx + r + 18, cy + 6], fill=SEA_BLUE, width=6)
        x, y = cx + r * math.cos(turn), cy - r * math.sin(turn)
        pen.ellipse([x - 17, y - 17, x + 17, y + 17], fill=(255, 214, 96))
        pen.text((cx, cy - 32), f"{int(t // 60)}:{int(t % 60):02d}", font=self.fonts[34], fill=INK, anchor="mm")
        pen.text((268, 50), TITLE, font=self.fonts[26], fill=PALE, anchor="lm")
        pen.text((268, 104), f"score {score:.0f}", font=self.fonts[44], fill=INK, anchor="lm")

    def goals(self, pen, w, h, state, over):
        rows = [("foundations armored", len(state["armoured"]), 2), ("cups of fresh water", state["cups"], 0), ("barrel pulled in", state["barrels"], 1), ("potato cooked", state["potato"] in ("cooked", "eaten") or state["cooked"] >= 1, 1),
                ("meal eaten", state["potato"] == "eaten", 1), ("still alive at sunset", over, 1)]
        for k, (text, done, of) in enumerate(rows):
            y, full = 36 + 46 * k, int(done) >= max(of, 1)
            pen.ellipse([20, y - 13, 46, y + 13], outline=GREEN if full else PALE, width=4, fill=GREEN if full else None)
            if full:
                pen.line([26, y, 32, y + 7, 41, y - 6], fill=(16, 40, 30), width=5)
            pen.text((64, y), text, font=self.fonts[30], fill=INK if full else PALE, anchor="lm")
            if of != 1:  # there is no limit to the cups
                pen.text((w - 20, y), f"{int(done)}/{of}" if of else f"{int(done)}", font=self.fonts[30], fill=INK if done else PALE, anchor="rm")


def warning(events, t, about):
    """What the big sign says at this moment, and its color."""
    last = events[-1]
    if t >= last["t"] - 0.01:  # the time of an event is rounded
        return ("SUNSET: THE CASTAWAY LIVES", GREEN) if about.get("completed") else (last["event"].upper(), RED)
    for event in reversed(events):
        age = t - event["t"]
        if age < 0:
            continue
        name, tile = event["event"], event.get("tile")
        if name == "shark bites":
            return (f"SHARK BITES: {tile}", RED) if age < 14 else None
        if name in ("shark gives up", "shark finds only armor"):
            return ("THE ARMOR HOLDS" if name.endswith("armor") else f"THE SHARK GIVES UP: {tile}", GREEN) if age < 5 else None
        if name == "foundation lost":
            return (f"LOST: {tile}", RED) if age < 6 else None
        if age > 14:
            return None
    return None


def video(source, path, still=None, width=1280, height=720):
    """The raft from the eyes of somebody who stands beside it, and in the corner what the robot sees. With `still`, one picture of that second."""
    import imageio
    from PIL import Image

    from env.picture import Pictures
    from env.rules import NUMBERS

    film = Recording(source)
    about, rows, events = film.about, film.rows, film.about["events"]
    pictures, board, small = Pictures(film.model, film.plan, width, height, inset=(320, 240)), Board((width, height)), (288, 216)
    day, end = NUMBERS["day"][1], float(film.time[-1])

    def draw(t, speed):
        k, state = film.at(t)
        doing = str(rows["doing"][k])
        camera = "robot base" if doing in ("waits",) or doing.startswith("leaves") else "robot wrist"
        seen, hand = pictures.take(film.data, film.eye(k), state, inset=camera)
        picture, over = Image.fromarray(seen), t >= events[-1]["t"] - 0.01
        x, y = width - small[0] - 20, 50  # the signs lie over the sky and the sea, and leave the raft free
        board.panel(picture, (x - 6, y - 34, width - 14, y + small[1] + 6), lambda pen, w, h: pen.text((14, 32), f"{camera[6:]} camera:  {doing}", font=board.fonts[26], fill=INK, anchor="lm"))
        picture.paste(Image.fromarray(hand).resize(small, Image.LANCZOS), (x, y))
        board.panel(picture, (20, height - 58, 470, height - 14), lambda pen, w, h: board.needs(pen, w, h, float(rows["thirst"][k]), float(rows["hunger"][k])))
        board.panel(picture, (20, 18, 330, 92), lambda pen, w, h: board.day(pen, w, h, t, day, float(rows["score"][k])))
        board.panel(picture, (20, 102, 270, 252), lambda pen, w, h: board.goals(pen, w, h, state, over and bool(about.get("completed"))))
        line = f"plan: {WORDS.get(about['plan'], about['plan'])}" + (f"   (without the rule: {', '.join(about['rules_off'])})" if about["rules_off"] else "")
        note = f"seed {about['seed']}    {speed}x speed"
        wide = int(max(board.fonts[30].getlength(line), board.fonts[26].getlength(note)) / 2) + 28
        board.panel(picture, (width - 20 - wide, height - 64, width - 20, height - 14), lambda pen, w, h: (pen.text((w / 2, 34), line, font=board.fonts[30], fill=INK, anchor="mm"), pen.text((w / 2, 72), note, font=board.fonts[26], fill=PALE, anchor="mm")))
        if sign := warning(events, t, about):
            wide = int(board.fonts[64].getlength(sign[0]) / 2) + 44
            board.panel(picture, ((width - wide) // 2, 104, (width + wide) // 2, 158), lambda pen, w, h: pen.text((w / 2, h / 2), sign[0], font=board.fonts[64], fill=sign[1], anchor="mm"))
        return np.asarray(picture)

    if still is not None:
        imageio.imwrite(path, draw(still, 1))
    else:
        moments = frames(events, end)
        with imageio.get_writer(path, fps=FRAMES, codec="libx264", quality=None, output_params=["-crf", "23", "-pix_fmt", "yuv420p"], macro_block_size=8) as writer:
            for t, speed in moments:
                writer.append_data(draw(t, speed))
            final = draw(end, 1)
            for _ in range(3 * FRAMES):
                writer.append_data(final)
        print(f"{path}: {len(moments) / FRAMES + 3:.0f} s")
    pictures.close()


if __name__ == "__main__":
    job, *rest = sys.argv[1:]
    if job == "record":
        about = record(rest[0], int(rest[1]), rest[2], tuple(rest[3:]))
        print(rest[2], "completed" if about["completed"] else "not completed", f"{about['seconds']:.1f} s", f"score {about['source_score']:.0f}")
    else:
        video(rest[0], rest[1], float(rest[2]) if len(rest) > 2 else None)
