# Notes for Franka Emika Panda

## The brief

Start cold and serve one mixed batch. Keep Valheim's five slots, two independent cooking windows and irreversible loss to coal. The revision adds two different robot models, three contact operations beyond grasp and release, a live policy camera, complete scored films and reproducible evidence. Scope and publication were approved by ZSHYC. This is a scripted feasibility demonstration in simulation.

## Measurements of the robot

The [capacity check](results/stand.json) uses a 200 g gauge block, a worktop cleared of stock and the same rail and spring. [The instrumented win](results/motion.json) uses seed 0, all fixtures and the actual loads. The stand is an independent validation of the final controller. It does not count as another task trial.

| Measure | Value | Compared with |
|---|---|---|
| Grip | Minimum estimated friction capacity / weight 10.58× across 595 loaded samples. Total pad normal force 9.17–34.58 N | 2× screening threshold. The estimate sums the two sides' measured normal forces times the smaller tangential friction coefficient at each contact, divided by supported mass × 9.81 |
| Payload | 128–154 g on the reference run | [3 kg manufacturer rating](https://download.franka.de/Datasheet-EN.pdf). The standalone block is 200 g |
| Sliding | Test block moved 170 mm. Median and peak summed contact normals 5.52 and 66.90 N. The task feed peaked at 57.84 N | The stand uses a higher-friction block. The arm does the pushing. No base motor is fitted. A contact peak includes impact response and cannot be interpreted as a continuous push rating |
| Reach | Fingertip midpoint z 0.744–0.867 m. Maximum horizontal tool distance 0.662 m from the mount. Link 7 reaches 0.754 m in 3D from the mount. | Worktop at 0.714 m. No floor pickup or overhead shelf is required. The nominal maximum reach is 0.855 m. Tool orientation limits the usable workspace. |
| Grip opening | 77.8–77.8 mm measured between projected pad faces while reaching | 52 mm across the log and boar cuts, 56 mm across lox at rest. The cuts compress in transit |
| Loaded width | Conservative peak x span 0.645 m including carried item | No door or turn. The clear aisle runs parallel to a 1.42 m worktop |
| Speed | Peak tool speed 0.443 m/s outside transfer and 0.395 m/s carrying. The base is fixed. | 1.7 m/s Cartesian limit in the FER table |
| Time for individual operations | Median closure 0.61 s, release 0.63 s, drawer stroke 2.1 s, feed stroke 2.6 s, press 1.15 s | Stroke times exclude approach. A complete successful reference took 190.62 s on the seed shown |

[measure.py](measure.py) reads contact forces using `mj_contactForce` every other control step during actual motion. The reported span is a projected geometry bounding box. A loaded interval runs from verified lift through horizontal transit. Contact before lift and during set-down is excluded from the friction margin. Peak arm signals in the JSON are sampled at 100 Hz in model order. The grip ratio estimates capacity under the model's contact assumptions. It does not measure slip resistance in a physical experiment. The separate [stand test](bench_check.py) measures at 100 Hz.

[Franka's FER limits](https://frankarobotics.github.io/docs/robot_specifications.html) give joint-speed limits of 2.175 rad/s for axes 1–4 and 2.61 for axes 5–7. The observed group maxima were 1.349 and 1.161 rad/s. The arm model bounds actuator torques at 87 Nm on axes 1–4 and 12 Nm on axes 5–7. The observed peak on axes 5–7 was 12.000 Nm. Transient saturation is possible.

## Timing and causality

How much later could the robot have lifted the first boar? In [12 further runs](results/timing.json) on seed 0, the unmodified early retrieval gives it 27.28 s of heat. Each added wait sends ordinary hold commands. No food clock is edited.

| Where the robot waits | Added seconds | Exposure shown at removal | Edible yield |
|---|---:|---:|---:|
| Before retrieval | 22.71 | 49.99 s | 5 |
| Before retrieval, one control tick later | 22.72 | 50.00 s | 4 |
| Before retrieval | 25 | 50.00 s, capped at coal | 4 |
| After plating | 25 | 27.28 s | 5 |

Both 25 s holds finish in 190.62 s. In the successful case the wait fits inside the longer lox cooking window. The boundary is specific to this layout and controller.

The [Stretch 3 report](../valheim-iron-rack-mixed-batch/NOTES.md#timing-and-causality) shows the transition to coal at two consecutive recorded instants.

[A second check](results/pairs.json) compares 16 loss and rule-off pairs on this model. It matches actions, control samples, joints, camera transforms, body poses, deforming vertices and contacts over 63,471 frames and 1,331,654 contact rows per condition. All match at recorded precision. Each pair ends with the same five bodies on the platter. Turning off `burn` changes the first boar from coal to food. These are observations at saved ticks. They cannot certify unrecorded substeps.

## Soft bodies

Each portion is a free 3D MuJoCo flex. Five asymmetric profiles change the shape of both the contact mesh and the visible surface. A trilinear field uses eight interpolation nodes, 27 contact vertices and 48 tetrahedra. The contact radius is 2.75 mm. The [material settings](env/cuts.py) use a Young's modulus of 23 kPa and Poisson ratio 0.29. These are simulation assumptions. Boar is 128 g and lox 154 g. [The skin](env/skin.py) follows the same deformation field as the contact vertices. Cooking changes surface appearance and food status. The geometry does not shrink on burning.

- Across 538 loaded samples with food in the win, the median reduction in width between the two flanks was **12.16%** relative to the unloaded design width. [Motion record](results/motion.json).
- A separate [transport test](results/soft.json) takes one of each species at least 483.3 mm on an empty bench. Maximum horizontal placement error was 1.06 mm. Both recovered to within 2 mm of nominal width after release.
- A [surface check](results/surfaces.json) casts 1,206 rays per item at rest and on the first recorded rack-bound carry frame for each cut. The largest absolute radial difference across the five carried cuts was 1.987 mm. In the two grip directions (absolute local x component above 0.90) it reached 0.727 mm. This samples visual and collision geometry at selected poses. It does not bound penetration at every instant.

### The same piece before and after contact

These views follow the first lox on its way to the rack. All three inspection views follow its centre at a constant angle, field of view and distance. The middle picture is the same instant as [the wrist observation](evidence/delivery.jpg) and [the working view](evidence/work.jpg). This is a detail camera for inspection. The controller never sees it.

| Before pickup · 33.40 s | In transit · 36.40 s | After release · 39.10 s |
|---|---|---|
| ![Raw lox on the board](evidence/lox-start.jpg) | ![Only the two pads touch the cut](evidence/lox-grip.jpg) | ![On the active bay](evidence/lox-clear.jpg) |
| 56.216 mm | 49.055 mm | 56.215 mm |

The numbers are distances between the central flank vertices plus two contact radii. In the centre frame the pads have 4 and 6 contact samples. Nothing else supports the piece. In both outer frames the pads are clear. This is a measurement of simulated deformation. [Sample indices and contacts](results/pinch.json) · [How the frames were taken](pinch_check.py).

## Lox and the full rack

[Five more attempts](results/stress.json) on seed 0 test the second species and all five bays. The baseline uses the early boar cue. The other two runs in that series wait an extra 57.50 or 57.51 seconds after the lox is ready, using a standard hold action. The first removes L1 with 119.99 s of heat and delivers five edible portions. One tick later, L1 becomes coal at 120.00 s and only four count.

In a separate schedule the robot loads all five cuts onto a cold rack before pressing the bellows. All five clocks start together at **55.57 s**. Acting on the first boar cue saves all five. Waiting for lox instead costs **both** boar portions and leaves three meals, or 60 points. Every run still needs the log and ten food transfers. [Control sequences and checks](stress_check.py).

## Transport stability

[The roll check](results/roll.json) measures 320 loaded transfers at 20 Hz across all 32 winning trials. It estimates the rotation of each cut from the 27 deforming vertices, removing translation and separating out stretch using a polar decomposition. The absolute roll about the closing axis peaked at **3.05°** during horizontal carry. The median per-transfer peak was 1.90°. The check excludes the approach, vertical lift, lowering and release. [Method](carry_check.py).

A development run with the xArm7 failed while carrying L1. Its [before and after measurements](../valheim-iron-rack-mixed-batch-xarm7/NOTES.md#transport-stability) document how the approach changed. This model retained the original pad height.

## Repeatability

The 80 rows were replayed twice. Both replays matched the outcome, event trace, score, per-cut clocks, action labels and held-object indicators at every saved time. The second comparison deliberately changes which layouts share a worker. The figures below count identical compressed files separately.

| Replay of these 80 rows | Identical archives | Largest vertex difference | Largest control difference |
|---|---:|---:|---:|
| [Same worker groups](results/grouped.json) | 80/80 | 0 µm | 0 |
| [Regrouped](results/repeat.json) | 64/80 | 1 µm | 0 |

After regrouping, the differences were confined to wins on seeds 944–959. The 64 recordings on seeds 0–15 were byte-identical. Contact counts and the ordered pairs of contacting objects matched across all 80 rows.

The control column is in millionths of the respective actuator unit. The NPZ stores positions in micrometres. The comparison uses the recorded grid and checks contact geometry in both directions at each tick with the same partner IDs. It also reports differences in the order of contacts and in the tetrahedron IDs. [Comparison code](repeat_check.py). Binary identity can depend on the run order. These measurements say nothing about determinism on another build.

An [earlier prototype](results/development/prototype.json) matched all 80 files with fixed worker groups and 55/80 after regrouping. This motivated the separate checks above. Those prototype rows are excluded from the current table.

## What can be controlled

Send the full vector in actuator order. The model clips finite commands to its bounds. The public step is 0.01 s at 100 Hz. The solver uses five 0.002 s steps with the discrete integrator and Newton solver per call. These are the simulator's command ranges. No hardware commands have been validated.

| Index | Actuator | Unit | Minimum | Maximum |
|---|---|---|---:|---:|
| 0 | `actuator1` | rad | -2.8973 | 2.8973 |
| 1 | `actuator2` | rad | -1.7628 | 1.7628 |
| 2 | `actuator3` | rad | -2.8973 | 2.8973 |
| 3 | `actuator4` | rad | -3.0718 | -0.0698 |
| 4 | `actuator5` | rad | -2.8973 | 2.8973 |
| 5 | `actuator6` | rad | -0.0175 | 3.7525 |
| 6 | `actuator7` | rad | -2.8973 | 2.8973 |
| 7 | `actuator8` | model units | 0 | 255 |

Mount on a rigid pedestal. Add virtual cameras and tune gripper compliance, force limits and pads. [Adapter](env/pipeline/hardware.py) and [motion skills](env/pipeline/drive.py). The hand tendon actuator has a ±36 force bound. The grip opens as the command increases. Ground, bench and manipulable objects use contact geoms. The visible surface detail can extend past simplified contact volumes. The original robot model's internal collision exclusions are retained. The soft portions use flex contacts and do not self-collide.

## Done

- [The complete policy](policies/plans.py) runs on the same order, scene and start seeds as its two siblings. Only the robot, mounting, cameras and low-level motion differ.
- [Camera validation](results/cameras.json) compares real calls to `Player.sensors` with the same renderer reading the saved poses at 39 instants in the win. The worst per-frame mean absolute channel error on 0–255 was 0.6514 at the wrist and 0.5410 in the overview. The HUD and events must match exactly.
- [Results](README.md#results) and [evidence](EVIDENCE.md) cover the positive, negative and counterfactual tests. See [the pipeline](PIPELINE.md) to repeat them.

## Open

- A learned or image-only controller has not been evaluated. The reference receives exact object poses. No physical hardware was operated.
- The soft-body model is deliberately coarse. It has no measured tissue parameters, thermal diffusion, evaporation or shrinkage. A decorative flame supplies a visible cue. The exposure clocks use measured contact with a lit grate.
- RGB sampling and CPU simulation are synchronous. There is no fixed wall-clock frame rate guarantee. A different graphics driver can change individual pixels.

## Failed, and why

A brief bounce during log insertion reset the original detector. The final detector remembers travel within a 2 mm height band, rejects jumps and requires support at both ends. A fingertip could brush a plated neighbor on Stretch. Reducing the opening command from 19 to 16 mm after lighting freed the lane. Early skin and gripper tests also exposed twisting during transport. A picture-only review flagged similar silhouettes and stripes on top despite no turn. Each cut now has its own taper and crown in the contact mesh. Only the underside has grate marks. The soft volumes and gentler grip targets were checked with both loads on a bare bench. A final inspection angle now keeps the tally visible when the arm withdraws. A batch of replay workers and two video jobs were interrupted. Incomplete outputs were set aside or regenerated. The final comparison uses complete, verified files. Development trials are separate from the frozen table.
