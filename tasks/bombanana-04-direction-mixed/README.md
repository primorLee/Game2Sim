# Field Relay · Touch edition · Franka Emika Panda / Hello Robot Stretch 3 / Unitree G1

Three robots share a timed service case in a van. The operator sets four colored sliders and enters four directions while keeping an independent rising slider away from its stop. The operator cannot see colors, the observer cannot hear the other two, and the reader can answer only by moving.

## Task

- `bombanana-04-direction-mixed` takes one round from the original 30-level campaign, [BOMBANANA! Level 4](https://www.youtube.com/watch?v=iBSQ5rYwxhc&t=793s). [Proposal #226](https://github.com/primorLee/Game2Sim/issues/226) names @2019wakeup for the design, implementation and evaluation. OpenReview [~Honggan_Lu1](https://openreview.net/profile?id=~Honggan_Lu1). Human video review is pending.
- The main decision is when to interrupt a puzzle to return the slider. It can be serviced during lookup, travel or an exchange of messages. Waiting for the whole current module is risky.
- There are **eight scored advances**. Four different physical detents and four sequential correct presses count. A win requires all eight. Opening, probing six pins, sliding a selector, pulling back the independent control, depressing a sprung button and batting a loose ball at a faulted device are separate actions. None requires a grasp or a placement. Signals, resets and movement give no points.
- [Source comparison and numbers](RULES.md) · [Assets, sources and licenses](ASSETS.md) · [Sensors, physical simplifications and work log](NOTES.md). The fixture, lookup symbols, layout generator, interior and UI are original work. There is no imported game content.

## Environment

A is a fixed Panda. B is a Hello Robot Stretch 3 with powered wheels and a head camera. C is a Unitree G1 on a contact-supported riser. B drives between viewpoints and moves loose props. C turns, leans, clears its sight line and gestures while standing. G1 does not walk, and its rigid hands do not qualify as dexterous hands.

- [Three Panda arms](../bombanana-04-direction), [three UR5e arms](../bombanana-04-direction-ur5e) and [three xArm7 arms](../bombanana-04-direction-xarm7) each play every trial independently. [The mixed team](../bombanana-04-direction-mixed) adds a wheeled base and a standing humanoid. All use the same case, time scale, physical thresholds, plans, seeds and goals.
- A registers the closed case by wrist contours, probes six moving pins and verifies each button stroke. Its controller uses contact force and visible progress. It never receives a picture of a digit as a code input. B sees colors and interprets C's wrist trajectory in RGB at 10 Hz. C must turn toward a calibrated lectern to read the printed arrows. A and B send short messages to C. B gets no incoming speech and C has no text output. A receives its layout, slot and direction messages only from B. The visual and hearing restrictions, servo assumptions and allowed message routes are in [NOTES.md](NOTES.md).
- Physics runs at 400 Hz, outer control at 100 Hz and state logging at 20 Hz plus a terminal row. Each camera exposure also has its own timestamp and joint state. One simulation second advances all game clocks by one second. Rendering and process wall time do not move the countdown.
- Official seeds 0–15 and additional fixed-manual seeds 200–207 vary the A mount, key depth, spring resistance, selector friction, insert, colors, clue pairs and communication timing. The physical seed never selects the standard manual. A fixed handout can be memorized. [Supplementary tests](../bombanana-04-direction/results/self-check/README.md) distinguish this shortcut from collaboration on a changed page.
- All views use MuJoCo 4.0.1 Filament offscreen. The main picture comes from the seated B player position, switching to B’s actual head or wrist camera during gestures. The full-color seat and spectator HUD are not policy inputs. Three simultaneous insets preserve the restricted sensor views. A tested Apple M4 supports this graphics path. The replay needs a compatible graphics context, so `on_github` is null. Hardware transfer and cross-GPU replication have not been established.

## Run it

Run at the repository root in an environment with Python 3.12 and working offscreen graphics. Install FFmpeg with libx264 only to make a film.

```sh
T=tasks/bombanana-04-direction-mixed
S=skills/game2sim/scripts
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r "$T/env/requirements.txt"
python -B "$S/check_task.py" "$T" --strict
python -B "$S/run_trials.py" "$T" --replay --only win --seeds 0
python -B "$S/run_trials.py" "$T" --replay
python -B "$S/run_trials.py" "$T" --try shortcut --off operator_only --seeds 0-15
python -B "$T/movie.py" --input "$T/recordings/win-0.npz" --output demo.mp4 --sheet demo.jpg
```

Each trial constructs a fresh model and data. `--try win --seeds 0` plays a fresh sample without writing the table. Set `RECORDINGS` to another directory to preserve a local recording. For a new version of the task, use `--again` on all four conditions and on `--only win --seeds 200-207`, then use `check_task.py "$T" --write --strict`. The [scanner](../../skills/game2sim/scripts/scan_layouts.py) uses `"$T" --seeds 0-159`.

The [joint API](env/control.py) exposes `JointSession` for 100 Hz motor references and separate observations. It does not automatically handle returns or provide an answer. The [physical controls and pressure audit](../bombanana-04-direction/results/self-check/README.md) use the recorded positions, forces and independent contact tests.

## Model interface

In a separate working copy, add a function `my_plan(team)` to `policies/plans.py`. Use `from env.interface import ports` and create `observe, act = ports(team, role)` with `role` equal to `"A"`, `"B"` or `"C"`. Call `observe()` to get the role camera, proprioception, clock, strikes, progress and permitted messages. Use `act("wait", 0.1)` to advance time. Other tools include A's `lift`, `probe`, `slide`, `press` and `return`, B's `look` and `recover`, and C's `read` and `sign`. See [argument definitions](env/interface.py). The trial wrapper supplies the outcome. Run `python -B "$S/run_trials.py" "$T" --try my_plan --seeds 0` from the repository root. Restore the original policies before replaying the recorded trials.

A player receives only its own role observations, including the public counters. The shared scheduler is trusted. Keep evaluator arrays, traces and other agents’ images private. Review the executable code before running it. The Python API does not isolate malicious code.

The [two independent model submissions](../bombanana-04-direction/results/models/README.md) call [Pad](env/player.py) for wrist registration, contact sensing, calibrated image observations, timed mechanical actions and role-restricted messages. The programs choose the strategy. The player card, original code, outcome of each scored action and reproduction commands are included.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 125.36 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 27.07 | 0 | 25 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 124.59 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 127.07 | 0 | 50 |
| Winning plan, new seeds | `win` | 8/8 | 0 | 124.83 | 1 | 100 |
<!-- /results -->

- [Win](https://github.com/2019wakeup/Game2Sim/releases/download/field-relay-04-evidence-v2/mixed-win.mp4) · [Loss](https://github.com/2019wakeup/Game2Sim/releases/download/field-relay-04-evidence-v2/mixed-lose.mp4) · [All demonstrations and full-state data](https://github.com/2019wakeup/Game2Sim/releases/tag/field-relay-04-evidence-v2). Full runs at 1×, with player POV, sensor insets and a final hold.
- Mixed team views of the same fixture · [Whole van](https://raw.githubusercontent.com/2019wakeup/Game2Sim/2a27905543b1c85bce3de9e877c42f9e669aead5/images/whole.png) · [Controls](https://raw.githubusercontent.com/2019wakeup/Game2Sim/2a27905543b1c85bce3de9e877c42f9e669aead5/images/close.png) · [Panda at work](https://raw.githubusercontent.com/2019wakeup/Game2Sim/2a27905543b1c85bce3de9e877c42f9e669aead5/images/work.png) · [Stretch camera](https://raw.githubusercontent.com/2019wakeup/Game2Sim/2a27905543b1c85bce3de9e877c42f9e669aead5/images/stretch-head.png).
- [Trial table](results/trials.csv) · [Layout scan](results/layouts.csv) · [Traces](results/traces) · [State file for seed 0](https://github.com/2019wakeup/Game2Sim/releases/download/field-relay-04-evidence-v2/mixed-win-0.npz) · [All 24 seeds and model results](https://github.com/2019wakeup/Game2Sim/releases/download/field-relay-04-evidence-v2/recordings.csv) · [Checksums](../bombanana-04-direction/results/self-check/SHA256SUMS).
- [Seven-item review](../bombanana-04-direction/results/self-check.md) · [Mechanical tests](../bombanana-04-direction/results/self-check/objects/) · [Collision surface measurements](../bombanana-04-direction/results/self-check/objects/shape.md) · [Verification of masses](../bombanana-04-direction/results/self-check/objects/evidence.md). A human still has to watch the full films and record feedback.

## Work record

Codex (GPT-6) assisted with implementation, repairs and evaluation. Independent Codex sessions played the model tests. Human hours were not logged. No direct core-team assistance was recorded. [Notes](NOTES.md) cover failed trials, calibration limits, simplifications and the distinction between the simulated benchmark and the commercial game.
