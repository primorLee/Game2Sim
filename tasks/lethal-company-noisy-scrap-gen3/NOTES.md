# Notes for Kinova Gen3 (7 DoF)

## What was checked

[Issue 69](https://github.com/primorLee/Game2Sim/issues/69) covers one solo return. The three tasks share the same geometry, clock, detector logic, plans, gripper and seed pairs. Each runs alone. This folder's simulation snapshot is `365aadc70950` and the upstream digest is `fead4fcceb`. We cloned the result table revision `2d0c5c764906` without sharing Git objects or copying recordings. In a fresh Python 3.12.16 environment with the task requirements, the upstream replay command matched all 64 rows. The idle control ran out of time at 134 s with zero value.

All 150,979 saved states were loaded into the model again. The contact pairs matched, including multiplicities, and each concatenated event stream reproduced its trace. A separate ledger reconstructed credit from item IDs at every sample. The [private evidence set](ASSETS.md#inspect-the-evidence) includes the results and explicit body and camera poses. Saved states are 40 ms apart plus the exact terminal sample. The detector runs at 2 ms and preserves event times between samples.

The wrist controller finished 16/16 in 132.698–133.758 s, leaving a minimum of 0.242 s. The policy has five observations and incurs no inference delay. It knows the nominal stations. Always detouring at one particular yellow mechanism won only one seed in each pair. Detouring with both using the reference controller exceeded 134 s on all 16 seeds. On development seed 106 the same plan finished with the departure limit disabled.

## Body and measurements

The IK solve failed at the initial 410 mm installation height. A rigid 630 mm mount reaches the stroke with the same Panda hand. The four proximal and three wrist servos use 39 and 9 Nm limits from the manufacturer URDF. We rejected an earlier mobile-arm candidate because permission to distribute the adapted assets was unclear.

The [arm data sheet](https://www.kinovarobotics.com/uploads/Kinova_Onepager_Gen3_2026_EN.pdf#page=2) lists 2 kg full-range continuous payload and 902 mm reach. The hand subtree is 0.76 kg and the heaviest piece 0.14 kg. The horizontal offset to the pinch point is 554.5 mm, with target heights from 801.5 to 931.5 mm. The task has no floor pickup or high shelf. The 80 mm opening closes around a 50 mm part. At the supplied carry speed the measured part centers in the winning runs were 0.9304–0.9316 m high. The minimum ratio of summed normal force times the tangential friction coefficient to weight over saved, two-finger carry samples was 50.9. This is a static friction estimate for the modeled pads. It does not measure real-world slip resistance.

The table uses every 2 ms physics step of a separate win on development seed 106 (64,999 steps). Compare with the [manufacturer joint data](https://github.com/Kinovarobotics/ros_kortex/blob/c3280d8a6a6b5d96590d51538e3f265710a6c77d/kortex_description/arms/gen3/7dof/urdf/GEN3-7DOF-VISION_ARM_URDF_V12.urdf). Force limits act at the joint servos. Speeds were checked after the run. Arm links have gravity compensation. Values below are actuator effort, excluding gravity compensation. This setup is for simulation only.

| Joint | Peak speed (rad/s) | Reference speed (rad/s) | Peak effort (Nm) | Configured cap (Nm) |
|---|---:|---:|---:|---:|
| 1 | 0.4885 | 1.3960 | 15.059 | 39 |
| 2 | 0.3965 | 1.3960 | 9.433 | 39 |
| 3 | 0.2290 | 1.3960 | 6.208 | 39 |
| 4 | 1.2178 | 1.3960 | 37.452 | 39 |
| 5 | 0.2982 | 1.2210 | 3.158 | 9 |
| 6 | 0.6532 | 1.2210 | 6.279 | 9 |
| 7 | 0.5211 | 1.2210 | 4.459 | 9 |

The base bumper is 0.56 × 0.46 m. No turn is required. On the 1.27 m bypass the union of robot and load collision bounds sampled near y = 0 spanned x = -4.880 to -3.982 m, inside the structural walls at −5.10 and −3.83 m. The bypass test also sweeps the loaded body past the protruding shutoff valves. A 160-seed layout scan found a minimum slot pitch of 0.1723 m, a rack-edge margin of 0.1302 m and a conservative crossing margin of 0.1742 m. This last check is geometric. Only the evaluated seeds have full trial evidence.

The mobile base uses slides with 0.8 m/s ramps and a force limit of 210 N per axis. Peaks were 0.8195 m/s empty and 0.8199 m/s loaded on seed 106. The chassis never has to push freight. Turning, tire friction and suspension dynamics are outside this model. A pickup takes 2.30 s, a placement 2.50 s and a button stroke 1.58 s. The reference win took 129.978–130.318 simulated seconds.

## Contacts and the door

The spring button has 30 mm nominal travel. Its maximum depression in each saved winning run was 24.871–24.875 mm. A 6 mm shallower approach avoids bottoming out. An eligible stroke needs 8 mm of travel with finger contact for 30 ms. Both shutter panels must move at least 2.145 m. A stop at either entrance physically prevented sealing in separate seed 106 tests.

The robot retracts its hand, descends behind the departure bar and pushes 87 mm forward. There is no lever actuator. Departure needs a finger against the back of the bar and a hinge angle of at least 0.425 rad for 30 ms. A missed stroke retracts and allows realignment. [Push and score tests](tests/test_return.py) cover false contacts from above, broken contact, repeated deposits, all 32 possible manifests, wipeout and the status display. [Door tests](tests/test_gate.py) cover the interlock and obstructions.

The model uses texture and detail geometry over simpler colliders. With 1,024 seeded rays per tested surface (seed 695), the visible skin extended up to 0.5 mm past each cargo grip face, 0.95 mm on the button, and 12 mm on raised shutter trim. The knob had no gap on the tested faces. The patrol is a cylinder. Its bumper-height rubber ring matched within 1 mm. In all 16 losses the last preceding saved frame had positive clearance. At the first counted touch, independent circle-to-box distances measured 0.57–4.00 mm of overlap. Those numbers apply to the sampled faces and contacts only.

## Changes, failures and limits

- Early work found two scoring errors. An impulse could occur between control ticks, and the pre-integration contact list did not describe the saved pose. The simulator now detects at every physics step and recomputes after integration. Repeated deposits lose their credit on removal.
- A button press used to leave the bypass open. The two panels now move together, and blocking either one stops departure. Both the switch and the lever require physical contact. No command can set the sealed flag directly.
- An early lever path pressed the top of the bar on UR5e and a faster prototype exceeded the Gen3 joint 4 speed reference. With a rear approach and a longer sweep, the separate full-rate probes stayed within joint speed references. The Panda wrist can still reach its configured torque cap.
- A blind image check of an earlier scene identified transfers and the controls but could not name the game. The original enclosed yard became an outdoor gantry with a freighter, rails, a service plant and a dusk panorama. A tighter shadow cone and mast-mounted driver cameras improved close views. Remaining limits include hard shadow edges, faceted surfaces, a distant sky texture and some static instrument artwork. The value readout and cargo lights update from the task state. The bay overhead is a cutaway with the camera's near plane below the roof.
- The paired visual controller is hand-written and knows nominal stations. Its result does not establish that every possible controller needs audio. No policy compute time is charged. The game sources describe the mechanics, with no validation of its original distances, timing or economic difficulty. Fixed part prices and the retained-value objective model one return. The sale and profit quota are excluded.
- Human review of the scene, scope and fixed-heading simplification is open. No external reviewer has verified these results. See [README.md](README.md) for authorship and commands and [RULES.md](RULES.md) for benchmark adaptations.
