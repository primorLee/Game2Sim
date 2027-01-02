# Don't Starve Together · Two pots, one pantry

One Panda has eight portions to prepare two orders of Meatballs. It must load four portions into each cooker, press both start switches and let both dishes finish. Putting the two monster portions together commits the first pot to a different recipe, even when both pots contain meat.

[![The workstation from the side](media/overview.png)](media/overview.png)

## Task

[Proposal #86](https://github.com/primorLee/Game2Sim/issues/86) · `dont-starve-together-two-pots` · **Long-horizon planning** · [Rule sources, changes and omissions](RULES.md)

Split the monster portions (`win`) or swap the second monster portion with the morsel (`lose`). `lose_rule_off` removes just the higher-priority monster recipe. `shortcut` leaves out one berry per pot. It tries both switches with three portions each.

**Progress and actions.** Eight released portions in separate wells, two opened and stirred Crock Pots, and two finished dishes. The four action kinds are opening a lid, stirring, pressing a cooker switch and transporting portions. Grasping and placing are supporting motions and are not counted. [Samples](media/goods.png) · [Contact](media/action.png) · [Workspace RGB](media/robot.png) · [Wrist RGB](media/wrist.png)

## Environment

One fixed Franka Emika Panda uses its two-finger hand at a single counter. This part needs no travel between stations. MuJoCo 3.3.7 integrates at 500 Hz, the detectors sample at 100 Hz and recordings sample at 20 Hz. Each reset settles for one second before the clock starts. A seed sets the shuffle, the pickup centres and the independent cooker offsets. Development used seeds below 100, paired tests use 100–115 and the extra winning runs use 200–259. No training took place. Keep seeds 1000 and above for training.

**A new policy.** Add `def my_plan(tools):` to [policies/plans.py](policies/plans.py). It is called once, can observe between motions and returns nothing. The three reference scripts have privileged reset geometry. All reference trials ran on a Ryzen 7 9700X CPU. The [RGB baseline](policies/vision.py) uses one picture with a calibrated counter and nominal pickup coordinates. External policies receive the same public tools.

- `tools.observe("robot", (1280, 720))` returns RGB bytes as H×W×3, seven joint angles in radians, two finger displacements in metres, simulated seconds, the instruction, end status, the potential hunger value, active cookers and ready dishes. Views are `robot`, `wrist` and `player`.
- `tools.move((x,y,z), opening, seconds)` commands the downward tool centre and the total jaw aperture (0–0.08 m). Distances are metres in the base frame, x forward, y toward the cookers, z up. Speed limits can lengthen a move. `transfer(source, target)` takes two xyz **support** points. `press(surface)` takes the top of a switch. `wait(seconds)` advances the simulation. Motions block. Compute time is free.
- Cup and food form one rigid unit. Heat, mixing and the change of food inside each cup are visual or rule effects. This closed pantry excludes other recipes, eating, spoilage and survival mechanics. The bolted base cannot tip. Objects can slip or fall. The [scene dressing](ASSETS.md) outside the working area has no collision shapes.

## Run it

From the repository root on Linux x86-64 with Python 3.12. CPU replay needs no display or external assets. The optional RGB baseline requires EGL with OpenGL 3.3 (Mesa or a GPU) and uses DejaVu fonts when installed.

```bash
python3.12 -m venv .venv
. .venv/bin/activate
task=tasks/dont-starve-together-two-pots
scripts=skills/game2sim/scripts
python -m pip install -r "$task/env/requirements.txt"
python "$scripts/run_trials.py" "$task" --try nothing
python "$scripts/run_trials.py" "$task" --replay --only win --seeds 100
python "$scripts/run_trials.py" "$task" --replay
python "$scripts/check_task.py" "$task" --strict
```

To try a new function replace `nothing` with its name, for example `from_rgb`. For the shortcut's positive control run `python "$scripts/run_trials.py" "$task" --try shortcut --off four_slots --seeds 100`. On a different CPU use `--replay --endings` to retain all differences in the output and check the endings.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 87.78 | 125 |  |
| Losing plan | `lose` | 0/16 | 0 | 87.91 | 100 |  |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 87.91 | 125 |  |
| Shortcut | `shortcut` | 0/16 | 16 | 150 | 0 |  |
| Winning plan, new seeds | `win` | 60/60 | 0 | 87.92 | 125 |  |
<!-- /results -->

- Videos: [Win · 46.25 s](https://github.com/Bobyue0118/Game2Sim/releases/download/pots-v1/win.mp4) · [Loss · 47.45 s](https://github.com/Bobyue0118/Game2Sim/releases/download/pots-v1/lose.mp4). Both are complete trials on seed 100, with a wrist inset. Playback slows for placements and decisions.
- [Recordings for all 64 paired trials](https://github.com/Bobyue0118/Game2Sim/releases/download/pots-v1/evaluation.zip) · [60 new layouts](https://github.com/Bobyue0118/Game2Sim/releases/download/pots-v1/heldout.zip) · [16 RGB trials](https://github.com/Bobyue0118/Game2Sim/releases/download/pots-v1/camera.zip) · [Checksums](results/artifacts.sha256)
- All three project checks passed. On all 16 paired seeds the losing plan and its ablation have identical sampled physical trajectories. [Additional checks](EVIDENCE.md) cover the shortcut with its guard removed, a 1 ms integration step and a public camera policy. The latter completed all 16 paired layouts using one image per reset.

## Work record

- [Bobyue0118](https://github.com/Bobyue0118) proposed the task, approved its scope and reviewed both seed 100 videos (win and loss) and the reported results. Bobyue0118 agrees to release the contribution under the Apache License 2.0. Bobyue0118 spent about 120 minutes on this task. The pair shared about 30 minutes of discussion, recorded once across the two tasks.
- Codex assisted with study design, source checks, implementation, simulation, graphics, testing and writing. No core-team implementation help. [Development log and limitations](NOTES.md)
- The palm could brush a full batch while pressing start. A wider layout alone failed on seven development layouts with camera input. Raising the switches gave the hand vertical clearance. Rule values were checked against written references. We have no direct game replay, learned-policy results or physical robot test.
