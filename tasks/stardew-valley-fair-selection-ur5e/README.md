# Stardew Valley Fair Selection (Universal Robots UR5e) · Picking a first-place display

A Universal Robots UR5e has twelve goods and nine places on a fair stand. To win first place, it must put up a display worth at least 90 points and press the judging bell. Picking the nine most expensive goods fills every space but earns just one category bonus.

[![The workstation from the side](media/overview.png)](media/overview.png)

## Task

This folder is the same seeded fair level driven by the published **Universal Robots UR5e** model with the **Robotiq 2F-85 gripper**. It is one of three independent robot folders in the pull request.


[Proposal #85](https://github.com/primorLee/Game2Sim/issues/85) · `stardew-valley-fair-selection` · **Thinking ahead** · [Rule sources, changes and omissions](RULES.md)

Choose the nine by display score (`win`) or by sale price (`lose`). Both enumerate the same subsets. `lose_rule_off` gives a repeated category the same bonus as a new one, still capped at 30. `shortcut` moves one jar from well 8 to well 9, leaving a gap.

**Progress and actions.** Nine released exhibits in separate wells, followed by a bell press. The counted actions are pressing the score card, pressing the category selector and pressing the judging bell. Grasping and placing support the display and are not counted. [Samples](media/goods.png) · [Contact](media/action.png) · [Workspace RGB](media/robot.png) · [Wrist RGB](media/wrist.png)

## Environment

One fixed Universal Robots UR5e uses a Robotiq 2F-85 two-finger gripper at a single counter. This part needs no travel between stations. MuJoCo 3.3.7 integrates at 500 Hz, the detectors sample at 100 Hz and recordings sample at 20 Hz. Each reset settles for one second before the clock starts. A seed sets the shuffle, the mix of nine preserves, the pickup centres and the display offset. Development used seeds below 100, paired tests use 100–115 and the extra winning runs use 200–259. No training took place. Keep seeds 1000 and above for training.

**A new policy.** Add `def my_plan(tools):` to [policies/plans.py](policies/plans.py). It is called once, can observe between motions and returns nothing. The three reference scripts have privileged reset geometry. All reference trials ran on a Ryzen 7 9700X CPU. The [RGB baseline](policies/vision.py) uses one picture with a calibrated counter and nominal pickup coordinates. External policies receive the same public tools.

- `tools.observe("robot", (1280, 720))` returns RGB bytes as H×W×3, seven joint angles in radians, two finger displacements in metres, simulated seconds, the instruction, end status, price and category lists and judged points. Views are `robot`, `wrist` and `player`.
- `tools.move((x,y,z), opening, seconds)` commands the downward tool centre and the total jaw aperture (0–0.08 m). Distances are metres in the base frame, x forward, y toward the display, z up. Speed limits can lengthen a move. `transfer(source, target)` takes two xyz **support** points. `press(surface)` takes the top of a switch. `wait(seconds)` advances the simulation. Motions block. Compute time is free.
- The produce, sample packaging and contents move as rigid units. Growing, festival activities outside judging and prize collection are omitted. The bolted base cannot tip. Objects can slip or fall. The [scene dressing](ASSETS.md) outside the working area has no collision shapes.

## Run it

From the repository root on Linux x86-64 with Python 3.12. CPU replay needs no display or external assets. The optional RGB baseline requires EGL with OpenGL 3.3 (Mesa or a GPU) and uses DejaVu fonts when installed.

```bash
python3.12 -m venv .venv
. .venv/bin/activate
task=tasks/stardew-valley-fair-selection
scripts=skills/game2sim/scripts
python -m pip install -r "$task/env/requirements.txt"
python "$scripts/run_trials.py" "$task" --try nothing
python "$scripts/run_trials.py" "$task" --replay --only win --seeds 100
python "$scripts/run_trials.py" "$task" --replay
python "$scripts/check_task.py" "$task" --strict
```

To try a new function replace `nothing` with its name, for example `from_rgb`. For the shortcut's positive control run `python "$scripts/run_trials.py" "$task" --try shortcut --off current_occupancy --seeds 100`. On a different CPU use `--replay --endings` to retain all differences in the output and check the endings.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 79.82 | 91 |  |
| Losing plan | `lose` | 0/16 | 0 | 78.23 | 82 |  |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 78.23 | 107 |  |
| Shortcut | `shortcut` | 0/16 | 0 | 76.56 | 83 |  |
| Winning plan, new seeds | `win` | 60/60 | 0 | 78.67 | 91 |  |
<!-- /results -->

- Videos: [Win · 41.10 s](https://github.com/Bobyue0118/Game2Sim/releases/download/fair-v1/win.mp4) · [Loss · 41.40 s](https://github.com/Bobyue0118/Game2Sim/releases/download/fair-v1/lose.mp4). Both are complete trials on seed 100, with a wrist inset. Playback slows for placements and decisions.
- [Recordings for all 64 paired trials](https://github.com/Bobyue0118/Game2Sim/releases/download/fair-v1/evaluation.zip) · [60 new layouts](https://github.com/Bobyue0118/Game2Sim/releases/download/fair-v1/heldout.zip) · [16 RGB trials](https://github.com/Bobyue0118/Game2Sim/releases/download/fair-v1/camera.zip) · [Checksums](results/artifacts.sha256)
- All three project checks passed. On all 16 paired seeds the losing plan and its ablation have identical sampled physical trajectories. [Additional checks](EVIDENCE.md) cover the shortcut with its guard removed, a 1 ms integration step and a public camera policy. The latter completed all 16 paired layouts using one image per reset.

## Work record

- [Bobyue0118](https://github.com/Bobyue0118) proposed the task, approved its scope and reviewed both seed 100 videos (win and loss) and the reported results. Bobyue0118 agrees to release the contribution under the Apache License 2.0. Bobyue0118 spent about 120 minutes on this task. The pair shared about 30 minutes of discussion, recorded once across the two tasks.
- Codex assisted with study design, source checks, implementation, simulation, graphics, testing and writing. No core-team implementation help. [Development log and limitations](NOTES.md)
- An early hand path grazed a neighbouring exhibit. The racks now sit 32 mm farther apart. Rule values were checked against written references. We have no direct game replay, learned-policy results or physical robot test.

## Rework status
The Universal Robots UR5e model is loaded from the fixed MuJoCo Menagerie commit by `env/get_assets.py`. The 16 paired seeds and 60 additional winning seeds were replayed after the January 2 rule change. The robot-specific video is still pending.
