"""Audit live sensor shapes, mount poses and imagery against the headless seed-zero trajectory."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from env.recording import read
from env.render import Track, robot_mosaic
from env.rules import ROBOTS
from env.temple_env import CAMERAS, TempleEnv
from policies.plans import cooperate_and_hold


def capture(source, out):
    track = Track(read(source))
    if track.seed or track.plan != "cooperate_and_hold" or track.events[0]["off"]:
        raise ValueError("use the seed 0 win for the live and offline comparison")
    out.mkdir(parents=True, exist_ok=True)
    refs = {f["t"]: f for f in track.frames}
    marks = {
        2.65: "lanes",
        4.70: "approach",
        6.35: "lift",
        18.2: "transfer",
        37.85: "lever",
        52.8: "second_pair",
        67.35: "ballast",
        81.35: "exit",
    }
    env = TempleEnv(0, render=True)
    metrics = {}

    def audit(e):
        t = e.hud()["clock"]
        if t not in marks:
            return
        name = marks[t]
        obs = e.observe(render=True)
        if set(obs) != {"hud", "robots", "rgb"} or set(obs["robots"]) != set(ROBOTS):
            raise RuntimeError("unexpected observation keys")
        images = obs["rgb"]
        if set(images) != set(CAMERAS):
            raise RuntimeError("missing sensor")
        for camera, (width, height) in CAMERAS.items():
            pixels = images[camera]
            if (
                pixels.dtype != np.uint8
                or pixels.shape != (height, width, 3)
                or pixels.std() < 8
            ):
                raise RuntimeError("invalid sensor " + camera)
        q = np.array([obs["robots"][r]["q"] for r in ROBOTS])
        reference = refs[t]
        delta = np.abs(q - reference["q"])
        change = np.abs(e._world.poses[:, :3] - np.asarray(reference["bodies"])[:, :3])
        metrics[name] = {
            "t": t,
            "max_joint_delta": float(delta.max()),
            "max_body_translation_delta_m": float(change.max()),
            "hud_matches": reference["hud"] == obs["hud"],
        }
        if max(delta.max(), change.max()) > 0.003 or not metrics[name]["hud_matches"]:
            raise RuntimeError(
                f"live and recorded state disagree at {t} s: {metrics[name]}"
            )
        Image.fromarray(images["overview"]).save(out / (name + "_overview.png"))
        path = "issue_04_robot_camera" if name == "approach" else name + "_eyes"
        Image.fromarray(robot_mosaic(images)).save(out / (path + ".png"))
        print(name, metrics[name], flush=True)

    env._monitor = audit
    cooperate_and_hold(env)
    if (
        len(metrics) != len(marks)
        or not env._game.completed
        or env._game.seconds != track.end
    ):
        raise RuntimeError("rendering altered the result or missed a checkpoint")
    (out / "live.json").write_text(
        json.dumps(metrics, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("record", type=Path)
    p.add_argument("--out", type=Path, default=Path("recordings/cameras"))
    args = p.parse_args()
    capture(args.record, args.out)
