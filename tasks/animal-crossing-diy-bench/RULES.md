# Rules of Animal Crossing: New Horizons, animal-crossing-diy-bench

A single mobile gripper robot starts in an empty island clearing with branches, a stone, a hardwood tree, a DIY workbench, and a patio mat. To finish the chair order it has to gather foraging materials to craft a flimsy axe first, strike the tree three times while holding the axe to harvest wood, craft the wooden chair from those logs, and carry the chair onto the patio.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `axe_crafted` | Craft button stays depressed for 0.06 s with `branch_1`, `branch_2`, and `stone_1` resting on the Axe Recipe Pad | Unlocks `flimsy_axe` (`+1` of 6 sub-goals) | 5x tree branch + 1x stone at DIY workbench | [Nookipedia — Flimsy axe](https://nookipedia.com/wiki/Item:Flimsy_axe_(New_Horizons)) | 2x branch + 1x stone | Keeps meadow foraging to 3 pick-and-place trips |
| `axe_required_for_wood` | Tree strike pad stays depressed >= 0.012 m for 0.05 s | Increments `wood_harvested` (up to 3, `+1` each) only if `axe_crafted` and holding `flimsy_axe`; otherwise emits `bare_hand_strike` | Flimsy axe hits trees to drop wood; bare hands cannot chop wood | [Nookipedia — Axe](https://nookipedia.com/wiki/Axe) | 3 strikes (`0.012 m` pad travel) | Physical horizontal spring pad models axe swings; toggleable via `rules_off=("axe_required_for_wood",)` |
| `chair_crafted` | Craft button stays depressed for 0.06 s with `wood_1`, `wood_2`, `wood_3` on Wood Recipe Pad | Marks `chair_crafted` (`+1`) if `wood_harvested >= 3`; otherwise ends trial with `craft_failed_unharvested_wood` | 6x wood at DIY workbench | [Nookipedia — Wooden chair](https://nookipedia.com/wiki/Item:Wooden_chair_(New_Horizons)) | 3x wood | Scaled 2:1 to match 3 tree strikes |
| `chair_recipe_required` | `wooden_chair` settles on patio mat for 0.20 s | Completes trial (`chair_delivered`, `+1`) if `chair_crafted`; otherwise emits `uncrafted_chair_delivered` and ends trial (`score=0`) | Furniture must be crafted before placing | [Nookipedia — Wooden chair](https://nookipedia.com/wiki/Item:Wooden_chair_(New_Horizons)) | `0.20 s` settle dwell | Prevents grabbing the bench prop directly without crafting; toggleable via `rules_off=("chair_recipe_required",)` |
| `button_press_m` | Robot lowers wrist onto spring-loaded craft plunger | Fires `craft_pressed` once plunger travels down >= 0.012 m | Menu button press | own choice | 0.012 m, 0.06 s hold | Physical spring plunger replaces UI menu |
| `time_limit` | Clock hits limit | Ends trial (`timed_out=True`, `time_limit_expired`) | Untimed | measured (dev seeds `16-23`) | 185.0 s | 1.5x slowest dev win (`122.57 s`), rounded up |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Craft flimsy axe before harvesting wood | Kept | Core long-horizon dependency tested by `axe_required_for_wood` |
| Tree chopping requires holding the axe | Kept | Checked physically via gripper proximity and jaw width |
| Multi-stage recipe (forage -> tool -> wood -> furniture) | Kept | 6 scored sub-goals across 5 distinct action kinds |
| Ingredient counts (`2` branches + `1` stone, `3` wood) | Changed | Halved/reduced to keep simulated pick-and-place episodes ~122 s |
| Wood species (`wood`, `softwood`, `hardwood`), durability (40 hits) | Left out | Single wood resource and 3 strikes keep the dependency crisp |
| Shaking trees, bells, shops, villagers, Nook Miles | Left out | Outside the single DIY crafting chain |

## Scoring, start, and end

- Score of the game (`source_score`): completed crafting and delivery sub-goals (`0` to `6`).
- Benchmark score (`benchmark_score`): `round(100 * source_score / 6, 2)` (`0` to `100`).
- Start of a level: robot starts in the open clearing near `(0.12, -0.06)`. Meadow foraging mound holds shuffled `branch_1`, `branch_2`, `stone_1`. West stump rack holds shuffled `wood_1`, `wood_2`, `wood_3`. North DIY workbench holds `flimsy_axe` on the left tool rack, Axe Recipe Pad, spring `craft_button`, Wood Recipe Pad, and `wooden_chair` on the right furniture rack.
- The level is completed when: `wooden_chair` settles on the patio mat with `chair_crafted == True` (or `chair_recipe_required` off).
- The level is lost when: pressing craft with wood logs before harvesting 3 wood (`craft_failed_unharvested_wood`), placing an uncrafted chair on the patio (`uncrafted_chair_delivered`), or hitting `time_limit` (`time_limit_expired`).
- Time limit: added for this benchmark (`185.0 s`), measured from dev seeds `16-23`.

## Other characters

None.

## What the player cannot do

Physics allows picking `wooden_chair` directly off the north furniture rack and placing it on the patio mat without gathering, chopping, or crafting. That emits `uncrafted_chair_delivered`, listed in `task.json` under `prohibited_events`.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning (`craft_axe_then_chair`) | Gathers branches/stone, crafts flimsy axe, chops tree 3x holding axe, returns axe, places 3 wood, crafts chair, delivers chair to patio | Intended tool-tier crafting sequence | 0 (not compared against live game) |
| Losing (`chop_without_axe`) | Same low-level skills, skips gathering/crafting the axe and strikes tree bare-handed before trying to craft the chair | Fails at wood craft step (`craft_failed_unharvested_wood`) | 0 |
| Shortcut (`deliver_uncrafted_chair`) | Grabs `wooden_chair` off the rack and drops it straight on the patio | Rejected (`uncrafted_chair_delivered`, score `0`) | 0 |

## Not found, or sources disagree

Nookipedia lists recipe counts (`5x` branch + `1x` stone for flimsy axe, `6x` wood for wooden chair) and 40-use axe durability, but does not define physical swing forces or robot reach dimensions. Ingredient counts (`2` branches, `3` wood), plunger/strike travel (`12 mm`), and settle dwell (`0.20 s`) are own choices; `time_limit = 185.0 s` is measured from dev seeds `16-23`. No live comparison was run against the commercial game.
