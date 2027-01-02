# Notes

## The brief

Sibling robot task (`franka_emika_panda` + `wonik_allegro` 16-DoF dexterous hand on a simple wheeled pedestal) for PR `#159` (`animal-crossing-diy-bench`). Exact same island clearing geometry, rules, scoring, and seeds (`start` hash `2836dedcee`) as Stretch 3 and Google Robot.

## Measurements of the robot

Measured on seed `0` (`timestep=0.002` vs `0.001`):

| Measure | Value | Compared with |
|---|---|---|
| Craft button travel (`craft_slide`) | `23.6 mm` (`dt=0.002`) / `23.7 mm` (`dt=0.001`), resting `0.0 mm` | Press threshold `12.0 mm` |
| Tree strike pad travel (`tree_slide`) | `30.1 mm` axe / `35.5 mm` bare (`dt=0.002`); `30.2` / `35.4 mm` (`dt=0.001`) | Strike threshold `12.0 mm`; exceeds `26 mm` stop due to Allegro contact compliance |
| Timestep halving (`craft_axe_then_chair`) | `114.12 s` (`dt=0.002`) vs `114.18 s` (`dt=0.001`) | `6/6`, `100.00`, `axe=True`, `wood=3/3`, `chair=True` |
| Timestep halving (`chop_without_axe`) | `45.57 s` on / `59.36 s` off vs `45.59 s` / `59.36 s` | `craft_failed_unharvested_wood` / `chair_delivered` |
| Timestep halving (`deliver_uncrafted_chair`) | `11.96 s` on / `11.96 s` off vs `11.95 s` / `11.95 s` | `uncrafted_chair_delivered` / `chair_delivered` |

## Dev seeds 16-23 calibration

40 trials (prior to locking `time_limit = 175.0 s`):

| Plan | Rules off | Completed | Timeouts | Time range (s) | Score | Bench | Last event |
|---|---|---|---|---|---|---|---|
| `craft_axe_then_chair` | none | 8/8 | 0 | `113.17-114.23` | 6 | 100.0 | `chair_delivered` |
| `chop_without_axe` | none | 0/8 | 0 | `45.64-45.79` | 0 | 0.0 | `craft_failed_unharvested_wood` |
| `chop_without_axe` | `axe_required_for_wood` | 8/8 | 0 | `59.39-59.56` | 5 | 83.33 | `chair_delivered` |
| `deliver_uncrafted_chair` | none | 0/8 | 0 | `11.73-11.97` | 0 | 0.0 | `uncrafted_chair_delivered` |
| `deliver_uncrafted_chair` | `chair_recipe_required` | 8/8 | 0 | `11.73-11.97` | 1 | 16.67 | `chair_delivered` |

`time_limit` locked to `175.0 s` (`1.5x` slowest dev win `114.23 s`, rounded up).

## Failed, and why

- **Initial pre-start settle loop caused `1 mm` `stone_1` diff vs Stretch 3:** removing the 20 pre-start `step_idle` calls brought `start` hash to exact `2836dedcee` parity across all three robots while keeping `11/11` unit tests green.
- **Items slipped during `180°` turns at `GRASP_Z_OFF = 0.025`:** thicker ACNH props (`0.18-0.22 kg`, `hz=0.016-0.024 m`) were pinched too high near their edges. Lowering grasp depth to `GRASP_Z_OFF = 0.012`, `GRASP_MIN_Z = 0.028`, adding a smooth two-stage lift when `CARRY_Z - grasp_z > 0.25`, and capping carry speeds (`CARRY_BASE_V = 0.45`, `CARRY_YAW_V = 0.75`, `CARRY_ARM_V = 1.1`) held every prop cleanly across turns.
- **`wood_1` dropped off the front lip at `dt=0.001` with `PLACE_OFFSET_LOCAL = (0.016, 0.011)` and `(0.0, 0.0)`:** sweeping the measured pinch release offset settled on `PLACE_OFFSET_LOCAL = (0.006, 0.0)`, passing `10/10` on seed `0` (`dt=0.002/0.001`) and `40/40` on dev seeds `16-23`.
- **Known contact note:** `tree_slide` peaks at `30.1 mm` (with axe) and `35.5 mm` (bare hand) past the `26 mm` joint stop because the compliant Allegro fingers transmit a slightly deeper push before retracting; strike detection (`>= 12 mm`) and item grip remain clean across both timesteps.
