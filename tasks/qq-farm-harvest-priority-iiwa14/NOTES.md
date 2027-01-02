# Notes

The [suspended-fruit scene](SCENE.md) is awaiting scene review. At code revision `61878e7`, all 64 local trials on 16 layouts recorded five detachments and five harvests. The 16 release-off probes and ten pairs of camera and sweep trials were run separately. The visit remains at 14.10 s. These checks are local while awaiting scene approval.

## Brief

[Issue #60](https://github.com/primorLee/Game2Sim/issues/60) defines a single-aisle harvest under one simulated friend visit. The contributor chose this scope. One side-by-side tray per bed lets the carriage move empty. This removes the need to model a loaded moving bin.

## Historical measurements of the parallel gripper baseline

| Quantity | Value | Interpretation |
|---|---|---|
| Target reach | 490 mm forward, 92 mm to either side, 139 mm lift command | Eight Cartesian IK targets relative to the trolley. |
| Width | 80 mm maximum opening, 52 mm crop across the fingers | Menagerie finger ranges and box collider. |
| Load | 86 g per grasp | One free body carrying the harvest of one plot. |
| Trolley | 72 kg chassis, bounded traction ±310 N | Planar guide. Peak sampled speed below 0.94 m/s on development harvesting runs. No turns. |
| Actuators | Menagerie arm force limits, gripper tendon limited to ±50 N | The stock tendon gain was raised to close on the crop. Finger pad friction coefficient 1.2. No scripted attachment. |

## Development evidence for the earlier scene

Nine paired development layouts (100–108) each yielded five harvests per strategy. The original second/third lift bounds were 12.61 and 18.69 s. The candidate visit at 14.10 s fit this interval and was frozen before evaluation. After the placement fix below, the latest second and earliest third lifts were 12.91 and 19.29 s in development, 12.93 and 19.29 s on the reported layouts. No crop count triggers the visit. The price order won 9/9, row order 0/9 on the development set. On 9000 both won. This limits the interpretation to the explicitly selected layout family.

Seed 100 also tested row order with removal disabled (35), holding the final fruit (28), disabling the release check for that shortcut (32) and remaining still (0 at 60 s). During development the physics-only preview omitted the rendered Panda mesh. The visual path restores all arm meshes for the cameras.

## Earlier visit timing

For the suspended-fruit version, neither full-delivery script reacts to the visitor. For each recorded trajectory, count five units per crop lifted strictly before a hypothetical visit and four otherwise. Multiply by the prices and apply the same threshold of 32. These are recalculations on 32 trajectories, with no new physics runs. Run `python audit.py` to reproduce them.

| Visit (s) | 10 | 13 | 14.10 | 17 | 19.29 | 21 | 32 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Premium first, wins of 16 | 0 | 16 | 16 | 16 | 16 | 16 | 16 |
| Row order, wins of 16 | 0 | 0 | 0 | 0 | 12 | 15 | 16 |

Every visit after 12.93 s and up to and including 19.28 s finds exactly two protected plots in these runs. A lift on the visit tick is too late. At 21 s most row sweeps already protect enough value. The distinction depends on time pressure.

## Revisions and reproducibility

- In the pilot the shortcut held a fruit about 5 mm above the tray. The permissive detector disabled floor and rest checks along with release. All policies now lower 6 mm further, wait 0.58 rather than 0.28 s and use a supported, low-speed dwell. Only the requirement to lose finger contact is optional. All five deliveries can receive credit early in that diagnostic setting.
- The first recording implementation missed up to 40 ms when a policy returned between samples. Save a final sample on early return. This did not change a score. All 64 trials were regenerated after the revision.
- A deposited crop could retain credit if a finger touched it again inside the compartment. The detector now requires continuous eligibility after the initial dwell. All 64 trials were rerun. The reported outcomes and archived trajectories were unchanged.
- The original single fruit box has been replaced with a 38 g centre and four 12 g sliding side pieces. Spring stiffness (25 kN/m), damping (45 N s/m) and local joint armature (0.055 kg) are simulation choices. An early design shook loose under finger pressure. Added armature stabilised the 2 ms integration. A high truss snagged the Allegro hand, so the truss now bends independently and approaches the calyx from below. The parallel hands pressed a long stalk against the tray. A shorter stalk and revised drop poses improved the release diagnostic. The housing, benches, glazing, signs and casework use their visible primitives for contact. The guided wheels do not roll. The greenhouse lamps indicate plot state through colour.
- No trial used a network, actual friend, learned policy or assets from the original game. Runs on one Windows machine do not establish cross-platform reproducibility.

## Limitations

The scripted visit and value scale are controlled benchmark choices. Only one crop geometry and one aisle have been tested. Other schedules might protect three plots. No claim about strategy optimality, live-game balancing or hardware transfer.

## Visit timing

In this folder, the latest second harvest was 13.92 s and the earliest third was 19.79 s with dispatch included. The 14.10 s visit remains between the two across all 16 layouts.

Before the dispatch key was added, the parallel gripper had its latest second harvest at 12.93 s and earliest third at 19.28 s. For the Allegro hand these were 12.98 s and 19.30 s. The visit remains at 14.10 s. For each hand, advancing the visit to 10 s would make both orders fail on all layouts, and delaying it to 32 s would make both succeed. This sensitivity calculation fixes the recorded lift times.

## Second hand and contact evidence

The first side grip rotated a fruit against the tray lip and only three deliveries counted on development seed 102. Turning the palm to approach across the longer tray dimension restored all five. On seed 15 the thumb then lost contact during the deliberate held-fruit probe. A 35 mm drop reference and a slightly closer tripod pinch kept the thumb opposed under both detector settings. Neither the tray nor the visit or release rules changed.

For both hands, save-time contacts are evaluated on a separate state after integration. All packaged poses are double precision. A headless model contains the same moving bodies as the visual model. Use the headless model for recorded geometry indices. Development and rendering took machine time distinct from human review.

## Three-model revision

At the first dock the hand pushes a passive guard along its guides, travels back to the exposed key and presses it. The 155 g cover must travel at least 112 mm and the 60 g spring key more than 6 mm. The 1.76 s sequence includes retraction and counts against the visit clock. A stem can break during closure when upward load exceeds 1 N. Detachment and lifting are both part of picking and earn no extra action type. The iiwa servo uses position gains of 4500, 4500, 3500, 3500, 2000, 2000 and 2000 N m/rad. Torque caps are 176, 176, 110, 110, 100, 40 and 40 N m. Damping and armature are simulation parameters. The parallel gripper comes from the Panda model. A fixed flange mount approximates the interface. Hardware integration has not been tested.

In a development check the iiwa and FR3 held fruit just above the tray at a 29 mm target. The final target for these two arms is 25 mm. This restores tray contact during the held-fruit control. The bilateral contact, rest and release requirements are unchanged. No extra human time has been estimated for this automated pass.

The pre-guard audit found that a stem could separate while the hand closed. The recorded detachment did not establish a distinct pull. A passive slide now obstructs dispatch. The audit checks its handle contact and stroke before button engagement. Parking, alignment and settling pauses were shortened for all plans and arms. The 14.10 s visit, 60 s watchdog, scoring, seed list and contact requirements are unchanged. These are regression runs on known layouts.
