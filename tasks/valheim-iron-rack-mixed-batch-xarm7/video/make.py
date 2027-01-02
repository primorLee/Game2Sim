"""Make a pair of RGB views from a verified, timestamped result. No physics resimulation."""

import argparse
import csv
import json
import sys
from pathlib import Path

import deck
import numpy as np
from pairview.editor import edit, record
from pairview.timing import Cut, digest, need, timeline
from PIL import Image


def load_trial(root, condition, seed):
    from audit import verify
    from env.pipeline.tape import Tape

    name = json.loads((root / "env/variant.json").read_text())["model"]
    with (root / "results/trials.csv").open() as fh:
        matches = [
            r
            for r in csv.DictReader(fh)
            if r["condition"] == condition and int(r["seed"]) == seed
        ]
    need(len(matches) == 1, "The table must contain exactly one such row")
    row = matches[0]
    file = root / "recordings" / f"{condition}-{seed}.npz"
    verify(file, row, name)
    return Tape(file), row, digest(file)


def markers(t):
    events = [dict(tick=round(100 * e["t"]), name=e["event"]) for e in t.meta["events"]]
    prev = None
    for i, tick in enumerate(t.ticks):
        phase = t.phase(i)
        if phase != prev:
            if phase.endswith(("• grip", "• release")) or phase in (
                "Open the drawer",
                "Push into the firebox",
                "Press",
            ):
                events.append(dict(tick=int(tick), name=phase))
            prev = phase
    return sorted(events, key=lambda e: e["tick"])


def tracking(t):
    m = t.meta
    ids = [m["geom_body"][p[0]] for p in m["pads"]]
    middle = t.data("xpos", slice(None))[:, ids].mean(axis=1)
    # A symmetric kernel reduces wobble during wheel braking. Only this spectator
    # camera uses neighboring positions. The robot view is always instantaneous.
    kernel = np.exp(-0.5 * (np.arange(-24, 25) / 9) ** 2)
    kernel /= kernel.sum()
    return np.array(
        [np.convolve(np.pad(c, 24, mode="edge"), kernel, "valid") for c in middle.T]
    ).T


def run(root, dest, plan, seed, preview=False, stills=False, samples=None, info=False):
    sys.path.insert(0, str(root))
    import story

    from env.pipeline.camera import Camera, sensor
    from env.rules import Game

    t, row, sha = load_trial(root, plan, seed)
    model = t.meta["robot"]
    h = t.hud[-1]
    m = dict(
        version=1,
        trial=f"{row['task_id']}/{plan}/{seed}",
        source_sha256=sha,
        player="observer",
        robot=t.meta["views"]["wrist"],
        model=model,
        plan=plan,
        goal=story.GOAL,
        seed=seed,
        hz=100,
        fps=20,
        end=int(t.ticks[-1]),
        limit=Game.limit,
        events=markers(t),
        fast=4,
        hold=48,
        canvas=list(deck.SIZE),
        final_score=h["score"],
        final_points=h["benchmark"],
        result=row["notes"],
    )
    cuts = timeline(m)
    check = dict(
        name=m["trial"],
        events=len(m["events"]),
        time_s=(len(cuts) + m["hold"]) / m["fps"],
        result=m["result"],
        score=m["final_score"],
        points=m["final_points"],
    )
    print(json.dumps(check), flush=True)
    if info:
        return
    s = story.Scene(model, seed, Game(t.meta["off"]))
    path = tracking(t)
    camera = Camera(s)

    def render(cut):
        i = cut.frame
        need(t.ticks[i] == cut.tick, "Camera and trial clocks disagree")
        hud = t.restore(s, i)
        view = story.angle(s, hud, path[i])
        # This backend permits one readback at a time. No physics step or pose
        # change occurs between these two requests on the same retained scene.
        a = Image.fromarray(camera.draw(s, hud, {"player": (*deck.SIZE, view)})["player"])
        b = Image.fromarray(
            camera.draw(s, hud, {"wrist": (800, 450, sensor(s, "wrist"))})["wrist"]
        )
        p = record(m, cut, "player", a, [0, 0, *deck.SIZE])
        r = record(m, cut, "robot", b, list(deck.INSET))
        for item in (p, r):
            item.update(score=hud["score"], points=hud["benchmark"], phase=t.phase(i))
        p.update(hud=hud)
        return a, b, p, r

    def compose(m, cut, a, b, p, r):
        return deck.compose(m, cut, a, b, p, r, story)

    try:
        dest.mkdir(parents=True, exist_ok=True)
        if stills:
            shots = story.stills(s, t)
            index = {}
            for name, (i, cam) in shots.items():
                hud = t.restore(s, i)
                view = sensor(s, cam) if isinstance(cam, str) else cam
                size = (800, 450) if isinstance(cam, str) else (1920, 1080)
                array = camera.draw(s, hud, {"still": (*size, view)})["still"]
                pic = Image.fromarray(array)
                pic.save(dest / (name + ".jpg"), quality=94, subsampling=0, optimize=True)
                index[name] = dict(
                    source=m["trial"],
                    time=hud["clock"],
                    source_frame=int(i),
                    action=t.phase(i),
                    score=hud["score"],
                    points=hud["benchmark"],
                    view=s.views[cam] if isinstance(cam, str) else m["player"],
                )
            (dest / "stills.json").write_text(
                json.dumps(index, indent=2, ensure_ascii=False) + "\n"
            )
        elif samples:
            for when in samples:
                i = (
                    len(t.ticks) - 1
                    if when == "end"
                    else int(np.argmin(abs(t.ticks - float(when) * 100)))
                )
                cut = Cut(i, int(t.ticks[i]), 1 if i != len(t.ticks) - 1 else 0)
                img = compose(m, cut, *render(cut))
                img.save(dest / (when + ".jpg"), quality=95)
                print(when, t.phase(i), flush=True)
        else:
            print(edit(dest, m, render, compose, limit=5 * m["fps"] if preview else None))
    finally:
        camera.close()
        s.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--task", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument(
        "--plan", default="win", choices=("win", "lose", "shortcut", "lose_rule_off")
    )
    parser.add_argument("--seed", type=int, default=0)
    l = parser.add_mutually_exclusive_group()
    l.add_argument("--preview", action="store_true")
    l.add_argument("--info", action="store_true")
    l.add_argument("--stills", action="store_true")
    l.add_argument("--samples", nargs="+")
    args = parser.parse_args()
    run(
        args.task.resolve(),
        args.output,
        args.plan,
        args.seed,
        args.preview,
        args.stills,
        args.samples,
        args.info,
    )
