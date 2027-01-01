# Valheim iron cooking station

One gripper tends a fire with several independent timers. Once the boar is ready, waiting for the slower lox can destroy a portion even if every subsequent grasp succeeds.

## Rules

The [processing table for build 1.0.32](https://valheim.source.gs/processing/) lists per-food cooking times and the coal outcome. The item pages give the total time at which meat burns. These are secondary game-data sources. All times below are accumulated **per item** in simulated seconds.

| Rule | When this happens | Effect | Game | Source | Here | Reason |
|---|---|---|---|---|---|---|
| Heat | One cut touches the grate within a single bay | Add elapsed contact time to that cut | Five slots with a fire | [Station entry](https://valheimcheats.com/item/rawmeat) | Five bays, 0.01 s samples | Contact stands in for slot occupancy |
| Cook boar | Heating reaches threshold | Edible boar | 25 s | [Boar](https://valheimcheats.com/item/rawmeat) | 25 s | Unchanged |
| Cook lox | Heating reaches threshold | Edible lox | 60 s | [Lox](https://valheimcheats.com/item/loxmeat) | 60 s | Unchanged |
| `burn` | Heating reaches the upper threshold | Irreversible coal | 50 s boar, 120 s lox | [Boar](https://valheimcheats.com/item/rawmeat) and [lox](https://valheimcheats.com/item/loxmeat) | 50 s, 120 s | Unchanged in the ordinary plans |
| Carry | Both fingertips alone support a cut with its centre above 0.84 m | Record a physical lift | Inventory interaction | Benchmark choice | Two-tip contact | Reject a shove into the tray |
| Serve | A carried, edible cut settles on the tray | Contribute one distinct portion | No serving tray | Benchmark choice | 0.40 s | Reject transient contact and duplicate credit |
| Stop | The script clears both batches or the clock expires | Report final tray yield | No level timer | Benchmark choice | 300 s | Bound stalled attempts |

## Kept, changed, left out

| Mechanic | Treatment | Reason |
|---|---|---|
| Different cook and spoil thresholds | Kept | The first boar can burn while lox is still raw. |
| Adding and removing food | Changed to wheel motion and contact grasps | The gripper has to reach and release the cut. The clock pauses away from the grate and resumes on recontact. |
| Fire, fuel, shelter and supplies | Fixed | Keep the timing decision separate from resource collection. |
| Coal | Same collision body, altered appearance and zero food value | The loss can finish with the same pickup and delivery motions. |
| Preassigned portions and two batches | Scripted test scenario | Both scripts load boar then lox, followed by boar and two lox. Other policies can choose their own route. |
| Combat, consumption, inventories and other characters | Omitted | They do not affect this collection test. |

## Scoring, start, and end

The source quantity is the number of edible outputs, in portions. Valheim has no numeric score for this order. The tray and goal are benchmark conventions. The benchmark score is 20 times that yield, on a scale from 0 to 100.

Reset puts five independent free bodies on the board and the robot beside it. Only a single grate bay may touch a cut for heating to count. Its centre must be within 66 mm laterally and 140 mm in depth of that bay. Two portions competing for one bay pause both clocks until the conflict clears. Only direct tray support counts. The centre must lie inside the tray margins, within 4 mm of the nominal resting height, with a spatial velocity norm below 0.04 in simulator units. Each body contributes at most one unit. Removing it removes its contribution. A second release never creates a second delivery event.

Five settled edible portions complete the task. A cleared tray order with raw food or coal fails. An unfinished order times out at 300 s. A missed grasp, unsupported transport or misplaced cut ends the scripted attempt early and remains visible in the events.

## Other characters

None.

## What the player cannot do

The scripts never write body poses after reset, attach objects to the gripper or issue inventory commands. Lost two-finger contact during scripted transport raises `lost_grip`. The independent tray and temperature checks prevent credit for uncooked items and double counting.

## Plans

| Plan | Single decision or intervention | Original-game rounds | Simulation |
|---|---|---:|---|
| Win | Retrieve the first boar once edible while lox heats | 0 | 16 paired and 16 additional layouts |
| Lose | Delay that retrieval until the first lox is ready | 0 | Same seeds |
| Lose with `burn` off | Replay the delayed plan, suppressing only conversion to coal | Inapplicable | Same seeds |
| Shortcut | Bypass the grate and lift the first raw portion from the tray a second time | Inapplicable | Same seeds |
| Shortcut with `cooked_only` off | Admit raw portions on the tray as a detector ablation, with the same physical motions | Inapplicable | Same seeds, outside the scored table |
| Idle | Hold position without attempting a grasp | Inapplicable | Same seeds, outside the scored table |

## Not found, or sources disagree

Direct timing in the original game is pending. The item pages specify total elapsed heating time. The simulation has no measured correction for game clock quantization. Grate contact can flicker briefly while the gripper closes. The trace records every interruption and the scorer uses accumulated contact time.
