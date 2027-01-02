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
- Official seeds 0–15 and additional fixed-manual seeds 200–207 vary the A mount, key depth, spring resistance, selector friction, insert, colors, clue pairs and communication timing. The physical seed never selects the standard manual. The separate [transfer experiment](../bombanana-04-direction/results/self-check/README.md) changes the page without adding a new level. **A fixed page can be memorized.** Do not infer that three bodies are necessary from the task score alone.
- The three cameras and films use the same headless MuJoCo 4.0.1 Filament scene. The instrument overlay is spectator-only. No separate scene renderer or game installation is involved. Tested locally on an Apple M4 with offscreen graphics. A reviewer with a compatible graphics device must rerun the task, so `on_github` is null. Linux GPU, Windows, real hardware and learned agents have not been validated.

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

The [joint API](env/control.py) exposes `JointSession` for observations and separate motor references at 100 Hz. Its low-level tick has no automatic return, visual solver or task answer. The script implements these skills explicitly. The [paired action-tape test](../bombanana-04-direction/results/self-check/action_replay.py) changes the operator mount only. It replays actual robot commands without applying a single object pose. The [pressure audit](../bombanana-04-direction/results/self-check/probe_audit.py) derives each digit again from five-sample medians and checks the corresponding physical contacts.

## Model interface

In a separate working copy, add a function `my_plan(team)` to `policies/plans.py`. Use `from env.interface import ports` and create `observe, act = ports(team, role)` with `role` equal to `"A"`, `"B"` or `"C"`. Call `observe()` to get the role camera, proprioception, clock, strikes, progress and permitted messages. Use `act("wait", 0.1)` to advance time. Other tools include A's `lift`, `probe`, `slide`, `press` and `return`, B's `look` and `recover`, and C's `read` and `sign`. See [argument definitions](env/interface.py). The trial wrapper supplies the outcome. Run `python -B "$S/run_trials.py" "$T" --try my_plan --seeds 0` from the repository root. Restore the original policies before replaying the recorded trials.

Expose each role's callbacks only to that player. Never pass the shared team object, raw state archives, table, traces or other agents' images to a player. The Python interface is for integration and does not sandbox untrusted code. The scripted controller uses a shared scheduler. Independent two-model trials are outstanding.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 124.06 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 27.06 | 0 | 25 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 123.52 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 125.48 | 0 | 50 |
| Winning plan, new seeds | `win` | 8/8 | 0 | 124.28 | 1 | 100 |
<!-- /results -->

- [Win](https://github.com/2019wakeup/Game2Sim/releases/download/field-relay-04-evidence-v1/mixed-win.mp4) · [Loss](https://github.com/2019wakeup/Game2Sim/releases/download/field-relay-04-evidence-v1/mixed-lose.mp4) · [All demonstrations and full-state data](https://github.com/2019wakeup/Game2Sim/releases/tag/field-relay-04-evidence-v1). Full runs at 1× with a final hold. The main camera is a spectator view, with role views as insets.
- Mixed team views of the same fixture · [Whole van](https://raw.githubusercontent.com/2019wakeup/Game2Sim/2e780927016a37a02062c90761540735066e5641/images/whole.png) · [Controls](https://raw.githubusercontent.com/2019wakeup/Game2Sim/2e780927016a37a02062c90761540735066e5641/images/close.png) · [Panda at work](https://raw.githubusercontent.com/2019wakeup/Game2Sim/2e780927016a37a02062c90761540735066e5641/images/work.png) · [Stretch camera](https://raw.githubusercontent.com/2019wakeup/Game2Sim/2e780927016a37a02062c90761540735066e5641/images/stretch-head.png).
- [Trial table](results/trials.csv) · [Layout scan](results/layouts.csv) · [Traces](results/traces) · [24 state recordings](https://github.com/2019wakeup/Game2Sim/releases/download/field-relay-04-evidence-v1/mixed-recordings.zip) · [Checksums](../bombanana-04-direction/results/self-check/SHA256SUMS).
- [Seven-item review](../bombanana-04-direction/results/self-check.md). The newest scene-contact and soft-object requirements are not yet met. Pictures, limitations and the model and human review status are documented there.

## Work record

Codex (GPT-6) assisted with design, coding, debugging and evaluation. The CSV was generated before import into Git and therefore reports `no-git`. The official checker verifies its code fingerprint against the committed implementation. Individual human hours were not logged. No direct help from the core team was recorded. [Development notes](NOTES.md) document the failed trials, actuator limits, contact and camera assumptions, the differences from the commercial game and outstanding human review. No result here claims that a script played the commercial game.
