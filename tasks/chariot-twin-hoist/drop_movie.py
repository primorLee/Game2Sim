"""Show the right hand left open through the physical cart drop."""

from pathlib import Path
import argparse
from PIL import Image, ImageDraw
from playback import read
from movie import INK, WHITE, MUTED, PANEL, ICE, FIRE, BAD, LINE, GOOD, tx, write, shot


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    p.add_argument("frames", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    d = read(a.run)
    assert d["report"]["notes"] == "fallen_cart"
    enc = write(a.out, 1280, 720, 23)
    try:
        for k, t in enumerate(d["time"]):
            img = Image.new("RGB", (1280, 720), INK)
            c = ImageDraw.Draw(img)
            tx(c, 22, 17, "TWIN HOIST     /     LOSS OF SUPPORT", 16, ICE)
            tx(c, 22, 44, "Leave the second hand open", 27)
            tx(
                c,
                1256,
                30,
                f"Panda pair     /     seed {d['report']['seed']}     /     {t:05.2f} s",
                20,
                WHITE,
                True,
                "rt",
            )
            cam = "hero" if t < 7.1 else "player"
            img.paste(shot(a.frames, cam, k, (930, 523)), (22, 95))
            c.rounded_rectangle((971, 95, 1258, 618), 13, fill=PANEL)
            tx(c, 988, 116, "RIGHT WRIST", 16, MUTED)
            img.paste(shot(a.frames, "right", k, (254, 143)), (988, 154))
            r = d["ledger"][max(0, d["step"][k] - 1)]
            for j, color in enumerate((ICE, FIRE)):
                y = 329 + 126 * j
                tx(c, 989, y, "LEFT" if j == 0 else "RIGHT", 16, color)
                f = min(d["finger_N"][k, j])
                tx(c, 1241, y, f"{float(f):.2f} N", 20, color, True, "rt")
                tx(c, 989, y + 43, "AXLE END", 14, MUTED)
                tx(
                    c,
                    1241,
                    y + 38,
                    f"{r[2 + j]} mm",
                    23,
                    BAD if r[2 + j] < 135 else WHITE,
                    True,
                    "rt",
                )
                c.line((989, y + 90, 1240, y + 90), fill=LINE, width=2)
            tx(c, 989, 573, "Lower of two pad loads", 15, MUTED, False)
            tx(
                c,
                24,
                647,
                "Drop threshold   /   135 mm at either end"
                if t >= 7.1
                else "Both bases receive the same plan",
                22,
                FIRE if t >= 7.1 else WHITE,
            )
            tx(
                c,
                1256,
                651,
                "500 Hz contacts    /    50 ms means    /    1×",
                17,
                MUTED,
                True,
                "rt",
            )
            enc.stdin.write(img.tobytes())
    finally:
        enc.stdin.close()
    if enc.wait() != 0:
        raise RuntimeError("encoding")
    print("DROP_MOVIE", a.out.stat().st_size)


if __name__ == "__main__":
    main()
