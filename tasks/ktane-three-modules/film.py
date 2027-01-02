"""Turns a recording into a video. It plays nothing again, and it is not part of the trials.

    # with Python 3.12 or later
    pip install -r env/requirements.txt pillow imageio imageio-ffmpeg && python look/get_assets.py
    python film.py results/rounds/win-0.npz --out downloads/win.mp4 --seconds 5   # try five seconds first
    python film.py results/rounds/win-0.npz --out downloads/win.mp4

The big picture shows the bomb as a player beside the robot sees it. The small one comes from the camera beside the hand. On top stand the numbers of the game: the goal, what the robot works
on now, the modules solved, the strikes, and the time left. On the left stands what the robot knows: first the sides of the bomb, and later its notes on Memory. The film stops before each decision and tells
what the manual asks for. All of this is painted over the picture, and not in the scene. Each picture fills the whole canvas and is made smaller afterwards, because MuJoCo on a Mac
opens a new window when the size changes. On a computer without a graphics card, G2S_SOFTWARE=1 draws on the processor.
"""

import argparse
from pathlib import Path

import numpy as np

from env import layout as lay
from env.manual import MEMORY, STAGES, STRIP, button_is_held, looks_back, wire_to_cut
from env.rules import MODULES, NUMBERS

WIDE, HIGH, RATE = 1280, 720, 30
SMALL = (480, 270)  # the picture of the robot's camera
LEFT, BAR = 10, 56
EYE, AT = (-0.02, -0.62, 0.66), (0.590, 0.020, 0.115)  # the place of the player's eye, and where it looks, in m
ROBOTS = {"panda": "Panda", "ur5e": "UR5e", "tidybot": "TidyBot"}
WHITE, RED, GREEN, GRAY, YELLOW = (255, 255, 255), (255, 60, 45), (80, 230, 100), (150, 150, 150), (255, 225, 120)
STOP_S = 4.0
ASKS = {"position": "press position {}", "label": "press the key with label {}", "position of": "press the position of stage {}", "label of": "press the label of stage {}"}


def row_at(film, now):
    """The last row of the recording that is not later than this moment."""
    return max(0, int(np.searchsorted(film["t"], now + 1e-3, side="right")) - 1)


def begins(film, what):
    """The moments at which the robot begins to do something."""
    doing = [str(film["actions"][k]) for k in film["doing"]]
    return [float(film["t"][i]) for i in range(len(doing)) if doing[i] == what and (i == 0 or doing[i - 1] != what)]


def presses(film, bomb):
    """Every key of Memory that counted: when, its stage, what Memory showed, the position, and whether it was right."""
    out, tries = [], 0
    for event in film["events"]:
        name = event["event"]
        if name.startswith("memory_stage_"):
            stage = int(name.split("_")[2])
            out.append({"t": event["t"], "stage": stage, "round": tries, "view": bomb["memory"][tries][stage - 1], "at": event["key"], "right": True})
        elif name == "strike" and event["module"] == "memory":
            if not out or out[-1]["t"] != event["t"]:
                out.append({"t": event["t"], "stage": event["stage"], "round": tries, "view": bomb["memory"][tries][event["stage"] - 1], "at": event["key"], "right": False, "answer": event["right"]})
                tries += 1
    return out


def sides_seen(plan):
    found = [(kind, what) for *_, kind, what in plan["sides"]]
    lit = [what[0] for kind, what in found if kind == "indicator" and what[1]]
    return next(what for kind, what in found if kind == "serial"), sum(what for kind, what in found if kind == "batteries"), lit


def lesson(press, notes, keeps_notes):
    """The lines that explain one key before it is pressed."""
    view, stage = press["view"], press["stage"]
    how, number = MEMORY[stage][view["display"]]
    lines = [f"MEMORY, stage {stage}: the display shows {view['display']}", f"Manual: {ASKS[how].format(number)}"]
    if not looks_back(view):
        return [*lines, f"That is position {press['at']}"]
    if keeps_notes:
        at, label = notes[number]
        return [*lines, f"Notes of stage {number}: " + (f"position {at}" if how == "position of" else f"label {label}"), f"So it is position {press['at']}"]
    return [*lines, "The robot kept no notes", f"It takes the key with the digit {view['display']}"]


def stops_of(film, plan):
    """Where the film stands still: (when, the lines to read meanwhile, the color of their box)."""
    bomb, events = plan["bomb"], film["events"]
    serial, batteries, lit = sides_seen(plan)
    out, blue, red = [], (18, 48, 88), (120, 18, 16)
    if grasp := begins(film, "grasping"):
        wire = wire_to_cut(bomb["wires"], serial)
        out.append((grasp[0], [f"WIRES: {len(bomb['wires'])} wires, serial number ends in {serial[-1]}", f"Manual: cut wire {wire} from the top, the {bomb['wires'][wire - 1]} one"], blue))
    for again in begins(film, "aiming")[1:]:  # a robot that aims once more has seen that the wire still holds
        out.append((again, ["WIRES: the wire still holds together", "So the robot cuts again. The clock runs on"], red))
    button, holding = bomb["button"], begins(film, "holding the button")
    held = button_is_held(button["color"], button["word"], batteries, lit)
    first = [t for t in begins(film, "pressing")][:1]
    if first:
        out.append((first[0], [f"BUTTON: {button['color']}, {button['word']}, {batteries} batteries" + (f", lit: {' '.join(lit)}" if lit else ""), "Manual: " + ("hold it until the strip lights up" if held else "press it and let go at once")], blue))
    if holding and held:
        strip = np.flatnonzero((film["shown"][:, 7] > 0) & (film["t"] >= holding[0]))
        if len(strip):
            color = list(STRIP)[film["shown"][strip[0], 7] - 1]
            out.append((float(film["t"][strip[0]]), [f"BUTTON: the strip is {color}", f"Manual: let go while the countdown shows a {STRIP[color]}"], blue))
    notes, keeps, lessons = {}, film["about"]["plan"] == "win", begins(film, "pressing")
    for press in presses(film, bomb):
        begin = [t for t in lessons if t < press["t"]]
        if film["about"]["plan"] != "all_keys":
            out.append((begin[-1], lesson(press, notes, keeps), blue))
        notes = {**notes, press["stage"]: (press["at"], press["view"]["labels"][press["at"] - 1])} if press["right"] else {}
        if not press["right"] and film["about"]["plan"] != "all_keys":
            out.append((press["t"] + 0.06, [f"Wrong key. It was position {press['answer']}", "A strike, and Memory begins again at stage 1"], red))
    for event in events:
        if event["event"] == "strike" and event["module"] != "memory":
            out.append((event["t"] + 0.06, [f"Strike: {event['reason']}"], red))
    last = float(film["t"][-1])
    return sorted((min(t, last), lines, color) for t, lines, color in out)


def text(draw, at, words, font, fill=WHITE, anchor="la"):
    draw.text(at, words, font=font, fill=fill, anchor=anchor)


def busy_with(film, row):
    """What the robot works on at this moment: the sides of the bomb, or one of the modules."""
    doing = [str(film["actions"][k]) for k in film["doing"][: row + 1]]
    if "grasping" not in doing:
        return "the sides" if "turning the bomb" in doing else "start"
    last = len(doing) - 1 - doing[::-1].index("placing") if "placing" in doing else None
    if last is None or last == row:
        return "Wires"
    if not film["shown"][row, 5]:
        return "Button"
    return "done" if film["shown"][row, 6] else f"Memory {min(int(film['shown'][row, 13]) + 1, STAGES)}/{STAGES}"


def bar(image, film, now, row, stopped=False):
    """The numbers of the game, at the top of the picture. Returns the pen."""
    from PIL import ImageDraw, ImageFont

    z = image.size[0] / WIDE
    draw, big, small, tiny = ImageDraw.Draw(image, "RGBA"), *(ImageFont.load_default(round(size * z)) for size in (30, 20, 16))
    put = lambda x, y, words, font, fill=WHITE, anchor="lm": text(draw, (x * z, y * z), words, font, fill, anchor)
    shown, about = film["shown"][row], film["about"]
    solved, strikes = int(shown[4:7].sum()), int(shown[3])
    draw.rectangle((0, 0, image.size[0], BAR * z), fill=(0, 0, 0, 190))
    put(14, 17, "GOAL  defuse the bomb", small)
    put(14, 41, f"NOW  {busy_with(film, row)}", small, YELLOW)
    put(300, 28, f"MODULES  {solved}/{len(MODULES)}", big, GREEN if solved else WHITE)
    put(560, 28, "STRIKES", big)
    for k in range(NUMBERS["strikes"][1]):
        x = 715 + 34 * k
        for low, high in ((19, 37), (37, 19)):
            draw.line(((x - 9) * z, low * z, (x + 9) * z, high * z), fill=RED if strikes > k else (80, 80, 80), width=round(5 * z))
    put(828, 28, f"TIME LEFT  {shown[0]}:{shown[1]}{shown[2]}", big, (255, 90, 70))
    put(WIDE - 12, 17, f"{ROBOTS[about['robot']]}, plan {about['plan']}" + (", rule off" if about["rules_off"] else ""), tiny, GRAY, "rm")
    put(WIDE - 12, 39, f"seed {about['seed']}, {now:.1f} s" + (", stopped" if stopped else f", {about['speed']:g}x" if "speed" in about else ""), tiny, GRAY, "rm")
    return draw


def caption(image, film, plan, now, row, stop=None):
    """Writes the numbers of the game and what the robot knows onto the picture."""
    from PIL import ImageFont

    draw, small, tiny = bar(image, film, now, row, bool(stop)), ImageFont.load_default(21), ImageFont.load_default(16)
    about, bomb = film["about"], plan["bomb"]
    # what the robot knows
    lines, serial_known = [("WHAT THE ROBOT KNOWS", YELLOW)], [e for e in begins(film, "turning the bomb") if e <= film["t"][row]]
    serial, batteries, lit = sides_seen(plan)
    if len(serial_known) >= 3:
        lines += [(f"serial number {serial}", WHITE), (f"batteries {batteries}, lit indicators: {' '.join(lit) or 'none'}", WHITE)]
    else:
        lines += [("serial number and batteries: on the sides", GRAY)]
    done = [press for press in presses(film, bomb) if press["t"] <= film["t"][row] + 1e-3]
    if about["plan"] == "win":
        lines += [(f"Memory {p['stage']}: position {p['at']}, label {p['view']['labels'][p['at'] - 1]}", WHITE) for p in done]
    elif done:
        lines += [("Memory: no notes", RED)]
    high = 14 + 27 * len(lines)
    draw.rectangle((LEFT, BAR + 10, LEFT + 430, BAR + 10 + high), fill=(0, 0, 0, 150))
    for k, (line, color) in enumerate(lines):
        text(draw, (LEFT + 12, BAR + 17 + 27 * k), line, small, color)
    if stop:
        top = HIGH - SMALL[1] - LEFT - 24 - 34 * len(stop[1]) - 8
        draw.rectangle((LEFT, top, LEFT + 530, top + 20 + 34 * len(stop[1])), fill=(*stop[2], 245))
        for k, line in enumerate(stop[1]):
            text(draw, (LEFT + 14, top + 10 + 34 * k), line, ImageFont.load_default(25))
    low = HIGH - SMALL[1] - LEFT
    draw.rectangle((LEFT - 2, low - 2, LEFT + SMALL[0] + 1, low + SMALL[1] + 1), outline=(235, 235, 235), width=2)
    draw.text((LEFT + 8, low + SMALL[1] - 26), "camera beside the hand", font=tiny, fill="white", stroke_width=2, stroke_fill="black")
    return image


def ending(film, image, past_s):
    """The last words. An explosion is a white flash that fades to black, as the game also hides it."""
    from PIL import Image, ImageDraw, ImageFont

    how = film["events"][-1]["event"]
    won = how == "bomb_defused"
    if how == "bomb_exploded":
        k = min(1.0, past_s / 0.8)
        cover = Image.new("RGB", image.size, (255, 240, 215) if past_s < 0.12 else (0, 0, 0))
        image = Image.blend(image, cover, 0.9 if past_s < 0.12 else 0.35 + 0.6 * k)
    draw = ImageDraw.Draw(image, "RGBA")
    words = {"bomb_defused": "BOMB DEFUSED", "robot_failed": "THE ROBOT FAILED"}.get(how, "THE BOMB EXPLODED")
    draw.rectangle((WIDE / 2 - 290, HIGH / 2 - 52, WIDE / 2 + 290, HIGH / 2 + 52), fill=(8, 60, 20, 225) if won else (70, 8, 6, 225))
    draw.text((WIDE / 2, HIGH / 2), words, font=ImageFont.load_default(54), fill="white", anchor="mm")
    return image


def frames(film, plan, draw_level, speed, seconds, hold_s=3.0, begin=0.0):
    """Yields the finished pictures. `draw_level(row, camera)` gives a picture of one row of the recording that fills the whole canvas."""
    from PIL import Image

    def both(row):
        image = Image.fromarray(draw_level(row, "player"))
        image.paste(Image.fromarray(draw_level(row, "robot/wrist")).resize(SMALL, Image.LANCZOS), (LEFT, HIGH - SMALL[1] - LEFT))
        return image

    film["about"]["speed"] = speed
    last = float(film["t"][-1])
    end = min(last, begin + seconds) if seconds else last
    stops = [stop for stop in stops_of(film, plan) if stop[0] >= begin]
    image = row = None
    for now in np.append(np.arange(begin, end, speed / RATE), end):
        if row != row_at(film, now):
            row = row_at(film, now)
            image = both(row)
        yield np.asarray(caption(image.copy(), film, plan, float(now), row))
        while stops and stops[0][0] <= now + 1e-3:
            held = np.asarray(caption(image.copy(), film, plan, float(now), row, stops.pop(0)))
            for _ in range(round(STOP_S * RATE)):
                yield held
    if end == last:
        plain = caption(image.copy(), film, plan, last, row)
        for k in range(round(hold_s * RATE)):
            yield np.asarray(ending(film, plain.copy(), k / RATE))


def main():
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("recording", type=Path)
    asked.add_argument("--out", type=Path, required=True)
    asked.add_argument("--speed", type=float, default=1.0)
    asked.add_argument("--seconds", type=float, help="how many seconds of the round")
    asked.add_argument("--begin", type=float, default=0.0, help="leave out the round before this second")
    asked.add_argument("--still", type=float, nargs="+", default=[], help="write a picture of each of these seconds in place of a video")
    asked.add_argument("--stop", type=int, nargs="+", default=[], help="write a picture of each of these stops, counted from 0, in place of a video")
    asked = asked.parse_args()

    from env import arms
    from env.recording import load
    from look.view import View, from_to

    film = load(asked.recording)
    if film["about"]["layout_version"] != lay.VERSION or film["about"]["robot"] != arms.this_robot().name:
        raise SystemExit("this recording was made with another version of the layouts, or with another robot")
    plan, player = lay.layout_of(film["about"]["seed"]), from_to(EYE, AT)
    asked.out.parent.mkdir(parents=True, exist_ok=True)
    with View(plan, WIDE, HIGH) as view:
        def draw_level(row, camera):
            return view.picture(film["qpos"][row], film["shown"][row], player if camera == "player" else camera)

        if asked.still or asked.stop:
            from PIL import Image

            wanted = [(second, 0, f"{second:g}") for second in asked.still] + [(stops_of(film, plan)[k][0], 1, f"stop{k}") for k in asked.stop]
            for second, skip, name in wanted:
                shown = frames(film, plan, draw_level, asked.speed, None, begin=second)
                picture = [next(shown) for _ in range(1 + skip)][-1]
                Image.fromarray(picture).save(asked.out if len(wanted) == 1 else asked.out.with_name(f"{asked.out.stem}-{name}{asked.out.suffix}"))
            return
        import imageio.v2 as imageio

        with imageio.get_writer(asked.out, fps=RATE, codec="libx264", quality=None, output_params=["-crf", "26", "-preset", "slow"], macro_block_size=2) as video:
            for at, picture in enumerate(frames(film, plan, draw_level, asked.speed, asked.seconds, begin=asked.begin)):
                video.append_data(picture)
                if at % 300 == 0:
                    print(f"{at / RATE:.0f} s of the video are done", flush=True)
        print(f"{asked.out}: {asked.out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
