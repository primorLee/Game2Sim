# Sons of the Forest · Night power at camp · KUKA LBR iiwa 14

Fit a charged pack to the panel wired to five camp lamps. Switch on the rail, get an overloaded circuit back within capacity and keep all five lamps lit after the panels stop generating.

[![KUKA LBR iiwa 14 in the working scene](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/870b2901372f8bc4091604e40f9461de1d586ac3/v3/night-power/iiwa14/at-work.jpg)](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/870b2901372f8bc4091604e40f9461de1d586ac3/v3/night-power/iiwa14/win.mp4)

## Task

[Proposal #160](https://github.com/primorLee/Game2Sim/issues/160) · Understanding mechanisms · `sons-of-the-forest-night-power-iiwa14`

**5 scored sub-goals**, one per illuminated lamp. The **3 kinds of action** beyond picking and placing are pulling a captive connector along its guide, pressing the spring switch and rotating an isolator under load. These operate independent contact sensors. The arm also installs the battery and five bulb modules.

Follow the red lead to choose a dock. Pressing the switch powers five target bulbs and three hanging work lights. The reference plan turns the crank to disconnect the latter before the 10 s trip. A full pack supplies 30 lamp-seconds. Five lamps use 25 through the night. The lower strip shows live bulbs and points. Each required lamp adds 20 while lit and loses 20 when dark. Dim bulbs still count. The load and charge meters explain why a run showing 100 can still fail. Completion requires all five to survive the night within capacity.

[Kept, changed, left out](RULES.md#kept-changed-left-out) · [Reproduction and measurements](NOTES.md) · [Asset credits](ASSETS.md)

## Environment

One fixed KUKA LBR iiwa 14 uses a Panda parallel gripper in MuJoCo 3.3.7. Each model plays the full task separately. The base cannot tip or travel. The arms carry loose objects through friction and contact. No grasp welds or target snaps are used. The pack and bulbs can slip or tip. The captive lead and switch translate on guides. The isolator turns on a hinge.

This tests a wired camp that is already built. The connectors are guided, the bulbs have rigid bases and the pack uses a discrete load model. Scavenging, mounting panels and routing flexible wire are outside the task. Background props are visual only.

[Franka Emika Panda](../sons-of-the-forest-night-power/) · **KUKA LBR iiwa 14** · [Kinova Gen3](../sons-of-the-forest-night-power-gen3/)

- **Build.** MuJoCo 3.3.7, Python 3.13, Linux x86-64 CPU. All required assets are included. The 500 Hz physics loop samples task detectors at 100 Hz and records states at 20 Hz plus the terminal step. Only camera use requires OpenGL.
- **Reset.** The lead, switch and isolator start open. The pack and five lamps are loose. Each consecutive pair of seeds shares the same six loose parts (±9 mm per axis) and reverses which dock feeds the lights. Development and layout checks used seeds 0–99, including the 16 reported seeds 0–15. No training took place. Seeds 100–999 remain available for training. A second check uses 1000–1015.
- **Observations.** Two 960 × 540 RGB images (overhead and wrist), nine joint positions and velocities (seven angles and two finger displacements, SI units), seconds, lit lamp count and a terminal flag. It also returns the goal, seconds remaining and a display tuple for switch, darkness, five lamp states, plug, isolator, load, dimming, breaker trip, remaining charge in percent and twilight phase (0–12). No object positions, contact labels or seed are returned.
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

## Run it

From the repository root on Linux with Python 3.13, use a clean virtual environment. The headless replay runs on a CPU. A seed-zero win took about 7.7 s on a Ryzen 9 8945HX with concurrent jobs running.

```bash
TASK=tasks/sons-of-the-forest-night-power-iiwa14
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

For the extra failure shown in the video, run `python "$RUN" "$TASK" --try overload --seeds 0` from the same shell. Run `(cd "$TASK" && python diagnostics.py)` for the full diagnostic set.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 72.91 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 67.91 | 0 | 0 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 72.91 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 67.87 | 0 | 0 |
<!-- /results -->

[Win](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/870b2901372f8bc4091604e40f9461de1d586ac3/v3/night-power/iiwa14/win.mp4) · [Panda loss](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/870b2901372f8bc4091604e40f9461de1d586ac3/v3/night-power/panda/lose.mp4) · [Overload trip](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/870b2901372f8bc4091604e40f9461de1d586ac3/v3/night-power/panda/overload.mp4) · [16 recordings](https://github.com/KeyuZHU19/Game2Sim/tree/870b2901372f8bc4091604e40f9461de1d586ac3/v3/night-power/iiwa14/records) · [All models](https://github.com/KeyuZHU19/Game2Sim/tree/870b2901372f8bc4091604e40f9461de1d586ac3/v3/night-power) · [Checksums](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/870b2901372f8bc4091604e40f9461de1d586ac3/v3/night-power/SHA256SUMS)

Fitting storage to the spare circuit leaves all five lamps lit before sunset and none after. Leaving the three work lights connected trips the breaker before dusk in 16/16 extra runs per model. Relaxing terminal contact alone allows a near miss to power the circuit.

The [additional checks](results/diagnostics.csv) cover 49 runs, including 16 further wins on seeds 1000–1015 and an idle timeout. All 64 rows matched in a clean local replay. All three benchmark checks passed. The optional calibrated `camera_choice` plan also chose the circuit from overhead RGB on seeds 16–19 (4/4). It still uses surveyed pickup positions.

## Work record

- [KeyuZHU19](https://github.com/KeyuZHU19) chose the scope, simulator, visual goals and review priorities. Human hours were not logged. No implementation assistance from the project team was used.
- An OpenAI coding assistant using GPT‑6 researched the sources, adapted the mechanics, implemented the three variants, ran the checks, inspected the evidence and drafted the text. The author confirmed reviewing the prior submission on 2 January 2027 and requested this extension. The new run was checked by automated replay, archive checks and visual inspection with AI assistance. Independent review remains open.
- An early control lost a finger on the curved crank path. Changing the start angle kept the final arc accessible. A lightly damped iiwa wrist let the battery tilt into the dock rim. Joint armature and damping fixed that instability. Earlier pilots exposed mesh seams, a cached bright sky after sunset and low grip margin with a 130 g battery. The current pack weighs 100 g.
- The task uses the sources in [RULES.md](RULES.md). The original game was not played for this comparison. No learned policy or physical robot was tested.
