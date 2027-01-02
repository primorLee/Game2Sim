"""Stress replay for two explicitly selected reciprocal outcomes, see all rows in HAND.md."""

from pathlib import Path
import argparse
from PIL import Image, ImageDraw
import numpy as np
from movie import (
    INK,
    PANEL,
    WHITE,
    MUTED,
    ICE,
    FIRE,
    BAD,
    GOOD,
    LINE,
    write,
    tx,
    stroke,
    shot,
    phase,
)
from playback import read


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("parallel", type=Path)
    p.add_argument("dex", type=Path)
    p.add_argument("frames", type=Path)
    p.add_argument("out", type=Path)
    opt = p.parse_args()
    enc = write(opt.out, 1600, 900, 20)
    try:
        for seed in (52002, 52004):
            sides = []
            for team, hand, path, col, key in (
                ("Gen3", "Franka Hand", opt.parallel, ICE, "g"),
                ("Gen3", "Dex3-1", opt.dex, FIRE, "d"),
            ):
                d = read(path / f"unfiltered-{seed}.npz")
                sides.append((d, hand, col, opt.frames / f"joint{key}{seed}", phase(d)))
            s = sides[0][0]["report"]["start"]
            if s != sides[1][0]["report"]["start"]:
                raise ValueError("layout mismatch")
            y = s["targets"][0]
            for k in (*range(58, 97), *range(242, 340)):
                t = sides[0][0]["time"][k]
                im = Image.new("RGB", (1600, 900), INK)
                ctx = ImageDraw.Draw(im)
                tx(ctx, 26, 24, "TWIN HOIST    /    TOOL CHANGE", 18, ICE)
                tx(ctx, 26, 58, "Same Gen3, different grip", 37)
                tx(
                    ctx,
                    1558,
                    26,
                    f"SEED   {seed}      /      {t:05.2f} s     ·     1×",
                    22,
                    WHITE,
                    True,
                    "rt",
                )
                tx(
                    ctx,
                    1558,
                    69,
                    "Both drives use the unfiltered speed profile",
                    19,
                    MUTED,
                    False,
                    "rt",
                )
                for j, (d, tool, c, folder, meter) in enumerate(sides):
                    x = 24 + j * 784
                    ctx.rounded_rectangle((x, 129, x + 768, 872), 16, fill=PANEL)
                    tx(ctx, x + 19, 147, tool, 27, c)
                    row = d["ledger"][d["step"][k] - 1]
                    gate = bool(row[5] & 1)
                    tx(
                        ctx,
                        x + 747,
                        157,
                        "A   /   OPEN" if gate else "A   /   CLOSED",
                        19,
                        GOOD if gate else MUTED,
                        True,
                        "rt",
                    )
                    first = k <= 96
                    im.paste(
                        shot(folder, "detail" if first else "player", k, (768, 432)),
                        (x, 195),
                    )
                    if first:
                        tx(
                            ctx,
                            x + 21,
                            659,
                            "LEFT CONTACTS     /     50 ms mean",
                            18,
                            MUTED,
                        )
                        for z, f in enumerate(d["finger_N"][k, 0]):
                            yy = 704 + 50 * z
                            name = (
                                ("Thumb", "Middle", "Index")[z]
                                if j
                                else ("Finger 1", "Finger 2")[z]
                            )
                            tx(ctx, x + 21, yy, name, 21)
                            ctx.rounded_rectangle(
                                (x + 160, yy + 4, x + 579, yy + 15), 4, LINE
                            )
                            if f > 0:
                                ctx.rounded_rectangle(
                                    (
                                        x + 160,
                                        yy + 4,
                                        x + 160 + int(min(float(f) / 10, 1) * 419),
                                        yy + 15,
                                    ),
                                    4,
                                    c,
                                )
                            tx(ctx, x + 745, yy, f"{float(f):.2f} N", 22, c, True, "rt")
                    else:
                        tx(
                            ctx,
                            x + 20,
                            647,
                            "CART CENTRE  /  error along lane",
                            17,
                            MUTED,
                        )
                        tx(
                            ctx,
                            x + 746,
                            646,
                            f"{int(row[1]) - y:+d} mm",
                            20,
                            WHITE,
                            True,
                            "rt",
                        )

                        def line(v):
                            return int(740 - 1.06 * np.clip(v, -54, 54))

                        ctx.rectangle(
                            (x + 21, line(25), x + 746, line(-25)), fill="#204442"
                        )
                        ctx.line((x + 21, 740, x + 746, 740), fill="#447975", width=1)
                        pts = [
                            (
                                x + 21 + int(724 * (a - 242) / 97),
                                line(int(d["ledger"][d["step"][a] - 1, 1]) - y),
                            )
                            for a in range(242, k + 1)
                        ]
                        if len(pts) > 1:
                            ctx.line(pts, fill=c, width=4, joint="curve")
                        stroke(ctx, *pts[-1], 6, c)
                        tx(ctx, x + 21, 816, "BAND   ±25 mm", 18, MUTED)
                        q = meter[k, 0]
                        tx(
                            ctx,
                            x + 744,
                            813,
                            f"HOLD     {q} / 600 ms",
                            21,
                            GOOD if q == 600 else WHITE,
                            True,
                            "rt",
                        )
                enc.stdin.write(im.tobytes())
    finally:
        enc.stdin.close()
    if enc.wait() != 0:
        raise RuntimeError("encoding")
    print("HAND_MOVIE", opt.out.stat().st_size)


if __name__ == "__main__":
    main()
