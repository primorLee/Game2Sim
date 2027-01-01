# Terraria · A chest and an anvil

Stretch 3 smelts three batches of ore, makes a wooden chest and forges an anvil. It wins when both products rest on the blue mat. The chest accepts a mixture of iron and lead, but spending even one iron bar leaves too little iron for the anvil.

![Stretch 3 carrying ore to the furnace on seed 0](evidence/01-overview.png)

## Watch the two trials

| Seed 0 · MP4 | What to look for in the video | Recipes | Frames |
|---|---|---:|---|
| [Win · 202.45 s](https://raw.githubusercontent.com/ZSHYC/Game2Sim/00756c890cddfe10cbff0d6586e4e07ac3683130/recordings/terraria-chest-and-anvil/win.mp4) | At 1:46.75 the robot carries the second lead bar. The iron anvil forms at 3:07.35. | 5 / 5 | [24 stills](https://raw.githubusercontent.com/ZSHYC/Game2Sim/00756c890cddfe10cbff0d6586e4e07ac3683130/recordings/terraria-chest-and-anvil/win-sheet.png) |
| [Loss · 191.40 s](https://raw.githubusercontent.com/ZSHYC/Game2Sim/00756c890cddfe10cbff0d6586e4e07ac3683130/recordings/terraria-chest-and-anvil/lose.mp4) | At 1:47.25 the robot carries an iron bar for the chest. The workbench rejects the mixed set at 3:08.35. | 4 / 5 | [24 stills](https://raw.githubusercontent.com/ZSHYC/Game2Sim/00756c890cddfe10cbff0d6586e4e07ac3683130/recordings/terraria-chest-and-anvil/lose-sheet.png) |

Both videos show the entire trial at 1600 × 900, with a synchronized head camera. The clock on screen gives simulation time. [Events and video timestamps](results/video.json) · [Files and checksums](https://github.com/ZSHYC/Game2Sim/tree/00756c890cddfe10cbff0d6586e4e07ac3683130/recordings/terraria-chest-and-anvil)

## Task

[Proposal #95](https://github.com/primorLee/Game2Sim/issues/95) · `terraria-chest-and-anvil` · Long-horizon planning · [Rules and sources](RULES.md) · [What changed](RULES.md#kept-changed-left-out)

Every successful script achieves **five scored sub-goals** with **three kinds of action**. It drives, grasps and places. Seventeen transfers produce three new iron bars, one chest and one anvil. The score counts the recipes once. The benchmark score measures the three smelts and the two deliveries, so a completed recipe can still leave work to do.

| Successful allocation | Mixed allocation |
|---|---|
| ![Wooden chest and anvil on the output mat](evidence/05-output.png) | ![Four iron bars and one lead bar on the workbench](evidence/09-rejected.png) |
| Both lead bars went into the chest. Five iron bars made an anvil. | The chest used one iron and one lead. Neither anvil recipe accepts the remaining bars. |

## Environment

One wheeled Hello Robot Stretch 3 works along a fixed bench in MuJoCo 3.3.7. Fe and Pb stamps and contrasting finishes identify the metals. The first seven positions hold three rigid carriers of three ore pieces each, two Fe bars and two Pb bars. Two four-piece wood bundles start at the other end. The ORE pad and numbered positions share the central work surface.

[Stock detail](evidence/02-detail.png) and [head RGB](evidence/04-head.png) show the same state at 1.65 s. [A lead pickup](evidence/03-grasp.png), [workbench](evidence/06-craft.png), [chest](evidence/07-box.png) and [anvil](evidence/08-iron.png) follow the same recording.

The gripper carries free bodies by contact. A dropped item can fall. The carriers and bundles cannot spill or separate. An accepted recipe consumes its verified inputs and spawns the product on the bench. All other motion, including moving each product to the blue mat, is physical. The anvil has foot, web and face colliders. Its horn and the chest fittings are visual detail. The furnace, pads and bench are fixed. Flames, sparks, illumination changes, wall tools and surrounding decorations do not apply forces. There are no characters or movable workshop fixtures.

### Controls and observations

The reference scripts read simulator poses, contacts and recipe state. To add a policy, define `my_policy(robot)` in [policies/plans.py](policies/plans.py). The runner passes a [Player](env/agent.py) to every policy except the three reference scripts. Return when finished. Every call to `run` creates a fresh model and data.

- `robot.instruction` gives the goal. `robot.sensors(rgb=True)` returns one upright head image, robot joint positions and velocities, control targets, fingertip centre, elapsed time and recipe count. The default omits RGB. The interface excludes the seed, object positions, contact labels, material ledger and success flags. This is a Python interface for cooperative policies, without process isolation.
- `robot.step(targets)` applies ten finite targets for 10 ms. `robot.actuators` and `robot.limits` expose the order and model bounds. Commands are clipped. Each control interval advances five MuJoCo steps.
- `robot.move(seconds, x=…, y=…, height=…, grip=…, pan=…, tilt=…)` attempts a timed motion. Omitted targets are held. `x` is the fingertip goal along the bench, `y` maps to an arm command of `−y − 0.121` m, and `height` is the lift target. `robot.hold(seconds)` brakes both wheels and keeps the arm command. Inference and rendering pause simulation time. Use `hold` to charge a chosen delay.

| Actuators in order | Range | Unit |
|---|---|---|
| Two wheels | −6 to 6 each | rad/s at the actuator, gear 3 |
| Lift, arm | 0 to 1.1, 0 to 0.52 | m |
| Wrist yaw, pitch, roll | −1.39 to 4.42, −1.57 to 0.56, −3.14 to 3.14 | rad |
| Gripper slide | −0.02 to 0.04 | m |
| Head pan, tilt | −4.04 to 1.73, −1.53 to 0.79 | rad |

## Run it

Use a clean Python 3.12 environment. The replay uses a CPU. Start in the repository root.

```bash
T=tasks/terraria-chest-and-anvil
S=skills/game2sim/scripts
python -m pip install -r "$T/env/requirements.txt"
python "$T/fetch_assets.py" --robot-only
python "$S/run_trials.py" "$T" --replay --only win --seeds 0
python "$S/run_trials.py" "$T" --replay --seeds 0-2
python "$S/run_trials.py" "$T" --replay
python "$S/run_trials.py" "$T" --try nothing --seeds 0
python "$S/run_trials.py" "$T" --try shortcut --off distinct_bars --seeds 0
python "$S/check_task.py" "$T" --strict
```

One seed 0 win took about 29 seconds after setup in a fresh environment. Use `--only lose`, `--only lose_rule_off` or `--only shortcut` to isolate each alternative. Use `--try my_policy` to leave the table unchanged. [Idle results](results/idle.txt) and the [shortcut with its guard off](results/ablation.txt) cover seeds 0–15 outside the table.

### Record and render

[Public recording archive](https://github.com/ZSHYC/Game2Sim/tree/f48f388a8b1e6a3b1c35511b5517d4ea869253fa/recordings/terraria-chest-and-anvil) · [SHA-256 manifest](https://github.com/ZSHYC/Game2Sim/tree/f48f388a8b1e6a3b1c35511b5517d4ea869253fa/recordings/terraria-chest-and-anvil/SHA256SUMS) · [Frame audit](results/audit.json)

The archive holds 32 wins and a matched loss. From the task folder, `python fetch_recordings.py` verifies all 33 files in `downloads/trials/` against the [local manifest](results/recordings.sha256). Run `python audit.py downloads/trials` to compare them with the event logs. Copy `win-0.json.gz` and `lose-0.json.gz` to `recordings/` to render from the archive. To generate all 80 locally and check every sample against the table and event logs, use the following from the repository root after setup.

```bash
SMITH_DATA="$T/recordings" python "$S/run_trials.py" "$T" --replay
cd "$T"
python audit.py --all
python measure.py
```

RGB requires the full [asset set](ASSETS.md) and Blender 4.5.3. Set `BLENDER` to its executable or put `blender` on the search path. A live `sensors(rgb=True)` call creates a private Cycles process on first use and renders 960 × 540 RGB from the model's D435i. The optical axes are rotated upright for the side mounting. The renderer reads a copy of the current configuration. It requires no previous trial. It is slow and intended for occasional observations.

Run `python fetch_assets.py` and `python check_camera.py --seed 0` inside the task folder to inspect the live policy view without a recording. The [camera check](check_camera.py) saves `start.png` and `pan.png` under `preview/camera-0/`, before and after a 1.20 s turn toward the crafting mat. It verifies that capturing each image leaves the clock, score and robot telemetry unchanged.

For stills and movies, start in the task folder with the two seed 0 recordings present. The compositor uses the DejaVu Sans, Sans Mono and Serif font families. Set `DEJAVU_DIR` if the system fonts are elsewhere.

```bash
python fetch_assets.py
python -m pip install -r video/requirements.txt
python -m env.export recordings/win-0.json.gz
blender -b --python-exit-code 1 -P env/render.py -- --width 2400 --samples 56 --out completed
bash video/render.sh win
bash video/render.sh lose
```

The stills go to `preview/completed/`. Each movie uses its own `preview/movie-<plan>/` folder. The renderer resumes from completed frame pairs. Use a fresh folder after changing a camera, asset or recording. The entire trial plays in order. Long drives run at 5×. The edit restores 1× at least two seconds before the critical events. A three-second hold gives the exact terminal clock. The [video check](video/validate.py) compares the timeline with the trace and decodes 24 samples, including the first and last, into `contact.png`.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 317.44 | 5 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 301.18 | 4 | 80 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 317.44 | 5 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 290.53 | 4 | 80 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 317.09 | 5 | 100 |
<!-- /results -->

[Trial table](results/trials.csv) · [All event logs](results/traces) · [Layout scan](results/layouts.csv) · [Contact measurements](results/measurements.json)

- The [seed 0 win](results/traces/win-0-0.jsonl) smelts at 20.75, 50.90 and 75.35 s, makes the chest at 168.15 s and the anvil at 304.80 s. It finishes at 321.05 s. The [paired loss](results/traces/lose-0-0.jsonl) stops at 304.80 s with the chest delivered. All five remaining bars are present.
- Across 16 paired layouts, each losing run and its rule-off counterpart have identical recorded frames up to the decision, and identical commands at it. The intervention then creates a product where the ordinary recipe rejects the mixture. [All 21 possible chest pairs](tests/test_rules.py) also have a separate logical test.
- The duplicate-bar attempt makes five placements with four distinct bars. It fails on every paired layout. A deliberately defective arrival counter lets the same script finish on all 16. The idle policy makes no products.
- Development used the pilot layout and seeds in 35–50. Seeds 0–15 form the paired suite. The fixed controller was also run on 160–175 as a separate, previously unused test. The static scan covers 0–159. No training seeds or learned policy were used.
- The original-game inventories have not been tested in a game client. The robot has not been tested on hardware. These results describe scripted simulation only.

## Work record

@ZSHYC is the sole contributor responsible for the task choice, design, implementation and evidence. AI assistance covered programming, original procedural visuals, rendering, verification scripts and documentation. [Notes](NOTES.md) record development attempts, measurement limits and project feedback. Human hours were not logged. Independent human verification of the assisted work remains open.
