"""Draw the archived trial with MuJoCo itself. Pillow only lays out the HUD and inset."""

import csv
import gzip
import json
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import imageio_ffmpeg
import mujoco as mj
from PIL import Image, ImageDraw, ImageFont

from env.trial import Session, default

ROOT = Path(__file__).resolve().parent
MEDIA = ROOT / "results/media"
profiles = {
    "study": (
        "STUDY   /   DESK FIT",
        "Put away 5 objects. Keep the wide bay free.",
        "ITEMS",
        "FFCB71",
    ),
    "warehouse": (
        "DISPATCH   /   DOCK 04",
        "Load all 5 cartons before the shift ends.",
        "LOADED",
        "F7C252",
    ),
    "plant": (
        "IRONWORKS   /   LINE 02",
        "Make 2 belts. Reserve a plate for assembly.",
        "BELTS",
        "F4B561",
    ),
    "bench": (
        "SERVICE   /   MEMORY",
        "Replace the failed module and pass POST.",
        "ORDER",
        "62E2C4",
    ),
}
names = {
    "panda": "Franka Panda",
    "ur5e": "Universal Robots UR5e",
    "iiwa14": "KUKA iiwa 14",
}


@lru_cache(None)
def font(size, bold=True):
    for name in (
        ["segoeuib.ttf", "DejaVuSans-Bold.ttf"]
        if bold
        else ["segoeui.ttf", "DejaVuSans.ttf"]
    ):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def hud(main, wrist, s, plan, row, speed, latest):
    im = Image.fromarray(main)
    small = Image.fromarray(wrist)
    im.paste(small, (940, 506))
    pen = ImageDraw.Draw(im, "RGBA")
    kind, bot = default()
    title, goal, unit, accent = profiles[kind]
    accent = "#" + accent
    panel = (10, 20, 29, 232)
    white = "#F4F7F5"
    muted = "#B7C9D0"

    def label(x, y, text, size=20, fill=white, bold=True):
        pen.text((x, y), str(text), font=font(size, bold), fill=fill, anchor="lt")

    def rect(x, y, r, b, c=panel):
        pen.rounded_rectangle((x, y, r, b), radius=10, fill=c)

    score = row["score"]
    cap = {"study": 5, "warehouse": 5, "plant": 2, "bench": 1}[kind]
    rect(20, 18, 410, 107)
    label(38, 32, title, 19, accent)
    label(38, 68, goal, 16, white, False)
    rect(919, 18, 1260, 107)
    label(936, 30, unit, 15, muted)
    label(936, 55, f"{score} / {cap}", 29, accent)
    left = kind == "warehouse"
    elapsed = row["tick"] / 100
    time = max(0, 78 - elapsed) if left else elapsed
    label(1111, 30, "TIME LEFT" if left else "ELAPSED", 15, muted)
    label(1111, 55, f"{int(time // 60):02d}:{time % 60:04.1f}", 26)
    pen.rectangle((938, 94, 1240, 97), fill="#48616D")
    pct = row["progress"] / 100
    if pct:
        pen.rectangle((938, 94, 938 + 302 * pct, 97), fill=accent)
    rect(20, 597, 526, 701)
    label(38, 611, names[bot] + "   /   " + plan, 19)
    label(
        38,
        643,
        "SEED  "
        + str(s.card["seed"])
        + "     "
        + str(speed)
        + "x     "
        + row["action"][0].upper()
        + "    /    "
        + latest.upper(),
        15,
        muted,
    )
    label(
        38,
        670,
        "PROGRESS   "
        + str(round(pct * 100))
        + "%     "
        + row["status"].replace("_", " ").upper(),
        16,
        accent,
    )
    pen.rectangle((938, 504, 1261, 687), outline=accent, width=2)
    pen.rectangle((938, 474, 1261, 503), fill=panel)
    label(951, 481, "WRIST CAMERA    /    LIVE SIM", 14, accent)
    if kind == "plant":
        rect(920, 115, 1260, 157)
        a, b = row["stock"]
        label(938, 126, f"PLATES   {a}         GEARS   {b}", 17)
    if kind == "bench":
        rect(920, 115, 1260, 205)
        n = s.card["need"]
        label(938, 125, f"REQUEST    {n} GB", 17, accent)
        label(938, 151, f"Green   {n} GB / 2400 MHz", 15)
        label(938, 176, f"Amber   {n // 2} GB / 3600 MHz", 15)
    if row["status"] != "playing":
        rect(438, 20, 845, 83)
        text = (
            "LEVEL CLEAR"
            if row["status"] == "complete"
            else {"deadline": "TIME EXPIRED", "failed_post": "POST FAILED"}.get(
                row["status"], "ORDER INCOMPLETE"
            )
        )
        pen.text(
            (641, 50),
            text,
            font=font(26),
            fill=("#74E4AB" if row["status"] == "complete" else "#FFA787"),
            anchor="mm",
        )
    return im


def movie(condition):
    meta = json.loads((ROOT / "task.json").read_text())
    seed = meta["seeds"][0]
    plan = meta["plans"][condition]
    tape = plan + "-" + str(seed) + ".jsonl.gz"
    path = ROOT / "results/games" / tape
    if not path.exists():
        path = ROOT / "recordings" / tape
    with gzip.open(path, "rt", encoding="utf8") as f:
        header = json.loads(next(f))
        rows = [json.loads(line) for line in f]
    assert (rows[-1]["status"] == "complete") == (condition == "win")
    assert rows[-1]["status"] != "playing"
    with (ROOT / "results/trials.csv").open() as f:
        trial = next(
            r
            for r in csv.DictReader(f)
            if r["condition"] == condition and int(r["seed"]) == seed
        )
    assert (
        float(trial["seconds"]) == rows[-1]["tick"] / 100
        and float(trial["source_score"]) == rows[-1]["score"]
    )
    target = MEDIA / (condition + ".mp4")
    cmd = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-s",
        "1280x720",
        "-pix_fmt",
        "rgb24",
        "-r",
        "10",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "veryfast",
        "-crf",
        "20",
        "-maxrate",
        "850k",
        "-bufsize",
        "1250k",
        "-movflags",
        "+faststart",
        str(target),
    ]
    with (
        Session(seed) as s,
        mj.Renderer(s.m, height=180, width=320) as inset,
        subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder,
    ):
        assert header["layout"] == s.card
        latest = "reset"
        next_tick = 0
        saved = False
        close = False

        frames = 0
        for index, r in enumerate(rows):
            for ev in r["events"]:
                if ev["event"] not in ("move", "grip", "drive", "wait"):
                    latest = ev["event"]
            if r["tick"] < next_tick and r is not rows[-1]:
                continue
            s.d.qpos[:] = r["q"]
            s.d.qvel[:] = r["v"]
            s.d.ctrl[:] = r["ctrl"]
            s.d.time = r["tick"] / 100
            mj.mj_forward(s.m, s.d)
            speed = (
                2
                if r["action"][0] == "drive"
                and r["status"] == "playing"
                and index + 40 < len(rows)
                and rows[index + 40]["action"][0] == "drive"
                else 1
            )
            next_tick = r["tick"] + 10 * speed
            frame = s.picture()
            inset.update_scene(s.d, camera="wrist")
            wrist = inset.render()
            if condition == "win":
                if frames == 0:
                    Image.fromarray(frame).save(MEDIA / "station.png")
                if (
                    not saved
                    and any(n.startswith("item") for n in r["held"])
                    and max(s.d.xpos[b, 2] for b in s.bodies) > 0.111
                ):
                    Image.fromarray(frame).save(MEDIA / "lift.jpg", quality=94)
                    Image.fromarray(s.picture("wrist")).save(MEDIA / "wrist.png")
                    saved = True
                if (
                    not close
                    and latest == "pull"
                    and r["action"][0] == "move"
                    and r["action"][3] == 0.153
                    and not r["held"]
                ):
                    Image.fromarray(s.picture("detail")).save(
                        MEDIA / "detail.jpg", quality=95
                    )
                    close = True
            img = hud(frame, wrist, s, plan, r, speed, latest)
            if frames == 0:
                img.save(MEDIA / (condition + "-hud.jpg"), quality=93)
            encoder.stdin.write(img.tobytes())
            frames += 1
            if frames % 100 == 0:
                print(condition, frames, r["tick"], flush=True)
        for _ in range(14):
            encoder.stdin.write(img.tobytes())
        img.save(MEDIA / (condition + "-end.jpg"), quality=93)
        encoder.stdin.close()
        assert encoder.wait() == 0
        if condition == "win":
            assert saved and close
    print(condition, frames + 14, target.stat().st_size, flush=True)


if __name__ == "__main__":
    movie(sys.argv[1])
