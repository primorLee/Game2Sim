# Job Simulator · Soupception

Can a robot make soup out of its own soup? In this kitchen a batch consumes one pot of water. Both plans press the tap twice and transfer the same ingredients. Only one leaves enough water for the second cook.

[![Panda at the wood counter with a burner and metered tap](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/1c193bf64ea517ec6c8049e3836d4f71fe6009f0/soupception/kitchen.jpg)](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/1c193bf64ea517ec6c8049e3836d4f71fe6009f0/soupception/win.mp4)

## Task

- [Proposal #162](https://github.com/primorLee/Game2Sim/issues/162) · `job-simulator-soupception` · Understanding mechanisms
- Cook two foods, stage the resulting can, refill the pot, then cook that same can with the third food. Each progress mark is worth 10 points. Only the nested cook earns the binary achievement. Staging is optional for completion.
- Every winning baseline run has **10 scored sub-goals** (two fills, three fresh ingredients, two cooks, can removal, staging and return) and **3 kinds of action** (grasp, place and press). The two plans differ only in the timing of the second tap press.
- [Rules, sources and scoring](RULES.md) · [Robot measurements and review notes](NOTES.md) · [Asset credits](ASSETS.md)

## Environment

One fixed Franka Emika Panda with a parallel gripper reaches the entire station. The fixed hot burner and a metered pot filler keep the recipe within reach. Recipe events exchange ingredients for cans. The water level is a discrete state. The task leaves out fluid dynamics, travel to a sink and other kitchen jobs. Transfers rely on friction and contact. Nothing attaches an object to the fingers or snaps it into a target.

- **Build.** MuJoCo 3.3.7, Python 3.13, Linux x86-64 CPU. All required assets are included. The 500 Hz physics loop samples task detectors at 100 Hz and records states at 20 Hz plus the terminal step. Only camera use requires OpenGL.
- **Reset.** Start above the tap with a dry pot. A seed permutes three foods and varies their positions and the plate by up to 11 mm per axis. Development and layout checks used seeds 0–99, including the 16 reported seeds 0–15. No training took place. Seeds 100–999 remain available for training. A second check uses 1000–1015.
- **Observations.** Two 960 × 540 RGB images (overhead and wrist), nine joint positions and velocities (seven angles and two finger displacements, SI units), seconds, progress mark count and a terminal flag. No object positions, contact labels or seed are returned.
- **Actions.** At 10 Hz send seven absolute joint targets in radians and one gripper aperture in metres. Targets use the model's angle limits, with a 2 rad/s command slew limit. Aperture is clamped to 0–0.08 m. Policy computation pauses simulation time. The watchdog ends a stalled episode at 180 simulated seconds.

To run an external model from this directory, create a new environment per episode. Replace the hold action with a function of the observation and repeat until `done`. On a headless Linux host with Mesa, set `MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1` before importing MuJoCo.

```python
from env.interface import Environment

env = Environment(seed=0)
try:
    obs = env.observe()
    obs = env.step([*obs["joints"][:7], 0.072])
finally:
    env.close()
```

The scripted plans use surveyed part positions. A new scripted function `my_plan(robot)` in [policies/plans.py](policies/plans.py) can call `pick`, `place`, `press` and `wait`. Run it with `--try my_plan` without changing the results table. Treat that robot object as privileged. Pass only the observations above to visual policies.

## Run it

From the repository root on Linux, use a fresh virtual environment.

```bash
TASK=tasks/job-simulator-soupception
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r "$TASK/env/requirements.txt"
RUN=skills/game2sim/scripts/run_trials.py
python "$RUN" "$TASK" --replay --only win --seeds 0
python "$RUN" "$TASK" --try nothing
python "$RUN" "$TASK" --replay
python skills/game2sim/scripts/check_task.py "$TASK" --strict
(cd "$TASK" && python -m unittest discover -s tests && python audit.py)
```

The full replay runs `win`, `lose`, `lose_rule_off` and `shortcut`. Use `--only` to select one. The audit checks the resulting local recordings against all 64 committed traces. [NOTES.md](NOTES.md) also covers independent downloads and replay rendering.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 48.92 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 50.78 | 0 | 80 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 48.79 | 1 | 90 |
| Shortcut | `shortcut` | 0/16 | 0 | 49.55 | 0 | 80 |
<!-- /results -->

- Videos: [Win](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/1c193bf64ea517ec6c8049e3836d4f71fe6009f0/soupception/win.mp4) · [Loss](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/1c193bf64ea517ec6c8049e3836d4f71fe6009f0/soupception/lose.mp4) · [16 recordings](https://github.com/KeyuZHU19/Game2Sim/tree/1c193bf64ea517ec6c8049e3836d4f71fe6009f0/soupception/records) · [Checksums](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/1c193bf64ea517ec6c8049e3836d4f71fe6009f0/soupception/SHA256SUMS)
- Both early presses fill only one pot. Keeping water after the first cook changes the same plan to 16/16 successes. Its score is 90 because no refill is needed. A suspended can fails 16/16 until containment is relaxed.
- [Additional checks](results/diagnostics.csv) give 16/16 wins on seeds 1000–1015 and a zero-score idle timeout.
- All three local benchmark checks apply. Results use simulated time with the clock paused during policy computation. The achievement and walkthroughs support reusing the first can and refilling the pot. Neither plan was played in the original game for this contribution. These are simulator results only.

## Work record

- **Author.** [KeyuZHU19](https://github.com/KeyuZHU19) set the scope, simulator, visual goals and review requirements. Human hours were not logged. No project-team implementation assistance was used.
- **AI assistance.** Codex researched the mechanic, designed and implemented the adaptation, ran the tests, reviewed traces and sampled rendered frames, and drafted the documentation. These are author-side checks. Independent review and human verification of the AI-assisted work remain open.
- **Iteration.** An early faucet crossed the carrying path. Lowering the pipe and testing its collision geometry cleared the route. An end-time discrepancy in failure records was fixed before the final run.
