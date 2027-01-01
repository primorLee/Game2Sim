# Moving Out 2-inspired task: five parcels under a deadline

One simulated mobile gripper loads five parcels into a single bay. The benchmark tests whether route choice under time pressure changes the outcome when the reference controller and the lifting sequence are fixed.

![A lifted carton at the loading dock](results/media/detail.jpg)

[Pickup row](results/media/pickup.jpg) · [Robot camera](results/media/ego.jpg) · [Wide view](results/media/overview.jpg)

## Task

- Task ID: `moving-out-2-parcels`
- Proposal [#20](https://github.com/primorLee/Game2Sim/issues/20) adapts the [single-robot starter](../../STARTER_IDEAS.md#load-parcels-before-a-deadline).
- Contributor [@weitao040702-coder](https://github.com/weitao040702-coder) selected the five-box CPU task and its evaluation scope. Codex assisted with implementation, testing and documentation.
- Ability: time pressure. Five separate scored deliveries and three action kinds: drive, grasp and place.
- Decision: direct crossing or taking the upper aisle while loaded. Empty returns use the same controller.
- Shortcut: carry the fifth box into the bay without releasing it. An explicit ablation checks that accepting entry alone would allow this shortcut.
- Adaptation: an original layout with one robot and five simple packages. See [rules and sources](RULES.md) and [asset provenance](ASSETS.md).

## Environment

A force-limited Cartesian gripper rides on an ideal omnidirectional chassis. A position constraint drives the chassis; wheel slip, steering and tipping are simplified. Jaw joints and box contact are simulated. There is no box constraint or box teleport. Reference scripts use seeded pickup coordinates. An external policy gets an egocentric image and the scoreboard and acts through relative `drive`, `grasp`, `place` and `wait` tools. No model has been evaluated.

The task uses PyBullet DIRECT. The loading apron and stored pallet have physical boundaries. The wheels, mast details, window, pallet straps and shipping labels are visual. Cameras model a rigid mount and the simulated clock pauses between external calls. On Linux use Python 3.11 and `python -m pip install -r env/requirements.txt` from this folder. On Windows without MSVC use conda-forge, for example `conda create -n game2sim-parcels -c conda-forge python=3.12 pybullet=3.25 numpy` followed by `conda activate game2sim-parcels`. The reported trials were generated on Windows CPU using the conda-forge package. Linux CI replay is pending.

### Camera setup

The simulation and replay only need the physics dependencies. For the detailed camera images in the videos, also run `python -m pip install -r view/requirements.txt` in this folder. The offscreen renderer reads the same body transforms as the contact detectors. On headless Linux use Mesa EGL with llvmpipe (`libegl1`, `libgl1-mesa-dri` and `LIBGL_ALWAYS_SOFTWARE=1`). Windows uses the available OpenGL 3.3 driver. The submitted videos used software rendering on Windows. Without the optional rendering packages the policy sees the simpler Bullet geometry via TinyRenderer.

## Run it

From this task folder:

```bash
python -m unittest discover -s tests -t .
python capture.py short_route 200 --count 1
python capture.py short_route 200
python capture.py detour_route 200 --off deadline
python capture.py carry_without_releasing_last_box 200 --off delivery
```

From the repository root:

```bash
python skills/game2sim/scripts/run_trials.py tasks/moving-out-2-parcels --replay --endings
python skills/game2sim/scripts/check_task.py tasks/moving-out-2-parcels --strict
```

The Python policy interface lives inside the task folder:

```python
from env.interface import Session

with Session(seed=200) as episode:
    ob = episode.observe()           # NumPy RGBA array, score, seconds, outcome
    ob = episode.act("drive", dx=0.15, dy=0.0)
    ob = episode.act("grasp")
    ob = episode.act("place")
```

Render the reference videos from the task folder:

```bash
python -m pip install 'Pillow>=10.1' imageio-ffmpeg
python capture.py short_route 200 --video recordings/win.mp4 --trace recordings/win.jsonl.gz
python capture.py detour_route 200 --video recordings/lose.mp4
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `short_route` | 16/16 | 0 | 52.07 | 5 |  |
| Losing plan | `detour_route` | 0/16 | 16 | 60 | 4 |  |
| Losing plan, tested rule off | `detour_route` | 16/16 | 0 | 68.36 | 5 |  |
| Shortcut | `carry_without_releasing_last_box` | 0/16 | 16 | 60 | 4 |  |
<!-- /results -->

- Videos: [direct route](results/media/win.mp4) and [detour](results/media/lose.mp4), both for seed 200.
- Full successful recordings at 20 Hz for each evaluation seed are in [results/games](results/games). The [per-trial event traces](results/traces) include both success and failure. The compressed recordings include poses, joint states, command targets, jaw contacts and results. A loss and a relaxed-delivery control are included for seed 200.
- Original-game behavior was sourced at the mechanic level only. No original-game outcome comparison or real-robot evaluation was performed.

## Work record

See [NOTES.md](NOTES.md) for the use of AI, trial calibration, failed attempts and open limitations.
