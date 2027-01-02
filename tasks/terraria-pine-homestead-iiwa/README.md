# Pine Homestead V · Clearpath Husky A200 + KUKA LBR iiwa 14

## Task

Build an open-front wooden cabin on an empty work surface. Drive to a separate lumber depot and return with each of 20 loose timbers. Set five floor boards, push the bench into place, assemble the back, furnish and light the room, build two side walls and lay the roof. Reusing the workbench as a table saves enough timber for the roof.

[Construction film](https://raw.githubusercontent.com/AetherNoah/Game2Sim/13cbb3d5e037282ec75d9ea05dc71090be1ef426/media/terraria-pine-homestead-iiwa/win.mp4) · [Overspending example on Panda](https://raw.githubusercontent.com/AetherNoah/Game2Sim/13cbb3d5e037282ec75d9ea05dc71090be1ef426/media/terraria-pine-homestead/loss.mp4) · [Rule mapping](RULES.md) · [Assets](ASSETS.md) · [Initial proposal](https://github.com/primorLee/Game2Sim/issues/121) · [Trials](results/trials.csv)

![Transport](https://raw.githubusercontent.com/AetherNoah/Game2Sim/13cbb3d5e037282ec75d9ea05dc71090be1ef426/media/terraria-pine-homestead-iiwa/wide.jpg)
![Finished cabin](https://raw.githubusercontent.com/AetherNoah/Game2Sim/13cbb3d5e037282ec75d9ea05dc71090be1ef426/media/terraria-pine-homestead-iiwa/finish.jpg)

## Environment

Clearpath Husky A200 + KUKA LBR iiwa 14 with parallel fingers in MuJoCo 3.3.7. The free chassis has four driven wheel joints with spherical tire contacts. A position controller follows a straight 1.10 m route along a raised bench. The arm uses IK and base position feedback. Four wheels run on a dedicated lane collision layer. Chassis panels and scenery are visual. There is no navigation planner, hardware calibration, or learned control. The script reads the manifest and simulator proprioception.

The three operations beyond pick and place are driving under load, sliding the supported workbench and depressing the igniter. The benchmark checks actual two-finger lifts, support, alignment, settling, bench motion and switch travel. Driving is required by the reference layout and checked in the recording tests. It does not award separate points. Poses of loose bodies are assigned only at reset. Visual and collision scenes share joint states. The film uses MuJoCo and a telemetry overlay. Time compression varies with the displayed rate.

## Run it

From this folder with Python 3.10

```sh
python -m pip install -r env/requirements.txt
python -m unittest discover -s tests -t .
python ../../skills/game2sim/scripts/run_trials.py . --replay --only win --seeds 0
python ../../skills/game2sim/scripts/check_task.py . --strict
python -c "import os; os.environ['PINE_RECORDINGS']='recordings'; from env.trial import run; run('reuse', 0)"
python film.py win
```

For the full matrix, omit --only and --seeds. Set PINE_RECORDINGS to an output folder to write the full NPZ telemetry including contacts, velocities and controls. The linked archive includes a full-precision winning trajectory for every seed. To reproduce a full-precision film supply the full archive with python film.py win --source path/to/win-0.npz. The simulator API is env.trial.Trial(seed), read('wrist') for RGB and tool(*command) for each action from policies.plans.sequence('reuse'). Close the renderer after use.

[Full recordings by seed](https://github.com/AetherNoah/Game2Sim/tree/6c0250576e8c4c302bde145574e4bc03a163367b/evidence/terraria-pine-homestead-iiwa) · [Development notes](NOTES.md)

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `reuse` | 4/4 | 0 | 360.59 | 1 | 24 |
| Losing plan | `extra_table` | 0/4 | 0 | 326.25 | 0 | 22 |
| Losing plan, tested rule off | `extra_table` | 4/4 | 0 | 368.88 | 1 | 25 |
| Shortcut | `shortcut` | 0/4 | 0 | 1.95 | 0 | 0 |
<!-- /results -->

## Work record

AetherNoah directed this iteration. Codex implemented and tested the simulation and prepared the recordings. The original crafting theme is adapted to a miniature physical assembly task. The revised scope starts with milled stock and ends at a lit cabin. It omits harvesting, NPCs and the game client. The trial table names [the measured code](https://github.com/AetherNoah/Game2Sim/commit/aa3ea4c4ace74f822291982aec47987710e486e5).
