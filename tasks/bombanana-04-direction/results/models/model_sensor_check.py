"""Decode a player's observations from the recorded poses, separate from the controller.

Usage: python -B model_sensor_check.py <robot-folder> <downloaded-model.npz> [...]
The NPZ is evaluator-only. No module here is imported by the model programs.
"""

import json
import sys
from collections import Counter
from pathlib import Path

import mujoco as mj
import numpy as np


def audit(task, path):
    sys.path.insert(0, str(task.resolve()))
    from env import optics, scene, read_chart, read_panel
    from env.relay import centroid, decode_track

    book = {1: 1, 3: 2, 9: 3, 25: 4, 17: 5, 11: 6, 27: 7, 19: 8, 10: 9}
    with np.load(path, allow_pickle=False) as d:
        meta = json.loads(str(d["metadata"]))
        events = json.loads(str(d["events"]))
        samples = d["tactile"]
        views = d["capture_camera"]
        T = d["capture_t"]
        poses = d["capture_qpos"]
        speeds = d["capture_qvel"]
        states = [json.loads(x) for x in d["capture_state"]]
    robot = meta["robot"]
    assert json.loads((task / "task.json").read_text())["arm_model"] == robot
    assert meta["plan"] in ("play_astra", "play_luna") and not meta["off"]
    m = scene.model_for(robot, meta["seed"], manual_seed=meta["manual_seed"], profile=meta["profile"])
    s = mj.MjData(m)
    r = optics.Offscreen(m)
    points = {}
    colors = None
    charts = []
    lamps = []
    failed = 0
    try:
        for t, name, q, v, state in zip(T, views, poses, speeds, states):
            s.time = float(t)
            s.qpos[:] = q
            s.qvel[:] = v
            mj.mj_forward(m, s)
            a = r.observe(s, str(name), state, robot == "mixed")
            if name == "relay":
                points[round(t, 4)] = centroid(a)
            elif name == "reader":
                assert state["facing_chart"]
                try:
                    charts.append((t, read_chart.read(a)))
                except read_chart.UnreadableCard:
                    failed += 1
            elif name == "station":
                try:
                    pixels = read_panel.observer_view(a, robot == "mixed")
                    if colors is None:
                        swapped, colors = read_panel.read_insert(pixels, robot == "mixed")
                    else:
                        lamps.append((t, read_panel.read_light(pixels, robot == "mixed")))
                except read_panel.ObscuredPanel:
                    failed += 1
            elif name == "wrist":
                assert (
                    not state["case_open"]
                    and np.array_equal(a[:, :, 0], a[:, :, 1])
                    and np.array_equal(a[:, :, 1], a[:, :, 2])
                )
            else:
                raise AssertionError(name)
    finally:
        r.close()
    assert charts and colors is not None
    assert all(page == charts[0][1] for t, page in charts)
    page = charts[0][1]
    cues = {}
    observed = move = digit = None
    bits = {}
    counts = Counter()
    for e in events:
        kind = e["event"]
        if kind == "touch_bit":
            i = round(e["t"] * 100)
            readings = samples[i - 5 : i]
            assert len(readings) == 5 and np.all(readings[:, 2] == e["dot"])
            median = float(np.median(readings[:, 1]))
            bit = 0 if median < 0.055 else 1 if median >= 0.32 else -1
            assert bit == e["bit"]
            bits[e["dot"]] = bit
            counts["finger_samples"] += 5
        if kind == "touch_read":
            assert len(bits) == 6
            digit = book.get(sum(b << k for k, b in bits.items())) if min(bits.values()) >= 0 else None
            assert digit == e["value"]
            bits = {}
        if kind == "seen":
            word = decode_track([points[round(t, 4)] for t in e["times"]])
            assert word == e["motion"]
            counts["recognized"] += 1
            if word in ("left", "right", "up", "down"):
                observed = word
        if kind in ("message", "masked"):
            sender, recipient, tag, word = (e[k] for k in ("sender", "to", "tag", "value"))
            assert sender != "C" and recipient != "B"
            if tag == "layout":
                assert word == ("middle" if swapped else "left")
            if tag == "code":
                assert word == str(digit)
            if tag == "lamp":
                assert [pair for pair in lamps if pair[0] <= e["t"]][-1][1] == word
            if tag == "move":
                assert word == observed and sender == "B" and recipient == "A"
                if kind == "message":
                    move = word
            if kind == "message":
                cues[tag] = word
        if kind in ("pad_press", "color_detent"):
            assert e["actor"] == "A" and e["input_direction"] == move and charts[0][0] <= e["t"]
            if kind == "color_detent":
                assert int(cues["slot"]) - 1 == e["slot"]
                assert colors[e["slot"]] == cues["cap"]
                assert page["manual_color"][cues["cap"]] == move
            else:
                assert page["manual_dir"][cues["code"]][cues["lamp"]] == move
            counts["physical_advances"] += 1
            move = observed = None
            cues.clear()
    assert events[-1]["status"] == "cleared" and counts["physical_advances"] == 8
    return dict(
        plan=meta["plan"],
        robot=robot,
        seed=meta["seed"],
        exposures=len(T),
        uncaptured_readings=failed,
        **dict(counts),
    )


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    for item in sys.argv[2:]:
        print(json.dumps(audit(folder, Path(item))), flush=True)
