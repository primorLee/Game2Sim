# Iron rack implementation notes

## Brief

[Proposal #74](https://github.com/primorLee/Game2Sim/issues/74) tests whether delaying a retrieval destroys food despite successful manipulation. The maintainer confirmed the standard time-pressure scope of five portions, three action types and Stretch 3, and requested matching scene and robot views. Scene approval is separate.

## What failed during development

An early five-portion schedule put all pieces on the tray but heated the second boar for 58.01 s on seed 0. The early pickup plan yielded four, the delayed plan three, and the direct raw shortcut zero. The revised second batch uses bays 0, +2 and +1 in load order and shorter approaches and clearance moves. The second boar leaves the rack after 45.72 s on seed 0, with 4.28 s to spare. The thresholds, masses, stall limit and actuator limits stayed fixed.

The first draft reported a normalized fraction. This revision reports the same five-item yield with a benchmark score on the 0–100 scale. It blocks simultaneous heating in a contested bay, bounds actuator requests at the model limits, and adds a persistent head-camera process for policy use. The original seed 0 winning and delayed pose sequences, contacts, heat and states matched the revised ones exactly. The recorded wheel commands now reflect the limits that the simulator already applied. No measured trial was discarded.

## Robot measurements

[Hello Robot's hardware guide](https://docs-arch.hello-robot.com/latest/hardware/hardware_guide_stretch_3/) specifies 0.52 m arm reach and a recommended maximum payload of 2 kg. The [pinned Stretch model](ASSETS.md) supplies the articulated base, wheel drives, arm, compliant gripper and head optics. No grasp constraint or extra lifting force was added. The simulated contact margin has not been calibrated on a physical unit.

Run `python measure.py` in the task directory to repeat the [seed 0 measurements](results/measurements.json). The probe samples at 10 Hz during the winning route. For friction it sums normal contact force times the contact friction coefficient at both pads. This estimates available friction. The actual tangential force and hardware grip force may be lower.

| Quantity | Measured or specified | Interpretation |
|---|---|---|
| Grip | Minimum sampled friction estimate 57.85 N. Lowest friction-to-weight ratio 43.68. | Each portion is 135 g. The large simulated margin merits a hardware check. |
| Reach | Largest sampled extension target 0.515 m | The deepest raw centre reaches 0.639 m from the travel line. Subtracting the model offset of 0.121 m leaves 0.518 m. |
| Opening | Pad centres 127–129 mm apart on approach | Each portion is 76 mm wide. |
| Motion | Median absolute base speed 0.091 m/s on approach and under load | Lower, close and lift take 3.45 s. Lower, release and clear take 3.55 s. |
| Clearance | Lowest sampled carried centre 0.894 m | All ten reference carries pass the 0.84 m lift test. |
| Push and passage | Straight path beside the bench. No required push, doorway or loaded turn. | Pushing alone cannot satisfy the carry detector. Floor and high shelf reach are outside this task. |

## Reproduction record

- Source commit [4a800a8](https://github.com/ZSHYC/Game2Sim/commit/4a800a8ea45e6ede5dbe5afcdeb3f06e26cc8a3b) · trial fingerprint `ba168a3815` · layout version 1. Results, presentation files and additional tests were added separately.
- [Layout scan](results/layouts.csv) checks inventory, support, approach clearance, nominal reach and start bounds on 160 layouts. It tests static conditions only. The reset tests include deliberately invalid layouts.
- The [idle probe](results/idle_motion.json) settled seed 0 for one second, then measured displacement once a second for a minute. Object drift was below a micrometre and the score stayed zero. [Full idle trials](results/idle.txt) ran until the simulation limit on the paired seeds.
- Each rollout uses 2 ms physics steps and 10 ms control intervals. [Event logs](results/traces) include timestamps at decision time. Every 50 ms the recorder saves joint and object configuration, controls, contacts, head pose, task state and scores. Use a separate `RACK_DATA` directory per repeat. The camera inset uses the same recorded state as the external view.
- [Audit](results/audit.json) covered 80 recordings, 420,203 samples and 736 scripted transports. It checks timestamp continuity, command bounds, terminal scores, actual grip contacts on every sampled carry and agreement with every event log. The 16 loss and rule-off pairs match at every sample in controls, poses, heat, camera and contacts. Only the spoilage state and resulting credit change.
- A fresh installation using the pinned requirements and model downloader replayed the seed 0 win in 22.546 s after setup. All 80 local replays matched the trial table and traces. These checks are separate from the project's independent review.
- Local runs of the repository checks passed with Python 3.9 and 3.13, with simulator tests skipped in those two minimal environments. The repository replay script ran under Python 3.12.3 with eight workers. Every value and outcome matched across all 80 trials.
- The downloader verified the SHA-256 hashes of all 33 public recordings. Re-exporting the two seed 0 trials reproduced the mesh arrays, camera parameters and every sampled transform used for rendering. A live head image at 268.05 s had a mean absolute channel difference of 4.18 on a 0–255 scale against the resized head still. Querying the camera left the clock and joint configuration unchanged.
- The optional [camera check](check_camera.py) rendered both live observations on seed 0. A separate motion-only check of the 1.20 s move on all 32 layouts found no fingertip contact with task items or score changes in 3,840 control intervals.
- The two videos share cached, unlabelled images only where the recorded frame, world transforms, visible object states, camera and clock agree. Each overlay uses its own trial. Two-pass H.264 encoding reads the original frames on both passes. The [video report](results/video.json) lists key events, checksums and 24 decoded samples per file. The verifier checks the header, robot inset, central scene and footer independently.

## Open checks

The camera runs offline or on request and stops the simulation clock while rendering. A learned policy, direct game trials, a hardware comparison of actuator torques and calibrated grip force, and independent human review remain open. AI assistance covered implementation, numerical checks, original visuals and documentation. Human time was not tracked.
