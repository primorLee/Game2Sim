# Sons of the Forest · Night power at camp · KUKA LBR iiwa 14

Deploy the solar panels, follow the wire to the active branch and fit a battery and five lamp modules. The lights dim under eight loads. Shed three work lights before the breaker trips. When the sun sets, keep the camp lit for five uninterrupted seconds. A wrong connection can still be repaired in the dark.

[![KUKA LBR iiwa 14 in the task](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/night-power/iiwa14/at-work.jpg)](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/night-power/iiwa14/win.mp4)

## Task

[Proposal #160](https://github.com/primorLee/Game2Sim/issues/160) · Understanding mechanisms · `sons-of-the-forest-night-power-iiwa14`

10 scored sub-goals. Seven construction marks cover deployment, a seated pack and five individual lamp modules. Powering the rail, bringing demand within capacity and completing the night watch add three. Three actions beyond pick and place are pulling the coupled panel linkage, pressing the spring switch and rotating the load isolator.

Each current mark gives ten benchmark points. Unseating a part loses its mark. A blackout or breaker trip drops the active score to zero. A wrong branch can be repaired within 16 s and a fresh five-second watch is mandatory. The bottom strip shows points. The right panel shows lit lamps, load, battery and the active timer.

[Kept, changed, left out](RULES.md#kept-changed-left-out) · [Measurements](NOTES.md) · [Asset credits](ASSETS.md)

## Environment

One fixed KUKA LBR iiwa 14 uses a Panda parallel gripper in MuJoCo 3.3.7. Each model plays the full task separately. The base cannot tip or travel. The arms carry loose objects through friction and contact. No grasp welds or target snaps are used. The pack and bulbs can slip or tip. The lead deploys both panels through coupled hinges. The test switch travels on a guide. The isolator turns on a hinge.

The job begins at an existing camp. It omits collecting parts, building a cabin and placing roof supports. The plug drives the panels through a mechanical linkage. The bulbs use push-in modules with a ribbed base and require no screw motion. Cables are fixed and the electrical model uses discrete loads. Background props are visual only.

[Franka Emika Panda](../sons-of-the-forest-night-power/) · **KUKA LBR iiwa 14** · [Kinova Gen3](../sons-of-the-forest-night-power-gen3/)

- **Build.** MuJoCo 3.3.7, Python 3.13, Linux x86-64 CPU. All required assets are included. The 500 Hz physics loop samples task detectors at 100 Hz and records states at 20 Hz plus the terminal step. Only camera use requires OpenGL.
- **Reset.** The lead, switch and isolator start open. The pack and five lamps are loose. Each consecutive pair of seeds shares the same six loose parts (±9 mm per axis) and reverses which dock feeds the lights. Development and layout checks used seeds 0–99, including the 16 reported seeds 0–15. No training took place. Seeds 100–999 remain available for training. A second check uses 1000–1015.
- **Observations.** The overhead and wrist cameras each supply a 960 × 540 RGB image. Proprioception consists of seven joint angles and two finger displacements, plus their velocities in SI units. Also returned are the instruction, elapsed and remaining seconds, raw mark count, terminal flag and a display tuple with switch, night phase, five lamp states, lead, isolator, demand, dimming, trip, charge percent, seated count, docked flag, repair time remaining, continuous watch, fuse time remaining, five seat bits and twilight (0–12). The three timers use centiseconds, with −1 for an inactive countdown. The interface withholds object poses, contacts and seed.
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

The scripted plans use surveyed part positions and wiring. A new scripted function `my_plan(robot)` in [policies/plans.py](policies/plans.py) can call `pick`, `place`, `press` and `wait`. Run it with `--try my_plan` without changing the results table. Treat that robot object as privileged. Pass only the observations above to visual policies.

All scene imagery comes from the live MuJoCo renderer. The replay uses that renderer on the recorded states, including the two insets. Pillow adds the dashboard and FFmpeg encodes the silent video. The overhead inset uses the policy camera at a smaller resolution. The top row shows replay speed and remaining simulator time. Critical actions play at 1× and intervening motion at 4×.

## Run it

From the repository root on Linux, a headless seed-zero win took 4.88 s on a Ryzen 9 8945HX during concurrent testing. No GPU or display is needed for scripted replay.

```bash
TASK=tasks/sons-of-the-forest-night-power-iiwa14
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r "$TASK/env/requirements.txt"
RUN=skills/game2sim/scripts/run_trials.py
python "$RUN" "$TASK" --replay --only win --seeds 0
python "$RUN" "$TASK" --replay
python skills/game2sim/scripts/check_task.py "$TASK" --strict
(cd "$TASK" && python -m unittest discover -s tests && python audit.py && python omissions.py)
```

Use `--replay --only lose`, `--replay --only lose_rule_off` or `--replay --only shortcut` to isolate a comparison. For additional plans run `python "$RUN" "$TASK" --try overload --seeds 0` or `python "$RUN" "$TASK" --try repair --seeds 0`. The full replay creates 64 state logs. For the diagnostic suite run `(cd "$TASK" && python diagnostics.py)`. [Download and check the winning records](NOTES.md#done).

## Results

[Seven-item review](../sons-of-the-forest-night-power/results/self-check.md) · [Independent attempts and per-mark results](../sons-of-the-forest-night-power/results/models/README.md)

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 72.91 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 83.91 | 0 | 0 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 72.91 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 83.87 | 0 | 0 |
<!-- /results -->

- Videos: [Full win](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/night-power/iiwa14/win.mp4) · [Inline replay](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/night-power/iiwa14/win.gif) · [Panda matched loss](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/night-power/panda/lose.mp4) · [Panda breaker trip](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/night-power/panda/overload.mp4) · [Panda night repair](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/night-power/panda/repair.mp4)

Only the connected branch can supply the lamps at night. Retaining daylight generation rescues the wrong-dock plan. The near miss fails unless terminal contact is relaxed. Extra runs include overload and repair. A calibrated overhead RGB rule chose the correct branch on seeds 16–19. Other pick positions remain surveyed.

The [diagnostic table](results/diagnostics.csv) contains 65 additional runs, including 16 further wins on layouts 1000–1015 and one idle timeout. A clean local run of the repository replay script reproduced every number in all 64 formal trials. These are scripted results.

## Work record

- [KeyuZHU19](https://github.com/KeyuZHU19) chose the scope, simulator, visual goals and review priorities. Human hours were not logged. No implementation assistance from the project team was used.
- An OpenAI coding assistant using GPT‑6 researched the sources, adapted the mechanics, implemented the variants, ran tests, inspected recordings and drafted the documentation. The author confirmed review of the preceding submission and requested this extension. The new evidence was checked by automated replay and AI-assisted visual inspection. Independent review is pending.
- Earlier prototypes could show 100 while the sun was still up, and a wrong connection ended the run before the player could correct it. The last mark now requires a complete watch. The repair plan moves the same free battery after a blackout and restarts the full timer.
- This contribution uses the sources in [RULES.md](RULES.md). No direct original-game playthrough, learned policy or physical robot test is claimed.
