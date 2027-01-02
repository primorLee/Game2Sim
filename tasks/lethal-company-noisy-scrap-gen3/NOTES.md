# Notes for Kinova Gen3 (7 DoF)

## What was checked

[Issue 69](https://github.com/primorLee/Game2Sim/issues/69) covers one solo return. The three tasks share the same geometry, clock, detector logic, plans, gripper and seed pairs. Each runs alone. This folder's code was frozen at `21c90fb`, with task digest `bddf093855`. Table commit `a3b58c90b0` was cloned without object sharing. With only the pinned task requirements in a new Python 3.12.16 environment, the upstream replay script matched all 64 rows, including the start, ending, scores, timeouts, prohibited actions and simulated seconds. A separate idle policy timed out at 134 s with zero cargo.

In a second pass, each of the 151,075 stored states was loaded into the appropriate model and forwarded again. Contact pairs, including their multiplicities, matched every frame. Concatenating each file's events reproduced its trace. The [versioned archive](https://github.com/MichaelCao0/Game2Sim/releases/download/issue69-data-v1/gen3-data.zip) includes those results and explicit camera and body poses. The recorded 25 Hz stream is coarser than the 500 Hz contact checks. Terminal samples and event times preserve short contacts.

## Body and measurements

The IK solve failed at the initial 410 mm installation height. A rigid 630 mm mount reaches the stroke with the same Panda hand. The four proximal and three wrist servos use 39 and 9 Nm limits from the manufacturer URDF. We rejected an earlier mobile-arm candidate because permission to distribute the adapted assets was unclear.

The [arm data sheet](https://www.kinovarobotics.com/uploads/Kinova_Onepager_Gen3_2026_EN.pdf#page=2) lists 2 kg full-range continuous payload and 902 mm reach. The hand subtree is 0.76 kg and the heaviest piece 0.14 kg. The horizontal offset to the pinch point is 554.5 mm, with target heights from 801.5 to 931.5 mm. The task has no floor pickup or high shelf. The 80 mm opening closes around a 50 mm part. At the supplied carry speed the measured part centers in the winning runs were 0.9304–0.9316 m high. The minimum ratio of summed normal force times the tangential friction coefficient to weight over saved, two-finger carry samples was 50.9. This is a static friction estimate for the modeled pads. It does not measure real-world slip resistance.

The table uses every 2 ms physics step of a separate win on development seed 106 (65,039 steps). Compare with the [manufacturer joint data](https://github.com/Kinovarobotics/ros_kortex/blob/c3280d8a6a6b5d96590d51538e3f265710a6c77d/kortex_description/arms/gen3/7dof/urdf/GEN3-7DOF-VISION_ARM_URDF_V12.urdf). Force limits act at the joint servos. Speeds were checked after the run. Arm links have gravity compensation. Values below are actuator effort, excluding gravity compensation. This setup is for simulation only.

| Joint | Peak speed (rad/s) | Reference speed (rad/s) | Peak effort (Nm) | Configured cap (Nm) |
|---|---:|---:|---:|---:|
| 1 | 0.1306 | 1.3960 | 7.312 | 39 |
| 2 | 0.3965 | 1.3960 | 11.177 | 39 |
| 3 | 0.2140 | 1.3960 | 7.194 | 39 |
| 4 | 0.6351 | 1.3960 | 24.489 | 39 |
| 5 | 0.2982 | 1.2210 | 4.705 | 9 |
| 6 | 0.5574 | 1.2210 | 8.129 | 9 |
| 7 | 0.2738 | 1.2210 | 2.455 | 9 |

The base bumper is 0.56 × 0.46 m. No turn is required. On the 1.27 m bypass the union of robot and load collision bounds sampled near y = 0 spanned x = -4.880 to -3.982 m, inside the structural walls at −5.10 and −3.83 m. The bypass test also sweeps the loaded body past the protruding shutoff valves. A 160-seed layout scan found a minimum slot pitch of 0.1723 m, a rack-edge margin of 0.1302 m and a conservative crossing margin of 0.1742 m. This last check is geometric. Only the evaluated seeds have full trial evidence.

With no wheel or suspension dynamics, slide actuators track 0.8 m/s ramps and saturate at ±210 N per axis. Measured peaks were 0.8195 m/s empty and 0.8199 m/s loaded on seed 106. Speed can overshoot the target briefly. No freight is pushed by the chassis. A pickup takes 2.30 s, a placement 2.50 s and a button stroke 1.58 s. The winning controller took 130.058–130.398 simulated seconds.

## Contacts and the door

The button checks both finger contact and stroke. Its nominal travel is 30 mm. Peak displacement in the winning recordings was 30.429–30.440 mm. MuJoCo uses soft joint limits, so a small excursion beyond the nominal stroke is possible. The switch threshold is 8 mm for 30 ms. The two-sided shutter must reach 2.145 m before the pull. The lever detector needs both fingers on the knob at 65 mm. The implementation checks the integrated pose before scoring. [Gate regressions](tests/test_gate.py) cover early and broken strokes, rearming, missing cargo, the deadline and blocked panels.

The model uses texture and detail geometry over simpler colliders. With 1,024 seeded rays per tested surface (seed 695), the visible skin extended up to 0.5 mm past each cargo grip face, 0.95 mm on the button, and 12 mm on raised shutter trim. The knob had no gap on the tested faces. The patrol is a cylinder. Its bumper-height rubber ring matched within 1 mm. In all 16 losses the last preceding saved frame had positive clearance. At the first counted touch, independent circle-to-box distances measured 0.57–4.00 mm of overlap. Those numbers apply to the sampled faces and contacts only.

## Changes, failures and limits

- Early work found two scoring errors. An impulse could occur between control ticks, and the pre-integration contact list did not describe the saved pose. The simulator now detects at every physics step and recomputes after integration. Repeated deposits lose their credit on removal.
- A button press used to leave the bypass open. The two panels now move together, and blocking either one stops departure. The switch and handle need physical contact. No command can set the sealed flag directly.
- A blind image check identified transfers and the controls but could not name the game. The original enclosed yard became an outdoor gantry with a freighter, rails, a service plant and a dusk panorama. A tighter shadow cone and mast-mounted driver cameras improved close views. Remaining limits include hard shadow edges, faceted surfaces, a distant sky texture and illustrative instrument screens. The bay overhead is a cutaway with the camera's near plane below the roof.
- The paired visual controller is hand-written and knows nominal stations. Its result does not establish that every possible controller needs audio. No policy compute time is charged. The game sources describe the mechanics, with no validation of its original distances, timing or economic difficulty.
- Human review of the scene, scope and fixed-heading simplification is open. No external reviewer has verified these results. See [README.md](README.md) for authorship and commands and [RULES.md](RULES.md) for benchmark adaptations.
