# Satisfactory iron plates with Franka Emika Panda

## Task

Pull the yellow feed latch, push the blue power isolator and feed six pieces of ore into a production line. Start the smelter and the constructor to make four iron plates. On a 5-megawatt (MW) circuit, starting the constructor too early trips the breaker when the third ingot arrives and demand jumps to 8 MW.

**Six scored sub-goals** are six distinct pieces released into the intake. Each advances the recipe. The visible plate counter stays at zero until an entire batch finishes, then goes to two and four. **Three kinds of action** are pulling a captive latch, pushing a separate slider and pressing spring-loaded buttons. Grasping, lifting, transporting and placing do not enter that count.

This is a four-plate order built around the [iron production line](https://satisfactory.wiki.gg/wiki/Tutorial%3AProduction_line). The order size, startup controls and the 5 MW budget are scenario choices.

The [three arms](https://github.com/primorLee/Game2Sim/issues/75) run separately on the same sixteen layouts. The [comparison with the game](RULES.md#kept-changed-left-out) and [work notes](NOTES.md) distinguish the game's recipe from the added interlocks and optional timed orders.

![A Panda carrying the first piece of ore above the workbench](preview/whole.jpg)

[Watch the successful run](https://github.com/Gonglitian/Game2Sim/releases/download/iron-plates-75-v2/panda-win.mp4) · [Watch the overload](https://github.com/Gonglitian/Game2Sim/releases/download/iron-plates-75-v2/panda-lose.mp4) · [Six 4K views with capture settings](https://github.com/Gonglitian/Game2Sim/releases/download/iron-plates-75-v2/panda-stills.zip)

Both videos show seed 0. The inset is the wrist view. The timer follows simulation time.

## Environment

A fixed Franka Emika Panda operates a steel workcell in NVIDIA Isaac Sim 6.1. PhysX advances in 1/240 s steps. The arm receives position targets with bounded drives and gravity compensation. Each ore body uses a simplified convex hull with up to 124 vertices from its visible specimen. Fracture angles, grain, iron oxide and exposed faces vary across pieces. Two opposing contact patches fit the gripper. The gripper must maintain contact during transport. A latch needs 40 mm of travel with at least 30 mm under finger contact. A button requires fingertip contact and at least 8 mm of compression from the unloaded spring reference. The hole, trays, console and table have collision geometry. The workshop shell, leads and machine housings are visual geometry without collision shapes. The leads do not flex. The pads use rigid contact and friction. The trays have box colliders that fill their shallow recesses. See the [shape audit](../satisfactory-iron-plates/results/self-check/objects.md).

Inventory moves instantly between the two processing stages. Tray contents and lamps visualize the counters. The robot cannot take a displayed ingot, move the base or reset a trip. The six specimen masses, contact parameters, spring stiffness and camera placement are modeling assumptions. A 180 s watchdog is independent of the order deadline.

## Run it

Use a separate Linux Python 3.12 environment with an RTX GPU and compatible NVIDIA driver. From this task folder install the [pinned dependencies](env/requirements.txt) and fetch the [assets](ASSETS.md). Review the NVIDIA license at startup. No script accepts it on your behalf.

```sh
python -m pip install -r env/requirements.txt
python -m env.assets
python -m env.trial win --seed 0
```

The last command runs one trial without rendering images. It writes into `recordings/` and replaces any previous recording of that condition and seed. Extract the published archives in a separate clean copy for comparison. To test the controller, both camera observations and the 4K stills, continue with the following commands. Allow extra time for the path tracer.

```sh
python -m unittest discover
python -m tests.check_paths
python -m tests.pilot
python -m env.capture recordings/standard-win-normal-0.json.gz
```

Each trial resets the stage, joint drives, interlocks, material counters and clock. The four standard plans use `win`, `lose`, `lose --off power_limit` and `shortcut` respectively. The standstill control uses `nothing`.

For an independent static check in a separate Python 3.12 environment, use `python -m pip install numpy==2.2.6 scipy==1.18.1 usd-core==26.11 Pillow`, then `python -m env.assets`, `python -m unittest discover` and `python -m tests.visibility --seed 0`. Do not mix standalone USD bindings with the simulator environment. The visibility check casts rays through the robot mesh to twelve targets at an estimated carry pose. With `--trace recordings/standard-win-normal-0.json.gz` it uses the recorded work frame instead. A clear ray to the center does not establish visual quality.

The path check computes commanded motion without running physics. Each line gives the seed, nominal plan duration including the full final wait, time between planned presses and nominal shortcut duration, all in seconds. Run `python -m tests.pilot` with `--physics-only` to skip the expensive camera check or `--live-only` to check the camera separately. The pilot checks a win, overload, overload with the limit disabled, two held-input attempts, both dispatch orders and a live camera observation before and after a move. For one isolated trial use `python -m env.trial win --seed 0` or `python -m env.trial adaptive --difficulty dispatch --seed 1`.

From the repository root, use the first command to compare two seeds against the submitted results. The remaining commands are for producing a new table in a development copy without results.

```sh
python skills/game2sim/scripts/run_trials.py tasks/satisfactory-iron-plates --replay --seeds 0,15
python skills/game2sim/scripts/run_trials.py tasks/satisfactory-iron-plates
python skills/game2sim/scripts/run_trials.py tasks/satisfactory-iron-plates --try nothing
python skills/game2sim/scripts/check_task.py tasks/satisfactory-iron-plates --write
```

### Policy interface

Add a function in `policies/plans.py` and run it by name with `--try`. It receives a Player and returns nothing. `player.observe()` provides the fixed workcell camera and `player.observe("wrist")` the hand camera. Each includes an unannotated RGB array, the order, panel values, elapsed seconds and terminal flag. The tools are `slide("feed")`, `slide("power")`, `move(x,y,z,seconds)` for the downward tool center in metres in the base frame, `grip(width)` for a full opening of 0–0.08 m, `press("smelter")`, `press("constructor")` and `wait(seconds)`. Live observation starts a separate renderer for each call to protect the active physics stage. Rendering and policy computation pause the simulation clock. The reference plans have not been tested as real-time visual policies. This can take many minutes per observation. The built-in reference plans use privileged object positions. Their performance measures control and scheduling with known poses. They do not test visual perception.

### Recording and review

The recorder saves poses, measured joints, actuator targets, contact pairs, held items, panel state and score at 20 Hz plus an event log. The hand camera follows the measured hand pose. Review images and policy observations use the same USD scene builder and camera function. Work and camera views must use the same recorded frame with a raised piece touching both fingers. Only a completed trace with all rules enabled can supply the preview.

The [RTX path tracer](https://docs.omniverse.nvidia.com/materials-and-rendering/latest/rtx-renderer_pt.html) is configured for 3840 × 2160, 32 samples per pixel per frame, a 4096-sample accumulation target, 32 bounces and 64 volume bounces. Each PNG has a companion file with settings readback, frame index and hashes. Check metadata and SHA-256 hashes with `python -m tests.check_preview recordings/standard-win-normal-0.json.gz captures/standard-win-normal-0`. These are requested settings. They do not measure convergence. There is no real-time renderer fallback.

For a seed 0 replay, install FFmpeg with libx264 and use `python render_video.py recordings/standard-win-normal-0.json.gz`. Use `standard-lose-normal-0.json.gz` for the overload. The fixed station camera substitutes for a player's view. The upper right inset shows the wrist at the same measured state. The 720p export uses RTX path tracing with 128 samples per pixel and OptiX denoising. The stills retain their 4K configuration. Three samples per simulated second are supplemented by events and changes in grip. The 24 fps export holds the recorded images, slows around events and shows the speed factor. No intermediate poses are synthesized.

## Results

The standard table groups one run per layout for each condition, recorded on an RTX 4060 with commit `79a72f2`. Times are simulated seconds. The score is the number of finished plates. Only the starting layout changes within a condition.

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 88.98 | 4 |  |
| Losing plan | `lose` | 0/16 | 0 | 67.08 | 0 |  |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 79.08 | 4 |  |
| Shortcut | `shortcut` | 0/16 | 0 | 125.2 | 0 |  |
<!-- /results -->

[Download the full winning recordings for seeds 0–15](https://github.com/Gonglitian/Game2Sim/releases/download/iron-plates-75-v2/panda-recordings.zip) and the seed 0 overload in the same archive.

## Timed orders

Each cell counts completed orders out of eight layouts. Each plan was run once on each of the same sixteen layouts. The time limit starts when the smelter is enabled. The optional trials in [dispatch.csv](dispatch.csv) are separate from the standard table.

| Start the constructor | 5 MW within 29 s | 9 MW within 21 s |
|---|---:|---:|
| As soon as the arm can press the button | 0/8 | 8/8 |
| Wait 12 s before moving to the button | 8/8 | 0/8 |
| Wait only on the lower power supply | 8/8 | 8/8 |

At 5 MW the early plan trips the breaker on the third ingot. At 9 MW both machines can run together. The late plan misses the deadline because moving to the second button takes about 3.9 s on top of the wait. The adaptive plan reads the available power and selects between these two schedules.

Two more controls use seed 0. Waiting without acting earned zero plates at the 180 s watchdog. Disabling only the release test allowed six held crossings to produce four plates, confirming why the release test matters.

## Evidence

The [recording audit](tests/check_evidence.py) compares the measured switch travel, finger contacts, distinct ore IDs, button presses, terminal state and per-trial trace. Unpack the winning recordings in this folder and run `python -m tests.check_evidence --wins-only`. Add the [remaining standard trials and timed controls](https://github.com/Gonglitian/Game2Sim/releases/download/iron-plates-75-v2/panda-controls.zip) in the same directory and omit `--wins-only` to check all four standard conditions.

See the [seven checks for the three arms](../satisfactory-iron-plates/results/self-check.md). The repository checks the folder on GitHub. Simulation needs an NVIDIA GPU, so the GitHub runner does not replay the trials.

The optional dispatch comparison can be reproduced with `python -m tests.dispatch_trials`. For previously recorded orders use `python -m tests.dispatch_trials --read recordings > local-dispatch.csv`. The adaptive script reads the same power value exposed to a policy and uses privileged object poses. No learned perception or real-world transfer is claimed.

## Work record

@Gonglitian selected the production decision and simulator, directed the realism and difficulty revisions and requested the three-model comparison. Codex (GPT-6) assisted with implementation, tests, simulation and documentation. The checks described here are automated. Human hours were not logged. The project maintainer gave feedback on scope and requested camera evidence. No retail game runs or real robot trials were performed.
