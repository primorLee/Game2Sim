"""Independent replay of the exact policy exposures from a recorded trial.

Render at the logged camera sample times, which generally fall *between*
movie frames. Do not pass a gesture name, answer table or slot order to the
decoder. Compare the measured result with the event stream afterwards.
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import mujoco as mj
import numpy as np

HERE = Path(__file__).resolve().parent


def measure(task, path):
    import env.optics as optics
    import env.read_chart as read_chart
    import env.read_panel as read_panel
    import env.registration as registration
    import env.scene as scene
    from env.relay import centroid, decode_track

    with np.load(path, allow_pickle=False) as f:
        meta = json.loads(str(f["metadata"]))
        events = json.loads(str(f["events"]))
        if "cuff_tracks" in f:
            trajectories = json.loads(str(f["cuff_tracks"]))
            for e in events:
                if "track_id" in e:
                    e["track"] = trajectories[e["track_id"]]
        regs = json.loads(str(f["registration"]))
        aim = f["aim_log"]
        ts = f["capture_t"]
        names = f["capture_camera"]
        Q, V = f["capture_qpos"], f["capture_qvel"]
        states = [json.loads(s) for s in f["capture_state"]]
    robot = meta["robot"]
    m = scene.model_for(
        robot, meta["seed"], manual_seed=meta.get("manual_seed", 0), profile=meta["profile"]
    )
    d = mj.MjData(m)
    display = optics.Offscreen(m)
    measured = Counter()
    points = {}
    mismatch = []
    error = []
    margins = []
    obscured = []
    readings = []

    def next_tags(name, epoch, t):
        return [
            e
            for e in events
            if e["event"] in ("message", "masked")
            and e["tag"] == name
            and e["epoch"] == epoch
            and e["t"] >= t - 0.0001
        ]

    def expect(ok, t, why):
        if not ok:
            mismatch.append([round(float(t), 4), why])

    try:
        for i, (t, name, s) in enumerate(zip(ts, names, states)):
            d.time = float(t)
            d.qpos[:] = Q[i]
            d.qvel[:] = V[i]
            mj.mj_forward(m, d)
            rgb = display.observe(d, str(name), s, robot == "mixed")
            epoch = s["seq"]
            measured["exposures"] += 1
            if name == "relay":
                # Passive visibility audit only. These ground truth coordinates
                # are never given to a control policy. Conservatively expand
                # A's circular aperture by the optical marker's bounding sphere.
                camera = d.cam("wrist")
                offset = d.geom("cue_marker").xpos - camera.xpos
                distance = np.linalg.norm(offset)
                forward = -camera.xmat.reshape(3, 3)[:, 2]
                theta = np.arccos(np.clip(forward @ offset / distance, -1.0, 1.0))
                aperture = np.arctan(0.78 * np.tan(np.radians(m.cam("wrist").fovy[0] / 2)))
                radius = m.geom_rbound[m.geom("cue_marker").id]
                margin = np.degrees(theta - aperture - np.arcsin(min(1.0, radius / distance)))
                margins.append(float(margin))
                measured["wrist_may_see_cuff"] += int(margin <= 0.0)
                try:
                    points[float(t)] = centroid(rgb)
                except ValueError:
                    points[float(t)] = None
                measured["cuff_frames"] += 1
            elif name == "wrist":
                j = measured["registration_frames"]
                fine = j > 0
                offset, quality = registration.sense(rgb, fine)
                mm = registration.correction(offset, fine)
                expect(not s["case_open"], t, "registration after opening")
                expect(np.max(abs(offset - regs[j]["delta_px"])) < 0.25, t, "rim localization")
                expect(np.array_equal(np.round(mm), np.round(regs[j]["delta_mm"])), t, "rounded correction")
                measured["registration_frames"] += 1
                expect(
                    np.all(rgb[:, :, 0] == rgb[:, :, 1]) and np.all(rgb[:, :, 0] == rgb[:, :, 2]),
                    t,
                    "A view leaks color",
                )
            elif name == "station":
                frame = read_panel.observer_view(rgb, robot == "mixed")
                if epoch == 0:
                    swapped, colors = read_panel.read_insert(frame, robot == "mixed")
                    scan = next(x for x in events if x["event"] == "scan")
                    layout = next(x["value"] for x in events if x.get("tag") == "layout")
                    expect(
                        colors == scan["slots"] and swapped == (layout == "middle"),
                        t,
                        "slot order or orientation",
                    )
                    measured["bank_scans"] += 1
                else:
                    try:
                        lamp = read_panel.read_light(frame, robot == "mixed")
                        report = next_tags("lamp", epoch, t)
                        expect(report and lamp == report[0]["value"], t, "lamp")
                        measured["lamp_readings"] += 1
                    except read_panel.ObscuredPanel:
                        recent = [
                            e
                            for e in events
                            if e["event"] in ("occlusion", "realign_view") and abs(t - e["t"]) < 1e-5
                        ]
                        expect(len(recent) > 0, t, "unexpected obstruction")
                        if recent and recent[0]["event"] == "realign_view":
                            bearing = read_panel.bearing(frame)
                            measured["visual_corrections"] += 1
                            expect(
                                any(abs(z[0] - t) < 1.0e-5 and z[1] == bearing for z in aim),
                                t,
                                "bearing differs",
                            )
                        measured["lamp_covered"] += 1
            elif name == "reader":
                try:
                    if not s["facing_chart"]:
                        raise read_chart.UnreadableCard("C is turned away")
                    card = read_chart.read(rgb)
                except read_chart.UnreadableCard:
                    measured["unreadable_chart"] += 1
                    obscured.append(round(float(t), 3))
                    expect(
                        any(e["event"] == "obscured" and abs(e["t"] - t) < 1e-5 for e in events),
                        t,
                        "unexpected unreadable chart",
                    )
                    continue
                measured["charts"] += 1
                # Only the audit uses the recorded table, after decoding the image.
                expect(all(v == meta["start"]["layout"][k] for k, v in card.items()), t, "chart symbols")
                heard = {
                    e["tag"]: e["value"]
                    for e in events
                    if e.get("epoch") == epoch
                    and e["event"] == "message"
                    and e["to"] == "C"
                    and e["t"] <= t + 1e-6
                }
                if "cap" in heard:
                    answer = card["manual_color"][heard["cap"]]
                elif "code" in heard and "lamp" in heard:
                    answer = card["manual_dir"][heard["code"]][heard["lamp"]]
                else:
                    answer = "again"
                action = next(
                    (
                        e
                        for e in events
                        if e["event"] == "sign_begin" and e["t"] >= t - 1e-5 and not e["check"]
                    ),
                    None,
                )
                expect(action is not None and action["motion"] == answer, t, "chart to gesture")
                readings.append([round(float(t), 3), int(epoch), answer])
    finally:
        display.close()
    for e in events:
        if e["event"] != "seen":
            continue
        track = [points.get(k) for k in e["times"]]
        if any(k is None for k in track):
            mismatch.append([e["t"], "missing cuff observation"])
            continue
        decoded = decode_track(track)
        if e.get("calibrated"):
            decoded = {"left": "right", "right": "left"}.get(decoded, decoded)
        measured["gestures"] += 1
        measured["gestures_" + decoded] += 1
        expect(decoded == e["motion"], e["t"], "gesture token")
        difference = float(np.max(abs(np.array(track) - np.array(e["track"]))))
        error.append(difference)
        expect(difference <= 2.0, e["t"], "marker trajectory changed by over 2 px")
    return dict(
        seed=meta["seed"],
        robot=robot,
        counts=measured,
        max_pixel_delta=max(error, default=0.0),
        minimum_clearance_deg=round(min(margins), 3),
        chart_obstructions_s=obscured,
        lookups=readings,
        errors=mismatch,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("task", type=Path)
    p.add_argument("--seeds", type=int, nargs="+", default=[0])
    p.add_argument("--output", type=Path)
    p.add_argument("--recordings", type=Path)
    args = p.parse_args()
    task = args.task.resolve()
    sys.path.insert(0, str(task))
    out = args.output or HERE / "observations" / (task.name + "-sensors.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    reports = []
    for seed in args.seeds:
        result = measure(task, (args.recordings or task / "recordings") / f"win-{seed}.npz")
        reports.append(result)
        out.write_text(json.dumps(reports, indent=2) + "\n")
        print(
            result["robot"],
            seed,
            result["counts"]["exposures"],
            "samples",
            result["counts"]["gestures"],
            "gestures",
            result["max_pixel_delta"],
            "px",
            len(result["errors"]),
            "errors",
            flush=True,
        )
    return int(any(r["errors"] for r in reports))


if __name__ == "__main__":
    raise SystemExit(main())
