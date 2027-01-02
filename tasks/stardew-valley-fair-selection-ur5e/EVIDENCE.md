# How to verify this task

The [primary table](results/trials.csv) and the [event logs](results/traces) came from [`df0d3f3`](https://github.com/Bobyue0118/Game2Sim/commit/df0d3f3197196f8b7ef7156c6fc27fdaf20b1351). The task's README contains the official summary. The diagnostics below are separate from that table.

## Matched comparison

Each of the 16 layouts has four rows and one shared reset. Every standard win has one bell press after nine lifts and placements. The same planning code, IK solver, gripper controller and physical detectors are used for the controls. The [recording audit](results/recordings.csv) verified the JSON event stream against the NPZ metadata and reconstructed the grasp state and score at every stored time. It compared each losing run with its rule-off counterpart. All 16 pairs agree exactly in every stored numeric array except score, including controls, poses, contact pairs and timestamps. Only the rules and their outcomes differ. The renderer reads those events, so the displayed outcome can change with the rule.

The [layout scan](results/layouts.csv) checks 260 layouts for stock, centre spacing, radial reach, height and well count. It is a geometric screen. The 60 new layouts received a full physical winning rollout individually. No seed was dropped. A seed changes the arrangement within a constrained family. These results cannot predict performance on arbitrary workstations.

## Additional controls

| Test | Result on seeds 100–115 | Evidence |
|---|---|---|
| Idle policy | 16 timeouts with zero score | [controls.csv](results/controls.csv) |
| Shortcut positive control | Remove only `current_occupancy`. A repeated object can now claim two historical visits. All 16 shortcuts then score 91, versus 83 with real occupancy. | [controls.csv](results/controls.csv) |
| Integrator sensitivity | A 1 ms step preserved all 64 scores, completion flags and timeout flags. The largest change in elapsed time was 20 ms. | [fine.csv](results/fine.csv) |
| One image per reset | 16 of 16 completed with no access to true item poses | [rgb.csv](results/rgb.csv) · [camera recordings](https://github.com/Bobyue0118/Game2Sim/releases/download/fair-v1/camera.zip) |
| Empty-bench transfer | Each mass was held bilaterally during transport. The final horizontal errors were below 1.3 mm. | [probe.txt](results/probe.txt) |

The [visual policy](policies/vision.py) gets a single 1280 × 720 RGB frame at reset and uses a fixed calibrated counter. It reads a 20 × 20 patch per nominal lid, takes the median in each colour channel and uses nearest colour prototypes. It selects the score-maximizing set from those estimates. Placement and bell positions are nominal. The colour prototypes came from development seeds 2, 3, 6, 8 and 11. This is a deterministic baseline. It assumes fixed lighting, familiar packaging and known fixtures. It does not test transfer to a new camera.

Across the 177,805 stored frames of the 124 primary runs the largest sampled joint-speed fraction was 0.62175 relative to the limits in [arm.py](env/arm.py), and the largest object displacement between samples was 26.870 mm. No sampled arm-link or palm contact was recorded. Finger contacts are expected. These are 20 Hz snapshots, so they cannot exclude a transient between frames.

## Reproduction

Use the environment in the [README](README.md). From the repository root these commands reproduce the scan and both groups in an empty results directory. In the submitted folder the official runner keeps existing current results. Add `--replay` to compare directly.

```bash
task=tasks/stardew-valley-fair-selection
scripts=skills/game2sim/scripts
python "$scripts/scan_layouts.py" "$task" --seeds 0-259
python "$scripts/run_trials.py" "$task" --seeds 100-115
python "$scripts/run_trials.py" "$task" --only win --seeds 200-259
python "$scripts/check_task.py" "$task" --strict
```

For the following commands, **change into the task folder**. A local replay regenerates files under `recordings/`. For an audit without a replay, fetch the two ZIPs using [ASSETS.md](ASSETS.md) and use `python audit_runs.py --archives downloads`. The camera archive is optional.

```bash
cd "$task"
python probe.py
python diagnostics.py --jobs 4 --out recordings/diagnostics
python diagnostics.py --suite rgb --out recordings/diagnostics
python audit_runs.py --out recordings/metrics.csv
python film.py recordings/win-100.npz downloads/win.mp4 --quality 2
python film.py recordings/lose-100.npz downloads/lose.mp4 --quality 2
```

[film.py](film.py) requires EGL and FFmpeg with libx264. Use `--seconds 5` for a pilot. The two videos play each trial from reset to termination in the player view. The inset follows the hand. The 20 fps films retain all frames during the first grasp and from about two seconds before each placement, start, finish or judgement. Motion between these intervals runs at up to 4×. The final frame is held for three seconds. The final event includes all four score components. Category counts in the sidebar reflect only settled occupants. All overlays summarize recorded state. They cannot affect physics or scoring.

## Recording format

Each [versioned archive](https://github.com/Bobyue0118/Game2Sim/releases/tag/fair-v1) has a `manifest.json` with the source commit, seeds, conditions, file lengths and SHA-256 digests. A recording is a single compressed NPZ. Inspect the first run without enabling pickle.

```python
import io, json, zipfile
import numpy as np

with zipfile.ZipFile("downloads/evaluation.zip") as z:
    with np.load(io.BytesIO(z.read("win-100.npz")), allow_pickle=False) as f:
        meta = json.loads(str(f["info"]))
        print(meta["events"][-1], f["score"][-1])
        j = 40
        a, b = f["contact_offsets"][j:j+2]
        print(f["t"][j], f["contacts"][a:b])
```

| Array | Interpretation |
|---|---|
| `t, score` | Simulation seconds at 20 Hz plus any final partial interval, source-unit score |
| `qpos, qvel, ctrl` | Integrated generalized coordinates, velocities and actuator commands. SI units, quaternion rotations and a gripper control in 0–255 |
| `xpos, xquat, tcp` | Body positions, wxyz orientations and tool centre in world coordinates |
| `contacts, contact_offsets` | Consecutive geometry-index pairs per frame. Repeated pairs can be different contact points |
| `held, actions` | Debounced bilateral contact by unit and an index into the action list |
| `cameras` | Player, robot and wrist eye xyz, target xyz, up xyz, vertical field of view in degrees |
| `info` | JSON with the reset, body and geometry names, action labels, rule switches, events, finish flags and solver version |

Recording units are metres, seconds and radians. A recording includes privileged state for verification. A policy receives only the observation interface described in the README.
