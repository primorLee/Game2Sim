# Notes

## The brief

Task 3 of 3 for Game2Sim Round 1: `animal-crossing-diy-bench`, covering **Long-horizon planning** with 1 wheeled gripper robot in MuJoCo 4.2.0 CPU. Chosen because `animal-crossing` was unclaimed across all open and closed issues and PRs, and it gives a distinct third ability alongside Time pressure (`papas-burgeria`) and Awareness of others (`untitled-goose-game`).

## Measurements of the robot

Measured on seed `0` (`craft_axe_then_chair`, `timestep=0.002`):

| Measure | Value | Compared with |
|---|---|---|
| Total gripper pad normal force (`close:`) | `42.99 N` | Heaviest item `wooden_chair` (`0.24 kg`, weight `2.35 N`); conservative single-side safety factor `11.0x` using item `mu=1.2` |
| Max craft button travel (`craft_slide`) | `18.49 mm` | Press threshold `12.0 mm` |
| Max tree strike pad travel (`tree_slide`) | `17.14 mm` | Strike threshold `12.0 mm` |
| `flimsy_axe` held across all 3 chops | `True` | Spring resistance at `17 mm` is `~3.7 N` vs `> 25 N` single-side friction capacity |
| Chair patio placement error | `1.45 mm` | Patio half-extents `0.26 x 0.30 m` |
| Timestep halving (`dt=0.002` vs `0.001`) | `94.040 s` vs `94.150 s` (`+0.11 s`) | Same `6/6`, `100.00`, `18.49/18.46 mm` button, `17.14/17.43 mm` tree, `1.45/1.88 mm` chair error |

## Dev seeds 16-23 calibration

40 trials in `15.5 s` (prior to locking `time_limit = 150.0 s`):

| Plan | Rules off | Completed | Timeouts | Time range (s) | Score | Bench | Prohibited | Last event |
|---|---|---|---|---|---|---|---|---|
| `craft_axe_then_chair` | none | 8/8 | 0 | `92.48-94.09` | 6 | 100.0 | 0 | `chair_delivered` |
| `chop_without_axe` | none | 0/8 | 0 | `37.60-37.68` | 0 | 0.0 | 0 | `craft_failed_unharvested_wood` |
| `chop_without_axe` | `axe_required_for_wood` | 8/8 | 0 | `48.65-48.73` | 5 | 83.3 | 0 | `chair_delivered` |
| `deliver_uncrafted_chair` | none | 0/8 | 0 | `8.16-8.86` | 0 | 0.0 | 1 | `uncrafted_chair_delivered` |
| `deliver_uncrafted_chair` | `chair_recipe_required` | 8/8 | 0 | `8.16-8.86` | 1 | 16.7 | 0 | `chair_delivered` |

`time_limit` locked to `150.0 s` (`1.5x` slowest dev win `94.09 s`, rounded up).

## Done

- Procedural MuJoCo island clearing, DIY workbench, recipe pads, spring craft button, hardwood tree with horizontal spring strike pad, stump wood rack, meadow patch, and patio mat.
- Pure-stdlib `rules.py`, `detect.py`, `layout.py`, `trial.py`, `plans.py`, and tests (Python 3.9 compatible).
- 160-seed layout scan: 160 unique, 0 problems (`min_forage_gap_m` `0.247-0.294`, `min_wood_gap_m` `0.179-0.209`, `min_pad_gap_m` `0.181-0.200`).
- Frozen code committed at `b3d65da`.
- Visual realism pass committed at `f83e495`: added 7 procedural PNG textures (`env/textures/`), sunlit skybox, beach/ocean backdrop, low front cedar rail, and visual-only island props (fence posts/caps, pegboard workbench with saw/mallet/blueprint/vise, flared tree roots and layered canopy, wildflowers, stepping stones, patio planter/lantern); confirmed zero physics drift on seeds `0-1`, re-ran all 80 trials (`--again`) and media captures.

## Open

- Live comparison against Animal Crossing: New Horizons, learned policy baselines, and real-robot evaluation.

## Failed, and why

- **Craft plunger bottomed out on `bench_top`:** `craft_cap` rested at `z=0.300` flush with `bench_top`, limiting travel to `-0.45 mm`. Fixed by raising `craft_cap`/`craft_knob` by `0.026 m` and lowering `press_craft_button` target z accordingly (`18.49 mm` travel, bottom stays `2 mm` above `bench_top`).
- **`chop_tree` reach stopped short of `tree_strike_pad`:** `reach=0.145 m` placed pad tips 9 mm east of `-1.395`. Fixed by extending strike reach to `0.185 m` (`17.14 mm` travel, `flimsy_axe` retained throughout).
