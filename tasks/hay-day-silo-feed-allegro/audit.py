"""Verify event ledgers and either the shipped dataset or a fresh local replay."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from env.layout import layout
from env.rules import HZ

CONDITIONS = {
    "win": ("success", 4),
    "lose": ("silo_deadlock", 2),
    "lose_rule_off": ("success", 4),
    "shortcut": ("stopped", 3),
}


def ledger(row, events, cfg):
    condition = row["condition"]
    end, score = CONDITIONS[condition]
    w, c = (2, 0) if cfg["preload"] == "W" else (0, 2)
    assert events[0]["preload"] == cfg["preload"] and events[0]["event"] == "initial"
    assert events[0]["t"] == 0 and events[-1]["event"] == end
    assert row["timed_out"] == "0" and not row["prohibited_action"]
    assert int(row["completed"]) == (end == "success")
    assert float(row["seconds"]) == round(events[-1]["t"], 3)
    assert (
        float(row["source_score"]) == score
        and float(row["benchmark_score"]) == 25 * score
    )
    n = 0
    received = set()
    lifted = set()
    held = []
    order = []
    times = []
    states = []
    for k, e in enumerate(events):
        action = e["event"]
        tick = round(e["t"] * HZ)
        assert tick / HZ == e["t"] and (not k or tick >= times[-1])
        times.append(tick)
        if action in ("admit", "lift", "held_on_scale"):
            slot = e["slot"]
            assert type(slot) is int and 0 <= slot < 5
            if action == "lift":
                assert slot not in lifted and e["air_ticks"] == 12
                lifted.add(slot)
            else:
                assert slot in lifted - received
                if action == "held_on_scale":
                    held.append(slot)
                else:
                    received.add(slot)
                    assert e["crop"] == cfg["crops"][slot]
                    order.append(e["crop"])
                    w += 2 * (e["crop"] == "W")
                    c += 2 * (e["crop"] == "C")
                    assert condition == "lose_rule_off" or w + c <= 4
        elif action == "button":
            assert e["travel_mm"] >= 6 and e["down_ticks"] == 8
            assert events[k + 1]["event"] == "enqueue" and events[k + 1]["t"] == e["t"]
        elif action == "enqueue":
            assert events[k - 1]["event"] == "button" and w >= 2 and c >= 1
            w -= 2
            c -= 1
            n += 1
        else:
            assert (k == 0 and action == "initial") or (
                k == len(events) - 1 and action == end
            )
        assert (w, c, n) == (e["wheat"], e["corn"], e["queued"])
        states.append([w, c, n, *[i in received for i in range(5)]])
    assert n == score
    if condition == "shortcut":
        # A tilted tin can settle on the scale before the fingers finish
        # opening. Earlier holds require a later, separate release window.
        assert len(held) == len(set(held)) and held
        assert {held[-1]} == set(range(5)) - received
        assert set(held[:-1]) <= received
        for slot in held[:-1]:
            touch = next(
                e["t"]
                for e in events
                if e["event"] == "held_on_scale" and e["slot"] == slot
            )
            release = next(
                e["t"] for e in events if e["event"] == "admit" and e["slot"] == slot
            )
            assert round((release - touch) * HZ) >= 32
        assert (w, c) == (0, 1)
    elif condition == "lose":
        assert (w, c) == (4, 0)
    else:
        assert (w, c) == (0, 0) and len(received) == 5
    return "".join(order), np.asarray(times), np.asarray(states)


def sensors(rows, events):
    assert rows.ndim == 2 and rows.shape[1] == 11 and np.isfinite(rows).all()
    windows = {
        "lift": (2, 12),
        "admit": (4, 32),
        "button": (5, 8),
        "held_on_scale": (3, 32),
    }
    for event in events:
        action = event["event"]
        if action not in windows:
            continue
        column, count = windows[action]
        tick = round(event["t"] * HZ)
        window = rows[(rows[:, 1] == event.get("slot", -1)) & (rows[:, 0] <= tick)][
            -count:
        ]
        np.testing.assert_array_equal(
            window[:, 0], np.arange(tick - count + 1, tick + 1)
        )
        assert np.all(window[:, column] >= np.arange(1, count + 1))
        if action == "lift":
            assert np.all(window[:, 6] >= 0.095)
        elif action == "button":
            assert np.all(window[:, 6] >= 0.006)
            assert abs(float(window[-1, 6]) * 1000 - event["travel_mm"]) < 0.0051
        else:
            assert np.all(abs(window[:, 7:11]) <= [0.035, 0.032, 0.020, 0.30])
            if action == "held_on_scale":
                assert window[-1, 4] == 0


def metadata(data, model):
    """Validate the fixed and wrist cameras and the meaning of sensor rows."""
    assert str(data["sensor_columns"]) == (
        "tick slot air touch rest down depth_or_height dx dy speed spin"
    )
    bodies, parents = data["bodies"], data["camera_parent"]
    pos, quat = data["camera_pos"], data["camera_quat"]
    assert parents.ndim == 1 and np.issubdtype(parents.dtype, np.integer)
    assert np.all((parents >= 0) & (parents < len(bodies)))
    np.testing.assert_array_equal(bodies[parents], ["world"] * 6 + ["hand"])
    assert pos.shape == (len(parents), 3) and np.isfinite(pos).all()
    assert quat.shape == (len(parents), 4) and np.isfinite(quat).all()
    np.testing.assert_allclose(np.linalg.norm(quat, axis=1), 1)
    assert len(np.unique(pos, axis=0)) == len(parents)
    if model is not None:
        np.testing.assert_array_equal(parents, model.cam_bodyid)
        np.testing.assert_allclose(pos, model.cam_pos, atol=1e-12, rtol=0)
        np.testing.assert_allclose(quat, model.cam_quat, atol=1e-12, rtol=0)
        np.testing.assert_array_equal(
            bodies, [model.body(i).name for i in range(model.nbody)]
        )
        np.testing.assert_array_equal(
            data["geom_names"], [model.geom(i).name for i in range(model.ngeom)]
        )


def contacts(data, model):
    pairs = data["contact_pairs"]
    offsets = data["contact_offsets"]
    assert (
        len(offsets) == len(data["tick"]) + 1
        and offsets[0] == 0
        and offsets[-1] == len(pairs)
    )
    assert np.all(np.diff(offsets) >= 0)
    names = data["geom_names"]
    assert np.all((pairs >= 0) & (pairs < len(names)))
    frames = np.repeat(np.arange(len(offsets) - 1), np.diff(offsets))
    fingers = data["bodies"][data["geom_bodies"]]
    bilateral = data["bilateral"]
    assert bilateral.shape == (len(offsets) - 1, 5)
    lifted = {
        e["slot"] for e in json.loads(str(data["events"])) if e["event"] == "lift"
    }
    assert set(np.flatnonzero(bilateral.any(axis=0))) == lifted
    for slot in range(5):
        is_lot = names[pairs] == f"lot{slot}"
        hits = []
        for side in (("th_",), ("ff_", "mf_", "rf_")):
            mask = np.any(
                is_lot
                & np.isin(
                    fingers[pairs[:, ::-1]],
                    [name for name in fingers if name.startswith(side)],
                ),
                axis=1,
            )
            hits.append(np.bincount(frames[mask], minlength=len(bilateral)) > 0)
        np.testing.assert_array_equal(hits[0] & hits[1], bilateral[:, slot])
    if model is not None:
        import mujoco as mj

        d = mj.MjData(model)
        np.testing.assert_array_equal(data["geom_bodies"], model.geom_bodyid)
        for i, pose in enumerate(data["qpos"]):
            d.qpos[:] = pose
            mj.mj_fwdPosition(model, d)
            recorded = pairs[offsets[i] : offsets[i + 1]]
            if not np.array_equal(recorded, d.contact.geom):
                raise ValueError(f"contact mismatch at frame {i}")


def archive(data, row, events, cfg, times, states, model):
    assert str(data["plan"]) == row["plan"] and int(data["seed"]) == int(row["seed"])
    assert str(data["disabled"]) == (
        "capacity" if row["condition"] == "lose_rule_off" else ""
    )
    assert json.loads(str(data["events"])) == events
    assert json.loads(str(data["layout"])) == json.loads(json.dumps(cfg))
    ticks = data["tick"]
    # Both slide joints must move under handle contact before the first pickup.
    ids = data["geom_names"][data["contact_pairs"]]
    for joint, verb, handle in ((-2, "push", "shutterbar"), (-1, "pull", "latchbar")):
        phase = np.flatnonzero(data["action"] == verb)
        stroke = data["qpos"][phase, joint]
        assert stroke[0] < 0.025 and stroke[-1] >= 0.11
        window = ids[
            data["contact_offsets"][phase[0]] : data["contact_offsets"][phase[-1] + 1]
        ]
        assert handle in window or handle.replace("bar", "trim") in window

    np.testing.assert_array_equal(
        ticks, np.r_[np.arange(0, times[-1], HZ // 20), times[-1]]
    )
    expected = states[np.searchsorted(times, ticks, side="right") - 1]
    np.testing.assert_array_equal(
        np.column_stack([data[k] for k in ("wheat", "corn", "queued", "admitted")]),
        expected,
    )
    for field, width in (("qpos", 61), ("qvel", 56), ("ctrl", 23)):
        values = data[field]
        assert values.shape == (len(ticks), width) and np.isfinite(values).all()
    assert len(data["action"]) == len(ticks)
    assert data["qpos"].dtype == np.float64
    np.testing.assert_allclose(
        data["qpos"][0, 24:-2].reshape(5, 7)[:, :2], cfg["positions"], atol=0.0001
    )
    metadata(data, model)
    sensors(data["sensors"], events)
    contacts(data, model)


def main(source="dataset", physics=False):
    if not __debug__:
        raise RuntimeError(
            "Run audit.py without Python optimization so checks are active"
        )
    with open("results/trials.csv", encoding="utf-8") as table:
        rows = list(csv.DictReader(table))
    seeds = json.loads(Path("task.json").read_text(encoding="utf-8"))["seeds"]
    count = frames = 0
    for seed in seeds:
        group = [r for r in rows if int(r["seed"]) == seed]
        assert len(group) == 4 and len({r["start"] for r in group}) == 1
        assert {r["condition"] for r in group} == set(CONDITIONS)
        cfg = layout(seed)
        model = None
        if physics:
            from env.scene import build

            model = build(cfg)
        orders = {}
        for row in group:
            condition = row["condition"]
            events = [
                json.loads(line)
                for line in Path(row["trace_ref"])
                .read_text(encoding="utf-8")
                .splitlines()
            ]
            orders[condition], times, states = ledger(row, events, cfg)
            if source == "dataset" and not (
                condition == "win" or (condition == "lose" and seed == 1000)
            ):
                continue
            tag = "lose-capacity" if condition == "lose_rule_off" else condition
            path = Path(source) / f"{tag}-{seed}.npz"
            try:
                with np.load(path, allow_pickle=False) as data:
                    archive(data, row, events, cfg, times, states, model)
                    frames += len(data["tick"])
            except Exception as exc:
                raise ValueError(f"Invalid archive {path}") from exc
            count += 1
        good, bad = orders["win"], orders["lose_rule_off"]
        assert good[:3] == bad[:3] and good[3:] == "CW" and bad[3:] == "WC"
        assert orders["lose"] == bad[:4] and orders["shortcut"] == good[:4]
    print(
        f"{len(seeds)} paired sets, {count} {source} archives, {frames} frames checked"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--source", choices=("dataset", "recordings"), default="dataset"
    )
    parser.add_argument(
        "--physics",
        action="store_true",
        help="Recompute all contacts with the pinned MuJoCo model",
    )
    main(**vars(parser.parse_args()))
