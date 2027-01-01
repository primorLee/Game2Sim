# Unpacking a study desk with five different footprints

A Cartesian robot pushes open a moving carton and moves five stationery items to a desk. The small memo fits in several spaces. If the gripper puts it in the closest one, the large folio loses its only legal home.

![Opening the moving carton](results/media/open.jpg)

[Inside the carton](results/media/items.jpg) · [Wrist view](results/media/wrist.jpg) · [Whole desk](results/media/room.jpg)

## Task

- Proposal [#26](https://github.com/primorLee/Game2Sim/issues/26), task `unpacking-desk-fit`, catalog entry [Unpacking](../../CATALOG.md).
- Contributor [@weitao040702-coder](https://github.com/weitao040702-coder) coordinated the CPU task and evaluation requirements. Codex assisted with task selection, implementation, experiments and documentation.
- Ability: understanding mechanisms. A full placement plan must respect the two dimensions of every outline. The nearest-space policy has the same five objects, pickup order and manipulation routine.
- Five scored sub-goals: five different unpacked objects must remain in valid positions. Three action kinds are required in every win. The robot opens the carton, grasps the items and places them. Lowering and lifting are part of a grasp.
- The room has no countdown. A player can move a misplaced item again. The reference policies submit after a single pass and a separate simulator cap stops a stalled policy.
- [Rules and sources](RULES.md) describe the adaptation and the official game's placement-assistance option. All scenes, objects and plans are original. See [assets](ASSETS.md).

## Environment

PyBullet DIRECT runs on the CPU. A Cartesian gantry moves its two opposing fingers over a lidded moving carton and a work surface. PyBullet motors drive five prismatic joints. A gear synchronizes the jaws. Gravity, contact and friction move each item. The bridge and vertical slide follow the robot. The support rails and room furnishings are visual. The sliding lid, handle, stops and item contacts are physical. Items have rigid cuboid collision geometry and different footprints. The pads are painted areas, so a larger item can physically rest on the desk while overhanging a boundary.

A seed shuffles pad locations, varies the other four pickup columns and adds small offsets to all five objects. The memo starts opposite the only folio-sized outline. This is a deliberately difficult family for one-pass nearest assignment. It does not measure every greedy method or a policy that repairs its placements.

### Camera setup

The simulation and replay only need the physics dependencies. For the detailed camera images in the videos, also run `python -m pip install -r view/requirements.txt` in this folder. The offscreen renderer reads the same body transforms as the contact detectors. On headless Linux use Mesa EGL with llvmpipe (`libegl1`, `libgl1-mesa-dri` and `LIBGL_ALWAYS_SOFTWARE=1`). Windows uses the available OpenGL 3.3 driver. The submitted videos used software rendering on Windows. Without the optional rendering packages the policy sees the simpler Bullet geometry via TinyRenderer.

## Run it

On Linux use Python 3.11 and run `python -m pip install -r env/requirements.txt` in this folder. The Windows CPU measurements used Python 3.12 with the conda-forge build of PyBullet 3.25 (Python package metadata 3.2.5). On Windows, one option is `conda create -n desk-fit -c conda-forge python=3.12 pybullet=3.25 numpy` followed by `conda activate desk-fit`.

From this folder:

```bash
python -m unittest discover -s tests -t .
python capture.py reserve 4201
python capture.py first_free 4201
python capture.py first_free 4201 --off fit
python capture.py hover_last 4201 --off release
```

From the repository root:

```bash
python skills/game2sim/scripts/run_trials.py tasks/unpacking-desk-fit --replay --only win --seeds 4201
python skills/game2sim/scripts/run_trials.py tasks/unpacking-desk-fit --replay --endings
python skills/game2sim/scripts/check_task.py tasks/unpacking-desk-fit --strict
```

For a camera-based policy, import `Session` from the task folder. Each observation contains desk and gripper RGBA images, the count of valid placements and the outcome. The reference scripts use privileged layout information. A separate policy can interact entirely through these calls:

```python
from env.trial import Session

with Session(4201) as task:
    obs = task.observation()
    obs = task.act("open")
    obs = task.act("travel", 0.0, -0.27)
    obs = task.act("lower")
    obs = task.act("pinch")
    obs = task.act("lift")
```

Travel takes absolute x and y in metres, with positive x rightward and positive y toward the desk. Allowed ranges are [−0.94, 0.94] and [−0.65, 0.46]. The `open` tool executes lift, travel, engage, push and lift through the same robot motors. The other tools are `engage`, `release`, `wait` and `submit`. The clock pauses between calls. Stop when `outcome` changes from `playing`.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `reserve` | 16/16 | 0 | 32.83 | 1 | 100 |
| Losing plan | `first_free` | 0/16 | 0 | 32.93 | 0 | 42.5 |
| Losing plan, tested rule off | `first_free` | 16/16 | 0 | 31.94 | 1 | 100 |
| Shortcut | `hover_last` | 0/16 | 0 | 32.18 | 0 | 80 |
<!-- /results -->

- Videos: [reserve space](results/media/reserve.mp4) and [nearest free space](results/media/first-free.mp4) show seed 4201 with an overhead view, a gripper camera and score. A tool that holds the last item over its space receives no credit for that item.
- [20 Hz recordings](results/games) contain joint positions and velocities, control targets, object poses, finger forces, cover stroke, cover contact forces, support, live credit and an event log. There is a win for every seed, plus a loss and both shortcut variants for 4201. All [event traces](results/traces) and [trial rows](results/trials.csv) include failures.
- [200 geometry checks](results/layouts.csv) use seeds 1000–1199. The paired physics evaluation uses 4201–4216. No training, human game comparison or physical hardware evaluation was performed.

## Work record

See [development notes](NOTES.md) for the control issue found in the prototype and the limitations of this task. To regenerate a recording or video, install the packages in `view/requirements.txt` and run:

```bash
python capture.py reserve 4201 --trace recordings/run.jsonl.gz --video recordings/run.mp4
```
