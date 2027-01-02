# Rust · Can the right ingredients in the wrong slots make tea?

## Task

The Franka Emika Panda must prepare one Basic Ore Tea or Basic Wood Tea. It opens the tray, turns the selector, loads four of six portions and presses MIX. Having the right quantities only works if the colours occupy the right positions. The pickup sequence itself is free.

- Videos: [Complete win](https://raw.githubusercontent.com/zijianzhang30/Game2Sim/7dca95c1b54ced12f2f0cbc6593eed2d4e2e97c6/panda/win.mp4) · [Wrong order](https://raw.githubusercontent.com/zijianzhang30/Game2Sim/7dca95c1b54ced12f2f0cbc6593eed2d4e2e97c6/panda/lose.mp4) · [Both on seed 400](https://github.com/zijianzhang30/Game2Sim/tree/7dca95c1b54ced12f2f0cbc6593eed2d4e2e97c6/panda)
- [19 recordings](https://github.com/zijianzhang30/Game2Sim/tree/7dca95c1b54ced12f2f0cbc6593eed2d4e2e97c6/panda/recordings) · [Wrist image](https://raw.githubusercontent.com/zijianzhang30/Game2Sim/7dca95c1b54ced12f2f0cbc6593eed2d4e2e97c6/panda/wrist.png) · [Proposal #99](https://github.com/primorLee/Game2Sim/issues/99) · [Rules](RULES.md) · [Assets](ASSETS.md) · [Measurements](NOTES.md)

![Franka Emika Panda at the manual mixing station](https://raw.githubusercontent.com/zijianzhang30/Game2Sim/7dca95c1b54ced12f2f0cbc6593eed2d4e2e97c6/panda/main.png)

**Understanding mechanisms.** Every win has five scored sub-goals, one per distinct correctly seated portion plus a finished batch. A removed cup loses its credit. The three kinds of action beyond grasp and place are sliding open a cover, turning a recipe selector and pressing a switch. Each requires physical contact and measured joint travel.

In the [example win](results/traces/win-400-0.jsonl), the cover clears at 4.07 s and the dial selects Ore at 9.25 s. Seats qualify at 22.19, 31.51, 42.46, 51.76 s. MIX triggers at 57.39 s and one batch arrives at 62.39 s. The [loss](results/traces/lose-400-0.jsonl) swaps the two middle destinations and still seats every portion.

## Environment

Python 3.12 with CPU MuJoCo 3.8.0, NumPy 2.3.1 and Pillow 12.2.0. The three versions use identical fixture geometry, seeds, physical interlocks, scoring and clock. Each runs one fixed arm with a parallel gripper. [LLM4Robot-Bench](ASSETS.md) supplies the shared lift and release diagnostics and the R5a profile. The [arm adapter](env/arm.py) supplies the model, wrist camera, control limits and inverse kinematics. Scored runs need no graphics, game installation, private data or learned policy.

Six sealed 45 g tins with colour-coded lids can slip, tilt and lose support. Each represents one portion of the indicated ingredient. The cover, lever and switch are articulated. The tank and tray stay fixed. The worktop, guide hardware, metal pipes, room and fitted jars have collision shapes. Flat printing uses the surface underneath. The native renderer draws both policy views and films. The overlay adds the order, positions, time, plan, seed, speed, points and batch count. Mixing is a five-second processing interval with no liquid simulation.

## Run it

From this directory inside Game2Sim, with Git and a clean Python 3.12 virtual environment active, run

```sh
unset PHYS_LADDER
python -m pip install -r env/requirements.txt
python env/bootstrap.py
python -m unittest discover -s tests -t .
S=../../skills/game2sim/scripts
python "$S/run_trials.py" . --replay --only win --seeds 400
python "$S/run_trials.py" . --replay --endings
python "$S/check_task.py" . --strict
```

Each call resets from the seed. Use `--only lose`, `--only lose_rule_off` or `--only shortcut` for the other conditions. Omit `--endings` for exact comparison. To record a fresh replay set `R5_RECORDINGS` to a new directory. [ASSETS.md](ASSETS.md) explains downloading, auditing and rendering the archived states.

### Add a policy

Define `def my_plan(tools):` in [policies/plans.py](policies/plans.py), call the tools below and return normally. Run `python "$S/run_trials.py" . --try my_plan --seeds 0`. A callable also works directly with `env.trial.run(my_plan, 0)`. The simulator waits at the last command after return. Only the four named state-based scripts have internal access. The interface is for cooperative Python policies and provides no isolation for untrusted code.

| Tool | Observation or command |
| --- | --- |
| `observe(camera="overhead")` | 640×360 RGB from overhead, bench or the wrist sensor, request, recipe, elapsed and remaining time, benchmark score, output, terminal flag and seven arm angles in radians and two jaw positions in metres. No seed, poses of other objects, grasp state or contacts. |
| `pick_place(x, y, slot)` | Aim at an estimated source in station-frame metres. Close, lift and release at the numbered slot 1–4. There is no automatic alignment to a cup. |
| `move(x, y, z, gap)` | Top-down TCP motion in metres. X 0.16–0.42, Y −0.245–0.20, Z 0.019–0.136, full gap 0.004–0.069. Unreachable IK targets raise ValueError. |
| `open_lid()`, `select(product)` | Slide the cover or turn the selector to `"ore"` or `"wood"`. Either action can fail or be reversed through contact. |
| `press()`, `wait(seconds)` | Approach, close and push the fixed switch, or hold position for 0.01–180 s. Inspect the next observation to see the outcome. |

An OpenGL context is needed for pictures. With one available, try `python "$S/run_trials.py" . --try rgb --seeds 0-1` and `R5_RENDER_TESTS=1 python -m unittest discover -s tests -t .`. The RGB example estimates tin centres from a single calibrated overhead image. Control runs at 100 Hz, physics at 500 Hz. Cubic references limit commanded motion to 0.49 rad/s and 0.029 m/s per jaw. The clock pauses for computation between tools.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 63.56 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 58.79 | 0 | 40 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 63.79 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 55.9 | 0 | 40 |
<!-- /results -->

The four evaluation plans read simulation state. The simulation clock pauses during policy computation. A bad first press ends a trial. Source output is 0 or 1, separate from benchmark progress of 0–100. Seeds 0–399 are development, 400–415 are the fixed regression set and 1000–9999 are reserved for training. We kept all evaluation seeds through the revision, so the revised runs are not a fresh holdout. No training, real hardware or live game evaluation was used.

See the [seven-item audit](../rust-manual-tea-slots/results/self-check.md) and [independent player scripts](../rust-manual-tea-slots/results/models/README.md). Each player solved seed 400 on all three arms using the supplied positions and initial camera images. This single layout does not measure generalization.

## Work record

[@zijianzhang30](https://github.com/zijianzhang30) chose the task, requested the Bench integration and selected Franka and AgileX for the extension. OpenAI Codex (GPT-6) assisted with research, implementation, simulation, tests, media and documentation. [NOTES.md](NOTES.md) records verification, failures and open questions. Zijian Zhang reviewed all eight films and 24 stills and reported no problems. GPT-6.3 Astra and GPT-6.2 Astra each wrote a player script from a blind brief.
