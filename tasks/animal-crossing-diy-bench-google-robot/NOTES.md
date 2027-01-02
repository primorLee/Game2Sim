# Notes

## The brief

Sibling robot task (`google_robot`) for PR `#159` (`animal-crossing-diy-bench`). Exact same island clearing geometry, rules, scoring, and seeds (`start` hash `2836dedcee`) as Stretch 3 and Panda + Allegro.

## Measurements of the robot

Measured on seed `0` (`timestep=0.002` vs `0.001`):

| Measure | Value | Compared with |
|---|---|---|
| Craft button travel (`craft_slide`) | `26.9 mm` (`dt=0.002`) / `26.8 mm` (`dt=0.001`), resting sag `6.0 mm` | Press threshold `12.0 mm` |
| Tree strike pad travel (`tree_slide`) | `28.0 mm` axe / `29.3 mm` bare (`dt=0.002`); `27.9` / `29.2 mm` (`dt=0.001`) | Strike threshold `12.0 mm` |
| Timestep halving (`craft_axe_then_chair`) | `126.71 s` (`dt=0.002`) vs `126.75 s` (`dt=0.001`) | `6/6`, `100.00`, `axe=True`, `wood=3/3`, `chair=True` |
| Timestep halving (`chop_without_axe`) | `53.66 s` on / `67.75 s` off vs `53.65 s` / `67.75 s` | `craft_failed_unharvested_wood` / `chair_delivered` |
| Timestep halving (`deliver_uncrafted_chair`) | `10.28 s` on / `10.28 s` off vs `10.27 s` / `10.27 s` | `uncrafted_chair_delivered` / `chair_delivered` |

## Dev seeds 16-23 calibration

40 trials (prior to locking `time_limit = 195.0 s`):

| Plan | Rules off | Completed | Timeouts | Time range (s) | Score | Bench | Last event |
|---|---|---|---|---|---|---|---|
| `craft_axe_then_chair` | none | 8/8 | 0 | `125.80-126.77` | 6 | 100.0 | `chair_delivered` |
| `chop_without_axe` | none | 0/8 | 0 | `53.46-53.82` | 0 | 0.0 | `craft_failed_unharvested_wood` |
| `chop_without_axe` | `axe_required_for_wood` | 8/8 | 0 | `67.53-67.90` | 5 | 83.33 | `chair_delivered` |
| `deliver_uncrafted_chair` | none | 0/8 | 0 | `10.74-10.95` | 0 | 0.0 | `uncrafted_chair_delivered` |
| `deliver_uncrafted_chair` | `chair_recipe_required` | 8/8 | 0 | `10.74-10.95` | 1 | 16.67 | `chair_delivered` |

`time_limit` locked to `195.0 s` (`1.5x` slowest dev win `126.77 s`, rounded up).

## Failed, and why

- **Initial pre-start settle loop caused `1 mm` `stone_1` diff vs Stretch 3:** removing the 20 pre-start `step_idle` calls brought `start` hash to exact `2836dedcee` parity across all three robots while keeping `11/11` unit tests green.
- **Strike overshoot at `STRIKE_IN_DX = 0.190`:** initial push drove `tree_slide` to `30.9 mm` past the `26 mm` stop. Separated `STRIKE_AXE_DX = 0.215` and `STRIKE_BARE_DX = 0.205`, reducing peak travel to `28.0 / 29.3 mm`.
- **Robot edge visible in `2_handled_items.png` at `t=0`:** recaptured `closeup_cam` during `chop_tree` when the robot stands clear at the tree.
