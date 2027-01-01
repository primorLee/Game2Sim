# Memory service · the right replacement

A Panda removes a faulty DIMM, returns it to the service cradle and seats a replacement in an open computer. The repair passes when the case power key triggers a successful capacity check. The faster spare fits the same socket but has too little memory.

[Proposal #43](https://github.com/primorLee/Game2Sim/issues/43) · [Rules and sources](RULES.md) · [Assets](ASSETS.md) · [Development notes](NOTES.md)

![Model camera at the workcell](results/media/station.png)

## Task

- **Understanding mechanisms.** Compare choosing sufficient capacity with choosing the highest clock frequency. Both policies use the same release, exchange and power routines.
- **Five scored milestones.** Release the retaining catch, extract the failed DIMM, return it, seat a spare and pass the powered test.
- **Three action types.** Press the socket latch and chassis switch, grasp the modules and place them.
- **Starts.** Orders request 16 or 32 GB. The spare positions, speed labels, slot, catch and service cradle vary. Paired evaluation uses 7101–7116. The first layout also illustrates development and is not held out. There is no training set. [Geometry checks](results/layouts.csv) cover 8000–8199 independently.

## Environment

One fixed [Franka Panda](https://github.com/bulletphysics/bullet3/tree/master/examples/pybullet/gym/pybullet_data/franka_panda) works within a single station. It uses the seven arm joints and the two original finger links. The same URDF link frames drive physics and rendering. The arm base cannot tip. A trajectory controller solves downward IK at 60 Hz and uses force-limited position motors at 240 Hz. A gear constraint couples the fingers. Parts can slip, fall and rotate. No constraint attaches the payload to the hand.

The module sleeves are thickened to 132 × 24 × 70 mm for gripping. Case lips, slot guides, the retainer, switches and large obstructions have collision shapes. Auxiliary slots, cables, fans, board components, tools and the activity light add visual context. A sliding retainer and spring-return keys approximate the mechanism. Boot and capacity are discrete tests. There is no electrical, thermal, memory timing or damage model.

The **interactive interface** accepts tool calls and returns the [main](results/media/station.png) and [wrist](results/media/wrist.png) RGBA arrays, the visible counters in `display` and the end state. Camera output uses the same meshes, materials, lighting and shadows in an observation, a preview and a video. The display exposes the order, latch, extraction, return, seating, test state and progress. The physical spares carry capacity and speed labels. The optional film overlay is outside the observations.

```python
from env.trial import Session

with Session(7101) as game:
    initial = game.observation()
    next_view = game.act("wait")
    print(next_view["main"].shape, next_view["wrist"].shape, next_view["display"])
```

Actions are `move(x, y, z)` in metres from the arm base (+z up, tabletop z = 0, grasp target between the fingers), `fingers(half_gap)` in metres per finger from 0 to 0.04, `wait()` for 0.25 s and `submit()` to stop. The Cartesian workspace is x 0.21–0.67, y ±0.36, z 0.019–0.29 m. Each tool runs to its next decision point or termination. For a new scripted baseline, add `def my_plan(scene)` to [policies/plans.py](policies/plans.py). Yield tuples such as `("move", 0.45, 0.0, 0.20)`, then use `--try my_plan`. Scripts get the privileged reset layout and geometry. A camera-only agent should call `observation` and `act` instead.

## Run it

From the repository root with Linux Python 3.11, the physics trials need only a CPU. The local evidence was generated with Windows Python 3.12, NumPy 2.6.0 and conda-forge PyBullet 3.25 on an i7-1260P. Linux replay uses the pinned PyPI build 3.2.7 in [env/requirements.txt](env/requirements.txt). Compare endings across platforms, since contact times can vary.

```bash
python -m pip install -r tasks/pc-building-simulator-memory/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/pc-building-simulator-memory --try capacity_first --seeds 7101
python skills/game2sim/scripts/run_trials.py tasks/pc-building-simulator-memory --try clock_first --seeds 7101
python skills/game2sim/scripts/run_trials.py tasks/pc-building-simulator-memory --try clock_first --off capacity --seeds 7101
python skills/game2sim/scripts/run_trials.py tasks/pc-building-simulator-memory --try miss_power --seeds 7101
python skills/game2sim/scripts/run_trials.py tasks/pc-building-simulator-memory --try miss_power --off press --seeds 7101
python skills/game2sim/scripts/run_trials.py tasks/pc-building-simulator-memory --try nothing --seeds 7101
python skills/game2sim/scripts/run_trials.py tasks/pc-building-simulator-memory --replay --endings
python skills/game2sim/scripts/check_task.py tasks/pc-building-simulator-memory --strict
```

For cameras, previews or movies, use an OpenGL 3.3 driver. Headless Linux uses EGL with Mesa software rendering by default (Ubuntu packages `libegl1`, `libgl1-mesa-dri`). Run the Python example above from the task folder after installing the view dependencies.

```bash
cd tasks/pc-building-simulator-memory
python -m pip install -r view/requirements.txt
python preview.py
python capture.py capacity_first 7101 --trace recordings/run.jsonl.gz --video recordings/run.mp4
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `capacity_first` | 16/16 | 0 | 17.9 | 1 | 100 |
| Losing plan | `clock_first` | 0/16 | 0 | 17.86 | 0 | 80 |
| Losing plan, tested rule off | `clock_first` | 16/16 | 0 | 17.86 | 1 | 100 |
| Shortcut | `miss_power` | 0/16 | 0 | 19.21 | 0 | 80 |
<!-- /results -->

- Videos: [winning plan](results/media/win.mp4) and [losing plan](results/media/lose.mp4) show all actions on seed 7101 at 1× with a live wrist inset. [Mainboard](results/media/board.jpg) · [Catch](results/media/latch.jpg) · [Insertion](results/media/insert.jpg) · [Power](results/media/power.jpg)
- [Trial rows](results/trials.csv) and [event traces](results/traces) include all four conditions. The [versioned recording dataset](results/games) has one full win for each seed, the first loss, the shortcut and its relaxed control. Each gzip JSONL has a setup record, 20 Hz samples plus the terminal state and a full result. Samples contain poses, joint positions and speeds, hand frame, slider positions, contacts, actions, counters and intervening events. Small files live alongside the code. A checkout of this commit pins the data.
- Repair, upgrade and boot checks are grounded in the developer material linked in RULES. This combined service order and its thresholds are original. The comparisons test scripted policies in simulation. Tests do not cover learned policies, hardware transfer, original-game score equivalence or human-level difficulty.

## Work record

@weitao040702-coder proposed and directed this task. Codex assisted with implementation, tests, renders, replay checks and documentation. Human time was not logged. The project team advised on the scene in [#43](https://github.com/primorLee/Game2Sim/issues/43). See [notes](NOTES.md) for attempted designs, limitations and what to verify next.
