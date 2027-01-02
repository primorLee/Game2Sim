# Notes for UFACTORY xArm7

## The brief

Start cold and serve one mixed batch. Keep Valheim's five slots, two independent cooking windows and irreversible loss to coal. The revision adds two different robot models, three contact operations beyond grasp and release, a live policy camera, complete scored films and reproducible evidence. Scope and publication were approved by ZSHYC. This is a scripted feasibility demonstration in simulation.

## Measurements of the robot

The [capacity check](results/stand.json) uses a 200 g gauge block, a worktop cleared of stock and the same rail and spring. [The instrumented win](results/motion.json) uses seed 0, all fixtures and the actual loads. The stand is an independent validation of the final controller. It does not count as another task trial.

| Measure | Value | Compared with |
|---|---|---|
| Grip | Minimum estimated friction capacity / weight 7.78× across 596 loaded samples. Total pad normal force 6.73–47.06 N | 2× screening threshold. The estimate sums the two sides' measured normal forces times the smaller tangential friction coefficient at each contact, divided by supported mass × 9.81 |
| Payload | 128–154 g on the reference run | 3.5 kg nominal payload |
| Sliding | Test block moved 174 mm. Median and peak summed contact normals 12.16 and 94.26 N. The task feed peaked at 76.49 N | The stand uses a higher-friction block. The arm does the pushing. No base motor is fitted. A contact peak includes impact response and cannot be interpreted as a continuous push rating |
| Reach | Fingertip midpoint z 0.739–0.878 m. Maximum horizontal tool distance 0.597 m from the mount. Link 7 reaches 0.678 m in 3D from the mount. | Worktop at 0.714 m. No floor pickup or overhead shelf is required. Compare the horizontal distance with 0.700 m nominal reach. |
| Grip opening | 78.9–83.3 mm measured between projected pad faces while reaching | 52 mm across the log and boar cuts, 56 mm across lox at rest. The cuts compress in transit |
| Loaded width | Conservative peak x span 0.636 m including carried item | No door or turn. The clear aisle runs parallel to a 1.42 m worktop |
| Speed | Peak tool speed 0.441 m/s outside transfer and 0.395 m/s carrying. The base is fixed. | 1 m/s nominal maximum |
| Time for individual operations | Median closure 0.99 s, release 0.97 s, drawer stroke 2.1 s, feed stroke 2.6 s, press 1.15 s | Stroke times exclude approach. A complete successful reference took 196.29 s on the seed shown |

[measure.py](measure.py) reads contact forces using `mj_contactForce` every other control step during actual motion. The reported span is a projected geometry bounding box. A loaded interval runs from verified lift through horizontal transit. Contact before lift and during set-down is excluded from the friction margin. Peak arm signals in the JSON are sampled at 100 Hz in model order. The grip ratio estimates capacity under the model's contact assumptions. It does not measure slip resistance in a physical experiment. The separate [stand test](bench_check.py) measures at 100 Hz.

The [xArm series specifications](https://www.ufactory.cc/products/ufactory-xarm-series) and [xArm manual](https://www.ufactory.cc/wp-content/uploads/2023/05/xArm-User-Manual-V2.0.0.pdf) give a 3.5 kg payload, nominal 700 mm reach and 1 m/s maximum tool speed. The reaching comparison uses horizontal displacement from the mount. A spatial distance to link 7 includes shoulder height. Peak observed arm-joint speed was 1.455 rad/s.

## Timing and causality

How much later could the robot have lifted the first boar? In [12 further runs](results/timing.json) on seed 0, the unmodified early retrieval gives it 27.72 s of heat. Each added wait sends ordinary hold commands. No food clock is edited.

| Where the robot waits | Added seconds | Exposure shown at removal | Edible yield |
|---|---:|---:|---:|
| Before retrieval | 22.27 | 49.99 s | 5 |
| Before retrieval, one control tick later | 22.28 | 50.00 s | 4 |
| Before retrieval | 25 | 50.00 s, capped at coal | 4 |
| After plating | 25 | 27.72 s | 5 |

Both 25 s holds finish in 196.29 s. In the successful case the wait fits inside the longer lox cooking window. The boundary is specific to this layout and controller.

The [Stretch 3 report](../valheim-iron-rack-mixed-batch/NOTES.md#timing-and-causality) shows the transition to coal at two consecutive recorded instants.

[A second check](results/pairs.json) compares 16 loss and rule-off pairs on this model. It matches actions, control samples, joints, camera transforms, body poses, deforming vertices and contacts over 65,535 frames and 1,285,944 contact rows per condition. All match at recorded precision. Each pair ends with the same five bodies on the platter. Turning off `burn` changes the first boar from coal to food. These are observations at saved ticks. They cannot certify unrecorded substeps.

## Soft bodies

Each portion is a free 3D MuJoCo flex. Five asymmetric profiles change the shape of both the contact mesh and the visible surface. A trilinear field uses eight interpolation nodes, 27 contact vertices and 48 tetrahedra. The contact radius is 2.75 mm. The [material settings](env/cuts.py) use a Young's modulus of 23 kPa and Poisson ratio 0.29. These are simulation assumptions. Boar is 128 g and lox 154 g. [The skin](env/skin.py) follows the same deformation field as the contact vertices. Cooking changes surface appearance and food status. The geometry does not shrink on burning.

- Across 539 loaded samples with food in the win, the median reduction in width between the two flanks was **14.41%** relative to the unloaded design width. [Motion record](results/motion.json).
- A separate [transport test](results/soft.json) takes one of each species at least 482.6 mm on an empty bench. Maximum horizontal placement error was 2.77 mm. Both recovered to within 2 mm of nominal width after release.
- A [surface check](results/surfaces.json) casts 1,206 rays per item at rest and on the first recorded rack-bound carry frame for each cut. The largest absolute radial difference across the five carried cuts was 2.062 mm. In the two grip directions (absolute local x component above 0.90) it reached 0.636 mm. This samples visual and collision geometry at selected poses. It does not bound penetration at every instant.

### The same piece before and after contact

These views follow the first lox on its way to the rack. All three inspection views follow its centre at a constant angle, field of view and distance. The middle picture is the same instant as [the wrist observation](evidence/delivery.jpg) and [the working view](evidence/work.jpg). This is a detail camera for inspection. The controller never sees it.

| Before pickup · 34.90 s | In transit · 38.30 s | After release · 41.40 s |
|---|---|---|
| ![Raw lox on the board](evidence/lox-start.jpg) | ![Only the two pads touch the cut](evidence/lox-grip.jpg) | ![On the active bay](evidence/lox-clear.jpg) |
| 56.216 mm | 47.782 mm | 56.216 mm |

The numbers are distances between the central flank vertices plus two contact radii. In the centre frame the pads have 3 and 4 contact samples. Nothing else supports the piece. In both outer frames the pads are clear. This is a measurement of simulated deformation. [Sample indices and contacts](results/pinch.json) · [How the frames were taken](pinch_check.py).

## Lox and the full rack

[Five more attempts](results/stress.json) on seed 0 test the second species and all five bays. The baseline uses the early boar cue. The other two runs in that series wait an extra 57.08 or 57.09 seconds after the lox is ready, using a standard hold action. The first removes L1 with 119.99 s of heat and delivers five edible portions. One tick later, L1 becomes coal at 120.00 s and only four count.

In a separate schedule the robot loads all five cuts onto a cold rack before pressing the bellows. All five clocks start together at **60.26 s**. Acting on the first boar cue saves all five. Waiting for lox instead costs **both** boar portions and leaves three meals, or 60 points. Every run still needs the log and ten food transfers. [Control sequences and checks](stress_check.py).

## Transport stability

[The roll check](results/roll.json) measures 320 loaded transfers at 20 Hz across all 32 winning trials. It estimates the rotation of each cut from the 27 deforming vertices, removing translation and separating out stretch using a polar decomposition. The absolute roll about the closing axis peaked at **5.29°** during horizontal carry. The median per-transfer peak was 3.72°. The check excludes the approach, vertical lift, lowering and release. [Method](carry_check.py).

[An earlier controller](https://github.com/ZSHYC/Game2Sim/commit/b41f6cebff69f74ba803f4f6616302331d269a39) tipped L1 out of its serving well on seed 9. Three runs stopped at a placement fault. The old [win](results/development/win-9-0.jsonl), [loss](results/development/lose-9-0.jsonl) and [rule-off trace](results/development/lose_rule_off-9-0.jsonl) are retained. The fix seats the xArm7 pads 5 mm lower on every soft cut, with the same grip command, friction and scoring detector. The measured peak on the L1 trip to the platter in the winning plan dropped from **53.03° to 3.87°**. [Records for that reset](results/development/regression.json) · [Updated plan](policies/plans.py).

To measure the angle on the old version, replay the win for seed 9 from that revision and use the current `carry_check.py --file` with its `win-9.npz`. Both versions have the same physical meshes and recording format.

## Repeatability

The 80 rows were replayed twice. Both replays matched the outcome, event trace, score, per-cut clocks, action labels and held-object indicators at every saved time. The second comparison deliberately changes which layouts share a worker. The figures below count identical compressed files separately.

| Replay of these 80 rows | Identical archives | Largest vertex difference | Largest control difference |
|---|---:|---:|---:|
| [Same worker groups](results/grouped.json) | 80/80 | 0 µm | 0 |
| [Regrouped](results/repeat.json) | 64/80 | 1 µm | 0 |

After regrouping, the differences were confined to wins on seeds 944–959. The 64 recordings on seeds 0–15 were byte-identical. Contact counts and the ordered pairs of contacting objects matched across all 80 rows.

The control column is in millionths of the respective actuator unit. The NPZ stores positions in micrometres. The comparison uses the recorded grid and checks contact geometry in both directions at each tick with the same partner IDs. It also reports differences in the order of contacts and in the tetrahedron IDs. [Comparison code](repeat_check.py). Binary identity can depend on the run order. These measurements say nothing about determinism on another build.

An [earlier prototype](results/development/prototype.json) matched all 80 files with fixed worker groups and 53/80 after regrouping. This motivated the separate checks above. Those prototype rows are excluded from the current table.

## What can be controlled

Send the full vector in actuator order. The model clips finite commands to its bounds. The public step is 0.01 s at 100 Hz. The solver uses five 0.002 s steps with the discrete integrator and Newton solver per call. These are the simulator's command ranges. No hardware commands have been validated.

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

Mount on a rigid pedestal. Add virtual cameras and tune gripper compliance, force limits and pads. [Adapter](env/pipeline/hardware.py) and [motion skills](env/pipeline/drive.py). The gripper actuator has a ±2.2 force bound before transmission. Finger linkage friction loss is 0.015. Larger commands close the hand. Ground, bench and manipulable objects use contact geoms. The visible surface detail can extend past simplified contact volumes. The original robot model's internal collision exclusions are retained. The soft portions use flex contacts and do not self-collide.

## Done

- [The complete policy](policies/plans.py) runs on the same order, scene and start seeds as its two siblings. Only the robot, mounting, cameras and low-level motion differ.
- [Camera validation](results/cameras.json) compares real calls to `Player.sensors` with the same renderer reading the saved poses at 39 instants in the win. The worst per-frame mean absolute channel error on 0–255 was 0.4987 at the wrist and 0.5447 in the overview. The HUD and events must match exactly.
- [Results](README.md#results) and [evidence](EVIDENCE.md) cover the positive, negative and counterfactual tests. See [the pipeline](PIPELINE.md) to repeat them.

## Open

- A learned or image-only controller has not been evaluated. The reference receives exact object poses. No physical hardware was operated.
- The soft-body model is deliberately coarse. It has no measured tissue parameters, thermal diffusion, evaporation or shrinkage. A decorative flame supplies a visible cue. The exposure clocks use measured contact with a lit grate.
- RGB sampling and CPU simulation are synchronous. There is no fixed wall-clock frame rate guarantee. A different graphics driver can change individual pixels.

## Failed, and why

A brief bounce during log insertion reset the original detector. The final detector remembers travel within a 2 mm height band, rejects jumps and requires support at both ends. A fingertip could brush a plated neighbor on Stretch. Reducing the opening command from 19 to 16 mm after lighting freed the lane. Early skin and gripper tests also exposed twisting during transport. A picture-only review flagged similar silhouettes and stripes on top despite no turn. Each cut now has its own taper and crown in the contact mesh. Only the underside has grate marks. The soft volumes and gentler grip targets were checked with both loads on a bare bench. A final inspection angle now keeps the tally visible when the arm withdraws. A batch of replay workers and two video jobs were interrupted. Incomplete outputs were set aside or regenerated. The final comparison uses complete, verified files. Development trials are separate from the frozen table.
