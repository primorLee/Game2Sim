# Notes

## The brief

Task 3 of 3 for Game2Sim Round 1: `animal-crossing-diy-bench`, covering **Long-horizon planning** with **Hello Robot Stretch 3** (`google-deepmind/mujoco_menagerie` @ `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0) in MuJoCo 4.2.0 CPU. Covers a third distinct ability alongside Time pressure (`papas-burgeria-grill-tickets`) and Awareness of others (`untitled-goose-game-picnic`).

## Measurements of the robot

Measured on seed `0` (`craft_axe_then_chair`, `timestep=0.002`):

| Measure | Value | Compared with |
|---|---|---|
| Peak robot-item fingertip contact normal force | `29.47 N` (`rubber_tip_left <-> branch_1`) | Heaviest item `wooden_chair` (`0.24 kg`, weight `2.35 N`) with item `mu=1.2` |
| Max craft button travel (`craft_slide`) | `24.69 mm` | Press threshold `12.0 mm` |
| Max tree strike pad travel (`tree_slide`) | `31.53 mm` | Strike threshold `12.0 mm` |
| `flimsy_axe` held across all 3 chops | `True` | No slips or drops during strike contacts |
| Chair patio placement error | `6.20 mm` | Patio half-extents `0.26 x 0.30 m` |
| Pegboard contacts during workbench actions | `[]` (0) | Pegboard mounted flush to narrowed `bench_top` |
| Timestep halving (`dt=0.002` vs `0.001`) | `122.560 s` vs `122.740 s` (`+0.18 s`) | Same `6/6`, `100.00`, `29.47/29.63 N`, `24.69/24.66 mm` button, `31.53/31.61 mm` tree, `6.20/6.99 mm` chair error |

## Dev seeds 16-23 calibration

40 trials on Stretch 3 (prior to locking `time_limit = 185.0 s`):

| Plan | Rules off | Completed | Timeouts | Time range (s) | Score | Bench | Prohibited | Last event |
|---|---|---|---|---|---|---|---|---|
| `craft_axe_then_chair` | none | 8/8 | 0 | `120.64-122.57` | 6 | 100.0 | 0 | `chair_delivered` |
| `chop_without_axe` | none | 0/8 | 0 | `51.34-51.46` | 0 | 0.0 | 0 | `craft_failed_unharvested_wood` |
| `chop_without_axe` | `axe_required_for_wood` | 8/8 | 0 | `64.12-64.86` | 5 | 83.3 | 0 | `chair_delivered` |
| `deliver_uncrafted_chair` | none | 0/8 | 0 | `7.73-8.47` | 0 | 0.0 | 1 | `uncrafted_chair_delivered` |
| `deliver_uncrafted_chair` | `chair_recipe_required` | 8/8 | 0 | `7.73-8.47` | 1 | 16.7 | 0 | `chair_delivered` |

`time_limit` locked to `185.0 s` (`1.5x` slowest dev win `122.57 s`, rounded up to nearest 5 s).

## Done

- Ported island clearing to Hello Robot Stretch 3 (`env/get_robot.py`), 7 Poly Haven CC0 textures, directional sunlight, solid fence/workbench/tree/stump/planter/lantern collisions, multi-part props, and dual model cameras (`d435i_camera_rgb` rotated upright + `d405_rgb`).
- Pure-stdlib `rules.py`, `detect.py`, `layout.py`, `trial.py`, `plans.py`, and tests (Python 3.9 compatible).
- 160-seed layout scan: 160 unique, 0 problems (`min_forage_gap_m` `0.247-0.294`, `min_wood_gap_m` `0.179-0.209`, `min_pad_gap_m` `0.181-0.200`).
- Frozen code committed at `0641a34` (after `1b2af75` Stretch 3 port + `wooden_chair` visual prefix fix).
- All 80 trials, 5 preview PNGs, `scene.png`, `win.mp4`, `lose.mp4`, and 19 20 Hz `.jsonl.gz` logs generated against `0641a34`.

## Open

- Live comparison against Animal Crossing: New Horizons, learned policy baselines, and real-robot evaluation.

## Failed, and why

- **Stretch 3 wrist hit `meadow_rim_n`:** `link_SG3_gripper_body` sits `0.185 m` behind `link_grasp_center` and extends `0.055 m` below it, holding `lift` at `0.106 m` instead of `0.087 m` so forage grabs missed (`craft_noop` at `70.10 s`). Narrowed `bench_base`/`bench_top` (`0.10`/`0.115 m`), `stump_base`/`stump_top` (`0.095`/`0.105 m`), `meadow_patch` (`0.10 m`), lowered the 4-sided meadow border to `z_top=0.120 m`, and raised patio release height to `PATIO_Z + max(0.060, hz + 0.022)`.
- **D405 wrist camera clipped the axe and tree trunk:** default `znear = 0.01 * extent` gave `0.349 m` near-clip on the `34.85 m` ocean backdrop, making everything inside `35 cm` vanish in `d405_rgb`. Setting `<map znear="0.0015" zfar="1.5" shadowclip="0.14"/>` (`~5.2 cm` near-clip) and directional sunlight fixed both the wrist view and ground moiré.
- **`wooden_chair` rendered as a wood log:** `if name.startswith("wood"):` in `_item_visual` caught `"wooden_chair"` before the 4-legged chair branch. Changed to `name.startswith("wood_")` and re-ran all 80 trials and videos.
