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

Nine paired development layouts (100–108) each yielded five harvests per strategy. The second valid lift was no later than 12.61 s and the third no earlier than 18.69 s. The candidate visit at 14.10 s fit this interval and was frozen before evaluation. No crop count triggers the visit. The price order won 9/9, row order 0/9. On 9000 both won. This limits the interpretation to the explicitly selected layout family.

Seed 100 also tested row order with removal disabled (35), holding the final fruit (28), disabling the release check for that shortcut (32) and remaining still (0 at 60 s). During development the physics-only preview omitted the rendered Panda mesh. The visual path restores all arm meshes for the cameras.

## Limitations

The scripted visit and value scale are controlled benchmark choices. Only one crop geometry and one aisle have been tested. Other schedules might protect three plots. No claim about strategy optimality, live-game balancing or hardware transfer.
