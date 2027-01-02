"""Can two roles bypass the reader by memorizing a *previous* printed page?

This is a diagnostic policy outside the official table. It does not import
the generating functions or the evaluation chart. Its memory is decoded once
from a training picture. It uses the same physical skills and allowed packets.
"""

import argparse
import csv
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
TASK = ROOT / "tasks" / "bombanana-04-direction-mixed"
sys.path.insert(0, str(TASK))


def pair(team, memory):
    from env.read_panel import observer_view, read_insert, read_light
    from env.scene import PARK

    s = team.sim
    radio = team.bus
    # A public four-symbol code. B may say only an allowed move word to A.
    # A interprets it as a lamp color, and uses the old printed page.
    code = dict(red="up", blue="left", green="down", yellow="right")
    decode = {v: k for k, v in code.items()}
    s.open()
    s.move("A", PARK["A"], 0.68)
    s.set("B", "Read the four color caps")
    s.look("panel")
    swapped, colors = read_insert(observer_view(s.camera("station"), True), True)
    radio.send("B", "layout", "middle" if swapped else "left")
    s.select_insert(radio.take("A", "layout") == "middle")
    s.auto = True

    def transmit(value):
        while True:
            radio.send("B", "move", value)
            reply = radio.hear("A", "move")
            if reply:
                return reply
            s.hold(0.4)

    for i in sorted(range(4), key=lambda j: ("red", "yellow", "green", "blue").index(colors[j])):
        radio.clear()
        radio.send("B", "slot", i + 1)
        requested = radio.hear("A", "slot")
        if requested is None:
            continue
        move = transmit(memory["manual_color"][colors[i]])
        team.prepare("S" + str(requested))
        s.bank(int(requested) - 1, move)
        team.release()
        s.hold(0.23)
    while not s.game.over:
        team.prepare("D")
        n = s.cue()
        s.move("A", PARK["A"], 0.69)
        s.hold(0.15)
        if not n or s.warning("lamp"):
            team.release()
            s.hold(0.55)
            continue
        s.set("B", "Turn to the active lamp")
        hue = read_light(observer_view(s.camera("station"), True), True)
        radio.clear()
        answer = decode[transmit(code[hue])]
        s.press(memory["manual_dir"][str(n)][answer])
        team.release()
        s.hold(0.22)


def episode(seed, manual_seed, memory):
    from env.relay import Team
    from env.runtime import End, Run

    s = Run("mixed", seed, "memory_pair", manual_seed=manual_seed)
    g = s.game
    try:
        pair(Team(s), memory)
    except End:
        pass
    finally:
        s.finish()
    assert not any(e.get("sender") == "C" or e.get("to") == "C" or e["event"] == "seen" for e in g.events)
    assert not any(frame[1] == "reader" for frame in s.exposures)
    return dict(
        seed=seed,
        manual_seed=manual_seed,
        completed=int(g.completed),
        timeout=int(g.timed_out),
        seconds=g.seconds,
        steps=g.state()["score"],
        strikes=g.strikes,
        ended=g.events[-1]["event"],
        gestures=0,
        reader_exposures=0,
        b_to_a=sum(e["event"] == "message" and e["to"] == "A" for e in g.events),
    )


def main():
    from env.read_chart import read

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--training-frame", type=Path, default=HERE / "observations/C.png")
    cli.add_argument("--seeds", nargs="+", type=int, default=list(range(1, 17)))
    cli.add_argument("--again", action="store_true")
    a = cli.parse_args()
    memory = read(np.asarray(Image.open(a.training_frame).convert("RGB")))
    table = HERE / "interventions" / "memory_pair.csv"
    table.parent.mkdir(exist_ok=True)
    old = {}
    if not a.again and table.exists():
        with table.open() as f:
            old = {(int(row["seed"]), int(row["manual_seed"])): row for row in csv.DictReader(f)}
    for seed in a.seeds:
        for handout in (0, seed):
            if (seed, handout) in old:
                continue
            row = episode(seed, handout, memory)
            old[seed, handout] = row
            with table.open("w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(row))
                w.writeheader()
                w.writerows(old[k] for k in sorted(old))
            print("seed", seed, "key", handout, row["ended"], row["steps"], row["seconds"], flush=True)


if __name__ == "__main__":
    main()
