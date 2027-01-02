# Which load needs the long way back to the ship?

## Task

At the facility exit a mobile **Franka Emika Panda** must take five pieces of scrap aboard and leave before the clock runs out. One of two matching yellow mechanisms rattles when lifted, drawing a blind patrol into the short lane. The robot has time for one long trip around the cooling plant, so it has to choose its load.

- This is the return leg proposed in [#69](https://github.com/primorLee/Game2Sim/issues/69) for *Awareness of others*. [RULES.md](RULES.md#kept-changed-left-out) compares it with solo play in *Lethal Company*.
- Every winning trial has **five scored deliveries** of distinct pieces and **three kinds of action** beyond grasping and placing. The robot drives, presses the spring-loaded shutter button and pulls the departure handle. Both entrances have to close. A touch by the patrol ends the run.
- The other arms run independently on the same layouts and rules. [Universal Robots UR5e](../lethal-company-noisy-scrap-ur5e/) · [Kinova Gen3 (7 DoF)](../lethal-company-noisy-scrap-gen3/)

## Environment

MuJoCo 3.5.0 runs at 500 Hz, with 50 Hz controller targets. Distances are metres, angles radians and time simulated seconds. A fixed 0.41 m pedestal supports the 7-joint arm and a parallel Panda hand. There is no lift joint. The arm uses Jacobian IK and joint servos for the 130 mm pickup. Cargo moves under gravity, friction and contact.

The simplified mobile base translates along X then Y at fixed heading. It cannot tip or turn, and its wheel covers are visual. Targets advance at up to 0.8 m/s with a 210 N force limit per axis. With servo transients, a 500 Hz development run reached 0.854 m/s. The exterior, driver views, video and policy cameras use the native MuJoCo renderer. The sky, decorative surface details, static instrument artwork and video captions have no separate dynamics. [Measurements and limitations](NOTES.md) · [Origins and licenses](ASSETS.md).

### Connect a policy

Add a function such as `def inspect_return(robot): ...` to [policies/plans.py](policies/plans.py). It receives [Tools](env/sim.py) and returns `None`. The simulator waits out any unused time on return. Run the new function with `--try inspect_return`. Use a separate working copy because changing a policy changes the task digest.

- `robot.observe(direction)` gives `rgb` (shoulder), `head_rgb` and `wrist_rgb`, each a 360 × 640 × 3 uint8 image. The head faces `"outbound"` by default, with `"inbound"`, `"west"` and `"east"` available. `audio` contains 800 mono float32 samples at 8 kHz. `xy`, `cargo`, `door_closed`, `seconds_left` and `done` report the base and game status.
- `drive(x, y)` accepts −4.85 ≤ x ≤ 0.30 and −4.70 ≤ y ≤ 4.70. `grasp()` lowers, closes and lifts, including on the handle. `place()` lowers, releases and retracts. `press()` reaches down to the button. `wait(seconds)` accepts 0 < seconds ≤ 300. The commands take simulated time, return no success signal and can miss. Nothing jumps into the hand.
- Start aligned at the first part. The nominal rack centers run from y = −4.04 through −3.16 at 0.22 m spacing, with up to 25 mm of jitter. Five receiving slots run from 3.16 to 4.04. The button and handle are at 4.22 and 4.40. Stand at x = 0 for both work surfaces. The bypass runs along x = −4.60. The interface does not supply the seed, object poses, contact flags or patrol state.

## Run it

From the repository root, in a Python 3.12 virtual environment on Linux with EGL and Mesa available, run

```bash
T=tasks/lethal-company-noisy-scrap
S=skills/game2sim/scripts
python -m pip install -r "$T/env/requirements.txt"
export MUJOCO_GL=egl EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=1
python "$S/run_trials.py" "$T" --replay --only win --seeds 0
python "$S/run_trials.py" "$T" --replay --only win,lose,lose_rule_off,shortcut
python "$S/run_trials.py" "$T" --try nothing --seeds 106
python "$S/run_trials.py" "$T" --try vision_baseline --seeds 0
python "$S/run_trials.py" "$T" --try shortcut --off manifest --seeds 106
python "$T/tests/replay_controls.py" --only front
python "$S/check_task.py" "$T" --strict
```

Each invocation starts from reset. The first replay took 25.4 s on a shared Xeon Platinum 8558. Ordinary table replay runs on a CPU with no image rendering. Only policies reading cameras need a working OpenGL backend. No download is needed to play. To record a new development trial, use `RECORD_TRIALS=1 python "$S/run_trials.py" "$T" --try win --seeds 106`. It creates `recordings/win-106.jsonl.gz` and refuses to overwrite it.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 130.26 | 5 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 89.82 | 3.5 | 56 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 117.06 | 5 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 40.45 | 1 | 16 |
<!-- /results -->

The game-score column counts current cargo, a proxy for return progress. The benchmark awards 16 points per recovered piece and 20 for departure. **Time stops while the policy thinks or observes.** The reference plans know the pickup coordinates. The first two use identical movements and change only whether a rattle triggers a detour. Disabling `hearing` keeps the rattle and contact detector active. The shortcut tries to claim the first piece five times.

The [supplementary controls](results/controls.csv) use eight matched pairs. Each pair swaps the noisy load without moving any object. The wrist-guided script using the sound after pickup four finished **16/16**. Choosing load four regardless of sound finished 8/16, and choosing five finished 8/16. Detouring with both using the reference controller finished 0/16. These are scripted results with known nominal stations. Run `python "$T/tests/replay_controls.py"` to compare every supplementary row.

## Watch and inspect

- Videos: [Seed 0 win](https://github.com/MichaelCao0/Game2Sim/releases/download/issue69-data-v1/panda-win-0.mp4) · [Seed 0 loss](https://github.com/MichaelCao0/Game2Sim/releases/download/issue69-data-v1/panda-lose-0.mp4)
- [All 64 full-state recordings and pose arrays](https://github.com/MichaelCao0/Game2Sim/releases/download/issue69-data-v1/panda-data.zip) · [Checksums](https://github.com/MichaelCao0/Game2Sim/releases/download/issue69-data-v1/SHA256SUMS) · [Download commands](ASSETS.md#download-the-evidence)
- [Two routes](https://github.com/MichaelCao0/Game2Sim/releases/download/issue69-data-v1/yard.jpg) · [Rack](https://github.com/MichaelCao0/Game2Sim/releases/download/issue69-data-v1/scrap.jpg) · [Three arms](https://github.com/MichaelCao0/Game2Sim/releases/download/issue69-data-v1/arms.jpg) · [Policy views](https://github.com/MichaelCao0/Game2Sim/releases/download/issue69-data-v1/sensors.jpg) · [Pressure button and departure](https://github.com/MichaelCao0/Game2Sim/releases/download/issue69-data-v1/airlock.jpg)

## Work record

@MichaelCao0 chose the task, the contribution goal and the revisions to pursue. Codex assisted with research, implementation, original scene assets, testing, analysis and recordings. The maintainer confirmed the ability category and requested scene views. The author's hours and final human verification are pending. No original game session, physical robot or learned policy was tested.
