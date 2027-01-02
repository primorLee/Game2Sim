# Order 5 · Rare Metal Delivery with Fourier GR-1

Fourier GR-1 carries six metal cases from a waystation to the distribution center west of Capital Knot City. The robot must unload all six with surviving contents and then connect the center. A scanner pursues the cargo, rough ground shakes the stack, and a river interrupts the route.

[Proposal #28](https://github.com/primorLee/Game2Sim/issues/28) · [Rules, sources and adaptation table](RULES.md) · [Assets](ASSETS.md) · [Experiments](NOTES.md) · [Review](../death-stranding-g1-ridge/results/self-check.md)

## Task

V8.1 changes the proposal from five deliveries to one six-case order. This revision still needs review. Companion folders cover [G1](../death-stranding-g1-ridge), [GR-1](../death-stranding-gr1-ridge) and [G2](../death-stranding-g2-ridge).

One continuous order has six scored receipts at one terminal. **Three kinds of action** besides picking and placing are loaded walking, pushing hinged objects with a hand, and depressing a spring-loaded switch. Opening the rail and deploying the ladder count together. Each requires hand contact. The crossing also requires contact with the deck. The two switch presses authorize unloading and link the network. Loading requires four finger pads on two hands for 200 ms before a latch may engage.

The reference plan uses an idealized numeric survey of the next section. It avoids alerts, slows near the sound-sensitive tracker, chooses the bank with a ladder and increases speed during pursuit. The losing plan ignores the patrol alert. The shortcut omits authorization. With interception disabled the same tracker still moves and detects the carrier. See [plans](policies/plans.py) and [events](env/sim.py).

## Environment

MuJoCo 3.5.0 advances physics every 2 ms. A 50 Hz controller commands the free base through contacts. Twelve leg joints alternate support on rectangular sole contacts. The feet follow a 0.46 s gait with up to 86 mm clearance using numerical inverse kinematics. A bounded ideal attitude controller applies up to 180 N m per axis to the torso. It supplies no force along any translation axis. Balance is assisted. This does not establish independent dynamic balance or the energy cost of unassisted walking.

Both arms have seven driven joints each. Both simulated Dex3-1 hands have seven actuated joints each. [Sampled palm paths](env/poses.json) are specific to the robot. Link inertia and collision shapes are simplified. The powered rack can swing. Five cases start restrained and the sixth starts on a narrow table. Each 1.8 kg case is held by a rack restraint. A sustained overload can release it. The loaded batch weighs 10.8 kg, scaled down from 30 kg. A powered carriage lowers each case onto the belt. The operator does not get credit for a manual hand placement at the receiver. Packaging damage is numerical. Both trackers, nearby basalt, tower and station structures have contact shapes. Water, vegetation, precipitation, distant scenery and cosmetic details remain visual effects. The robot meshes have simplified collision proxies. The Dex3-1 mounts are simulated adaptations.

During loading both hands approach open, curl against the sidewalls and lift before the rack engages. The trace records actual knuckle angles and supporting contacts in `two_hand_lift`. See the [source model comparison and grip checks](../death-stranding-g1-ridge/results/self-check/body.md).

## Run it

From this task directory on Linux with Python 3.12, run the commands below. CPU trials need no renderer or GPU.

```bash
python -m pip install -r env/requirements.txt
python env/fetch.py
python -m unittest discover
python ../../skills/game2sim/scripts/run_trials.py . --replay --only win --seeds 0
python ../../skills/game2sim/scripts/run_trials.py . --replay
python ../../skills/game2sim/scripts/check_task.py . --strict
```

From a model policy call `load()`, then `survey()`, `cross(lane, survey, speed)` and `dock()` for each of five legs. Choose lane 0, 1 or 2 from left to right. The survey reports grade in percent, alerts, roughness, bank angle, lateral offset and crest position. At the destination call `confirm()`, six calls to `collect()`, then `connect()`. Check `done` after each action and stop immediately if true. A cargo lock allows 1.5 s to evade. Set `dodge` in `cross` to 1 for left or −1 for right, or leave it at zero. The lane offset accepts ±0.16 m. Stale or inconsistent survey data is rejected. Pass the policy to `env.sim.play(policy, seed)`. Each run writes a state log in `recordings/v8.1-rtx/`.

## Isaac Sim cameras and films

Use Isaac Sim 4.5 on an RTX host. Its bundled Python runs separately from MuJoCo. Two sensor tests require a running worker. In one terminal run the first command, then the next two in another terminal sharing that directory. Use an empty private queue and one worker. Stop it with `touch "$RIDGE_RTX/stop"`.

```bash
"$ISAAC_SIM_PATH/python.sh" env/isaac.py --serve "$PWD/recordings/queue"
export RIDGE_RTX="$PWD/recordings/queue"
python -m unittest tests.test_reset.Physics
```

`inspect()` looks down at the dispatch table and `scan()` looks forward. `observe()` adds terrain estimates, cargo condition, position in the order, time, points, tilt, trim, bridge and tracker state. RGB is 640 × 360. Registered axial depth is in meters, clipped to 0.02–360 m, with focal length, rotation and origin. The reference planner uses survey values directly. These results do not measure a vision policy.

To make a 720p film, replay the desired trial first. Repeat with `P=lose` for interception. The exporter verifies the event list against the committed trace. The two Isaac commands can run on a second machine with this folder and the exported take. Return the JPEG frames to the same take before encoding. FFmpeg, libx264 and DejaVu fonts are required.

```bash
P=win
D="$PWD/recordings/take-$P"
python film.py export "$D" --plan "$P"
python camera_views.py export "$D" "$P" 0
"$ISAAC_SIM_PATH/python.sh" env/isaac.py "$D"
"$ISAAC_SIM_PATH/python.sh" camera_views.py render "$D"
python film.py encode "$D" --plan "$P"
```

[Isaac Sim RTX](env/isaac.py) draws every scene view using the same geometry, light and materials. The [exporter](env/export.py) passes positions and calibrated cameras without another physics step. The film adds a timestamped onboard sample every five video frames and a HUD from the same log. The display gives remaining time, cases, scaled Likes, damage, action, playback speed and the final result. The simulator runs offline. Frame rate in the file does not measure real-time control.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 124.84 | 6 | 93.43 |
| Losing plan | `lose` | 0/16 | 0 | 30.84 | 0 | 0 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 126.47 | 6 | 94.56 |
| Shortcut | `shortcut` | 0/16 | 0 | 93.1 | 0 | 0 |
<!-- /results -->

See [fresh layouts and authorization test](results/extra.csv), [mechanism probes](results/probes.csv) and [layout scan](results/layouts.csv). Formal seeds 0–15 overlap development. The separate validation set uses 11800–11815. No physical robot, learned controller or retail grading comparison was tested. See the [win](https://github.com/liu-ming-hua/Game2Sim/releases/download/ridge-v8.1/gr1-win-0.mp4), [loss](https://github.com/liu-ming-hua/Game2Sim/releases/download/ridge-v8.1/gr1-lose-0.mp4) and [recordings](https://github.com/liu-ming-hua/Game2Sim/releases/tag/ridge-v8.1).

The automated plan checks pass. The [physical inventory and model runs](../death-stranding-g1-ridge/results/self-check.md) describe contact and material approximations, the zero-score policies, and how the simulation differs from the game.

## Work record

[liu-ming-hua](https://github.com/liu-ming-hua) chose the robot task, provided compute, reviewed earlier iterations and checked the revised robot appearance. Codex assisted with implementation, experiments and media checks. Human time was not logged.
