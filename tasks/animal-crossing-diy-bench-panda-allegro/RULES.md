# Rules of Animal Crossing: New Horizons, animal-crossing-diy-bench-google-robot

One Google Robot (Menagerie wheeled 7-DoF arm + 2-finger gripper) completes the DIY sequence in an island clearing: gather two branches and a stone from the meadow, craft a flimsy axe, hold the axe while striking a spring-loaded tree pad three times to harvest wood, craft a wooden chair, and deliver it to the patio. Scene geometry, rules, scoring, and seeds are identical to `animal-crossing-diy-bench`; only the robot and its dev-calibrated `time_limit` differ.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `axe_branches`, `axe_stones` | Trial starts / craft pressed | Flimsy axe recipe needs 2 branches + 1 stone on the axe pad | 5 branches, 1 stone | Nookipedia flimsy axe recipe + own choice | 2 branches, 1 stone | Compact pick-and-place episode |
| `wood_for_chair` | Tree struck / craft pressed | Wooden chair recipe needs 3 harvested wood + 3 logs on wood pad | 6 wood | Nookipedia wooden chair recipe + own choice | 3 wood | Matches 3 tree strikes |
| `craft_pressed` | Spring craft plunger stays depressed `>= 12 mm` for `0.06 s` | Crafts axe (if forage on axe pad), crafts chair (if wood harvested + on wood pad), or fails (`craft_failed_unharvested_wood`) | Menu craft button | own choice | 0.012 m travel | Physical button press replaces UI click |
| `axe_required_for_wood` | Tree pad pushed `>= 12 mm` for `0.05 s` | Credits `wood_chopped` only if axe crafted and physically gripped (`data.contact`); else `bare_hand_strike` | Must equip axe to chop | own choice | 0.012 m travel | Toggleable via `rules_off=("axe_required_for_wood",)` |
| `chair_recipe_required` | `wooden_chair` released on patio for `0.20 s` | Completes trial only if chair crafted; else `uncrafted_chair_delivered` | Chair only exists after crafting | own choice | 0.20 s settle | Toggleable via `rules_off=("chair_recipe_required",)` |
| `time_limit` | Clock hits limit | Ends trial (`timed_out=True`) | Untimed | measured (dev seeds `16-23`) | 175.0 s | 1.5x slowest dev win (`114.23 s`), rounded up to nearest 5 s |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Craft flimsy axe before harvesting wood | Kept | Core long-horizon dependency tested by `axe_required_for_wood` |
| Tree chopping requires holding the axe | Kept | Checked physically via `data.contact` (`rig.is_gripper_geom`) |
| Multi-stage recipe (forage -> tool -> wood -> furniture) | Kept | 6 scored sub-goals across 5 distinct action kinds |
| Ingredient counts (`2` branches + `1` stone, `3` wood) | Changed | Halved/reduced to keep simulated pick-and-place episodes ~126 s |
| Wood species (`wood`, `softwood`, `hardwood`), durability (40 hits) | Left out | Single wood resource and 3 strikes keep the dependency crisp |
| Shaking trees, bells, shops, villagers, Nook Miles | Left out | Outside the single DIY crafting chain |

## Scoring, start, and end

- Score (`source_score`): `0..6` (axe crafted + 3 wood chopped + chair crafted + chair delivered).
- Benchmark score (`benchmark_score`): `round(100.0 * score / 6.0, 2)`.
- Start: identical to `animal-crossing-diy-bench` (`start` hash `2836dedcee`).
- Completed when: chair crafted and released on patio (`chair_delivered`).
- Lost when: crafting chair before harvesting 3 wood (`craft_failed_unharvested_wood`), delivering uncrafted chair (`uncrafted_chair_delivered`), or `time_limit` (`175.0 s`).
