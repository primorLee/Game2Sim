# Notes for UFACTORY xArm7

## The brief

Convert one finite Terraria crafting order into a physical, testable choice between bars. Preserve the permissive Chest recipe and the strict anvil recipes. The revision adds two different robot models, three contact operations beyond grasp and release, a live policy camera, complete scored films and reproducible evidence. Scope and publication were approved by ZSHYC. This is a scripted feasibility demonstration in simulation.

## Measurements of the robot

The [capacity check](results/stand.json) uses a 200 g gauge block, a worktop cleared of stock and the same rail and spring. [The instrumented win](results/motion.json) uses seed 0, all fixtures and the actual loads. The stand is an independent validation of the final controller. It does not count as another task trial.

| Measure | Value | Compared with |
|---|---|---|
| Grip | Minimum estimated friction capacity / weight 36.17× across 1490 loaded samples. Total pad normal force 46.31–52.13 N | 2× screening threshold. The estimate sums the two sides' measured normal forces times the smaller tangential friction coefficient at each contact, divided by supported mass × 9.81 |
| Payload | 103–190 g on the reference run | 3.5 kg nominal payload |
| Sliding | Test block moved 175 mm. Median and peak summed contact normals 9.44 and 105.97 N. The task feed peaked at 9.07 N | The stand uses a higher-friction block. The arm does the pushing. No base motor is fitted. A contact peak includes impact response and cannot be interpreted as a continuous push rating |
| Reach | Fingertip midpoint z 0.739–0.878 m. Maximum horizontal tool distance 0.637 m from the mount. Link 7 reaches 0.714 m in 3D from the mount. | Worktop at 0.714 m. No floor pickup or overhead shelf is required. Compare the horizontal distance with 0.700 m nominal reach. |
| Grip opening | 78.7–83.4 mm measured between projected pad faces while reaching | 48–56 mm across the gripping surfaces. The anvil is picked at its face |
| Loaded width | Conservative peak x span 0.636 m including carried item | No door or turn. The clear aisle runs parallel to a 1.42 m worktop |
| Speed | Peak tool speed 0.447 m/s outside transfer and 0.442 m/s carrying. The base is fixed. | 1 m/s nominal maximum |
| Time for individual operations | Median closure 0.99 s, release 0.97 s, drawer stroke 2.1 s, feed stroke 2.6 s, press 1.15 s | Stroke times exclude approach. A complete successful reference took 178.05 s on the seed shown |

[measure.py](measure.py) reads contact forces using `mj_contactForce` every other control step during actual motion. The reported span is a projected geometry bounding box. A loaded interval runs from verified lift through horizontal transit. Contact before lift and during set-down is excluded from the friction margin. Peak arm signals in the JSON are sampled at 100 Hz in model order. The grip ratio estimates capacity under the model's contact assumptions. It does not measure slip resistance in a physical experiment. The separate [stand test](bench_check.py) measures at 100 Hz.

The [xArm series specifications](https://www.ufactory.cc/products/ufactory-xarm-series) and [xArm manual](https://www.ufactory.cc/wp-content/uploads/2023/05/xArm-User-Manual-V2.0.0.pdf) give a 3.5 kg payload, nominal 700 mm reach and 1 m/s maximum tool speed. The reaching comparison uses horizontal displacement from the mount. A spatial distance to link 7 includes shoulder height. Peak observed arm-joint speed was 1.474 rad/s.

## What can be controlled

Send the full vector in actuator order. The model clips finite commands to its bounds. The public step is 0.01 s at 100 Hz. The solver uses five 0.002 s implicitfast steps per call. These are the simulator's command ranges, not suggested commands for hardware.

| Index | Actuator | Unit | Minimum | Maximum |
|---|---|---|---:|---:|
| 0 | `act1` | rad | -6.28319 | 6.28319 |
| 1 | `act2` | rad | -2.059 | 2.0944 |
| 2 | `act3` | rad | -6.28319 | 6.28319 |
| 3 | `act4` | rad | -0.19198 | 3.927 |
| 4 | `act5` | rad | -6.28319 | 6.28319 |
| 5 | `act6` | rad | -1.69297 | 3.14159 |
| 6 | `act7` | rad | -6.28319 | 6.28319 |
| 7 | `gripper` | model units | 0 | 255 |

Mount on a rigid pedestal. Add virtual cameras and tune gripper compliance, force limits and pads. [Adapter](env/pipeline/hardware.py) and [motion skills](env/pipeline/drive.py). The gripper actuator has a ±2.2 force bound before transmission. Finger linkage friction loss is 0.015. Larger commands close the hand. Ground, bench and manipulable objects use contact geoms. The visible surface detail can extend past simplified contact volumes. The original robot model's internal collision exclusions are retained.

## Done

- [The complete policy](policies/plans.py) runs on the same order, scene and start seeds as its two siblings. Only the robot, mounting, cameras and low-level motion differ.
- [Camera validation](results/cameras.json) compares real calls to `Player.sensors` with the same renderer reading the saved poses at 24 instants in the win. The worst per-frame mean absolute channel error on 0–255 was 0.6408 at the wrist and 0.5402 in the overview. The HUD and events must match exactly.
- [Results](README.md#results) and [evidence](EVIDENCE.md) cover the positive, negative and counterfactual tests. See [the pipeline](PIPELINE.md) to repeat them.

## Open

- A learned or image-only controller has not been evaluated. The reference receives exact object poses. No physical hardware was operated.
- A tray of three ore pieces is handled as one rigid stack. The material transition is discrete. The stepped crafting order and 3D camera change the presentation of a sandbox game.
- RGB sampling and CPU simulation are synchronous. There is no fixed wall-clock frame rate guarantee. A different graphics driver can change individual pixels.

## Failed, and why

Early releases at the back of the bench sometimes tipped a smelted bar. Reducing the Stretch release height by 4 mm and giving the descent 2.03 s improved settling. A clearance probe caught the furnace arch near a wood pickup. Moving it back 45 mm removed the interference. Later checks corrected a color cue for delivery and replaced internal item labels with material counts. A picture-only review also flagged similar-looking ore lots. The final lots have different size profiles and mineral faces. Earlier smoke tests and development renders are separate from the frozen table.
