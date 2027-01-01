# UV crossing · When is a detour worth taking?

## Task

A free-standing Unitree G1 must step on two tread plates, push two barriers with its left hand and come to a supported stop 12.7 m down a rooftop. It has 13.4 seconds of immunity and one second of health in darkness. Will a detour to the violet bay buy more time than it costs?

[Both hand contacts at ¼ speed](results/media/push.mp4) · [Detour](results/media/win.mp4) · [Straight route](results/media/lose.mp4) · [Seed 0 events](results/traces/win-0-0.jsonl) · [Rules and changes](RULES.md)

![The G1 reaches the UV bay between the two barriers](results/media/beacon.jpg)

## Environment

- **Five scored sub-goals, three kinds of action.** Walking to the landing, foot presses and hand pushes earn credit from the measured state. A drive through a barrier with the torso fails. The route choice adapts the night immunity mechanic in *Dying Light 2 Stay Human* to an original maintenance deck.
- **Robot.** One floating-base Unitree G1, 29 body joints and two seven-joint Dex3-1 hands. The [fixed Unitree gait](ASSETS.md#fixed-controller) takes velocity requests at 50 Hz. A separate arm controller blends joint targets. Torque limits, contacts and balance run at 500 Hz in Isaac Sim 4.5.0 CPU PhysX. The locomotion network has no map, game clock or route input.
- **Try a policy.** Replace `agent(observe, body, beacons)` in [demo.py](demo.py). `observe()` gives a current 640×360 head RGB image, the goal, odometry, joint positions, foot loads, hand force, reach, time, UV status, reserve and health. The public map gives UV centre and radius, the gates' x coordinates and the landing. Send `body.command(vx, vy, yaw_rate, seconds)` and set `body.arm(seven_angles, weight)`. Use `curl` to pose the hands or `wait` to stand. Return to end an unfinished trial. [Limits and units](NOTES.md#controller-and-state)
- **Batch interface.** Add `def my_plan(body, beacons)` in [plans.py](policies/plans.py) and pass `--try my_plan --seeds 0` to the runner below. Use `body.read()` for feedback. `pass_x` and `guide` compose walking and reaching primitives. The batch plans use the map and proprioception, without pixels. Only the online client adds RGB.

## Run it

Use the [Isaac Sim 4.5 standalone distribution](https://docs.isaacsim.omniverse.nvidia.com/4.5.0/installation/install_workstation.html) on Linux. We used Linux x86-64, the bundled Python 3.10 and CPU PhysX. For RGB we used a GeForce RTX 4090 (24 GB) and driver 570.133.07. Complete NVIDIA's first-run setup under your own license. Start at the Game2Sim repository root and set `ISAAC_ROOT` to the directory containing `python.sh`. Use a writable data volume for the checkout and caches.

```bash
T=tasks/dying-light-2-uv-crossing
S=skills/game2sim/scripts
I="$ISAAC_ROOT/python.sh"
python "$S/check_task.py" "$T" --strict
(cd "$T" && python -S -m unittest discover -s tests -t .)
python "$T/audit.py"    # needs NumPy, no simulator
python "$T/prepare.py"
"$I" -m pip install --no-deps --target "$PWD/$T/downloads/runtime" onnxruntime==1.22.0
export PYTHONPATH="$PWD/$T/downloads/runtime${PYTHONPATH:+:$PYTHONPATH}"
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay --only win --seeds 0
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay --seeds 0
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --try nothing --seeds 0
```

Each trial creates a fresh stage. The numerical runner loads PhysX without rendering. The RGB client needs RTX hardware. We set `on_github` to null because a reviewer needs a separately installed Isaac Sim distribution. The second replay covers all four conditions. Run `"$I" "$PWD/$T/demo.py" --out "$PWD/$T/rendered/live"` for an online RGB client. See [replay, controls and limitations](NOTES.md) for the full schedule, and [asset provenance](ASSETS.md) for dependencies.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 24.07 | 2.44 | 100 |
| Losing plan | `lose` | 0/16 | 16 | 14.4 | 0 | 41.25 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 23.61 | 13.4 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 25.53 | 0.99 | 60 |
<!-- /results -->

[64 official trials](results/trials.csv) · [A full recording for every seed](results/states/) · [Recording audit](results/audit.json) · [Contact controls](results/response.csv) · [Additional runs](results/robustness.csv) · [Balance test](results/stress.json)

The plans differ in one lateral waypoint. Both use the same dwell and hand routine. The direct route exhausts health at 14.40 s. Disabling `dark_decay` rescues every loss with the same physical trajectory up to failure. Skipping the second plate fails 16/16, and waiving that requirement alone recovers 16/16. The source column reports remaining immunity in seconds. Only simulated actions advance the clock. Policy computation and rendering take no game time.

In 32 nominal pushes, removing collisions on just the gate being tested while replaying identical motor targets increased forward speed by a median 0.070 m/s over 40–140 ms after contact. All 16 torso-first attempts failed. [Method and mass sweep](NOTES.md#what-slows-the-robot-down) · [Time series](results/response_samples.csv) · [Hand close-up](results/media/push.jpg)

**Seeds.** We reserved 0–399 for development, including the 16 declared comparison seeds. There was no task training. The unused training range is 1024–4095. Keep 400–463 and 4096–4159 for evaluation. The held-out 400–463 runs finished 64/64. On seeds 4096–4159 the same policy completed both the original and reflected routes on all 64 maps. Four official wins had later right-arm contact after a successful left-hand push. We report those and 37 more in the 352 extra runs in [NOTES.md](NOTES.md#results-and-development-failures). The [512-layout scan](results/layouts.csv) is geometric. The 64 official recordings repeated byte for byte on the same machine.

**Scope.** Odometry and the map are ideal. Treads, gate faces and hinges move under contact. The metal cannot bend, the city is scenery, and the UV area is a geometric rule independent of rendered brightness. No original-game run, outside reproduction, learned route policy or hardware validation is claimed.

## Work record

@Diffire specified the whole-body task, requested hand contact and a measured resistance test, and defined the benchmark requirements. An AI coding assistant implemented the simulation, original scene, controllers and tests, ran the experiments and prepared the analysis and documentation. The human estimate is about two hours across this and the companion Panda task combined, with no separate per-task log. No core-team assistance was used. [Development notes](NOTES.md) record negative results and remaining checks.
