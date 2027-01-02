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
| Departure | [Version 80](https://steamcommunity.com/games/1966720/announcements/detail/516365152240535510) describes pushing the lever to leave and pulling it to land. A [community guide](https://steamcommunity.com/sharedfiles/filedetails/?id=3085981623&l=schinese) describes automatic departure by midnight on an ordinary day. | We adapt departure to a **vertical pull** with both fingers touching the knob through the 65 mm threshold of a 90 mm spring travel. This allows the same downward-facing hand to operate the control. Requiring the shutter to be closed is an added interlock. A 134 s deadline, chosen on development layouts, allows one bypass with the supplied controller. Taking two costs too much time. |

## Kept, changed, left out

This comparison covers one return from the exit. It does not include the shop, exploration inside the facility or subsequent sale days.

| Player concern | Implementation | Status |
|---|---|---|
| Move from an industrial facility exit to a waiting ship | Continuous outside route to a receiving bay | Kept |
| Carry scrap all the way back | The mobile arm holds the object by friction throughout the trip | Kept |
| Decide when to risk passing a threat | Short lane past the patrol or a longer bypass | Kept |
| Hear a sound from carried scrap | A picked-up mechanism makes an audible cue | Kept |
| A blind threat responds to a sound location | The patrol heads for the last audible position | Kept |
| A physical encounter can end the return | Patrol contact ends the run | Kept |
| Drop scrap aboard to register collection | A released piece on the ship's deck receives credit | Kept |
| Operate the ship door from a button | Pressing the exposed switch closes the entrances | Kept |
| Initiate departure manually before the automatic cutoff | Actuate the departure control with the robot aboard | Kept |
| Traverse a moon's terrain | A purpose-built twin-lane industrial pad replaces the terrain | Changed |
| Carrying capacity and scrap values | One part per trip and five equally weighted identities | Changed |
| Random chatter and pursuit behavior | A matched pair of assignments and one deterministic machine | Changed |
| Operation of the exit lever and door | Pull upwards, require the doors sealed and enforce a short clock | Changed |
| Drop-induced chatter and other sound sources | No response to footsteps, voice or dropping a part | Left out |
| Enemy groups, combat and evasion by crouching | No combat and a single patrol | Left out |
| Door power and manual reopening | No pressure drain, refill or second button | Left out |

## Scoring, start, and end

The robot starts beside the first part. Eight layouts vary five pickup coordinates and the patrol's initial position. The two seeds in each pair swap only which of positions 4 and 5 rattles. The numbers in the event logs use zero-based item IDs, so those positions are IDs 3 and 4.

`source_score` counts the live set of cargo identities on the deck, from 0 to 5. It is a **progress proxy**. The game's sale prices, cash penalties and profit quota are outside this task. `benchmark_score` is 16 times that count plus 20 for a successful departure. A robot can fail with credit for the pieces still aboard. Loading the same piece repeatedly never creates more than one active credit.

After every 2 ms integration step, contact geometry is recomputed at the integrated pose. For each dwell threshold the first matching sample starts the clock at zero. A reversal cancels a pending transition. The base is aboard only if −0.65 < x < 0.40 and 2.95 < y < 4.75, in metres.

1. Contact takes priority, even at the cutoff. The terminal event is `captured`.
2. At 134 s or later, `departure_timeout` wins over a simultaneous pull. With `departure` disabled, a separate 300 s watchdog yields `watchdog_timeout`. Both record a timeout.
3. A pull with insufficient door travel ends with `door_open`. With the door shut, a pull without all five pieces or with the base outside ends with `incomplete_departure`.
4. Otherwise the pull ends with `departed`. Only this event is a success.

## Comparisons

- `win` and `lose` use identical pickup order, servos and speed settings. Only the decision to detour on hearing the rattle changes. `lose_rule_off` replays `lose` with `hearing` disabled. The rattle, clock and patrol collisions remain active.
- `shortcut` deposits the first item five times by picking it back up four times. The event `duplicate_credit` flags a count exceeding the live set. Disabling `manifest` deliberately exposes this error. `nothing` waits through the deadline.
- `vision_baseline` aligns subsequent pickups from its wrist camera. It decides which matching piece needs the bypass from the sound after pickup four. `fixed4` and `fixed5` use that same visual controller and make a fixed decision regardless of the sound. `both` takes the slow route on both matching loads with the reference controller.
