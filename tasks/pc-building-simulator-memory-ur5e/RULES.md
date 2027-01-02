# PC Building Simulator · Universal Robots UR5e

## Rules

Sources: [PC Building Simulator](https://store.steampowered.com/app/621060/PC_Building_Simulator/) and [Developer notes on startup and memory settings](https://steamcommunity.com/games/621060/announcements/detail/1684791781093399935). The room and fixture are original. The sources describe the activity, not the exact layout. All geometry, thresholds and scoring conversions below are benchmark choices unless identified as recipe data.

Orders request 16 or 32 GB. The trial card lists options by slot with GB and MHz, not a correct-answer flag. The red module must be returned to the central spare position. A healthy part must then occupy the original socket. Thick rigid sleeves allow parallel-jaw handling. The cyan release physically slides. It enables the service state rather than simulating a DIMM snap fit.

| Evidence | Test and purpose |
|---|---|
| Cover | Finger contact while the shutter travels over 75 mm. The panel initially obstructs a top grasp. |
| Handle | Both jaws on the handle near its start (under 13 mm travel) and again past 43 mm. A single poke is insufficient. |
| Button | Finger contact above 0.005 N with travel over 6 mm. Re-arm under 2 mm, so holding is one stroke. |
| Lift | Require the two jaws on the same dynamic object above 103 mm after the interlocks. A tabletop shove is insufficient. |
| Seat | Body centre within 6 mm per horizontal axis and 2 mm of the nominal height, upright cosine above 0.992, translation components below 0.018 m/s and angular components below 0.15 rad/s. Require direct surface support, no other body contact, and eight 50 Hz samples. This excludes flyovers and drops still in motion. |
| Loss | Losing a seat revokes its live credit. An accepted furnace feed cannot be spent twice. |

Push the service cover aside, pull the captured socket release and press the case power key. Both mechanical interlocks must register before a lift can count. A spring button or sliding handle can move without earning credit. Sensors use measured geometry and contact, never the plan name. No attachment constraint carries a prop.

## Kept, changed, left out

One ordinary round reduced to the proposed part. Counts in order: 5, 6, 3.

| Element | Treatment |
|---|---|
| Customer order | Kept |
| Removal of bad part | Kept |
| Replacement choice | Kept |
| RAM capacity | Kept |
| Power and test | Kept |
| One repair station | Changed |
| Two spare choices | Changed |
| Sleeved rigid DIMMs | Changed |
| Mechanical service guard | Changed |
| Logical POST | Changed |
| Pass in place of payment | Changed |
| Parts shopping | Left out |
| Full PC disassembly | Left out |
| Operating system installation | Left out |

## Scoring, start, and end

Remove the faulty module, pick a replacement that meets the capacity request, then run the power-on check. Start with a closed guard, no completed stages, free objects on the table and the tool above the cell. The displayed order pass is binary. Give 20 benchmark points each for release, extraction, return, seating and successful POST. A power stroke ends the attempt even on a failed test. The order must pass while the returned and installed components are both released and stable. The plan `capacity_first` competes with `clock_first` under the same seed. Only `capacity` is removed in the diagnostic. The shortcut swaps the memory but stops above the power button. A complete swap does not by itself pass POST. Explicit submission without meeting the goal ends incomplete. An administrative limit of 160 s catches stalled trials. Time factor across arms is 1.0. The video speed label changes playback only.
