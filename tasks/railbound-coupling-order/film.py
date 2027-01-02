"""Turns a recording into a video. It plays nothing again, and it is not part of the trials.

    # with Python 3.12 or later
    pip install -r env/requirements.txt pillow imageio imageio-ffmpeg && python look/get_assets.py
    python film.py results/rounds/win-300.npz --out downloads/win.mp4 --seconds 5   # try five seconds first
    python film.py results/rounds/win-300.npz --out downloads/win.mp4

The big picture is the view of a player who stands at the table. The small one comes from the robot's own cameras: from the one beside the hand while
the robot builds, and from the one above the board once the cars run. The plan, the seed, the clock, the score, and the speed are written on top. On
the left stands how long the way of each car is on the track that lies there. The film stops before the lever is pulled, draws the three ways into
the picture from above, and tells who will be first. It stops once more where a round is lost. All of this is painted over the picture, and not in
the scene. Each picture fills the whole canvas and is made smaller afterwards, because MuJoCo on a Mac opens a new window when the size changes. On a
computer without a graphics card, G2S_SOFTWARE=1 draws on the processor.
"""

import argparse
import math
from pathlib import Path

import numpy as np

from env import layout as lay
from env.track import COLUMNS, after, joins, order_of, ways

WIDE, HIGH, RATE = 1920, 1080, 30
SMALL = (720, 405)  # the picture of the robot's camera
LEFT, BAR = 14, 58
EYE, AT = (1.02, -0.86, 0.62), (0.34, -0.03, 0.05)  # the place of the player's eye, and where it looks, in m
DARK = (15, 15, 20)
COLORS = {1: (255, 95, 85), 2: (95, 165, 255), 3: (255, 200, 60)}  # as the cars, but brighter
STOP_S = 7.0
GOALS = 2 * lay.CARS + 2


def row_at(film, now):
    """The last row of the recording that is not later than this moment."""
    return max(0, int(np.searchsorted(film["t"], now + 1e-3, side="right")) - 1)


def track_at(film, now):
    """The track that lies on the board at this moment, as a map from cells to (piece, turn)."""
    layout = {}
    for event in film["events"]:
        if event["t"] > now + 1e-3:
            break
        if event["event"] == "piece_laid":
            layout[tuple(event["cell"])] = event["piece"], event["turn"]
        elif event["event"] == "piece_lifted":
            layout.pop(tuple(event["cell"]), None)
    return layout


def lengths_at(film, plan, now):
    """The way of each car on this track in cm, up to the end of the board. None for a car that is not linked yet."""
    return [None if way is None else 100 * lay.PITCH * way for way in ways(track_at(film, now), plan["starts"], plan["exit_row"])]


def line_of(layout, start, exit_row, aside=0.0):
    """The way of a car as points on the table, moved to the left of the way by `aside` m, up to the track of the station."""
    cell, heading = tuple(start[:2]), start[2]
    face = lambda quarters: (math.cos(lay.heading_of(quarters)), math.sin(lay.heading_of(quarters)))
    points, half = [], lay.PITCH / 2

    def add(x, y, quarters):
        dx, dy = face(quarters)
        points.append((x - aside * dy, y + aside * dx))

    add(*lay.cell_at(*cell), heading)
    cell = after(cell, heading)
    while cell != (COLUMNS, exit_row):
        (x, y), leaves = lay.cell_at(*cell), joins(*layout[cell])[heading]
        (a, b), (c, d) = face(heading), face(leaves)
        if leaves == heading:
            add(x - half * a, y - half * b, heading)
        else:  # a quarter of a circle around the corner between the two sides
            for k in range(7):
                s, turn = math.radians(15 * k), (leaves - heading + 1) % 4 - 1
                add(x + half * (-a + c + a * math.sin(s) - c * math.cos(s)), y + half * (-b + d + b * math.sin(s) - d * math.cos(s)), heading + turn * k / 6)
        cell, heading = after(cell, leaves), leaves
    x, y = lay.cell_at(*cell)
    add(x - half * face(heading)[0], y - half * face(heading)[1], heading)
    return points


def arrival(film):
    """The cars that reached the engine, in this order, also the one that came at the wrong time."""
    return [e["car"] for e in film["events"] if e["event"] in ("coupled", "wrong_coupling_order")]


def stops_of(film, plan):
    """Where the film stands still: (when, the lines to read meanwhile, whether the ways are drawn, whether it is a loss)."""
    about, out = film["about"], []
    asks = {"win": ["This plan compares the ways. It looks for the", "smallest track on which car 1 has the shortest", "way, then car 2, then car 3."],
            "lose": ["This plan looks for the smallest track that", "links every car. It does not ask who will", "be first."]}.get(about["plan"])
    if asks:
        out.append((0.0, ["Cars 1, 2, 3 have to couple in this order.", "All start together and run equally fast.", *asks], False, False))
    go = next((e["t"] for e in film["events"] if e["event"] == "dispatched"), None)
    if go is not None:
        before = max(0.0, go - 0.06)
        ways_cm = lengths_at(film, plan, before)
        if None not in ways_cm:
            order = [k + 1 for k in order_of(ways_cm)]
            right = order == sorted(order)
            out.append((before, ["The shortest way is there first. On this", f"track the cars arrive as {order[0]}, {order[1]}, {order[2]}.", "That is the right order." if right else f"Car 1 has to be first, and it is car {order[0]}."], True, False))
    last = film["events"][-1]
    if last["event"] == "wrong_coupling_order":
        out.append((last["t"], [f"Car {last['car']} is at the engine first." if last["wanted"] == 1 else f"Now car {last['car']} arrives.", f"Car {last['wanted']} belongs there. The round is lost."], False, True))
    elif last["event"] != "train_complete":
        out.append((last["t"], [f"The round ends: {last['event'].replace('_', ' ')}."], False, True))
    return out


def pixel(view, camera, place):
    """Where a camera of the level sees a place in the state that was drawn last, in parts of the picture from the upper left corner."""
    camera = view.model.camera(camera).id
    x, y, z = view.data.cam_xmat[camera].reshape(3, 3).T @ (np.array(place) - view.data.cam_xpos[camera])
    slope = math.tan(math.radians(view.model.cam_fovy[camera]) / 2)
    return (x / -z / slope * HIGH / WIDE + 1) / 2, (1 - y / -z / slope) / 2


def caption(image, film, plan, now, row, speed, stop=None, above=False):
    """Writes the numbers and the ways onto the picture."""
    from PIL import ImageDraw, ImageFont

    draw = ImageDraw.Draw(image, "RGBA")
    big, small = ImageFont.load_default(32), ImageFont.load_default(27)
    about, shown = film["about"], float(film["t"][row])
    past = [e for e in film["events"] if e["t"] <= shown + 1e-3]  # picture, score, and sub-goals come from the same row
    goals, score = (past[-1]["sub_goals"], past[-1]["score"]) if past else (0, 0)
    off = f", rule off: {', '.join(about['rules_off'])}" if about["rules_off"] else ""
    draw.rectangle((0, 0, WIDE, BAR), fill=(0, 0, 0, 175))
    draw.text((18, 9), f"plan {about['plan']}{off}    seed {about['seed']}    {now:5.1f} s    score {score}    sub-goals {goals}/{GOALS}    {'stopped' if stop else f'speed {speed:g}x'}", font=big, fill="white")
    # the way of each car on the track that lies there
    top, there = BAR + LEFT, [e["car"] for e in past if e["event"] in ("coupled", "wrong_coupling_order")]
    draw.rectangle((LEFT, top, LEFT + SMALL[0], top + 54 + 40 * lay.CARS), fill=(0, 0, 0, 165))
    draw.text((LEFT + 14, top + 8), "Ways to the edge of the board, as the track lies now", font=small, fill=(235, 235, 235))
    for car, far in enumerate(lengths_at(film, plan, shown), 1):
        words = f"car {car}    " + ("not linked yet" if far is None else f"{far:.0f} cm") + (f"    arrived as number {there.index(car) + 1}" if car in there else "")
        draw.text((LEFT + 14, top + 10 + 40 * car), words, font=small, fill=COLORS[car])
    top += 54 + 40 * lay.CARS + LEFT
    lines = stop[1] if stop else ["The train is complete: round won"] if past and past[-1]["event"] == "train_complete" else []
    if lines:
        draw.rectangle((LEFT, top, LEFT + SMALL[0], top + 22 + 46 * len(lines)), fill=(110, 20, 20, 255) if stop and stop[3] else (20, 50, 90, 255))
        for at, line in enumerate(lines):
            draw.text((LEFT + 14, top + 10 + 46 * at), line, font=big, fill="white")
    low = HIGH - SMALL[1] - LEFT
    draw.rectangle((LEFT - 2, low - 2, LEFT + SMALL[0] + 1, low + SMALL[1] + 1), outline=(235, 235, 235), width=2)
    draw.text((LEFT + 8, HIGH - LEFT - 36), "camera above the board" if above else "camera beside the hand", font=small, fill="white", stroke_width=2, stroke_fill="black")
    return image


def frames(film, plan, draw_level, lines_of, speed, seconds, hold_s=3.0, begin=0.0):
    """Yields the finished pictures. `draw_level(row, camera)` gives a picture of one row of the recording that fills the whole canvas, and
    `lines_of(now)` the way of each car in the picture from above, in parts of this picture."""
    from PIL import Image, ImageDraw

    last = float(film["t"][-1])
    end = min(last, begin + seconds) if seconds else last
    times = np.arange(begin, end, speed / RATE)
    times = np.concatenate([times, np.full(0 if end < last else round(hold_s * RATE), last)])
    stops = [stop for stop in stops_of(film, plan) if stop[0] >= begin]
    from_above = lambda row: Image.fromarray(draw_level(row, "above")).resize(SMALL, Image.LANCZOS)
    for now in times:
        row = row_at(film, now)
        image, above = Image.fromarray(draw_level(row, "player")), bool(film["running"][row])
        hand = from_above(row) if above else Image.fromarray(draw_level(row, "robot/wrist")).resize(SMALL, Image.LANCZOS)
        while stops and stops[0][0] <= now + 1e-3:
            stop = stops.pop(0)
            marked, held = hand, image.copy()
            if stop[2] and not above:
                marked = from_above(row)
            if stop[2]:
                draw = ImageDraw.Draw(marked)
                for car, line in lines_of(now):
                    line = [(x * SMALL[0], y * SMALL[1]) for x, y in line]
                    draw.line(line, fill=DARK, width=7, joint="curve")
                    draw.line(line, fill=COLORS[car], width=4, joint="curve")
            held.paste(marked, (LEFT, HIGH - SMALL[1] - LEFT))
            held = np.asarray(caption(held, film, plan, float(now), row, speed, stop, above or stop[2]))
            for _ in range(round(STOP_S * RATE)):
                yield held
        image.paste(hand, (LEFT, HIGH - SMALL[1] - LEFT))
        yield np.asarray(caption(image, film, plan, float(now), row, speed, None, above))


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

    from env.recording import load
    from look.view import View, from_to

    film = load(asked.recording)
    if film["about"]["layout_version"] != lay.VERSION:
        raise SystemExit("this recording was made with another version of the layouts")
    plan = lay.layout_of(film["about"]["seed"])
    player = from_to(EYE, AT)

    def draw_level(row, camera):
        return view.picture(film["qpos"][row], player if camera == "player" else camera)

    def lines_of(now):
        layout = track_at(film, now)
        return [(car, [pixel(view, "above", (x, y, lay.TOP + 0.02)) for x, y in line_of(layout, start, plan["exit_row"], 0.007 * (car - 2))]) for car, start in enumerate(plan["starts"], 1)]

    asked.out.parent.mkdir(parents=True, exist_ok=True)
    with View(plan, WIDE, HIGH) as view:
        if asked.still or asked.stop:
            from PIL import Image

            stops = stops_of(film, plan)
            wanted = [(second, False, f"{second:g}") for second in asked.still] + [(stops[k][0], True, f"stop{k}") for k in asked.stop]
            for second, stopped, name in wanted:
                shown = frames(film, plan, draw_level, lines_of, asked.speed, None, begin=second)
                skip = 0 if stopped else sum(round(STOP_S * RATE) for stop in stops if abs(stop[0] - second) < 2e-3)
                picture = [next(shown) for _ in range(1 + skip)][-1]
                Image.fromarray(picture).save(asked.out if len(wanted) == 1 else asked.out.with_name(f"{asked.out.stem}-{name}{asked.out.suffix}"))
            return
        import imageio.v2 as imageio

        with imageio.get_writer(asked.out, fps=RATE, codec="libx264", quality=None, output_params=["-crf", "27", "-preset", "slow"], macro_block_size=2) as video:
            for at, picture in enumerate(frames(film, plan, draw_level, lines_of, asked.speed, asked.seconds, begin=asked.begin)):
                video.append_data(picture)
                if at % 300 == 0:
                    print(f"{at / RATE:.0f} s of the video are done", flush=True)
        print(f"{asked.out}: {asked.out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
