"""Play recorded positions into an offline RTX stage. No trial or policy imports this module."""

import argparse
import time
from bisect import bisect_right
from pathlib import Path

import numpy as np
from PIL import Image

from env.cameras import looking
from env.recording import read, sample_hud
from env.rules import BASINS, GEMS
from env.temple_env import CAMERAS


class Track:
    def __init__(self, data):
        self.frames = data["frames"]
        self.times = [f["t"] for f in self.frames]
        self.layout = data["report"]["start"]["layout"]
        self.end = self.times[-1]
        self.seed = data["seed"]
        self.plan = data["plan"]
        self.report = data["report"]
        self.events = self.report["events"]

    def sample(self, t):
        """Linear positions and shortest-arc normalized quaternion interpolation at film cadence."""
        i = max(0, bisect_right(self.times, t) - 1)
        a, b = self.frames[i], self.frames[min(i + 1, len(self.times) - 1)]
        u = (t - a["t"]) / (b["t"] - a["t"]) if a != b else 0.0
        q = np.array(a["q"]) * (1.0 - u) + np.array(b["q"]) * u
        p0, p1 = (np.array(f["bodies"]) for f in (a, b))
        p1[(p0[:, 3:] * p1[:, 3:]).sum(axis=1) < 0, 3:] *= -1.0
        p = p0 * (1.0 - u) + p1 * u
        p[:, 3:] /= np.linalg.norm(p[:, 3:], axis=1)[:, None]
        return {
            **a,
            "q": q,
            "bodies": p,
            "t": t,
            "hud": sample_hud(a["hud"], self.events, t),
        }


class Projection:
    """Set recorded states with the physics clock stopped. No commands, simulation steps or scoring."""

    def __init__(self, layout, cameras, samples=2):
        from env.isaac.app import launch

        launch(True)
        from env.isaac.sim import World

        self.world = World(layout, cameras, samples=samples)
        self.draw = self.world.draw
        width, height = cameras["overview"]
        self.aspect = width / height

    def show(self, frame, view, settle):
        import torch

        w = self.world
        for r, q in zip(w.robots, frame["q"]):
            r.reset_pose(q)
        poses = torch.as_tensor(frame["bodies"], dtype=torch.float32)[None]
        w.loose.write_object_link_pose_to_sim(poses)
        w.temple.update(frame["t"], frame["hud"], frame["bodies"])
        if view is not None:
            eye, at, fov = view[:3]
            self.draw.camera("/World/Overview", eye, looking(eye, at), fov, self.aspect)
            distance = np.linalg.norm(np.subtract(eye, at))
            self.draw.focus(
                "/World/Overview", distance, view[3] if len(view) == 4 else 0.0
            )
        return w.pictures(frames=settle)


def moment(track, event, n=0):
    return [e["t"] for e in track.events if e["event"] == event][n]


def objects(layout):
    s = layout["stations"]
    for name in GEMS[:2]:
        x, y = s[name]
        yield name, ((x + 0.260, y + 0.198, 1.08), (x - 0.01, y, 1.047), 44.0)
    x, y = s[BASINS[0]]
    yield "reliquary", ((x - 0.52, y - 0.36, 1.19), (x, y, 0.68), 46.0)
    x, y = s["temple_lever"]
    yield "lever", ((x - 0.561, y - 0.493, 1.126), (x - 0.042, y, 0.913), 52.5)
    x, y = s["hold_button_a"]
    yield "button", ((x - 0.917, y - 0.741, 0.92), (x, y, -0.084), 50.0)
    x, y = s["stone_crate"]
    yield "crate", ((x - 0.83, y - 0.602, 0.67), (x, y, 0.175), 43.0)


def work_view(layout):
    sign = layout["side"]
    x = layout["doors"]["gate_a"][0]
    return (x - 2.66, -sign * 2.71, 2.16), (x - 1.46, sign * 0.44, 0.49), 47.5


def robot_mosaic(views):
    """Native sensor pixels without a crop, overlay, camera move or resolution change."""
    return np.vstack(
        [
            np.hstack([views[f"{role}_{cam}"] for cam in ("head", "wrist")])
            for role in ("fire", "water")
        ]
    )


def keyframes(projector, track, output, settle=42, proofs=False):
    """Contact sheets use only the cameras of the same assembly and the original recorded poses."""
    from env.cameras import overview

    output.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()

    def take(t, view, frames):
        return projector.show(track.sample(t), view, frames)

    def save(name, rgb):
        path = output / (name + ".png")
        Image.fromarray(rgb).save(path)
        print(
            f"{path} {rgb.shape} mean={np.mean(rgb):.1f} elapsed={time.monotonic() - start:.1f}",
            flush=True,
        )

    scene = take(2.66, overview(track.layout), max(68, settle))["overview"]
    save("issue_01_whole_scene", scene)
    panels = []
    for i, (name, view) in enumerate(objects(track.layout)):
        # Show both live carries just after lift, with the contact faces visible.
        t = moment(track, "gem_lifted", 1) + 0.80 if name in GEMS else 1.12
        rgb = take(t, view, settle)["overview"]
        if proofs:
            save("detail_" + name, rgb)
        w = (426, 428, 426)[i % 3]
        part = Image.fromarray(rgb[:, 640 - w : 640 + w]).resize(
            (w, 360), Image.Resampling.LANCZOS
        )
        panels.append(np.asarray(part))
    save(
        "issue_02_objects_closeup",
        np.vstack((np.hstack(panels[:3]), np.hstack(panels[3:]))),
    )
    crossing = moment(track, "gate_a_crossed") - 1.46
    save(
        "issue_03_robot_at_work",
        take(crossing, work_view(track.layout), settle)["overview"],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("--out", type=Path, default=Path("downloads"))
    parser.add_argument("--samples", type=int, choices=(2, 4), default=4)
    parser.add_argument("--settle", type=int, default=42)
    parser.add_argument("--proofs", action="store_true")
    args = parser.parse_args()
    track = Track(read(args.record))
    renderer = Projection(track.layout, {"overview": CAMERAS["overview"]}, args.samples)
    keyframes(renderer, track, args.out, args.settle, args.proofs)


if __name__ == "__main__":
    main()
