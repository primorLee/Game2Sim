# Rules of Potion Craft: Alchemist Simulator, potion-craft-alchemist-brew-stretch3

In *Potion Craft: Alchemist Simulator* (v2.0.2), the player stands at an alchemist's workbench and physically interacts with herbs, a stone mortar and pestle, a cast-iron cauldron with a stirring spoon, a water ladle/ewer, and hearth bellows to steer a potion bottle across an illustrated parchment Alchemy Map toward a requested potion effect. Skull-and-bone hazard patches on the map drain the bottle's health if crossed and ruin the batch when health hits zero, so the alchemist must plan the grinding and ingredient order ahead of time, overshoot safely around the bones, dilute with water back onto the dead-center Tier III ring, and pump the bellows to infuse the potion.

All public sources below were checked against version 2.0 / 2.0.2 of the game.

## Rules

Each rule is written as a physical event that a detector observes and the state change it causes in `env/rules.py`.

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `starting_health` | A brewing round begins at the center `(0, 0)` of the Water-base Alchemy Map | The potion bottle starts at full health | `1.0` (`100%` liquid fill in the bottle icon) | **source**: [Potion Craft Wiki — Bones][bones] and [potioncraft-plotter-web `game-settings.ts`][plotter] | `1.0` | Same |
| `herb_cardinal_paths` | One of the four starting garden herbs is queued in the cauldron | `Waterbloom` moves East (`+X`), `Firebell` West (`-X`), `Windbloom` North (`+Y`), and `Terraria` South (`-Y`) | Up to `10` map units extent per ingredient (`MAX_INGREDIENT_EXTENT = 10`) | **source**: [Waterbloom][waterbloom], [Firebell][firebell], [Windbloom][windbloom], [Terraria][terraria], and [`game-settings.ts`][plotter] | Base unground vectors `(±4.25, 0.30)` and `(±0.30, ±3.85)` (`4.26` and `3.86` units unground; `8.52` and `7.72` ground), rotated by `±0.045 rad` per seed | Linearized two-segment vector form of the game's gently curved herb paths so 160 seeded recipes stay analytically solvable |
| `unground_herb_scale` | An herb is dropped straight into the cauldron without mortar grinding | Its queued alchemy-map vector keeps its short base reach | `1.0x` (uncrushed start of the ingredient curve) | **source**: [Steam Store page][steam] and [Potion Craft Wiki — Mortar and Pestle][mortar] | `1.0x` (`+5` benchmark points instead of `+10` for the primary herb) | Same multiplier; benchmark score distinguishes ground vs raw primary preparation |
| `full_grind_herb_scale` | An herb rests inside the stone mortar while the robot grasps the pestle and plunges it down | Each physical plunge (`>= 23 mm` travel) adds `50%` grind; two strokes reach `100%` grind and double the herb's path reach | Fineness of grind extends path up to roughly `2.0x` full potential | **source**: [Steam Store page][steam] and [Mortar and Pestle][mortar] | `2.0x` after `2` physical pestle strokes (`+10` benchmark points on primary herb) | Discretized from continuous circular mouse grinding into two measurable physical stamping plunges |
| `stir_advance` | The robot grasps the wooden stirring spoon handle and sweeps it back and forth through the cauldron | The potion bottle advances along the queued ingredient vector in proportion to physical angular sweep | Continuous movement along the dotted ingredient path while stirring | **source**: [Potion Craft Wiki — Cauldron][cauldron] | `0.75 rad` cumulative gripped spoon sweep stirs one full queued ingredient leg (`+15` benchmark points per leg) | **own choice**: fits robot wrist/arm sweep amplitude over the `160 mm` cauldron mouth |
| `bone_hazard_damage` | The potion bottle moves inside the Skull Bone Hazard circle on the Alchemy Map | Bottle health drops linearly with distance traveled inside the bones; at `0.0` health the bottle shatters and the round ends in failure (`potion_ruined_by_bones`) | `-0.40` health per map unit (`DANGER_HEALTH_DECREASE_PER_UNIT = -0.4`); `2.50` map units is lethal (`DANGER_LENGTH_LETHAL = 2.5`) | **source**: [Potion Craft Wiki — Bones][bones] and [`game-settings.ts`][plotter] | `-0.40` health per map unit (`2.50` units lethal). This is the `tested_rule` of `task.json` | Exact same damage rate and lethal distance |
| `water_pour_dilution` | The robot grasps the brass water ewer, holds its spout over the cauldron mouth, and tilts it past `0.82 rad` (`47°`) | Pouring water pulls the potion bottle radially in a straight line toward the map origin `(0, 0)` | Adding water from the ladle drags the bottle straight back toward `(0, 0)` | **source**: [Potion Craft Wiki — Ladle][ladle] | `2.10` map units/s toward `(0, 0)` while tilted over the rim (`+20` benchmark points upon aligning inside Tier III) | **own choice**: calibrates a `1.3–1.8 s` physical pour to pull from the overshoot corner onto the Tier III ring |
| `tier_overlap_radii` | The potion bottle overlaps an effect node on the Alchemy Map | Proximity sets effect strength Tier I (weak), Tier II (normal), or Tier III (strong) | Bottle collision radius `0.74` units (`POTION_RADIUS = 0.74`), so two icons touch at `1.48` units; dead-center alignment gives Tier III | **source**: [Potion Craft Wiki — Potions][potions] and [`game-settings.ts`][plotter] | Tier I `<= 1.48`, Tier II `<= 0.75`, Tier III `<= 0.40` map units | Tier I matches `2 × 0.74 = 1.48`; Tier II and III radii are **own choice** tolerances suited to continuous robot pouring |
| `bellows_infusion_and_gold` | The robot physically compresses the spring-loaded hearth bellows (`>= 23 mm` travel) twice | Coals heat to `100%`, locking in the overlapped potion tier and awarding gold = `base_gold × tier_multiplier` | Base gold: Healing `10`, Poisoning `12.5`, Frost `20`, Fire `24.5`; Tier multipliers: Tier I `1.0x`, Tier II `1.75x`, Tier III `2.5x` | **source**: [Potion Craft Wiki — Bellows][bellows] and [Potions][potions] | Exact same base gold values and `1.0x / 1.75x / 2.5x` multipliers (`+6 / +12 / +20` benchmark points) | Two physical bellows pumps represent fanning the coals to boiling |
| `strict_tier3_order` | A customer requests a high-quality potion of the target effect | Only a strong Tier III brew completes the order (`completed_tier3_order`); Tier 0/I/II is rejected (`order_rejected_weak_tier`) | Strict / high-tier customer requests demand Tier III quality | **source**: [Potion Craft Wiki — Potions][potions] and [Patch 2.0update notes][patch20] | Tier `== 3` required for `completed = True` (can be switched off with `--off strict_tier3_order` to verify the shortcut) | Models a single strict Tier III order as one self-contained round |
| `prohibited_actions` | Dropping a tool into the cauldron (`tool_in_cauldron`), knocking an item off the workbench (`ingredient_off_workbench`), or pumping bellows on an empty cauldron (`bellows_pumped_empty`) | Immediately ruins the brew (`score = 0`, `completed = False`) | Tools return to their stands in the game UI and cannot be brewed inside the cauldron | **own choice**, grounded in [Steam Store page][steam] UI constraints | Listed in `task.json` under `prohibited_events` | Closes physics exploits that the 2D mouse UI prevents automatically |
| `time_limit` | Elapsed simulation clock reaches the round limit | Trial terminates with `timed_out = True` (`time is up`) | No wall-clock timer during single-potion brewing | **own choice** | `150.0 s` | Added so an idle (`nothing`) or stuck policy always terminates cleanly |

## Kept, changed, left out

| Area, thing, or mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Alchemist's oak workbench with all stations in reach of the brewer | Kept | Core physical workspace of the laboratory |
| Four cardinal starting garden herbs (`Waterbloom`, `Firebell`, `Terraria`, `Windbloom`) with distinct shapes and colors | Kept | Gives every seed an authentic two-herb directional recipe |
| Stone mortar and pestle that extends an herb's alchemy-map reach up to `2.0x` when ground | Kept | Essential physical preparation step before reaching outer-ring effects |
| Picking the ground herb out of the mortar and transferring it into the cauldron | Kept | Preserves the physical mortar-to-cauldron hand transfer |
| Cast-iron cauldron over glowing hearth coals with bubbling potion liquid | Kept | Central mixing vessel of the game |
| Wooden stirring spoon that advances the potion along queued ingredient paths only while stirred | Kept | Turns queued ingredients into gradual path motion |
| Parchment Alchemy Map behind the cauldron showing compass rings, the target effect, skull bones, and live bottle position | Kept | Gives both player view and robot camera the live visual map state |
| Skull-and-bone hazard zones that drain `0.40` health per map unit (`2.50` units lethal) and ruin the batch at `0` health | Kept | Core spatial routing hazard tested by Check 1 and Check 2 |
| Water ewer / ladle that pulls the potion radially back toward `(0, 0)` when poured into the cauldron | Kept | Enables the signature overshoot-and-pull-back Tier III technique |
| Leather-and-brass hearth bellows that heat the coals to infuse and lock in the potion tier | Kept | Physical finishing mechanism of every brew |
| Potion strength Tiers I, II, and III with `1.0x`, `1.75x`, and `2.5x` gold pricing on Healing, Poisoning, Frost, and Fire | Kept | Preserves the exact reward structure of the original game |
| Strict Tier III customer request that rejects a hasty unground Tier I brew | Kept | Makes both mortar grinding and ladle dilution necessary |
| Freehand circular mouse pestle grinding and fluid ladle stream | Changed: counterbalanced vertical stamping pestle (`2` gripped plunges) and rigid brass water ewer tilted past `47°` over the rim | Adapted for reliable rigid-body contact by a two-finger parallel gripper without fake welds |
| Gently curved S-bend ingredient paths on the Water Map | Changed: piecewise linear cardinal vectors with `±0.045 rad` seeded rotation | Keeps all 160 procedural layouts analytically verifiable while preserving vector commutativity vs non-commutative bone obstacles |
| Zooming and panning across the entire 60-unit outer map | Changed: single framed parchment chart showing the `±12`-unit inner/mid Water Map sector | Fits clearly on the wall easel behind the cauldron in one camera view |
| Haggling minigame, shop counter dialogue, popularity stars, and gold coins tray | Left out | Belongs to the shopfront room rather than the laboratory brewing bench |
| Enchanted Garden harvesting, mushroom merchant shopping, and Alchemy Machine salt crafting | Left out | Separate rooms/chapters outside one workbench potion brew |
| Oil and Wine potion bases and tilted bottle-rotation effects on the far outer map | Left out | Water-base brewing already requires 7 scored sub-goals and 5–6 physical action kinds |

Count across the 18 lines above: **12 kept, 3 changed, 3 left out** (`(12 + 0.5 × 3) / 18 = 75%` of the level's elements preserved).

## Scoring, start, and end

- **Score of the game (`source_score`):** Gold value of the finished potion (`base_gold × {0: 0, 1: 1.0, 2: 1.75, 3: 2.5}[tier]`), in **gold** (`0` if ruined in skull bones, aborted by a prohibited event, or uninfused at timeout). Across seeds `0..15`, the four orders (`Frost` 20, `Fire` 24.5, `Poisoning` 12.5, `Healing` 10) average `16.75` base gold, so a Tier III win averages **`41.875` gold** and a Tier I shortcut averages **`16.75` gold**.
- **Benchmark score (`benchmark_score`):** `0` to `100` across the **7 scored sub-goals**:
  1. Primary herb ground to `100%` in the stone mortar (`+10`);
  2. Primary herb placed into the cauldron (`+10` if ground, `+5` if raw);
  3. First ingredient leg stirred completely (`+15`);
  4. Secondary herb placed into the cauldron (`+10`);
  5. Second ingredient leg stirred completely without shattering (`+15`);
  6. Water ewer poured to align the potion bottle inside the Tier III ring (`+20`);
  7. Hearth bellows pumped twice to infuse the potion (`+20` for Tier III, `+12` for Tier II, `+6` for Tier I).
- **Start of a level:** The robot stands in its home pose in front of the oak workbench (`t = 0`, `health = 1.0`, `coal_heat = 0.0`, `potion_xy = (0, 0)`). The seed sets the customer's ordered effect, target and skull-bone coordinates on the parchment chart, `±10–16 mm` station offsets on the workbench, and the permutation of the four herbs across the four wooden saucers.
- **The level is completed when:** Both hearth bellows strokes finish while the potion bottle overlaps the ordered effect within the Tier III threshold (`<= 0.40` map units), logging `completed_tier3_order`.
- **The level is lost when:** Bottle health hits `0.0` inside the Skull Bone Hazard (`potion_ruined_by_bones`), the bellows infuse a weak non-Tier-III brew (`order_rejected_weak_tier`), a prohibited physics action occurs, or the `150.0 s` round clock expires (`time is up`).
- **Time limit:** `150.0 s`, added for the benchmark so non-terminating policies stop cleanly.

## Other characters

None. The customer order is given at the start of the round and displayed on the HUD and wall chart.

## What the player cannot do

Physics in 3D allows three actions that *Potion Craft*'s 2D laboratory interface forbids. Each one is monitored by a detector in `env/sim.py`, ends the batch immediately with `score = 0`, and is listed under `prohibited_events` in `task.json`:

1. **`tool_in_cauldron`:** Releasing or dropping the brass water ewer inside the cauldron basin instead of holding it above the rim, tilting to pour, and setting it back on the workbench (`--try drop_ewer_in_cauldron` exercises this detector).
2. **`ingredient_off_workbench`:** Throwing or knocking an herb or the water ewer off the workbench onto the cobblestone floor (`z < 0.45 m`) or outside the workspace bounds.
3. **`bellows_pumped_empty`:** Pumping the hearth bellows before any ingredient has been added to or stirred in the cauldron.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning, `grind_overshoot_dilute` | Grinds the primary herb in the mortar first (`2.0x`), drops and stirs it around the clear outer corridor, adds and stirs the secondary herb to the overshoot point, pours the brass water ewer to pull radially back onto Tier III, and pumps the bellows twice | Produces a Tier III potion (`2.5x` gold) without touching bones | Checked against published rules and plotter constants; 0 live Steam rounds timed |
| Losing, `reverse_order_into_bones` | Uses the exact same skills and ingredients, differing in one decision: adds and stirs the secondary herb first, then grinds and stirs the primary herb, whose second leg passes straight through `> 2.65` units of the Skull Bone Hazard | Bottle health drains at `-0.40`/unit and shatters inside the bones | 0 live Steam rounds timed |
| Shortcut, `raw_tier1_rush` | Skips the stone mortar and skips the brass water ewer, tossing both raw unground herbs directly into the cauldron, stirring partially to graze the outer Tier I ring (`<= 1.48` units), and pumping the bellows early | Infuses only a weak Tier I potion (`1.0x` gold), failing a Tier III order | 0 live Steam rounds timed |

## Not found, or sources disagree

- **Exact Tier II and Tier III center-distance cutoffs:** `potioncraft-plotter-web` gives the exact bottle collision radius `POTION_RADIUS = 0.74` (`1.48` units center-to-center touch for Tier I) and exact bone damage `-0.40`/unit (`2.50` lethal length), while community guides describe Tier III qualitatively as "near-perfect center overlap". We chose `0.75` units for Tier II and `0.40` units for Tier III.
- **Poisoning base price:** One guide rounds Poisoning Tier I to `13` gold, while the exact pricing formula (`31.25 / 2.5`) and effect data tables give `12.5` gold. We used `12.5` gold.
- **Real-world dimensions and masses:** The 2D game gives no meter or kilogram dimensions for its tools, so workbench height (`0.66 m`), grip collar width (`32 mm`), and object masses (`0.085 kg` herbs, `0.135 kg` brass ewer) were chosen from real apothecary tableware and measured gripper limits.

[steam]: https://store.steampowered.com/app/1210320/Potion_Craft_Alchemist_Simulator/
[patch20]: https://store.steampowered.com/news/app/1210320/view/532090972488597787
[patch202]: https://store.steampowered.com/news/app/1210320/view/546738448831086914
[cauldron]: https://potion-craft.fandom.com/wiki/Cauldron
[mortar]: https://potion-craft.fandom.com/wiki/Mortar_and_Pestle
[bellows]: https://potion-craft.fandom.com/wiki/Bellows
[ladle]: https://potion-craft.fandom.com/wiki/Ladle
[bones]: https://potion-craft.fandom.com/wiki/Bones
[potions]: https://potion-craft.fandom.com/wiki/Potions
[waterbloom]: https://potion-craft.fandom.com/wiki/Waterbloom
[firebell]: https://potion-craft.fandom.com/wiki/Firebell
[terraria]: https://potion-craft.fandom.com/wiki/Terraria
[windbloom]: https://potion-craft.fandom.com/wiki/Windbloom
[plotter]: https://github.com/ReiaTheGeia/potioncraft-plotter-web/blob/main/src/game-settings.ts
