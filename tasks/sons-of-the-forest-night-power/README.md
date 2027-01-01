# Sons of the Forest · Night power at camp

The Panda fits one battery and five bulbs. Both battery locations give the same result when the lights first come on. Follow the wire to find the circuit that will still work after sunset.

[![Panda and two solar panels at the camp workbench](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/1c193bf64ea517ec6c8049e3836d4f71fe6009f0/night-power/camp.jpg)](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/1c193bf64ea517ec6c8049e3836d4f71fe6009f0/night-power/win.mp4)

## Task

- [Proposal #160](https://github.com/primorLee/Game2Sim/issues/160) · `sons-of-the-forest-night-power` · Understanding mechanisms
- Trace the lamp branch, seat the battery in its dock, fit five lamps and press the switch. Each lit lamp is worth 20 points. All five must stay on for three seconds by day and five more at night. A daytime score of 100 alone is insufficient.
- Every winning baseline run has **5 scored sub-goals** (one per lamp) and **3 kinds of action** (grasp, place and press). The two plans differ only in their choice of dock.
- [Rules, sources and scoring](RULES.md) · [Robot measurements and review notes](NOTES.md) · [Asset credits](ASSETS.md)

## Environment

One fixed Franka Emika Panda with a parallel gripper reaches the entire station. Dock selection is the decision of interest. The wires are fixed, the battery starts charged and the switch advances a short day/night test. This leaves out collection, fighting, movement between sites and power depletion. Transfers rely on friction and contact. Nothing attaches an object to the fingers or snaps it into a target.

- **Build.** MuJoCo 3.3.7, Python 3.13, Linux x86-64 CPU. All required assets are included. The 500 Hz physics loop samples task detectors at 100 Hz and records states at 20 Hz plus the terminal step. Only camera use requires OpenGL.
- **Reset.** Start above the loose battery with the switch open. Each consecutive pair of seeds shares the same six loose parts (±9 mm per axis) and reverses which dock feeds the lights. Development and layout checks used seeds 0–99, including the 16 reported seeds 0–15. No training took place. Seeds 100–999 remain available for training. A second check uses 1000–1015.
- **Observations.** Two 960 × 540 RGB images (overhead and wrist), nine joint positions and velocities (seven angles and two finger displacements, SI units), seconds, lit lamp count and a terminal flag. No object positions, contact labels or seed are returned.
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

From the repository root on Linux, use a fresh virtual environment.

```bash
TASK=tasks/sons-of-the-forest-night-power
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
| Winning plan | `win` | 16/16 | 0 | 56.68 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 51.68 | 0 | 0 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 56.68 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 51.71 | 0 | 0 |
<!-- /results -->

- Videos: [Win](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/1c193bf64ea517ec6c8049e3836d4f71fe6009f0/night-power/win.mp4) · [Loss](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/1c193bf64ea517ec6c8049e3836d4f71fe6009f0/night-power/lose.mp4) · [16 recordings](https://github.com/KeyuZHU19/Game2Sim/tree/1c193bf64ea517ec6c8049e3836d4f71fe6009f0/night-power/records) · [Checksums](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/1c193bf64ea517ec6c8049e3836d4f71fe6009f0/night-power/SHA256SUMS)
- The wrong dock initially lights every lamp. It loses all five at dusk. Keeping solar generation on changes the same plan to 16/16 successes. A 90 mm near miss fails 16/16 until the terminal requirement is relaxed.
- [Additional checks](results/diagnostics.csv) give 16/16 wins on seeds 1000–1015 and a zero-score idle timeout. The optional `camera_choice` plan selects the circuit from overhead RGB on seeds 16–19 (4/4). It still uses known poses to grasp.
- All three local benchmark checks apply. Results use simulated time with the clock paused during policy computation. Patch notes and the solar panel reference support the night-storage mechanic. Neither plan was played in the original game for this contribution. These are simulator results only.

## Work record

- **Author.** [KeyuZHU19](https://github.com/KeyuZHU19) set the scope, simulator, visual goals and review requirements. Human hours were not logged. No project-team implementation assistance was used.
- **AI assistance.** Codex researched the mechanic, designed and implemented the adaptation, ran the tests, reviewed traces and sampled rendered frames, and drafted the documentation. These are author-side checks. Independent review and human verification of the AI-assisted work remain open.
- **Iteration.** Mesh simplification initially left seams, the daylight sky survived sunset, and a heavier battery gave a low grip margin. The final build welds vertices before reduction, updates the sky with the circuit clock and uses a 100 g module.
