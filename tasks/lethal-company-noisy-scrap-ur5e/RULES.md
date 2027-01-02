# The last return to the ship

## Rules

This task starts at the facility exit when the scrap is already outside. It ends at the ship's manual departure control, on capture, or when the ship leaves. We use the **solo return** described in [proposal 69](https://github.com/primorLee/Game2Sim/issues/69) as the unit of play. The route and its machinery are original. No map from the game was imported.

The sources below describe play. The numbers in the third column define this benchmark. Where a source gives no number, we say how we chose one. The references were checked on 2 January 2027. No original game build was instrumented.

| Mechanic | Evidence and original numbers | What the simulator measures and why |
|---|---|---|
| Return before night | The [developer description](https://store.steampowered.com/app/1966720/Lethal_Company/) describes returning valuables and a profit quota. It specifies no five-piece target. | Five distinct parts let the robot make several safe trips before facing a choice between two matching loads. Each weighs 105–140 g and has a 50 mm grip width. The 80 mm hand can pick one at a time. |
| Audible pickup | The [v80 scrap guide](https://steamcommunity.com/sharedfiles/filedetails/?id=3699679105) describes a high chance of chattering on pickup and occasional noise when dropped. It gives no exact probability. | Exactly one of the two yellow mechanisms makes a sound. To keep the comparison paired, the assignment survives regrasping. Two fingers must touch the part with its center above 0.84 m for 40 ms. Losing this condition for 40 ms silences it. The sensor supplies a 100 ms synthesized click at 8 kHz while active. |
| Patrol | The [enemy guide](https://steamcommunity.com/sharedfiles/filedetails/?id=3166063685&l=english) describes a blind creature investigating noise, escalating to attack and killing a player. It gives no usable distance in metres. | A blind machine listens every 20 ms. Horizontal distance at most 2.25 m updates its last target. This puts the short route in range and the bypass out of range. It patrols at a target speed of 0.32 m/s and pursues at up to 1.9 m/s, fast enough to intercept the base. At the last target it resumes patrol. A physical contact with any robot body ends the run immediately. Noise alone never ends it. Walls do not attenuate sound. |
| Collection | The [developer's v80 notes](https://steamcommunity.com/app/1966720/announcements/?l=english) tie the collection notice to dropping scrap inside the ship. No settling thresholds are given. | A part must contact the deck, with its center within 0.13 m of x = 0.5545 m and 0.56 m of y = 3.60 m. Neither finger may touch it. Linear and angular speeds must stay below 0.03 m/s and 0.20 rad/s for 0.25 s to exclude bounces. Credit is lost on the first sample that breaks this condition. |
| Ship door | A [community ship guide](https://steamcommunity.com/sharedfiles/filedetails/?id=3219431711&l=french) describes two buttons and a pressure reserve lasting roughly 30 s, with about 6 s to refill. [Another account](https://steamcommunity.com/sharedfiles/filedetails/?id=3061466810) identifies the door controls and takeoff lever. | We use a single spring button and a two-sided shutter because the ship has two entrances. For a valid press, a finger must depress it at least 8 mm for 30 ms with the robot and all five parts aboard. The stroke rearms below 2 mm. An early press is logged and ignored. The 120 N drive commands a 2.15 m stroke over 1.6 s. Physical travel of at least 2.145 m is required, leaving a 5 mm servo tolerance. The two panels share a carriage. Blocking either prevents sealing. |
| Scrap at risk | A [community guide](https://steamcommunity.com/sharedfiles/filedetails/?id=3078124672) describes losing the ship's scrap on a crew wipe. The [scrap guide](https://steamcommunity.com/sharedfiles/filedetails/?id=3699679105) reports different price ranges by item. | In solo play, capture wipes out all value, including cargo already aboard. Leaving the robot behind also loses the cargo. Our original parts have fixed values of 30, 60, 36, 57 and 57 credits. They sum to 240. The identical pair has the same value to avoid revealing the noisy part. These are experimental weights, independent of market prices. |
| Departure | [Version 80](https://steamcommunity.com/games/1966720/announcements/detail/516365152240535510) describes pushing the lever to leave and pulling it to land. A [community guide](https://steamcommunity.com/sharedfiles/filedetails/?id=3085981623&l=schinese) describes automatic departure by midnight on an ordinary day. | Push a passive bar forward. The hinge must reach 0.425 rad out of 0.52 rad. A finger must press against the back of the bar, with the contact normal from finger to bar projecting at least 0.70 onto +X. Both conditions must hold for 30 ms. This excludes a tap on the top surface. The shutter interlock is an added rule. A 134 s deadline, chosen on development layouts, allows one bypass with the supplied controller. Two bypasses take too long. |

## Kept, changed, left out

For one ordinary solo moon day, count 10 kept, 4 changed and 6 left out (60% from memory, with half credit for each change). The first 17 rows describe the narrower return in #69. The last three explain why this task starts too late to cover a full day. The ship shop and later sale days are outside this comparison.

| Player concern | Implementation | Status |
|---|---|---|
| Move from an industrial facility exit to a waiting ship | Continuous outside route to a receiving bay | Kept |
| Carry scrap all the way back | The mobile arm holds the object by friction throughout the trip | Kept |
| Decide when to risk passing a threat | Short lane past the patrol or a longer bypass | Kept |
| Hear a sound from carried scrap | A picked-up mechanism makes an audible cue | Kept |
| A blind threat responds to a sound location | The patrol heads for the last audible position | Kept |
| A physical encounter can end the return | Patrol contact ends the run | Kept |
| Drop scrap aboard to register collection | A released piece on the ship's deck receives credit | Kept |
| Retain the recovered value only if the solo crew survives | Losing the robot forfeits the whole manifest | Kept |
| Operate the ship door from a button | Pressing the exposed switch closes the entrances | Kept |
| Initiate departure manually before the automatic cutoff | Push the lever forward with the robot aboard | Kept |
| Traverse a moon's terrain | A purpose-built twin-lane industrial pad replaces the terrain | Changed |
| Carrying capacity and scrap values | One part per trip and fixed experimental prices | Changed |
| Random chatter and pursuit behavior | A matched pair of assignments and one deterministic machine | Changed |
| Door interlock and deadline | Require both doors sealed and enforce a short clock | Changed |
| Drop-induced chatter and other sound sources | No response to footsteps, voice or dropping a part | Left out |
| Enemy groups, combat and evasion by crouching | No combat and a single patrol | Left out |
| Door power and manual reopening | No pressure drain, refill or second button | Left out |
| Land and reach a facility | Starts outside the exit | Left out |
| Explore rooms and find scrap | Five pieces are already staged | Left out |
| Survive indoor hazards and bring the haul outside | The encounter starts after extraction | Left out |

## Scoring, start, and end

The robot starts beside the first part. Eight layouts vary five pickup coordinates and the patrol's initial position. The two seeds in each pair swap only which of positions 4 and 5 rattles. The numbers in the event logs use zero-based item IDs, so those positions are IDs 3 and 4.

The panel and policy distinguish the number of physical pieces (`cargo`) from the value retained (`value` in observations, `score` in recordings and `source_score` in the results table). Value is the sum of distinct, settled parts. Taking one back removes its price. Each item can count only once. The terminal event retains the physical `manifest` and the amount lost as `lost_value`. Capture or being left behind sets retained value to zero. Pressing the lever against an open door ends the attempt with credit for cargo still aboard. An automatic departure with the robot inside also retains the value but fails the manual departure objective.

The value is a proxy for scrap brought home. Sales, cash fines and quota days are outside this return. We scale it to 80 points and add 20 for a successful manual departure. For example, the first four parts total 183 credits and give 61 benchmark points before capture. On capture, the manifest still contains four pieces while both scores fall to zero. All five parts and a successful departure give 240 credits and 100 benchmark points.

After every 2 ms integration step, contact geometry is recomputed at the integrated pose. For each dwell threshold the first matching sample starts the clock at zero. A reversal cancels a pending transition. For the button, depth below 8 mm or a gap in finger contact resets both the timer and the load check. The next uninterrupted 30 ms determines eligibility. A completed press, even an early one, requires release below 2 mm before another attempt. The base is aboard only if −0.65 < x < 0.40 and 2.95 < y < 4.75, in metres.

1. Contact takes priority, even at the cutoff. The terminal event is `captured`.
2. At 134 s or later, `departure_timeout` wins over a simultaneous push. With `departure` disabled, a separate 300 s watchdog yields `watchdog_timeout`. Both record a timeout.
3. A push with insufficient door travel ends with `door_open`. With the door shut, a push without all five pieces or with the base outside ends with `incomplete_departure`.
4. Otherwise the push ends with `departed`. Only this event is a success.

## Comparisons

- `win` and `lose` use identical pickup order, servos and speed settings. Only the decision to detour on hearing the rattle changes. `lose_rule_off` replays `lose` with `hearing` disabled. The rattle, clock and patrol collisions remain active.
- `shortcut` deposits the first item five times by picking it back up four times. The event `duplicate_credit` flags a count exceeding the live set. Disabling `manifest` deliberately lets the faulty deposit counter open the interlock and approve departure. The actual value still counts only the single item. `nothing` waits through the deadline.
- `vision_baseline` aligns subsequent pickups from its wrist camera. It decides which matching piece needs the bypass from the sound after pickup four. `fixed4` and `fixed5` use that same visual controller and make a fixed decision regardless of the sound. `both` takes the slow route on both matching loads with the reference controller.
