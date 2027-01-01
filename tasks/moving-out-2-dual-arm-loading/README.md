# Moving Out 2 · Two mobile Pandas at Bay 04

Two mobile Franka Pandas carry a cabinet together, then each returns for two cartons. All five loads must be resting on the receiving stands together by 75 seconds. The second mover has to leave late enough to avoid a collision at the narrow stand and early enough to beat the clock.

[Watch the win](media/win.mp4) · [Watch the timeout and collision probe](media/lose.mp4) · [Download full states][data] · [Read one trace](results/traces/win-6101-0.jsonl)

## Task

- **Question** How much time can two movers save by overlapping the same trips? [Proposal #17](https://github.com/primorLee/Game2Sim/issues/17) covers timed cooperative loading. The [starter idea](../../STARTER_IDEAS.md#load-parcels-before-a-deadline) varies route choice. Here the routes and grasps are held fixed and only the right mover's departure rule changes.
- **One decision** After both grippers clear the cabinet, launch the right carton routine 2.4 s after the left routine starts (`win`), or wait for both left deliveries and the retreat (`lose`). The latter runs again with only `deadline` disabled. The clock comes from separate [development runs](results/controls.csv).
- **Five scored sub-goals** Deliver the cabinet and four cartons. **Four kinds of action** Drive, grasp, lift and place. Each item must be fully in bounds, supported, free of robot contact and still for 250 ms. Losing support or moving again revokes credit. The rules prescribe neither the order nor the number of hands. [Kept, changed, left out](RULES.md#kept-changed-left-out) · [scoring and end conditions](RULES.md#scoring-start-and-end).
- **Author** [@ZZongzheng0918](https://github.com/ZZongzheng0918) chose the coordination question, requested the schedule comparison and directed the revision. See the [work record](#work-record).

## Environment

MuJoCo 3.4.0, two [Menagerie Pandas](ASSETS.md) with parallel grippers on planar mobile bases. Each base has two slides and a yaw joint driven by limited forces and torque. Each cargo body has a free joint. All transport uses contact and friction. The scoring code reads the physical state at 500 Hz. Units are metres, seconds, radians and newtons.

**What a model sees and does.** One policy controls both movers. A 10 Hz callback gets four RGB views (one mast and one wrist on each robot), robot position and velocity, a clock, percentage score and an instruction. It sees no cargo coordinates, contact labels, target slots or seed. Each robot takes seven arm position targets, a jaw opening and planar velocity and turn commands. The simulation clock pauses for inference. The scripted baselines use privileged pickup and destination coordinates at reset, with no inference delay. [Interface, limits and sample policy](NOTES.md#camera-policy).

**Simplifications.** The bases cannot tip or skid. The wheels, tread, lamps, small fasteners, printed markings and most trim are visual. The dock, truck and surrounding stack proxies are static. The five loads can slip, fall or tip, but cannot deform, open, spill or break. Grasp tabs and level stands are adaptations. [Geometry, forces and failure modes](NOTES.md) · [asset licenses](ASSETS.md).

## Run it

From the repository root on Linux with Python 3.12, use a CPU and a network connection for initial package and model downloads. No GPU, display or account is needed for scoring. The first command block installs the packages listed in `task.json` and verifies the pinned meshes.

```bash
T=tasks/moving-out-2-dual-arm-loading
S=skills/game2sim/scripts
python3.12 -m venv .venv
. .venv/bin/activate
(cd "$T" && python -m pip install -r env/requirements.txt && python fetch_panda.py)
python "$S/run_trials.py" "$T" --replay --only win --seeds 6101
```

Each invocation resets the world from the seed. Repeat all four rows for the same layout, plug in a stationary driver, challenge the detector and verify the submission.

```bash
python "$S/run_trials.py" "$T" --replay --seeds 6101
python "$S/run_trials.py" "$T" --try nothing --seeds 5400
python "$S/run_trials.py" "$T" --try shortcut --off delivery --seeds 5400
python "$S/check_task.py" "$T" --strict
python "$T/audit.py"
```

For the complete replay, omit `--seeds`. Add `--endings` for a comparison tolerant of floating point differences. Each run writes a complete NPZ file under `recordings/`, replacing any previous recording of that plan, seed and switch. Use a separate directory for the [published recordings][data]. [File format](RECORDINGS.md) · [reproduction details](NOTES.md#reproduction).

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 55.24 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 16 | 75 | 0 | 60 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 95.95 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 75 | 0 | 80 |
| Winning plan, new seeds | `win` | 8/8 | 0 | 55.18 | 1 | 100 |
<!-- /results -->

- Videos: [win](media/win.mp4) and [loss](media/lose.mp4), seed 6101. Both show the whole trial with the robot view inset. A two-second hold marks the final state. The loss then shows a separately labelled six-second excerpt from the simultaneous departure control on development seed 5400. The HUD and playback speed are overlays. Both pictures use the native MuJoCo renderer.
- [Table](results/trials.csv) · [traces](results/traces) · [timing and force audit](audit.py) · [controls](results/controls.csv). Compare completion times against the uncensored serial runs. The timed losses end at the deadline. [Paired differences](NOTES.md#paired-results) describe this planner and these layouts.
- [Versioned archive][data] contains one complete trial per layout, all four conditions for 6101 and the collision example. [Format and verification](RECORDINGS.md). SHA-256 `22eca056c65255068bfe465c1e4c3926deadb262bf4600a8acc342164ae0503b`.
- No original-game comparison, learned-policy evaluation, proof of single-robot impossibility or physical hardware test. The game score models the timed pass only. Supervisory control and full autonomy are different questions.

## Work record

Human hours were not logged separately. Codex assisted with research, programming, simulation, trace checks, rendering and writing. The maintainer reviewed a dock prototype and suggested a mast and wrist view per robot. The author is responsible for the final personal review. [Development notes](NOTES.md) cover the earlier fixed-base version, failed strategies, scope and replay conditions.

[data]: https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v1/recordings.zip
