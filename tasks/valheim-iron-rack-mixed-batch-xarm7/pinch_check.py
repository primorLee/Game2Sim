"""Track the width of the first lox on the way to the rack.

Use the same three predefined points on all three robots. Optionally render
three detail views at a constant distance and angle from the current centre.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from env.cuts import RADIUS
from env.layout import PORTIONS
from env.pipeline.session import variant
from env.pipeline.tape import Tape

ROOT = Path(__file__).resolve().parent


def inspect(tape):
    if (tape.meta["robot"], tape.meta["seed"], tape.meta["plan"]) != (
        variant(),
        0,
        "win",
    ):
        raise ValueError("Use this model's reference win")
    idx = PORTIONS.index("L1")
    if tape.meta["objects"][idx + 1] != "L1":
        raise ValueError("Unknown flex order")
    data = tape.frames
    for label, phase in [("start", "approach"), ("grip", "carry"), ("clear", "clear")]:
        caption = "L1 to rack • " + phase
        rows = np.flatnonzero(data["action"] == tape.meta["phases"].index(caption))
        i = int(rows[round((len(rows) - 1) * 0.5)] if phase == "carry" else rows[-1])
        if tape.hud[i]["state"]["L1"] != "raw":
            raise ValueError("This comparison is only for raw lox")
        mesh = tape.data("vertices", i).reshape(len(PORTIONS), 27, 3)[idx]
        width = np.linalg.norm(mesh[22] - mesh[4]) + 2 * RADIUS
        lo, hi = data["offset"][i : i + 2]
        cut = data["flex"][lo:hi, :2] == idx
        partners = data["pair"][lo:hi][cut[:, ::-1]]
        counts = [int(np.isin(partners, side).sum()) for side in tape.meta["pads"]]
        held = bool(data["held"][i] & (1 << (idx + 1)))
        if label == "grip":
            if not (held and all(counts) and sum(counts) == len(partners)):
                raise ValueError("Missing two-sided unsupported grip")
        elif held or any(counts) or not len(partners):
            raise ValueError("Expected supported rest with both fingers clear")
        yield {
            "picture": "lox-" + label + ".jpg",
            "frame": i,
            "tick": int(tape.ticks[i]),
            "phase": caption,
            "width_mm": round(float(width) * 1000, 3),
            "contacts_at_pads": counts,
            "other_contacts": len(partners) - sum(counts),
        }


def pictures(tape, records, folder):
    from PIL import Image
    from env.detect import Hearth
    from env.pipeline.camera import Camera, look
    from env.rules import Game

    folder.mkdir(parents=True, exist_ok=True)
    sim = Hearth(variant(), 0, Game())
    camera = Camera(sim)
    try:
        for row in records:
            hud = tape.restore(sim, row["frame"])
            centre = sim.at("L1")
            view = look(centre + np.array([0.0, 0.214, 0.123]), centre, 18.2)
            rgb = camera.draw(sim, hud, {"detail": (960, 540, view)})["detail"]
            Image.fromarray(rgb).save(folder / row["picture"], quality=95)
    finally:
        camera.close()
        sim.close()


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument(
        "--frames", type=Path, help="save three close views in this folder"
    )
    arg.add_argument("--file", type=Path, default=ROOT / "recordings/win-0.npz")
    opt = arg.parse_args()
    tape = Tape(opt.file)
    rows = list(inspect(tape))
    a, b, c = (r["width_mm"] for r in rows)
    if not (b < a and b < c):
        raise ValueError("Expected a narrower profile in the grip")
    if opt.frames:
        pictures(tape, rows, opt.frames)
    print(
        json.dumps(
            {"model": variant(), "item": "L1", "seed": 0, "frames": rows}, indent=2
        )
    )


if __name__ == "__main__":
    main()
