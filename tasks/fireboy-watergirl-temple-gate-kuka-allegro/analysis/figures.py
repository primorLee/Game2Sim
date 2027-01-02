"""Vector figures drawn from the two release logs. Requires only the standard library."""

from html import escape

from analysis.audit import OUT, sequence
from env.allegro import FIRST_BED, digits_of
from env.fixtures import INDEX, PLINTH_Z
from env.recording import read
from env.rules import value

INK, SUB, HAIR = "#152d38", "#465e69", "#dae3e5"
FIRE, WATER, TEAL, FAIL = "#ae4b18", "#166697", "#007563", "#ac3848"


class Plate:
    def __init__(self, title, desc, h):
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 {h}" width="1120" height="{h}" role="img">',
            f"<title>{escape(title)}</title><desc>{escape(desc)}</desc>",
            '<rect width="100%" height="100%" fill="white"/>',
            '<g font-family="Helvetica,Arial,sans-serif">',
        ]
        self.text(30, 40, title, 27, INK, 700)
        self.text(30, 68, desc, 17, SUB)

    def text(self, x, y, s, size=16, color=INK, weight=400, anchor="start"):
        self.parts.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>'
        )

    def line(self, x1, y1, x2, y2, color=HAIR, width=1, dash=False):
        stroke = ' stroke-dasharray="5 5"' if dash else ""
        self.parts.append(
            f'<path d="M{x1:.2f} {y1:.2f} L{x2:.2f} {y2:.2f}" stroke="{color}" stroke-width="{width}"{stroke}/>'
        )

    def curve(self, points, color):
        points = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
        self.parts.append(
            f'<polyline points="{points}" stroke="{color}" stroke-linejoin="round" stroke-width="3" fill="none"/>'
        )

    def save(self, name):
        (OUT / name).write_text(
            "\n".join(self.parts + ["</g></svg>", ""]), encoding="utf-8"
        )


def relay(win, lose):
    data = win["report"]["events"]
    bad = lose["report"]["events"]
    presses = sequence(data, "button_pressed")
    release = sequence(data, "button_released")
    overlap = release[0]["t"] - presses[1]["t"]
    dropped = sequence(bad, "button_released")[0]["t"]
    closed = sequence(bad, "gate_closed")[0]["t"]
    plot = Plate(
        "How a handover keeps Gate A open",
        f"Seed 0   /   Both buttons carry load for {overlap:.2f} s during the handover. An early release closes the gate in {closed - dropped:.3f} s.",
        472,
    )
    x = lambda t: 180 + (t - 10) * 25
    for t in range(10, 46, 5):
        plot.line(x(t), 109, x(t), 407)
        plot.text(x(t), 429, t, 15, SUB, 400, "middle")
    plot.text(616, 456, "Simulation time (s)", 16, SUB, 400, "middle")
    for y, idx, name, color in [
        (134, 0, "Fire · outer", FIRE),
        (172, 1, "Water · inner", WATER),
    ]:
        plot.text(30, y + 5, name, 17, color, 700)
        plot.line(x(10), y, x(45), y, "#f0f3f4", 19)
        plot.line(x(presses[idx]["t"]), y, x(release[idx]["t"]), y, color, 19)
    for y, trial, label, color in [
        (288, win, "Cooperate", TEAL),
        (405, lose, "Rush", FAIL),
    ]:
        plot.text(30, y - 41, label, 17, color, 700)
        for lifted in (0, 1):
            plot.line(x(10), y - lifted * 64, x(45), y - lifted * 64)
            plot.text(
                158,
                y - lifted * 64 + 5,
                "1.82 m" if lifted else "0",
                14,
                SUB,
                400,
                "end",
            )
        plot.curve(
            [
                (
                    x(f["t"]),
                    y
                    - (f["bodies"][INDEX["gate_a"]][2] - 0.003)
                    * 64
                    / value("gate_travel"),
                )
                for f in trial["frames"]
                if 10 <= f["t"] <= 45
            ],
            color,
        )
    for ev, color in zip(sequence(data, "gate_a_crossed"), (WATER, FIRE)):
        t = ev["t"]
        plot.line(x(t), 99, x(t), 289, color, 1.6, True)
        unit = "Fire" if ev["robot"] == "kuka_fire" else "Water"
        plot.text(x(t), 96, f"{unit} clears at {t:g} s", 15, color, 700, "middle")
    plot.text(x(25), 265, "Gate height during the relay", 16, TEAL, 700, "middle")
    plot.line(x(dropped), 319, x(dropped), 407, FAIL, 1.5, True)
    plot.text(
        x(dropped) + 12, 330, f"Outer load removed at {dropped:g} s", 16, FAIL, 700
    )
    plot.text(
        x(26),
        386,
        f"Shut at {closed:g} s. Neither base crosses before timeout.",
        16,
        FAIL,
        700,
        "middle",
    )
    plot.save("relay.svg")


def contacts(win):
    events = win["report"]["events"]
    plot = Plate(
        "From friction grip to verified deposit",
        "Seed 0   /   Traces use the 20 Hz state log. Dashed levels are thresholds. Labelled event times use 200 Hz detectors.",
        832,
    )

    def panel(n, title, start, end, lo, hi, threshold, measure, unit, stamp, color):
        left, base = 96 + (n % 2) * 548, 267 + (n // 2) * 246
        x = lambda t: left + 436 * (t - start) / (end - start)
        y = lambda level: base - 136 * (level - lo) / (hi - lo)
        plot.text(left - 62, base - 164, title, 19, INK, 700)
        plot.text(left + 436, base - 164, stamp, 15, color, 700, "end")
        for tick in [lo, hi]:
            plot.line(left, y(tick), left + 436, y(tick))
            # A small force threshold can be only a few pixels above zero.
            if threshold is None or abs(y(tick) - y(threshold)) >= 16:
                plot.text(left - 10, y(tick) + 5, f"{tick:g}", 14, SUB, 400, "end")
        for tick in [start, (start + end) / 2, end]:
            plot.line(x(tick), base - 136, x(tick), base)
            plot.text(x(tick), base + 21, f"{tick:g} s", 14, SUB, 400, "middle")
        plot.text(left - 62, base - 60, unit, 14, SUB)
        if threshold is not None:
            plot.line(left, y(threshold), left + 436, y(threshold), SUB, 1.4, True)
            plot.text(
                left - 10, y(threshold) + 5, f"{threshold:g}", 14, SUB, 700, "end"
            )
        plot.curve(
            [
                (x(f["t"]), y(measure(f)))
                for f in win["frames"]
                if start <= f["t"] <= end
            ],
            color,
        )

    def mark(event):
        return f"{event['t']:g} s"

    gem, release, settled = (
        next(e for e in sequence(events, key) if e["gem"] == "red_gem_1")
        for key in ("gem_lifted", "gem_released", "gem_deposited")
    )
    panel(
        0,
        "First ruby lift",
        4,
        9,
        0,
        260,
        value("gem_lift") * 1000,
        lambda f: (f["bodies"][INDEX["red_gem_1"]][2] - PLINTH_Z) * 1000,
        "mm",
        "Lift verified at " + mark(gem),
        FIRE,
    )
    panel(
        1,
        "Weakest of four pads",
        3,
        50,
        0,
        2.25,
        value("finger_contact"),
        lambda f: min(f["contacts"][INDEX["red_gem_1"]][digits_of(0)]),
        "N",
        "Released at " + mark(release),
        FIRE,
    )
    panel(
        2,
        "Matching bed force",
        46.5,
        48.5,
        0,
        6,
        value("support_N"),
        lambda f: f["contacts"][INDEX["red_gem_1"]][FIRST_BED],
        "N",
        "Scored at " + mark(settled),
        TEAL,
    )
    panel(
        3,
        "Lever angle",
        54,
        59,
        -50,
        70,
        value("lever_angle"),
        lambda f: f["lever"],
        "deg",
        "Latched at " + mark(sequence(events, "lever_flipped")[0]),
        WATER,
    )
    panel(
        4,
        "Ballast spring force",
        111,
        120,
        0,
        85,
        value("crate_contact"),
        lambda f: -f["bodies"][INDEX["plate_c"]][2] * value("scale_k"),
        "N",
        "Secured at " + mark(sequence(events, "plate_latched")[0]),
        TEAL,
    )
    panel(
        5,
        "Gate C height",
        115,
        119,
        0,
        2.4,
        value("gate_travel") - 0.005,
        lambda f: f["bodies"][INDEX["gate_c"]][2] - 0.003,
        "m",
        "Open at " + mark(sequence(events, "gate_open")[-1]),
        WATER,
    )
    plot.text(
        30,
        820,
        "The grip lasts through Gate A. Credit starts only after release and 0.25 s of continuous support at rest in the matching basin.",
        15,
        SUB,
    )
    plot.save("contacts.svg")


if __name__ == "__main__":
    win, lose = (read(OUT / "games" / f"{key}-0.json.gz") for key in ("win", "lose"))
    relay(win, lose)
    contacts(win)
