"""Turns a recording into a video. It plays nothing again, and it is not part of the trials.

    # with Python 3.12 or later
    pip install -r env/requirements.txt pillow imageio imageio-ffmpeg mujoco-studio==4.2.0 && python look/get_assets.py
    python film.py recordings/win-300.npz --out downloads/win.mp4 --speed 2 --seconds 5   # try five seconds first
    python film.py recordings/win-300.npz --out downloads/win.mp4 --speed 2

The big picture shows the booth from where the inspector sits. The two small ones are what the robot sees: the camera under the ceiling above, and
the one at its wrist below. The clock of the day, the credits with the goal, the citations, the plan, the seed, and the speed stand on top. The lower
band says what happened, how each traveller was judged, and in large letters what stands on the two papers. The second paper stays hidden there until
it lies open on the desk. The film stops for a moment when a second paper was read that decides something, and at the first three citations. It ends
with the sheet of the day. All of this is painted over the picture, and not in the scene.
On a computer without a graphics card, G2S_SOFTWARE=1 draws on the processor.
"""

import argparse
from pathlib import Path

import numpy as np

from env import layout as lay
from env.papers import HOME, TODAY, wrong_with_paper, wrong_with_passport
from env.rules import NEEDED, NUMBERS

WIDE, HIGH, RATE = 1920, 1080, 30
BIG, SMALL, TOP = (1280, 720), (640, 360), 60  # every camera fills a canvas of the size BIG, and two of the pictures are made smaller. look/view.py says why
BAND = TOP + BIG[1]
PLAYER = (-0.58, 0.60, 0.88), (0.60, 0.00, 0.26)  # the eye of the inspector, behind and above the robot, and the place they look at
GREEN, RED, WHITE, GRAY, DARK = (70, 205, 105), (255, 92, 80), (255, 255, 255), (165, 170, 178), (24, 27, 33)
WORDS = {
    "called": "the horn calls the next one", "papers_arrive": "papers arrive", "paper_uncovered": "the second paper lies open", "passport_back": "the passport lies on it again", "stamped": "{color} stamp on the visa page",
    "stamp_missed": "{color} stamp beside the visa page", "papers_refused": "papers come back: {reason}", "judged_right": "traveller {traveller}: judged right", "citation": "traveller {traveller}: CITATION",
    "booth_closes": "18:00, nobody more is called", "day_over": "the day is over", "day_cut_off": "stopped: the last one took too long", "robot_failed": "stopped: the robot could not finish a movement",
}
SAYS = {"passport_expired": "the passport has expired", "passport_city": "the city does not belong to the country", "passport_unknown": "the rule book knows no such country",
        "permit_expired": "the permit has expired", "permit_number": "the number on the permit is another one", "permit_name": "the name on the permit is another one",
        "old_ticket": "a ticket is no longer enough", "card_name": "the name on the ID card is another one", "card_born": "the birth date on the ID card is another one"}
ONLY_VIEWERS = "red marks are shown to viewers only, not to the policy"
TITLES = {"permit": "ENTRY PERMIT", "card": "ID CARD", "ticket": "ENTRY TICKET"}


def row_at(film, now):
    """The last row of the recording that is not later than this moment."""
    return max(0, int(np.searchsorted(film["t"], now + 1e-3, side="right")) - 1)


def readings(film):
    """When the robot has finished reading a second paper: (second, number of the traveller from 0)."""
    actions = list(film["actions"])
    if "reading" not in actions:
        return []
    reads = np.append(film["doing"] == actions.index("reading"), False)
    return [(float(film["t"][i]), int(film["turn"][i])) for i in np.flatnonzero(reads[:-1] & ~reads[1:])]


def stops_of(film, plan):
    """Where the film stands still: (when, for how long, the lines to read meanwhile)."""
    stops, told, today = [], set(), TODAY.isoformat()
    for when, turn in readings(film):
        traveller = plan["travellers"][turn]
        wrong = wrong_with_paper(traveller["passport"], traveller["paper"], today)
        if bool(wrong) in told:
            continue  # one wrong paper and one good one are enough
        told.add(bool(wrong))
        if wrong:
            stops.append((when, 6.0, ["The passport looks right. Only the paper", "below it shows that something is wrong:", SAYS[wrong[0]] + ".", "So this traveller gets a red stamp."]))
        else:
            stops.append((when, 5.0, ["The two papers agree, and nothing", "has expired.", "So this traveller gets a green stamp."]))
    lifted = {turn for _, turn in readings(film)}
    for event in [e for e in film["events"] if e["event"] == "citation"][:3]:
        turn = event["traveller"] - 1
        traveller = plan["travellers"][turn]
        wrong = wrong_with_passport(traveller["passport"], today) + wrong_with_paper(traveller["passport"], traveller["paper"], today)
        lines = [f"Citation: traveller {turn + 1} got in, but", SAYS[wrong[0]] + "."] if wrong else [f"Citation: the papers of traveller {turn + 1}", "were in order."]
        lines.append(f"It costs {event['costs']} credits." if event["costs"] else "The first two of a day are warnings.")
        stops.append((event["t"], 5.0, lines + (["The robot never lifted the passport."] if turn not in lifted else [])))
    return sorted(stops)


def numbers(draw, film, row, now, more=""):
    """The numbers of the game in a bar on top: the clock of the day, the credits with the goal, and the citations. A model gets the same ones from look() in interface.py."""
    from PIL import ImageFont

    big, past = ImageFont.load_default(34), [e for e in film["events"] if e["t"] <= film["t"][row] + 1e-3]
    opens, closes, pace = NUMBERS["opens"][1], NUMBERS["closes"][1], film["about"]["pace"]
    hour = min(closes, opens + (closes - opens) * now / (pace * NUMBERS["day"][1]))
    cited, score, x = sum(e["event"] == "citation" for e in past), int(film["score"][row]), 16
    draw.rectangle((0, 0, WIDE, TOP), fill=DARK)
    for words, color in ((f"DAY 4  {int(hour):02d}:{int(60 * (hour % 1)):02d}", WHITE), (f"credits {score} of {NEEDED}", GREEN if score >= NEEDED else WHITE), (f"citations {cited}", RED if cited else WHITE), (more, GRAY)):
        draw.text((x, 9), words, font=big, fill=color)
        x += draw.textlength(words, font=big) + 46


def caption(image, film, plan, now, row, speed, lesson=()):
    """Writes the numbers, the state of the shift, and the text of the papers around the pictures."""
    from PIL import ImageDraw, ImageFont

    draw = ImageDraw.Draw(image)
    big, middle, small = ImageFont.load_default(34), ImageFont.load_default(29), ImageFont.load_default(21)
    past = [e for e in film["events"] if e["t"] <= film["t"][row] + 1e-3]
    about = film["about"]
    off = f", rule off: {', '.join(about['rules_off'])}" if about["rules_off"] else ""
    numbers(draw, film, row, now, f"plan {about['plan']}{off}, seed {about['seed']}, {now:.0f} s, " + ("stopped" if lesson else f"speed {speed:g}x"))
    for at, words in (((8, TOP + 4), "robot sees: camera under the ceiling"), ((8, TOP + SMALL[1] + 4), "robot sees: camera at the wrist")):
        draw.text(at, words, font=small, fill=WHITE, stroke_width=2, stroke_fill=(0, 0, 0))
    draw.line((0, TOP + SMALL[1], SMALL[0], TOP + SMALL[1]), fill=DARK, width=4)
    draw.line((SMALL[0], TOP, SMALL[0], BAND), fill=DARK, width=4)
    draw.rectangle((0, BAND, WIDE, HIGH), fill=DARK)

    # how each traveller was judged
    verdicts = {e["traveller"]: e["event"] for e in past if e["event"] in ("judged_right", "citation")}
    score = int(film["score"][row])
    over = any(e["event"] in ("day_over", "day_cut_off", "robot_failed") for e in past)
    turn = int(film["turn"][row])
    for k in range(1, 21):
        x, said = 16 + 31 * (k - 1), verdicts.get(k)
        draw.rounded_rectangle((x, BAND + 16, x + 28, BAND + 66), radius=5, fill={"judged_right": (26, 92, 48), "citation": (140, 32, 28)}.get(said, (50, 54, 62)), outline=WHITE if k == turn + 1 and not over else None, width=2)
        draw.text((x + 14, BAND + 41), str(k), font=small, fill=WHITE, anchor="mm")
    if over and not lesson:
        lesson = sheet_of(past, score)
    if lesson:
        draw.rectangle((10, BAND + 84, 630, HIGH - 10), fill=(24, 60, 108))
        for k, line in enumerate(lesson):
            draw.text((24, BAND + 92 + 44 * k), line, font=middle, fill=WHITE)
    else:
        lines = [WORDS[e["event"]].format(**{"traveller": 0, "color": "", "reason": "", "costs": 0, **e}) for e in past if e["event"] in WORDS and now - e["t"] < 12.0]
        for k, line in enumerate(lines[-4:]):
            draw.text((20, BAND + 90 + 46 * k), line, font=middle, fill=WHITE if k == len(lines[-4:]) - 1 else GRAY)

    # the two papers. Nobody but the viewer gets this: a policy is never told what is wrong, see World.read() and interface.py
    draw.text((1280, HIGH - 17), ONLY_VIEWERS, font=small, fill=GRAY, anchor="mm")
    shown, late = turn, False
    if lesson and past and past[-1]["event"] in ("citation", "day_over"):
        shown = max([e["traveller"] for e in past if e["event"] == "citation"], default=turn) - 1
        late = past[-1]["event"] == "day_over" and any(e["event"] == "citation" for e in past)  # then it is not the last traveller of the day, and the title says so
    shown = min(shown, len(plan["travellers"]) - 1)
    mine = [e for e in past if e.get("traveller") == shown + 1]
    here = any(e["event"] == "papers_arrive" for e in mine)
    open_ = any(e["event"] == "paper_uncovered" for e in mine)
    gone = any(e["event"] in ("judged_right", "citation") for e in mine)
    traveller = plan["travellers"][shown]
    passport, paper_2, today = traveller["passport"], traveller["paper"], TODAY.isoformat()
    wrong = wrong_with_passport(passport, today) + wrong_with_paper(passport, paper_2, today)
    for x, title, paper, seen in ((652, f"PASSPORT of traveller {shown + 1}{', the last mistake' if late else ''}", passport, here), (1290, TITLES[paper_2["kind"]] if open_ or gone else "SECOND PAPER", paper_2, open_ or gone)):
        draw.rounded_rectangle((x, BAND + 14, x + 616, HIGH - 34), radius=10, outline=(90, 96, 106), width=2)
        draw.text((x + 18, BAND + 22), title + (", nobody looked at it" if seen and paper is paper_2 and not open_ else ""), font=small, fill=GRAY)
        if not seen:
            draw.text((x + 308, BAND + 160), "on the way" if not here else "hidden below the passport", font=middle, fill=GRAY, anchor="mm")
            continue
        kind = "passport" if paper is passport else paper["kind"]
        fields = {"passport": ("number", "city", "name", "born", "expires"), "permit": ("name", "number", "expires"), "card": ("name", "born"), "ticket": ("name", "expires")}[kind]
        step = 42 if len(fields) == 5 else 52
        for k, name in enumerate(fields):
            text = f"{paper['city']}, {paper['country']}" if name == "city" else paper[name]
            fault = f"{kind}_{'expired' if name == 'expires' else name}" in wrong or (name == "city" and "passport_unknown" in wrong) or (kind == "ticket" and name == "expires")
            draw.text((x + 18, BAND + 62 + step * k), {"expires": "valid on" if kind == "ticket" else "valid until", "number": "passport no."}.get(name, name), font=small, fill=GRAY)
            draw.text((x + 168, BAND + 54 + step * k), text, font=big, fill=RED if fault else WHITE)
        if paper is passport:
            about_it = [*([] if late else [f"today is {today}"]), *(["a citizen"] if passport["country"] == HOME else [])]  # with the longer title, there is no room for the date
            draw.text((x + 598, BAND + 22), ", ".join(about_it), font=small, fill=GRAY, anchor="ra")
    return image


def sheet_of(past, score):
    """The sheet at the end of the day."""
    fines = sum(e.get("costs", 0) for e in past if e["event"] == "citation")
    return [f"End of day 4.  Pay {score + fines}, penalties -{fines}", "Rent -%d, food -%d, heat -%d" % tuple(NUMBERS[name][1] for name in ("rent", "food", "heat")),
            f"Left: {score - NEEDED}", "The robot failed, and the day ends here." if past[-1]["event"] == "robot_failed" else "The day has paid for itself." if score >= NEEDED else "Not enough to live on. The day is lost."]


def frames(film, plan, draw_level, speed, seconds, hold_s=6.0, begin=0.0):
    """Yields the finished pictures. `draw_level(row, camera)` renders one camera, as large as BIG, in the state of one row of the recording."""
    from PIL import Image

    last = float(film["t"][-1])
    end = min(last, begin + seconds) if seconds else last
    times = np.arange(begin, end, speed / RATE)
    times = np.concatenate([times, np.full(0 if end < last else round(hold_s * RATE), last)])
    stops = [stop for stop in stops_of(film, plan) if stop[0] >= begin]
    for now in times:
        row = row_at(film, now)
        bare = Image.new("RGB", (WIDE, HIGH), DARK)
        bare.paste(Image.fromarray(draw_level(row, "player")), (SMALL[0], TOP))
        for k, camera in enumerate(("desk", "robot/wrist")):
            bare.paste(Image.fromarray(draw_level(row, camera)).reduce(2), (0, TOP + k * SMALL[1]))
        yield np.asarray(caption(bare.copy(), film, plan, float(now), row, speed))
        while stops and stops[0][0] <= now + 1e-3 + (now >= last):
            _, long, lesson = stops.pop(0)
            still = np.asarray(caption(bare.copy(), film, plan, float(now), row, speed, lesson))
            for _ in range(round(long * RATE)):
                yield still


def main():
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("recording", type=Path)
    asked.add_argument("--out", type=Path, required=True)
    asked.add_argument("--speed", type=float, default=1.0)
    asked.add_argument("--seconds", type=float, help="how many seconds of the round")
    asked.add_argument("--begin", type=float, default=0.0, help="leave out the round before this second")
    asked.add_argument("--crf", type=int, default=26, help="how much the video is pressed together, fewer is better and larger")
    asked.add_argument("--still", type=float, nargs="+", default=[], help="write a picture of each of these seconds in place of a video")
    asked = asked.parse_args()

    from env.recording import load
    from look.view import View, from_to

    film = load(asked.recording)
    if film["about"]["layout_version"] != lay.VERSION:
        raise SystemExit("this recording was made with another version of the layouts")
    plan = lay.layout_of(film["about"]["seed"])
    asked.out.parent.mkdir(parents=True, exist_ok=True)
    with View(plan, *BIG) as view:
        def draw_level(row, camera):
            turn = min(int(film["turn"][row]), len(plan["travellers"]) - 1)
            return view.picture(film["qpos"][row], from_to(*PLAYER) if camera == "player" else camera, turn, film["marks"][row], film["events"], float(film["t"][row]), film["about"]["pace"])

        if asked.still:
            from PIL import Image

            for second in asked.still:
                picture = next(frames(film, plan, draw_level, asked.speed, None, begin=second))
                Image.fromarray(picture).save(asked.out if len(asked.still) == 1 else asked.out.with_name(f"{asked.out.stem}-{second:g}{asked.out.suffix}"))
            return
        import imageio.v2 as imageio

        with imageio.get_writer(asked.out, fps=RATE, codec="libx264", quality=None, output_params=["-crf", str(asked.crf), "-preset", "slow"], macro_block_size=2) as video:
            for at, picture in enumerate(frames(film, plan, draw_level, asked.speed, asked.seconds, begin=asked.begin)):
                video.append_data(picture)
                if at % 300 == 0:
                    print(f"{at / RATE:.0f} s of the video are done", flush=True)
    print(f"{asked.out}: {asked.out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
