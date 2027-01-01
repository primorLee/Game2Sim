"""Small integration scenarios. One fresh Isaac Lab context per process."""

import argparse
import hashlib
import json
from pathlib import Path


def probe(scenario, render, output):
    import numpy as np

    from env.bank_env import CAMERAS, ONBOARD, BankEnv
    from env.robot import CONTROL_S, JOINTS
    from env.security import EYE_Z, TARGET_Z

    if scenario == "http":
        from env.server import episode

        bank = episode(20)
        cameras = ONBOARD
    else:
        bank = BankEnv(20, rules_off=["stealth_detection"] if scenario == "block" else [], render=render)
        cameras = CAMERAS
    w = bank._world
    floor = bank._layout
    robot = bank.tools
    result = {"start": bank._start}
    obs = bank.observe()
    assert set(obs) == {"q", "dq", "hud"} and len(obs["q"]) == len(JOINTS)
    assert set(obs["hud"]) == {
        "clock",
        "deadline",
        "detection",
        "opened",
        "bags",
        "score",
        "benchmark",
        "ended",
        "reason",
    }
    if render:
        import carb
        from PIL import Image

        live = bank.observe(render=True)
        assert set(live["rgb"]) == set(w.cameras) == set(w.bank.camera_paths) == set(cameras)
        assert live["q"] == obs["q"] and live["hud"] == obs["hud"]
        result["optics"] = {}
        for name, (width, height) in cameras.items():
            frame = live["rgb"][name]
            assert frame.shape == (height, width, 3) and frame.dtype == np.uint8
            assert frame.std() > 4 and 5 < frame.mean() < 245
            Image.fromarray(frame).save(output.with_name(name + ".png"))
            result["optics"][name] = [width, height]
        settings = carb.settings.get_settings()
        result["renderer"] = settings.get("/rtx/rendermode")
        result["ambient"] = settings.get("/rtx/sceneDb/ambientLightIntensity")
    if scenario == "http":
        from tests.test_server import live as exercise_http

        result["served"] = exercise_http(bank)
    elif scenario == "idle":
        from omni.physx import get_physx_scene_query_interface
        from pxr import UsdPhysics

        query = get_physx_scene_query_interface()
        ray_data = []
        for i, (x, y, _) in enumerate(floor["pillars"]):
            start = (x, 1.35 * floor["mirror"], EYE_Z)
            end = (x, floor["door_y"], TARGET_Z)
            d = np.subtract(end, start)
            hit = query.raycast_closest(start, tuple(d / np.linalg.norm(d)), float(np.linalg.norm(d)))
            assert hit["hit"] and str(hit["collision"]).endswith(f"/bank/pillar_{i}"), hit
            ray_data.append(str(hit["collision"]).rsplit("/", 1)[1])
        x = (floor["pillars"][0][0] + floor["pillars"][1][0]) / 2
        gap = query.raycast_closest((x, 1.1 * floor["mirror"], 1.1), (0.0, -float(floor["mirror"]), 0.0), 2.35)
        assert not gap["hit"], gap
        result["raycast"] = ray_data + ["gap_clear"]
        rig = w.security.rig
        mass = rig.root_physx_view.get_masses().numpy()[0]
        result["guard_kg"] = float(
            sum(v for k, v in zip(rig.body_names, mass) if k not in {"frame", "cctv", "vault_door"})
        )
        result["bag_kg"] = list(map(float, w.moving.get_masses().numpy().ravel()[:5]))
        result["bag_joints"] = []
        for p in w.draw.stage.Traverse():
            if p.IsA(UsdPhysics.Joint):
                j = UsdPhysics.Joint(p)
                rels = j.GetBody0Rel().GetTargets() + j.GetBody1Rel().GetTargets()
                if any("/bag_" in str(t) for t in rels):
                    result["bag_joints"].append(str(p.GetPath()))
        # Exercise the public input interface without advancing the action queue.
        for _ in range(round(60 / CONTROL_S)):
            bank.step(obs["q"])
        f = bank._frames
        for k in ("q", "bodies"):
            a = np.array([frame[k] for frame in f])
            result[k + "_drift"] = float(abs(a - a[0]).max())
        result["pan_span"] = float(np.ptp([frame["security"][4] for frame in f]))
        result["patrol_span"] = float(np.ptp([frame["security"][0] for frame in f]))
        result["meter_peak"] = max(frame["hud"]["detection"] for frame in f)
        result["peak_bump"] = max(frame["guard_contact"] for frame in f)
        result["trace"] = hashlib.sha256(json.dumps(f, sort_keys=True).encode()).hexdigest()
    elif scenario in ("cover", "guard", "cctv"):
        # Three fixed standing positions on the same seed and lane. At the
        # west column wait for a full cycle of both independent observers.
        west, east = floor["pillars"][0][0], floor["pillars"][1][0]
        x = {"cover": west, "guard": 6.70, "cctv": (west + east) / 2}[scenario]
        bank.run(robot.drive(x, floor["door_y"]))
        result["arrived_s"] = bank.hud()["clock"]
        bank.run(robot.wait(22.0, "watch"))
        result["meter_peak"] = max(frame["hud"]["detection"] for frame in bank._frames)
        result["target_error_m"] = abs(float(w.base[0]) - x)
        result["last_seen"] = [bool(b) for b in bank._detectors.seen]
        result["stationary_s"] = bank.hud()["clock"] - result["arrived_s"]
    elif scenario == "laser":
        bank.run(robot.cross(True, express=True))
    elif scenario == "block":
        bank.run(robot.obstruct())
    elif scenario == "lever":
        bank.run(robot.cross(True))
        bank.run(robot.unlock())
        bank.run(robot.wait(2.0))
        result["lever"] = bank._detectors.angle
        result["opening"] = float(abs(w.watch[3]))
        result["released"] = bool(max(w.forces[5]) < 0.05)
    elif scenario == "drop":
        from policies.plans import drop_outside_van

        drop_outside_van(bank)
    elif scenario == "wall":
        x, y, _ = floor["pillars"][0]
        bank.run(robot.drive(x, floor["door_y"]))
        bank.run(robot.drive(x, y, speed=0.20))
        result["distance_to_centre"] = abs(float(w.base[1]) - y)
    result["hud"] = bank.hud()
    result["events"] = bank._game.events
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "scenario", choices=("idle", "laser", "block", "lever", "drop", "wall", "cover", "guard", "cctv", "http")
    )
    ap.add_argument("out", type=Path)
    ap.add_argument("--render", action="store_true")
    args = ap.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    data = probe(args.scenario, args.render, args.out)
    args.out.write_text(json.dumps(data, indent=2) + "\n")
    print(data["hud"])
