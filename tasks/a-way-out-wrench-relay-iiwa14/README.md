# A Way Out · Wrench relay from workshop to cell · KUKA LBR iiwa 14

The goal is to get one loose wrench past the workshop detector and two inspections. The partners pass it through the vent, back through the bars and into the unguarded cell before securing it.

[![KUKA LBR iiwa 14 in the working scene](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/870b2901372f8bc4091604e40f9461de1d586ac3/v3/wrench-relay/iiwa14/at-work.jpg)](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/870b2901372f8bc4091604e40f9461de1d586ac3/v3/wrench-relay/iiwa14/win.mp4)

## Task

[Proposal #167](https://github.com/primorLee/Game2Sim/issues/167) · Cooperation · `a-way-out-wrench-relay-iiwa14`

**12 scored sub-goals** across three stages. The workshop awards five for clearing the bin, lifting, presenting, sharing and extracting. The checkpoint awards four for the two empty-hand checks, return grip and return carry. The cell awards three for a final shared grip, extraction and delivery. The **3 kinds of action** beyond picking and placing are pushing the bin, sliding a gripped grille and transferring a tool under simultaneous load. Repeating the pass counts as one action kind.

B pushes the bin and A opens the grille. Each transfer needs 120 ms of unsupported shared contact followed by a solo carry. Each inspection requires the empty partner to hold position for 250 ms while the other carries the tool. The final port changes across layouts. The last release must settle on the tray for 200 ms. The bottom strip shows marks out of twelve and their percentage. Each milestone scores once. Failures keep partial credit. An alarm at the first opening leaves 2/12, the sill shortcut 3/12 and the occupied cell 9/12. The stage lights above track the three crossings. Only a settled delivery after all clearances wins.

[Kept, changed, left out](RULES.md#kept-changed-left-out) · [Reproduction and measurements](NOTES.md) · [Asset credits](ASSETS.md)

## Environment

Two KUKA LBR iiwa 14 arms work at fixed stations in one scene. Both use a Panda parallel gripper in MuJoCo 3.3.7. The same two-arm task runs separately on each matching pair. The base cannot tip or travel. The arms carry loose objects through friction and contact. No grasp welds or target snaps are used. The wrench can slip or fall. The bin and grille move along guides. The scanner is a detection region. The wrench head uses simple collision proxies.

Two fixed stations and a shared divider represent three locations. Hand symbols stand in for pat-downs, coloured strips for cell occupancy and a tray for hiding the tool. Walking, distracting guards and throwing the wrench behind the toilet are omitted. Background props are visual only.

[Franka Emika Panda](../a-way-out-wrench-relay/) · **KUKA LBR iiwa 14** · [Kinova Gen3](../a-way-out-wrench-relay-gen3/)

- **Build.** Linux x86-64 CPU, Python 3.13, 500 Hz physics, 100 Hz detectors and 20 Hz state recording plus the last step. All runtime assets are included. The scripted plans need no display or GPU.
- **Start.** The grille is shut, with the bin blocking the opening. The wrench starts on the sender’s side. The empty tray is on the receiver's side. Eight matched pairs of seeds swap the two openings while holding the tool and tray fixed. The unguarded cell alternates between consecutive pairs. The reported 0–15 seeds are part of the development scan of 0–99. Seeds 100–999 remain unused for training. Extra checks use 1000–1015. No model was trained.
- **Observation.** Each side gets an overview and a wrist image, both RGB at 960 × 540, seven arm positions in radians, two finger positions in metres and the nine corresponding velocities. Shared outputs are seconds, progress marks and `done`. Both sides also get seconds remaining and a display tuple for alarm, completion, first shared grip, bin clearance, grille opening, completed crossings (0–3), A and B inspection marks and the clear-vent flag (meaningful only after crossing two). The shared instruction describes all three transfers. The observation excludes the seed, grasp flags, object poses and contact data.
- **Action.** At 10 Hz send a 2 × 8 array in sender, receiver order. Each row contains seven absolute joint targets in radians and an aperture in metres. Angle commands respect the model limits and slew at most 2 rad/s. Aperture is clamped to 0–0.08 m. Computation pauses the simulation clock. The watchdog expires at 120 simulated seconds.

For an external policy, run from the task directory with an OpenGL context. On headless Linux with Mesa, set `MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1` before importing MuJoCo. Both robots act in the same step. Replace the example hold action with the policy output and repeat until `done`.

```python
from env.interface import Environment

env = Environment(seed=0)
try:
    obs = env.observe()
    action = [[*obs[side]["joints"][:7], 0.072] for side in ("sender", "receiver")]
    obs = env.step(action)
finally:
    env.close()
```

The scripted plans use surveyed positions and opening assignments. The last descent compensates for measured wrench drift by up to 32 mm per horizontal axis while B holds the tool. Add a function `my_plan(robot)` to [policies/plans.py](policies/plans.py) and use `--try my_plan` to test a script without changing the table. The robot argument has privileged information. Pass only observations to a visual policy.

## Run it

From the repository root on Linux with Python 3.13, use a clean virtual environment. The headless replay runs on a CPU. A seed-zero win took about 6.1 s on a Ryzen 9 8945HX with concurrent jobs running.

```bash
TASK=tasks/a-way-out-wrench-relay-iiwa14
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

For the extra failure shown in the video, run `python "$RUN" "$TASK" --try occupied_cell --seeds 0` from the same shell. Run `(cd "$TASK" && python diagnostics.py)` for the full diagnostic set.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 58.65 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 20.46 | 0 | 16.67 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 58.71 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 29.46 | 0 | 25 |
<!-- /results -->

[Win](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/870b2901372f8bc4091604e40f9461de1d586ac3/v3/wrench-relay/iiwa14/win.mp4) · [Panda loss](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/870b2901372f8bc4091604e40f9461de1d586ac3/v3/wrench-relay/panda/lose.mp4) · [Panda sequential pickup](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/870b2901372f8bc4091604e40f9461de1d586ac3/v3/wrench-relay/panda/shortcut.mp4) · [Occupied cell](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/870b2901372f8bc4091604e40f9461de1d586ac3/v3/wrench-relay/panda/occupied_cell.mp4) · [16 recordings](https://github.com/KeyuZHU19/Game2Sim/tree/870b2901372f8bc4091604e40f9461de1d586ac3/v3/wrench-relay/iiwa14/records) · [All models](https://github.com/KeyuZHU19/Game2Sim/tree/870b2901372f8bc4091604e40f9461de1d586ac3/v3/wrench-relay) · [Checksums](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/870b2901372f8bc4091604e40f9461de1d586ac3/v3/wrench-relay/SHA256SUMS)

The scanner stops the wrong first pass. The sill shortcut fails at the first extraction with 25 points. Relaxing only the initial handover rule lets the pair finish with 91.67. Each single-arm control, a skipped inspection and an occupied cell all fail on all 16 layouts per model.

The [additional checks](results/diagnostics.csv) cover 97 runs, including 16 further wins on seeds 1000–1015 and an idle timeout. All 64 rows matched in a clean local replay. All three benchmark checks passed.

## Work record

- [KeyuZHU19](https://github.com/KeyuZHU19) chose the scope, simulator, visual goals and review priorities. Human hours were not logged. No implementation assistance from the project team was used.
- An OpenAI coding assistant using GPT‑6 researched the sources, adapted the mechanics, implemented the three variants, ran the checks, inspected the evidence and drafted the text. The author confirmed reviewing the prior submission on 2 January 2027 and requested this extension. The new run was checked by automated replay, archive checks and visual inspection with AI assistance. Independent review remains open.
- Early trials lost the wrench on the third pass. Lowering the receiving fingers to account for sag and measuring drift before delivery fixed the winning path. The relaxed sill pickup still failed on four Panda layouts at 87 mm and on one at 83 mm. The final pickup uses 82.5 mm on all models. Correcting drift without a payload had also produced an unreachable iiwa target in negative controls. The correction now requires a B grip.
- The task uses the sources in [RULES.md](RULES.md). The original game was not played for this comparison. No learned policy or physical robot was tested.
