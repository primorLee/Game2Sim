# Valheim · Five portions on an iron rack

Stretch 3 carries two batches from a prep board to a lit rack and then to a serving tray. All five pieces must be edible and resting on the tray at the end. If the robot waits for the slower lox before picking up the first boar, that boar burns.

![The second batch in progress on seed 0](evidence/01-overview.png)

## Task

- `valheim-iron-rack-mixed-batch` · [Proposal #74](https://github.com/primorLee/Game2Sim/issues/74) · Time pressure
- @ZSHYC is responsible for the task design, implementation, simulation evidence and verification. The maintainer advised on scope and requested matching scene and robot views.
- The winning script scores **five distinct deliveries** with **three kinds of action** in each trial. It drives, grasps and places. The difference from the loss is the trigger for retrieving the first boar.
- [Rules and sources](RULES.md) include the independent timers and [changes to the game](RULES.md#kept-changed-left-out). A 300 s limit bounds stalls.

## Environment

The physics runs on a CPU with Python 3.12 and MuJoCo 3.3.7. One wheeled [Stretch 3](ASSETS.md) uses its differential drive, lift, telescoping arm and gripper. Box proxies for the five cuts are free to move, slip or fall. The fire stays lit. The furniture is fixed. Flames, surface detail and decorations are visual only. No inventory transfer, weld or pose reset moves the food.

The reference scripts use simulator positions, fingertip contacts and heat clocks. These privileged scripts test feasibility. For an observation-driven policy, add a function to `policies/plans.py` taking `robot`. At each step use `robot.sensors(rgb=True)` to read upright D435i RGB, robot configuration and velocity, time and yield. No item poses or contact labels are returned. Rendering is optional, offline and slow. Defaults omit RGB. Call `robot.step(action)` at 100 Hz using ten Menagerie actuator targets in order.

| Targets | Units |
|---|---|
| Left and right wheel velocities | rad/s in the actuator frame, gear ratio 3 |
| Lift and arm extension | m |
| Wrist yaw, pitch and roll | rad |
| Gripper slide | m |
| Head pan and tilt | rad |

Each seed varies the initial base position, five raw poses and serving tray position. Seeds 0–15 are the paired reference suite. Development checks included 0, 7, 13 and 15. The other twelve first ran with the fixed controller. No training seeds or trained policy were used. The separate layout scan covers 0–159 and checks object spacing only.

## Run it

From the repository root, inside a clean Python 3.12 environment, run

```bash
T=tasks/valheim-iron-rack-mixed-batch
S=skills/game2sim/scripts
python -m pip install -r "$T/env/requirements.txt"
python "$T/fetch_assets.py" --robot-only
python "$S/run_trials.py" "$T" --replay --only win --seeds 0
python "$S/run_trials.py" "$T" --replay --seeds 0-2
python "$S/run_trials.py" "$T" --replay
python "$S/run_trials.py" "$T" --try nothing --seeds 0
python "$S/check_task.py" "$T" --strict
```

One seed 0 win took about 22 s after setup. Each call to `env.trial.run(plan, seed, rules_off)` builds a fresh model and state. Use `--only lose`, `--only lose_rule_off` or `--only shortcut` to isolate an alternative. Use `--try my_policy` to test your own function without changing the table.

### Reproduce the images

Install Blender 4.5.3 separately. For the optional single-frame `sensors(rgb=True)` path, place the Blender distribution under `downloads/blender/` with its executable named `blender`. Run the export once to cache geometry and calibration. From the repository root, after the setup above, run

```bash
RACK_DATA="$T/recordings" python "$S/run_trials.py" "$T" --replay --only win --seeds 0
cd "$T"
python fetch_assets.py
python -m env.export recordings/win-0.json.gz
blender -b --python-exit-code 1 -P env/render.py -- --width 2240 --samples 44 --out batch --only 01-overview 04-head 05-serve
```

The output goes to `preview/batch/`. [Robot view](evidence/04-head.png) and [tray detail](evidence/05-serve.png) use the same final simulator state. The external camera moves for the detail. The onboard view retains the recorded camera transform and field of view, rotated upright.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 267.86 | 5 | 1 |
| Losing plan | `lose` | 0/16 | 0 | 290.77 | 4 | 0.8 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 290.77 | 5 | 1 |
| Shortcut | `shortcut` | 0/16 | 0 | 195.69 | 0 | 0 |
<!-- /results -->

- [Trial table](results/trials.csv) · [Event logs](results/traces) · [20 Hz recording archive, v1](https://github.com/ZSHYC/Game2Sim/tree/b00fcf573552fda5c76205d3727c43039ffdc3ce/recordings/valheim-iron-rack-mixed-batch) · [Idle baseline](results/idle.txt)
- Seed 0 ends with five portions at 268.05 s. The first boar accumulated 29.50 s of heat. The delayed run reaches coal at 62.88 s of trial time, after 50.00 s of heat on that cut. Lifting and replacing raw meat yields zero.
- The losing and rule-off runs match in controls, poses and heat ticks at every recorded sample on all 16 seeds. Only the spoilage outcome changes. Fresh-environment replays of all four conditions on seeds 0–2 matched the table and events.
- Videos are pending for this draft. The stills and recordings are available now. The timings are based on published data. Direct play in Valheim, real hardware, an independent reviewer replay and a learned policy remain untested.

## Work record

[Notes and measurements](NOTES.md) cover the failed timing schedule, contact tests and outstanding checks. AI assistance covered implementation, rendering, automated checks and documentation. Independent contributor verification and a human time log remain open. No human hours have been estimated.
