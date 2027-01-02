"""Legible, state-driven captions. No replacement scene art or synthetic camera feed."""

from pairview.frame import ACCENT, BAD, MINT, PALE, WHITE, pair, panel, write
from pairview.timing import need

SIZE = (1600, 900)
INSET = (1220, 678, 352, 198)
NAME = {"stretch": "Stretch 3", "panda": "Franka Panda", "xarm": "xArm 7"}
LINE = "#c89b5f"
COPPER = "#a18967"
COOL = "#75d7ce"


def gauge(d, h, story):
    from env.layout import PORTIONS
    from env.rules import RECIPES

    background = (10, 22, 24, 234)
    panel(d, (24, 24, 433, 279), background, LINE)
    # Five independent exposure meters, with the amber / green boundary
    # at the instant each type becomes edible.
    write(d, 43, 52, story.GOAL, 24, WHITE, "title", limit=293)
    write(d, 412, 53, "HEAT", 16, ACCENT, "bold", "rm")
    d.line((44, 76, 412, 76), fill="#706145", width=1)
    for i, n in enumerate(PORTIONS):
        y = 99 + i * 38
        when, end = RECIPES[n[0]]
        value = h["heat"][n]
        burned = h["state"][n] == "coal"
        done = n in h["delivered"]
        ready = h["state"][n] == "cooked"
        active = n in h["bays"]
        color = BAD if burned else MINT if ready else ACCENT if active else PALE
        d.polygon(
            [(43, y), (48, y - 5), (53, y), (48, y + 5)],
            fill=color if active or done or burned else "#63747b",
        )
        write(d, 62, y, story.name(n), 17, WHITE if active or done else PALE, limit=85)
        write(d, 222, y, f"{value:.2f}s", 16, color, "mono", "rm", 82)
        left, right = 237, 317
        pos = left + round((right - left) * min(1, value * 100 / end))
        midway = left + round((right - left) * when / end)
        d.rounded_rectangle((left, y - 4, right, y + 4), 3, fill="#3c494c")
        if pos > left:
            d.rounded_rectangle((left, y - 4, pos, y + 4), 3, fill=color)
        d.line((midway, y - 7, midway, y + 7), fill="#e6daa6", width=2)
        state = "COAL" if burned else "SERVED" if done else "READY" if ready else "RAW"
        if active and not ready and not burned:
            state = "BAY " + str(1 + h["bays"][n])
        write(d, 412, y, state, 14, color, "bold", "rm", 86)


def brass(d, x, y):
    d.polygon([(x - 8, y), (x, y + 8), (x + 8, y), (x, y - 8)], fill=ACCENT)
    d.polygon([(x - 3, y), (x, y + 3), (x + 3, y), (x, y - 3)], fill="#824b20")


def stamp_time(seconds):
    whole = round(100 * seconds)
    m, r = divmod(whole, 6000)
    s, ms = divmod(r, 100)
    return f"{m:02}:{s:02}.{ms:02}"


def compose(m, cut, a, b, p, r, story):
    picture, d = pair(m, cut, a, b, p, r)
    h = p["hud"]
    need(m["canvas"] == list(SIZE) and tuple(r["rect"]) == INSET, "Unexpected layout")
    need(h["score"] == p["score"] and h["benchmark"] == p["points"], "HUD disagrees with track")
    need(round(h["clock"] * m["hz"]) == cut.tick, "Timer disagrees with source")
    need(
        round(h["remaining"] * m["hz"]) == m["limit"] - cut.tick,
        "Countdown disagrees with source",
    )
    good = h["reason"] == "complete"
    bad = bool(h["reason"]) and not good
    tone = BAD if bad else MINT if good else story.TONE
    gauge(d, h, story)
    panel(d, (1260, 24, 1576, 194), (10, 22, 24, 234), LINE)
    write(d, 1281, 55, story.UNIT, 22, WHITE, limit=132)
    write(d, 1553, 55, f"{h['score']} / 5", 26, tone, "mono", "rm", 138)
    write(d, 1281, 92, "Benchmark", 20, PALE)
    write(d, 1553, 92, f"{h['benchmark']} / 100", 21, ACCENT, "mono", "rm", 160)
    d.line((1282, 111, 1554, 111), fill="#445065", width=1)
    write(d, 1281, 129, "Time left", 18, PALE)
    write(d, 1553, 129, stamp_time(h["remaining"]), 19, WHITE, "mono", "rm")

    status = "Burning" if h["fire"] else "Fueled" if h["fuel"] else "Cold"
    write(d, 1281, 164, "Hearth", 18, PALE)
    write(d, 1553, 164, status, 18, ACCENT if h["fire"] else WHITE, "bold", "rm")
    brass(d, 1414, 164)

    # The whole inset is untouched. Its label is outside the picture.
    x, y, w, _ = INSET
    panel(d, (x - 4, y - 41, x + w + 3, y - 4), (10, 22, 24, 245), LINE, 2, 6)
    d.ellipse((x + 13, y - 28, x + 23, y - 18), fill=story.TONE)
    write(d, x + 35, y - 22, "WRIST RGB", 16, WHITE)
    write(d, x + w - 14, y - 22, stamp_time(h["clock"]), 17, WHITE, "mono", "rm")

    title, text = story.captions(h, p["phase"])
    panel(d, (24, 700, 603, 876), (10, 22, 24, 234), LINE)
    write(d, 46, 731, title, 28, tone, "title", limit=530)
    write(d, 47, 766, text, 20, WHITE, limit=529)
    write(d, 47, 802, story.action(p["phase"]), 20, PALE, "regular", limit=530)
    d.line((46, 824, 580, 824), fill="#536175", width=1)
    write(d, 46, 849, NAME[m["model"]], 18, WHITE, limit=148)
    write(d, 214, 849, f"Plan {m['plan']}", 18, WHITE, limit=143)
    write(d, 385, 849, f"Seed {m['seed']:02}", 18, WHITE, limit=91)
    speed = f"{cut.speed}×" if cut.speed else "END"
    panel(
        d,
        (506, 832, 580, 866),
        "#573821" if cut.speed > 1 else "#1a4150",
        ACCENT if cut.speed > 1 else "#457c90",
        1,
        5,
    )
    write(d, 543, 849, speed, 20, ACCENT if cut.speed > 1 else WHITE, "mono", "mm")
    return picture
