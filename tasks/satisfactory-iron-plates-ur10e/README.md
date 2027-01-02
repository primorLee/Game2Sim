# Satisfactory iron plates

## Task

Feed six pieces of ore to a commissioned line. Start the smelter, then decide when to start the constructor. Both machines can be enabled together while waiting for material. On a 5 MW circuit, the third ingot can make the total demand jump to 8 MW and trip the breaker. The first trip ends the trial. Four plates complete it.

The intended winning sequence has six distinct hopper deliveries and two switch activations. Grasping, placing and pressing are the three physical action types. The sole score is finished plate count. [Rules and sources](RULES.md) describe the timing and the optional dispatch orders. Dispatch adds a visible grid limit and a deadline from the first smelter press. These orders are specific to this benchmark.

## Environment

A fixed Universal Robots UR10e with an adapted Franka Hand operates a steel workcell in NVIDIA Isaac Sim 6.1. PhysX advances in 1/240 s steps. The arm receives position targets with bounded drives and gravity compensation. Each ore body uses a simplified convex hull with up to 124 vertices from its visible specimen. Fracture angles, grain, iron oxide and exposed faces vary across pieces. Two opposing contact patches fit the gripper. The gripper must maintain contact during transport. A button requires fingertip contact and at least 8 mm of spring travel. The hole, trays, console and table have collision geometry. The workshop beyond the work surface is scenery.

Inventory moves instantly between the two processing stages. Tray contents and lamps visualize the counters. The robot cannot take a displayed ingot, move the base or reset a trip. The six specimen masses, contact parameters, spring stiffness and camera placement are modeling assumptions. A 180 s watchdog is independent of the order deadline.

## Run it

Use a separate Linux Python 3.12 environment with an RTX GPU and compatible NVIDIA driver. From this task folder install the [pinned dependencies](env/requirements.txt) and fetch the [assets](ASSETS.md). Review the NVIDIA license at startup. No script accepts it on your behalf.

```sh
python -m pip install -r env/requirements.txt
python -m env.assets
python -m unittest discover
python -m tests.check_paths
python -m tests.pilot
python -m env.capture recordings/standard-win-normal-0.json.gz
```

For an independent static check in a separate Python 3.12 environment, use `python -m pip install numpy==2.2.6 scipy==1.18.1 usd-core==26.11 Pillow`, then `python -m env.assets`, `python -m unittest discover` and `python -m tests.visibility --seed 0`. Do not mix standalone USD bindings with the simulator environment. The visibility check casts rays through the robot mesh to twelve targets at an estimated carry pose. With `--trace recordings/standard-win-normal-0.json.gz` it uses the recorded work frame instead. A clear ray to the center does not establish visual quality.

The path check computes commanded motion without running physics. Each line gives the seed, nominal plan duration including the full final wait, time between planned presses and nominal shortcut duration, all in seconds. Use `--physics-only` to skip the expensive camera check or `--live-only` to check the camera separately. The pilot checks a win, overload, overload with the limit disabled, two held-input attempts, both dispatch orders and a live camera observation before and after a move. For one isolated trial use `python -m env.trial win --seed 0` or `python -m env.trial adaptive --difficulty dispatch --seed 1`.

Use the repository runner from the repository root to build the standard table.

```sh
python skills/game2sim/scripts/run_trials.py tasks/satisfactory-iron-plates-ur10e
python skills/game2sim/scripts/run_trials.py tasks/satisfactory-iron-plates-ur10e --try nothing
python skills/game2sim/scripts/check_task.py tasks/satisfactory-iron-plates-ur10e --write
```

### Policy interface

Add a function in `policies/plans.py` and run it by name with `--try`. It receives a Player and returns nothing. `player.observe()` provides the fixed workcell camera and `player.observe("wrist")` the hand camera. Each includes an unannotated RGB array, the order, panel values, elapsed seconds and terminal flag. The tools are `move(x,y,z,seconds)` for the downward tool center in metres in the base frame, `grip(width)` for a full opening of 0–0.08 m, `press("smelter")`, `press("constructor")` and `wait(seconds)`. Live observation starts a separate renderer for each call to protect the active physics stage. The action loop waits while the renderer runs. This can take many minutes per observation. The built-in reference plans use privileged object positions. Their performance measures control and scheduling with known poses. They do not test visual perception.

### Recording and review

The recorder saves poses, measured joints, actuator targets, contact pairs, held items, panel state and score at 20 Hz plus an event log. The hand camera follows the measured hand pose. Review images and policy observations use the same USD scene builder and camera function. Work and camera views must use the same recorded frame with a raised piece touching both fingers. Only a completed trace with all rules enabled can supply the preview.

The [RTX path tracer](https://docs.omniverse.nvidia.com/materials-and-rendering/latest/rtx-renderer_pt.html) is configured for 3840 × 2160, 32 samples per pixel per frame, a 4096-sample accumulation target, 32 bounces and 64 volume bounces. Each PNG has a companion file with settings readback, frame index and hashes. Check metadata and SHA-256 hashes with `python -m tests.check_preview recordings/standard-win-normal-0.json.gz captures/standard-win-normal-0`. These are requested settings. They do not measure convergence. There is no real-time renderer fallback.

## Results

The standard table covers 64 Isaac Sim trials at commit `86f73f6` on an RTX 4060. Each row groups one plan and rule configuration across the same 16 ore layouts. Each trial contributes one final plate count and one elapsed simulation time. The earlier start tripped the breaker in every layout. Disabling the power limit restored all 16 completions. The held-input check rejected every piece in every layout. A separate seed 0 run with only the release check disabled credited all six held pieces and produced four plates.

### Optional timed orders

Each grid uses eight layouts. The table counts completed Isaac Sim trials for those layouts at commit `0452a96`. The later camera change affects only the final inventory picture. All three scripts have known object positions. The adaptive script reads the power value exposed to the policy. No image recognition is required. The two fixed plans retain their names from the standard task.

| Constructor timing | 5 MW, 29 s | 9 MW, 21 s | Total |
|---|---|---|---|
| Early (`lose`) | 0/8 | 8/8 | 8/16 |
| Late (`win`) | 8/8 | 0/8 | 8/16 |
| Late on 5 MW, early on 9 MW (`adaptive`) | 8/8 | 8/8 | 16/16 |

Timing starts at the smelter press. The early plan pressed the constructor at 3.90 s. It tripped the 5 MW grid at 6 s and finished on 9 MW at 18 s. The late plan pressed at 15.90 s. It finished on 5 MW at 27.90 s and ran out of time on 9 MW before producing a plate. The ideal events in RULES.md omit the time needed to move to the second switch.

Run `python -m tests.dispatch_trials` to record the 48 trials. To audit saved traces without launching Isaac Sim, run `python -m tests.dispatch_trials --read recordings > dispatch.csv`. Each row records one plan on one layout. Both times are measured from the smelter press.

### Verification limits

The online observation check returned two different frames at simulation times 0.40 s and 1.73 s. It took about 34 minutes total on the test GPU at the stated quality. The output inventory photo uses a wider review camera than the original trace. Its metadata records the new camera pose. Both policy cameras are unchanged.

PhysX reported its polygon limit during convex cooking. Contacts therefore approximate each rock. The verification checks the recorded grasps, switch travel, input events and final scores. Exact contact geometry inside the solver has not been measured.

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 76.6 | 4 |  |
| Losing plan | `lose` | 0/16 | 0 | 54.7 | 0 |  |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 66.7 | 4 |  |
| Shortcut | `shortcut` | 0/16 | 0 | 112.82 | 0 |  |
<!-- /results -->

## Work record

The line uses the recipe and power sources in RULES.md. The implementation references the Panda asset used by the repository's Arctic Station example. The workcell, ore specimens, control panel, motion controller and measurement code were built for this task. No original-game trial, real robot, trained agent or human comparison has been evaluated.
