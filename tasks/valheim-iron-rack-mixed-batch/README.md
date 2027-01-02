# Valheim · Five portions at the iron cooking station

The boar is ready. The lox beside it is still raw. Wait for both and the first cut will turn to coal. Pull open the log drawer, push the split log into the firebox and press the bellows. Then bring five edible portions to the platter. Each robot performs these three kinds of action in addition to grasping and placing. Stretch also drives.

[Watch this robot win](https://raw.githubusercontent.com/ZSHYC/Game2Sim/b79c758a067041943b4cab4b73e98843b7da91db/movies/stretch-win/film.mp4) · [Watch one portion burn](https://raw.githubusercontent.com/ZSHYC/Game2Sim/b79c758a067041943b4cab4b73e98843b7da91db/movies/stretch-lose/film.mp4) · [All three robots](https://github.com/ZSHYC/Game2Sim/tree/b79c758a067041943b4cab4b73e98843b7da91db/movies) · [Trial states](https://github.com/ZSHYC/Game2Sim/tree/b79c758a067041943b4cab4b73e98843b7da91db/recordings/stretch)

![The complete work area with Hello Robot Stretch 3](evidence/scene.jpg)

| Stock | Robot working | Policy RGB |
|---|---|---|
| ![Materials](evidence/stock.jpg) | ![Hand at work](evidence/work.jpg) | ![Wrist observation](evidence/delivery.jpg) |

## Task

- Task ID `valheim-iron-rack-mixed-batch`. [Proposal #74](https://github.com/primorLee/Game2Sim/issues/74).
- ZSHYC developed the task, scene, controller integration, measurements and evidence pipeline with assistance described in the work record. No other task authors. [Model and material credits](ASSETS.md).
- The task tests **time pressure**. With the same stock, movements and first two loads, choose the cue for the first retrieval. Respond to boar at 25 s of heat or wait for lox at 60 s. The latter destroys one serving.
- The source measure is current edible yield, from zero to five. Each of the five scored sub-goals is a different cooked portion on the platter. The benchmark adds 20 per portion and removes the credit if it leaves. A win takes 11 transfers. The late plan still delivers five objects but only four meals. Serving them raw earns zero.
- [Rules and sources](RULES.md) cover the entire activity, including the added start, end and failure conditions. The order begins with cold equipment and a loaded drawer.

### A change of one tick

At seed 0, an extra 20.78 seconds before the first retrieval leaves the boar edible after 49.99 seconds of contact. An extra 20.79 seconds turns it into coal. Waiting 25 seconds *after* plating saves the cut with the same total time as waiting 25 seconds *before*. [Timing probe](NOTES.md#timing-and-causality) · [Sixteen pairs with identical recorded motion](results/pairs.json) · [Close views of a deforming cut](NOTES.md#the-same-piece-before-and-after-contact) · [All five slots active together](NOTES.md#lox-and-the-full-rack)

## Environment

- MuJoCo 4.2.0 on Linux with Python 3.12, NumPy and Pillow. A CPU is sufficient for dynamics and reference replay. RGB and films also need the visual dependencies, a working MuJoCo Filament graphics backend (tested with Vulkan) and DejaVu fonts.
- This folder runs one **Hello Robot Stretch 3** with a wheeled base and gripper. It reaches across the work area by rolling along its edge.
- The other two folders play the same task with [Franka Emika Panda](../valheim-iron-rack-mixed-batch-panda/) and [UFACTORY xArm7](../valheim-iron-rack-mixed-batch-xarm7/).
- `Player` exposes the instruction, two named RGB views, joint positions and velocities, current controls, elapsed time, the source count and the visible task counters. The counters cover the drawer, fuel, fire, active bays, per-cut exposure, cooking state, plated and edible portions and time left. The numeric counters are separate from the unannotated 800 × 450 RGB. There is no object pose array, contact oracle, cooking command or spectator camera in the public observation. The reference plans have privileged simulator state for motion and scheduling.
- Stretch uses the published D405 wrist view and turns the D435i head view upright. Both the policy and the film use MuJoCo's Filament renderer, the same meshes, lights and physical transforms. The large film view is a tracking observer for review. The inset is the robot camera at the same tick. Original graphics report progress and playback rate.
- Send one vector every 10 ms. Stretch takes two wheel velocities in rad/s, lift and extension in metres, three wrist angles in radians, gripper slide in metres and two head angles in radians. [NOTES.md](NOTES.md) lists the index, unit and bounds of every control and the measured loads.
- Generator v2 permutes the five cuts over the prep board. Initial offsets reach ±8 mm in x and ±7 mm in y. Stretch starts up to 128 mm to either side of its nominal position. The same layout descriptor is used by both fixed mounts, where the base field is unused.
- `0–15` are matched comparison seeds, including the demonstration seed 0. Treat those as known. Development also used seeds 16–33, 214–229, 346–353, 784–799 and 860–883 in earlier runs, plus 40–55 on Stretch. `944–959` are extra wins on new resets with frozen code. No training ran. For a future learned policy, use a separate range such as `1000–1999` and reserve new unseen seeds for evaluation. The displayed tests are now public.
- Meat is a deformable volume. Cooking changes the visible surface and edibility at fixed exposure thresholds. Its mass and elasticity stay constant. The drawer, ignition sequence, physical platter, fixed batch and 360 s stall guard are benchmark choices. Gathering, weather and eating are outside the batch.

### Connect another policy

Add a function with a new name to [policies/plans.py](policies/plans.py) and pass its name to `--try`. It receives [Player](env/pipeline/agent.py). The task calls this function once. Drive the simulation until it ends, or return early to stop without success. One call of `step` integrates five physics substeps. `ramp` interpolates commands. `hold` keeps the current arm targets while braking wheels. Time stops during inference and image readback.

```python
def inspect_start(player):
    obs = player.sensors(rgb=True, view="wrist")
    print(player.instruction, player.actuators, obs["rgb"].shape, obs["hud"])
    player.step(obs["controls"])
    player.hold(0.25)
```

## Run it

From the repository root in a Python 3.12 virtual environment, install the physics dependencies and play one recorded case.

```sh
d=tasks/valheim-iron-rack-mixed-batch
python -m pip install -r "$d/env/requirements.txt"
(cd "$d" && python fetch_assets.py --robot-only)
runner=skills/game2sim/scripts/run_trials.py
python "$runner" "$d" --replay --only win --seeds 0
```

Run individual comparisons on seed 0 or replay the entire table. The extra counterfactual deliberately disables the rule that blocks the shortcut.

```sh
python "$runner" "$d" --replay --only lose --seeds 0
python "$runner" "$d" --replay --only lose_rule_off --seeds 0
python "$runner" "$d" --replay --only shortcut --seeds 0
python "$runner" "$d" --try shortcut --off food_only --seeds 0
python "$runner" "$d" --try nothing --seeds 0
python "$runner" "$d" --replay
python skills/game2sim/scripts/check_task.py "$d" --strict
(cd "$d" && python -m unittest discover -s tests && python audit.py --all)
```

Alternatively read the [immutable archive](https://github.com/ZSHYC/Game2Sim/tree/b79c758a067041943b4cab4b73e98843b7da91db) without a full replay. All 35 files for this model are checked against [SHA-256](results/recordings.sha256). They cover the winning run on every reported seed plus the other three comparisons on seed 0. The remaining trials have public event traces and can be regenerated. Use a clean destination so an older recording cannot be mistaken for a new one.

```sh
(cd "$d" && python fetch_recordings.py && python audit.py downloads/trials)
```

[Pipeline and video reproduction](PIPELINE.md) explains the optional graphics installation, camera comparison and frame-by-frame audit. [Evidence index](EVIDENCE.md) maps the ten review questions to files, video times and limits.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 247.55 | 5 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 259.78 | 4 | 80 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 259.78 | 5 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 104.7 | 0 | 0 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 245.92 | 5 | 100 |
<!-- /results -->

- The published win uses this folder, seed 0. [The loss](https://raw.githubusercontent.com/ZSHYC/Game2Sim/b79c758a067041943b4cab4b73e98843b7da91db/movies/stretch-lose/film.mp4) uses Stretch 3 on the same reset. [All four films with timestamps and contacts](https://github.com/ZSHYC/Game2Sim/tree/b79c758a067041943b4cab4b73e98843b7da91db/movies).
- [Trial rows](results/trials.csv) name [a206b64](https://github.com/ZSHYC/Game2Sim/commit/a206b642a4a66f35f30d8849788a334a74a52aa6). All reported wins, losses, ablations and shortcuts were replayed. See [repeat measurements](NOTES.md#repeatability) for separate checks of game events and raw simulation records. The public recordings are a specified subset.
- The idle controller times out at 360 simulated seconds with zero. With `food_only` off, the shortcut succeeds on seed 0. Neither diagnostic is counted in the trial table.
- Public recipe data support the five slots, fire requirement and both cooking windows. No original game executable or physical robot was used. Scripted success is evidence of feasibility. It does not measure perception or learning.
- The three applicable plan checks are the contrast with the losing plan, the rule-off intervention and resistance to the shortcut. All three pass on the submitted comparison seeds.

## Work record

- Human hours were not separately logged. ZSHYC is the submitting author. The assistant and model are identified in the required field of [PR #122](https://github.com/primorLee/Game2Sim/pull/122). Assistance included implementation, reference plans, tests, video preparation and a structured self-review. Automated checks and picture-only assessment are reported separately. Personal verification by the submitting author is pending.
- Early log impacts made the feed detector miss a push. A wide finger opening could disturb a neighboring cut. The final tests include a load fixture, deformation and clearance measurements and matched timing interventions. [Measurements and failure analysis](NOTES.md).
- Maintainers supplied the contribution requirements and review feedback. No maintainer endorsement or independent reproduction is claimed.
- The soft-body model is deliberately coarse. It has no measured tissue parameters, thermal diffusion, evaporation or shrinkage. A decorative flame supplies a visible cue. The exposure clocks use measured contact with a lit grate.
