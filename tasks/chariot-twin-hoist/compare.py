"""Side-by-side views of the same two collection windows. Time is in simulation seconds."""

from movie import (
    INK,
    PANEL,
    MUTED,
    WHITE,
    GOOD,
    BAD,
    ICE,
    FIRE,
    LINE,
    phase,
    write,
    shot,
    stroke,
    tx,
)
from playback import read
from PIL import Image, ImageDraw
from pathlib import Path
import argparse
import numpy as np


def compare(root, out, files):
    a = read(files / "win-52000.npz")
    b = read(files / "lose-52000.npz")
    assert a["report"]["start"] == b["report"]["start"]
    scores = [phase(a), phase(b)]
    s = a["report"]["start"]
    encoder = write(out, 1600, 900, 19)
    try:
        for i, (start, end) in enumerate(((212, 351), (461, 608))):
            for k in range(start, end):
                zgoal = s["heights"][i]
                t = a["time"][k]
                assert t == b["time"][k]
                page = Image.new("RGB", (1600, 900), INK)
                d = ImageDraw.Draw(page)
                tx(d, 28, 21, "TWIN HOIST    /    PAIRED REPLAY", 19, ICE)
                tx(d, 26, 56, "Why does only one gate open?", 37)
                tx(
                    d,
                    989,
                    20,
                    f"STATION {'AB'[i]}     /     {t:05.2f} s     /     1×",
                    22,
                )
                tx(
                    d,
                    989,
                    62,
                    f"Panda pair     ·     seed 52000     ·     lines {s['lines'][0]} + {s['lines'][1]} mm",
                    18,
                    MUTED,
                    False,
                )
                for j, (r, name, key, col) in enumerate(
                    (
                        (a, "Compensate the longer line", "fp", ICE),
                        (b, "Raise both hands equally", "ep", FIRE),
                    )
                ):
                    x = 24 + 784 * j
                    row = r["ledger"][int(r["step"][k]) - 1]
                    l, h = map(int, row[2:4])
                    centre = (l + h) * 0.5
                    d.rounded_rectangle((x, 129, x + 767, 874), 14, fill=PANEL)
                    tx(d, x + 20, 148, name, 25, col)
                    gate = bool(row[5] & (1 << i))
                    tx(
                        d,
                        x + 745,
                        154,
                        "OPEN" if gate else "CLOSED",
                        19,
                        GOOD if gate else MUTED,
                        True,
                        "rt",
                    )
                    page.paste(shot(root / key, "player", k, (768, 432)), (x, 195))
                    a0 = (i == 0 and k >= 290 and k <= 330) or (
                        i == 1 and k >= 539 and k <= 589
                    )
                    if a0:
                        page.paste(
                            shot(
                                root / ("seqp" if j == 0 else "altp"),
                                "pour",
                                k,
                                (328, 185),
                            ),
                            (x + 18, 651),
                        )
                        tx(
                            d,
                            x + 18,
                            843,
                            "Tray close-up    /    same tick",
                            15,
                            MUTED,
                            False,
                        )
                    else:
                        tx(d, x + 20, 655, "AXLE MEAN", 16, MUTED)
                        tx(d, x + 20, 689, f"{centre:g} mm", 32)
                        tx(d, x + 20, 748, "GOAL AT BOTH ENDS", 16, MUTED)
                        tx(d, x + 20, 783, f"{zgoal} ± 14 mm", 25, col)
                    for j0, z in enumerate((l, h)):
                        cy = 675 + 48 * j0
                        tx(d, x + 371, cy - 11, "LR"[j0], 20, MUTED)
                        d.rounded_rectangle((x + 401, cy - 5, x + 618, cy + 5), 5, LINE)
                        d.rectangle((x + 481, cy - 9, x + 537, cy + 9), fill="#286155")
                        c = GOOD if abs(z - zgoal) <= 14 else BAD
                        stroke(
                            d,
                            x + 509 + int(np.clip(2 * (z - zgoal), -107, 107)),
                            cy,
                            8,
                            c,
                        )
                        tx(d, x + 747, cy - 11, f"{z} mm", 21, c, True, "rt")
                    q = scores[j][k, i]
                    tx(d, x + 371, 765, "HOLD", 17, MUTED)
                    tx(
                        d,
                        x + 747,
                        762,
                        f"{q} / 600 ms",
                        22,
                        GOOD if q == 600 else WHITE,
                        True,
                        "rt",
                    )
                    tx(d, x + 371, 815, "GEMS HELD", 17, MUTED)
                    tx(d, x + 747, 809, f"{r['points'][k]} / 6", 24, col, True, "rt")
                encoder.stdin.write(page.tobytes())
    finally:
        encoder.stdin.close()
    if encoder.wait() != 0:
        raise RuntimeError("encoding")
    print("SIDE_BY_SIDE", out.stat().st_size)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("states", type=Path)
    p.add_argument("frames", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    compare(args.frames, args.out, args.states)
