# Pine Homestead V · Clearpath Husky A200 + KUKA LBR iiwa 14

## Task

Build an open-front wooden cabin on an empty work surface. Drive to a separate lumber depot and return with each of 20 loose timbers. Set five floor boards, push the bench into place, assemble the back, furnish and light the room, build two side walls and lay the roof. Reusing the workbench as a table saves enough timber for the roof.

[Construction film](https://raw.githubusercontent.com/AetherNoah/Game2Sim/13cbb3d5e037282ec75d9ea05dc71090be1ef426/media/terraria-pine-homestead-iiwa/win.mp4) · [Overspending example on Panda](https://raw.githubusercontent.com/AetherNoah/Game2Sim/13cbb3d5e037282ec75d9ea05dc71090be1ef426/media/terraria-pine-homestead/loss.mp4) · [Rule mapping](RULES.md) · [Assets](ASSETS.md) · [Initial proposal](https://github.com/primorLee/Game2Sim/issues/121) · [Trials](results/trials.csv)

![Transport](https://raw.githubusercontent.com/AetherNoah/Game2Sim/13cbb3d5e037282ec75d9ea05dc71090be1ef426/media/terraria-pine-homestead-iiwa/wide.jpg)
![Finished cabin](https://raw.githubusercontent.com/AetherNoah/Game2Sim/13cbb3d5e037282ec75d9ea05dc71090be1ef426/media/terraria-pine-homestead-iiwa/finish.jpg)

## Environment

Clearpath Husky A200 + KUKA LBR iiwa 14 with parallel fingers in MuJoCo 3.3.7. The free chassis has four driven wheel joints with spherical tire contacts. A position controller follows a straight 1.10 m route along a raised bench. The arm uses IK and base position feedback. Four wheels run on a dedicated lane collision layer. Chassis panels and scenery are visual. There is no navigation planner, hardware calibration, or learned control. The script reads the manifest and simulator proprioception.

The three operations beyond pick and place are driving under load, sliding the supported workbench and depressing the igniter. The benchmark checks actual two-finger lifts, support, alignment, settling, bench motion and switch travel. Driving is required by the reference layout and checked in the recording tests. It does not award separate points. Poses of loose bodies are assigned only at reset. Visual and collision scenes share joint states. The film uses MuJoCo and a telemetry overlay. Time compression varies with the displayed rate.

## Player interface

A complete build has **24 required installations** and **3 kinds of action** besides grasp and release. The optional table counts towards raw progress only. Engagement and light are additional inspection conditions. A push or a drive does not itself add a point.

For a blind attempt, give the player only [the seed 0 packet](../terraria-pine-homestead/results/models/inputs). It includes wide and wrist RGB for each arm, stock coordinates, costs, supports, controls and the initial HUD. A player submits a JSON list of commands. Run it with the [player harness](../terraria-pine-homestead/results/models/README.md). For interactive use call `Trial(0).read("wrist")` on the active trial between calls to `tool(*command)`. The returned observation also includes wood, installed parts, lamp state, elapsed time, base pose and source coordinates.

The [seven-item audit](../terraria-pine-homestead/results/self-check.md) reports the independent runs, contact approximations, visual limits and human review status. The door is a rigid insert. The chassis panels, support legs and outdoor dressing have no independent collision shapes. The furniture and base masses are simulation parameters. We have no physical scale measurements for the kits.

## Run it

From this folder with Python 3.10

```sh
python -m pip install -r env/requirements.txt
python -m unittest discover -s tests -t .
python ../../skills/game2sim/scripts/run_trials.py . --try nothing
python ../../skills/game2sim/scripts/run_trials.py . --replay --only win --seeds 0
python ../../skills/game2sim/scripts/check_task.py . --strict
python -c "import os; os.environ['PINE_RECORDINGS']='recordings'; from env.trial import run; run('reuse', 0)"
python film.py win
```

The 16 seeds (0–15) select 16 distinct permutations of the stock positions. Each arm uses the same starts. The four measured conditions give 64 rows per arm. For the full matrix, omit --only and --seeds from the replay command.

The extra Replay probe `nothing` holds the reset targets without issuing any task command. Seed 0 reached the 490 s timeout with zero installations, score 0 and all 57 wood remaining. The only event was timeout. It is separate from the `shortcut` plan, which requests an immediate inspection. Unknown plan names raise an error.

Set PINE_RECORDINGS to an output folder to write the full NPZ telemetry including contacts, velocities and controls. The linked archive includes a full winning episode for every seed. See ASSETS.md for sampling rates. Render a saved episode with `python film.py win --source path/to/win-0.npz`. Close the renderer after use.

[Full recordings by seed](https://github.com/AetherNoah/Game2Sim/tree/93de0da934927a59ea81089874bd1d11c7159395/evidence/terraria-pine-homestead-iiwa) · [Development notes](NOTES.md)

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `reuse` | 16/16 | 0 | 360.86 | 1 | 24 |
| Losing plan | `extra_table` | 0/16 | 0 | 326.52 | 0 | 22 |
| Losing plan, tested rule off | `extra_table` | 16/16 | 0 | 369.15 | 1 | 25 |
| Shortcut | `shortcut` | 0/16 | 0 | 1.95 | 0 | 0 |
<!-- /results -->

## Work record

Haoran Qian (AetherNoah) directed this iteration and reviewed the six films and pictures. Codex implemented and tested the simulation and prepared the recordings. The original crafting theme is adapted to a miniature physical assembly task. The revised scope starts with milled stock and ends at a lit cabin. It omits harvesting, NPCs and the game client. The trial table records the commit active at the start of each trial. All rows match the task code at [the final measurement revision](https://github.com/AetherNoah/Game2Sim/commit/d6b05232a7d5e89753e8cd890e1786eb59cf58ae).
