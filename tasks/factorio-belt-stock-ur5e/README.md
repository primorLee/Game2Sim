# Iron workshop | Reserve a plate for the first Factorio belt pair

- Proposal [#44](https://github.com/primorLee/Game2Sim/issues/44) · Universal Robots UR5e · Long-horizon planning
- Videos: [Win](results/media/win.mp4) and [Panda loss](../factorio-belt-stock/results/media/lose.mp4)
- Other arms on this level: [Franka Panda](../factorio-belt-stock/README.md), [KUKA LBR iiwa 14](../factorio-belt-stock-iiwa14/README.md)

![Player view with wrist inset](results/media/win-hud.jpg)

## Task

Spend a batch of four ore on an iron gear and two transport belts. Leave at least one plate for final assembly. Each ore feeds one smelt. Reserve mills one gear. All-gears mills two and leaves no plate for the assembly recipe. Turning off only the final plate cost restores production.

- Scored sub-goals: 4 ore feeds, one gear stage and one delivered belt pair.
- Actions beyond picking and placing: Push back the feed guard, grasp and pull the feeder engagement lever, then press the mill and assembly keys.
- The displayed source score is the issued belt count (0 or 2). Benchmark progress is 100 times (smelts finished + first gear stage + supported output pair) / 6. After an authorized assembly the tray advances and both pieces must reach the outlet supported and nearly still. They are preloaded surrogates for machine output. No two belts means no win.

This is an original, reduced task inspired by [Factorio](https://wiki.factorio.com/Transport_belt). [Rule sources and changes](RULES.md) · [Assets](ASSETS.md) · [Measurements and ten review questions](NOTES.md).

## Environment

Universal Robots UR5e has six revolute joints and a simulated parallel gripper. A pedestal fixes the arm next to the worktop. The two furnaces, input pads, toothed conveyor borders, pipes and ejection tray represent a compact production line. Ore collision envelopes are boxes with visual mineral facets. Machine internals are a stock ledger, not a thermal simulation. MuJoCo 3.4.0 integrates contacts every 2.5 ms, serves commands every 10 ms and samples events every 20 ms. Distances are metres, time is seconds, angles are radians. The jaw target is half the gap. [Live camera](results/media/station.png) · [Close-up](results/media/detail.jpg) · [Lift](results/media/lift.jpg) · [Wrist](results/media/wrist.png).

### Model entry

Run in this folder with an OpenGL context (a software Mesa backend also works).

```python
from env.trial import Session

with Session(8101) as level:
    obs = level.observation()
    obs = level.act("move", 0.48, 0.0, 0.15)
    obs = level.act("grip", 0.032)
```

The two RGB arrays are raw MuJoCo camera images. The same scene supplies both video cameras. The HUD adds the trial's numbers and action labels. A player receives joint positions, a separate fixture card (the source order or memory specifications), progress, score, time, status and any relevant clock or stock. It receives no contact flags or true object poses. The upper-left panel states the goal. `move(x,y,z[,speed])` uses the tool centre in base-relative x and y and worktop-relative z. `grip(half_gap)` accepts 0.001–0.040 m. `wait(seconds)` advances physics. `submit` ends an unfinished attempt. The fixed base has no drive command. An unreachable waypoint raises ValueError. Use `advance` instead of `act` to skip images. A function passed to `run` receives only the fixture card and yields tool tuples. The reference scripts in [plans.py](policies/plans.py) use nominal slot pitch, not the seed jitter.

## Run it

From the repository root, CPU only. Python 3.11 on Linux is the workflow target. Local checks used Windows and Python 3.12. Physics trials need no display. For offscreen Linux pictures set `MUJOCO_GL=osmesa` before Python and install the system OSMesa runtime.

```bash
T=tasks/factorio-belt-stock-ur5e
S=skills/game2sim/scripts
python -m pip install -r "$T/env/requirements.txt"
python "$S/run_trials.py" "$T" --replay --only win --seeds 8101
python "$S/run_trials.py" "$T" --try reserve --seeds 8101
python "$S/run_trials.py" "$T" --try all_gears --seeds 8101
python "$S/run_trials.py" "$T" --try all_gears --off plate_cost --seeds 8101
python "$S/run_trials.py" "$T" --try miss_assembly --seeds 8101
python "$S/run_trials.py" "$T" --replay
python "$S/check_task.py" "$T" --strict
python "$T/verify_tapes.py"
```

A single win replay took about 6.4 s on a shared CPU. Use `--replay --endings` across platforms if floating point details differ. Set `GAME2SIM_RECORD=1` for a new run to save gzip JSON lines in the ignored `recordings/` directory. For optional video export install Pillow 13.0.0 and imageio-ffmpeg 0.8.2, then run `python "$T/film.py" win` with a graphics context. This reads a checked-in tape by default. The simulator supplies pixels. The video script arranges the inset and labels, then encodes silent H.264.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `reserve` | 16/16 | 0 | 43.37 | 2 | 100 |
| Losing plan | `all_gears` | 0/16 | 0 | 47.02 | 0 | 83.33 |
| Losing plan, tested rule off | `all_gears` | 16/16 | 0 | 45.56 | 2 | 100 |
| Shortcut | `miss_assembly` | 0/16 | 0 | 44.33 | 0 | 83.33 |
<!-- /results -->

[Trial table](results/trials.csv) · [Independent grip audit](results/grasp_audit.csv) · [Event logs](results/traces/) · [200 layouts](results/layouts.csv) · [Full 20 Hz tapes](results/games/) for all 16 wins and the three other conditions on seed 8101. [verify_tapes.py](verify_tapes.py) checks the recorded contacts, lifted heights, frame coverage, end scores and events against the CSV and traces without a simulator. The header lists body, joint and camera names in order. Each sample stores simulation tick (100/s), poses, quaternions, joint positions and velocities, controls, camera extrinsics, contact geom IDs and normal forces, objects touching both fingers, action, events and score. One final sample records the ending. Equal ticks can occur on submission. Videos use the same MuJoCo scene with these joint positions.

## Work record

- Task author: @weitao040702-coder, task selection and scope. Human hours and independent manual verification are unreported.
- Codex (GPT-6) helped build and revise the simulation, run comparisons, inspect footage and prepare the documentation. The project team requested the three-model comparison, simulator-native cameras, action diversity and video evidence. No human sign-off is inferred from an automated test.
- Trial code: `db8a9b1`. Open items and known limitations are in [NOTES.md](NOTES.md).
