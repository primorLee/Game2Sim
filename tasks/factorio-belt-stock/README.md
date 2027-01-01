# Iron workshop · the last plate

A Panda feeds four ore lumps into a furnace and operates two recipe keys. The target is a pair of transport belt sections resting in their tray. Spending every plate on gears leaves a fully stocked gear bin and no material for the belts.

[Proposal #44](https://github.com/primorLee/Game2Sim/issues/44) · [Rules and sources](RULES.md) · [Assets](ASSETS.md) · [Development notes](NOTES.md)

![Model camera at the workcell](results/media/station.png)

## Task

- **Long-horizon planning.** Both scripts load the same batch. Only the number of gear requests changes. Removing the final plate cost tests why that choice matters.
- **Six milestones on the reference route.** Four smelts, one gear stage and a supported belt pair. A different agent can also finish with three ore, the recipe minimum.
- **Three action types.** Grasp each lump, place it in the feed cradle and press recipe keys.
- **Starts.** The pickup coordinates and order, furnace position and recipe key locations vary. Paired evaluation uses 8101–8116. The first layout also illustrates development and is not held out. There is no training set. [Geometry checks](results/layouts.csv) cover 9000–9199 independently.

## Environment

One fixed [Franka Panda](https://github.com/bulletphysics/bullet3/tree/master/examples/pybullet/gym/pybullet_data/franka_panda) works within a single station. It uses the seven arm joints and the two original finger links. The same URDF link frames drive physics and rendering. The arm base cannot tip. A trajectory controller solves downward IK at 60 Hz and uses force-limited position motors at 240 Hz. A gear constraint couples the fingers. Parts can slip, fall and rotate. No constraint attaches the payload to the hand.

The ore has four faceted shapes with short parallel grip surfaces. Physics uses their convex hulls. A successful smelt exchanges an input for a rigid plate. The machine consumes and issues stock at recipe boundaries. Gear teeth and belt rollers are visual detail over cylinders and boxes. Tray support is measured. Heat, lights, pipework, rear housing and walls are visual. The machine starts powered and has no thermal model.

The **interactive interface** accepts tool calls and returns the [main](results/media/station.png) and [wrist](results/media/wrist.png) RGBA arrays, the visible counters in `display` and the end state. Camera output uses the same meshes, materials, lighting and shadows in an observation, a preview and a video. The panel reports remaining ore, smelts in progress, plates, cutting state, gears, belts and progress. The optional film overlay is outside the observations.

```python
from env.trial import Session

with Session(8101) as game:
    initial = game.observation()
    next_view = game.act("wait")
    print(next_view["main"].shape, next_view["wrist"].shape, next_view["display"])
```

Actions are `move(x, y, z)` in metres from the arm base (+z up, tabletop z = 0, grasp target between the fingers), `fingers(half_gap)` in metres per finger from 0 to 0.04, `wait()` for 0.25 s and `submit()` to stop. The Cartesian workspace is x 0.21–0.67, y ±0.36, z 0.019–0.29 m. Each tool runs to its next decision point or termination. For a new scripted baseline, add `def my_plan(scene)` to [policies/plans.py](policies/plans.py). Yield tuples such as `("move", 0.45, 0.0, 0.20)`, then use `--try my_plan`. Scripts get the privileged reset layout and geometry. A camera-only agent should call `observation` and `act` instead.

## Run it

From the repository root with Linux Python 3.11, the physics trials need only a CPU. The local evidence was generated with Windows Python 3.12, NumPy 2.6.0 and conda-forge PyBullet 3.25 on an i7-1260P. Linux replay uses the pinned PyPI build 3.2.7 in [env/requirements.txt](env/requirements.txt). Compare endings across platforms, since contact times can vary.

```bash
python -m pip install -r tasks/factorio-belt-stock/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/factorio-belt-stock --try reserve --seeds 8101
python skills/game2sim/scripts/run_trials.py tasks/factorio-belt-stock --try all_gears --seeds 8101
python skills/game2sim/scripts/run_trials.py tasks/factorio-belt-stock --try all_gears --off plate_cost --seeds 8101
python skills/game2sim/scripts/run_trials.py tasks/factorio-belt-stock --try miss_assembly --seeds 8101
python skills/game2sim/scripts/run_trials.py tasks/factorio-belt-stock --try miss_assembly --off press --seeds 8101
python skills/game2sim/scripts/run_trials.py tasks/factorio-belt-stock --try nothing --seeds 8101
python skills/game2sim/scripts/run_trials.py tasks/factorio-belt-stock --replay --endings
python skills/game2sim/scripts/check_task.py tasks/factorio-belt-stock --strict
```

For cameras, previews or movies, use an OpenGL 3.3 driver. Headless Linux uses EGL with Mesa software rendering by default (Ubuntu packages `libegl1`, `libgl1-mesa-dri`). Run the Python example above from the task folder after installing the view dependencies.

```bash
cd tasks/factorio-belt-stock
python -m pip install -r view/requirements.txt
python preview.py
python capture.py reserve 8101 --trace recordings/run.jsonl.gz --video recordings/run.mp4
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `reserve` | 16/16 | 0 | 36.97 | 2 | 100 |
| Losing plan | `all_gears` | 0/16 | 0 | 41.11 | 0 | 83.33 |
| Losing plan, tested rule off | `all_gears` | 16/16 | 0 | 40.11 | 2 | 100 |
| Shortcut | `miss_assembly` | 0/16 | 0 | 37.77 | 0 | 83.33 |
<!-- /results -->

- Videos: [winning plan](results/media/win.mp4) and [losing plan](results/media/lose.mp4) show all actions on seed 8101 at 1× with a live wrist inset. [Ore](results/media/ore.jpg) · [Feed](results/media/load.jpg) · [Intermediate stock](results/media/stock.jpg) · [Belt pair](results/media/delivered.jpg)
- [Trial rows](results/trials.csv) and [event traces](results/traces) include all four conditions. The [versioned recording dataset](results/games) has one full win for each seed, the first loss, the shortcut and its relaxed control. Each gzip JSONL has a setup record, 20 Hz samples plus the terminal state and a full result. Samples contain poses, joint positions and speeds, hand frame, slider positions, contacts, actions, counters and intervening events. Small files live alongside the code. A checkout of this commit pins the data.
- The base recipe quantities and times come from the official wiki. The four-piece batch and tray rules belong to this experiment. The comparisons test scripted policies in simulation. Tests do not cover learned policies, hardware transfer, original-game score equivalence or human-level difficulty.

## Work record

@weitao040702-coder proposed and directed this task. Codex assisted with implementation, tests, renders, replay checks and documentation. Human time was not logged. The project team advised on the scene in [#44](https://github.com/primorLee/Game2Sim/issues/44). See [notes](NOTES.md) for attempted designs, limitations and what to verify next.
