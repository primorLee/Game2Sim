"""Plot the first seed-zero decision from the two review logs with stdlib only."""

from math import cos, sin
from pathlib import Path

from env.recording import read
from env.security import EYE_Z, TARGET_Z, ray_hits

INK, SUB, RULE = "#172936", "#455f70", "#d4dee3"
GREEN, RED = "#006f66", "#bd3a1b"
OUT = Path("results")


def plot():
    win, lose = (read(OUT / "games" / f"{kind}-0.json.gz") for kind in ("win", "lose"))
    start = win["report"]["start"]
    if start != lose["report"]["start"] or win["seed"] != 0 or lose["seed"] != 0:
        raise ValueError("expected a seed-zero pair from the same reset")
    events = win["report"]["events"]
    i = next(i for i, e in enumerate(events) if e.get("action") == "wait_in_cover")
    begin, end = events[i]["t"], events[i + 1]["t"]
    alarm = lose["report"]["events"][-1]
    before = lose["frames"][-2]
    t = before["t"]
    waiting = next(f for f in win["frames"] if f["t"] == t)
    if not alarm.get("guard") or waiting["security"] != before["security"] or not begin < t < end:
        raise ValueError("expected the guard to see the rushing robot during the cover wait")

    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 352" width="1024" height="352">',
        "<title>First passage in seed 0</title>",
        (
            "<desc>Two top views of a guard looking between columns, followed by a plot of exposure. "
            "Waiting behind the middle column interrupts detection.</desc>"
        ),
        '<rect width="1024" height="352" fill="white"/>',
        '<g font-family="Arial, Helvetica, sans-serif" font-size="14">',
    ]
    put = svg.append

    def text(x, y, label, color=SUB, size=14, weight=400, anchor="start"):
        put(
            f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}">{label}</text>'
        )

    def line(x1, y1, x2, y2, color=RULE, width=1, dash="none"):
        put(
            f'<path d="M{x1:.2f},{y1:.2f} L{x2:.2f},{y2:.2f}" fill="none" stroke="{color}" '
            f'stroke-width="{width}" stroke-dasharray="{dash}"/>'
        )

    def rect(x, y, w, h, fill, radius=0):
        put(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{radius}" fill="{fill}"/>')

    def dot(x, y, r, fill):
        put(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{fill}"/>')

    text(23, 31, "Leaving the middle column", INK, 21, 700)
    text(1001, 30, f"SEED 0 / FIRST CROSSING / OVERHEAD AT {t:.2f} s", SUB, 13, 700, "end")
    line(23, 46, 1001, 46)
    scale = 51
    for x, f, name, color in ((23, waiting, "A   Wait", GREEN), (269, before, "B   Rush", RED)):
        text(x, 74, name, color, 17, 700)
        text(x + 230, 74, f"Meter {f['hud']['detection']:.0%}", color, 14, 700, "end")
        rect(x, 89, 230, 218, "#f3f6f7")
        gx, gy, yaw = f["security"][:3]
        eye = gx + 0.078 * cos(yaw), gy + 0.078 * sin(yaw), EYE_Z + f["security"][-1]
        target = (*f["q"][:2], TARGET_Z)

        def point(p, origin=x):
            return origin + (p[0] - 5.98) * scale, 214 - p[1] * scale

        a, b = point(eye)
        u, v = point(target)
        dot(a, b, 9, INK)
        text(a + 16, b + 5, "Guard", INK)
        line(a, b, u, v, color, 2.5, "5 4" if f is waiting else "none")
        blocked = False
        for j, (px, py, side) in enumerate(start["layout"]["pillars"][1:], 2):
            r = side / 2
            blocked |= ray_hits(eye, target, (px - r, py - r, 0, px + r, py + r, 3.8))
            cx, cy = point((px, py))
            rect(cx - r * scale, cy - r * scale, side * scale, side * scale, "#c8d4da", 2)
            text(cx, cy + 5, f"Pillar {j}", INK, 13, 400, "middle")
        if blocked != (f is waiting) or f["vision"][0] == blocked:
            raise ValueError("sight geometry disagrees with the recording")
        rect(u - 0.46625 * scale, v - 0.39658 * scale, 0.9325 * scale, 0.79316 * scale, color, 6)
        dot(u, v, 3, "white")
        line(u + 17, v - 12, u + 17, v + 12, "white", 2)
        text(x + 115, 333, "Ray blocked" if blocked else "Direct sight", INK, 15, 700, "middle")

    text(535, 74, "C   Detection meter", INK, 17, 700)

    def tx(sec):
        return 584 + (sec - 7) * 58

    def ty(value):
        return 278 - 159 * value

    rect(tx(begin), 90, tx(end) - tx(begin), 189, "#e4f2ef")
    text((tx(begin) + tx(end)) / 2, 109, f"Wait in cover · {end - begin:.2f} s", GREEN, 14, 700, "middle")
    for p in (0, 0.25, 0.5, 0.75, 1):
        line(tx(7), ty(p), tx(14), ty(p))
        text(tx(7) - 9, ty(p) + 5, f"{p:.0%}", anchor="end")
    for sec in range(7, 15):
        line(tx(sec), ty(0), tx(sec), ty(0) + 5, SUB)
        text(tx(sec), 301, str(sec), anchor="middle")
    text(tx(10.5), 333, "Simulation time (s)", INK, 15, 700, "middle")
    for data, color, dash in ((win, GREEN, "none"), (lose, RED, "6 4")):
        samples = [(f["t"], f["hud"]["detection"]) for f in data["frames"] if 7 <= f["t"] <= 14]
        series = " ".join(f"{tx(s):.2f},{ty(val):.2f}" for s, val in samples)
        put(
            f'<polyline points="{series}" stroke="{color}" stroke-width="3" stroke-dasharray="{dash}" fill="none"/>'
        )
        peak, value = max(samples, key=lambda p: p[1])
        dot(tx(peak), ty(value), 4, color)
        if data is lose:
            text(tx(peak) + 12, ty(1) + 22, f"Alarm at {alarm['t']:.3f} s", color, 14, 700)
        else:
            text(tx(peak), ty(value) - 14, f"Peak {value:.0%}", color, 14, 700, "middle")
    put("</g></svg>")
    (OUT / "crossing.svg").write_text("\n".join(svg) + "\n", encoding="utf-8")


if __name__ == "__main__":
    plot()
