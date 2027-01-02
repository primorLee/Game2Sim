# UV crossing · Ridgeback + Kinova Gen3

[Unitree G1](../dying-light-2-uv-crossing/README.md) · [Ridgeback + Franka Panda](../dying-light-2-uv-crossing-ridgeback/README.md) · **Ridgeback + Kinova Gen3**

## Task

[Compare both hands](results/media/hand.mp4) · [Dex3-1 setup, controls and limits](HAND.md) · [64 paired results](results/dexterity.csv)

A robot crosses a rooftop at night with only 13.4 seconds of immunity and one second of health in darkness. To escape, it must press two treads, push both hinged barriers by hand and stop under control beyond 12.7 m. Stepping into a violet bay restores immunity, but the detour costs time.

[Win](results/media/win.mp4) · [G1 loss](../dying-light-2-uv-crossing/results/media/lose.mp4) · [G1 contact at ¼ speed](../dying-light-2-uv-crossing/results/media/push.mp4) · [Seed 12000](results/traces/win-12000-0.jsonl)

![Night crossing with two barriers and an off-axis UV refuge](results/media/bay.jpg)

## Environment

**Five scored sub-goals and three kinds of action.** Driving, pressing the floor with the wheels and pushing the moving face with the gripper earn credit through sustained contact, displacement and a supported stop. Striking the boom with the body before clearance fails. The three robots play alone with identical task geometry, clocks, seeds and thresholds. Each has its own controller.

The seven-axis [Gen3](https://www.kinovarobotics.com/product/gen3-robots) on a [Clearpath Ridgeback](https://clearpathrobotics.com/ridgeback-indoor-robot-platform/) uses a two-finger Franka Hand. Wheel torques propel a free chassis with rolling contacts. The mount, hand coupling and motor gains are simulation choices. Isaac Sim 4.5.0 advances CPU PhysX TGS at 500 Hz.

Replace `agent(observe, body, beacons)` in [demo.py](demo.py). `observe()` returns 640×360 wrist RGB, the goal, odometry, joint angles, support loads, hand force, time and game meters. The public map gives the UV disk, barrier positions and landing. Send one 20 ms `body.command(vx, vy, yaw_rate)` at a time. Latch `body.arm((x,y,z))` and `body.grip(width)` in metres, then drive or `wait(seconds)`. Only simulated actions advance the clock. Batch scripts in [plans.py](policies/plans.py) use `body.read()` and the map without RGB. Add a function of two arguments and run `--try my_plan --seeds 0`. [API and units](NOTES.md#controller-and-state)

[Arm mounting plate](results/media/mount.jpg) · [Whole vehicle](results/media/robot.jpg) · [Fit across 18 recordings](NOTES.md#arm-attachment)

## Run it

Install [Isaac Sim 4.5.0 standalone](https://docs.isaacsim.omniverse.nvidia.com/4.5.0/installation/install_workstation.html) on Linux x86-64 and complete NVIDIA’s setup under your own license. Set `ISAAC_ROOT` to the directory with `python.sh`. From the repository root on a writable volume, use its Python 3.10 for simulation. The separate `python` below is CPython with NumPy for audits. A warm Intel Xeon Platinum 8358P ran the headless CPU PhysX trials. RGB used a GeForce RTX 4090 with driver 570.133.07. This separate Isaac installation is why `on_github` is null.

```bash
T=tasks/dying-light-2-uv-crossing-gen3
S=skills/game2sim/scripts
I="$ISAAC_ROOT/python.sh"
python "$S/check_task.py" "$T" --strict
(cd "$T" && python -S -m unittest discover -s tests -t .)
python "$T/audit.py"
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay --only win --seeds 12000
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay --seeds 12000
"$I" "$PWD/$S/run_trials.py" "$PWD/$T" --replay
"$I" "$PWD/$T/demo.py" --seed 12000 --out "$PWD/$T/rendered/live"
```

The first replay runs the win. The second also runs the loss, the same loss with the tested rule off, and the shortcut. The third covers all 16 seeds. The last command needs RTX and Pillow. See [recording and negative controls](NOTES.md) and [assets and licenses](ASSETS.md).

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 21.19 | 4.08 | 100 |
| Losing plan | `lose` | 0/16 | 16 | 14.4 | 0 | 60 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 20.69 | 13.4 | 100 |
| Shortcut | `shortcut` | 0/16 | 0 | 22.85 | 2.41 | 60 |
<!-- /results -->

[Trials](results/trials.csv) · [Full recording for each seed](results/states/) · [Event logs](results/traces/) · [Audit](results/audit.json) · [Controls](results/robustness.csv) · [Rule comparison](RULES.md#kept-changed-left-out) · [Self-review](../dying-light-2-uv-crossing/REVIEW.md) · [Resistance](results/response.csv) · [Capacity experiment](results/choice.csv)

The matched plans differ only in the lateral waypoint. The straight route runs out of health at 14.40 s. Removing darkness decay rescues the identical physical prefix on every seed. The shortcut skips the second plate. Waiving only that requirement rescues it. The game quantity in the table is remaining immunity in seconds. The 100-point scale is local to this course.

The separate capacity experiment asks whether a direct sprint can get home sooner when the player starts with more immunity. See [the comparison](../dying-light-2-uv-crossing/REVIEW.md) for all three bodies. It does not enter the four-condition table.

**Limits.** The route adapts the night rule of *Dying Light 2 Stay Human* to an original roof. Odometry and the marker map are ideal. Fixtures are rigid and cannot fracture. The skyline and lamp housings are scenery. UV uses a geometric disk independent of lamp brightness. The rolling contacts approximate Mecanum rollers. Tire compliance and individual roller impacts are omitted. We have no original-game run, independent hardware reproduction, learned high-level policy or real-robot test.

[Seven-item self-check for all three robots](../dying-light-2-uv-crossing/results/self-check.md). The treads, hinges and moving panels carry loads. Lamp housings, painted markings and some rail detail have no separate collision geometry. Two independent models have yet to play this task. The experiment isolates one game decision in a custom round. See items 4, 5 and 6 for the remaining gaps.

## Work record

@Diffire selected the route question and asked for a moving arm, physical resistance and a comparison across embodiments. An OpenAI Codex assistant implemented the simulator, controls, original visuals, tests and write-up, and ran the trials. The project owner requested 6.3 Astra. The client setting is self-reported, without an independently recorded build ID. The owner estimated about two human hours for the initial two tasks combined. Later revision time was not tracked. No project-team implementation assistance was used.
