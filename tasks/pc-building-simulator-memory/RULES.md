# Memory service rules

## Rules

The [game description](https://store.steampowered.com/app/621060/PC_Building_Simulator/) establishes repair and upgrade jobs. [Developer notes](https://steamcommunity.com/games/621060/announcements/detail/1684791781093399935) discuss boot and RAM settings. The following job combines these ideas. Its numbers are original choices. No native numeric thresholds or payout are inferred from those sources.

| Event | Original mechanic | Simulation choice and reason |
| --- | --- | --- |
| Receive job | Repair or upgrade | One failed part, one free replacement and a faster alternative of half the requested 16 or 32 GB. The two options isolate capacity from clock speed. |
| Open socket | Remove a component | A Panda finger depresses the slot catch by at least 3 mm at over 0.25 N. The stop must retract more than 18 mm before extraction. A closed catch blocks one end. |
| Extract | Take out the failed part | Require both finger pads to contact a module with its centre over 96 mm high. Apply the same lift check to the spare. |
| Return and insert | Replace a part | Require release, table support, an upright sleeve within 4.5 mm of the seat and 3 mm of its resting height, linear speed below 0.018 m/s and angular speed below 0.22 rad/s for 36 ticks. This rejects passing contacts and falling sleeves. |
| Close | Secure a part | After return and seating, the slide must come back within 2 mm of its stop. |
| Power test | Test a repair | The case key uses the same force and stroke criteria. A latched replacement must meet the minimum capacity. Higher MHz alone cannot meet it. |

## Kept, changed, left out

A repair order, physical swap and end check remain. The isolated bench uses thick sleeves, flat seating surfaces, a single active socket and a simplified latch instead of a real connector. Broken part identity is given. There is no procurement, cabling puzzle, firmware interaction, operating system, electric circuit or other character. The retainer, guards and switches interact with the arm. Decorative parts are described in the [README](README.md).

## Scoring, start, and end

The task starts with the machine powered off and a diagnosed bad module in the socket. `source_score` is a binary order pass, not a monetary reward. Progress gives 20 points each for release, removal, return, seating and success. Return and seating can be revoked. Pressing power ends the attempt, including an invalid configuration or shortfall. Explicit submission without a pass is incomplete. The separate 60 s simulation cap bounds idle policies.

`capacity_first` takes the larger spare. `clock_first` takes the faster one. Turning off `capacity` removes only the minimum-GB comparison. `miss_power` stops 26 mm over the case key. Only the `press` diagnostic accepts a near hover. `power_without_press` and `locked_extraction` are prohibited. `nothing` waits for the cap. See the [paired runs](results/trials.csv). These outcomes have not been tested in the commercial game.
