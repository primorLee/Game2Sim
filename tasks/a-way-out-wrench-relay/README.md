# A Way Out · The workshop wrench relay

Two Franka Emika Pandas have to exchange a wrench through a workshop vent. A metal detector guards the other opening. Both a direct handoff and a sequential pickup can leave the wrench on the same tray. The contact history tells them apart.

[![Both grippers holding one tool at the vent](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/27f4dede62488251af94b2705b0b0e5d657ef28f/wrench-relay/transfer.jpg)](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/27f4dede62488251af94b2705b0b0e5d657ef28f/wrench-relay/win.mp4)

## Task

- [Proposal #167](https://github.com/primorLee/Game2Sim/issues/167) · `a-way-out-wrench-relay` · Cooperation
- **One route decision.** The receiving arm pushes a bin aside. The sender lifts the tool and chooses between the cyan vent and the yellow-striped scanner. Both plans use the same controller and handoff sequence.
- **One timing test.** The two grippers must overlap on the unsupported wrench before the sender lets go. The shortcut deliberately leaves the wrench on the sill for a later pickup.
- **Six scored sub-goals** in every winning run — clear the bin, lift, present, share the grip, withdraw with the receiver and release onto the tray. **Four kinds of action** — push, grasp, hand over and place. Delivery is binary. Each progress mark contributes one sixth of the separate 100-point benchmark scale.
- [Rules and adaptations](RULES.md) · [Measurements and replay notes](NOTES.md) · [Asset licenses](ASSETS.md)

## Environment

The Wrench Relay segment needs a partner on each side of a divider. Two fixed [Menagerie Pandas](ASSETS.md) with parallel grippers share one MuJoCo 3.3.7 scene. The catalog's humanoids are for a different segment, the shaft climb. Here both robots are already at their stations. The vent is open behind the bin. The layout excludes locomotion, guards, dialogue and later checkpoints. A light replica replaces the full-size tool. The load changes hands through contact under gravity, without attachments.

- **Build.** Linux x86-64 CPU, Python 3.13, 500 Hz physics, 100 Hz detectors and 20 Hz state recording plus the last step. All runtime assets are included. The scripted plans need no display or GPU.
- **Start.** Reset above a loose wrench and beside a movable bin. The empty tray is on the receiver's side. Eight matched pairs of seeds swap the two openings while holding the tool and tray fixed. The reported 0–15 seeds are part of the development scan of 0–99. Seeds 100–999 remain unused for training. Extra checks use 1000–1015. No model was trained.
- **Observation.** Each side gets an overview and a wrist image, both RGB at 960 × 540, seven arm positions in radians, two finger positions in metres and the nine corresponding velocities. Shared outputs are seconds, progress marks and `done`. The observation excludes the seed, grasp flags, object poses and contact data.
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

The scripted plans use surveyed poses and opening assignments. Add a function `my_plan(robot)` to [policies/plans.py](policies/plans.py) and use `--try my_plan` to test a script without changing the table. The robot argument has privileged information. Pass only observations to a visual policy.

## Run it

From the repository root in a fresh environment, run the seed-0 check first, then the full replay. Replaying writes local state logs under `recordings/` and leaves the comparison table intact.

```bash
TASK=tasks/a-way-out-wrench-relay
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

Use `--only win`, `--only lose`, `--only lose_rule_off` or `--only shortcut` to select a condition. [NOTES.md](NOTES.md) covers the downloadable records and their independent verification.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 20.37 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 10.3 | 0 | 33.33 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 20.37 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 22.56 | 0 | 50 |
<!-- /results -->

- Videos: [Direct handoff](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/27f4dede62488251af94b2705b0b0e5d657ef28f/wrench-relay/win.mp4) · [Detector alarm](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/27f4dede62488251af94b2705b0b0e5d657ef28f/wrench-relay/lose.mp4) · [Sequential pickup](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/27f4dede62488251af94b2705b0b0e5d657ef28f/wrench-relay/shortcut.mp4)
- [All 16 winning recordings](https://github.com/KeyuZHU19/Game2Sim/tree/27f4dede62488251af94b2705b0b0e5d657ef28f/wrench-relay/records) · [SHA-256 checksums](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/27f4dede62488251af94b2705b0b0e5d657ef28f/wrench-relay/SHA256SUMS) · [Event logs](results/traces) · [Additional checks](results/diagnostics.csv)
- All three benchmark checks apply. The detector ablation isolates the route decision. The handoff ablation turns the sequential plan from 0/16 to 16/16 with the same physical placement. Holding either partner at its reset command gives 0/16 for each remaining arm. The winning script also completes 16/16 additional seeds. Idle expires with zero points.
- Times are simulated and exclude policy computation. Two walkthroughs support the exchange through the vent. The exact grip overlap, tray and alarm model are adaptations. No attempt in the original game was recorded for this submission.

## Work record

- **Author.** [KeyuZHU19](https://github.com/KeyuZHU19) requested the cooperative game, a physically credible MuJoCo task, detailed evidence and a pre-submission review. Human hours were not logged. No core-team implementation help was used.
- **AI assistance.** Codex researched and designed the adaptation, implemented the simulator, rendered the trials, checked the logs and prepared the text. The checks here are author-side. Independent review and human verification of the AI-assisted work remain open.
- **Iteration.** The first handoff hit the crossbar. The extended wrench then caught on the sill in two mirrored starts. Adjusting the divider and station spacing restored both routes. The final build also fixes the idle watchdog boundary. See [NOTES.md](NOTES.md) for the failures and measurements.
