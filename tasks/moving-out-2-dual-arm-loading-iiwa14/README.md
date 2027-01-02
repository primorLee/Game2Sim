# Moving Out 2 · Bay 04 · KUKA LBR iiwa 14 R820

Two mobile arms carry a cabinet together, release it on a truck's loading lip, push it into the bay and fetch four cartons. The move passes when all five loads are inside, released and still together by 92 seconds. Leaving at the same instant risks a collision at the single-file shelf, while waiting for a partner to finish takes too long.

[Watch the complete win](https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v2/win-iiwa14.mp4) · [Watch the Panda timeout](https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v2/lose-panda.mp4) · [Download full states][data] · [Read one trace](results/traces/win-6101-0.jsonl)

[![Two movers holding the cabinet at the dock](media/carry.jpg)](https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v2/win-iiwa14.mp4)

## Task

- **Question** How much time can two movers save by overlapping the same trips? [Proposal #17](https://github.com/primorLee/Game2Sim/issues/17) covers timed cooperative loading. The [starter idea](../../STARTER_IDEAS.md#load-parcels-before-a-deadline) varies route choice. Here the routes and grasps are held fixed and only the right mover's departure rule changes.
- **One decision** After both hands withdraw from the push, launch the right carton routine 2.4 s after the left routine starts (`win`), or wait for both left deliveries and the retreat (`lose`). The latter runs again with only `deadline` disabled. The clock comes from separate [development runs](results/controls.csv).
- **Five scored sub-goals and three kinds of action.** Deliver one cabinet and four distinct cartons. Drive, jointly lift a single heavy load and push it after releasing it. The push is a separate two-handed slide on a supporting surface. Ordinary grasping and placing contribute zero action types. A held or moving load cannot count. [Kept, changed, left out](RULES.md#kept-changed-left-out) · [delivery and scoring](RULES.md#scoring-start-and-end).
- **Author** [@ZZongzheng0918](https://github.com/ZZongzheng0918) chose the coordination question, requested the schedule comparison and directed the revisions. [Work record](#work-record).

## Environment

MuJoCo 3.4.0. Both vehicles carry a [KUKA LBR iiwa 14 R820](ASSETS.md) with a parallel Panda Hand. Each base has two slides and a yaw joint driven by limited forces and torque. Cargo moves through contact and friction. Each piece has a free joint. The game reads the physical state every 2 ms. The same job runs with [Franka Panda](../moving-out-2-dual-arm-loading/), [KUKA LBR iiwa 14](../moving-out-2-dual-arm-loading-iiwa14/) and [Kinova Gen3](../moving-out-2-dual-arm-loading-gen3/). Each version replaces both arms and uses the same seeds, rules, controller decision and clock.

[Whole bay](media/scene.jpg) · [Grip](media/close.jpg) · [Independent push](media/push.jpg) · [Four policy cameras](media/onboard.jpg) · [Last tick](media/finish.jpg)

**What a model sees and does.** One policy controls both movers. A 10 Hz callback gets four RGB views (one mast and one wrist on each robot), robot position and velocity, a clock, percentage score and an instruction. It sees no cargo coordinates, contact labels, target slots or seed. Each robot takes seven arm position targets, a jaw opening and planar velocity and turn commands. The simulation clock pauses for inference. The scripted baselines use privileged pickup and destination coordinates at reset, with no inference delay. [Interface, limits and sample policy](NOTES.md#camera-policy).

**Simplifications.** The bases cannot tip or skid. The wheels, tread, lamps, small fasteners, printed markings and most trim are visual. The dock, truck and surrounding stack proxies are static. The five loads can slip, fall or tip, but cannot deform, open, spill or break. Grasp tabs and level stands are adaptations. [Geometry, forces and failure modes](NOTES.md) · [asset licenses](ASSETS.md).

## Run it

From the repository root on Linux with Python 3.12, use a CPU and a network connection for initial package and model downloads. No GPU, display or account is needed for scoring. The first command block installs the packages listed in `task.json` and verifies the pinned meshes.

```bash
T=tasks/moving-out-2-dual-arm-loading-iiwa14
S=skills/game2sim/scripts
python3.12 -m venv .venv
. .venv/bin/activate
(cd "$T" && python -m pip install -r env/requirements.txt && python fetch_models.py)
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
| Winning plan | `win` | 16/16 | 0 | 68.86 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 16 | 92 | 0 | 72.5 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 115.42 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 92 | 0 | 80 |
| Winning plan, new seeds | `win` | 8/8 | 0 | 68.83 | 1 | 100 |
<!-- /results -->

- Videos: [full KUKA LBR iiwa 14 R820 win](https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v2/win-iiwa14.mp4) and [Panda loss](https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v2/lose-panda.mp4), seed 6101. [All four videos](https://github.com/ZZongzheng0918/Game2Sim/releases/tag/moving-out-2-loading-v2). Native MuJoCo views share the scoring clock. Text, score bars and speed are overlays. The loss includes a separately labelled collision on development seed 5400 after the timeout.
- [Table](results/trials.csv) · [traces](results/traces) · [audit](audit.py) · [controls](results/controls.csv). Against the same uncapped serial trips, overlapping work saved 46.55 s on average. [Paired results and limitations](NOTES.md#paired-results).
- [Archive][data] holds a win on every listed and additional seed plus all four conditions on 6101. [Format](RECORDINGS.md). SHA-256 `197a12e6dd982721d06e01f1cf400a38e5b0488ba742b863e8b5293c603bb914`.
- No instrumented comparison with the original game. No learned-policy evaluation. No hardware test or proof that every single-robot strategy fails. [Ten-question self-review](../moving-out-2-dual-arm-loading/SELF_REVIEW.md).

## Work record

Human hours were not logged separately. OpenAI Codex (GPT-6, build identifier unavailable) assisted with research, code, simulations, evidence checks, rendering and documentation. The author directed the work and retains responsibility for personal verification. [Notes](NOTES.md) record the earlier fixed-base prototype, the three-model revision, negative results and reproducibility limits.

[data]: https://github.com/ZZongzheng0918/Game2Sim/releases/download/moving-out-2-loading-v2/recordings-iiwa14.zip
