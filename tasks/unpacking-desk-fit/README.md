# Unpacking · save space for the folder

A Panda opens a moving box and arranges five objects on a study desk. Each item must stay inside one free outline after the hand lets go. The memo pad starts closest to the only space large enough for the folder.

[Proposal #26](https://github.com/primorLee/Game2Sim/issues/26) · [Rules and sources](RULES.md) · [Assets](ASSETS.md) · [Development notes](NOTES.md)

![Model camera at the workcell](results/media/station.png)

## Task

- **Understanding mechanisms.** Reserve a complete assignment before moving, or choose the nearest empty space on each turn. Both plans use the same gripper, order and motion primitives.
- **Five scored placements.** The memo pad, folder, pencil tin, sketchbook and journal must all be valid at once. Opening the carton is required separately.
- **Three action types.** Open a sliding lid by pressing its handle, grasp each item, then release it in the selected space.
- **Starts.** The five outlines and the positions in the box change with the seed. The memo and folder conflict is preserved. Paired evaluation uses 4201–4216. The first layout also illustrates development and is not held out. There is no training set. [Geometry checks](results/layouts.csv) cover 1000–1199 independently.

## Environment

One fixed [Franka Panda](https://github.com/bulletphysics/bullet3/tree/master/examples/pybullet/gym/pybullet_data/franka_panda) works within a single station. It uses the seven arm joints and the two original finger links. The same URDF link frames drive physics and rendering. The arm base cannot tip. A trajectory controller solves downward IK at 60 Hz and uses force-limited position motors at 240 Hz. A gear constraint couples the fingers. Parts can slip, fall and rotate. No constraint attaches the payload to the hand.

The moving carton, guide stops, sliding lid, handle, work surface and five independent item envelopes have collisions. The stationary desk and arm base are anchored. The cover follows one axis with a passive brake. The objects are sized for the Panda's 80 mm opening. Coil bindings, elastic bands, the paper stack, curved tin edges, outline markings and room props are visual detail. Covers and pages cannot bend or tear.

The **interactive interface** accepts tool calls and returns the [main](results/media/station.png) and [wrist](results/media/wrist.png) RGBA arrays, the visible counters in `display` and the end state. Camera output uses the same meshes, materials, lighting and shadows in an observation, a preview and a video. The display gives the opening state, accepted items and count. The wrist camera is attached to the simulated hand. The optional film overlay is outside the observations.

```python
from env.trial import Session

with Session(4201) as game:
    initial = game.observation()
    next_view = game.act("wait")
    print(next_view["main"].shape, next_view["wrist"].shape, next_view["display"])
```

Actions are `move(x, y, z)` in metres from the arm base (+z up, tabletop z = 0, grasp target between the fingers), `fingers(half_gap)` in metres per finger from 0 to 0.04, `wait()` for 0.25 s and `submit()` to stop. The Cartesian workspace is x 0.21–0.67, y ±0.36, z 0.019–0.29 m. Each tool runs to its next decision point or termination. For a new scripted baseline, add `def my_plan(scene)` to [policies/plans.py](policies/plans.py). Yield tuples such as `("move", 0.45, 0.0, 0.20)`, then use `--try my_plan`. Scripts get the privileged reset layout and geometry. A camera-only agent should call `observation` and `act` instead.

## Run it

From the repository root with Linux Python 3.11, the physics trials need only a CPU. The local evidence was generated with Windows Python 3.12, NumPy 2.6.0 and conda-forge PyBullet 3.25 on an i7-1260P. Linux replay uses the pinned PyPI build 3.2.7 in [env/requirements.txt](env/requirements.txt). Compare endings across platforms, since contact times can vary.

```bash
python -m pip install -r tasks/unpacking-desk-fit/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/unpacking-desk-fit --try reserve --seeds 4201
python skills/game2sim/scripts/run_trials.py tasks/unpacking-desk-fit --try first_free --seeds 4201
python skills/game2sim/scripts/run_trials.py tasks/unpacking-desk-fit --try first_free --off fit --seeds 4201
python skills/game2sim/scripts/run_trials.py tasks/unpacking-desk-fit --try hover_last --seeds 4201
python skills/game2sim/scripts/run_trials.py tasks/unpacking-desk-fit --try hover_last --off release --seeds 4201
python skills/game2sim/scripts/run_trials.py tasks/unpacking-desk-fit --try nothing --seeds 4201
python skills/game2sim/scripts/run_trials.py tasks/unpacking-desk-fit --replay --endings
python skills/game2sim/scripts/check_task.py tasks/unpacking-desk-fit --strict
```

For cameras, previews or movies, use an OpenGL 3.3 driver. Headless Linux uses EGL with Mesa software rendering by default (Ubuntu packages `libegl1`, `libgl1-mesa-dri`). Run the Python example above from the task folder after installing the view dependencies.

```bash
cd tasks/unpacking-desk-fit
python -m pip install -r view/requirements.txt
python preview.py
python capture.py reserve 4201 --trace recordings/run.jsonl.gz --video recordings/run.mp4
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `reserve` | 16/16 | 0 | 37.07 | 1 | 100 |
| Losing plan | `first_free` | 0/16 | 0 | 36.24 | 0 | 51.25 |
| Losing plan, tested rule off | `first_free` | 16/16 | 0 | 35.25 | 1 | 100 |
| Shortcut | `hover_last` | 0/16 | 0 | 37.02 | 0 | 80 |
<!-- /results -->

- Videos: [winning plan](results/media/reserve.mp4) and [losing plan](results/media/first-free.mp4) show all actions on seed 4201 at 1× with a live wrist inset. [Opening contact](results/media/slide.jpg) · [Open carton](results/media/items.jpg) · [Transfer](results/media/transfer.png) · [Full desk](results/media/placed.jpg)
- [Trial rows](results/trials.csv) and [event traces](results/traces) include all four conditions. The [versioned recording dataset](results/games) has one full win for each seed, the first loss, the shortcut and its relaxed control. Each gzip JSONL has a setup record, 20 Hz samples plus the terminal state and a full result. Samples contain poses, joint positions and speeds, hand frame, slider positions, contacts, actions, counters and intervening events. Small files live alongside the code. A checkout of this commit pins the data.
- Developer descriptions establish the placement mechanic and assistance mode. The pad outlines are an original validation puzzle. The comparisons test scripted policies in simulation. No learned policy, hardware transfer, original-game score equivalence or human-level difficulty has been tested.

## Work record

@weitao040702-coder proposed and directed this task. Codex assisted with implementation, tests, renders, replay checks and documentation. Human time was not logged. The project team advised on the scene in [#26](https://github.com/primorLee/Game2Sim/issues/26). See [notes](NOTES.md) for attempted designs, limitations and what to verify next.
