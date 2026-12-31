# Moving Out 2 · Two arms, one loading bay

Two fixed Franka Pandas carry a long rail together, then load four cartons through a shared gap. The five objects must be inside, supported, released and stable together by 29 seconds. How soon can the second arm start without meeting the first arm in the gap?

[Watch the staggered plan](media/win.mp4) · [Watch the serial plan](media/lose.mp4) · [Inspect one trace](results/traces/win-4101-0.jsonl)

## Task

- **ID** `moving-out-2-dual-arm-loading` · [Proposal #17](https://github.com/primorLee/Game2Sim/issues/17) · **Ability** Time pressure
- **Author** [@ZZongzheng0918](https://github.com/ZZongzheng0918) selected the two-arm question, requested the paired comparison, and leads the task. See the [work record](#work-record) for assistance and verification.
- **One decision** Start the right carton sequence 2.8 s after the left starts, or wait until the left has finished both cartons and retracted. Both arms move in both plans. Assignment, order within each arm, paths, speeds, grasp controls and initial state stay fixed. Neither plan retries.
- **Scoring** A pass is worth one star. A second metric counts 20 points per currently eligible item. A held or displaced item cannot keep its credit. See [rules, sources and adaptations](RULES.md).

## Environment

MuJoCo 3.4.0, Python 3.12, Linux x86-64, CPU only for evaluation. [Dependencies](env/requirements.txt) and [robot provenance](ASSETS.md) are pinned. A seeded layout varies all five pickup and destination positions. The flat deck, rail, cartons, markings and dividers are original. Two fixed bases replace the catalog's suggested mobile robot to isolate a cooperative scheduling decision. Two-finger contact and gravity move free objects.

**What a plan controls.** The scheduling layer selects a start offset or full serialization once per round. Its shared motion generator has privileged access to the layout at reset. It uses inverse kinematics at 50 Hz, interpolated joint targets at 500 Hz and arm bias compensation. [Plans](policies/plans.py) can also use 50 Hz feedback. `park` shows this interface. Its observation contains elapsed seconds, current credits, and each arm's seven joint and two finger positions and velocities. Return 16 finite targets in left then right order, seven angles in radians and one mean finger displacement in metres per arm. Feedback receives no cargo coordinates. Add a function there and run `--try function_name`. The controller and observation limits are detailed in [NOTES.md](NOTES.md).

**Seed split.** No training. Development uses 1600 for regression tests, 3000–3011 for calibration and 3020–3027 for diagnostics. [200 layouts](results/layouts.csv) were checked geometrically on 3200–3399. The paired evaluation uses 4101–4116. Only the staggered plan runs on 5001–5032, a separate check on fresh layouts. All evaluation seeds are retained.

## Run it

From the repository root on Linux, with Python 3.12 and Git installed:

```bash
T=tasks/moving-out-2-dual-arm-loading
S=skills/game2sim/scripts
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r "$T/env/requirements.txt"
python "$T/fetch_panda.py"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python "$S/run_trials.py" "$T" --replay --only win --seeds 4101
python "$S/run_trials.py" "$T" --try nothing
python "$S/run_trials.py" "$T" --replay
python "$T/audit.py"
python "$S/check_task.py" "$T" --strict
```

Each invocation resets the scene. To compare all four conditions for one start, omit `--only win` on the first replay. To test the weak scorer without modifying any recorded result, run `python "$S/run_trials.py" "$T" --try shortcut --off delivery --seeds 3020`. See [diagnostics and video commands](NOTES.md#reproducing-the-extra-checks) for more.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 22.31 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 16 | 29 | 0 | 80 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 34.84 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 29 | 0 | 80 |
| Winning plan, new seeds | `win` | 32/32 | 0 | 22.31 | 1 | 100 |
<!-- /results -->

- Videos: [Win](media/win.mp4) and [loss](media/lose.mp4), seed 4101, whole trials at 1× with a labeled final hold. The camera is fixed. Labels and time bars are overlays.
- [Paired evidence](results/trials.csv) · [Event traces](results/traces) · [Audit script](audit.py). Use the uncensored serial completions with the deadline off to measure the time difference. A timeout row records elapsed time up to the limit. [Timing analysis](NOTES.md#what-the-paired-experiment-says) includes the within-layout differences.
- No original-game trial, real robot, learned policy or hardware safety claim. The source score covers only the timed pass objective. [The route controls](results/routes.csv) show why the time result is conditional on the specified paths. A single gripper can deliver the rail from a central grasp, and a high route can avoid the gap.
- The official checks cover the stated plan pair, deadline removal and the held-carton shortcut. They do not establish optimality, uniqueness of the solution or acceptance by the maintainers.

## Work record

Human time was not logged separately. Codex assisted with source research, implementation, diagnostics, runs, trace audits, video preparation and writing. Automated checks are recorded here. The task lead is responsible for reviewing the evidence and approving publication. No implementation help from the core team was used.

[Development notes](NOTES.md) describe discarded attempts, collisions, alternate strategies, loading limits and the reproduction setup. No game assets, game code, private data or trained weights are required.
