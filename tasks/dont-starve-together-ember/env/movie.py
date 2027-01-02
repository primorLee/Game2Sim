import json
import math
import subprocess
import sys
from pathlib import Path

import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from env.cast import FIRES
from env.station import build, reset
from env.watch import DAWN, scene

W, H = 1152, 720


def font(size):
    return ImageFont.truetype(
        next(
            (
                str(f)
                for f in [
                    Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
                    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
                ]
                if f.exists()
            ),
            "DejaVuSans.ttf",
        ),
        size,
    )


sm, med, big = map(font, [16, 20, 26])


def animate(m, d, r, movie, report, idx, attack=0):
    t = movie["t"][idx]
    q = movie["q"][idx]
    fuel = np.maximum(0, movie["deadlines"][idx] - t)
    site = int(movie["target"][idx])
    action = movie["action"][idx]
    d.qpos[:] = q
    d.time = t
    lost = report["lost"]
    victims = 0
    day = max(0, min(1, (t - 197) / 15))
    m.vis.headlight.ambient[:] = [0.22 + 0.23 * day, 0.26 + 0.2 * day, 0.4 + 0.12 * day]
    m.vis.headlight.diffuse[:] = 0.16 + day * 0.1
    m.vis.rgba.fog[:3] = [0.075 + 0.57 * day, 0.115 + 0.61 * day, 0.2 + 0.56 * day]
    m.vis.map.fogstart = 0.29
    m.light_diffuse[0] = [0.16 + 0.55 * day, 0.21 + 0.41 * day, 0.38 + 0.09 * day]
    m.light_diffuse[1] = [0.1, 0.14, 0.21]
    for k in range(3):
        strength = min(1, fuel[k] / 14)
        m.light(f"glow{k}").diffuse[:] = (
            np.array([1.38, 0.52, 0.13])
            * strength
            * (0.91 + 0.09 * math.sin(t * 4 + k))
        )
        for j in range(15):
            geom = m.geom(f"f{k}_{j}")
            geom.pos[2] = (
                (
                    0.154
                    + 0.042 * math.sin(4 * t + j * 2.3 + k)
                    + 0.016 * math.sin(9 * t + j)
                )
                * strength
                if fuel[k] > 0
                else -3
            )
            geom.pos[0] = (
                FIRES[k] + 0.081 * math.cos(j * 2.4) + 0.015 * math.sin(t * 4 + j)
            )
    cam = "watch"
    if (
        any(a - 2.1 < t < a + 1.3 for a, k, i in report["events"] if site == k)
        and t < DAWN - 5
    ):
        cam = f"close{site}"
    if attack > 0:
        cam = f"raid{lost}"
        site = lost
        u = min(1, max(0, (attack - 0.3) / 1.55))
        v = min(1, max(0, (attack - 2.1) / 1.45))
        x = FIRES[lost] - 0.279 + 0.558 * v
        y = -2.5 + 1.55 * u - 0.12 * math.sin(v * math.pi)
        gape = (
            max(0, math.sin((attack - 0.86) * math.pi / 1.14))
            if attack < 2.03
            else max(0, math.sin((attack - 2.48) * math.pi / 1.19))
        )
        for j in range(2):
            d.mocap_pos[m.body("beast" + str(j)).mocapid[0]] = [
                x,
                y,
                0.264
                + 0.026 * math.sin(attack * 13)
                + (1 - 2 * j) * (0.035 + 0.134 * gape),
            ]
        for side, bite in [(-1, 1.93), (1, 3.59)]:
            p = d.mocap_pos[m.body(f"person{lost}_{side}").mocapid[0]]
            if attack >= bite:
                p[2] = -5
                victims += 1
            elif attack > bite - 0.35:
                p[2] = 0.04 * math.sin((attack - bite + 0.35) * 9)
        action = "CAMP LOST" if victims == 2 else "SHADOW BEAST"
    mj.mj_forward(m, d)
    opts = mj.MjvOption()
    opts.geomgroup[4] = int(attack > 0)
    r.update_scene(d, camera=cam, scene_option=opts)
    r.scene.flags[mj.mjtRndFlag.mjRND_FOG] = 1
    im = Image.fromarray(r.render())
    p = ImageDraw.Draw(im, "RGBA")
    p.rectangle((0, 0, W, 59), (8, 17, 30, 228))
    p.rectangle((0, H - 88, W, H), (8, 17, 30, 235))
    gold = "#ffd081"
    white = "#fff4db"
    red = "#ff775e"
    p.text((24, 14), "EMBER   /   NIGHT WATCH", font=big, fill=gold)
    p.text(
        (W - 24, 17),
        f"{6 - victims} / 6  CAMPERS     {min(t, DAWN):05.1f} / 212 s",
        font=med,
        fill=white,
        anchor="ra",
    )
    for k in range(3):
        x = 24 + 234 * k
        color = red if fuel[k] < 15 else gold if k == site else "#92dace"
        label = f"{fuel[k]:.1f} s" if fuel[k] else "OUT"
        p.text((x, H - 66), f"CAMP  {'ABC'[k]}     " + label, font=sm, fill=color)
        p.rectangle((x, H - 36, x + 200, H - 27), "#3e4851")
        if fuel[k]:
            p.rectangle((x, H - 36, x + 200 * min(1, fuel[k] / 155), H - 27), color)
    if t >= DAWN - 0.02:
        action = "DAWN   /   ALL SAFE"
    elif attack == 0:
        action += "   /   " + "ABC"[site]
    p.text(
        (W - 26, H - 60), action, font=big, fill=red if attack else gold, anchor="ra"
    )
    return im


def render(mode, seed, test):
    root = f"{mode}-{seed}"
    with np.load(root + ".npz") as trace:
        movie = dict(trace)
    report = json.loads(Path(root + ".json").read_text())
    m = build(scene(seed))
    d = reset(m)
    with mj.Renderer(m, H, W, max_geom=4000) as r:
        if test:
            for ix, a, label in (
                [(14, 0, "night"), (-1, 1.7, "beast"), (-1, 4.1, "lost")]
                if mode == "nearest"
                else [(-1, 0, "dawn"), (600, 0, "refuel")]
            ):
                im = animate(m, d, r, movie, report, ix, a)
                im.save(label + ".png")
            return
        proc = subprocess.Popen(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                "1152x720",
                "-r",
                "20",
                "-i",
                "-",
                "-c:v",
                "libx264",
                "-crf",
                "17",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                root + "-final.mp4",
            ],
            stdin=subprocess.PIPE,
        )
        idx = 0
        while idx < len(movie["t"]) - 1:
            im = animate(m, d, r, movie, report, idx)
            proc.stdin.write(im.tobytes())
            idx += (
                2
                if movie["action"][idx] in ["LIFT", "GRASP", "REFUEL"]
                else (4 if mode == "nearest" else 8)
            )
        for a in np.arange(0.05, 4.81, 0.05) if report["lost"] >= 0 else [0]:
            im = animate(m, d, r, movie, report, -1, a)
            proc.stdin.write(im.tobytes())
        for j in range(36):
            proc.stdin.write(im.tobytes())
        proc.stdin.close()
        assert proc.wait() == 0


if __name__ == "__main__":
    for mode in ["nearest", "guard"]:
        render(mode, 0, "test" in sys.argv)
