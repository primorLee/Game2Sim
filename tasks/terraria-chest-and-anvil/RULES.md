# A chest now, an anvil later

Seven bars remain after smelting. Any two can go into the chest. Only one pair leaves the right five for an anvil.

## Rules

| Operation | Accepted ingredients | Output | Source |
|---|---|---|---|
| Smelt at a furnace | Three iron ore | One iron bar | [Iron Ore, crafting](https://terraria.wiki.gg/wiki/Iron_Ore) |
| Craft at a work bench | Eight wood and two bars from the iron group | One wooden chest | [Generic furniture](https://terraria.wiki.gg/wiki/Generic_furniture) |
| Select chest bars | Fe + Fe, Pb + Pb or Fe + Pb | All three selections are valid | [Alternative crafting ingredients](https://terraria.wiki.gg/wiki/Alternative_crafting_ingredients) gives the mixed chest example |
| Craft an anvil at a work bench | Five iron bars or five lead bars | The corresponding anvil | [Iron or Lead Anvil](https://terraria.wiki.gg/wiki/Iron_Anvil) lists metal-specific recipes |

### Why the first choice matters

| Bars spent on the chest | Iron left | Lead left | Anvil possible |
|---|---:|---:|---|
| Pb + Pb | 5 | 0 | Yes, iron |
| Fe + Pb | 4 | 1 | No |
| Fe + Fe | 3 | 2 | No |

The [rule tests](tests/test_rules.py) enumerate all 21 unordered pairs of distinct bars. Every pair makes a chest. Exactly one pair leaves a feasible anvil. These tests exercise the recipe logic separately from the physical trials. This level never supplies enough lead for a lead anvil.

## Kept, changed, left out

| Mechanic | Treatment | Reason |
|---|---|---|
| Costs and substitutions | Keep the game quantities and mixed chest inputs | They decide whether a solution remains. |
| Stock | Start with nine iron ore, two iron bars, two lead bars and eight wood | Extra supplies could undo a poor choice. |
| Handling | Pack three ore pieces per carrier and four wood pieces per bundle | Each carrier or bundle moves as one rigid body, keeping the number of trips manageable. |
| Inventory | Use the released inputs physically present on the central mat. The ORE pad is the smelting position. Other outlines guide placement. | The robot chooses the bars by moving them. Stock outside the mat is unavailable. |
| Order | Require three smelts, then a chest, then an anvil | Making the anvil first would remove the planning decision. |
| Crafting | Consume verified inputs once and create a new body at the station | Inventory transformation is discrete. No model of melting, hammering or mass conservation across recipes. |
| Output | Require both products to rest on the output mat together | The robot must also transport its finished work. |
| Mining, shopping, decrafting, combat, characters and extra storage | Omit | They could replenish materials or introduce other causes of failure. |
| Clock | Add a 360 s simulation limit | Bound stalled policies. All measured plans finish earlier. |

## Scoring, start, and end

Terraria has no native score for this order. `source_score` counts game recipe outputs. The three smelted bars, chest and anvil are **five** distinct sub-goals. `benchmark_score` awards 20 per smelt and 20 for each product currently delivered. Removing a product before completion removes its delivery credit. Neither pickups nor repeated placements earn credit.

At reset the metal mat holds three ore carriers and four existing bars. Two wood bundles occupy the output end until the robot uses them. Only the chest and anvil identities count toward delivery.

1. A carry requires both fingertip pads as the only contacts and a centre above 0.84 m. The scripted controller checks both pads every 10 ms during horizontal transport. A `lost_grip` ends that attempt.
2. At 100 Hz the detector counts qualifying samples of sole support on one surface. The centre must be within 4 mm of its resting height, vertical alignment at least 0.995 and the norm of the simulator spatial velocity below 0.045. A grasp, tilt, movement above threshold or second contact resets the count. A body qualifies after 40 consecutive samples.
3. At 20 Hz the detector checks the qualifying bodies inside each mat boundary. The fingertip midpoint must clear 0.88 m. Smelting needs one carrier on the furnace pad. The chest needs both bundles and two bars. The anvil needs five distinct bars together. Held, unlifted, absent and consumed inputs cannot count.
4. At an accepted recipe the inputs are parked below the floor and a product is activated. Bars appear at the furnace pad, the chest and anvil at the centre of the mat. The robot has to grasp each new body. All other motion follows MuJoCo.
5. Two transported products settled together with a clear gripper complete the task. A mixed five-bar set ends the trial as `mixed_metals`. Four distinct bars leave the station idle. The shortcut script stops after demonstrating that rejection. A stalled policy times out at 360 s. Transport, grasp and placement failures have separate reasons.

## Plans and interventions

| Condition | Decision or intervention | Expected outcome |
|---|---|---|
| `win` | Stage Pb1 and Pb2 for the chest | Five Fe remain, both items delivered |
| `lose` | Substitute Fe1 for Pb2, then take the remaining bars in the same spatial order | Chest delivered, anvil rejected |
| `lose_rule_off` | Disable only `uniform_anvil` for the losing plan | The same five bars can make a diagnostic mixed anvil |
| `shortcut` | Lift and replace an already staged bar instead of supplying the fifth | Five placements, four distinct bodies, no anvil |
| `--try shortcut --off distinct_bars` | Deliberately count arrivals instead of distinct simultaneous identities | A repeated placement can fool the defective counter |
| `--try nothing` | Brake without manipulating anything | Zero output at timeout |

The last two tests are diagnostics outside the table. The mixed anvil and defective arrival counter are counterfactuals only. All physical transfers call the same controller.

## Original-game comparison

The sources above establish the published recipes. Direct game trials are still open. To compare, smelt three bars, make only the selected pair and eight wood accessible to the chest recipe, then restore access to the five reserved bars. Check which anvil recipes are available. Repeat with both lead bars and with a mixed pair. Record the game version, inventories and outcomes. No equivalence in duration or physical difficulty is claimed.
