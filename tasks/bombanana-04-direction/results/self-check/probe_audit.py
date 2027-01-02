"""Verify the physical path from pressure samples to packets in saved trajectories.

The auditor may inspect evaluator-only state. The policy does not receive it.
This script needs only NumPy. No simulation, rendering or assumed answer lookup.
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

BOOK = {1: 1, 3: 2, 9: 3, 25: 4, 17: 5, 11: 6, 27: 7, 19: 8, 10: 9}


def check(file):
    with np.load(file, allow_pickle=False) as d:
        m = json.loads(str(d["metadata"]))
        ev = json.loads(str(d["events"]))
        trace = d["tactile"]
        commands = d["motor_commands"]
        q = d["encoder_before"]
        n = len(trace)
        assert int(d["controller_hz"]) == 100
        assert n == len(commands) == len(q) and q.shape == commands.shape
        assert n == round(float(d["t"][-1]) * 100)
        assert np.allclose(np.arange(1, n + 1) * 0.01, trace[:, 0], atol=1.0e-6, rtol=0.0)
        assert all(x.startswith(("A_", "B_", "C_")) for x in m["robot_motors"])
        assert len(m["robot_motors"]) + 6 == len(m["actuators"])
        assert np.isfinite(trace).all() and np.isfinite(q).all() and np.isfinite(commands).all()
        assert min(trace[:, 1]) >= 0.0
        want = [m["actuators"].index(k) for k in m["robot_motors"]]
        frames = np.rint(d["t"] * 100).astype(int)
        assert np.array_equal(commands[frames[1:] - 1], d["ctrl"][1:, want])
        actual = [m["qposadr"][m["joints"].index(k)] for k in m["encoder_joints"]]
        assert np.array_equal(q[frames[:-1]], d["qpos"][:-1, actual])
        ids = d["capture_camera"]
        xt = d["capture_t"]
        activation = next(e["t"] for e in ev if e["event"] == "lid_open")
        assert sum(ids == "wrist") >= 2 and xt[ids == "wrist"].max() < activation
        contact = d["contacts"]
        measured = []
        bits = []
        requests = 0
        scans = 0
        last = None
        geom = m["geoms"]
        # Verify motion against contact vectors at the coarser video rate too.
        hits = 0
        positive = 0
        force_high = 0.0
        force_low = 9999
        contact_t = d["t"]
        code_count = 0
        for e in ev:
            if e["event"] == "touch_bit":
                stop = int(round(e["t"] * 100))
                window = trace[stop - 5 : stop]
                assert len(window) == 5 and all(window[:, 2] == e["dot"])
                nforce = float(np.median(window[:, 1]))
                bit = 0 if nforce < 0.055 else 1 if nforce >= 0.32 else -1
                assert bit == e["bit"], (e["t"], nforce, e["bit"])
                bits.append((e["dot"], bit))
                measured.append(nforce)
                if bit == 1:
                    force_low = min(force_low, nforce)
                    positive += 1
                    i = np.argmin(abs(contact_t - (e["t"] - 0.025)))
                    same = any(
                        set((geom[int(h[0])], geom[int(h[1])])) == {"A_probe", "pin" + str(e["dot"])}
                        for h in json.loads(contact[i])
                    )
                    hits += int(same)
                    assert same, (e["t"], e["dot"], "no physical contact in the nearest frame")
                if bit == 0:
                    force_high = max(force_high, nforce)
            if e["event"] == "touch_read":
                assert [k for k, b in bits] == [0, 1, 2, 5, 4, 3]
                want = BOOK.get(sum(b << k for k, b in bits)) if all(b >= 0 for k, b in bits) else None
                assert want == e["value"]
                real = m["start"]["layout"]["clues"][e["direction"]][0]
                assert want == real, (e["t"], want, real)
                last = want
                bits = []
                scans += 1
                code_count += int(want is not None)
            if e["event"] in ("masked", "message") and e.get("tag") == "code":
                assert e["sender"] == "A" and e["to"] == "C"
                assert str(last) == e["value"]
                requests += 1
                last = None
        assert code_count == requests and not bits
        assert positive == hits
        assert scans >= 4
        states = [json.loads(v) for v in d["states"]]
        mount = m["start"]["fixture"]
        residual_mm = np.linalg.norm(
            np.array([mount["x"], mount["y"]]) * 1000 + states[-1]["correction_mm"]
        )
        assert residual_mm < 0.8
        assert ev[-1]["status"] == "cleared" and ev[-1]["score"] == 8
        # Include a final key that ended the trial during the extension itself.
        extra = 0
        for i, event in enumerate(ev):
            if event["event"] == "short_stroke":
                next_press = next(
                    k
                    for k in ev[i + 1 :]
                    if k["event"] in ("pad_press", "wrong_direction", "press_not_registered")
                )
                assert next_press["event"] == "pad_press" and next_press["input_direction"] == event["axis"]
                extra += 1
        assert len([e for e in ev if e["event"] == "pad_press"]) == 4
        return dict(
            model=m["robot"],
            seed=m["seed"],
            steps_100hz=n,
            role_motors=len(want) if isinstance(want, list) else len(m["robot_motors"]),
            scans=scans,
            contact_samples=len(measured),
            raised_hits=positive,
            unraised=len(measured) - positive,
            measured_min_raised_N=round(force_low, 6),
            measured_max_clear_N=round(force_high, 6),
            pressure_packets=requests,
            mount_mm=round(float(np.linalg.norm([mount["x"], mount["y"]]) * 1000), 4),
            residual_mm=round(float(residual_mm), 4),
            extra_presses=extra,
            head_realignments=sum(e["event"] == "realign_view" for e in ev),
            camera_exposures=len(ids),
            wrist_after_open=int(sum(xt[ids == "wrist"] >= activation)),
        )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("task", type=Path)
    cli.add_argument("--seeds", type=int, nargs="+", default=list(range(16)))
    cli.add_argument("--output", type=Path)
    a = cli.parse_args()
    out = a.output or Path(__file__).resolve().parent / "observations" / (a.task.name + "-pressure.csv")
    rows = [check(a.task / "recordings" / f"win-{seed}.npz") for seed in a.seeds]
    with out.open("w", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(
        a.task.name,
        len(rows),
        "wins",
        sum(r["scans"] for r in rows),
        "reads",
        sum(r["raised_hits"] for r in rows),
        "contacts",
    )


if __name__ == "__main__":
    main()
