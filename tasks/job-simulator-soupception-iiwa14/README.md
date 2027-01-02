# Job Simulator · Soupception · KUKA LBR iiwa 14

Cook a batch of soup, then use its can as an ingredient. To win, cook a second batch with that can and fresh food. The tap gives one dose at a time and the pot cannot hold a spare.

[![KUKA LBR iiwa 14 in the working scene](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/soupception/iiwa14/at-work.jpg)](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/soupception/iiwa14/win.mp4)

## Task

[Proposal #162](https://github.com/primorLee/Game2Sim/issues/162) · Understanding mechanisms · `job-simulator-soupception-iiwa14`

**10 scored sub-goals** in the winning plan, comprising two fills, three fresh food deposits, two cooks, can removal, staging and return. The **3 kinds of action** beyond picking and placing are sliding the appliance selector into pot mode, turning up the burner and pressing the metered tap. Staging earns a mark but is optional for completion.

Select the stockpot and turn on the heat. Use the first can as an ingredient in the second recipe. The comparison changes only the timing of the second tap press. Each progress mark is worth 10 benchmark points.

[Kept, changed, left out](RULES.md#kept-changed-left-out) · [Reproduction and measurements](NOTES.md) · [Asset credits](ASSETS.md)

## Environment

One fixed KUKA LBR iiwa 14 uses a Panda parallel gripper in MuJoCo 3.3.7. Each model plays the full task separately. The base cannot tip or travel. The arms carry loose objects through friction and contact. No grasp welds or target snaps are used. The food and cans can slip. The slider, dial and plunger have physical joints. Only a completed recipe exchanges bodies. The water surface and stream visualize a state variable.

A sliding mode switch replaces appliance transformation. The pot stays visible. The educational food pieces are rigid and the reservoir is discrete. The input can becomes another sealed can via the recipe rule. No fluid or food deformation is claimed. Background props are visual only.

[Franka Emika Panda](../job-simulator-soupception/) · **KUKA LBR iiwa 14** · [Kinova Gen3](../job-simulator-soupception-gen3/)

- **Build.** MuJoCo 3.3.7, Python 3.13, Linux x86-64 CPU. All required assets are included. The 500 Hz physics loop samples task detectors at 100 Hz and records states at 20 Hz plus the terminal step. Only camera use requires OpenGL.
- **Reset.** The dry pot starts in griddle mode with heat off, three loose foods and an empty plate. A seed permutes three foods and varies their positions and the plate by up to 11 mm per axis. Development and layout checks used seeds 0–99, including the 16 reported seeds 0–15. No training took place. Seeds 100–999 remain available for training. A second check uses 1000–1015.
- **Observations.** Two 960 × 540 RGB images (overhead and wrist), nine joint positions and velocities (seven angles and two finger displacements, SI units), seconds, progress mark count and a terminal flag. It also returns the goal, seconds remaining and a display tuple for water, batch count, visible stream, cooking, pot selection and burner. No object positions, contact labels or seed are returned.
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

From the repository root on Linux with Python 3.13, use a clean virtual environment. The headless replay runs on a CPU. A seed-zero win took about 5.24 s on a Ryzen 9 8945HX during concurrent rendering.

```bash
TASK=tasks/job-simulator-soupception-iiwa14
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r "$TASK/env/requirements.txt"
RUN=skills/game2sim/scripts/run_trials.py
python "$RUN" "$TASK" --replay --only win --seeds 0
python "$RUN" "$TASK" --try nothing
python "$RUN" "$TASK" --replay
python skills/game2sim/scripts/check_task.py "$TASK" --strict
(cd "$TASK" && python -m unittest discover -s tests && python audit.py && python omissions.py)
```

Use `--replay --only lose`, `--replay --only lose_rule_off` or `--replay --only shortcut` to isolate a condition. The full replay produces the 64 state logs used by the local audit. [Download and render independent copies](NOTES.md#done).

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 61.27 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 63.03 | 0 | 80 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 61.04 | 1 | 90 |
| Shortcut | `shortcut` | 0/16 | 0 | 61.91 | 0 | 80 |
<!-- /results -->

[Win](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/soupception/iiwa14/win.mp4) · [Panda loss](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/soupception/panda/lose.mp4) · [16 recordings](https://github.com/KeyuZHU19/Game2Sim/tree/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/soupception/iiwa14/records) · [All models](https://github.com/KeyuZHU19/Game2Sim/tree/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/soupception) · [Checksums](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/soupception/SHA256SUMS)

With two early presses the second dose is wasted. Disabling water consumption lets the same plan win with 90 points, since there is no refill to score. A suspended can fails until containment is relaxed.

The [additional checks](results/diagnostics.csv) include 16 further wins on seeds 1000–1015 and an idle timeout. All 64 rows matched in a clean local replay. All three benchmark checks passed.

## Work record

- [KeyuZHU19](https://github.com/KeyuZHU19) chose the scope, simulator, visual goals and review priorities. Human hours were not logged. No implementation assistance from the project team was used.
- An OpenAI coding assistant using GPT‑6 researched the sources, adapted the mechanics, implemented the three variants, ran the checks, inspected the evidence and drafted the text. The author confirmed their review of this submission on 2 January 2027. Independent review remains open.
- An early crank alignment lost contact before heat came on. The first cook then failed and a later release was blocked. Changing the lever orientation made the end of travel reachable. A previous faucet crossed the carrying path. Its collision capsules now follow the lowered spout. The recipe is a discrete game event.
- The task uses the sources in [RULES.md](RULES.md). The original game was not played for this comparison. No learned policy or physical robot was tested.
