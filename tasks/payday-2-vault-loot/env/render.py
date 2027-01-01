"""Offline RTX playback. Only this module can seek, never a live policy or trial."""

import argparse
from bisect import bisect_right
from pathlib import Path

import numpy as np
from PIL import Image

from env.bank_env import CAMERAS
from env.cameras import looking
from env.recording import read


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
        """Linear translation and joints, shortest-arc normalized quaternions."""
        t = min(max(t, 0), self.end)
        i = max(0, bisect_right(self.times, t) - 1)
        a, b = self.frames[i], self.frames[min(i + 1, len(self.frames) - 1)]
        u = (t - a["t"]) / (b["t"] - a["t"]) if a is not b else 0.0

        def between(key):
            return np.array(a[key]) * (1 - u) + np.array(b[key]) * u

        p0, p1 = (np.array(f["bodies"]) for f in (a, b))
        p1[(p0[:, 3:] * p1[:, 3:]).sum(axis=1) < 0, 3:] *= -1.0
        p = p0 * (1 - u) + p1 * u
        p[:, 3:] /= np.linalg.norm(p[:, 3:], axis=1)[:, None]
        hud = dict(a["hud"], clock=t)
        if b["hud"]["detection"] > hud["detection"]:
            hud["detection"] += u * (b["hud"]["detection"] - hud["detection"])
        # Discrete changes occur at the physics event, even when that falls
        # between two state samples. Use the score that physics reported.
        for e in self.events:
            if a["t"] < e["t"] <= t and e["event"] in ("vault_opened", "bag_secured"):
                for key in ("opened", "score", "benchmark", "bags"):
                    hud[key] = b["hud"][key]
        return {**a, "q": between("q"), "security": between("security"), "bodies": p, "t": t, "hud": hud}


class Projection:
    """A stopped stage receiving only the state logged from the real stepping run."""

    def __init__(self, layout, cameras=CAMERAS, samples=2):
        from env.isaac.app import launch

        launch(True)
        from env.isaac.sim import World

        self.world = World(layout, cameras, samples=samples)
        self.draw = self.world.draw

    def show(self, frame, view, settle):
        import torch

        w = self.world
        w.robot.reset_pose(frame["q"])
        w.security.reset_pose(frame["security"])
        poses = torch.as_tensor(frame["bodies"], dtype=torch.float32)[None]
        w.loose.write_object_link_pose_to_sim(poses)
        w.bank.update(frame["hud"])
        if view is not None:
            eye, at, fov = view[:3]
            self.draw.camera("/World/Overview", eye, looking(eye, at), fov, 16 / 9)
            self.draw.focus(
                "/World/Overview", np.linalg.norm(np.subtract(eye, at)), view[3] if len(view) > 3 else 0.0
            )
        return w.pictures(frames=settle)


def survey(l):
    """Architectural cross section from outside the service facade."""
    m = l["mirror"]
    return (6.017, -7.76 * m, 2.117), (6.091, -0.85 * m, 1.44), 57.5


def facade(projector, visible):
    # Cut the viewing-side facade and express bay at the sill for the survey
    # only. Neither the policy nor an ego frame uses a cutaway.
    for part in ("frontage", "service", "laser_gate"):
        projector.draw.show("/World/interior/" + part, visible)


def camera_times(track):
    """Two measured states on the approaches to the lever and the first lift."""
    grasp = next(e["t"] for e in track.events if e.get("action") == "grasp bag_1")
    lever = next(e["t"] for e in track.events if e["event"] == "vault_opened")
    return [min(track.times, key=lambda t: abs(t - at)) for at in (lever - 0.630, grasp - 0.95)]


def stills(track, projector, out, settle):
    """Three external shots and four native-resolution views from the two mounts."""
    out.mkdir(exist_ok=True, parents=True)
    layout = track.layout
    m = layout["mirror"]
    x, y = layout["bags"][0]
    a, b, _ = layout["pivot"]
    lift = next(e["t"] for e in track.events if e["event"] == "lifted")

    def shot(t, view, n=settle):
        return projector.show(track.sample(t), view, n)

    def write(name, image):
        image = Image.fromarray(image) if isinstance(image, np.ndarray) else image
        assert image.size == (1280, 720) and image.mode == "RGB"
        image.save(out / (name + ".png"))
        print(name, flush=True)

    facade(projector, False)
    wide = shot(11.04, survey(layout), max(settle, 80))["overview"]
    write("issue_01_whole_scene", wide)
    facade(projector, True)
    # These details are in separate rooms. Use one real lens per detail and
    # keep the two lower pictures at the same aspect ratio.
    cash = shot(3.0, ((x - 0.996, y - 0.657 * m, 1.01), (x, y + 0.467 * m, 0.801), 44))["overview"]
    switch = shot(6, ((a - 0.725, b - 0.142 * m, 0.878), (a, b, 0.801), 50))["overview"]
    gate = shot(6, ((5.07, -2.688 * m, 1.366), (6.36, -2.914 * m, 1.135), 60))["overview"]
    plate = Image.new("RGB", (1280, 720), (22, 25, 27))
    plate.paste(Image.fromarray(cash[218:576]), (0, 0))
    for u, frame in [(0, switch), (642, gate)]:
        plate.paste(Image.fromarray(frame).resize((638, 359), Image.Resampling.LANCZOS), (u, 361))
    write("issue_02_objects_closeup", plate)
    angle = ((x - 2.269, y - 1.914 * m, 1.083), (x - 0.5, y + 0.07 * m, 0.696), 45)
    work = shot(lift + 0.523, angle)["overview"]
    write("issue_03_robot_at_work", work)
    pairs = []
    for t in camera_times(track):
        # No crop, lens trick, world camera, annotation or upsampling.
        native = shot(t, None)
        pairs.append(np.hstack((native["robot_head"], native["robot_wrist"])))
    write("issue_04_robot_camera", np.vstack(pairs))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("record", type=Path)
    ap.add_argument("--out", type=Path, default=Path("downloads"))
    ap.add_argument("--samples", type=int, default=4)
    ap.add_argument("--settle", type=int, default=64)
    args = ap.parse_args()
    track = Track(read(args.record))
    if track.seed != 0 or not track.report["completed"]:
        ap.error("the four review cameras require a completed seed-zero recording")
    stills(track, Projection(track.layout, CAMERAS, args.samples), args.out, args.settle)


if __name__ == "__main__":
    main()
