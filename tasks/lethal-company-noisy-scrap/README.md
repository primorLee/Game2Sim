# Which load needs the long way back to the ship?

## Task

At the facility exit a mobile **Franka Emika Panda** must take five pieces of scrap aboard and leave before the clock runs out. One of two matching yellow mechanisms rattles when lifted, drawing a blind patrol into the short lane. The reference controller has time for one long trip around the cooling plant, so it has to choose its load.

- This is the return leg proposed in [#69](https://github.com/primorLee/Game2Sim/issues/69) for *Awareness of others*. [RULES.md](RULES.md#kept-changed-left-out) compares it with solo play in *Lethal Company*.
- Every winning trial has **five scored deliveries** of distinct pieces and **three kinds of action** beyond grasping and placing. The robot drives, presses the spring-loaded shutter button and pushes the departure lever forward. Both entrances have to close. The patrol can wipe out the whole haul on contact, even after four deliveries.
- The other arms run independently on the same layouts and rules. [Universal Robots UR5e](../lethal-company-noisy-scrap-ur5e/) · [Kinova Gen3 (7 DoF)](../lethal-company-noisy-scrap-gen3/)

## Environment

MuJoCo 3.5.0 runs at 500 Hz, with 50 Hz controller targets. Distances are metres, angles radians and time simulated seconds. A fixed 0.41 m pedestal supports the 7-joint arm and a parallel Panda hand. There is no lift joint. The arm uses Jacobian IK and joint servos for the 130 mm pickup. The joint effort limits include gravity compensation. Cargo moves under gravity, friction and contact.

The simplified mobile base translates along X then Y at fixed heading. It cannot tip or turn, and its wheel covers are visual. Targets advance at up to 0.8 m/s with a 210 N force limit per axis. With servo transients, a 500 Hz development run reached 0.854 m/s. The exterior, driver views, video and policy cameras use the native MuJoCo renderer. The sky, decorative surface details, static instrument labels and video captions have no separate dynamics. [Measurements and limitations](NOTES.md) · [Origins and licenses](ASSETS.md).

### Connect a policy

Add a function such as `def inspect_return(robot): ...` to [policies/plans.py](policies/plans.py). It receives [Tools](env/sim.py) and returns `None`. The simulator waits out any unused time on return. Run the new function with `--try inspect_return`. Use a separate working copy because changing a policy changes the task digest.

- `robot.observe(direction)` gives `rgb` (shoulder), `head_rgb` and `wrist_rgb`, each a 360 × 640 × 3 uint8 image. The head faces `"outbound"` by default, with `"inbound"`, `"west"` and `"east"` available. `audio` contains 800 mono float32 samples at 8 kHz. `xy`, `cargo` (physical count), `value` (retained credits), `door_closed`, `seconds_left` and `done` report the base and game status.
- `drive(x, y)` accepts −4.85 ≤ x ≤ 0.30 and −4.70 ≤ y ≤ 4.70. `grasp()` lowers, closes and lifts. `place()` lowers, releases and retracts. `press()` reaches down to the button. `push()` moves the open fingers against the back of the departure bar. `wait(seconds)` accepts 0 < seconds ≤ 300. The commands take simulated time, return no success signal and can miss. Nothing jumps into the hand.
- Start aligned at the first part. The nominal rack centers run from y = −4.04 through −3.16 at 0.22 m spacing, with up to 25 mm of jitter. Five receiving slots run from 3.16 to 4.04. For the button and lever, align at y = 4.22 and 4.40 respectively. Stand at x = 0 for both work surfaces. The bypass runs along x = −4.60. The interface does not supply the seed, object poses, contact flags or patrol state.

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

Each invocation starts from reset. Ordinary table replay runs on a CPU with no image rendering. Only policies reading cameras need a working OpenGL backend. No download is needed to play. To record a new development trial, use `RECORD_TRIALS=1 python "$S/run_trials.py" "$T" --try win --seeds 106`. It creates `recordings/win-106.jsonl.gz` and refuses to overwrite it.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 130.22 | 240 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 89.82 | 0 | 0 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 117.02 | 240 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 40.4 | 30 | 10 |
<!-- /results -->

The game score is the **retained value of the haul**, a proxy for the return. The five parts carry 30, 60, 36, 57 and 57 credits. The last two look alike and have equal value. Capture or being left behind wipes out the value. The cargo count remains visible. Benchmark points equal retained value divided by three plus 20 for successful departure. **Time stops while the policy thinks or observes.** The reference plans know the pickup coordinates. The first two use identical movements and change only whether a rattle triggers a detour. Disabling `hearing` keeps the rattle and contact detector active. The shortcut tries to claim the first piece five times.

The [supplementary controls](results/controls.csv) use eight matched pairs. Each pair swaps the noisy load without moving any object. The wrist-guided script using the sound after pickup four finished **16/16**. Choosing load four regardless of sound finished 8/16, and choosing five finished 8/16. Detouring with both using the reference controller finished 0/16. These are scripted results with known nominal stations. Run `python "$T/tests/replay_controls.py"` to compare every supplementary row.

At the 134 s deadline, the smallest wrist-guided margin was **0.164 s**. Even the fastest double detour needed 143.256 s with the cutoff disabled. See [per-seed times](results/deadline.csv) and [sensitivity to the deadline](NOTES.md#deadline-sensitivity).

## Watch and inspect

[The yard from above](views/yard.jpg) · [Ship](views/ship.jpg) · [Scrap](views/scrap.jpg) · [First pickup](views/pickup.jpg) · [Head after pickup](views/head.png) · [Wrist before pickup](views/wrist.png)

- Videos: [Win · 52.32 s](https://github.com/MichaelCao0/Game2Sim/releases/download/issue69-data-v3/panda-win-0.mp4) · [Loss · 41.64 s](https://github.com/MichaelCao0/Game2Sim/releases/download/issue69-data-v3/panda-lose-0.mp4). Both use seed 0 and show the same start.
- [Versioned dataset](https://github.com/MichaelCao0/Game2Sim/releases/tag/issue69-data-v3) · [ZIP · 117.1 MB](https://github.com/MichaelCao0/Game2Sim/releases/download/issue69-data-v3/panda-data.zip) · [SHA-256 manifest](https://github.com/MichaelCao0/Game2Sim/releases/download/issue69-data-v3/SHA256SUMS) · [Download and verify](ASSETS.md#inspect-the-evidence)

Jump to **37.20 s** in either video. The last yellow part starts to rattle. The winning plan takes the bypass, closes both entrances and pushes the lever at 51.00 s. It keeps all 240 credits. The losing plan drives straight and gets caught at 40.32 s. Four pieces remain aboard but the retained value falls from 183 to zero.

The 720p videos use the native MuJoCo driver view with head and wrist insets. Transfers run at 6× between slower 1× segments. The HUD shows the active speed, simulation time, plan, seed, cargo count and credits. The ZIP contains all 64 state streams and matching poses (151,077 saved states), 72 control results, event logs and both video frame maps. The [trial table](results/trials.csv) and [traces](results/traces/) are also in this checkout.

## Player trials

[Seven checks](results/self-check.md) · [All model scores](results/models/scores.csv). GPT-6.3 Astra and GPT-6.2 Astra each wrote three policies. On this arm in the last round, the audio-based policy won both paired starts. The policy that chose from a reset image won one. The two starts were reused for feedback. The return omits landing and indoor exploration.

## Work record

@MichaelCao0 chose the task, the contribution goal and the revisions to pursue. Codex assisted with research, implementation, original scene assets, testing, analysis and recordings. The maintainer confirmed the ability category and requested scene views. The author's hours and final human verification are pending. No original game session, physical robot or learned policy was tested. The fixed-heading base and return scope still await maintainer review.
