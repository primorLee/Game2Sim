"""Draws the four pictures that show the task, from a recorded round.

    python look/stills.py recordings/win-300.npz --out downloads/stills

1_scene.jpg, 2_close.jpg, 3_work.jpg, and 4_eyes.jpg, where the camera under the ceiling is on the left and the one at the wrist on the
right, both at the same moment: one at which the camera at the wrist sees all that is printed on the passport and on the second paper. A bar on top of each picture shows the numbers of the game at that moment: the clock, the credits of the 50, and the citations. It is painted
over the picture, as in the video. Each one stays below 600 KB. --more also draws the pictures that we did not choose.

--search first draws small pictures under 27 mixtures of sun, sky, and lamps, takes the one in which the room and the view through the
window both have a good brightness, and puts the best six side by side into light.jpg. --light 1,0.5,1.3 takes a mixture of your own.

All pictures of one process have one size, and the small ones are made from large ones. It stops as soon as a picture brings another window
than the first one had, see look/view.py.
"""

import argparse
import itertools
import math
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from env import layout as lay
from env.recording import load
from film import TOP, numbers

WIDE, HIGH, MOST_BYTES = 1920, 1080, 600_000
FOUR = {"1_scene": ("scene",), "2_close": ("close",), "3_work": ("lift",), "4_eyes": ("eyes_desk", "eyes_wrist")}


def moments(film, plan):
    """Picks the last traveller whose permit has the wrong number, or else one with any other flaw on the second paper, and the rows of the round that show what the robot does with the papers."""
    looked = [e["traveller"] - 1 for e in film["events"] if e["event"] == "paper_uncovered"]
    done = {e["traveller"] - 1 for e in film["events"] if e["event"] in ("judged_right", "citation")}
    flaws = {i: plan["travellers"][i]["flaw"] for i in looked if i in done}
    turn = next((i for wish in ("permit_number", "permit_name", "permit_expired", "old_ticket") for i, flaw in reversed(flaws.items()) if flaw == wish), next(iter(flaws)))
    t, actions = film["t"], list(film["actions"])
    mine = lambda event: next(e["t"] for e in film["events"] if e["event"] == event and e.get("traveller") == turn + 1)
    row = lambda second: int(np.clip(np.searchsorted(t, second), 0, len(t) - 1))
    doing = lambda word, begin: next(i for i in range(row(begin), len(t)) if actions[film["doing"][i]] == word)
    uncovered = mine("paper_uncovered")
    reading = doing("reading", uncovered - 0.5)
    last = next(i for i in range(reading, len(t)) if actions[film["doing"][i]] != "reading") - 2
    return {"turn": turn, "arrived": row(mine("papers_arrive") + 0.05), "lifted": doing("lifting", mine("papers_arrive")) + 9, "side by side": reading + 2, "read": last, "stamped": row(mine("stamped") + 0.05)}


def both_seen(film, plan, when):
    """A row at which everything can be read at once while the second paper lies open: the camera at the wrist sees every printed place of both papers, and the one under
    the ceiling every one of the passport. The middle of the longest stretch of such rows, or of rows at which the camera at the wrist alone sees both. It asks the rays of env/world.py and looks at no picture."""
    import mujoco

    from env.rules import Game
    from env.world import World

    level, rows, worth = World(plan, Game(plan["travellers"])), range(when["side by side"] - 20, when["read"] + 60), []
    for row in rows:
        level.data.qpos[:] = film["qpos"][row]
        mujoco.mj_forward(level.model, level.data)
        both = all(level.sees("robot/wrist", paper) == 1.0 for paper in ("passport", "paper"))
        worth.append(2 if both and level.sees("desk", "passport") == 1.0 else 1 if both else 0)
    if not max(worth):
        raise SystemExit("the camera at the wrist never sees both papers as a whole")
    long, _, first = max((len(run), -at, at) for at, worthy, run in runs(worth) if worthy == max(worth))
    return rows[first + long // 2]


def runs(numbers):
    """Where each stretch of equal numbers begins, the number, and the stretch."""
    at = 0
    for number, run in itertools.groupby(numbers):
        run = list(run)
        yield at, number, run
        at += len(run)


def cameras(when):
    """name: row, and either the name of a camera of the level or the places of an eye and of what it looks at."""
    x = lay.DOC_X
    return {
        "scene": (when["stamped"], ((-0.95, 0.92, 0.95), (0.55, -0.10, 0.17))), "close": (when["read"], ((0.26, 0.095, 0.23), (x - 0.01, 0.090, 0.012))),
        "lift": (when["lifted"], ((0.16, 0.36, 0.26), (x, 0.01, 0.06))), "eyes_desk": (when["both"], "desk"), "eyes_wrist": (when["both"], "robot/wrist"),
        "more_stamp": (when["stamped"], ((0.18, 0.36, 0.30), (x, -0.03, 0.06))), "more_front": (when["lifted"], ((-1.05, 0.10, 0.95), (0.60, 0.0, 0.15))), "more_ceiling": (when["side by side"], "desk"),
    }


def window_in(eye, at, wide, high):
    """The pixels behind which the glass of the window lies, as a picture of 0 and 255."""
    from PIL import Image, ImageDraw

    from look.booth import WINDOW

    back = np.subtract(eye, at) / np.linalg.norm(np.subtract(eye, at))
    right = np.cross((0, 0, 1), back)
    right /= np.linalg.norm(right)
    up, scale, corners = np.cross(back, right), high / 2 / math.tan(math.radians(45) / 2), []
    for y, z in ((WINDOW[0], lay.SLOT_HIGH), (WINDOW[1], lay.SLOT_HIGH), (WINDOW[1], WINDOW[2]), (WINDOW[0], WINDOW[2])):
        way = np.subtract((lay.GLASS_X, y, z), eye)
        far = -way @ back
        corners.append((wide / 2 + scale * (way @ right) / far, high / 2 - scale * (way @ up) / far))
    mask = Image.new("L", (wide, high), 0)
    ImageDraw.Draw(mask).polygon(corners, fill=255)
    return np.asarray(mask) > 0


def search(view, film, when, out):
    """Tries mixtures of light on a small picture of the whole scene. The room should have a mean brightness near 100 of 255, and the window one near 150."""
    from PIL import Image, ImageDraw

    from look.view import from_to, shrunk

    row, (eye, at) = cameras(when)["scene"]
    window, found = window_in(eye, at, 640, 360), []
    for sun, sky, lamps in itertools.product((0.6, 1.0, 1.6), (0.5, 1.0, 2.0), (0.7, 1.0, 1.3)):
        view.light = {"sun": sun, "sky light": sky, "lamps": lamps}
        picture = shrunk(view.picture(film["qpos"][row], from_to(eye, at), when["turn"], film["marks"][row], film["events"], float(film["t"][row]), film["about"]["pace"]), WIDE // 640)
        gray = picture.mean(axis=2)
        room, outside, lost = gray[~window].mean(), gray[window].mean(), (gray > 225).mean() + (gray < 6).mean()  # above 225, the white case of the robot loses its shape
        worth = -abs(math.log(max(room, 1) / 100)) - 0.7 * abs(math.log(max(outside, 1) / 150)) - 2.0 * lost - 0.05 * math.log(sky)  # the light of the sky passes through walls, so less of it looks better
        found.append((worth, (sun, sky, lamps), picture))
        print(f"light {sun},{sky},{lamps}: room {room:.0f}, window {outside:.0f}, lost {100 * lost:.1f} %, worth {worth:.2f}", flush=True)
    found.sort(key=lambda one: -one[0])
    sheet = Image.new("RGB", (1920, 720))
    for i, (_, light, picture) in enumerate(found[:6]):
        small = Image.fromarray(picture)
        ImageDraw.Draw(small).text((8, 8), ",".join(map(str, light)), fill=(255, 255, 0), font_size=20, stroke_width=2, stroke_fill=(0, 0, 0))
        sheet.paste(small, (640 * (i % 3), 360 * (i // 3)))
    sheet.save(out / "light.jpg", quality=85)
    return found[0][1]


def trial(view, film, when, uncounted):
    """Draws two pictures and tells how many windows there are after each. The view itself stops if the second one brought another window."""
    from look import windows
    from look.view import from_to

    for i, name in enumerate(("scene", "close")):
        row, where = cameras(when)[name]
        view.picture(film["qpos"][row], from_to(*where), when["turn"], film["marks"][row], film["events"], float(film["t"][row]), film["about"]["pace"])
        now = windows.count()
        print(f"windows after picture {i + 1}: {now}", flush=True)
    if now is None and sys.platform == "darwin" and not uncounted:
        raise SystemExit("STOPPED: the windows cannot be counted here. Look whether the computer has become slow, and add --uncounted to go on")


def main():
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("recording", type=Path)
    asked.add_argument("--out", type=Path, default=Path("downloads/stills"))
    asked.add_argument("--more", action="store_true")
    asked.add_argument("--search", action="store_true")
    asked.add_argument("--uncounted", action="store_true", help="go on although the windows cannot be counted")
    asked.add_argument("--light", type=lambda text: tuple(map(float, text.split(","))), default=(1.0, 1.0, 1.0))
    asked = asked.parse_args()
    from PIL import Image, ImageDraw

    from look import windows
    from look.view import View, from_to

    film = load(asked.recording)
    plan = lay.layout_of(film["about"]["seed"])
    when = moments(film, plan)
    when["both"] = both_seen(film, plan, when)
    asked.out.mkdir(parents=True, exist_ok=True)
    drawn = {}
    with View(plan, WIDE, HIGH, [when["turn"]]) as view:
        trial(view, film, when, asked.uncounted)
        light = search(view, film, when, asked.out) if asked.search else asked.light
        view.light = dict(zip(("sun", "sky light", "lamps"), light))
        print("light", ",".join(map(str, light)), flush=True)
        for name, (row, camera) in cameras(when).items():
            if name.startswith("more") and not asked.more:
                continue
            begin = time.time()
            drawn[name] = Image.fromarray(view.picture(film["qpos"][row], camera if isinstance(camera, str) else from_to(*camera), when["turn"], film["marks"][row], film["events"], float(film["t"][row]), film["about"]["pace"]))
            print(f"{name}: second {film['t'][row]:.2f} of the round, drawn in {time.time() - begin:.1f} s, mean brightness {np.asarray(drawn[name]).mean():.0f}, windows: {windows.count()}", flush=True)
    for name, parts in {**FOUR, **{k: (k,) for k in drawn if k.startswith("more")}}.items():
        picture = drawn[parts[0]]
        if len(parts) == 2:
            picture = Image.new("RGB", (WIDE, TOP + HIGH // 2))  # the bar stands above these two, because a model sees the whole of them
            for i, part in enumerate(parts):
                picture.paste(drawn[part].resize((WIDE // 2, HIGH // 2), Image.LANCZOS), (i * WIDE // 2, TOP))
        last = cameras(when)[parts[-1]][0]
        numbers(ImageDraw.Draw(picture), film, last, float(film["t"][last]))
        for quality in range(92, 40, -4):
            picture.save(asked.out / f"{name}.jpg", quality=quality, optimize=True, subsampling=0)
            if (asked.out / f"{name}.jpg").stat().st_size < MOST_BYTES:
                break


if __name__ == "__main__":
    main()
