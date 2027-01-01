# Smithy implementation notes

## Brief

[Proposal #95](https://github.com/primorLee/Game2Sim/issues/95) tests whether an apparently harmless expenditure rules out a later recipe. One Stretch 3 has nine ore, two Fe bars, two Pb bars and eight wood. Three smelts bring the metal supply to five Fe and two Pb. The robot must make a chest first, then produce an anvil and deliver both. Choosing Fe1 instead of Pb2 for the chest is the single change in the losing script.

## What changed during development

The early scene preview began after smelting and demonstrated one lead transfer. It could not establish whether a policy could complete the recipes. The finished task starts with ore carriers, lets the robot move the wood, and requires separate grasps of all five new products. The central pad is marked ORE to distinguish it from the staging outlines.

On development layouts the mixed chest succeeded and the anvil failed as intended. Replacing a staged bar caused five placement events but still left four distinct bars. The diagnostic counter deliberately accepts that repeat. The rule tests also cover the case where the gripper stays low and the case where the products are made but not delivered. No measured trial was discarded. No project-side implementation help or approval of this scene is claimed.

## Robot measurements

[Hello Robot's hardware guide](https://docs-arch.hello-robot.com/latest/hardware/hardware_guide_stretch_3/) specifies 0.52 m arm reach and a recommended maximum payload of 2 kg. The [pinned Stretch model](ASSETS.md) supplies the articulated base, wheel drives, arm, compliant gripper and head optics. No grasp constraint or extra lifting force was added. The simulated contact margin has not been calibrated on a physical unit.

Run `python measure.py` in the task directory to repeat the [seed 0 measurements](results/measurements.json). The probe samples at 10 Hz during the winning route. For friction it sums normal contact force times the contact friction coefficient at both pads. This estimates available friction. The actual tangential force and hardware grip force may be lower.

| Quantity | Measured or specified | Interpretation |
|---|---|---|
| Grip | Minimum sampled friction estimate 28.45 N. Lowest friction-to-weight ratio 8.58. | The heaviest scaled prop is a 338 g lead bar. The wood bundle is 175 g. |
| Reach | Largest sampled extension target 0.513 m | The deepest stock centre reaches 0.636 m from the travel line. Subtracting the model offset of 0.121 m leaves 0.515 m. |
| Opening | Pad centres 127–129 mm apart on approach | Bar width 60 mm, chest 76 mm, anvil foot 78 mm. The anvil has a narrower web. |
| Motion | Median absolute base speed 0.094 m/s on approach and under load | A pick takes 3.30 s. A place including full withdrawal takes 3.39 s. An accepted recipe can trigger during withdrawal. |
| Clearance | Lowest sampled carried centre 0.871 m | All 17 reference carries pass the 0.84 m lift test. |
| Push and passage | Straight path beside the bench. No required push, doorway or loaded turn. | Pushing alone cannot satisfy the carry detector. Floor and high shelf reach are outside this task. |

## Reproduction record

- Source commit [ac201d5](https://github.com/ZSHYC/Game2Sim/commit/ac201d54b7b71d4e673950107c484101a88f98d7) · trial fingerprint `e67d6268b4` · layout version 1. Results, presentation files and additional tests were added separately.
- [Layout scan](results/layouts.csv) checks inventory, support, approach clearance, nominal reach and start bounds on 160 layouts. It tests static conditions only. The reset tests include deliberately invalid layouts.
- The [idle probe](results/idle_motion.json) settled seed 0 for one second, then measured displacement once a second for a minute. Object drift was below a micrometre and the score stayed zero. [Full idle trials](results/idle.txt) ran until the simulation limit on the paired seeds.
- Each rollout uses 2 ms physics steps and 10 ms control intervals. [Event logs](results/traces) include timestamps at decision time. Every 50 ms the recorder saves joint and object configuration, controls, contacts, head pose, task state and scores. Use a separate `SMITH_DATA` directory per repeat. The camera inset uses the same recorded state as the external view.
- [Audit](results/audit.json) covered 80 recordings, 493,971 samples and 1,328 scripted transports. It checks timestamp continuity, command bounds, terminal scores, actual grip contacts on every sampled carry and agreement with every event log. The 16 loss and rule-off pairs are identical to the last frame before the recipe decision, with matching commands through the decision. The newly created product changes the state at that instant.
- A fresh installation using the pinned requirements and model downloader replayed the seed 0 win in 28.876 s after setup. All 80 local replays matched the trial table and traces. These checks are separate from the project's independent review.
- Local runs of the repository checks passed with Python 3.9 and 3.13, with simulator tests skipped in those two minimal environments. The repository replay script ran under Python 3.12.3 with eight workers. Every value and outcome matched across all 80 trials.
- The downloader verified the SHA-256 hashes of all 33 public recordings. Re-exporting the two seed 0 trials reproduced the mesh arrays, camera parameters and every sampled transform used for rendering. A live head image at 1.65 s had a mean absolute channel difference of 4.71 on a 0–255 scale against the resized head still. Querying the camera left the clock and joint configuration unchanged.
- The optional [camera check](check_camera.py) rendered both live observations on seed 0. A separate motion-only check of the 1.20 s move on all 32 layouts found no fingertip contact with task items or score changes in 3,840 control intervals.
- The two videos share cached, unlabelled images only where the recorded frame, world transforms, visible object states, camera and clock agree. Each overlay uses its own trial. Two-pass H.264 encoding reads the original frames on both passes. The [video report](results/video.json) lists key events, checksums and 24 decoded samples per file. The verifier checks the header, robot inset, central scene and footer independently.

## Open checks

The camera runs offline or on request and stops the simulation clock while rendering. A learned policy, direct game trials, a hardware comparison of actuator torques and calibrated grip force, and independent human review remain open. AI assistance covered implementation, numerical checks, original visuals and documentation. Human time was not tracked.
