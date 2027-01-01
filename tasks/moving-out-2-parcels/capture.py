"""Record measured state at 20 Hz and film the whole route with two simulator cameras."""

import argparse
import gzip
import json
from contextlib import ExitStack, closing
from pathlib import Path

from env.rules import HZ
from env.stretch import CLOSED
from env.stretch import NAMES as JOINTS
from env.trial import run

FPS = 20
STEP = HZ // FPS


def vec(values):
    return [round(x, 6) for x in values]


def pose(state):
    return vec(state[0]) + vec(state[1])


def snapshot(s):
    w, g = s.world, s.game
    b = w.b
    joints = b.getJointStates(w.robot, w.arm.indices)
    names = {v: k for k, v in w.parts.items()}
    names.update(
        {w.robot: "stretch", w.floor: "floor", w.wall: "wall", w.door: "shutter", w.divider: "divider"}
    )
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
        "action": s.action,
        "q": vec(c[0] for c in joints),
        "dq": vec(c[1] for c in joints),
        "command": vec(w.arm.targets[k] for k in JOINTS),
        "base": pose(w.arm.link_pose("base_link")),
        "tip": vec(w.arm.tip()),
        "head": pose(w.arm.link_pose("camera_color_optical_frame")),
        "wrist": pose(w.arm.link_pose("link_wrist_yaw")),
        "held": [k for k, v in w.parts.items() if w.arm.grip(v)],
        "parts": {k: pose(b.getBasePositionAndOrientation(v)) for k, v in w.parts.items()},
        "contacts": contacts,
        "display": g.display(),
        "credited": sorted(g.delivered),
        "outcome": g.outcome,
    }


class Recorder:
    def __init__(self, args, stream, movie, moments):
        self.args = args
        self.stream = stream
        self.movie = movie
        self.moments = moments
        self.next_frame = 0
        self.written = 0
        self.count = 0

    def log(self, data):
        if self.stream:
            self.stream.write(json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n")

    def __call__(self, s):
        w, g = s.world, s.game
        done = g.outcome != "playing"
        if g.tick % STEP and not done:
            return
        if g.tick == 0:
            self.log(
                {
                    "seed": self.args.seed,
                    "plan": self.args.plan,
                    "rules_off": self.args.off,
                    "layout": s.scene,
                    "hz": HZ,
                    "record_hz": FPS,
                    "joints": JOINTS,
                    "poses": "world xyz m + xyzw",
                    "camera": "station, optical frame and yaw joint in view/stretch.py",
                    "gripper_links": [sorted(group) for group in w.arm.sides],
                    "contacts": "body A/B, link A/B, point on B, unit normal on B, force N",
                }
            )
        if self.stream:
            data = snapshot(s)
            data["events"] = g.events[self.written :]
            self.written = len(g.events)
            self.log(data)
        if self.movie and (g.tick >= self.next_frame or done):
            from view.film import compose

            tool = s.action[0]
            driving = tool in ("drive", "turn")
            speed = 6 if driving else 3
            if done or any(-0.36 <= t - g.seconds <= 2.25 for t in self.moments):
                speed = 1
            self.next_frame = g.tick + STEP * speed
            view = "head" if driving else "wrist"
            phase = {
                "drive": "Carry" if any(w.arm.grip(v) for v in w.parts.values()) else "Approach",
                "reach": "Set arm extension",
                "turn": "Turn in place",
                "fingers": "Close" if s.action[-1] == CLOSED else "Release",
                "lift": "Move the lift",
            }.get(tool, tool)
            action = f"{phase}    /    {view} camera    /    {g.display()['remaining_s']:.1f} s left"
            end = ""
            if done:
                end = (
                    "Complete"
                    if g.outcome == "complete"
                    else ("Time expired" if g.outcome == "deadline" else g.outcome.capitalize())
                )
            score = f"{len(g.delivered)} / {len(s.scene)} loaded"
            frame = compose(
                s.picture(1280, 720),
                s.picture(288, 162, view),
                "Dispatch    /    Bay 04",
                self.args.plan,
                self.args.seed,
                speed,
                score,
                f"{g.seconds:.1f} s",
                action,
                end,
            )
            self.movie.send(frame)
            self.count += 1
            if self.count % 100 == 0:
                print("frames", self.count, "simulation", round(g.seconds, 1), flush=True)
            if done:
                for _ in range(FPS):
                    self.movie.send(frame)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan")
    parser.add_argument("seed", type=int)
    parser.add_argument("--off", action="append", default=[])
    parser.add_argument("--count", type=int, choices=(1, 5), default=5)
    parser.add_argument("--trace", type=Path)
    parser.add_argument("--video", type=Path)
    args = parser.parse_args()
    if not (args.trace or args.video):
        parser.error("Choose --trace, --video or both")
    with ExitStack() as stack:
        stream = movie = None
        moments = []
        if args.trace:
            args.trace.parent.mkdir(parents=True, exist_ok=True)
            stream = stack.enter_context(gzip.open(args.trace, "wt", encoding="utf8", compresslevel=5))
        if args.video:
            from imageio_ffmpeg import write_frames

            # Use a separate timing pass to return to 1x before physical events.
            timing = run(args.plan, args.seed, args.off, count=args.count)
            moments = [
                e["seconds"]
                for e in timing["events"]
                if e["event"] in {"two_finger_lift", "delivered", "deadline", "complete"}
            ]
            args.video.parent.mkdir(parents=True, exist_ok=True)
            movie = stack.enter_context(
                closing(
                    write_frames(
                        str(args.video),
                        (1280, 720),
                        fps=FPS,
                        codec="libx264",
                        quality=6,
                        macro_block_size=1,
                        output_params=[
                            "-movflags",
                            "+faststart",
                            "-maxrate",
                            "1020k",
                            "-bufsize",
                            "1600k",
                        ],
                    )
                )
            )
            movie.send(None)
        recorder = Recorder(args, stream, movie, moments)
        result = run(args.plan, args.seed, args.off, count=args.count, observe=recorder)
        if args.video and result != timing:
            raise RuntimeError("The filming run diverged from its timing pass")
        recorder.log({"result": result})
        print(result["completed"], result["seconds"], result["events"][-1], recorder.count)


if __name__ == "__main__":
    main()
