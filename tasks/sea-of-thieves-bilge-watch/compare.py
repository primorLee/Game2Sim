"""Render side-by-side work at a common clock from three measured runs."""

import argparse
import json
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image, ImageDraw
from movie import font
from playback import read

INK = "#071920"
CARD = "#102932"
GRID = "#26505C"
GREY = "#B3CAD0"
WHITE = "#EBF4F4"
COLORS = ("#48E9BC", "#FFC661", "#9BC3FF")
FAIL = "#FF897D"
FPS = 25
BODIES = ("Unitree G1  /  Dex3", "Ridgeback  /  Panda", "Ridgeback  /  Gen3")
W = 1920
H = 1080


class Track:
    def __init__(self, root, folder):
        d, r = read(root)
        self.d = d
        self.report = r
        self.folder = folder
        self.times = d["t"][d["frames"]]
        if json.loads((folder / "rows.json").read_text()) != d["frames"].tolist():
            raise ValueError("use an uncut 25 Hz capture")
        self.jobs = [(e["t"], e["station"]) for e in r["events"] if e["event"] == "released"]
        self.shut = {e["station"]: e["t"] for e in r["events"] if e["event"] == "sealed"}
        self.now = None
        self.load(0)

    def load(self, t):
        frame = int(np.searchsorted(self.times, t + 1.0e-8, side="right") - 1)
        self.finished = t >= self.times[-1]
        self.index = self.d["frames"][frame]
        if frame == self.now:
            return
        self.now = frame

        def camera(name):
            with Image.open(self.folder / f"{name}-{frame:04d}.jpg") as image:
                return image.convert("RGB")

        self.main = camera("service").resize((600, 338), Image.Resampling.LANCZOS)
        self.eye = camera("head").resize((152, 86), Image.Resampling.LANCZOS)


class View:
    def __init__(self):
        self.image = Image.new("RGB", (W, H), INK)
        self.d = ImageDraw.Draw(self.image, "RGBA")

    def txt(self, x, y, t, n=22, c=WHITE, b=False, m=False, align="lm"):
        self.d.text((x, y), str(t), fill=c, font=font(n, b, m), anchor=align)

    def box(self, x, y, w, h, col=CARD, r=10):
        self.d.rounded_rectangle((x, y, x + w - 1, y + h - 1), r, fill=col)

    def header(self, t, scene, seed):
        self.txt(
            36,
            39,
            "BILGE WATCH     /     PAIRED TRIAL     /     SEED " + str(seed),
            18,
            COLORS[1],
            True,
            True,
        )
        self.txt(35, 91, "Same six jobs. Which robot saves the sloop?", 42, WHITE, True)
        self.txt(1874, 42, "PHYSX    /    SIMULATION TIME    /    1×", 17, GREY, True, True, "rm")
        self.txt(1880, 90, f"{t:05.2f}  /  {scene['deadline']} s", 37, WHITE, True, True, "rm")
        self.d.line((36, 132, W - 36, 132), fill=GRID, width=2)

    def panel(self, i, track, t, order):
        x = 36 + 624 * i
        c = COLORS[i]
        row = track.index
        level = float(track.d["water"][row])
        lives = track.report["completed"]
        done = track.finished
        released = sum(t >= end for end, _ in track.jobs)
        self.box(x, 147, 600, 537)
        self.box(x + 13, 163, 8, 24, c, 4)
        self.txt(x + 35, 175, BODIES[i], 24, WHITE, True)
        label = (
            f"{int(track.d['points'][row])} / 100"
            if not done
            else ("SAVED" if lives else "TIME UP")
        )
        self.txt(
            x + 581, 175, label, 21, (COLORS[0] if lives else FAIL) if done else c, True, True, "rm"
        )
        self.image.paste(track.main, (x, 204))
        self.box(x + 436, 213, 156, 113, INK, 3)
        self.image.paste(track.eye, (x + 438, 215))
        title = ("HEAD" if i == 0 else "WRIST") + " RGB"
        self.txt(x + 512, 314, title, 14, WHITE, True, True, "mm")
        if done:
            self.box(x + 12, 502, 324, 31, INK, 6)
            self.txt(
                x + 21,
                517,
                f"FINAL  {track.report['seconds']:.3f} s   {track.report['benchmark_score']} / 100",
                16,
                c,
                True,
                True,
            )
        self.txt(x + 16, 571, "WATER", 18, GREY, True)
        self.txt(x + 109, 571, f"{level:.5f}" if done else f"{level:.3f}", 24, WHITE, True, True)
        self.txt(
            x + 580, 571, f"{int(track.d['caught'][row])}/36 caught", 19, WHITE, True, True, "rm"
        )
        for j, ch in enumerate(order):
            col = c if j < released else GRID
            self.box(x + 15 + j * 96, 608, 88, 52, col, 6)
            self.txt(
                x + 59 + j * 96,
                634,
                dict(B="Bail", N="Near", F="Far")[ch],
                19,
                INK if j < released else WHITE,
                True,
                False,
                "mm",
            )

    def chart(self, tracks, t):
        x, y, w, h = 88, 778, 1153, 212
        f = lambda seconds: x + seconds * w / 64
        g = lambda level: y + h - level * h / 36
        self.txt(36, 729, "Water in the hull", 26, WHITE, True)
        self.txt(1242, 729, "SINK AT 36    /    TARGET 8 OR LESS", 18, GREY, True, True, "rm")
        self.box(x, int(g(8)), w, int(g(0) - g(8)), "#103931", 0)
        for level in (0, 8, 18, 27, 36):
            self.txt(x - 12, g(level), level, 17, GREY, False, True, "rm")
            self.d.line(
                (x, g(level), x + w, g(level)),
                fill=FAIL if level == 36 else COLORS[0] if level == 8 else GRID,
                width=1,
            )
        for u in range(0, 65, 8):
            self.d.line((f(u), y, f(u), y + h), fill=GRID, width=1)
            self.txt(f(u), y + h + 23, f"{u}s", 16, GREY, False, True, "mm")
        for i, a in enumerate(tracks):
            d = a.d
            idx = int(a.index)
            u = np.arange(0, idx + 1, 2)
            if idx % 2:
                u = np.append(u, idx)
            points = np.stack((f(d["t"][u]), g(d["water"][u].astype("f8"))), axis=-1)
            if len(points) > 1:
                self.d.line(
                    [tuple(p) for p in points], fill=COLORS[i], width=(6, 5, 2)[i], joint="curve"
                )
            px, py = points[-1]
            self.d.ellipse((px - 5, py - 5, px + 5, py + 5), fill=COLORS[i])
        self.d.line((f(t), y, f(t), y + h), fill="#FFFFFF99", width=2)

    def cost(self, tracks, t, scene):
        self.box(1288, 708, 596, 328)
        self.txt(1316, 747, "Cost of leaving a breach open", 24, WHITE, True)
        near, far = scene["leaks"]
        self.txt(1316, 792, f"Near  +{near:.3f}/s      Far  +{far:.3f}/s", 18, GREY, True, True)
        for x, caption in [(1316, "Robot"), (1555, "Near"), (1680, "Far"), (1856, "Inflow")]:
            self.txt(x, 842, caption, 18, GREY, True, False, "lm" if x == 1316 else "rm")
        for i, tr in enumerate(tracks):
            y = 883 + 49 * i
            self.d.line((1316, y - 22, 1856, y - 22), fill=GRID, width=1)
            self.txt(1316, y, ("G1", "Panda", "Gen3")[i], 22, COLORS[i], True)
            a, b = [min(t, tr.shut.get(k, t)) for k in ("near", "far")]
            for x, v in [(1555, a), (1680, b)]:
                self.txt(x, y, f"{v:.3f}s", 18, WHITE, False, True, "rm")
            self.txt(1856, y, f"+{near * a + far * b:.4f}", 20, COLORS[i], True, True, "rm")


def compose(tracks, t, scene, seed, order):
    f = View()
    f.header(t, scene, seed)
    for i, tr in enumerate(tracks):
        tr.load(t)
        f.panel(i, tr, t, order)
    f.chart(tracks, t)
    f.cost(tracks, t, scene)
    return f.image


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--states", type=Path, nargs=3, required=True, help="G1, Panda, Gen3")
    p.add_argument("--frames", type=Path, nargs=3, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--plan", default="BNBBBF")
    p.add_argument("--at", type=float, help="one still in place of the movie")
    args = p.parse_args()
    tracks = [Track(p, q) for p, q in zip(args.states, args.frames)]
    scene = tracks[0].report["start"]
    seed = tracks[0].report["events"][0]["seed"]
    for tr in tracks:
        played = "".join(("B" if p == "pail" else p[0].upper()) for _, p in tr.jobs)
        if (
            tr.report["start"] != scene
            or tr.report["events"][0]["seed"] != seed
            or not args.plan.startswith(played)
        ):
            raise ValueError("unmatched trials")
    if args.at is not None:
        compose(tracks, args.at, scene, seed, args.plan).save(args.out, quality=95)
        return
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-r",
        str(FPS),
        "-s",
        f"{W}x{H}",
        "-i",
        "pipe:0",
        "-an",
        "-vcodec",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "19",
        "-preset",
        "medium",
        "-threads",
        "6",
        "-movflags",
        "+faststart",
        str(args.out),
    ]
    duration = max(a.report["seconds"] for a in tracks)
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for j in range(int(np.ceil(FPS * duration)) + 1):
            raw = compose(tracks, min(duration, j / FPS), scene, seed, args.plan).tobytes()
            proc.stdin.write(raw)
        for _ in range(3 * FPS):
            proc.stdin.write(raw)
    if proc.returncode:
        raise RuntimeError("encoder stopped")


if __name__ == "__main__":
    main()
