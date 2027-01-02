"""Independent checks on the recorded dynamics. No simulator or plan imports."""

from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from playback import read

ROOT = Path(__file__).resolve().parent
INDEX = {"near": 0, "far": 1, "pail": 2}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def close(a, b, delta, label):
    require(np.allclose(a, b, rtol=0.0, atol=delta), label)


def compare(left, right):
    """Agree up to the last common physics tick, including the motor targets.

    A recording also has a final row if play stopped partway through
    a command. Compare poses only at shared times. Check the fixture
    samples all the way through that final, possibly partial command.
    """
    a, x = read(left)
    b, y = read(right)
    require(x["start"] == y["start"], "pair starts")
    require(
        x["events"][0]["disabled"] == [] and y["events"][0]["disabled"] == ["inflow"], "rule switch"
    )
    require(x["events"][0]["seed"] == y["events"][0]["seed"], "same seed")
    require(x["events"][0]["dt_s"] == y["events"][0]["dt_s"], "time step")
    n = min(len(a["rack"]), len(b["rack"]))
    require(np.array_equal(a["rack"][:n], b["rack"][:n]), "rack prefix")
    frames, ia, ib = np.intersect1d(a["step"], b["step"], return_indices=True)
    for key in (
        "base",
        "velocity",
        "q",
        "dq",
        "fixtures",
        "balls",
        "foot_Ns",
        "sealed",
        "feed",
        "caught",
        "gait",
        "rotor",
        "motor_Nm",
    ):
        if key in a:
            require(np.array_equal(a[key][ia], b[key][ib]), "paired " + key)
    count = min(len(a["commands"]), len(b["commands"]))
    require(np.array_equal(a["commands"][:count], b["commands"][:count]), "paired commands")

    # A terminal rim crossing is processed before collecting that tick's new contacts.
    def impulses(d):
        return d["contacts"][d["contacts"][:, 0] < n]

    require(np.array_equal(impulses(a), impulses(b)), "paired contact prefix")
    return dict(
        common_s=n * x["events"][0]["dt_s"],
        sampled_rows=len(frames),
        control_rows=count,
        physics_steps=n,
        common_actions_sha256=hashlib.sha256(
            np.ascontiguousarray(a["commands"][:count]).tobytes()
        ).hexdigest(),
    )


def check(d, r):
    events = r["events"]
    initial = events[0]
    require(initial["event"] == "reset" and initial["t"] == 0, "reset")
    start = r["start"]
    dt = initial["dt_s"]
    require(dt in (0.001, 0.002), "clock")
    ms = round(dt * 1000)
    dticks = lambda t: round(t / dt)
    off = set(initial["disabled"])
    require(
        off == set(json.loads(str(d["off"]))) and off <= {"inflow", "both_patches"},
        "disabled rules",
    )
    steps = d["step"]
    n = int(steps[-1])
    require(n == dticks(r["seconds"]) and n == len(d["rack"]), "last tick")
    require(np.array_equal(steps[:-1], np.arange(0, n, 20 // ms)), "control rate")
    require(
        len(d["frames"]) == len(d["links"]) and d["frames"][-1] == len(steps) - 1, "link schedule"
    )
    for key, array in d.items():
        if array.dtype.kind in "fi":
            require(np.isfinite(array).all(), "non-finite " + key)
    require(d["q"].shape == d["dq"].shape and d["q"].shape[0] == len(steps), "joint rows")
    require(d["commands"].shape == (len(steps), 20 if "gait" in d else 11), "command rows")
    require(d["balls"].shape == (len(steps), 36, 3), "payload count")
    require(np.min(d["foot_Ns"]) >= 0 and d["foot_Ns"].sum() > 0, "no support")
    require(np.max(abs(np.linalg.norm(d["base"][:, 3:], axis=1) - 1)) < 0.001, "root rotation")
    require(np.max(abs(np.linalg.norm(d["links"][:, :, 3:], axis=2) - 1)) < 0.001, "link rotation")
    # Independent geometry on the 50 Hz snapshots.
    f = d["fixtures"].astype(float)
    pos = f[:, :, 0] - start["x"]
    pos[:, 2] = np.rad2deg(2 * np.arctan2(f[:, 2, 4], f[:, 2, 6]))
    rack = np.vstack((pos[0], d["rack"]))
    close(rack[steps], pos, 2e-5, "fixture recorder")
    J = np.zeros((n + 1, 3, 5), float)
    hits = d["contacts"]
    require(np.all(hits[:, 2:] >= 0), "negative impulse norm")
    if len(hits):
        tick, which = hits[:, :2].astype(int).T
        require(np.all((tick > 0) & (tick <= n) & (which >= 0) & (which < 3)), "hit bounds")
        require(len(np.unique(tick * 3 + which)) == len(tick), "duplicate contact slot")
        J[tick, which] = hits[:, 2:]
    accepted = set()
    closed = {}
    drawer = 0
    loaded = -1
    active = None
    release = [0, 0, 0]
    marks = []
    micro = round(start["water"] * 1e6)
    cap = round(start["capacity"] * 1e6)
    last = 0
    scale = ms * np.rint(np.array(start["leaks"]) * 1000).astype(np.int64)
    if "inflow" in off:
        scale[:] = 0
    water = np.full(n + 1, micro, dtype="i8")
    claimed = np.zeros(n + 1, dtype=int)
    seals = np.zeros((n + 1, 2), dtype=int)
    feeds = np.zeros(n + 1, dtype=int)
    eligible = np.zeros(n + 1, dtype=bool)
    pending = None
    seen = set()

    def witness(i, j, e):
        a = release[i]
        impulse = J[a + 1 : j + 1, i]
        close(impulse.sum(0), e["impulse_Ns"], 0.00035, "impulse totals")
        hit = impulse[:, :3].sum(1) > 1e-6
        window = hit.copy()
        for shift in range(1, 4 // ms):
            window[shift:] |= hit[:-shift]
        delta = np.diff(rack[a : j + 1, i])
        travel = delta[window].sum()
        close(delta[hit].sum(), e["same_tick"], 0.00045, "same tick")
        close(travel, e["loaded"], 0.00045, "signed travel")
        close(rack[a + 1 : j + 1, i].max(), e["peak"], 0.00002, "peak travel")
        require(e["hand_ms"] == hit.sum() * ms, "contact time")
        if e["event"] in ("sealed", "tipped"):
            require(
                impulse[:, :3].sum() >= 0.04 - 1e-6 and ms * hit.sum() >= 18, "insufficient hand"
            )
            require(travel >= (18.0 if i == 2 else 0.024) - 2e-5, "insufficient work travel")
            require(impulse[:, 4].sum() <= 0.050001, "body as tool")

    def balls(j, period, ids, cup):
        rows = (steps > j - period // ms) & (steps <= j)
        q = d["balls"][rows][:, ids] - (start["x"], start["bay"], 0.0)
        require(len(q) >= period // 20, "too few payload samples")
        bounds = (
            ([-0.111, -0.106, 0.526], [0.111, 0.106, 0.652])
            if cup
            else ([-0.14, -0.222, 0.266], [0.430, 0.222, 0.380])
        )
        require(
            np.all(q >= np.array(bounds[0]) - 0.000102)
            and np.all(q <= np.array(bounds[1]) + 0.000102),
            "payload outside " + ("rocker" if cup else "collector"),
        )
        if cup:
            require(np.max(abs(rack[j - period // ms + 1 : j + 1, 2])) < 4.0001, "cup not upright")

    for e in events:
        kind = e["event"]
        j = dticks(e["t"])
        require(last <= j <= n and abs(e["t"] - dt * j) < 1e-7, "event time")
        rate = int(sum(rate for i, rate in enumerate(scale) if i not in closed))
        water[last + 1 : j + 1] = micro + rate * np.arange(1, j - last + 1, dtype="i8")
        micro += rate * (j - last)
        last = j
        if kind != "sank":
            require(micro < cap, "benefit after sinking")
        if "station" in e:
            i = INDEX[e["station"]]
            if kind == "contact":
                require(i not in seen and J[j, i, :3].sum() > 1e-6, "first hit")
                seen.add(i)
        if kind == "filled":
            require(
                loaded == -1
                and e["batch"] == drawer + 1
                and e["ids"] == list(range(9 * drawer, 9 * drawer + 9)),
                "fill order",
            )
            balls(j, 80, e["ids"], True)
            loaded = e["batch"]
        elif kind == "sealed":
            require(
                pending is None and i < 2 and i not in closed and i in seen, "duplicate closure"
            )
            witness(i, j, e)
            close(rack[j, i] * 1000, e["mm"], 0.0001, "stroke")
            require(e["held_ms"] >= 240 and j * ms >= 240, "early pawl")
            require(np.min(rack[j - 240 // ms + 1 : j + 1, i]) >= 0.055 - 1.0e-7, "short stroke")
            require(
                np.min(rack[j:, i]) >= 0.048 - 1.0e-7 or r["notes"] == "loose_patch",
                "missing latch",
            )
            pending = i
            closed[i] = j
            seals[j:, i] = 1
            marks.append(e["station"][0].upper())
        elif kind == "tipped":
            require(pending is None and loaded == e["batch"] and 2 in seen, "empty tip")
            witness(2, j, e)
            close(rack[j, 2], e["degrees"], 0.00002, "angle")
            require(rack[j, 2] >= 60.0 - 1e-5, "insufficient tilt")
            pending = 2
            active = j
        elif kind == "outboard":
            ids = e["ids"]
            require(
                pending == 2 and loaded == e["batch"] and j - active >= 120 // ms - 1,
                "fall without loaded tip",
            )
            require(
                len(ids) > 0 and len(set(ids)) == len(ids) and not accepted.intersection(ids),
                "payload reuse",
            )
            require(all(0 <= idx < 36 and idx // 9 == loaded - 1 for idx in ids), "foreign ball")
            balls(j, 120, ids, False)
            credit = min(micro, len(ids) * 10**6)
            require(round(e["removed"] * 1e6) == credit, "phantom water")
            micro -= credit
            water[j] = micro
            accepted.update(ids)
            claimed[j:] = len(accepted)
        elif kind == "bail":
            require(pending == 2 and loaded == e["batch"] and loaded >= 1, "unearned discharge")
            require(
                e["retained"] > 0 and e["retained"] == sum(i // 9 == loaded - 1 for i in accepted),
                "payload receipt",
            )
            marks.append("B")
            loaded = -1
            active = None
        elif kind == "feed":
            drawer += 1
            require(
                drawer == e["drawer"] and drawer <= 3 and loaded == -1 and pending == 2,
                "unearned feed",
            )
            require(np.max(abs(rack[: j + 1, 2 + drawer])) < 0.002, "early tray motion")
            feeds[j:] = drawer
        elif kind == "released":
            require(pending == i and i in seen, "missing station")
            witness(i, j, e)
            require(
                e["back_m"] >= 0.205 - 1.0e-5 and e["x"] <= start["x"] - 0.775 + 1.0e-5,
                "no retreat",
            )
            last_clear = j - 120 // ms + 1
            require(np.max(J[last_clear : j + 1, i].sum(1)) <= 1.00001e-6, "release in contact")
            if i == 2:
                require(
                    loaded == -1 and np.max(abs(rack[last_clear : j + 1, 2])) < 4.0001,
                    "rocker release",
                )
            samples = (steps >= last_clear) & (steps <= j)
            require(
                np.max(d["base"][samples, 0]) <= start["x"] - 0.775 + 1.0e-5, "inside release line"
            )
            pending = None
            release[i] = j
            seen.remove(i)
        elif kind == "impact":
            require(J[release[i] + 1 : j + 1, i, 4].sum() > 0.04999, "false body strike")
        elif kind == "sank":
            require(micro >= cap and water[j - 1] < cap, "late or false wreck")
        elif kind not in (
            "contact",
            "reset",
            "safe",
            "bell",
            "stopped",
            "body_push",
            "inboard",
            "fell",
            "off_deck",
            "loose_patch",
        ):
            raise ValueError("unknown event " + kind)
        eligible[j:] = pending is None
        require(round(e["water"] * 1e6) == micro, "water at " + kind)
        points = 100 if kind == "safe" else 20 * len(closed) + 40 * len(accepted) // 36
        require(points == e["points"], "score at " + kind)

    require(last == n and r["notes"] == kind, "termination")
    close(water[steps] * 1e-6, d["water"], 0.0000021, "water series")
    for log, calc in (("sealed", seals), ("feed", feeds), ("caught", claimed)):
        require(np.array_equal(calc[steps], d[log]), "series " + log)
    paid = seals.sum(1) * 20 + 40 * claimed // 36
    good = eligible & (water <= round(start["goal"] * 1e6))
    if "both_patches" not in off:
        good &= seals.all(axis=1)
    ok = kind == "safe"
    first_stable = np.flatnonzero(
        np.arange(n + 1) - np.maximum.accumulate(np.where(good, -1, np.arange(n + 1))) >= 200 // ms
    )
    require(bool(len(first_stable)) == ok and (not ok or first_stable[0] == n), "stable finish")
    if ok:
        paid[-1] = 100
    require(np.array_equal(d["points"], paid[steps]), "points series")
    require(r["benchmark_score"] == points and r["source_score"] == int(ok), "awarded points")
    require(r["completed"] == ok and r["timed_out"] == (kind == "bell"), "outcome")
    return dict(
        seed=initial["seed"],
        end=kind,
        order="".join(marks),
        points=points,
        seconds=r["seconds"],
        balls=len(accepted),
        water=micro * 1e-6,
        seals=len(closed),
        max_water=int(water.max()) / 1e6,
        support_Ns=np.round(d["foot_Ns"].astype(float).sum(0), 4).tolist(),
        impacts_Ns=np.round(J.sum((0, 1)), 6).tolist(),
        duration_steps=n,
    )


def inspect(path):
    return check(*read(path))


def challenge():
    """The audit should reject each damaged COPY for the stated reason."""
    from copy import deepcopy

    d, report = read(ROOT / "results/states/win-40000.npz")
    check(d, report)

    def event(r, kind):
        return next(e for e in r["events"] if e["event"] == kind)

    def corrupt(name, expected, change):
        sample, result = d.copy(), deepcopy(report)
        change(sample, result)
        try:
            check(sample, result)
        except ValueError as e:
            if str(e) != expected:
                raise
            print("Rejected", name, "with", expected)
            return
        raise ValueError("accepted corrupt copy: " + name)

    def miss(sample, result):
        e = event(result, "outboard")
        take = (d["t"] <= e["t"]) & (d["t"] > e["t"] - 0.08)
        sample["balls"] = d["balls"].copy()
        sample["balls"][take, e["ids"][0], 1] += 0.69

    def reuse(sample, result):
        e = event(result, "outboard")
        e["ids"].append(e["ids"][0])

    corrupt(
        "missing support", "no support", lambda s, r: s.update(foot_Ns=np.zeros_like(s["foot_Ns"]))
    )
    corrupt("lost hand contacts", "first hit", lambda s, r: s.update(contacts=s["contacts"][:0]))
    corrupt("insufficient hold", "early pawl", lambda s, r: event(r, "sealed").update(held_ms=238))
    corrupt("lifted ball", "payload outside collector", miss)
    corrupt("duplicate ball", "payload reuse", reuse)
    corrupt("extra removal", "phantom water", lambda s, r: event(r, "outboard").update(removed=99))
    corrupt("no step back", "no retreat", lambda s, r: event(r, "released").update(back_m=0.04))
    corrupt("altered outcome", "awarded points", lambda s, r: r.update(benchmark_score=80))


def bins(folder, dest):
    """Audit observed dwell at both the ship opening and the actual bin in spill probes."""
    import csv

    rows = []
    for seed in range(15100, 15108):
        for probe in ["bail", "spill"]:
            d, r = read(folder / f"{probe}-{seed}.npz")
            a = check(d, r)
            start = r["start"]
            origin = np.array([start["x"], start["bay"], 0])
            tip = next(e["t"] for e in r["events"] if e["event"] == "tipped")
            samples = d["balls"][d["t"] >= tip, :9] - origin

            def duration(offset):
                p = samples - (0.0, offset, 0.0)
                inside = (
                    (p[:, :, 0] > -0.140)
                    & (p[:, :, 0] < 0.430)
                    & (abs(p[:, :, 1]) < 0.222)
                    & (p[:, :, 2] > 0.266)
                    & (p[:, :, 2] < 0.38)
                )
                # At 50 Hz, six successive centres inside span at least
                # 100 ms. Count samples, not a new 500 Hz dwell decision.
                span = peak = np.zeros(9, dtype=int)
                for row in inside:
                    span = (span + 1) * row
                    peak = np.maximum(peak, span)
                return peak

            opening = duration(0.0)
            catch = duration(0.69 if probe == "spill" else 0.0)
            want = 9 if probe == "bail" else 0
            require(a["seed"] == seed and a["balls"] == want, "bench identity")
            require(
                r["start"]["profile"] == ("standard" if probe == "bail" else "miss_bin"),
                "bench geometry",
            )
            require((catch >= 6).sum() == want and (opening >= 6).sum() == want, "bench witness")
            rows.append(
                dict(
                    seed=seed,
                    probe=probe,
                    end=a["end"],
                    retained=a["balls"],
                    peak_deg=round(float(d["rack"][:, 2].max()), 4),
                    opening_max_samples=int(opening.max()),
                    bin_max_samples=int(catch.max()),
                    bin_ball_count=int((catch >= 6).sum()),
                    min_final_z_m=round(float(samples[-1, :, 2].min()), 4),
                )
            )
    with dest.open("w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("Verified", len(rows), "loads against the opening and the physical collector")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("files", nargs="*", type=Path)
    p.add_argument("--pair", type=Path, nargs=2)
    p.add_argument("--output", type=Path)
    p.add_argument("--challenge", action="store_true")
    p.add_argument("--bins", type=Path, metavar="BENCH")
    p.add_argument("--csv", type=Path, default=ROOT / "results/bins.csv")
    a = p.parse_args()
    if a.challenge:
        challenge()
    if a.bins:
        bins(a.bins, a.csv)
    if (a.challenge or a.bins) and not (a.files or a.pair or a.output):
        return
    files = a.files or sorted((ROOT / "results/states").glob("*.npz"))
    if not files and not a.pair:
        p.error("no recordings")
    rows = {}
    for path in files:
        try:
            rows[path.name] = inspect(path)
        except Exception as error:
            raise RuntimeError(str(path)) from error
    if a.output:
        a.output.write_text(json.dumps(rows, indent=2) + "\n")
    print("Checked", len(rows), dict(Counter(row["end"] for row in rows.values())))
    if a.pair:
        print(compare(*a.pair))


if __name__ == "__main__":
    main()
