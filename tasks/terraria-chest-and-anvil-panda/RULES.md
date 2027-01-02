# Terraria · A chest and an anvil

Work at a Furnace and a Work Bench with just enough stock for two items. Making the first one is easy. Making it without spending the metal needed by the second is the decision. This is a constrained crafting order drawn from sandbox play. Terraria has no named level, compulsory order, round timer or points table for this activity.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| Smelting | Iron Ore reaches the Furnace | Consume ore and create an Iron Bar | 3 → 1 | [Iron Ore](https://terraria.wiki.gg/wiki/Iron_Ore) | 3 → 1 | Each rigid tray carries three visible chunks as a stack |
| Chest | Submit wood and two bars at the Work Bench | Consume both materials and make a Chest | 8 wood + 2 Any Iron Bar → 1 | [Generic furniture](https://terraria.wiki.gg/wiki/Generic_furniture) | 8 + 2 → 1 | A tied billet group represents four units of wood |
| Metal substitution | Choose the two Chest bars | Iron, Lead and one of each all work | 2 of either or 1 + 1 | [Example with a Chest](https://terraria.wiki.gg/wiki/Alternative_crafting_ingredients) | Same | The mixed pair must succeed here |
| Anvil | Submit the remaining bars at the Work Bench | Consume five of one metal and make the corresponding anvil | 5 Iron or 5 Lead → 1 | [Pre-Hardmode Anvils](https://terraria.wiki.gg/wiki/Pre-Hardmode_Anvils) | Same | Only Iron can reach five in this stock |
| Stock | Start | The robot has enough material for exactly one complete order | Varies | Own choice | 9 ore, 2 Fe, 2 Pb, 8 wood | Makes the first allocation irreversible without mining again |
| Access | Pull the loaded drawer | Expose the first tray and enable recipes | Inventory access | Own choice | Contact below 40 mm and above 100 mm of rail travel | Physical opening replaces an inventory click |
| Feed | Carry a tray to the mouth and push it into the Furnace | Admit the three ore pieces as one lot | Craft while nearby | Own choice | More than 93 mm in the feed direction from a finger-contact sample to another | Dropping a tray directly at the far end cannot smelt it |
| Commit | Press the spring-loaded cap with a finger | Evaluate one Work Bench recipe | Craft selection | Own choice | Stroke over 16 mm, rearm below 9 mm | Separates arranging stock from committing to a choice |
| Order | Finish three smelts, then one Chest, then one anvil | Unlock the next stage | Any feasible order | Own choice | 3 + 1 + 1 | A fixed request forces a decision while both Chest materials are still available |
| Collection | Move the two finished goods to the teal strip | Credit each item while it rests there | Items enter inventory | Own choice | Two distinct products at once | Both must be retrieved and delivered |
| Rejection | Submit five bars of mixed metal | No anvil, no inventory change, end this order | Recipe unavailable | Own choice | One final submission | No fresh resources can rescue the order. The game would let play continue |
| Budget | Simulated clock expires | End unfinished | None | Own choice | 420 s | Stops stalled controllers, including the idle policy |

## Kept, changed, left out

| Area, thing, or mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Furnace | Kept | Only this station smelts ore |
| Work Bench | Kept | Both finished items require it |
| Iron Ore | Kept | Nine pieces in lots of three |
| Wood | Kept | Two bundles totaling eight units |
| Iron and Lead Bars | Kept | Separate stocks with different uses, marks, colors and masses |
| Three-to-one conversion | Kept | Each smelt consumes exactly its input |
| Chest | Kept | Wooden body, metal fittings and correct ingredients |
| Alternative ingredient group | Kept | A mixed Chest is valid |
| Iron and Lead anvil recipes | Kept | Each uses five of a single metal |
| Spending removes ingredients | Kept | A consumed bar cannot count again |
| Inventory and stacks | Changed | Finite physical storage, grouped wood and ore, individual bars |
| Station proximity | Changed | Move the stock to the station by hand |
| Selecting and executing recipes | Changed | Fixed order with drawer, feed and plunger |
| Collecting crafted items | Changed | Collect both on the rear strip |
| An unavailable recipe | Changed | Mixed anvil stays unavailable and ends the benchmark attempt |
| Player and viewpoint | Changed | A physical robot in a 3D workshop takes over player interactions |
| Gathering more materials elsewhere | Left out | Starts at the stations with the full inventory |
| Placing and using furniture in the world | Left out | Ends on collection |

10 kept, 6 changed and 2 left out. Counting a change as half gives 13/18, about 72%. This estimates coverage of the selected crafting activity only.

## Scoring, start, and end

- The source measure counts successful recipe outputs cumulatively, including smelted bars later spent. Terraria has no native crafting points counter. The display reads 0–5. A rejected press adds zero and never invents a penalty.
- The benchmark awards 20 per successful smelt and 20 per finished item currently settled on the teal strip. Removing a delivered item removes its 20. A crafted item on the bench has no delivery credit.
- The drawer starts shut. The right-hand stock varies by seed. The two wood bundles initially occupy the collection strip.
- Finish with the Chest and anvil simultaneously settled on the strip and the hand clear. At most one of each can be made.
- The failing plan ends on `mixed_metals`. A fifth arrival that leaves only four different bars at the press ends the scripted exploit probe with `four_distinct`. A missing ingredient on an ordinary incomplete press leaves the order open. A transport failure, timeout or policy return before completion cannot win.
- All three robots use game-time factor 1.0. They have different travel speeds but the same layout, recipes and deadline. Time advances on control steps only. There is no waiting for real furnace heat in this recipe system.

## Evidence of a physical operation

[The detector](env/detect.py) checks contact pairs, orientation, motion and position. A carry needs both pads, only finger contacts and a center higher than 812 mm in world coordinates. A settled object needs bench support alone, height error at most 4 mm, local up dot world up at least 0.995 and squared six-component spatial velocity at most 0.0025 for 22 consecutive 10 ms samples. The velocity test is a numerical rest heuristic combining linear and angular components. The clear-hand gate uses a finger midpoint above 808 mm. A cap contact can submit a recipe with the hand low.

The feed starts with the tray resting near the mouth (y above −448 mm, within 40 mm of the lane). The tray must finish within 37 mm by 42 mm of the furnace target in x and y. A settled center counts at the Work Bench for |x| < 185 mm and −550 < y < −345 mm. Delivery uses |x| < 177 mm and |y + 613 mm| < 39 mm. The benchmark defines all detector tolerances in metres and seconds. The physics runs continuously between recipes. At a valid craft the simulator retires the inputs below the floor and instantiates the product at the station. No mass, heat or deformation model connects the two inventories.

## Other characters

None in this single-player crafting order.

## What the player cannot do

`lost_grip` is the prohibited event for a reference carry. During its transport interval losing two-sided support or touching something else ends the trial. The interval is marked by the reference controller. The public controller has no such phase flag and does not get a privileged grasp. All controllers face the same measured carry and station gates. No recipe accepts duplicate identities, unhandled stock or consumed inputs. An agent cannot write body positions or fire a recipe through the public action API.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| `win` | Spend both Lead Bars, reserve five Iron Bars | Both crafts available | 16 matched + 16 extra per robot |
| `lose` | Spend one of each, leaving four Iron and one Lead | Chest succeeds, neither anvil is available | 16 per robot |
| `lose_rule_off` | Repeat the losing commands with `uniform_anvil` disabled | Counterfactual mixed anvil succeeds here | 16 per robot |
| `shortcut` | Move one bar twice when staging five, then press | Four bars cannot make an anvil | 16 per robot |
| Extra diagnostic | Disable `distinct_bars` for the shortcut only | A faulty arrival counter now accepts the same probe | Seed 0 outside the table |
| `nothing` | Hold still | No new items. The simulated budget expires | Seed 0 outside the table |

The inventory after smelting is five Iron and two Lead. Of the 21 unordered pairs of bar identities, only the Lead pair leaves five of one metal. [The rule tests](tests/test_rules.py) enumerate these choices.

## Not found, or sources disagree

The linked recipe tables and the mixed-Chest example agree. No commercial game executable was used to validate edge cases, times, or an exact world seed. The physical conversion, geometry, timeout, stopping conditions and benchmark are original choices.
