"""Puts the pictures of a recorded game together into one film, with the game's numbers beside them.

    python -m haul.film ../recordings/PLAN-0 --cuts ../recordings/win_cuts.json --pictures ../recordings/win --out ../recordings/win.mp4
    python -m haul.film ../recordings/PLAN-0 --cuts ... --pictures ... --still 30 400 --out ../recordings/stills

The big picture is what the camera on the robot's head sees, as the original game is seen through the
eyes of the player. The robot from outside is only a small picture aside. Slow motion is seen from outside.

What it shows, and how fast, was decided by haul.cuts; the pictures were taken by haul.show. The
words on the first and the last card are in the module haul.words. Needs no simulator.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import matplotlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import ConvexHull

from haul.cuts import GONE, Mishap, Record
from haul.foes import Foe
from haul.game import LONGEST_S
from haul.head import EYE, HEAD_VIEW, Head
from haul.house import PLATFORM, ROOM
from haul.perils import Sign
from haul.places import docks, key, on_map, perils_of
from haul.shapes import Box
from haul.turns import Pose, turn_z
from haul.views import FOLLOW_ANGLE, in_above_view, in_view
from haul.words import first_words, last_words, source, which

SIZE = 1920, 1080
BIG = 0, 0, 1280, 960  # left, top, width, height: what the robot sees
REPLAY = 0, 80, 1280, 800  # in the same place what a camera from outside sees of a mishap
ASIDE = 1286, 0, 634, 396  # the robot from outside
WRIST = 1286, 402, 317, 238
NOTES = 1609, 402, 311, 238  # what is in the cart, and what was damaged
MAP = 1286, 646, 634, 434
BOARD = 0, 966, 1280, 114

GROUND, PANEL = (10, 12, 16), (20, 23, 30)
WHITE, GREY, FAINT = (240, 242, 245), (150, 158, 170), (52, 58, 70)
GOLD, GREEN, RED = (250, 190, 60), (84, 214, 132), (255, 92, 80)
STEEL = (120, 165, 200)  # what stands around on the map and can move
ICE, ORANGE = (120, 220, 255), (255, 150, 60)
MOODS = {"calm": ICE, "wary": GOLD, "coming": ORANGE, "strikes": RED, "out": GREY}  # see haul.perils.Sign

FONTS = Path(matplotlib.get_data_path()) / "fonts/ttf"
CARD_S = 4.5  # how long the first and the last card stay
MAP_LIGHT = 0.62  # the house is darker on the map than it is, so that what moves stands out
TAG_S = 1.5  # how long a loss stays in the picture, in seconds of the game
SAID_S = 3.2  # and a caption, in seconds of the film
GAIN_S = 2.4  # and what a dock has just taken, in seconds of the film
STEP_S = 1.6  # and by how much the score has just changed


@lru_cache(None)
def font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")), size)


def dollars(amount: float) -> str:
    return f"${round(amount):,}"


def clock(seconds: float) -> str:
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


class Film:
    def __init__(self, record: Path, cuts: Path, pictures: Path):
        self.record = Record(record)
        self.rows, self.house = self.record.rows, self.record.house
        self.results, self.names = self.record.results, self.record.names
        told = json.loads(Path(cuts).read_text())
        self.rate, self.frames = told["rate"], told["frames"]
        self.mishaps = [Mishap(**m) for m in told["mishaps"]]
        self.losses = [m for m in self.record.mishaps() if m.dollars > 0]
        self.pictures = pictures
        gone = {e["row"]: e["time"] for e in self.results["events"] if e["what"] in ("delivered", "crushed")}
        gone |= {m.row: m.time for m in self.losses if m.what in GONE}
        self.gone_at = np.array([gone.get(row, math.inf) for row in range(len(self.names))])
        self.troubles, self.said = self.record.troubles(), self._captions()
        self.perils = perils_of(self.house)
        self._bodies = self._on_the_floor()
        self._halls = halls(self.house, docks())
        self._done_at, self._taken = self._docks()
        self.gains, self.steps = self._gains(), self._steps()
        self._map, self._map_spot = self._draw_map()

    # ---------------------------------------------------------------- one picture

    def moment(self, k: int) -> Image.Image:
        """One picture of the film."""
        frame = self.frames[k]
        time, replay = frame["time"], frame["replay"]
        i = self.record.at(time)
        page = Image.new("RGB", SIZE, GROUND)
        for name, area in (("follow", REPLAY if replay else ASIDE), ("head", ASIDE if replay else BIG), ("wrist", WRIST)):
            self._picture(page, self.pictures / f"{name}_{k:05d}.jpg", area)
        draw = ImageDraw.Draw(page, "RGBA")
        self._edge(draw, time, replay)
        if replay:
            view = np.array(frame["view"])
            self._tags(draw, i, time, view[:3], view[3:].reshape(3, 3), FOLLOW_ANGLE, REPLAY, True)
        else:
            self._tags(draw, i, time, *self._eyes(i), HEAD_VIEW, BIG, False)
            if gain := self.gains.get(k):
                self._tag(draw, BIG[0] + BIG[2] / 2, BIG[1] + BIG[3] * 0.30, gain, GREEN, 52)
        self._label(draw, "WRIST CAMERA", WRIST[0] + 10, WRIST[1] + 10)
        self._label(draw, "HEAD CAMERA" if replay else "FROM OUTSIDE", ASIDE[0] + 10, ASIDE[1] + 10)
        x = BIG[0] + 14
        if not replay:
            x += self._label(draw, "HEAD CAMERA", x, BIG[1] + 76) + 8
        self._label(draw, which(self.results), x, BIG[1] + 76)
        x = self._health(draw, i, BIG[0] + 14 + self._pace(draw, frame))
        self._creatures(draw, i, x + 10)
        self._say(draw, self.said.get(k, ""))
        self._floor(page, draw, i, time)
        self._notes(draw, i, time)
        self._board(draw, i, time, self.steps.get(k, 0))
        return page

    def _picture(self, page: Image.Image, path: Path, area) -> None:
        """A picture in the middle of its place, as big as it fits there."""
        x, y, wide, high = area
        picture = Image.open(path)
        scale = min(wide / picture.width, high / picture.height)
        size = [round(picture.width * scale), round(picture.height * scale)]
        size = [most if most - n < 4 else n for n, most in zip(size, (wide, high))]
        if picture.size != tuple(size):
            picture = picture.resize(size, Image.LANCZOS)
        page.paste(picture, (x + (wide - size[0]) // 2, y + (high - size[1]) // 2))

    def _eyes(self, i: int) -> tuple[np.ndarray, np.ndarray]:
        """Where the camera on the head is, and how it is turned."""
        x, y, turn = self.rows["robot"][i][:3].astype(float)
        base, head = Pose(np.array([x, y, 0.0]), turn_z(turn)), Head()
        head.angles = tuple(self.rows["head"][i])
        return base.points_out([EYE])[0], base.turn @ head.matrix

    def _label(self, draw, text: str, x: float, y: float) -> float:
        """Writes it on a dark ground, and returns how wide that is."""
        wide = draw.textlength(text, font=font(14)) + 16
        draw.rounded_rectangle((x, y, x + wide, y + 24), 5, fill=(0, 0, 0, 150))
        draw.text((x + 8, y + 12), text, font=font(14), fill=(225, 229, 235), anchor="lm")
        return wide

    def _captions(self) -> dict[int, str]:
        """What is written into the pictures, by their numbers. The newest line counts. Of two that begin
        at once the second one waits for the first, and is left out if something else comes up."""
        lines: list[tuple[int, str]] = []
        for time, moment in self.record.moments():
            first = next((k for k, f in enumerate(self.frames) if not f["replay"] and f["time"] >= time), None)
            if first is not None:
                lines.append((first, moment.line))
        said: dict[int, str] = {}
        long = round(SAID_S * self.rate)
        for n, (first, line) in enumerate(lines):
            if n and first - lines[n - 1][0] < self.rate / 2:
                first += long
                if any(before < first + self.rate for before, _ in lines[n + 1 :]):
                    continue
            said |= {k: line for k in range(first, first + long)}
        return said

    def _gains(self) -> dict[int, str]:
        """What a dock has just taken, by the numbers of the pictures that show it."""
        found: dict[int, str] = {}
        for at, dollar in zip(self._done_at, self._taken):
            first = next((k for k, f in enumerate(self.frames) if not f["replay"] and f["time"] >= at), None)
            if first is not None and dollar:
                found |= {k: f"+{dollars(dollar)}  DELIVERED" for k in range(first, first + round(GAIN_S * self.rate))}
        return found

    def _steps(self) -> dict[int, int]:
        """By how many points the score has just changed, by the numbers of the pictures that show it."""
        pictures = [k for k, f in enumerate(self.frames) if not f["replay"]]
        times = [self.frames[k]["time"] for k in pictures]
        scores = [round(self.score(self.record.at(time), time)) for time in times]
        back = round(STEP_S * self.rate)
        return {k: scores[n] - scores[max(n - back, 0)] for n, k in enumerate(pictures) if scores[n] != scores[max(n - back, 0)]}

    def _say(self, draw, line: str) -> None:
        if line:
            x, y, wide, high = BIG
            half = draw.textlength(line, font=font(28)) / 2 + 22
            x, y = x + wide / 2, y + high - 46
            draw.rounded_rectangle((x - half, y - 25, x + half, y + 25), 9, fill=(8, 9, 12, 215))
            draw.text((x, y), line, font=font(28), fill=WHITE, anchor="mm")

    def _pace(self, draw, frame: dict) -> float:
        """How fast the game goes in this picture. Returns how much room that takes in the left upper corner."""
        x, y = BIG[0] + 14, BIG[1] + 14
        speed = frame["speed"]
        if frame["replay"]:
            text, colour = "SLOW MOTION", (18, 18, 20)
            wide = draw.textlength(text, font=font(26)) + 32
            draw.rounded_rectangle((x, y, x + wide, y + 46), 8, fill=(*GOLD, 235))
            draw.text((x + 16, y + 23), text, font=font(26), fill=colour, anchor="lm")
            return wide + 10
        text = "REAL TIME" if abs(speed - 1) < 0.05 else f"x{speed:.0f}" if speed > 1.5 else f"x{speed:.1f}"
        wide = draw.textlength(text, font=font(22)) + 26
        x = BIG[0] + BIG[2] - 14 - wide
        draw.rounded_rectangle((x, y, x + wide, y + 40), 8, fill=(0, 0, 0, 165))
        draw.text((x + 13, y + 20), text, font=font(22), fill=WHITE, anchor="lm")
        return 0.0

    def _edge(self, draw, time: float, replay: int) -> None:
        """A frame around the picture: yellow in slow motion, and red for a moment after a loss."""
        x, y, wide, high = BIG
        if replay:
            draw.rectangle((x, y, x + wide - 1, y + high - 1), outline=(*GOLD, 255), width=5)
        since = min((time - m.time for m in [*self.losses, *self.troubles] if time >= m.time), default=math.inf)
        if since < 0.7:
            strength = int(255 * (1 - since / 0.7))
            draw.rectangle((x, y, x + wide - 1, y + high - 1), outline=(*RED, strength), width=16)

    def _health(self, draw, i: int, x: float) -> float:
        """The health of the robot, in the corner where the original game shows it."""
        health = float(self.rows["health"][i])
        colour = GREEN if health > 60 else GOLD if health > 30 else RED
        y = BIG[1] + 14
        draw.rounded_rectangle((x, y, x + 262, y + 52), 8, fill=(0, 0, 0, 165))
        for a, b in ((4, 13), (13, 4)):
            draw.rectangle((x + 28 - a, y + 26 - b, x + 28 + a, y + 26 + b), fill=colour)
        draw.text((x + 52, y + 26), f"{health:.0f}", font=font(32), fill=colour, anchor="lm")
        draw.rounded_rectangle((x + 126, y + 19, x + 246, y + 33), 6, fill=FAINT)
        if health > 0:
            draw.rounded_rectangle((x + 126, y + 19, x + 126 + max(1.2 * health, 12), y + 33), 6, fill=colour)
        return x + 262

    def _signs(self, i: int) -> dict[str, Sign]:
        """What there is to say about the perils in this moment, by their names."""
        now, off, found = self.record.now(i), self.results.get("rules_off", ()), {}
        for peril in self.perils:
            if sign := peril.sign(now.get(peril.name, {})):
                found[peril.name] = sign._replace(words=peril.without, mood="out") if peril.rule in off else sign
        return found

    def _creatures(self, draw, i: int, x: float) -> None:
        """Beside it what the perils are up to, and how far away they are."""
        y = BIG[1] + 14
        for name, (words, mood, at) in self._signs(i).items():
            colour = MOODS[mood]
            title = name.upper()
            if at is not None:
                title += f"  {math.hypot(*(self.rows['robot'][i][:2].astype(float) - at)):.0f} M AWAY"
            wide = max(draw.textlength(words, font=font(20)), draw.textlength(title, font=font(13)), 130) + 62
            draw.rounded_rectangle((x, y, x + wide, y + 52), 8, fill=(0, 0, 0, 165))
            draw.polygon([(x + 26, y + 11), (x + 42, y + 40), (x + 10, y + 40)], fill=colour)
            draw.rectangle((x + 24, y + 20, x + 28, y + 30), fill=(12, 14, 18))
            draw.rectangle((x + 24, y + 33, x + 28, y + 36), fill=(12, 14, 18))
            draw.text((x + 52, y + 16), title, font=font(13), fill=(205, 211, 220), anchor="lm")
            draw.text((x + 52, y + 36), words, font=font(20), fill=colour, anchor="lm")
            x += wide + 10

    def _tags(self, draw, i: int, time: float, eye: np.ndarray, turn: np.ndarray, angle: float, area, replay: bool) -> None:
        """What the thing in the hand is worth, and what a bump or a blow has just cost."""
        x0, y0, wide, high = area
        taken: list[float] = []
        for t in self.troubles:
            if t.health and 0 <= time - t.time < TAG_S:
                x, y = wide / 2, high * 0.34
                if replay:
                    x, y, far = in_view((*self.rows["robot"][i][:2].astype(float), 1.6), eye, turn, (wide, high), angle)[0]
                    if far <= 0:
                        continue
                x, y = min(max(x, 190), wide - 190), min(max(y - 22 * (time - t.time), 110), high - 110)
                taken.append(y)
                self._tag(draw, x0 + x, y0 + y, f"-{t.health:.0f} HEALTH", RED, 46 if replay else 52)
        row = int(self.rows["held"][i])
        fresh = [m for m in self.mishaps if 0 <= time - m.time < TAG_S]
        if row >= 0 and not any(m.row == row for m in fresh):
            at = self.record.place(row, time) + (0, 0, self.house.valuables[row].kind.height)
            x, y, far = in_view(at, eye, turn, (wide, high), angle)[0]
            if far > 0 and 120 < x < wide and 90 < y < high:
                self._tag(draw, x0 + x - 95, y0 + y - 16, dollars(self.rows["worth"][i][row]), GOLD, 24)
        by_row: dict[int, list[Mishap]] = {}
        for m in fresh:
            by_row.setdefault(m.row, []).append(m)
        for row, some in by_row.items():
            lost = sum(m.dollars for m in some)
            broken = any(m.what in GONE for m in some)
            how = "  LOST IN THE PIT" if some[-1].what == "fallen" else "  BROKEN"
            since = time - some[-1].time
            at = self.record.place(row, some[-1].time - 0.02)
            if not broken and np.abs(self.record.place(row, time)[0]) < 40:
                at = self.record.place(row, time)
            x, y, far = in_view(at, eye, turn, (wide, high), angle)[0]
            if far <= 0:
                if replay:
                    continue
                x, y = wide / 2, high * 0.6  # it is behind the robot
            size = 46 if replay else 44
            text = f"-{dollars(lost)}" + (how if broken else "") if lost else f"{some[-1].what}, not damaged"
            half = draw.textlength(text, font=font(size if lost else 26)) / 2 + 20
            x, y = min(max(x, half), wide - half), min(max(y - (150 if replay else 120) - 22 * since, 120), high - 110)
            while any(abs(y - other) < 70 for other in taken):
                y += 70
            taken.append(y)
            self._tag(draw, x0 + x, y0 + y, text, RED if lost else GREEN, size if lost else 26)

    def _tag(self, draw, x: float, y: float, text: str, colour, size: int) -> None:
        half = draw.textlength(text, font=font(size)) / 2 + 11
        draw.rounded_rectangle((x - half, y - size * 0.72, x + half, y + size * 0.72), 7, fill=(8, 9, 12, 205))
        draw.text((x, y), text, font=font(size), fill=colour, anchor="mm")

    # ---------------------------------------------------------------- the numbers

    def _fit(self, draw, text: str, wide: float, sizes) -> ImageFont.FreeTypeFont:
        """The biggest of these letters with which a text is not too long."""
        return font(next((n for n in sizes if draw.textlength(text, font=font(n)) <= wide), sizes[-1]))

    def _board(self, draw, i: int, time: float, step: int = 0) -> None:
        x, y, wide, high = BOARD
        rows = self.rows
        draw.rectangle((x, y, x + wide, y + high), fill=PANEL)
        # What the robot is doing
        doing = str(rows["doings"][rows["doing"][i]]) or "gets ready"
        doing = doing[0].upper() + doing[1:]
        letters = self._fit(draw, doing, 400, (24, 22, 20, 18, 16, 14))
        draw.text((x + 20, y + 26), doing, font=letters, fill=WHITE, anchor="lm")
        # The time, and the score if the game ended now
        numbers = [
            ("TIME", clock(time), "", WHITE),
            ("TIME LEFT", clock(max(LONGEST_S * len(self._done_at) - time, 0.0)), "", WHITE),
            ("SCORE", f"{self.score(i, time):.0f}", "of 100", GOLD),
        ]
        for (title, value, more, colour), at in zip(numbers, (x + 20, x + 124, x + 306)):
            draw.text((at, y + 60), title, font=font(13), fill=GREY, anchor="lm")
            draw.text((at, y + 88), value, font=font(30), fill=colour, anchor="lm")
            if more:
                draw.text((at + draw.textlength(value, font=font(30)) + 8, y + 93), more, font=font(14), fill=GREY, anchor="lm")
        if step:
            draw.text((x + 366, y + 59), f"{step:+d}", font=font(20), fill=GREEN if step > 0 else RED, anchor="lm")
        self._exits(draw, (x + 440, y + 36, x + 868, y + 74), i, time)
        # Three numbers
        past = [m for m in self.losses if m.time <= time]
        lost = sum(m.dollars for m in past)
        counts = [(sum(m.what == what for m in past), word) for what, word in (("broken", "broken"), ("fallen", "fell in"))]
        broken = ", ".join(f"{n} {word}" for n, word in counts if n)
        row = int(rows["held"][i])
        left_in = (time < self.gone_at) & ~rows["in_cart"][i]
        cells = [
            ("IN THE HAND", self.names[row] if row >= 0 else "nothing", dollars(rows["worth"][i][row]) if row >= 0 else "", WHITE, GOLD),
            ("LOST", dollars(lost), broken, RED if lost else GREEN, RED),
            ("IN THE ROOMS", dollars(rows["worth"][i][left_in].sum()), "", WHITE, WHITE),
        ]
        for (title, value, more, colour, other), at, most in zip(cells, (x + 896, x + 1036, x + 1150), (126, 100, 116)):
            draw.text((at, y + 24), title, font=font(14), fill=GREY, anchor="lm")
            draw.text((at, y + 55), value, font=self._fit(draw, value, most, (24, 21, 18, 16, 14, 12)), fill=colour, anchor="lm")
            if more:
                draw.text((at, y + 86), more, font=self._fit(draw, more, most, (20, 17, 14, 12)), fill=other, anchor="lm")

    def _exits(self, draw, area, i: int, time: float) -> None:
        """A bar for each dock. It fills with what lies on the platform, and the next one also with what is in the cart."""
        left, top, right, bottom = area
        stages, names = [str(stage) for stage in self.rows["stages"][i]], docks()
        count, gap = len(stages), 26 if len(stages) < 3 else 12
        goal = self.results["quota"] / count
        begun = [k for k, stage in enumerate(stages) if stage in ("active", "settling", "closing")]
        coming = (begun or [k for k, stage in enumerate(stages) if stage != "done"] or [None])[0]
        wide = (right - left - gap * (count - 1)) / count
        for k, stage in enumerate(stages):
            a = left + k * (wide + gap)
            done = self._is_done(i, time, k)
            amount = self._taken[k] if done else self._worth(i, time, self._on_platform(i, k))
            carried = self._worth(i, time, self.rows["in_cart"][i].astype(bool) & ~self._on_platform(i, k)) if k == coming and not done else 0.0
            name, beside = names[k].upper(), 0.0
            if count < 3:  # beside a long name there is no room for the whole word
                wish = f"{'WANTS' if draw.textlength(name, font=font(15)) < 0.4 * wide else 'of'} {dollars(goal)}"
                beside = draw.textlength(wish, font=font(13)) + 10
                draw.text((a + wide, top - 10), wish, font=font(13), fill=GREY, anchor="rs")
            draw.text((a, top - 10), name, font=self._fit(draw, name, wide - beside, (15, 14, 13, 12)), fill=WHITE, anchor="ls")
            draw.rounded_rectangle((a, top, a + wide, bottom), 8, fill=FAINT)
            for much, colour in ((amount + carried, GOLD), (amount, GREEN)):
                if much > 0:
                    draw.rounded_rectangle((a, top, a + max(wide * min(much / goal, 1.0), 16), bottom), 8, fill=colour)
            if count < 3:
                text = dollars(amount or carried) if amount or carried else "nothing yet"
                letters = font(20 if amount or carried else 14)
            else:  # the bars are short, and all docks want the same
                text = dollars(amount or carried) if amount or carried else f"of {dollars(goal)}"
                letters = self._fit(draw, text, wide - 8, (20, 18, 16, 14, 13, 12) if amount or carried else (14, 13, 12, 11))
            draw.text((a + wide / 2, (top + bottom) / 2), text, font=letters, fill=WHITE, anchor="mm", stroke_width=3, stroke_fill=(12, 14, 18))
            said, colour = {
                "waiting": ("NOT OPEN YET" if count < 3 else "NOT OPEN", GREY),
                "active": ("OPEN", GOLD),
                "settling": ("OPEN", GOLD),
                "closing": ("THE PRESS COMES DOWN" if count < 3 else "PRESS!", RED),
            }.get(stage, ("DELIVERED", GREEN))
            if carried and stage == "waiting":
                said, colour = (f"+{dollars(carried)} IN THE CART" if amount else "STILL IN THE CART") if count < 3 else "IN THE CART", GOLD
            said = "DELIVERED" if done else said
            draw.text((a, bottom + 16), said, font=self._fit(draw, said, wide, (13, 12, 11, 10)), fill=GREEN if done else colour, anchor="lm")

    def _docks(self) -> tuple[np.ndarray, np.ndarray]:
        """For each dock when its press took the goods, and what they were worth."""
        stages, times = self.rows["stages"][: self.record.count], self.record.times[: self.record.count]
        done = stages == "done"
        at = np.array([times[np.argmax(done[:, k])] if done[:, k].any() else math.inf for k in range(done.shape[1])], dtype=float)
        taken, first = np.zeros(len(at)), at.copy()
        for e in self.results["events"]:
            if e["what"] == "delivered":
                k = np.argmin(np.abs(at - e["time"]))
                taken[k] += e["dollars"]
                first[k] = min(first[k], e["time"])  # the record is written a moment later
        return first, taken

    def _is_done(self, i: int, time: float, number: int) -> bool:
        """The row of the record that is nearest to a picture can be a little later than the picture."""
        return bool(time >= self._done_at[number] or self.rows["stages"][i][number] == "done")

    def _on_platform(self, i: int, number: int) -> np.ndarray:
        """Which things have their middle on the platform of a dock."""
        middle = self.house.rooms[self.house.exits[number]].middle
        return np.all(np.abs(self.rows["poses"][i][: len(self.names), :2] - middle) < PLATFORM, axis=1)

    def _worth(self, i: int, time: float, which: np.ndarray) -> float:
        return float(self.rows["worth"][i][which & (time < self.gone_at)].sum())

    def score(self, i: int, time: float) -> float:
        """What the game would say if it ended now, see haul.game.Game.score."""
        safe = self.rows["in_cart"][i].astype(bool)
        done = np.array([self._is_done(i, time, k) for k in range(len(self._done_at))])
        for k in np.flatnonzero(~done):
            safe = safe | self._on_platform(i, k)
        saved = float(self._taken[done].sum()) + self._worth(i, time, safe)
        lost = sum(e["dollars"] for e in self.results["events"] if e["what"] in ("bump", "broken", "crushed") and e["time"] <= time)
        if saved <= 0:
            return 0.0
        won = self.results["outcome"] == "won" and i == self.record.count - 1
        thirds = min(saved / self.results["quota"], 1) + float(done.mean()) + won
        return round(100 * thirds / 3 * saved / (saved + lost), 1)

    # ---------------------------------------------------------------- the map

    def _draw_map(self) -> tuple[Image.Image, tuple[float, float, float]]:
        """The house from above, cut to its rooms, and where on the page it is: the page's pixels
        of the picture's left upper corner, and by how much the picture was scaled."""
        whole = Image.open(self.pictures / "empty.png").convert("RGB")
        cells = np.array(list(self.house.rooms), dtype=float) * ROOM
        corners = np.array([cells.min(axis=0) - ROOM / 2 - 0.15, cells.max(axis=0) + ROOM / 2 + 0.15])
        (x0, y1), (x1, y0) = in_above_view(corners, self.house, whole.size)
        x, y, wide, high = MAP
        scale = min((wide - 16) / (x1 - x0), (high - 16) / (y1 - y0))
        size = round((x1 - x0) * scale), round((y1 - y0) * scale)
        cut = whole.resize(size, Image.LANCZOS, box=(x0, y0, x1, y1))
        cut = np.asarray(cut, dtype=float)
        cut = Image.fromarray((MAP_LIGHT * (0.5 * cut + 0.5 * cut.mean(axis=2, keepdims=True))).astype(np.uint8))
        self._whole = whole.size
        left, top = round(x + (wide - size[0]) / 2), round(y + (high - size[1]) / 2)
        self._map_at = left, top
        self._map_spot = left - x0 * scale, top - y0 * scale, scale
        # Nothing but the rooms
        inside = Image.new("L", size, 0)
        draw = ImageDraw.Draw(inside)
        for room in self.house.rooms.values():
            half = ROOM / 2 + 0.03  # the walls, and nothing of the sky behind them
            a, b = self._on_map([room.middle + (-half, half), room.middle + (half, -half)]) - (left, top)
            draw.rectangle((*a, *b), fill=255)
        return Image.composite(cut, Image.new("RGB", size, PANEL), inside), self._map_spot

    def _on_the_floor(self) -> list[tuple[int, np.ndarray, tuple[int, int, int], str]]:
        """What else can move: its row, its outline from above, its colour, and the name of the monster if it is one."""
        foes = {body.name: peril.name for peril in self.perils if isinstance(peril, Foe) for body in peril.loose()}
        first = len(self.names) + 1 + len(self.house.buttons) + len(self.house.switches)
        colours, found = on_map(), []
        for k, body in enumerate(self.house.loose):
            colour = colours.get(body.name, RED if body.name in foes else STEEL)
            if colour:
                found.append((first + k, _outline(body.solids), colour, foes.get(body.name, "")))
        return found

    def _on_map(self, points) -> np.ndarray:
        left, top, scale = self._map_spot
        return in_above_view(points, self.house, self._whole) * scale + (left, top)

    def _floor(self, page, draw, i: int, time: float) -> None:
        """The map, with everything where it is now."""
        x, y, wide, high = MAP
        rows = self.rows
        draw.rectangle((x, y, x + wide, y + high), fill=PANEL)
        page.paste(self._map, self._map_at)
        draw.text((x + 12, y + 18), "MAP", font=font(15), fill=GREY, anchor="lm")
        metre = float(np.linalg.norm(np.diff(self._on_map([(0, 0), (1, 0)]), axis=0)))
        for number, cell in enumerate(self.house.exits):
            middle = self.house.rooms[cell].middle
            a, b = self._on_map([middle + (-PLATFORM, PLATFORM), middle + (PLATFORM, -PLATFORM)])
            stage = str(rows["stages"][i][number])
            draw.rectangle((*a, *b), outline={"waiting": RED, "done": GREEN}.get(stage, GOLD), width=3)
        now, signs = self.record.now(i), self._signs(i)
        for peril in self.perils:
            for points, colour, thick in peril.marks(now.get(peril.name, {})):
                draw.line([tuple(p) for p in self._on_map(points)], fill=colour, width=max(2, round(thick * metre)))
        # Where the robot has been
        step = max(1, round(0.5 / float(np.median(np.diff(self.record.times[: self.record.count])))))
        trail = self._on_map(rows["robot"][: i + 1 : step, :2].astype(float))
        if len(trail) > 1:
            draw.line([tuple(p) for p in trail], fill=(130, 205, 255, 150), width=2)
        # What there is to take
        held = int(rows["held"][i])
        poses = rows["poses"][i]
        places = self._on_map(poses[: len(self.names), :2].astype(float))
        for row, thing in enumerate(self.house.valuables):
            if thing.kind.bar and rows["worth"][i][row] > 0 and np.abs(poses[row][:2]).max() < 40:
                outline = Pose.of(poses[row].astype(float)).points_out(_outline(thing.kind.solids))
                draw.polygon([tuple(p) for p in self._on_map(outline)], fill=GOLD, outline=(40, 28, 6))
        for row, at in enumerate(places):
            if self.house.valuables[row].kind.bar is None and rows["worth"][i][row] > 0 and not rows["in_cart"][i][row] and row != held and np.abs(poses[row][:2]).max() < 40:
                r = 2.4 + 2.4 * float(rows["worth"][i][row]) / 4000
                draw.ellipse((at[0] - r, at[1] - r, at[0] + r, at[1] + r), fill=GOLD, outline=(40, 28, 6))
        # Where something broke
        for m in self.losses:
            if m.what in GONE and m.time <= time:
                (px, py), r = self._on_map([self.record.place(m.row, m.time - 0.02)[:2]])[0], 6
                for s in (1, -1):
                    draw.line((px - r, py - s * r, px + r, py + s * r), fill=RED, width=4)
        for row, outline, colour, foe in self._bodies:
            body = Pose.of(poses[row].astype(float))
            if foe:
                (px, py), r = self._on_map([body.at[:2]])[0], max(0.30 * metre, 8)
                draw.ellipse((px - r, py - r, px + r, py + r), fill=MOODS[signs[foe].mood] if foe in signs else RED, outline=(12, 14, 18), width=2)
            elif np.abs(body.at[:2]).max() < 40:
                draw.polygon([tuple(p) for p in self._on_map(body.points_out(outline))], fill=colour, outline=(20, 14, 12))
        cart = Pose.of(poses[len(self.names)].astype(float))
        outline = self._on_map(cart.points_out([(a, b, 0) for a, b in ((0.32, 0.25), (0.32, -0.25), (-0.45, -0.25), (-0.45, 0.25))]))
        draw.polygon([tuple(p) for p in outline], fill=(255, 205, 60), outline=(30, 24, 8))
        bx, by, turn = rows["robot"][i][:3].astype(float)
        (px, py), r = self._on_map([(bx, by)])[0], max(0.30 * metre, 6)
        draw.ellipse((px - r, py - r, px + r, py + r), fill=(250, 250, 250), outline=(232, 116, 59), width=2)
        nose = [(px + 1.9 * r * math.cos(turn + a) * k, py - 1.9 * r * math.sin(turn + a) * k) for a, k in ((0, 1), (0.62, 0.62), (-0.62, 0.62))]
        draw.polygon(nose, fill=(232, 116, 59))
        for name, middle, broad in self._halls:
            at = self._on_map([middle])[0]
            fits = [n for n in (12, 11, 10, 9) if draw.textlength(name, font=font(n)) < broad * metre - 6]
            letters, lines = font(fits[0] if fits else 9), [name] if fits else name.split()
            half = max(draw.textlength(line, font=letters) for line in lines) / 2 + 4
            draw.rounded_rectangle((at[0] - half, at[1] - 7, at[0] + half, at[1] + 7 + 10 * (len(lines) - 1)), 4, fill=(10, 12, 16, 170))
            for k, line in enumerate(lines):
                draw.text((at[0], at[1] + 10 * k), line, font=letters, fill=(235, 238, 242), anchor="mm")
        self._key(draw, x + 14, y + 48, i)
        self._note(draw, x + 14, y + high - 14)

    def _key(self, draw, x: float, y: float, i: int) -> None:
        """What is what on the map."""
        signs = self._signs(i)
        foes = [(name, "foe", MOODS[signs[name].mood]) for name in dict.fromkeys(foe for *_, foe in self._bodies if foe) if name in signs]
        lines = [("robot", "robot", WHITE), ("cart", "cart", WHITE), *foes, *key(), ("goods", "goods", GOLD), ("dock", "dock", RED)]
        for k, (words, shape, colour) in enumerate(lines):
            at = y + 23 * k
            if shape == "robot":
                draw.ellipse((x + 2, at - 6, x + 14, at + 6), fill=(250, 250, 250), outline=(232, 116, 59), width=2)
            elif shape == "cart":
                draw.rectangle((x + 1, at - 5, x + 15, at + 5), fill=(255, 205, 60), outline=(30, 24, 8))
            elif shape == "goods":
                draw.ellipse((x + 4, at - 4, x + 12, at + 4), fill=colour, outline=(40, 28, 6))
            elif shape == "dock":
                draw.rectangle((x + 2, at - 6, x + 14, at + 6), outline=colour, width=2)
            elif shape == "line":
                draw.line((x, at, x + 16, at), fill=colour, width=3)
            elif shape == "box":
                draw.rectangle((x + 1, at - 5, x + 15, at + 5), fill=colour, outline=(20, 14, 12))
            else:
                draw.ellipse((x + 1, at - 7, x + 15, at + 7), fill=colour, outline=(12, 14, 18), width=2)
            draw.text((x + 24, at), words, font=font(13, False), fill=(205, 211, 220), anchor="lm")

    def _note(self, draw, x: float, y: float) -> None:
        for k, line in enumerate(reversed(source(self.results))):
            draw.text((x, y - 16 * k), line, font=font(12, False), fill=GREY, anchor="lm")

    def _notes(self, draw, i: int, time: float) -> None:
        """What is in the cart, or what the last press has taken, and what was damaged."""
        x, y, wide, high = NOTES
        rows = self.rows
        draw.rectangle((x, y, x + wide, y + high), fill=PANEL)
        past = [m for m in self.losses if m.time <= time]
        losses = []
        for m in past:
            how = {"broken": "broken ", "fallen": "fell in "}.get(m.what, "")
            losses.append((f"{clock(m.time)} {self.names[m.row]}", f"{how}-{dollars(m.dollars)}", WHITE, RED))
        inside = np.flatnonzero(rows["in_cart"][i])
        taken = [e for e in self.results["events"] if e["what"] == "delivered" and e["time"] <= time]
        if len(inside) or not taken:
            title, colour = "IN THE CART", GREY
            goods = [(self.names[row], dollars(rows["worth"][i][row]), WHITE, GOLD) for row in inside]
        else:
            title, colour = "TAKEN BY THE PRESS", GREEN
            goods = [(self.names[int(e["row"])], dollars(e["dollars"]), WHITE, GOLD) for e in taken]
        room = 9  # lines for both
        below = min(len(losses), max(3, room - len(goods)))
        self._list(draw, x + 12, y + 17, wide - 24, title, goods, colour, room - below)
        if losses:
            self._list(draw, x + 12, y + high - 13 - 20 * below, wide - 24, "DAMAGE", losses, RED, below)

    def _list(self, draw, x: float, y: float, wide: float, title: str, lines, colour, room: int) -> None:
        """The newest lines are always there."""
        draw.text((x, y), title, font=font(14), fill=colour, anchor="lm")
        if len(lines) > room:
            lines = [(f"{len(lines) - room + 1} more", "", GREY, GREY), *lines[len(lines) - room + 1 :]]
        for k, (left, right, one, other) in enumerate(lines):
            at = y + 20 + 20 * k
            draw.text((x, at), left, font=font(14, False), fill=one, anchor="lm")
            draw.text((x + wide, at), right, font=font(14), fill=other, anchor="rm")

    # ---------------------------------------------------------------- the first and the last card

    def first_card(self) -> Image.Image:
        return self._card(self.moment(0), *first_words(self.record))

    def last_card(self) -> Image.Image:
        return self._card(self.moment(len(self.frames) - 1), *last_words(self.record))

    def _card(self, page: Image.Image, title: str, lines: list[str]) -> Image.Image:
        shade = Image.new("RGB", SIZE, GROUND)
        page = Image.blend(page, shade, 0.86)
        draw = ImageDraw.Draw(page)
        top = SIZE[1] / 2 - 46 * len(lines) / 2 - 50
        draw.text((SIZE[0] / 2, top), title, font=font(64), fill=GOLD, anchor="mm")
        for k, line in enumerate(lines):
            draw.text((SIZE[0] / 2, top + 96 + 48 * k), line, font=font(29, False), fill=WHITE, anchor="mm")
        return page


def halls(house, exits=()) -> list[tuple[str, np.ndarray, float]]:
    """The names of the rooms, where they are written on the map, and how many metres wide it is there.
    Rooms of one kind with no wall between them are one hall."""
    left, found = dict(house.rooms), []
    while left:
        group, next_to = [], [next(iter(left))]
        while next_to:
            cell = next_to.pop()
            if cell in left:
                room = left.pop(cell)
                group.append(cell)
                next_to += [room.doors[side] for side in room.open if house.rooms[room.doors[side]].kind == room.kind]
        far = max(j for _, j in group)
        row = [i for i, j in group if j == far]
        middle = ROOM * np.array([(min(row) + max(row)) / 2, far + 0.36])
        name = exits[house.exits.index(group[0])] if exits and group[0] in house.exits else house.rooms[group[0]].kind
        found.append((name, middle, ROOM * (max(row) - min(row) + 1)))
    return found


def _outline(solids) -> np.ndarray:
    """The outer edge of a body as seen from above, as points in its own frame."""
    corners = []
    for solid in solids:
        if isinstance(solid, Box):
            x, y = solid.half[:2]
            corners.append(np.array([(x, y, 0), (-x, y, 0), (-x, -y, 0), (x, -y, 0)]) @ turn_z(solid.yaw).T + solid.center)
        else:
            corners.append(np.asarray(solid[0], dtype=float))
    points = np.unique(np.round(np.vstack(corners)[:, :2], 4), axis=0)
    if len(points) > 2:
        points = points[ConvexHull(points).vertices]
    return np.column_stack([points, np.zeros(len(points))])


# ---------------------------------------------------------------- encoding


def _encode(job) -> str:
    """One stretch of the film, as a file of its own."""
    film, part, cards, target, ffmpeg, crf = job
    film = Film(*film)
    command = [ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % SIZE]
    command += ["-r", str(film.rate), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p"]
    command += ["-threads", "2", "-r", str(film.rate), str(target)]
    out = subprocess.Popen(command, stdin=subprocess.PIPE)
    if cards[0]:
        out.stdin.write(film.first_card().tobytes() * round(CARD_S * film.rate))
    for k in part:
        out.stdin.write(film.moment(k).tobytes())
    if cards[1]:
        out.stdin.write(film.last_card().tobytes() * round((CARD_S + 1.5) * film.rate))
    out.stdin.close()
    if out.wait():
        raise RuntimeError(f"ffmpeg failed on {target}")
    return str(target)


def main() -> None:
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("record", type=Path)
    options.add_argument("--cuts", type=Path, required=True)
    options.add_argument("--pictures", type=Path, required=True)
    options.add_argument("--out", type=Path, required=True)
    options.add_argument("--still", type=int, nargs="*", help="only these pictures and the two cards")
    options.add_argument("--workers", type=int, default=12)
    options.add_argument("--ffmpeg", default="ffmpeg")
    options.add_argument("--crf", type=int, default=24, help="the higher, the smaller the file and the coarser the film")
    chosen = options.parse_args()
    told = chosen.record, chosen.cuts, chosen.pictures
    if chosen.still is not None:
        film = Film(*told)
        chosen.out.mkdir(parents=True, exist_ok=True)
        for name, card in (("first", film.first_card), ("last", film.last_card)):
            try:
                card().save(chosen.out / f"{name}.png")
            except FileNotFoundError as missing:
                print("no card:", missing)
        for k in chosen.still:
            film.moment(k).save(chosen.out / f"still_{k:05d}.png")
        return
    count = len(json.loads(chosen.cuts.read_text())["frames"])
    parts = np.array_split(np.arange(count), chosen.workers)
    pieces = [chosen.out.with_name(f"{chosen.out.stem}_part{k:02d}.mp4") for k in range(len(parts))]
    jobs = [
        (told, part.tolist(), (k == 0, k == len(parts) - 1), piece, chosen.ffmpeg, chosen.crf)
        for k, (part, piece) in enumerate(zip(parts, pieces))
    ]
    with ProcessPoolExecutor(chosen.workers) as pool:
        list(pool.map(_encode, jobs))
    listing = chosen.out.with_suffix(".txt")
    listing.write_text("".join(f"file '{p.name}'\n" for p in pieces))
    command = [chosen.ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing)]
    subprocess.run([*command, "-c", "copy", "-movflags", "+faststart", str(chosen.out)], check=True)
    for piece in [*pieces, listing]:
        piece.unlink()
    print(f"{chosen.out}: {count} pictures")


if __name__ == "__main__":
    main()
