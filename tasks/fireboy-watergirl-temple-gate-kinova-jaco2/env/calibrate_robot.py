"""Independent Isaac acceptance probes. Run a separate process per case to rebuild PhysX."""

import argparse
import json
from math import dist, hypot
from pathlib import Path

from env.fixtures import INDEX, PLINTH_Z
from env.layout import RADIUS, REACH, button_distances
from env.robot import BASE_START, CONTROL_S, CRATE_COLUMN, MAX_FORCE, pads
from env.rules import GEMS, PLATES, ROBOTS, value

CASES = (
    "grip",
    "mechanisms",
    "solo_rush",
    "gem_on_button",
    "wrong_element_gem",
    "wedge_gate_a",
    "idle",
    "reset",
    "collision",
    "overheat",
    "short_circuit",
    "solo_latched",
)


def stress(env, result):
    """Measure drift in the moving hand frame. Starts and stops are part of the test."""
    w = env._world
    opening = [robot.opening() for robot in w.robots]
    width = min(row[0] + min(row[1:]) for row in opening)
    env.run(*(a.grasp(GEMS[a.index]) for a in env.arms))
    forces = [w.forces[i, pads(i)].tolist() for i in range(2)]
    reference = [r.grip().points_into(w.poses[i, :3]) for i, r in enumerate(w.robots)]
    slip, speed, braking = [0.0] * 2, [0.0] * 2, [0.0] * 2
    peak, low, lift = [0.0] * 2, [1e4] * 2, [1e4] * 2
    previous = [0.0] * 2

    def monitor(e):
        for i, robot in enumerate(w.robots):
            pos = robot.grip().points_into(w.poses[i, :3])
            slip[i] = max(slip[i], dist(pos, reference[i]) * 1000)
            lift[i] = min(lift[i], float(w.poses[i, 2]) - PLINTH_Z)
            force = w.forces[i, pads(i)]
            low[i] = min(low[i], float(min(force)))
            peak[i] = max(peak[i], float(max(force)))
            v = hypot(*robot.speeds()[:2])
            braking[i] = max(braking[i], (previous[i] - v) / CONTROL_S)
            previous[i] = v
            speed[i] = max(speed[i], v)

    def turns(a):
        x, y = a.stations[GEMS[a.index]]
        sign = 1 if y > 0 else -1
        for _ in range(2):
            yield from a.drive_to(1.14, y, 1.16 * sign, acceleration=1.35)
            yield from a.drive_to(2.31, y, -0.96 * sign, acceleration=1.35)
            yield from a.drive_to(x - REACH, y, 0.0, acceleration=1.35)

    env._monitor = monitor
    env.run(*(turns(a) for a in env.arms))
    result.update(
        slip_mm=slip,
        min_lift_m=lift,
        min_pad_N=low,
        peak_pad_N=peak,
        peak_speed_m_s=speed,
        peak_braking_m_s2=braking,
        turns=6,
        opening_m=width,
        clearance_mm=[
            [round(1000 * (g - value("gem_waist") / 2), 4) for g in row]
            for row in opening
        ],
        settled_tip_N=forces,
        settled_total_N=[sum(row) for row in forces],
        working_reach_m=REACH,
    )
    return (
        min(min(row) for row in opening) > value("gem_waist") / 2
        and all(0 < sum(row) < 40 for row in forces)
        and min(lift) >= 0.12
        and max(slip) < 3.0
        and min(low) > 0.5
        and max(speed) <= value("max_speed") + 1e-4
    )


def measure(case, seed, dt):
    if case == "bench":
        from env.bench import bench

        return bench(seed, dt, stress)

    from env.temple_env import TempleEnv
    from policies import plans

    off = ("deadline",)
    if case in ("solo_rush", "solo_latched"):
        off += ("elemental_hazards",)
        if case == "solo_latched":
            off += ("button_requires_hold",)
    e = TempleEnv(seed, off, dt=dt)
    result = {"case": case, "seed": seed, "dt": dt}
    w, g = e._world, e._game
    initial = w.poses.copy()
    if case == "grip":
        passed = stress(e, result)
    elif case == "reset":
        # Test the same public observation and motor paths used by external policies.
        obs = e.observe()
        state = obs["robots"]
        assert set(obs) == {"robots", "hud"} and set(state) == set(ROBOTS)
        assert all(set(r) == {"q", "dq"} for r in state.values())
        controls = {name: (r["q"], [0.0] * len(r["q"])) for name, r in state.items()}
        e.step(controls)
        result.update(start=e._start, clock=e.hud()["clock"])
        passed = g.seconds == CONTROL_S and g.source_score == 0
    elif case == "collision":
        from env.controls import Controller

        policy = Controller(e, render=False)
        goal = {"action": "drive", "x": 0.61, "y": 0, "yaw": 0}
        policy.call(dict.fromkeys(ROBOTS, goal), budget_s=4.5)
        separations = [
            dist(a[:2], b[:2]) for a, b in (frame["q"] for frame in e._frames)
        ]
        result.update(
            minimum_centre_distance_m=min(separations), end_separation_m=separations[-1]
        )
        passed = (
            min(separations) > 2 * RADIUS - 0.006
            and separations[-1] < 2 * RADIUS + 0.08
            and not g.over
        )
    elif case in ("short_circuit", "overheat"):
        i = int(case == "overheat")
        lane_y = 0.63 if e.survey["robots"][i][1] < 0 else -0.63
        one = e.arms[i].waypoints((0.60, lane_y), (1.38, lane_y))
        e.run(*((None, one) if i else (one, None)))
        result.update(
            robot=ROBOTS[i], reason=g.loss_reason, contact=g.events[-1].get("pool")
        )
        passed = g.loss_reason == case
    elif case == "idle":
        e.run(e.arms[0].wait(60), None)
        drift = [
            max(dist(start[:3], row[:3]) for row, start in zip(f["bodies"], initial))
            for f in e._frames
        ]
        result.update(
            max_drift_mm=1000 * max(drift),
            score=g.source_score,
            events=len(g.events),
            start=e._start,
        )
        passed = (
            max(drift) < 0.001
            and g.source_score == 0
            and not g.over
            and len(g.events) == 1
        )
    elif case == "gem_on_button":
        plans.gem_on_button(e)
        i = e.survey["holder"]
        b = INDEX[PLATES[0]]
        result.update(
            gem_weight_N=value("gem_mass") * 9.81,
            final_stroke_mm=-float(w.poses[b, 2]) * 1000,
            spring_N=-float(w.poses[b, 2]) * value("plate_k"),
            centre_error_m=dist(w.poses[i, :2], w.poses[b, :2]),
            gem_bottom_m=float(w.poses[i, 2]),
            final_contact_N=float(w.net[i, 2]),
            triggered=any(t["event"] == "button_pressed" for t in g.events),
        )
        passed = (
            not result["triggered"]
            and result["centre_error_m"] < 0.25
            and abs(result["spring_N"] - result["gem_weight_N"]) < 0.15
            and abs(result["gem_bottom_m"] - 0.027) < 0.005
        )
    elif case == "solo_latched":
        plans.solo_rush(e)
        result.update(
            crossings=sorted(g.crossed),
            stopped_at_m=float(e._joints[e.survey["holder"], 0]),
        )
        passed = (
            len(g.crossed) == 1
            and result["stopped_at_m"] > e.survey["doors"]["gate_a"][0] + 0.70
        )
    elif case == "solo_rush":
        i = e.survey["holder"]
        start = e.survey["stations"][PLATES[0]]
        x, y, _ = e.survey["doors"]["gate_a"]

        # Six seconds at the command limit easily covers the distance with an unlocked gate.
        class EndProbe(Exception):
            pass

        def end(probe):
            if probe._game.seconds > 16:
                raise EndProbe

        e._monitor = end
        try:
            plans.solo_rush(e)
        except EndProbe:
            pass
        released = next(t["t"] for t in g.events if t["event"] == "button_released")
        closed = next(t["t"] for t in g.events if t["event"] == "gate_closed")
        live = [f for f in e._frames if released <= f["t"] <= closed]
        result.update(
            distance_m=dist(start, (x, y)),
            closure_s=closed - released,
            peak_m_s=max(hypot(*f["dq"][i][:2]) for f in live),
            max_x_m=max(f["q"][i][0] for f in e._frames),
            gate_x_m=x,
            crossed=bool(g.crossed),
            other_base_m=dist(e._joints[1 - i, :2], e.survey["robots"][1 - i]),
        )
        passed = (
            not g.crossed
            and result["max_x_m"] < x - RADIUS
            and 0.60 < closed - released < 0.78
            and 0.70 < result["peak_m_s"] <= value("max_speed")
            and result["other_base_m"] < 0.001
        )
    elif case == "mechanisms":
        # Independent 100 Hz audit in the measured, moving Jaco hand frames.
        origins, slip, lengths, last = {}, {}, {}, {}

        def transport(probe):
            for i, j in enumerate(probe._detectors.carriers):
                if j is None:
                    continue
                gem = GEMS[i]
                p = w.poses[i, :3]
                local = w.robots[j].grip().points_into(p)
                slip[gem] = max(
                    slip.get(gem, 0), 1000 * dist(local, origins.setdefault(gem, local))
                )
                lengths[gem] = lengths.get(gem, 0.0) + dist(p[:2], last.get(gem, p[:2]))
                last[gem] = p[:2].copy()

        e._monitor = transport
        plans.cooperate_and_hold(e)
        deposits = [t for t in g.events if t["event"] == "gem_deposited"]
        result.update(
            carry_slip_mm=slip,
            carry_m=lengths,
            placement_mm={t["gem"]: t["error_mm"] for t in deposits},
            support_N={t["gem"]: t["bed_N"] for t in deposits},
        )
        strokes = [
            max(-1000 * f["bodies"][INDEX[name]][2] for f in e._frames)
            for name in PLATES
        ]
        crate = INDEX["stone_crate"]

        result.update(
            peak_handle_pad_N=float(w.peak_contact[INDEX["handle"], :BASE_START].max()),
            peak_crate_bumper_N=float(
                w.peak_contact[crate, BASE_START:CRATE_COLUMN].max()
            ),
            peak_at_s=float(
                w.peak_at[crate, BASE_START:CRATE_COLUMN][
                    w.peak_contact[crate, BASE_START:CRATE_COLUMN].argmax()
                ]
            ),
            min_button_distance_m=min(button_distances(e.survey)),
            stroke_mm=strokes,
            start_deg=e._frames[0]["lever"],
            peak_deg=max(f["lever"] for f in e._frames),
            push_m=dist(initial[crate, :2], w.poses[crate, :2]),
            crate_mass_kg=value("crate_mass"),
            plate_error_m=dist(w.poses[crate, :2], w.poses[INDEX["plate_c"], :2]),
            crate_support_N=float(w.forces[INDEX["plate_c"], CRATE_COLUMN]),
            push_limit_N=MAX_FORCE,
            completed=g.completed,
        )
        passed = (
            g.completed
            and result["peak_handle_pad_N"] > 1
            and 1 < result["peak_crate_bumper_N"] < MAX_FORCE
            and max(abs(v - 30) for v in strokes) < 1
            and abs(result["start_deg"] + 45) < 1
            and result["peak_deg"] >= 45
            and result["plate_error_m"] < 0.08
            and result["crate_support_N"] >= value("crate_contact")
            and len(deposits) == len(slip) == len(GEMS)
            and max(slip.values()) < 3
            and min(lengths.values()) > 2
            and max(result["placement_mm"].values()) < 3
            and min(result["support_N"].values()) >= value("support_N")
        )
    else:
        getattr(plans, case)(e)
        result.update(reason=g.loss_reason)
        passed = g.loss_reason == (
            "gate_wedged" if case == "wedge_gate_a" else "wrong_element_gem"
        )
    result.update(seconds=g.seconds, passed=bool(passed))
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--case", choices=(*CASES, "bench"), default="grip")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--seed", type=int, default=20)
    ap.add_argument("--dt", type=float, default=0.005)
    args = ap.parse_args()
    result = measure(args.case, args.seed, args.dt)
    data = json.dumps(result, indent=2, allow_nan=False)
    if args.out:
        args.out.parent.mkdir(exist_ok=True, parents=True)
        args.out.write_text(data + "\n", encoding="utf-8")
    print(data, flush=True)
    if not result["passed"]:
        raise AssertionError(f"{args.case} failed")


if __name__ == "__main__":
    main()
