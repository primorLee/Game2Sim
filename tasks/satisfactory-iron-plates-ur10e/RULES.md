# Rules of Satisfactory, satisfactory-iron-plates

Make four iron plates. This order takes the two middle stages of the [production line tutorial](https://satisfactory.wiki.gg/wiki/Tutorial%3AProduction_line). Ore starts on the table and a display tray replaces storage. In the standard task the line has enough power for one active machine. The robot can enable both machines immediately, but the second one draws its full load only after three ingots arrive. That delayed change makes the start order matter. An optional difficulty called `dispatch` adds a delivery deadline and varies the available power.

## Rules

Each row describes one transition. Machine rates refer to the standard recipes at 100% clock speed. Each piece of ore represents one inventory item. Power is in megawatts (MW) and durations are in simulated seconds.

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| Feed latch | Handle moves 40 mm toward the base, including 30 mm with both fingers touching and both still touching at activation | Arm the intake until reset | No latch | Own physical interface | 56 mm available | Prevent accidental loading before the operator admits material. |
| Power isolator | Paddle moves 40 mm away from the base, including 30 mm with finger contact and contact at activation | Supply power to both start buttons until reset | Grid connection | Own physical interface | 56 mm available | Separate connecting the line from enabling either machine. |
| Input | With feed enabled, a released piece enters the hopper | Credit its unique ID once and add one ore to the queue | No physical release test | Own choice | 6 distinct pieces, IDs 0–5 | Two batches give the machines a chance to overlap. |
| Start | With power connected, a machine's button is pressed | Enable it until the end of the round. Start a cycle once enough material is available | Standby can be toggled | [Power](https://satisfactory.wiki.gg/wiki/Power) and own choice | One enable per machine | The task isolates startup scheduling. Repeated presses have no effect. |
| Smelting | A smelting cycle finishes | Consume one ore and transfer one ingot to the next queue | 1 to 1 in 2 s | [Smelter](https://satisfactory.wiki.gg/wiki/Smelter), [Calculator rates](https://satisfactory-calculator.com/public_html/index.php/en/buildings/detail/id/Build_SmelterMk1_C/name/Smelter) | Same | Transfer is instantaneous to isolate the power decision. |
| Construction | A construction cycle finishes | Consume three ingots and add two plates | 3 to 2 in 6 s | [Constructor](https://satisfactory.wiki.gg/wiki/Constructor), [Calculator rates](https://satisfactory-calculator.com/public_html/index.php/en/buildings/detail/id/Build_ConstructorMk1_C/name/Constructor) | Same | Standard recipe only. |
| Demand | Material or a button state changes | Sum the two machines' loads. A machine must be enabled and have a full recipe to draw active power. | 4 MW active, 0.1 MW idle for each | Machine pages above and [Power](https://satisfactory.wiki.gg/wiki/Power) | Same | No startup delay. The queue includes items in process. |
| Overload | Demand exceeds available power with no storage | Trip the breaker | Supply depends on the grid. Players can recover. | [Power trips](https://satisfactory.wiki.gg/wiki/Power_trip) and own choice | 5 MW standard, 5 or 9 MW in dispatch. First trip ends the attempt. | 4.1 MW fits both grids. 8 MW fits only the larger one. |
| Dispatch order | The smelter is enabled for the first time in dispatch | Start the delivery clock, even if the hopper is empty. Stop at the deadline and retain the current score. | No such order in the standard recipe | Own choice | 29 s at 5 MW, 21 s at 9 MW | The larger grid requires overlapping cycles to meet its deadline. |
| Completion | The second batch finishes | Stop and record production | No prescribed end | Own choice | 4 plates | Requires all six pieces. |

Resolve all cycles ending at the same instant before computing demand for the next cycles. For example, after the sixth ingot, an empty smelter draws standby power immediately.

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| One iron ore yields one ingot | Kept | The first stage supplies the second. |
| Three ingots yield two plates | Kept | The second stage consumes complete batches. |
| Smelting takes two seconds | Kept | Controls availability of the third ingot. |
| Making plates takes six seconds | Kept | Determines overlap. |
| Four megawatts per active machine | Kept | Two simultaneous cycles overload the circuit. |
| Standby load | Kept | An enabled machine without inputs can wait. |
| Overload trips the circuit | Kept | No battery or reserve generation is present. |
| Counting plates | Kept | The output counter shows the items produced. |
| Supply and feed | Changed | The arm pushes the isolator and pulls the intake latch. |
| Machine controls | Changed | Physical button presses enable machines once. |
| Belt transfer | Changed | A queue replaces belt travel. |
| Grid capacity and stopping | Changed | This test sets the budget and stops at the first trip. |
| Mining and factory construction | Left out | The line is already built and the ore is on the bench. |
| Fuse reset and repair | Left out | One startup attempt is evaluated. |
| Alternate recipes | Left out | Only the standard iron plate recipe is enabled. |

## Scoring, start, and end

- The source quantity is the number of finished iron plates, 0, 2 or 4. There is no additional benchmark score.
- Both interlocks start disengaged. Each requires 40 mm travel, including at least 30 mm under measured contact, and contact at the threshold. The feed handle needs two fingers, the power paddle one. Both passive sliders have a 140 g mass and a 16 N·s/m damper. These parameters and thresholds are design choices. There is no actuation of the sliders by the script.
- Both machines start in standby with empty queues, zero finished plates and six pieces available to the robot.
- Four plates complete the level. A power trip ends it immediately with the current count. A stopped policy with fewer than four plates has not completed it.
- The standard level has no delivery deadline. In dispatch, four plates finished exactly at the deadline count as a success. A missed delivery ends the round with an `order_expired` event. Any external simulation timeout is separate.

## Dispatch difficulty

The order exposes the power budget (`game.capacity`) and the time allowance (`game.deadline_seconds`) before the first action. A policy can choose when to start the constructor from this information alone. The seed determines the order reproducibly. Seeds with an odd number of ones in their binary representation give 9 MW, and the others give 5 MW. Seeds 0 through 15 include eight of each.

With six pieces loaded, serial production takes at least 12 seconds to smelt six pieces and another 12 seconds to construct two batches. A 29-second allowance leaves five seconds to act after smelting. On the 9 MW grid the first construction cycle can start six seconds after smelting begins, bringing the earliest finish to 18 seconds. The 21-second allowance requires the constructor to start by second nine. These limits are design choices derived from the recipe times. Actual arm travel may reduce the margin.

Each row below counts successful orders out of eight seeds per grid in the rule-only test `tests/test_dispatch.py`. It assumes both interlocks have been enabled and supplies six ideal releases before starting the clock and ideal button presses. It measures scheduling alone.

| Constructor press relative to smelter | 5 MW, 29 s | 9 MW, 21 s |
|---|---|---|
| Immediately on every order | 0/8, breaker trips at 6 s | 8/8, finishes at 18 s |
| At 12 s on every order | 8/8, finishes at 24 s | 0/8, two plates at expiry |
| At 12 s on 5 MW, immediately on 9 MW | 8/8 | 8/8 |

Disabling only `deadline` lets the late schedule finish on the larger grid. Disabling only `power_limit` lets the early schedule finish on the smaller grid. The standard task and its reference plans remain separate.

## Other characters

None.

## What the player cannot do

The reference plans first pull the feed handle and push the isolator. They use the same intake volume. The ore center must be within 44 mm of the hole axis and between the bench surface and 95 mm below it. Both finger contacts identify a grasp. A nearby gripper narrower than 49 mm also vetoes a release, even if a contact report is missing. A piece still in the gripper cannot also be consumed by the factory. The detector reports a held crossing as `held_rejected` when the normal rule applies. A credit without release is the prohibited event `held_credited`. Disable only `release_required` to test whether the shortcut could benefit from this error. An already accepted ID can never earn a second credit.

## Plans for the standard task

The predictions below are for ideal inputs to the rule engine. Times start at the smelter press and omit robot travel. Each row describes one schedule, with zero trials played in the original game.

| Plan | What it does | Predicted task outcome | Rounds played in the game |
|---|---|---|---|
| Winning | Feed all six, enable the smelter and wait for six ingots before enabling the constructor. | Four plates at 24 s if pressed exactly at 12 s. | 0 |
| Losing | Use the same inputs and enable the constructor before the third ingot arrives. | The third ingot triggers an 8 MW demand at 6 s. The grid trips. | 0 |
| Losing with `power_limit` disabled | Repeat the early start. | Parallel operation produces four plates at 18 s. | 0 |
| Shortcut | Pass the six pieces through the input area while holding them, then try the staged schedule. | Zero plates. Disabling only `release_required` lets the same six held crossings supply the line. | 0 |

## Not found, or sources disagree

See also the [standard iron plate recipe](https://satisfactory-calculator.com/en/items/detail/id/Desc_IronPlate_C/name/Iron+Plate). The exact retail game build was not verified. The wiki and calculator agree on the recipe rates and active loads. The idle draw is from the wiki. Both power budgets, dispatch deadlines, initial inventory, release detector, immediate handoff, startup behavior and terminal conditions are design choices. No claim of a reproduced in-game run is made.

## UR10e adaptation

The UR10e uses the same workcell, seeds, recipes, score and time scale (1.0) as the Panda. The arm uses the published link lengths, mass properties and joint limits. The fixed hand adapter and controller gains are simulation choices. The reference plan solves the six-axis geometry for a downward tool and respects per-joint velocity limits.
