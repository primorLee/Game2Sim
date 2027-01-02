# A Way Out · Wrench relay from workshop to cell · KUKA LBR iiwa 14

Two robots must get the same loose wrench from the workshop to a hiding place in the cell block. One keeps the lookout busy while the other lifts the tool. The pair drives 3 m, exchanges the wrench three times and passes two empty-hand checks. A final release counts only when the cistern hides the tool from the aisle.

[![KUKA LBR iiwa 14 in the task](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/wrench-relay/iiwa14/at-work.jpg)](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/wrench-relay/iiwa14/win.mp4)

## Task

[Proposal #167](https://github.com/primorLee/Game2Sim/issues/167) · Cooperation · `a-way-out-wrench-relay-iiwa14`

12 scored sub-goals. The workshop awards five for moving the bin, lifting, presenting, sharing and extracting the wrench. At the checkpoint two empty-hand checks surround a shared grip and return carry. At the cell a third shared grip, extraction and concealed release finish the relay. Four kinds of action beyond ordinary grasp and release are pushing the bin, sliding the grille, driving the loaded carriages and transferring a tool between two live grips. The empty-hand diversion and inspections are additional gates.

The green end state requires a concealed release. Each of 12 one-time marks is worth 100/12 benchmark points. An alarm stops progress and preserves partial credit. The detector loss keeps 16.67 points and the guarded cell keeps 75. The lower strip shows progress. The right panel follows distance, handovers, checks and security.

[Kept, changed, left out](RULES.md#kept-changed-left-out) · [Measurements](NOTES.md) · [Asset credits](ASSETS.md)

## Environment

Two KUKA LBR iiwa 14 arms ride separate powered rail carriages. Both use a Panda parallel gripper in MuJoCo 3.3.7. The same two-arm task runs separately on each matching pair. Each 28 kg carriage has one translational degree of freedom. The position servo has a 2,200 N force limit. Horizontal rail targets change at up to 0.5 m/s. The arms carry loose objects through friction and contact. No grasp welds or target snaps are used. The wrench can slip or fall. The bin and grille move along guides. The scanner is a detection region. The wrench head uses simple collision proxies.

Linear tracks constrain motion. B starts on the supply side. Hand targets replace conversation and pat-downs. A status light represents the guard search. The five sightlines approximate one observer. The workshop, checkpoint and cell are separate stations with a repeated divider design. Background props are visual only.

[Franka Emika Panda](../a-way-out-wrench-relay/) · **KUKA LBR iiwa 14** · [Kinova Gen3](../a-way-out-wrench-relay-gen3/)

- **Build.** Linux x86-64 CPU, Python 3.13, 500 Hz physics, 100 Hz detectors and 20 Hz state recording plus the last step. All runtime assets are included. The scripted plans need no display or GPU.
- **Start.** The grille is shut, with the bin blocking the opening. The wrench starts on the sender’s side. The empty tray is on the receiver's side. Eight matched pairs of seeds swap the two openings while holding the tool and tray fixed. The unguarded cell alternates between consecutive pairs. The reported 0–15 seeds are part of the development scan of 0–99. Seeds 100–999 remain unused for training. Extra checks use 1000–1015. No model was trained.
- **Observation.** Each side gets an overview and a wrist image, both RGB at 960 × 540, seven arm positions in radians, two finger positions in metres and the nine corresponding velocities. Each side also reports its rail encoder in metres as `rail_m`. Shared outputs are seconds, progress marks and `done`. Both sides also get seconds remaining and a display tuple for alarm, completion, first shared grip, bin clearance, grille opening, completed crossings (0–3), A and B inspection marks and the clear-vent flag (meaningful only after crossing two), followed by a latched diversion flag. The shared instruction describes all three transfers. The observation excludes the seed, grasp flags, object poses and contact data.
- **Action.** At 10 Hz send a 2 × 9 array in sender, receiver order. Each row contains seven absolute joint targets in radians, an aperture in metres and a rail target from 0 to 3 m. Angle commands respect the model limits and slew at most 2 rad/s. Aperture is clamped to 0–0.08 m. Computation pauses the simulation clock. The watchdog expires at 120 simulated seconds.

For an external policy, run from the task directory with an OpenGL context. On headless Linux with Mesa, set `MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1` before importing MuJoCo. Both robots act in the same step. Replace the example hold action with the policy output and repeat until `done`.

```python
from env.interface import Environment

env = Environment(seed=0)
try:
    obs = env.observe()
    action = [[*obs[side]["joints"][:7], 0.072, obs[side]["rail_m"]] for side in ("sender", "receiver")]
    obs = env.step(action)
finally:
    env.close()
```

The scripted plans use surveyed positions and opening assignments. The last descent compensates for measured wrench drift by up to 32 mm per horizontal axis while B holds the tool. Add a function `my_plan(robot)` to [policies/plans.py](policies/plans.py) and use `--try my_plan` to test a script without changing the table. The robot argument has privileged information. Pass only observations to a visual policy.

All scene imagery comes from the live MuJoCo renderer. The replay uses that renderer on the recorded states, including the two insets. Pillow adds the dashboard and FFmpeg encodes the silent video. The overhead inset uses the policy camera at a smaller resolution. The top row shows replay speed and remaining simulator time. Critical actions play at 1× and intervening motion at 4×.

## Run it

From the repository root on Linux, a headless seed-zero win took 5.10 s on a Ryzen 9 8945HX during concurrent testing. No GPU or display is needed for scripted replay.

```bash
TASK=tasks/a-way-out-wrench-relay-iiwa14
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r "$TASK/env/requirements.txt"
RUN=skills/game2sim/scripts/run_trials.py
python "$RUN" "$TASK" --replay --only win --seeds 0
python "$RUN" "$TASK" --replay
python skills/game2sim/scripts/check_task.py "$TASK" --strict
(cd "$TASK" && python -m unittest discover -s tests && python audit.py && python omissions.py)
```

Use `--replay --only lose`, `--replay --only lose_rule_off` or `--replay --only shortcut` to isolate a comparison. For additional plans run `python "$RUN" "$TASK" --try shortcut --seeds 0` or `python "$RUN" "$TASK" --try occupied_cell --seeds 0`. The full replay creates 64 state logs. For the diagnostic suite run `(cd "$TASK" && python diagnostics.py)`. [Download and check the winning records](NOTES.md#done).

## Results

[Seven-item review](../a-way-out-wrench-relay/results/self-check.md) · [Independent attempts and per-mark results](../a-way-out-wrench-relay/results/models/README.md)

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 73.84 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 23.61 | 0 | 16.67 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 73.84 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 32.6 | 0 | 25 |
<!-- /results -->

- Videos: [Full win](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/wrench-relay/iiwa14/win.mp4) · [Inline replay](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/wrench-relay/iiwa14/win.gif) · [Panda matched loss](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/wrench-relay/panda/lose.mp4) · [Panda sill shortcut](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/wrench-relay/panda/shortcut.mp4) · [Panda occupied cell](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/a22ac52f3dfbd1513eb5c6622168527f756bda69/v4/wrench-relay/panda/occupied_cell.mp4)

Disabling only the workshop scanner lets the detector route win. Releasing on the sill fails under the normal handover requirement. The extra runs include the relaxed handover, each arm acting alone, a missed inspection and a deliberate entry into the occupied cell.

The [diagnostic table](results/diagnostics.csv) contains 97 additional runs, including 16 further wins on layouts 1000–1015 and one idle timeout. A clean local run of the repository replay script reproduced every number in all 64 formal trials. These are scripted results.

## Work record

- [KeyuZHU19](https://github.com/KeyuZHU19) chose the scope, simulator, visual goals and review priorities. Human hours were not logged. No implementation assistance from the project team was used.
- An OpenAI coding assistant using GPT‑6 researched the sources, adapted the mechanics, implemented the variants, ran tests, inspected recordings and drafted the documentation. The author confirmed review of the preceding submission and requested this extension. The new evidence was checked by automated replay and AI-assisted visual inspection. Independent review is pending.
- In development the Gen3 pair let the wrench sag on long carries. A higher KUKA posture was out of reach. The grip pads now resist torsion, and the lift stays inside the measured workspace. In an earlier Panda comparison the fork clipped a post on 7 of 16 scanner-off trials. Four short approach segments keep the fork clear without relaxing the detector.
- This contribution uses the sources in [RULES.md](RULES.md). No direct original-game playthrough, learned policy or physical robot test is claimed.
