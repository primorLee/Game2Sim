"""Capture a complete trial at 20 Hz. Optional video uses the policy cameras."""

import argparse
import gzip
import json
from pathlib import Path

from env.arm import FINGERS, HZ, JOINTS
from env.trial import run

FPS = 20
STEP = HZ // FPS


def vec(values):
    return [round(x, 6) for x in values]


def pose(state):
    return vec(state[0]) + vec(state[1])


def snapshot(session):
    w, g = session.world, session.game
    b = w.b
    joints = b.getJointStates(w.robot, JOINTS)
    parts = dict(w.parts)
    axes = {**w.buttons}
    fixtures = {}
    axes["retainer"] = w.gate
    names = {i: k for k, i in {**parts, **axes, **fixtures, "arm": w.robot, "surface": w.table}.items()}
    contacts = []
    for c in b.getContactPoints():
        if c[9] > 0.001:
            contacts.append(
                [
                    names.get(c[1], c[1]),
                    names.get(c[2], c[2]),
                    c[3],
                    c[4],
                    *vec(c[6]),
                    *vec(c[7]),
                    round(c[9], 4),
                ]
            )
    return {
        "tick": g.tick,
        "seconds": round(g.seconds, 6),
        "action": session.action,
        "q": vec(c[0] for c in joints),
        "dq": vec(c[1] for c in joints),
        "hand": pose(b.getLinkState(w.robot, 8)[4:6]),
        "tip": vec(w.tip()),
        "held": [k for k, v in parts.items() if set(FINGERS) <= w.grip_contacts(v)],
        "parts": {k: pose(b.getBasePositionAndOrientation(v)) for k, v in parts.items()},
        "sliders": {k: vec(b.getJointState(v, 0)[:2]) for k, v in axes.items()},
        "contacts": contacts,
        "display": g.display(),
        "source_score": g.source_score(),
        "outcome": g.outcome,
    }


class Capture:
    def __init__(self, args):
        self.args = args
        self.written = 0
        self.out = None
        self.video = None
        self.frame_count = 0
        if args.trace:
            args.trace.parent.mkdir(parents=True, exist_ok=True)
            self.out = gzip.open(args.trace, "wt", encoding="utf-8", compresslevel=6)  # noqa: SIM115 - closed in main
        if args.video:
            from imageio_ffmpeg import write_frames

            args.video.parent.mkdir(parents=True, exist_ok=True)
            self.video = write_frames(
                str(args.video),
                (1280, 720),
                fps=FPS,
                codec="libx264",
                quality=6,
                macro_block_size=1,
                output_params=["-movflags", "+faststart"],
            )
            self.video.send(None)

    def log(self, data):
        if self.out:
            self.out.write(json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n")

    def __call__(self, session):
        g = session.game
        if g.tick % STEP and g.outcome == "playing":
            return
        if g.tick == 0:
            self.log(
                {
                    "seed": self.args.seed,
                    "plan": self.args.plan,
                    "rules_off": self.args.off,
                    "layout": session.scene,
                    "hz": HZ,
                    "record_hz": FPS,
                    "joints": JOINTS,
                    "poses": "world xyz m + xyzw",
                    "camera": "station and hand frame (view/panda_view.py)",
                    "contacts": "body A/B, link A/B, point on B, unit normal on B, force N",
                }
            )
        if self.out:
            data = snapshot(session)
            data["events"] = g.events[self.written :]
            self.written = len(g.events)
            self.log(data)
        if self.video:
            from view.film import compose

            title = "Memory service"
            score = f"{g.progress():g} / 100"
            action = f"{session.action[0]}    |    order {g.scene['order_gb']} GB"
            if g.installed is not None:
                action += f"    |    seated {g.scene['spares'][g.installed]['gb']} GB"
            elif g.returned:
                action += "    |    faulty module returned"
            elif g.removed:
                action += "    |    removing module"
            elif g.released:
                action += "    |    retainer open"
            failure = (
                f"Test failed    /    {g.scene['spares'][g.installed]['gb']} GB fitted, {g.scene['order_gb']} GB requested"
                if g.installed is not None and g.tested
                else g.outcome.replace("_", " ").capitalize()
            )
            end = ""
            if g.outcome != "playing":
                end = "Complete" if g.outcome == "complete" else failure
            frame = compose(
                session.picture(1280, 720),
                session.picture(288, 162, "wrist"),
                title,
                self.args.plan,
                self.args.seed,
                1,
                score,
                f"{g.seconds:.1f} s",
                action,
                end,
            )
            self.video.send(frame)
            self.frame_count += 1
            if end:
                for _ in range(FPS):
                    self.video.send(frame)

    def close(self):
        if self.out:
            self.out.close()
        if self.video:
            self.video.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan")
    parser.add_argument("seed", type=int)
    parser.add_argument("--off", action="append", default=[])
    parser.add_argument("--trace", type=Path)
    parser.add_argument("--video", type=Path)
    args = parser.parse_args()
    if not (args.trace or args.video):
        parser.error("Choose --trace, --video or both")
    writer = Capture(args)
    try:
        result = run(args.plan, args.seed, args.off, observe=writer)
        writer.log({"result": result})
        print(result["completed"], result["seconds"], result["events"][-1], writer.frame_count)
    finally:
        writer.close()


if __name__ == "__main__":
    main()
