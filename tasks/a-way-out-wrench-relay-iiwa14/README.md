# A Way Out · Workshop wrench relay · KUKA LBR iiwa 14

Move the bin and open the workshop vent. Pass the wrench through the safe opening and deliver it to the other side. A wrench on the tray alone cannot show whether the partners shared the load.

[![KUKA LBR iiwa 14 in the working scene](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/wrench-relay/iiwa14/at-work.jpg)](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/wrench-relay/iiwa14/win.mp4)

## Task

[Proposal #167](https://github.com/primorLee/Game2Sim/issues/167) · Cooperation · `a-way-out-wrench-relay-iiwa14`

**6 scored sub-goals** in the winning plan, comprising bin clearance, sender lift, presentation, shared grip, receiver carry and delivery. The **3 kinds of action** beyond picking and placing are pushing the bin, opening the grille by its handle and handing over an unsupported wrench.

Clear the bin and open the cover. The plans choose different openings for the same transfer. Both arms must support the wrench together for 120 ms without resting it on the sill. Each mark contributes one sixth of the benchmark scale.

[Kept, changed, left out](RULES.md#kept-changed-left-out) · [Reproduction and measurements](NOTES.md) · [Asset credits](ASSETS.md)

## Environment

Two KUKA LBR iiwa 14 arms work at fixed stations in one scene. Both use a Panda parallel gripper in MuJoCo 3.3.7. The same two-arm task runs separately on each matching pair. The base cannot tip or travel. The arms carry loose objects through friction and contact. No grasp welds or target snaps are used. The wrench can slip or fall. The bin and grille move along guides. The scanner is a detection region. The wrench head uses simple collision proxies.

The two stations replace locomotion and guards. An amber aperture stands in for the metal detector. A side-sliding grille replaces kicking the vent open. The padded wrench and precise overlap threshold are benchmark choices. Background props are visual only.

[Franka Emika Panda](../a-way-out-wrench-relay/) · **KUKA LBR iiwa 14** · [Kinova Gen3](../a-way-out-wrench-relay-gen3/)

- **Build.** Linux x86-64 CPU, Python 3.13, 500 Hz physics, 100 Hz detectors and 20 Hz state recording plus the last step. All runtime assets are included. The scripted plans need no display or GPU.
- **Start.** The grille is shut, with the bin blocking the opening. The wrench starts on the sender’s side. The empty tray is on the receiver's side. Eight matched pairs of seeds swap the two openings while holding the tool and tray fixed. The reported 0–15 seeds are part of the development scan of 0–99. Seeds 100–999 remain unused for training. Extra checks use 1000–1015. No model was trained.
- **Observation.** Each side gets an overview and a wrist image, both RGB at 960 × 540, seven arm positions in radians, two finger positions in metres and the nine corresponding velocities. Shared outputs are seconds, progress marks and `done`. Both sides also get seconds remaining and a display tuple for the scanner alarm, delivery, shared grip indicator, bin clearance and grille opening. The instruction is to pass the wrench without an alarm. The observation excludes the seed, grasp flags, object poses and contact data.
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

From the repository root on Linux with Python 3.13, use a clean virtual environment. The headless replay runs on a CPU. A seed-zero win took about 2.6 s on a Ryzen 9 8945HX during concurrent rendering.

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

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 30.54 | 1 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 20.46 | 0 | 33.33 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 30.54 | 1 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 32.71 | 0 | 50 |
<!-- /results -->

[Win](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/wrench-relay/iiwa14/win.mp4) · [Panda loss](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/wrench-relay/panda/lose.mp4) · [Panda sequential pickup](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/wrench-relay/panda/shortcut.mp4) · [16 recordings](https://github.com/KeyuZHU19/Game2Sim/tree/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/wrench-relay/iiwa14/records) · [All models](https://github.com/KeyuZHU19/Game2Sim/tree/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/wrench-relay) · [Checksums](https://raw.githubusercontent.com/KeyuZHU19/Game2Sim/8ef3fb77f58dc753aeebf7e760aad9352df07bbb/v2/wrench-relay/SHA256SUMS)

With the scanner active the yellow route fails. Removing just the alarm lets the same trajectory complete. A sequential pickup reaches the tray but fails the shared-grip rule. Disabling that rule alone lets the shortcut complete. Each single-arm control fails 16/16.

The [additional checks](results/diagnostics.csv) include 16 further wins on seeds 1000–1015 and an idle timeout. All 64 rows matched in a clean local replay. All three benchmark checks passed.

## Work record

- [KeyuZHU19](https://github.com/KeyuZHU19) chose the scope, simulator, visual goals and review priorities. Human hours were not logged. No implementation assistance from the project team was used.
- An OpenAI coding assistant using GPT‑6 researched the sources, adapted the mechanics, implemented the three variants, ran the checks, inspected the evidence and drafted the text. Human verification and independent review remain open.
- An early vertical grille blocked the sender’s palm and could slip into the handoff path. A horizontal shutter parks outside the aperture. A short settling interval caused the iiwa to release the handle before the two-jaw dwell. The controller now waits before letting go. Earlier pilots also exposed sill and lintel collisions. The resting shortcut still fails even after reaching the correct tray.
- The task uses the sources in [RULES.md](RULES.md). The original game was not played for this comparison. No learned policy or physical robot was tested.
