# Valheim · Five portions on an iron rack

Stretch 3 carries two batches from a prep board to a lit iron rack and then to a serving tray. All five portions must be edible and settled on the tray together. Waiting for the slower lox before removing the first boar destroys one serving.

![The second batch in progress on seed 0](evidence/01-overview.png)

## Watch the two trials

| Seed 0 · MP4 | What to look for in the video | Servings | Frames |
|---|---|---:|---|
| [Win · 139.40 s](https://raw.githubusercontent.com/ZSHYC/Game2Sim/e4f682e7481b8b0e696afa351d97581efad27376/recordings/valheim-iron-rack-mixed-batch/win.mp4) | At 0:28.55 the first boar comes off the grate after 29.50 s of heating. | 5 / 5 | [24 stills](https://raw.githubusercontent.com/ZSHYC/Game2Sim/e4f682e7481b8b0e696afa351d97581efad27376/recordings/valheim-iron-rack-mixed-batch/win-sheet.png) |
| [Loss · 144.35 s](https://raw.githubusercontent.com/ZSHYC/Game2Sim/e4f682e7481b8b0e696afa351d97581efad27376/recordings/valheim-iron-rack-mixed-batch/lose.mp4) | At 0:30.00 the first boar turns to coal. The lox finishes cooking at 0:36.15. | 4 / 5 | [24 stills](https://raw.githubusercontent.com/ZSHYC/Game2Sim/e4f682e7481b8b0e696afa351d97581efad27376/recordings/valheim-iron-rack-mixed-batch/lose-sheet.png) |

Both videos show the entire trial at 1600 × 900, with a synchronized head camera. The clock on screen gives simulation time. [Events and video timestamps](results/video.json) · [Files and checksums](https://github.com/ZSHYC/Game2Sim/tree/e4f682e7481b8b0e696afa351d97581efad27376/recordings/valheim-iron-rack-mixed-batch)

## Task

[Proposal #74](https://github.com/primorLee/Game2Sim/issues/74) · `valheim-iron-rack-mixed-batch` · Time pressure · [Rules and sources](RULES.md) · [What changed](RULES.md#kept-changed-left-out)

Every success has **five distinct scored deliveries** and **three kinds of action**. The robot drives, grasps and places, carrying each cut twice. The two main scripts differ only in the trigger for the first boar pickup.

| Early retrieval | Delayed retrieval |
|---|---|
| ![Five cooked portions](evidence/05-serve.png) | ![Four cooked portions and one piece of coal](evidence/07-loss.png) |
| The first boar leaves the rack after 29.50 s of heat. | The first boar [turns to coal](evidence/06-coal.png) after 50.00 s of heat. |

## Environment

One wheeled Hello Robot Stretch 3 uses differential drive, a lift, a telescoping arm and a two-finger gripper in MuJoCo 3.3.7. The [raw cuts](evidence/02-detail.png) have distinct finishes. They move as free rigid bodies and can slip or fall. Each rack bay heats one cut at a time. The [first cooked boar](evidence/03-grasp.png) leaves the grate while the slower lox is still raw.

The furniture and hearth are fixed. The fire stays lit. Flames, sparks, surface detail, illumination changes and small decorations only affect appearance. There are no inventory commands, grasp welds or food pose resets after initialization. Cooking changes appearance and value while conserving the collision body. [Onboard RGB](evidence/04-head.png) and [external tray detail](evidence/05-serve.png) show the same final state.

### Controls and observations

The reference scripts read simulator poses, contacts and individual heating clocks. To add a policy, define `my_policy(robot)` in [policies/plans.py](policies/plans.py). The runner passes a [Player](env/agent.py) to every policy except the three reference scripts. Return when finished. Every call to `run` creates a fresh model and data.

- `robot.instruction` gives the goal. `robot.sensors(rgb=True)` returns one upright head image, robot joint positions and velocities, control targets, fingertip centre, elapsed time and current yield. The default omits RGB. The interface excludes the seed, object positions, contact labels, heat clocks and success flags. This is a Python interface for cooperative policies, without process isolation.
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
T=tasks/valheim-iron-rack-mixed-batch
S=skills/game2sim/scripts
python -m pip install -r "$T/env/requirements.txt"
python "$T/fetch_assets.py" --robot-only
python "$S/run_trials.py" "$T" --replay --only win --seeds 0
python "$S/run_trials.py" "$T" --replay --seeds 0-2
python "$S/run_trials.py" "$T" --replay
python "$S/run_trials.py" "$T" --try nothing --seeds 0
python "$S/run_trials.py" "$T" --try shortcut --off cooked_only --seeds 0
python "$S/check_task.py" "$T" --strict
```

One seed 0 win took about 23 seconds after setup in a fresh environment. Use `--only lose`, `--only lose_rule_off` or `--only shortcut` to isolate each alternative. Use `--try my_policy` to leave the table unchanged. [Idle results](results/idle.txt) and the [shortcut with its guard off](results/ablation.txt) cover seeds 0–15 outside the table.

### Record and render

[Public recording archive](https://github.com/ZSHYC/Game2Sim/tree/d29a2e85dc4ce0a5f96d55a5f74ba0c78ab88404/recordings/valheim-iron-rack-mixed-batch) · [SHA-256 manifest](https://github.com/ZSHYC/Game2Sim/tree/d29a2e85dc4ce0a5f96d55a5f74ba0c78ab88404/recordings/valheim-iron-rack-mixed-batch/SHA256SUMS) · [Frame audit](results/audit.json)

The archive holds 32 wins and a matched loss. From the task folder, `python fetch_recordings.py` verifies all 33 files in `downloads/trials/` against the [local manifest](results/recordings.sha256). Run `python audit.py downloads/trials` to compare them with the event logs. Copy `win-0.json.gz` and `lose-0.json.gz` to `recordings/` to render from the archive. To generate all 80 locally and check every sample against the table and event logs, use the following from the repository root after setup.

```bash
RACK_DATA="$T/recordings" python "$S/run_trials.py" "$T" --replay
cd "$T"
python audit.py --all
python measure.py
```

RGB requires the full [asset set](ASSETS.md) and Blender 4.5.3. Set `BLENDER` to its executable or put `blender` on the search path. A live `sensors(rgb=True)` call creates a private Cycles process on first use and renders 960 × 540 RGB from the model's D435i. The optical axes are rotated upright for the side mounting. The renderer reads a copy of the current configuration. It requires no previous trial. It is slow and intended for occasional observations.

Run `python fetch_assets.py` and `python check_camera.py --seed 0` inside the task folder to inspect the live policy view without a recording. The [camera check](check_camera.py) saves `start.png` and `pan.png` under `preview/camera-0/`, before and after a 1.20 s reach and head turn toward the prep board. It verifies that capturing each image leaves the clock, score and robot telemetry unchanged.

For stills and movies, start in the task folder with the two seed 0 recordings present. The compositor uses the DejaVu Sans, Sans Mono and Serif font families. Set `DEJAVU_DIR` if the system fonts are elsewhere.

```bash
python fetch_assets.py
python -m pip install -r video/requirements.txt
python -m env.export recordings/win-0.json.gz
blender -b --python-exit-code 1 -P env/render.py -- --width 2240 --samples 44 --out batch
bash video/render.sh win
bash video/render.sh lose
```

The stills go to `preview/batch/`. Each movie uses its own `preview/movie-<plan>/` folder. The renderer resumes from completed frame pairs. Use a fresh folder after changing a camera, asset or recording. The entire trial plays in order. Long drives run at 5× and long waits at up to 10×. The edit restores 1× at least two seconds before the critical events. A three-second hold gives the exact terminal clock. The [video check](video/validate.py) compares the timeline with the trace and decodes 24 samples, including the first and last, into `contact.png`.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 267.86 | 5 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 290.77 | 4 | 80 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 290.77 | 5 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 195.69 | 0 | 0 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 268.12 | 5 | 100 |
<!-- /results -->

[Trial table](results/trials.csv) · [All event logs](results/traces) · [Layout scan](results/layouts.csv) · [Contact measurements](results/measurements.json)

- The [seed 0 win](results/traces/win-0-0.jsonl) ends at 268.05 s. The [delayed run](results/traces/lose-0-0.jsonl) reaches coal at 62.88 s of trial time. All five pieces still reach the tray. The last image sample is at 291.00 s, and the terminal event at 291.02 s.
- All 16 delayed runs and paired rule-off runs match in controls, poses, contacts and accumulated heat at every recorded sample. Turning off spoilage alone restores the fifth edible serving.
- The raw shortcut moves all five cuts and replaces one, earning zero. Disabling only the raw-food check lets the same motions finish on every paired layout. The idle policy earns zero.
- Each layout varies the base, five raw poses and tray position. Seeds 0–15 are the paired suite. Development included 0, 7, 13, 15 and additional checks outside the suite. The independent layout test used 160–175 after fixing the controller. A static scan covers 0–159. No training seeds or learned policy were used.
- Published timing data were checked. Direct play in Valheim, real hardware and learned behavior remain untested.

## Work record

@ZSHYC is the sole contributor responsible for the task choice, design, implementation and evidence. AI assistance covered programming, original procedural visuals, rendering, verification scripts and documentation. [Notes](NOTES.md) record development attempts, measurement limits and project feedback. Human hours were not logged. Independent human verification of the assisted work remains open.
