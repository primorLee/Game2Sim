"""Turns a recording into a video. It plays nothing again, and it is not part of the trials.

    pip install -r env/requirements.txt pillow imageio imageio-ffmpeg && python look/get_textures.py
    python film.py results/rounds/win-300.npz --out downloads/win.mp4 --seconds 5   # try five seconds first
    python film.py results/rounds/win-300.npz --out downloads/win.mp4

The big picture shows the whole level from above and from one side. One small picture comes from the camera
that looks at the gate, and the other one from a camera of the robot that is at work. The score, the plan, the seed, the clock,
and the speed are written on top. On a computer without a graphics card, G2S_SOFTWARE=1 draws on the processor.
"""

import argparse
from pathlib import Path

import numpy as np

WIDE, HIGH, RATE = 1920, 1080, 30
INSET = (640, 360)
GATE_TOP, WORDS_TOP, ROBOT_TOP, LEFT = 70, 446, HIGH - INSET[1] - 12, 12  # the small pictures and the words stand where the big one shows only sand
EYE, AT, FOVY = (6.0, -2.0, 8.5), (0.5, -1.6, 0.3), 40.0  # m and degrees: from the right, the wall in the middle hides neither the gate nor a robot in it
WORDS = {
    "gem_lifted": "{robot} has a gem in its hand",
    "gem_collected": "{robot} collected a gem", "gem_lost": "{robot} lost a gem", "button_pressed": "{button} button pressed",
    "button_released": "{button} button released", "gate_open": "the gate is open", "gate_shut": "the gate is shut", "crossed": "{robot} is through the gate",
    "went_back": "{robot} went back", "docked": "{robot} is out", "left_exit": "{robot} left its exit", "gate_blocked": "{robot} blocks the closing gate: level lost",
    "partner_gem_taken": "{robot} took a gem of its partner: level lost", "gem_thrown": "a gem was thrown: level lost", "through_the_wall": "through the wall: level lost",
    "both_robots_are_out": "both robots are out: level completed", "nobody_can_open_the_gate": "no partner is left to hold the gate: level lost", "round_too_long": "stopped after 240 s",
}
# Where the film of the losing plan stops for a moment: seconds after an event, how long, and what to read meanwhile
STOPS = {"lose": (("crossed", 1.5, 4.0, "Mistake: {first} should hold the far button for {second}, but goes for its own gem."),
                  ("nobody_can_open_the_gate", 0.0, 5.0, "{first} is out, and the gate is shut: {second} has no partner to hold it open."))}
BUSY = ("grasping", "placing", "pressing", "blocking the gate")


def row_at(film, now):
    """The last row of the recording that is not later than this moment."""
    return max(0, int(np.searchsorted(film["t"], now + 1e-3, side="right")) - 1)


def watched(film, row, before):
    """The robot and the camera for the small picture: the one that handles something, and otherwise the same as before."""
    for robot, doing in zip(("red", "blue"), film["doing"][row]):
        if str(film["actions"][doing]) in BUSY:
            return robot, "wrist"
    out = [e["robot"] for e in film["events"] if e["event"] == "docked" and e["t"] <= film["t"][row] + 1e-3]
    return {"red": "blue", "blue": "red"}[before[0]] if before[0] in out and len(out) == 1 else before[0], "front"


def caption(picture, film, now, row, robot, camera, speed, lesson=None):
    """Writes the numbers and the small frame onto a picture."""
    from PIL import Image, ImageDraw, ImageFont

    image = Image.fromarray(picture)
    draw = ImageDraw.Draw(image, "RGBA")
    big, small = ImageFont.load_default(34), ImageFont.load_default(26)
    past = [e for e in film["events"] if e["t"] <= film["t"][row] + 1e-3]  # picture, score, and sub-goals come from the same row
    goals = past[-1]["sub_goals"] if past else 0
    about = film["about"]
    off = f", rule off: {', '.join(about['rules_off'])}" if about["rules_off"] else ""
    pace = "stopped" if lesson else f"speed {speed:g}x"
    draw.rectangle((0, 0, WIDE, 58), fill=(0, 0, 0, 170))
    draw.text((18, 9), f"plan {about['plan']}{off}   seed {about['seed']}   {now:5.1f} s   gems {int(film['score'][row])}/4   sub-goals {goals}/8   {pace}", font=big, fill="white")
    recent = [e for e in past if now - e["t"] < 4.0][-3:]
    for at, event in enumerate(recent):
        words = WORDS[event["event"]].format(**{k: str(v) for k, v in event.items()})
        top = WORDS_TOP + 42 * at
        draw.rectangle((LEFT, top, LEFT + 24 + draw.textlength(words, font=small), top + 40), fill=(0, 0, 0, 170))
        draw.text((LEFT + 12, top + 4), words, font=small, fill="white")
    if lesson:
        wide = draw.textlength(lesson, font=big)
        draw.rectangle((WIDE - wide - 48, HIGH - 76, WIDE, HIGH - 12), fill=(150, 20, 10, 235))
        draw.text((WIDE - wide - 24, HIGH - 64), lesson, font=big, fill="white")
    for top, words, colour in ((GATE_TOP, "at the gate", (235, 235, 235)), (ROBOT_TOP, f"{robot} robot, {camera} camera", {"red": (220, 60, 40), "blue": (40, 110, 225)}[robot])):
        draw.rectangle((LEFT - 3, top - 3, LEFT + INSET[0] + 2, top + INSET[1] + 2), outline=colour, width=3)
        draw.text((LEFT + 8, top + 4), words, font=small, fill="white", stroke_width=2, stroke_fill="black")
    return np.asarray(image)


def frames(film, draw_level, speed, seconds, hold_s=2.5, begin=0.0):
    """Yields the finished pictures. `draw_level(row, camera, size)` renders one camera in the state of one row of the recording."""
    who, last = ("red", "front"), float(film["t"][-1])
    end = min(last, begin + seconds) if seconds else last
    times = np.arange(begin, end, speed / RATE)
    times = np.concatenate([times, np.full(0 if end < last else round(hold_s * RATE), last)])
    stops, first = [], next((e["robot"] for e in film["events"] if e["event"] == "crossed"), None)
    for name, after, long, words in STOPS.get(film["about"]["plan"], ()) if first and not film["about"]["rules_off"] else ():
        second = {"red": "blue", "blue": "red"}[first]
        words = words.format(first=first, second=second)
        stops += [(e["t"] + after, long, words[0].upper() + words[1:]) for e in film["events"] if e["event"] == name][:1]
    stops = [stop for stop in stops if stop[0] >= begin]
    for now in times:
        row = row_at(film, now)
        who = watched(film, row, who)
        picture = draw_level(row, "level", (WIDE, HIGH))
        for top, camera in ((GATE_TOP, "gate"), (ROBOT_TOP, "/".join(who))):
            picture[top:top + INSET[1], LEFT:LEFT + INSET[0]] = draw_level(row, camera, INSET)
        yield caption(picture.copy(), film, float(now), row, *who, speed)
        while stops and stops[0][0] <= now + 1e-3 + (now >= last):
            _, long, words = stops.pop(0)
            still = caption(picture, film, float(now), row, *who, speed, words)
            for _ in range(round(long * RATE)):
                yield still


def main():
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("recording", type=Path)
    asked.add_argument("--out", type=Path, required=True)
    asked.add_argument("--speed", type=float, default=1.0)
    asked.add_argument("--seconds", type=float, help="how many seconds of the round")
    asked.add_argument("--begin", type=float, default=0.0, help="leave out the round before this second")
    asked.add_argument("--still", type=float, help="write one picture of this second in place of a video")
    asked = asked.parse_args()

    from env import layout as lay
    from env.recording import load
    from look.view import View, from_to

    film = load(asked.recording)
    if film["about"]["layout_version"] != lay.VERSION:
        raise SystemExit("this recording was made with another version of the layouts")
    view = View(lay.layout_of(film["about"]["seed"]), WIDE, HIGH)
    view.model.vis.global_.fovy = FOVY
    above = from_to(EYE, AT)
    draw_level = lambda row, camera, size: view.picture(film["qpos"][row], above if camera == "level" else camera, size)

    asked.out.parent.mkdir(parents=True, exist_ok=True)
    if asked.still is not None:
        from PIL import Image

        Image.fromarray(next(frames(film, draw_level, asked.speed, None, begin=asked.still))).save(asked.out)
        return
    import imageio.v2 as imageio

    with imageio.get_writer(asked.out, fps=RATE, codec="libx264", quality=None, output_params=["-crf", "27", "-preset", "slow"], macro_block_size=2) as video:
        for at, picture in enumerate(frames(film, draw_level, asked.speed, asked.seconds, begin=asked.begin)):
            video.append_data(picture)
            if at % 300 == 0:
                print(f"{at / RATE:.0f} s of the video are done", flush=True)
    print(f"{asked.out}: {asked.out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
