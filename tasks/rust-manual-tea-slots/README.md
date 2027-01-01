# Rust · Can the right ingredients in the wrong slots make tea?

## Task

A fixed ARX R5a arm loads four of six portions for Basic Ore Tea or Basic Wood Tea, then depresses a spring switch. The requested batch earns one unit of output after five seconds. Matching ingredient counts alone fails because the **final slot arrangement** matters, in any order of arrival.

[Proposal #99](https://github.com/primorLee/Game2Sim/issues/99) · [Rules and adaptations](RULES.md) · [Asset sources](ASSETS.md) · [Experiments and limitations](NOTES.md)

![The R5a, portion rack, mixing rail and switch](https://raw.githubusercontent.com/zijianzhang30/Game2Sim/62af4e73f0613cf68b06f6dfa58173698d9a63b7/scene/main.png)

- Videos: [Win on seed 300](https://raw.githubusercontent.com/zijianzhang30/Game2Sim/62af4e73f0613cf68b06f6dfa58173698d9a63b7/R5-win.mp4) · [Wrong order on seed 300](https://raw.githubusercontent.com/zijianzhang30/Game2Sim/62af4e73f0613cf68b06f6dfa58173698d9a63b7/R5-lose.mp4)
- [19 state recordings](https://github.com/zijianzhang30/Game2Sim/tree/62af4e73f0613cf68b06f6dfa58173698d9a63b7/recordings) · [Four views](https://github.com/zijianzhang30/Game2Sim/tree/62af4e73f0613cf68b06f6dfa58173698d9a63b7/scene) · [Checksums](https://github.com/zijianzhang30/Game2Sim/blob/62af4e73f0613cf68b06f6dfa58173698d9a63b7/SHA256SUMS)
- Proposed ability **Understanding mechanisms**. Five scored sub-goals in each win comprise four distinct, correctly seated portions and the completed batch. Three physical actions are grasping, placing and pressing. The first four credits disappear when the respective cups leave the tray before activation.
- In [seed 300](results/traces/win-300-0.jsonl), the four releases qualify at 12.75, 25.03, 38.14 and 49.43 s. The fingers depress the cap 4.404 mm at 56.48 s. Output arrives at 61.48 s. The [control](results/traces/lose-300-0.jsonl) picks the same four IDs, swaps the two middle destinations, seats every cup and fails at the switch.

## Environment

Python 3.12, CPU MuJoCo 3.8.0, NumPy 2.3.1, Pillow 12.2.0. No game installation, GPU or agent service is required for the scored trials. The public LLM4Robot-Bench files provide the R5a, kinematics, simulation limits and grasp/release diagnostics. The proposal originally targeted Isaac Sim. CPU replay makes the task accessible to the repository runner.

The six cups are rigid free bodies with fixed berries. They can slip or tip. The arm is bolted down. The fixture and reservoir are fixed. The background, labels, hoses, dial and fill scale are decorative. Pressing is physical, processing is timed, and output is counted. Liquid, spills, ingredient consumption and an animated brewer are omitted. The films add a clock, plan, recipe, measured tray state, speed, score and a synchronized wrist inset to the same MuJoCo scene.

## Run it

From this directory inside Game2Sim, with Git and a clean Python 3.12 virtual environment active, run

```sh
unset PHYS_LADDER
python -m pip install -r env/requirements.txt
python env/bootstrap.py
python -m unittest discover -s tests -t .
S=../../skills/game2sim/scripts
python "$S/run_trials.py" . --replay --only win --seeds 300
python "$S/run_trials.py" . --replay --endings
python "$S/check_task.py" . --strict
```

Each call resets from the seed. Use `--only lose`, `--only lose_rule_off` or `--only shortcut` for the other conditions. Omit `--endings` for exact comparison. To record a fresh replay set `R5_RECORDINGS` to a new directory. [ASSETS.md](ASSETS.md) explains downloading, auditing and rendering the archived states.

### Add a policy

Define `def my_plan(tools):` in [policies/plans.py](policies/plans.py), call the tools below and return normally. Run `python "$S/run_trials.py" . --try my_plan --seeds 0`. A callable also works directly with `env.trial.run(my_plan, 0)`. The simulator waits at the last command after return. Only the four named state-based scripts have internal access. The interface is for cooperative Python policies and provides no isolation for untrusted code.

| Tool | Observation or command |
| --- | --- |
| `observe(camera="overhead")` | 640×360 RGB from overhead, bench or the link6 wrist sensor, request, recipe, time, output, terminal flag and eight joint readings (six radians, two metres). No seed, poses of other objects, grasp state or contacts. |
| `pick_place(x, y, slot)` | Aim at an estimated source in base-frame metres. Close, lift and release at the numbered slot 1–4. There is no automatic alignment to a cup. |
| `move(x, y, z, gap)` | Top-down TCP motion in metres. X 0.16–0.42, Y −0.245–0.20, Z 0.019–0.136, full gap 0.004–0.069. Unreachable IK targets raise ValueError. |
| `press()`, `wait(seconds)` | Approach, close and push the fixed switch, or hold position for 0.01–180 s. Inspect the next observation to see the outcome. |

An OpenGL context is needed for pictures. With one available, try `python "$S/run_trials.py" . --try rgb --seeds 0-5` and `R5_RENDER_TESTS=1 python -m unittest discover -s tests -t .`. The RGB example estimates cup centres from a single calibrated overhead image. The control interval is 10 ms and physics integrates every 2 ms.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 62.27 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 57.46 | 0 | 40 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 62.46 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 54.67 | 0 | 40 |
<!-- /results -->

The table uses scripted state access. The simulation clock pauses during policy computation and advances during actions. A failed first press ends the episode. The separate benchmark score ranges from 0 to 100. The development range is 0–299, the final test is 300–315 and 1000–9999 is reserved for training. No training was performed. No learned policy, live Rust client or physical robot was evaluated.

## Work record

[@zijianzhang30](https://github.com/zijianzhang30) selected the task, directed the Bench reuse and is responsible for the submission. AI assistance covered rule research, design, implementation, simulation, checks, media and documentation. See [NOTES.md](NOTES.md) for the failed attempts, test procedure and remaining review questions.
