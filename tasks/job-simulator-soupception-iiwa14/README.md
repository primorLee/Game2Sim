# Job Simulator · Soupception · KUKA LBR iiwa 14

Make a can of soup, set it aside, refill the empty pot and cook the first can into a second one. Each refill takes two operations. Press the tap with the pitcher underneath, then guide the full pitcher along its rack until it tips into the pot. Returning the first can alone is also a valid recipe.

[![KUKA LBR iiwa 14 in the task](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/iiwa14/at-work.jpg)](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/iiwa14/win.mp4)

## Task

[Proposal #162](https://github.com/primorLee/Game2Sim/issues/162) · Understanding mechanisms · `job-simulator-soupception-iiwa14`

10 scored sub-goals on the standard route. Two water doses, three separate food deposits, two cooks, recovery of the first can, staging it and returning it to the pot. Four actions beyond pick and place are sliding the selector, turning the burner, pressing the tap and tipping the guided pitcher. Corn and the staging mark are optional for the achievement.

The source achievement is binary. Ten benchmark marks are worth ten points each. Wasting the second dose leaves a dry second batch at 80. Returning the can without corn wins with 90. The bottom strip shows points and the right panel shows the pitcher, pot, heat and batch count.

[Kept, changed, left out](RULES.md#kept-changed-left-out) · [Measurements](NOTES.md) · [Asset credits](ASSETS.md)

## Environment

One fixed KUKA LBR iiwa 14 uses a Panda parallel gripper in MuJoCo 3.3.7. Each model plays the full task separately. The base cannot tip or travel. The arms carry loose objects through friction and contact. No grasp welds or target snaps are used. The food and cans can slip. The slider, dial, plunger and tipping pitcher have physical joints. Only a completed recipe exchanges bodies. The water surface and stream visualize a state variable.

The stove stays visible when changing modes. A rack guides the pitcher. Rigid toy food and cans stand in for ingredients. Cooking replaces the consumed objects at the recipe event. The dose uses seven ballistic samples at the lower lip and a catch test at the pot rim. A boil or stream is a visual cue. There is no fluid mass, slosh or thermal solver. A plate-edge graze no longer counts as staging. The can must stay upright, released and supported within the plate for 150 ms. Background props are visual only.

[Franka Emika Panda](../job-simulator-soupception/) · **KUKA LBR iiwa 14** · [Kinova Gen3](../job-simulator-soupception-gen3/)

- **Build.** MuJoCo 3.3.7, Python 3.13, Linux x86-64 CPU. All required assets are included. The 500 Hz physics loop samples task detectors at 100 Hz and records states at 20 Hz plus the terminal step. Only camera use requires OpenGL.
- **Reset.** The dry pot starts in griddle mode with heat off, three loose foods and an empty plate. A seed permutes three foods and varies their positions and the plate by up to 11 mm per axis. Development and layout checks used seeds 0–99, including the 16 reported seeds 0–15. No training took place. Seeds 100–999 remain available for training. A second check uses 1000–1015.
- **Observations.** The overhead and wrist cameras each supply a 960 × 540 RGB image. Proprioception consists of seven joint angles and two finger displacements, plus their velocities in SI units. Also returned are the instruction, elapsed and remaining seconds, raw mark count, terminal flag and a display tuple with water in pot, batches, pour stream, cooking, pot mode, burner, pitcher full, tap flow, time in centiseconds, recovered can, can in current recipe, completion and heating percent. The interface withholds object poses, contacts and seed.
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

All scene imagery comes from the live MuJoCo renderer. The replay uses that renderer on the recorded states, including the two insets. Pillow adds the dashboard and FFmpeg encodes the silent video. The overhead inset uses the policy camera at a smaller resolution. The top row shows replay speed and remaining simulator time. Critical actions play at 1× and intervening motion at 4×.

## Run it

From the repository root on Linux, a headless seed-zero win took 5.21 s on a Ryzen 9 8945HX during concurrent testing. No GPU or display is needed for scripted replay.

```bash
TASK=tasks/job-simulator-soupception-iiwa14
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r "$TASK/env/requirements.txt"
RUN=skills/game2sim/scripts/run_trials.py
python "$RUN" "$TASK" --replay --only win --seeds 0
python "$RUN" "$TASK" --replay
python skills/game2sim/scripts/check_task.py "$TASK" --strict
(cd "$TASK" && python -m unittest discover -s tests && python audit.py && python omissions.py)
```

Use `--replay --only lose`, `--replay --only lose_rule_off` or `--replay --only shortcut` to isolate a comparison. For additional plans run `python "$RUN" "$TASK" --try can_only --seeds 0`. The full replay creates 64 state logs. For the diagnostic suite run `(cd "$TASK" && python diagnostics.py)`. [Download and check the winning records](NOTES.md#done).

## Results

[Seven-item review](../job-simulator-soupception/results/self-check.md) · [Independent attempts and per-mark results](../job-simulator-soupception/results/models/README.md)

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 82.5 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 82.43 | 0 | 80 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 80.44 | 1 | 90 |
| Shortcut | `shortcut` | 0/16 | 0 | 83.14 | 0 | 80 |
<!-- /results -->

- Videos: [Full win](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/iiwa14/win.mp4) · [Inline replay](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/iiwa14/win.gif) · [Panda matched loss](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/panda/lose.mp4) · [Panda can alone](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/9ec1950b24f4d82aecaa1978ced7359c5e02eafa/v5/soupception/panda/can_only.mp4)

The same two pours made too early leave the second batch dry. Turning off water consumption rescues that plan. The suspended can fails unless containment is relaxed. Extra runs cover the recovered can alone and an idle timeout.

The [diagnostic table](results/diagnostics.csv) contains 49 additional runs, including 16 further wins on layouts 1000–1015 and one idle timeout. A clean local run of the repository replay script reproduced every number in all 64 formal trials. These are scripted results.

## Work record

- [KeyuZHU19](https://github.com/KeyuZHU19) chose the scope, simulator, visual goals and review priorities. Human hours were not logged. No implementation assistance from the project team was used.
- An OpenAI coding assistant using GPT‑6 researched the sources, adapted the mechanics, implemented the variants, ran tests, inspected recordings and drafted the documentation. The author confirmed review of the preceding submission and requested this extension. The new evidence was checked by automated replay and AI-assisted visual inspection. Independent review is pending.
- In the first can-only test, Panda missed the can on four layouts and Gen3 on three. The open hand caught the tap on the path from the pitcher to the plate. A separate contact audit found brushes on ordinary routes as well. The revised path moves inboard before crossing the counter. The water and recipe rules are unchanged by this path fix.
- This contribution uses the sources in [RULES.md](RULES.md). No direct original-game playthrough, learned policy or physical robot test is claimed.
