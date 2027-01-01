#!/usr/bin/env python3
"""Reproducible quality audit for the organ-swap task.

Runs fresh, independent trials only.  It does not edit results/trials.csv,
traces, recordings, or the presentation model.  The output is a JSON report
containing a field-by-field determinism check and a small causal sensitivity
check (gravity and reset-position perturbations) of the winning controller.

    python tools/quality_audit.py --out results/quality/audit.json
"""
import argparse
import hashlib
import json
import math
import platform
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CONDITIONS = {
    "win": ("winning_swap", ()),
    "lose": ("clamp_omitted", ()),
    "lose_rule_off": ("clamp_omitted", ("bleeding",)),
    "shortcut": ("carrier_height_drop", ()),
}
FIELDS = ("completed", "timed_out", "seconds", "source_score", "start", "events", "notes")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def field_digests(result):
    return {name: {"sha256": digest(result[name]), "type": type(result[name]).__name__,
                   "size": len(result[name]) if hasattr(result[name], "__len__") else None} for name in FIELDS}


def run_audited(plan, seed, rules_off=(), gravity_scale=1.0, reset_jitter_m=0.0):
    """Run one fresh episode with an optional reset-time physical perturbation."""
    import mujoco
    from env.trial import Episode
    from policies import plans
    with Episode(seed, rules_off) as ep:
        world = ep.world
        if gravity_scale != 1.0:
            world.model.opt.gravity[2] *= float(gravity_scale)
            world.reset(seed)  # re-settle the same seeded layout under perturbed gravity
            ep.arm = type(ep.arm)(world)
        if reset_jitter_m:
            # Deterministic outward-corner offsets, applied before the first policy action.
            for i, name in enumerate(("failed_liver", "failed_kidney", "donor_liver", "donor_kidney")):
                a = world.qadr[name]
                world.data.qpos[a] += reset_jitter_m * (1 if i % 2 == 0 else -1)
                world.data.qpos[a + 1] += reset_jitter_m * (1 if i < 2 else -1)
            mujoco.mj_forward(world.model, world.data)
            world.start = {name: [round(float(v), 3) for v in world.data.qpos[world.qadr[name]:world.qadr[name] + 3]]
                           for name in ("failed_liver", "failed_kidney", "donor_liver", "donor_kidney")}
            world.start["retractor_m"] = round(world.retractor_extension(), 3)
        moves = getattr(plans, plan)(ep)
        while not ep.game.over:
            next(moves, None)
            ep.step()
        return ep.result()


def determinism(trials, seed):
    rows = []
    for condition, (plan, off) in CONDITIONS.items():
        for trial in range(1, trials + 1):
            began = time.perf_counter()
            result = run_audited(plan, seed, off)
            elapsed = time.perf_counter() - began
            rows.append({"condition": condition, "plan": plan, "rules_off": list(off), "seed": seed,
                         "trial": trial, "wall_s": round(elapsed, 3),
                         "outcome": {k: result[k] for k in ("completed", "timed_out", "seconds", "source_score", "notes")},
                         "field_digests": field_digests(result), "result": result})
    groups = {}
    for row in rows:
        groups.setdefault(row["condition"], []).append(row)
    report = {}
    for condition, group in groups.items():
        base = group[0]["result"]
        per = {}
        for name in FIELDS:
            values = [row["result"][name] for row in group]
            per[name] = {"all_equal": all(canonical(v) == canonical(base[name]) for v in values),
                         "sha256": [row["field_digests"][name]["sha256"] for row in group]}
        report[condition] = {"trials": len(group), "all_fields_identical": all(v["all_equal"] for v in per.values()),
                             "fields": per,
                             "outcome": group[0]["outcome"]}
    return report


def perturbations(seed):
    """Characterise sensitivity without changing the official benchmark model."""
    cases = [("gravity_-2pct", 0.98, 0.0), ("gravity_+2pct", 1.02, 0.0),
             ("reset_jitter_+0.5mm", 1.0, 0.0005), ("reset_jitter_-0.5mm", 1.0, -0.0005)]
    rows = []
    for label, gravity, jitter in cases:
        began = time.perf_counter()
        result = run_audited("winning_swap", seed, (), gravity, jitter)
        rows.append({"case": label, "gravity_scale": gravity, "reset_jitter_m": jitter,
                     "wall_s": round(time.perf_counter() - began, 3),
                     "completed": result["completed"], "timed_out": result["timed_out"],
                     "seconds": result["seconds"], "source_score": result["source_score"],
                     "notes": result["notes"], "events": result["events"]})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--repeat", type=int, default=2, help="fresh runs of each of the four conditions")
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "quality" / "audit.json")
    asked = parser.parse_args()
    if asked.repeat < 2:
        parser.error("determinism needs at least two fresh runs")
    import mujoco
    began = time.perf_counter()
    deterministic = determinism(asked.repeat, asked.seed)
    perturbed = perturbations(asked.seed)
    report = {
        "schema": "game2sim-quality-audit-v1",
        "task_id": "surgeon-simulator-organ-swap",
        "seed": asked.seed,
        "python": platform.python_version(),
        "platform": platform.system(),
        "mujoco": mujoco.__version__,
        "method": {"fresh_episode_per_trial": True, "inside_world_manual_moves": False,
                   "official_trial_table_modified": False,
                   "digest": "SHA-256 of canonical JSON; numbers are serialized at full Python precision"},
        "determinism": deterministic,
        "perturbation": {"plan": "winning_swap", "cases": perturbed,
                         "all_completed": all(row["completed"] for row in perturbed)},
        "wall_s": round(time.perf_counter() - began, 3),
    }
    asked.out.parent.mkdir(parents=True, exist_ok=True)
    asked.out.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    bad = [name for name, row in deterministic.items() if not row["all_fields_identical"]]
    print("determinism:", ", ".join(f"{name}={row['all_fields_identical']}" for name, row in deterministic.items()))
    print("perturbations:", ", ".join(f"{row['case']}={'completed' if row['completed'] else 'failed'}({row['seconds']:.2f}s)" for row in perturbed))
    print(f"wrote {asked.out} in {report['wall_s']} s")
    if bad or not report["perturbation"]["all_completed"]:
        sys.exit(f"audit did not pass: non-deterministic={bad}; perturbation failures="
                 f"{[row['case'] for row in perturbed if not row['completed']]}")


if __name__ == "__main__":
    main()
