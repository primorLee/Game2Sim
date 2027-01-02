# Moving Out 2 · Universal Robots UR5e

## Rules

Sources: [Moving Out 2](https://www.team17.com/games/moving-out-2) and [Timed parcel starter](../../STARTER_IDEAS.md#load-parcels-before-a-deadline). The room and fixture are original. The sources describe the activity, not the exact layout. All geometry, thresholds and scoring conversions below are benchmark choices unless identified as recipe data.

The carrier servo is capped at 165 N. A 0.55 m move has a cubic setpoint with a peak of about 0.35 m/s. The arm must lift at the rack (base below 70 mm) and carry to the receiver (above 480 mm). The source and receiver have equal height. A long, low aisle replaces navigation through a house.

| Evidence | Test and purpose |
|---|---|
| Cover | Finger contact while the shutter travels over 75 mm. The panel initially obstructs a top grasp. |
| Handle | Both jaws on the handle near its start (under 13 mm travel) and again past 43 mm. A single poke is insufficient. |
| Button | Finger contact above 0.005 N with travel over 6 mm. Re-arm under 2 mm, so holding is one stroke. |
| Lift | Require the two jaws on the same dynamic object above 103 mm after the interlocks. A tabletop shove is insufficient. |
| Seat | Body centre within 6 mm per horizontal axis and 2 mm of the nominal height, upright cosine above 0.992, translation components below 0.018 m/s and angular components below 0.15 rad/s. Require direct surface support, no other body contact, and eight 50 Hz samples. This excludes flyovers and drops still in motion. |
| Loss | Losing a seat revokes its live credit. An accepted furnace feed cannot be spent twice. |

Drive the wheeled carrier, depress the dispatch release, push the rack shutter and pull the receiver handle. The red release must be pressed before the shutter opens. A spring button or sliding handle can move without earning credit. Sensors use measured geometry and contact, never the plan name. No attachment constraint carries a prop.

## Kept, changed, left out

One ordinary round reduced to the proposed part. Counts in order: 5, 6, 3.

| Element | Treatment |
|---|---|
| Timed dispatch | Kept |
| Multiple loose cartons | Kept |
| Load a vehicle | Kept |
| Manual carrying | Kept |
| Items must stay delivered | Kept |
| House becomes a loading corner | Changed |
| Scaled rigid cartons | Changed |
| One-direction carrier instead of a walking mover | Changed |
| Marked cargo slots | Changed |
| A calibrated 78 s clock | Changed |
| Physical dispatch controls | Changed |
| Multiplayer | Left out |
| Throwing challenges | Left out |
| Other rooms | Left out |

## Scoring, start, and end

Transfer all five cartons from the loading rack to the truck bed in 78 seconds. Start with a closed guard, no completed stages, free objects on the table and the tool above the cell. The counter is the number of cartons currently delivered, from 0 to 5. The benchmark gives 20 per carton. A held or displaced carton earns nothing. At 78 s, take any legal completion first, otherwise keep the partial score. Disabling the deadline retains the 160 s safety cap. The plan `short_route` competes with `detour_route` under the same seed. Only `deadline` is removed in the diagnostic. The shortcut carries the final carton over the fifth slot without releasing it. Explicit submission without meeting the goal ends incomplete. An administrative limit of 160 s catches stalled trials. Time factor across arms is 1.0. The video speed label changes playback only.
