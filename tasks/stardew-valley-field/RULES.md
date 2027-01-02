# Rules of Stardew Valley, stardew-valley-field

The player starts the morning on a farm that is already running. Some plots hold ripe parsnips, and the others need water. The can holds little and has to be filled again at the water. The day ends at a fixed time, so detours cost the harvest.

The pages in the table were read on 31 December 2026. @LiankangZhou checked the numbers of the game in this table in the original game: 40 uses, one action fills the can, one use for one tile, an empty can waters nothing, 35 g, and a day from 6 am to 2 am in about 14 minutes.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `can_charges` | The can stands on the stone under the spout, and the pump button is held down for 0.5 s | The can is full | 40 uses for the first can, refilled at any water or a well | **source**: [Watering Cans](https://stardewvalleywiki.com/Watering_Cans), [Gamer Empire](https://gamerempire.net/stardew-valley-how-to-fill-watering-can/), [ScalaCube](https://scalacube.com/blog/stardew-valley/how-to-refill-your-watering-can-in-stardew-valley). ScalaCube says that one action fills the can | 3 plots | **own choice**: the field has 9 plots instead of dozens, and a filling still has to run out |
| `water_per_plot` | The water from the tilted can reaches 80 % of the soil of a plot | The plot is wet, and one charge is gone | 1 use for 1 plot | **source**: [Watering Cans](https://stardewvalleywiki.com/Watering_Cans), 1 charge for 1 tile at the lowest level | 1 | |
| `can_runs_dry` | The can is tilted over a plot while it is empty | Nothing | An empty can waters nothing | **source**: known from playing the game | the same | |
| `parsnip_price` | A harvested parsnip lies in the bin, let go of and at rest, for 0.5 s | Gold goes up | 35 g, base quality | **source**: [Parsnip](https://stardewvalleywiki.com/Parsnip), [run-digital](https://stardew-valley.run-digital.com/en/items/parsnip/), [Stardew Price DB](https://stardewpricedb.com/item/parsnip/) | 35 g | |
| `day_end` | The clock reaches the end of the day | The level ends | 6 am to 2 am, 7 s for 10 minutes, about 840 s | **source**: [Day Cycle](https://stardewvalleywiki.com/Day_Cycle), [The Escapist](https://www.escapistmagazine.com/stardew-valley-day-length-real-time-explainedn/), [GINX](https://www.ginx.tv/en/day-how-long) says 14.3 minutes | 420 s | **measured**: halfway between the slowest win (369.2 s) and the fastest loss (476.2 s, without a clock) on seeds 100 to 115 and 200 to 215, with the can in the gripper and the roots in the soil. Nine plots and one robot are a small part of a day on a farm. With the original 840 s even the losing plan (547.8 s at most) would finish, and the level could not tell the plans apart. Checked on seeds 400 to 415, which were not used to choose it: winning plan 16 of 16, losing plan 0 of 16 |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Watering, refilling, harvesting, shipping | Kept | They are the part |
| End of the day | Kept, shorter | See `day_end` |
| Gold on the next morning, [Sprinkler guide](https://stardewvalleysprinkler.com/post/stardew-valley-how-to-sell-crops-a-farmers-complete-guide) | Changed: counted when the parsnip lies in the bin | The level ends with the day |
| The watering can as a held tool | Kept: the gripper holds the can, and it stands in a holder on the robot during the harvest | Changing tools takes time here, in the game it takes none |
| Carrying many crops in the backpack | Changed: one crop in the gripper | The robot has no backpack |
| Harvesting with one button | Changed: the robot grips the stem and pulls the root out of the soil | What the player does with a button, the robot does by hand |
| Energy | Left out | One small field is a small part of a day, and the level is about time |
| Buying, seeds, growth over several days, quality, weather, upgrades | Left out | One day of a running farm |
| Combat, fishing, villagers | Left out | Not in this part |

## Scoring, start, and end

- Score of the game: gold from shipped parsnips, in g. 105 g for 3 parsnips
- Benchmark score: the share of the 9 plots that are finished, from 0 to 100. Gold does not count watering, so a field without any water would score as high as a finished one
- Start of a level: 9 plots with different plants. 3 hold parsnips that were planted days ago and are ripe today. 6 hold young plants that only need water today and are not harvested. Empty can, robot in front of the field. The seed chooses which plots are ripe, where and how each parsnip stands, and where the pump and the bin are
- The level is completed when: every dry plot is wet and every parsnip is shipped
- The level is lost when: the day ends first
- Time limit, and whether the game has it or you added it: the game has it, its length here is ours

## Other characters

None.

## What the player cannot do

- `sprayed_empty`: water a plot with an empty can
- `shipped_without_harvest`: get a parsnip into the bin that the gripper never held, such as by pushing or flinging it

## Plans

@LiankangZhou has played the original game. The table counts only rounds that were played to compare these plans, and there is none.

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning | Goes to the pump only when the can is empty | not compared | 0 |
| Losing | The same work in the same order, but fills the can before every plot | not compared | 0 |
| Shortcut | Never goes to the pump and tilts the empty can over every plot | impossible | 0 |

## Not found, or sources disagree

- Guides disagree on what happens to a crop that stays dry for two days. This does not matter within one day, so no rule uses it.
- Whether harvesting by hand costs energy.
