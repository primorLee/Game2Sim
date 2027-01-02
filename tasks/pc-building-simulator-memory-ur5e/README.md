# Memory service | Repair a PC Building Simulator order and test POST

- Proposal [#43](https://github.com/primorLee/Game2Sim/issues/43) · Universal Robots UR5e · Understanding mechanisms
- Videos: [Win](results/media/win.mp4) and [Panda loss](../pc-building-simulator-memory/results/media/lose.mp4)
- Other arms on this level: [Franka Panda](../pc-building-simulator-memory/README.md), [KUKA LBR iiwa 14](../pc-building-simulator-memory-iiwa14/README.md)

![Player view with wrist inset](results/media/win-hud.jpg)

## Task

Remove the faulty module, pick a replacement that meets the capacity request, then run the power-on check. The two spares trade clock speed against capacity. One meets the order at 2400 MHz. The 3600 MHz option has half the requested capacity. The faster-clock plan fails the capacity test unless it is disabled.

- Scored sub-goals: Socket release, faulty part extraction, return, replacement seating and successful POST.
- Actions beyond picking and placing: Push the service cover aside, pull the captured socket release and press the case power key.
- The displayed order pass is binary. Give 20 benchmark points each for release, extraction, return, seating and successful POST. A power stroke ends the attempt even on a failed test. The order must pass while the returned and installed components are both released and stable.

This is an original, reduced task inspired by [PC Building Simulator](https://store.steampowered.com/app/621060/PC_Building_Simulator/). [Rule sources and changes](RULES.md) · [Assets](ASSETS.md) · [Measurements and ten review questions](NOTES.md).

## Environment

Universal Robots UR5e has six revolute joints and a simulated parallel gripper. A pedestal fixes the arm next to the worktop. The board, case rails, cooling fans, socket, service guard, sleeved DIMMs and diagnostic screen share one repair bench. The teal handle represents the socket interlock. The cover blocks the top of the faulty part. The boot check is logical, not electrical. MuJoCo 3.4.0 integrates contacts every 2.5 ms, serves commands every 10 ms and samples events every 20 ms. Distances are metres, time is seconds, angles are radians. The jaw target is half the gap. [Live camera](results/media/station.png) · [Close-up](results/media/detail.jpg) · [Lift](results/media/lift.jpg) · [Wrist](results/media/wrist.png).

### Model entry

Run in this folder with an OpenGL context (a software Mesa backend also works).

```python
from env.trial import Session

with Session(7101) as level:
    obs = level.observation()
    obs = level.act("move", 0.48, 0.0, 0.15)
    obs = level.act("grip", 0.032)
```

The two RGB arrays are raw MuJoCo camera images. The same scene supplies both video cameras. The HUD adds the trial's numbers and action labels. A player receives joint positions, a separate fixture card (the source order or memory specifications), progress, score, time, status and any relevant clock or stock. It receives no contact flags or true object poses. The upper-left panel states the goal. `move(x,y,z[,speed])` uses the tool centre in base-relative x and y and worktop-relative z. `grip(half_gap)` accepts 0.001–0.040 m. `wait(seconds)` advances physics. `submit` ends an unfinished attempt. The fixed base has no drive command. An unreachable waypoint raises ValueError. Use `advance` instead of `act` to skip images. A function passed to `run` receives only the fixture card and yields tool tuples. The reference scripts in [plans.py](policies/plans.py) use nominal slot pitch, not the seed jitter.

## Run it

From the repository root, CPU only. Python 3.11 on Linux is the workflow target. Local checks used Windows and Python 3.12. Physics trials need no display. For offscreen Linux pictures set `MUJOCO_GL=osmesa` before Python and install the system OSMesa runtime.

```bash
T=tasks/pc-building-simulator-memory-ur5e
S=skills/game2sim/scripts
python -m pip install -r "$T/env/requirements.txt"
python "$S/run_trials.py" "$T" --replay --only win --seeds 7101
python "$S/run_trials.py" "$T" --try capacity_first --seeds 7101
python "$S/run_trials.py" "$T" --try clock_first --seeds 7101
python "$S/run_trials.py" "$T" --try clock_first --off capacity --seeds 7101
python "$S/run_trials.py" "$T" --try miss_power --seeds 7101
python "$S/run_trials.py" "$T" --replay
python "$S/check_task.py" "$T" --strict
python "$T/verify_tapes.py"
```

A single win replay took about 5.1 s on a shared CPU. Use `--replay --endings` across platforms if floating point details differ. Set `GAME2SIM_RECORD=1` for a new run to save gzip JSON lines in the ignored `recordings/` directory. For optional video export install Pillow 13.0.0 and imageio-ffmpeg 0.8.2, then run `python "$T/film.py" win` with a graphics context. This reads a checked-in tape by default. The simulator supplies pixels. The video script arranges the inset and labels, then encodes silent H.264.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `capacity_first` | 16/16 | 0 | 21.56 | 1 | 100 |
| Losing plan | `clock_first` | 0/16 | 0 | 21.56 | 0 | 80 |
| Losing plan, tested rule off | `clock_first` | 16/16 | 0 | 21.56 | 1 | 100 |
| Shortcut | `miss_power` | 0/16 | 0 | 21.82 | 0 | 80 |
<!-- /results -->

[Trial table](results/trials.csv) · [Independent grip audit](results/grasp_audit.csv) · [Event logs](results/traces/) · [200 layouts](results/layouts.csv) · [Full 20 Hz tapes](results/games/) for all 16 wins and the three other conditions on seed 7101. [verify_tapes.py](verify_tapes.py) checks the recorded contacts, lifted heights, frame coverage, end scores and events against the CSV and traces without a simulator. The header lists body, joint and camera names in order. Each sample stores simulation tick (100/s), poses, quaternions, joint positions and velocities, controls, camera extrinsics, contact geom IDs and normal forces, objects touching both fingers, action, events and score. One final sample records the ending. Equal ticks can occur on submission. Videos use the same MuJoCo scene with these joint positions.

## Work record

- Task author: @weitao040702-coder, task selection and scope. Human hours and independent manual verification are unreported.
- Codex (GPT-6) helped build and revise the simulation, run comparisons, inspect footage and prepare the documentation. The project team requested the three-model comparison, simulator-native cameras, action diversity and video evidence. No human sign-off is inferred from an automated test.
- Trial code: `1e5fe4a`. Open items and known limitations are in [NOTES.md](NOTES.md).
