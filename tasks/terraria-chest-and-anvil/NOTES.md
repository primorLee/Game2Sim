# Notes for Hello Robot Stretch 3

## The brief

Convert one finite Terraria crafting order into a physical, testable choice between bars. Preserve the permissive Chest recipe and the strict anvil recipes. The revision adds two different robot models, three contact operations beyond grasp and release, a live policy camera, complete scored films and reproducible evidence. Scope and publication were approved by ZSHYC. This is a scripted feasibility demonstration in simulation.

## Measurements of the robot

The [capacity check](results/stand.json) uses a 200 g gauge block, a worktop cleared of stock and the same rail and spring. [The instrumented win](results/motion.json) uses seed 0, all fixtures and the actual loads. The stand is an independent validation of the final controller. It does not count as another task trial.

| Measure | Value | Compared with |
|---|---|---|
| Grip | Minimum estimated friction capacity / weight 7.13× across 3493 loaded samples. Total pad normal force 4.54–19.27 N | 2× screening threshold. The estimate sums the two sides' measured normal forces times the smaller tangential friction coefficient at each contact, divided by supported mass × 9.81 |
| Payload | 103–190 g on the reference run | 2 kg recommended maximum |
| Sliding | Test block moved 153 mm. Median and peak summed contact normals 4.53 and 34.11 N. The task feed peaked at 5.45 N | The stand uses a higher-friction block. The hand pushes using the telescoping arm. The wheels reposition the body. A contact peak includes impact response and cannot be interpreted as a continuous push rating |
| Reach | Fingertip midpoint z 0.386–0.875 m. Maximum commanded extension 0.491 m. | Worktop at 0.714 m. No floor pickup or overhead shelf is required. Extension range 0–0.52 m. |
| Grip opening | 76.9–79.1 mm measured between projected pad faces while reaching | 48–56 mm across the gripping surfaces. The anvil is picked at its face |
| Loaded width | Conservative peak x span 0.403 m including carried item | No door or turn. The clear aisle runs parallel to a 1.42 m worktop |
| Speed | Peak tool speed 0.346 m/s outside transfer and 0.282 m/s carrying. Peak base speed along the bench 0.134 m/s. | Wheel commands bounded at 6 rad/s. Tool speed includes simultaneous lift, extension and base motion |
| Time for individual operations | Median closure 0.61 s, release 0.63 s, drawer stroke 2.1 s, feed stroke 2.6 s, press 1.15 s | Stroke times exclude approach. A complete successful reference took 302.4 s on the seed shown |

[measure.py](measure.py) reads contact forces using `mj_contactForce` every other control step during actual motion. The reported span is a projected geometry bounding box. A loaded interval runs from verified lift through horizontal transit. Contact before lift and during set-down is excluded from the friction margin. Peak arm signals in the JSON are sampled at 100 Hz in model order. The grip ratio estimates capacity under the model's contact assumptions. It does not measure slip resistance in a physical experiment. The separate [stand test](bench_check.py) measures at 100 Hz.

[The Stretch 3 guide](https://docs-arch.hello-robot.com/0.3/hardware/hardware_guide_stretch_3/) gives a 0.52 m extension and 2 kg recommended maximum payload. The bounds below are those of the Menagerie actuators. Their internal actuator forces include the simulator's transmissions.

## What can be controlled

Send the full vector in actuator order. The model clips finite commands to its bounds. The public step is 0.01 s at 100 Hz. The solver uses five 0.002 s implicitfast steps per call. These are the simulator's command ranges, not suggested commands for hardware.

| Index | Actuator | Unit | Minimum | Maximum |
|---|---|---|---:|---:|
| 0 | `left_wheel_vel` | rad/s | -6 | 6 |
| 1 | `right_wheel_vel` | rad/s | -6 | 6 |
| 2 | `lift` | m | 0 | 1.1 |
| 3 | `arm` | m | 0 | 0.52 |
| 4 | `wrist_yaw` | rad | -1.39 | 4.42 |
| 5 | `wrist_pitch` | rad | -1.57 | 0.56 |
| 6 | `wrist_roll` | rad | -3.14 | 3.14 |
| 7 | `gripper` | m | -0.02 | 0.04 |
| 8 | `head_pan` | rad | -4.04 | 1.73 |
| 9 | `head_tilt` | rad | -1.53 | 0.79 |

Set the mobile starting pose and physics options. Retain the wheel joints, telescoping transmission, published fingers and camera mounts. [Adapter](env/pipeline/hardware.py) and [motion skills](env/pipeline/drive.py). The controller uses the published compliant finger linkage and slide actuator. The gripper command is not the fingertip separation. Ground, bench and manipulable objects use contact geoms. The visible surface detail can extend past simplified contact volumes. The original robot model's internal collision exclusions are retained.

## Done

- [The complete policy](policies/plans.py) runs on the same order, scene and start seeds as its two siblings. Only the robot, mounting, cameras and low-level motion differ.
- [Camera validation](results/cameras.json) compares real calls to `Player.sensors` with the same renderer reading the saved poses at 24 instants in the win. The worst per-frame mean absolute channel error on 0–255 was 0.4799 at the wrist and 0.5025 in the overview. The HUD and events must match exactly.
- [Results](README.md#results) and [evidence](EVIDENCE.md) cover the positive, negative and counterfactual tests. See [the pipeline](PIPELINE.md) to repeat them.

## Open

- A learned or image-only controller has not been evaluated. The reference receives exact object poses. No physical hardware was operated.
- A tray of three ore pieces is handled as one rigid stack. The material transition is discrete. The stepped crafting order and 3D camera change the presentation of a sandbox game.
- RGB sampling and CPU simulation are synchronous. There is no fixed wall-clock frame rate guarantee. A different graphics driver can change individual pixels.

## Failed, and why

Early releases at the back of the bench sometimes tipped a smelted bar. Reducing the Stretch release height by 4 mm and giving the descent 2.03 s improved settling. A clearance probe caught the furnace arch near a wood pickup. Moving it back 45 mm removed the interference. Later checks corrected a color cue for delivery and replaced internal item labels with material counts. A picture-only review also flagged similar-looking ore lots. The final lots have different size profiles and mineral faces. Earlier smoke tests and development renders are separate from the frozen table.
