# Notes

## Brief

[Issue #60](https://github.com/primorLee/Game2Sim/issues/60) defines a single-aisle harvest under one simulated friend visit. The contributor chose this scope. One side-by-side tray per bed lets the carriage move empty. This removes the need to model a loaded moving bin.

## Measurements of the robot

| Quantity | Value | Interpretation |
|---|---|---|
| Target reach | 490 mm forward, 92 mm to either side, 140 mm lift command | Four Cartesian IK targets relative to the trolley. |
| Width | 80 mm maximum opening, 52 mm crop across the fingers | Menagerie finger ranges and box collider. |
| Load | 86 g per grasp | One free body carrying the harvest of one plot. |
| Trolley | 72 kg chassis, bounded traction ±310 N | Planar guide. Peak sampled speed below 0.94 m/s on development harvesting runs. No turns. |
| Actuators | Menagerie arm force limits, gripper tendon limited to ±50 N | The stock tendon gain was raised to close on the crop. Finger pad friction coefficient 1.2. No scripted attachment. |

## Development evidence

Nine paired development layouts (100–108) each yielded five harvests per strategy. The original second/third lift bounds were 12.61 and 18.69 s. The candidate visit at 14.10 s fit this interval and was frozen before evaluation. After the placement fix below, the latest second and earliest third lifts were 12.91 and 19.29 s in development, 12.93 and 19.29 s on the reported layouts. No crop count triggers the visit. The price order won 9/9, row order 0/9 on the development set. On 9000 both won. This limits the interpretation to the explicitly selected layout family.

Seed 100 also tested row order with removal disabled (35), holding the final fruit (28), disabling the release check for that shortcut (32) and remaining still (0 at 60 s). During development the physics-only preview omitted the rendered Panda mesh. The visual path restores all arm meshes for the cameras.

## Revisions and reproducibility

- In the pilot the shortcut held a fruit about 5 mm above the tray. The permissive detector disabled floor and rest checks along with release. All policies now lower 6 mm further, wait 0.58 rather than 0.28 s and use a supported, low-speed dwell. Only the requirement to lose finger contact is optional. All five deliveries can receive credit early in that diagnostic setting.
- The first recording implementation missed up to 40 ms when a policy returned between samples. Save a final sample on early return. This did not change a score. All 64 trials were regenerated after the revision.
- The five crop contacts use boxes. The lobed visual surface and leaves are decorative. The empty trolley uses a single slide along the aisle and visual wheels with no rolling dynamics. Only trays, soil, crop bodies, floor, trolley and robot collision geometry constrain manipulation. The outer plant benches and glass are scenery.
- No trial used a network, actual friend, learned policy or assets from the original game. Runs on one Windows machine do not establish cross-platform reproducibility.

## Limitations

The scripted visit and value scale are controlled benchmark choices. Only one crop geometry and one aisle have been tested. Other schedules might protect three plots. No claim about strategy optimality, live-game balancing or hardware transfer.
