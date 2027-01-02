"""Turns a recording into a video. It plays nothing again, and it is not part of the trials.

    # with Python 3.12 or later
    pip install -r env/requirements.txt pillow imageio imageio-ffmpeg && python look/get_assets.py
    python film.py results/rounds/win-113.npz --out downloads/win.mp4 --seconds 5   # try five seconds first
    python film.py results/rounds/win-113.npz --out downloads/win.mp4

The big picture is the view of a player who stands at the end of the station. While the robot builds, it shows the board, the tray, and the hand. Before
the lever is pulled, it comes nearer, until the board and the station fill the height, and then it follows the last car to the engine. So all three
cars and the engine stay in sight from the start to the end. The small picture comes from the robot's own cameras: from the one beside the hand while
the robot builds, and from the one above the board once the cars run. The plan, the seed, the clock, the score, and the speed are written on top. All
other boxes stand on the right, over the empty part of the table: how long the way of each car is on the track that lies there, the words of a stop,
and the small picture. tests/test_sight.py checks that no box covers a car, the engine, the board, or the hand. The film stops before the lever is
pulled, draws the three ways into the picture from above, and tells who will be first. It stops once more where a round is lost, and before a hand touches a car. All of this is
painted over the picture, and not in the scene. Each picture fills the whole canvas and is made smaller afterwards, because MuJoCo on a Mac opens a new window when the size changes. On a
computer without a graphics card, G2S_SOFTWARE=1 draws on the processor.
"""

import argparse
import math
from pathlib import Path

import numpy as np

from env import layout as lay
from env.rules import NUMBERS
from env.track import COLUMNS, after, joins, order_of

WIDE, HIGH, RATE = 1920, 1080, 30
SMALL = (720, 405)  # the picture of the robot's camera
GAP, BAR = 14, 58
SIDE = WIDE - GAP - SMALL[0]  # the boxes stand to the right of this
# the place of the player's eye in m, and how far it looks to the right of +y and down, in degrees: while the robot builds, when the cars start, and when the last car comes into the station
SHOTS = np.array([(0.832, -1.116, 0.666, -5.5, 31.3), (0.807, -0.789, 0.500, -5.6, 44.2), (0.596, -0.670, 0.300, -3.6, 52.4)])
NEAR_ROBOT = np.array([SHOTS[0], (0.694, -0.764, 0.610, -4.7, 49.6), (0.595, -0.695, 0.246, -2.1, 48.1)])  # the same for level 1-13A, where the station stands one row nearer to the robot
NEARER_S, AHEAD_S = 2.5, 0.06  # so long the eye takes to come nearer, and so long before the start the film stops
ARRIVED = -0.34  # y of the last car from which on the eye comes no nearer
FIELD = 45.0  # degrees from the lower to the upper edge
DARK = (15, 15, 20)
COLORS = {1: (255, 95, 85), 2: (95, 165, 255), 3: (255, 200, 60)}  # as the cars, but brighter
STOP_S = 7.0
BEFORE_TOUCH = 0.5  # the film stops here on the way from the last piece to the car that is touched, before the fingers are around this car
TAG = (62, 20)  # a stop before the start shows the number of each car once more, so many pixels beside it, and half as large as this. On the roofs it is only 12 to 16 pixels wide from so far away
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
    return [None if way is None else 100 * lay.PITCH * way for way in lay.ways_of(plan, track_at(film, now))]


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
            "lose": ["This plan looks for the smallest track that", "links every car. It does not ask who will", "be first."],
            "swap_cars": ["This plan lays the smallest track, and then", "wants to carry the cars to other places, so", "that car 1 has the shortest way."]}.get(about["plan"])
    if asks:
        out.append((0.0, ["Cars 1, 2, 3 have to couple in this order.", "All start together and run equally fast.", *asks], False, False))
    go = next((e["t"] for e in film["events"] if e["event"] == "dispatched"), None)
    if go is not None:
        before = max(0.0, go - AHEAD_S)
        ways_cm = lengths_at(film, plan, before)
        if None not in ways_cm:
            order = [k + 1 for k in order_of(ways_cm)]
            right = order == sorted(order)
            out.append((before, ["The shortest way is there first. On this", f"track the cars arrive as {order[0]}, {order[1]}, {order[2]}.", "That is the right order." if right else f"Car 1 has to be first, and it is car {order[0]}."], True, False))
    last = film["events"][-1]
    if last["event"] == "car_touched" and go is None:
        placed = max((e["t"] for e in film["events"] if e["event"] == "piece_laid"), default=0.0)
        out.append((placed + BEFORE_TOUCH * (last["t"] - placed), ["The track is done. Now the robot reaches", f"for car {last['car']}, to carry it to another place.", "But no hand may touch a car."], False, False))
    if last["event"] == "wrong_coupling_order":
        out.append((last["t"], [f"Car {last['car']} is at the engine first." if last["wanted"] == 1 else f"Now car {last['car']} arrives.", f"Car {last['wanted']} belongs there. The round is lost."], False, True))
    elif last["event"] != "train_complete":
        out.append((last["t"], [f"The round ends: {last['event'].replace('_', ' ')}."], False, True))
    return out


def smooth(x):
    return np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def eyes_of(film, cars, station_x):
    """The eye in every row, as in SHOTS. `cars` holds x, y, z of each car in each row.

    After the start, the eye goes on as the last car does. It counts where this car will still be later, so it never comes too near too early."""
    t, go = film["t"], next((e["t"] for e in film["events"] if e["event"] == "dispatched"), None)
    shots = (NEAR_ROBOT if station_x < 0.33 else SHOTS).copy()
    if go is None:
        return np.repeat(shots[:1], len(t), 0)
    shots[2, 0] += station_x - 0.455  # the station stands where the seed wants it
    last = np.maximum.accumulate(cars[::-1, :, 1].max(1))[::-1]
    begin = last[row_at(film, go)]
    far = np.where(t < go, 0.0, np.clip((begin - last) / (begin - ARRIVED), 0, 1))
    far = np.array([far[row_at(film, now - 1.0) : k + 1].mean() for k, now in enumerate(t)])  # the mean of the last second, so that the eye does not jerk
    near = smooth((t - (go - AHEAD_S - NEARER_S)) / NEARER_S)
    return shots[0] + near[:, None] * (shots[1] - shots[0]) + far[:, None] * (shots[2] - shots[1])


def looks(eye):
    """The place of an eye, and where it looks, as a way of 1 m."""
    pan, tilt = np.radians(eye[3:])
    return np.array(eye[:3]), np.array([math.sin(pan) * math.cos(tilt), math.cos(pan) * math.cos(tilt), -math.sin(tilt)])


def on_screen(eye, places):
    """Where an eye sees these places, in pixels of the big picture."""
    (place, ahead), pan = looks(eye), math.radians(eye[3])
    right = np.array([math.cos(pan), -math.sin(pan), 0.0])
    away = np.subtract(places, place)
    far, scale = away @ ahead, HIGH / 2 / math.tan(math.radians(FIELD) / 2)
    return np.stack([WIDE / 2 + scale * (away @ right) / far, HIGH / 2 - scale * (away @ np.cross(right, ahead)) / far], -1)


def boxes(lines):
    """What is painted over the big picture, as (left, top, right, bottom) in pixels: the bar, the display of the game, the ways, the words, and the small picture."""
    top = BAR + GAP
    words = top + 54 + 40 * lay.CARS + GAP
    low = HIGH - SMALL[1] - GAP
    return [(0, 0, WIDE, BAR), (SIDE, low - GAP - 120, SIDE + SMALL[0], low - GAP), (SIDE, top, SIDE + SMALL[0], words - GAP), *([(SIDE, words, SIDE + SMALL[0], words + 22 + 46 * len(lines))] if lines else []), (SIDE - 2, low - 2, SIDE + SMALL[0] + 1, low + SMALL[1] + 1)]


def tags(image, places):
    """Writes the number of each car beside it, in its color. `places` holds the middle of each roof in pixels."""
    from PIL import ImageDraw, ImageFont

    draw = ImageDraw.Draw(image)
    for car, (x, y) in places:
        middle, half = x + TAG[0], TAG[1]
        draw.line((x, y, middle, y), fill=DARK, width=7)
        draw.line((x, y, middle, y), fill=COLORS[car], width=3)
        draw.rounded_rectangle((middle - half, y - half, middle + half, y + half), 7, fill=COLORS[car], outline=DARK, width=2)
        draw.text((middle, y), str(car), font=ImageFont.load_default(32), fill=DARK, anchor="mm")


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
    lines = stop[1] if stop else ["The train is complete: round won"] if past and past[-1]["event"] == "train_complete" else []
    bar, sign, table, *words, small_one = boxes(lines)
    draw.rectangle(bar, fill=(0, 0, 0, 175))
    draw.text((18, 9), f"plan {about['plan']}{off}    seed {about['seed']}    {now:5.1f} s    score {score}    sub-goals {goals}/{GOALS}    {'stopped' if stop else f'speed {speed:g}x'}", font=big, fill="white")
    # what the game itself shows, drawn by us: the name of the level, the pieces that are left, and the order
    left = plan["most"] - len(track_at(film, shown))
    draw.rounded_rectangle(sign, 16, fill=(24, 40, 92, 255), outline=(235, 235, 235), width=3)
    x, y = sign[:2]
    draw.text((x + 20, y + 16), f"LEVEL {plan['level']}" if plan["level"] else f"BOARD {about['seed']}", font=big, fill="white")
    draw.text((x + 20, y + 70), "Couple", font=small, fill="white")
    for car in COLORS:
        draw.rectangle((x + 76 + 46 * car, y + 68, x + 114 + 46 * car, y + 102), fill=COLORS[car])
        draw.text((x + 95 + 46 * car, y + 85), str(car), font=small, fill=DARK, anchor="mm")
    draw.text((x + 262, y + 70), "in order", font=small, fill="white")
    draw.text((x + 468, y + 60), str(left), font=ImageFont.load_default(76), fill="white" if left >= 0 else COLORS[1], anchor="rm")
    draw.text((x + 484, y + 24), "pieces of track left", font=small, fill="white")
    draw.text((x + 484, y + 62), f"{max(0, math.ceil(NUMBERS['longest_round'][1] - shown))} s left", font=small, fill=(200, 210, 240))
    # the way of each car on the track that lies there
    there = [e["car"] for e in past if e["event"] in ("coupled", "wrong_coupling_order")]
    draw.rectangle(table, fill=(0, 0, 0, 190))
    draw.text((table[0] + 14, table[1] + 8), "Ways to the edge of the board, as the track lies now", font=small, fill=(235, 235, 235))
    for car, far in enumerate(lengths_at(film, plan, shown), 1):
        said = f"car {car}    " + ("not linked yet" if far is None else f"{far:.0f} cm") + (f"    arrived as number {there.index(car) + 1}" if car in there else "")
        draw.text((table[0] + 14, table[1] + 10 + 40 * car), said, font=small, fill=COLORS[car])
    for box in words:
        draw.rectangle(box, fill=(110, 20, 20, 255) if stop and stop[3] else (20, 50, 90, 255))
        for at, line in enumerate(lines):
            draw.text((box[0] + 14, box[1] + 10 + 46 * at), line, font=big, fill="white")
    draw.rectangle(small_one, outline=(235, 235, 235), width=2)
    draw.text((SIDE + 8, HIGH - GAP - 36), "camera above the board" if above else "camera beside the hand", font=small, fill="white", stroke_width=2, stroke_fill="black")
    return image


def frames(film, plan, draw_level, lines_of, speed, seconds, hold_s=3.0, begin=0.0, roofs_of=None):
    """Yields the finished pictures. `draw_level(row, camera)` gives a picture of one row of the recording that fills the whole canvas, and
    `lines_of(now)` the way of each car in the picture from above, in parts of this picture. `roofs_of(row)` gives each car and the pixels of its roof."""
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
            elif roofs_of and not above:
                tags(held, roofs_of(row))
            held.paste(marked, (SIDE, HIGH - SMALL[1] - GAP))
            held = np.asarray(caption(held, film, plan, float(now), row, speed, stop, above or stop[2]))
            for _ in range(round(STOP_S * RATE)):
                yield held
        image.paste(hand, (SIDE, HIGH - SMALL[1] - GAP))
        yield np.asarray(caption(image, film, plan, float(now), row, speed, None, above))


def main():
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("recording", type=Path)
    asked.add_argument("--out", type=Path, required=True)
    asked.add_argument("--speed", type=float, default=1.0)
    asked.add_argument("--seconds", type=float, help="how many seconds of the round")
    asked.add_argument("--begin", type=float, default=0.0, help="leave out the round before this second")
    asked.add_argument("--still", type=float, nargs="+", default=[], help="write a picture of each of these seconds in place of a video. A number that is too large means the end")
    asked.add_argument("--stop", type=int, nargs="+", default=[], help="write a picture of each of these stops, counted from 0, in place of a video")
    asked = asked.parse_args()

    from env.recording import load
    from look.view import View, from_to

    film = load(asked.recording)
    if film["about"]["layout_version"] != lay.VERSION:
        raise SystemExit("this recording was made with another version of the layouts")
    plan = lay.layout_of(film["about"]["seed"])

    def draw_level(row, camera):
        if camera == "player":
            place, ahead = looks(eyes[row])
            camera = from_to(place, place + ahead)
        return view.picture(film["qpos"][row], camera)

    def lines_of(now):
        layout = lay.whole(plan, track_at(film, now))
        return [(car, [pixel(view, "above", (x, y, lay.TOP + 0.02)) for x, y in line_of(layout, start, plan["exit_row"], 0.007 * (car - 2))]) for car, start in enumerate(plan["starts"], 1)]

    asked.out.parent.mkdir(parents=True, exist_ok=True)
    with View(plan, WIDE, HIGH) as view:
        cars = np.stack([film["qpos"][:, at : at + 3] for at in (view.model.joint(f"car {k}").qposadr[0] for k in range(1, lay.CARS + 1))], 1)
        eyes = eyes_of(film, cars, lay.cell_at(0, plan["exit_row"])[0])
        roofs_of = lambda row: list(enumerate(on_screen(eyes[row], cars[row] + (0, 0, lay.CAR[2])).tolist(), 1))
        if asked.still or asked.stop:
            from PIL import Image

            stops = stops_of(film, plan)
            wanted = [(min(second, float(film["t"][-1])), False, f"{second:g}" if second < film["t"][-1] else "end") for second in asked.still] + [(stops[k][0], True, f"stop{k}") for k in asked.stop]
            for second, stopped, name in wanted:
                shown = frames(film, plan, draw_level, lines_of, asked.speed, None, begin=second, roofs_of=roofs_of)
                skip = 0 if stopped else sum(round(STOP_S * RATE) for stop in stops if abs(stop[0] - second) < 2e-3)
                picture = [next(shown) for _ in range(1 + skip)][-1]
                Image.fromarray(picture).save(asked.out if len(wanted) == 1 else asked.out.with_name(f"{asked.out.stem}-{name}{asked.out.suffix}"))
            return
        import imageio.v2 as imageio

        with imageio.get_writer(asked.out, fps=RATE, codec="libx264", quality=None, output_params=["-crf", "27", "-preset", "slow"], macro_block_size=2) as video:
            for at, picture in enumerate(frames(film, plan, draw_level, lines_of, asked.speed, asked.seconds, begin=asked.begin, roofs_of=roofs_of)):
                video.append_data(picture)
                if at % 300 == 0:
                    print(f"{at / RATE:.0f} s of the video are done", flush=True)
        print(f"{asked.out}: {asked.out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
