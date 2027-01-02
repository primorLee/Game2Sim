# Terraria · A chest and an anvil

Seven bars. One Chest needs two. An anvil needs five. The catch is which bars can be mixed. The robot must pull open a supply drawer, push three ore charges through the furnace feed and press a spring-loaded cap to commit each Work Bench recipe. Each win has five scored sub-goals and at least three kinds of action. Stretch also drives between stations. Grasp and release are excluded from the action count.

[Watch this robot win](https://raw.githubusercontent.com/ZSHYC/Game2Sim/b204aa4688b53101e7a3ddecb6d06a849623a7c1/movies/stretch-win/film.mp4) · [Watch the failed order](https://raw.githubusercontent.com/ZSHYC/Game2Sim/b204aa4688b53101e7a3ddecb6d06a849623a7c1/movies/stretch-lose/film.mp4) · [All three robots](https://github.com/ZSHYC/Game2Sim/tree/b204aa4688b53101e7a3ddecb6d06a849623a7c1/movies) · [Trial states](https://github.com/ZSHYC/Game2Sim/tree/b204aa4688b53101e7a3ddecb6d06a849623a7c1/recordings/stretch)

![The complete work area with Hello Robot Stretch 3](evidence/scene.jpg)

| Stock | Robot working | Policy RGB |
|---|---|---|
| ![Materials](evidence/stock.jpg) | ![Hand at work](evidence/work.jpg) | ![Wrist observation](evidence/delivery.jpg) |

## Task

- Task ID `terraria-chest-and-anvil`. [Proposal #95](https://github.com/primorLee/Game2Sim/issues/95).
- ZSHYC developed the task, scene, controller integration, measurements and evidence pipeline with assistance described in the work record. No other task authors. [Model and material credits](ASSETS.md).
- The task tests **long-horizon planning**. Choose the Chest materials before committing to the anvil. Of 21 possible pairs of identities, only the two Lead Bars leave a legal set of five.
- Each of three smelts, the Chest and the anvil adds one craft. The separate 100-point benchmark gives 20 per smelt and 20 for each finished item settled on the teal strip. A win uses 17 physical transfers. The negative and shortcut controls stop at four crafts with 80 points.
- [Rules and sources](RULES.md) cover the entire activity, including the added start, end and failure conditions.

## Environment

- MuJoCo 4.2.0 on Linux with Python 3.12, NumPy and Pillow. A CPU is sufficient for dynamics and reference replay. RGB and films also need the visual dependencies, a working MuJoCo Filament graphics backend (tested with Vulkan) and DejaVu fonts.
- This folder runs one **Hello Robot Stretch 3** with a wheeled base and gripper. It reaches across the work area by rolling along its edge.
- The other two folders play the same task with [Franka Emika Panda](../terraria-chest-and-anvil-panda/) and [UFACTORY xArm7](../terraria-chest-and-anvil-xarm7/).
- `Player` exposes the instruction, two named RGB views, joint positions and velocities, current controls, elapsed time, the source count and the visible task counters. The HUD includes wood, iron and lead staged on the bench, stock counts, completed recipes, delivered items and time left. The numeric counters are separate from the unannotated 800 × 450 RGB. There is no object pose array, contact oracle, recipe command or spectator camera in the public observation. The reference plans have privileged simulator state for motion and scheduling.
- Stretch uses the published D405 wrist view and turns the D435i head view upright. Both the policy and the film use MuJoCo's Filament renderer, the same meshes, lights and physical transforms. The large film view is a tracking observer for review. The inset is the robot camera at the same tick. Original graphics report progress and playback rate.
- Send one vector every 10 ms. Stretch takes two wheel velocities in rad/s, lift and extension in metres, three wrist angles in radians, gripper slide in metres and two head angles in radians. [NOTES.md](NOTES.md) lists the index, unit and bounds of every control and the measured loads.
- Generator v2 holds the first charge in the drawer. It permutes four bars and two more charges over six stock locations and jitters those and the two wood stacks by up to 8 mm in x and 6 mm in y. The mobile start varies up to 132 mm each way. The same reset descriptor is used on the fixed mounts, where the base field is unused.
- `0–15` are matched comparison seeds, including the demonstration seed 0. Treat those as known. Development also used seeds 24–33 and earlier regression panels 260–275, 376–391 and 448–463. `784–799` are extra wins on new resets with frozen code. No training ran. For a future learned policy, use a separate range such as `1000–1999` and reserve new unseen seeds for evaluation. The displayed tests are now public.
- Ingredients are rigid stacks. A recipe consumes the solids and spawns a new product at the correct station. There is no thermal or metallurgical simulation. The physical inventory, fixed order, terminal rejection, delivery and 420 s budget are benchmark conventions. Exploration and subsequent use of the furniture are outside the order.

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
d=tasks/terraria-chest-and-anvil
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
python "$runner" "$d" --try shortcut --off distinct_bars --seeds 0
python "$runner" "$d" --try nothing --seeds 0
python "$runner" "$d" --replay
python skills/game2sim/scripts/check_task.py "$d" --strict
(cd "$d" && python -m unittest discover -s tests && python audit.py --all)
```

Alternatively read the [immutable archive](https://github.com/ZSHYC/Game2Sim/tree/b204aa4688b53101e7a3ddecb6d06a849623a7c1) without a full replay. All 35 files for this model are checked against [SHA-256](results/recordings.sha256). They cover the winning run on every reported seed plus the other three comparisons on seed 0. The remaining trials have public event traces and can be regenerated. Use a clean destination so an older recording cannot be mistaken for a new one.

```sh
(cd "$d" && python fetch_recordings.py && python audit.py downloads/trials)
```

[Pipeline and video reproduction](PIPELINE.md) explains the optional graphics installation, camera comparison and frame-by-frame audit. [Evidence index](EVIDENCE.md) maps the ten review questions to files, video times and limits.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 300.85 | 5 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 289.36 | 4 | 80 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 300.85 | 5 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 286.49 | 4 | 80 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 300.13 | 5 | 100 |
<!-- /results -->

- The published win uses this folder, seed 0. [The loss](https://raw.githubusercontent.com/ZSHYC/Game2Sim/b204aa4688b53101e7a3ddecb6d06a849623a7c1/movies/stretch-lose/film.mp4) uses Stretch 3 on the same reset. [All four films with timestamps and contacts](https://github.com/ZSHYC/Game2Sim/tree/b204aa4688b53101e7a3ddecb6d06a849623a7c1/movies).
- [Trial rows](results/trials.csv) name [f15ed5c](https://github.com/ZSHYC/Game2Sim/commit/f15ed5ca7ea42ce031eb7dd56bc73e85e903ae65). All reported wins, losses, ablations and shortcuts were replayed. The local repeat matched the compressed state files byte for byte. The public recordings are a specified subset.
- The idle controller times out at 420 simulated seconds with zero. With `distinct_bars` off, the shortcut succeeds on seed 0. Neither diagnostic is counted in the trial table.
- The linked wiki recipes support the ore yield, wood cost, mixed-metal Chest and the two separate anvil recipes. No original game executable or physical robot was used. Scripted success is evidence of feasibility. It does not measure perception or learning.
- The three applicable plan checks are the contrast with the losing plan, the rule-off intervention and resistance to the shortcut. All three pass on the submitted comparison seeds.

## Work record

- Human hours were not separately logged. ZSHYC is the submitting author. The assistant and model are identified in the required field of [PR #127](https://github.com/primorLee/Game2Sim/pull/127). Assistance included implementation, reference plans, tests, video preparation and a structured self-review. The author personally reviewed the assisted work.
- A fresh bar could tip when released at the back. Lowering the release and slowing the descent corrected the placement. Early wrist images and ore shapes also needed revision. [Measurements and failure analysis](NOTES.md).
- Maintainers supplied the contribution requirements and review feedback. No maintainer endorsement or independent reproduction is claimed.
- A tray of three ore pieces is handled as one rigid stack. The material transition is discrete. The stepped crafting order and 3D camera change the presentation of a sandbox game.
