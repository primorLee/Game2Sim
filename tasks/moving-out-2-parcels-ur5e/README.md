# Dispatch 04 | Load five Moving Out 2 parcels before the deadline

- Proposal [#20](https://github.com/primorLee/Game2Sim/issues/20) · Universal Robots UR5e · Time pressure
- Videos: [Win](results/media/win.mp4) and [Panda loss](../moving-out-2-parcels/results/media/lose.mp4)
- Other arms on this level: [Franka Panda](../moving-out-2-parcels/README.md), [KUKA LBR iiwa 14](../moving-out-2-parcels-iiwa14/README.md)

![Player view with wrist inset](results/media/win-hud.jpg)

## Task

Transfer all five cartons from the loading rack to the truck bed in 78 seconds. Use a direct shuttle or travel via both ends of the aisle on every loaded trip. Both plans actually deliver. Only the second spends its margin before the fifth delivery.

- Scored sub-goals: 5 live deliveries.
- Actions beyond picking and placing: Drive the wheeled carrier, depress the dispatch release, push the rack shutter and pull the receiver handle.
- The counter is the number of cartons currently delivered, from 0 to 5. The benchmark gives 20 per carton. A held or displaced carton earns nothing. At 78 s, take any legal completion first, otherwise keep the partial score. Disabling the deadline retains the 160 s safety cap.

This is an original, reduced task inspired by [Moving Out 2](https://www.team17.com/games/moving-out-2). [Rule sources and changes](RULES.md) · [Assets](ASSETS.md) · [Measurements and ten review questions](NOTES.md).

## Environment

Universal Robots UR5e has six revolute joints and a simulated parallel gripper. A force-limited wheeled carrier travels on a one-dimensional guide. The arm is real, the guide and dolly are abstractions. The source is a covered shelf. The second work surface is a miniature cargo deck with side rails, a cab and five marked parking spaces. The base has one powered slide along the aisle. The painted wheels have no independent spin, steering or tire dynamics. MuJoCo 3.4.0 integrates contacts every 2.5 ms, serves commands every 10 ms and samples events every 20 ms. Distances are metres, time is seconds, angles are radians. The jaw target is half the gap. [Live camera](results/media/station.png) · [Close-up](results/media/detail.jpg) · [Lift](results/media/lift.jpg) · [Wrist](results/media/wrist.png).

### Model entry

Run in this folder with an OpenGL context (a software Mesa backend also works).

```python
from env.trial import Session

with Session(200) as level:
    obs = level.observation()
    obs = level.act("move", 0.48, 0.0, 0.15)
    obs = level.act("grip", 0.032)
```

The two RGB arrays are raw MuJoCo camera images. The same scene supplies both video cameras. The HUD adds the trial's numbers and action labels. A player receives joint positions, a separate fixture card (the source order or memory specifications), progress, score, time, status and any relevant clock or stock. It receives no contact flags or true object poses. The upper-left panel states the goal. `move(x,y,z[,speed])` uses the tool centre in base-relative x and y and worktop-relative z. `grip(half_gap)` accepts 0.001–0.040 m. `wait(seconds)` advances physics. `submit` ends an unfinished attempt. Use drive(y) for an absolute aisle coordinate from -0.20 to 0.78 m. An unreachable waypoint raises ValueError. Use `advance` instead of `act` to skip images. A function passed to `run` receives only the fixture card and yields tool tuples. The reference scripts in [plans.py](policies/plans.py) use nominal slot pitch, not the seed jitter.

## Run it

From the repository root, CPU only. Python 3.11 on Linux is the workflow target. Local checks used Windows and Python 3.12. Physics trials need no display. For offscreen Linux pictures set `MUJOCO_GL=osmesa` before Python and install the system OSMesa runtime.

```bash
T=tasks/moving-out-2-parcels-ur5e
S=skills/game2sim/scripts
python -m pip install -r "$T/env/requirements.txt"
python "$S/run_trials.py" "$T" --replay --only win --seeds 200
python "$S/run_trials.py" "$T" --try short_route --seeds 200
python "$S/run_trials.py" "$T" --try detour_route --seeds 200
python "$S/run_trials.py" "$T" --try detour_route --off deadline --seeds 200
python "$S/run_trials.py" "$T" --try carry_without_releasing_last_box --seeds 200
python "$S/run_trials.py" "$T" --replay
python "$S/check_task.py" "$T" --strict
python "$T/verify_tapes.py"
```

A single win replay took about 8.1 s on a shared CPU. Use `--replay --endings` across platforms if floating point details differ. Set `GAME2SIM_RECORD=1` for a new run to save gzip JSON lines in the ignored `recordings/` directory. For optional video export install Pillow 13.0.0 and imageio-ffmpeg 0.8.2, then run `python "$T/film.py" win` with a graphics context. This reads a checked-in tape by default. The simulator supplies pixels. The video script arranges the inset and labels, then encodes silent H.264.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `short_route` | 16/16 | 0 | 66 | 5 | 100 |
| Losing plan | `detour_route` | 0/16 | 16 | 78 | 4 | 80 |
| Losing plan, tested rule off | `detour_route` | 16/16 | 0 | 88.86 | 5 | 100 |
| Shortcut | `carry_without_releasing_last_box` | 0/16 | 0 | 65.51 | 4 | 80 |
<!-- /results -->

[Trial table](results/trials.csv) · [Independent grip audit](results/grasp_audit.csv) · [Event logs](results/traces/) · [200 layouts](results/layouts.csv) · [Full 20 Hz tapes](results/games/) for all 16 wins and the three other conditions on seed 200. [verify_tapes.py](verify_tapes.py) checks the recorded contacts, lifted heights, frame coverage, end scores and events against the CSV and traces without a simulator. The header lists body, joint and camera names in order. Each sample stores simulation tick (100/s), poses, quaternions, joint positions and velocities, controls, camera extrinsics, contact geom IDs and normal forces, objects touching both fingers, action, events and score. One final sample records the ending. Equal ticks can occur on submission. Videos use the same MuJoCo scene with these joint positions.

## Work record

- Task author: @weitao040702-coder, task selection and scope. Human hours and independent manual verification are unreported.
- Codex (GPT-6) helped build and revise the simulation, run comparisons, inspect footage and prepare the documentation. The project team requested the three-model comparison, simulator-native cameras, action diversity and video evidence. No human sign-off is inferred from an automated test.
- Trial code: `62a41a8`. Open items and known limitations are in [NOTES.md](NOTES.md).
