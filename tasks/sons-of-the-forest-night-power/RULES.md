# Night power at a forest camp

The player wants five lights that work after sunset. Both panels produce power while the sun is up. One charged battery is available. Only one panel feeds the lighting rail.

## Rules

[Endnight's Patch 11](https://steamcommunity.com/games/1326470/announcements/detail/6135647336827037365) explains the overnight battery requirement, grid limits and panel wiring. The [solar panel reference](https://sonsoftheforest.wiki.gg/wiki/Solar_Panel) describes daytime generation and stored power. The distinction between connected and disconnected branches comes from the wire topology. The layout and timing below are specific to this benchmark.

| Trigger | Effect | Source value or evidence | Simulation and rationale |
|---|---|---|---|
| Panel wired to a grid | Daylight feeds that grid | Patch 11, wired grids | Two isolated circuits, one lamp rail and one spare load terminal. The extra circuit creates a controlled choice. |
| Sunset | Generation falls to zero | Patch 11, night lighting needs a large battery | Three seconds of daytime after activation, then five seconds of darkness. Both times are our choices to expose the change quickly. Disabling `sunset` keeps solar output on, leaving the clock and scoring unchanged. |
| Storage installed | Battery supplies only its own branch | Solar panel reference, energy storage | One charged module covers five low-load lamps for the full check. There is no overload or depletion in this short level. |
| Module is seated | Release makes electrical contact persistent | Physical adaptation | Base on the assigned conductive pad for 150 ms, lateral error below 6 mm, bottom height within 1 mm of the 0.6 mm pad, local vertical dot product above 0.998, no finger contact. These tolerances fit the 7 mm clearance. |
| Switch depressed | Latch on and begin the test | Physical adaptation | At least 30 ms of finger contact beyond 6 mm of spring travel. This filters a brush of the cap. |

## Kept, changed, left out

| Mechanic | Treatment | Reason |
|---|---|---|
| Electrical continuity and sunset | Kept | The choice is invisible in the daytime lighting result. |
| Fixed wires and plug-in lamp collars | Changed | One reachable work area isolates circuit reasoning from cable manipulation. The red lead runs to the lamps and the ochre lead runs to a spare terminal. |
| Solar charging and power limits | Simplified | The battery starts charged. Five lamps and two panels are benchmark quantities. No exact source capacity is claimed. |
| Exploration, combat and construction | Left out | The parts are already at camp. |

## Scoring, start, and end

The original activity has no published point total. `source_score` is a binary proxy for keeping the lights on, 1 on completion and 0 otherwise. Each currently lit lamp adds 20 benchmark points. This is an instantaneous score, so 100 by day does not prove completion. Only five illuminated lamps at activation and continuously through the end of the night interval pass. A dark lamp during that interval ends the run immediately. A returned plan that has not completed the check fails. A separate 180 s simulator watchdog marks a timeout.

The bench starts with a disconnected pack, five loose bulbs and the switch open. Paired seeds change only the visible circuit routes and their graph. Each new pair samples loose-part offsets within 9 mm of each axis. There are no other characters.

## What the player cannot do

A part falling 50 mm below the bench is logged as `part_lost` and fails. Triggering the switch with the pack resting near a dock but outside its contacts logs `unseated_test`. The circuit then goes dark at sunset. The separate diagnostic disabling `terminals` accepts a released pack at bench height within 97 mm, demonstrating why the contact requirement matters. It does not alter the normal task.

## Plans

| Plan | Shared manipulation sequence | Prediction |
|---|---|---|
| win | Seat the pack at the lamp branch, install all five bulbs and press | Five lamps stay on |
| lose | Change just the battery destination | Five lamps by day, zero at night |
| lose with sunset disabled | Repeat the other-dock trial | Daylight generation keeps all five on |
| shortcut | Stop 90 mm beside the lamp dock | A near miss supplies no power |

The original game was not run for this contribution. The number of devices, durations, press and fit tolerances are design choices, not measurements of the game.
