"""Compose a full 1x video from the JPEGs captured at every exported state."""

from pathlib import Path
from functools import lru_cache
import argparse, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from playback import read
from env.rules import window

INK = "#0B141F"
PANEL = "#142230"
LINE = "#30404F"
WHITE = "#F4F6F5"
MUTED = "#A9BBC8"
ICE = "#62E5E2"
FIRE = "#FFC066"
GOOD = "#8DE5B0"
BAD = "#FF8D79"


@lru_cache(None)
def font(size, bold=True):
    return ImageFont.truetype(
        os.environ.get("HOIST_FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSans")
        + ("-Bold" if bold else "")
        + ".ttf",
        size,
    )


def tx(d, x, y, msg, n, c=WHITE, b=True, anchor="lt"):
    d.text((int(x), int(y)), str(msg), fill=c, font=font(n, b), anchor=anchor)


def stroke(d, x, y, r, c):
    d.ellipse((x - r, y - r, x + r, y + r), fill=c)


def write(path, w, h, q=22, rate=20):
    return subprocess.Popen(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-nostdin",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{w}x{h}",
            "-r",
            str(rate),
            "-i",
            "-",
            "-an",
            "-vcodec",
            "libx264",
            "-preset",
            "medium",
            "-threads",
            "3",
            "-crf",
            str(q),
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(path),
        ],
        stdin=subprocess.PIPE,
    )


def shot(folder, key, f, shape=None):
    with Image.open(Path(folder) / f"{key}-{f:04d}.jpg") as im:
        return im.resize(shape, Image.Resampling.LANCZOS) if shape else im.copy()


def phase(v):
    """The historical hold from all 500 Hz readings, not interpolation between video frames."""
    s = v["report"]["actual"]
    limits = 2 if "dwell" in v["off"] else 600
    scores = np.zeros((len(v["ledger"]) + 1, 2), np.int32)
    for n, r in enumerate(v["ledger"], 1):
        for i in (0, 1):
            ok = window(s, i, *r[:5])
            prev = scores[n - 1, i]
            scores[n, i] = (
                limits
                if prev == limits
                else (prev + round(1000 * float(v["dt"])) if ok else 0)
            )
    return scores[v["step"]]


def status(t, k, row, data, pts, conds, final):
    left = abs(row[1] - data["targets"][0])
    right = abs(row[1] - data["targets"][1])
    dist = abs(row[1] - data["targets"][2])
    if final:
        return final
    if t < 2.4:
        return "Approach both handles"
    if t < 4.55:
        return "Close the two hands"
    if t < 6.6:
        return "Take up the slack"
    if dist < 52:
        if row[9] == 3 and not row[10]:
            return "Unload both lines"
        if row[9] == 3 and row[10]:
            return "Check the landing"
        return "Lower onto the cradle"
    if min(left, right) < 45:
        a = 0 if left < right else 1
        if row[5] & (1 << a):
            return (
                "Collect the falling gems"
                if pts < 3 * (a + 1)
                else "Keep the cargo inside"
            )
        if conds[a] == 0:
            return "Check both axle heights"
        return "Hold the cart level"
    return "Drive with the suspended cart"


class Film:
    def __init__(self, args):
        self.args = args
        self.v = v = read(args.archive)
        self.qualified = phase(v)
        self.r = v["report"]
        self.s = self.r["actual"]
        self.a = self.s["targets"]
        self.team = args.team
        self.views = set(x.name.split("-")[0] for x in args.frames.glob("*-0000.jpg"))
        self.reason = dict(
            delivered="Delivered all six",
            fallen_cart="Cart dropped",
            short_delivery="Incomplete delivery",
            lost_gem="Gem lost",
            benchmark_timeout="Time expired",
            stopped="Run stopped",
        ).get(self.r["notes"], self.r["notes"])

    def frame(self, k):
        v = self.v
        s = self.s
        opt = self.args
        t = v["time"][k]
        tick = v["step"][k]
        r = v["ledger"][max(0, tick - 1)]
        n = min(int(v["points"][k]), 6)
        z = r[2:4]
        hold = self.qualified[k]
        h = abs(int(r[1]))
        dest = list(map(abs, self.a))
        aim = (
            0
            if h < (dest[0] + dest[1]) * 0.5
            else 1
            if h < (dest[1] + dest[2]) * 0.5
            else 2
        )
        target = (s["heights"] + [230])[aim]
        tol = 14 if aim < 2 else 5
        if aim == 2:
            station = "EXIT"
        else:
            station = "BAY " + ("A" if aim == 0 else "B")
        final = self.reason if k == len(v["time"]) - 1 else ""
        label = status(t, k, r, s, n, hold, final)
        key = "player"
        folder = opt.frames
        if "hero" in self.views and (
            t <= 2.38
            or 5.15 < t < 10.9
            or 17.4 < t < 23.8
            or 30.55 < t < 38.4
            or 42.38 < t
        ):
            key = "hero"
        if opt.cuts and 2.38 < t < 4.86:
            key = "detail"
            folder = opt.cuts
        if opt.cuts and (14.63 < t < 16.45 or 27.11 < t < 29.3):
            key = "pour"
            folder = opt.cuts
        if opt.clean:
            return shot(folder, key, k)
        frame = Image.new("RGB", (1600, 900), INK)
        d = ImageDraw.Draw(frame)
        d.line([(28, 25), (28, 53), (47, 70), (66, 53), (66, 25)], fill=ICE, width=5)
        stroke(d, 28, 25, 6, FIRE)
        stroke(d, 66, 25, 6, FIRE)
        tx(d, 88, 27, "TWIN HOIST", 37)
        d.line((361, 21, 361, 70), fill=LINE, width=2)
        tx(d, 386, 23, self.team, 25)
        tx(d, 386, 56, opt.mode, 18, MUTED, False)
        tx(d, 1206, 26, f"SEED   {self.r['seed']}", 19, ICE, True, "rt")
        tx(d, 1206, 54, "ISAAC SIM 4.5    /    PHYSX", 15, MUTED, True, "rt")
        d.rounded_rectangle((1240, 19, 1576, 75), 13, PANEL)
        tx(d, 1266, 35, "1×", 22, MUTED)
        tx(d, 1548, 33, f"{t:05.2f} s", 28, WHITE, True, "rt")
        frame.paste(shot(folder, key, k, (1200, 675)), (24, 98))
        px = 1244
        d.rounded_rectangle((px, 98, 1576, 773), 12, PANEL)
        tx(
            d,
            px + 18,
            119,
            "LEFT WRIST" if "left" in self.views else "LIFT PLAN",
            17,
            MUTED,
        )
        if "left" in self.views:
            frame.paste(shot(opt.frames, "left", k, (296, 166)), (px + 18, 151))
        else:
            tx(d, px + 18, 166, "Equal hand height", 25)
            tx(d, px + 18, 208, "Same total lift.", 20, MUTED, False)
            tx(d, px + 18, 238, "The longer line leaves", 20, MUTED, False)
            tx(d, px + 18, 268, "one axle end lower.", 20, MUTED, False)
        tx(d, px + 18, 341, "LINE LENGTH", 15, MUTED)
        tx(d, px + 314, 341, "AXLE HEIGHT", 15, MUTED, True, "rt")
        for j in (0, 1):
            c = ICE if j == 0 else FIRE
            y = 377 + j * 50
            stroke(d, px + 25, y + 10, 7, c)
            tx(d, px + 44, y, f"{s['lines'][j]} mm", 22, c)
            tx(
                d,
                px + 314,
                y - 4,
                f"{z[j]} mm",
                28,
                WHITE if abs(z[j] - target) <= tol or abs(h - dest[aim]) > 60 else BAD,
                True,
                "rt",
            )
        d.line((px + 18, 474, px + 314, 474), fill=LINE, width=2)
        tx(d, px + 18, 497, station, 17, WHITE)
        tx(d, px + 314, 497, f"{target} ± {tol} mm", 18, MUTED, True, "rt")
        if aim < 2:
            q = int(hold[aim])
            name = "HOLD"
            lim = 600
        else:
            q = 640 if final == "Delivered all six" else 0
            name = "SUPPORTS"
            lim = 640
        filled = q / lim if aim < 2 else int(r[9]).bit_count() * 0.5
        tx(d, px + 18, 543, name, 18, MUTED)
        tx(
            d,
            px + 314,
            541,
            f"{q} / 600 ms" if aim < 2 else f"{int(r[9]).bit_count()} / 2",
            21,
            GOOD if filled == 1 else WHITE,
            True,
            "rt",
        )
        d.rounded_rectangle((px + 18, 583, px + 314, 593), 5, LINE)
        if filled > 0:
            d.rounded_rectangle(
                (px + 18, 583, px + 18 + int(296 * filled), 593),
                5,
                GOOD if filled == 1 else ICE,
            )
        tx(d, px + 18, 637, "GEMS HELD", 17, MUTED)
        tx(d, px + 314, 633, f"{n} / 6", 26, WHITE, True, "rt")
        for j in range(6):
            x = px + 40 + 50 * j
            y = 711
            c = ICE if j < 3 else FIRE
            d.polygon(
                (
                    (x - 16, y - 4),
                    (x - 8, y - 14),
                    (x + 8, y - 14),
                    (x + 16, y - 4),
                    (x, y + 15),
                ),
                fill=c if j < n else LINE,
            )
            if j < n:
                d.polygon(
                    ((x - 9, y - 4), (x + 2, y - 11), (x + 12, y - 4)), fill=WHITE
                )
        tx(
            d,
            27,
            809,
            label,
            29,
            GOOD if final and self.r["completed"] else BAD if final else WHITE,
        )
        tx(
            d,
            28,
            856,
            "CART CENTRE   " + f"{h / 1000:.3f} m  /  {dest[-1] / 1000:.3f} m",
            16,
            MUTED,
        )
        start, end = 638, 1540
        d.line((start, 832, end, 832), LINE, 6)
        pos = start + min(1, h / dest[-1]) * (end - start)
        d.line((start, 832, pos, 832), ICE, 5)
        for j, (p, code) in enumerate(
            zip([0] + dest, ["PICKUP", "BAY A", "BAY B", "EXIT"])
        ):
            xx = start + p / dest[-1] * (end - start)
            c = WHITE if abs(h - p) < 26 else MUTED
            stroke(d, xx, 832, 7, c)
            tx(d, xx, 856, code, 16, c, True, "mt")
        stroke(d, pos, 832, 12, ICE)
        stroke(d, pos, 832, 5, INK)
        return frame


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("frames", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--cuts", type=Path)
    p.add_argument("--team", required=True)
    p.add_argument("--mode", default="Split the lift by line length")
    p.add_argument("--crf", type=float, default=24.0)
    p.add_argument("--native", action="store_true", help="keep the full 1600 × 900 HUD")
    p.add_argument("--clean", action="store_true")
    p.add_argument("--still", nargs="+", type=int)
    args = p.parse_args()
    clip = Film(args)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.still:
        for k in args.still:
            clip.frame(k).save(
                args.out.with_name(f"{args.out.stem}-{k:04d}.jpg"),
                quality=95,
                subsampling=0,
            )
        return
    native = args.native and not args.clean
    encoder = write(
        args.out, 1600 if native else 1280, 900 if native else 720, args.crf
    )
    try:
        for k in range(len(clip.v["time"])):
            frame = clip.frame(k)
            if not native and not args.clean:
                frame = frame.resize((1280, 720), Image.Resampling.LANCZOS)
            encoder.stdin.write(frame.tobytes())
    finally:
        encoder.stdin.close()
    if encoder.wait() != 0:
        raise RuntimeError("ffmpeg")
    print("ENCODED", args.out, args.out.stat().st_size, flush=True)


if __name__ == "__main__":
    main()
