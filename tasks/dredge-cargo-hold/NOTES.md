# Notes

## The brief

Task 4 (Round 1 batch 2) for Game2Sim: `dredge-cargo-hold`, covering **Thinking ahead** with **Hello Robot Stretch 3** (`google-deepmind/mujoco_menagerie` @ `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0) in MuJoCo 4.2.0 CPU.

## Measurements of the robot

Measured on seed `0` (`pack_large_first` and `pack_small_first`, `timestep=0.002` with `substeps=5` vs `timestep=0.001` with `substeps=10`):

| Measure | `dt=0.002` | `dt=0.001` | Notes |
|---|---|---|---|
| `pack_large_first` time / score | `75.26 s`, `7/7` (`hatch_latched`) | `75.42 s`, `7/7` (`hatch_latched`) | `+0.16 s` difference |
| Peak fingertip-item normal force (`pack_large_first`) | `21.33 N` (`rubber_tip_left <-> specimen_jar`) | `21.17 N` (`rubber_tip_right <-> specimen_jar`) | Heaviest item `crab_pot` (`0.28 kg`, `2.75 N`) |
| Max hatch latch travel (`latch_slide`) | `-21.72 mm` | `-22.62 mm` | Press threshold `-12.0 mm` |
| Max flat height error (`pack_large_first`) | `-0.04 mm` | `-0.04 mm` | Tolerance `18.0 mm` |
| `pack_small_first` time / score | `75.45 s`, `6/7` (`cargo_stacked_over_rim`) | `75.59 s`, `6/7` (`cargo_stacked_over_rim`) | `+0.14 s` difference |
| `crab_pot` stacked elevation (`pack_small_first`) | `+76.69 mm` | `+73.70 mm` | `> 18.0 mm` tolerance |
| `pack_small_first` peak fingertip force | `21.69 N` (`rubber_tip_right <-> bait_bucket`) | `21.72 N` (`rubber_tip_right <-> bait_bucket`) | Hatch travel `-21.63 / -22.62 mm` |

## Dev seeds 16-23 calibration

40 trials on Stretch 3 at frozen code `a957e9b` (`time_limit = 120.0 s`):

| Plan | Rules off | Completed | Timeouts | Time range (s) | Last event |
|---|---|---|---|---|---|
| `pack_large_first` | none | 8/8 | 0 | `72.40-79.12` | `hatch_latched` |
| `pack_small_first` | none | 0/8 | 0 | `71.56-78.80` | `cargo_stacked_over_rim` |
| `pack_small_first` | `single_layer_hold` | 8/8 | 0 | `71.56-78.80` | `hatch_latched` |
| `latch_empty_hold` | none | 0/8 | 0 | `11.21-11.28` | `incomplete_cargo_latched` |
| `latch_empty_hold` | `all_catch_required` | 8/8 | 0 | `11.21-11.28` | `hatch_latched` |

`1.5x` slowest dev win (`79.12 s`) is `118.68 s`, inside the locked `time_limit = 120.0 s`.

## Done

- Built moored trawler cargo hold and harbor pier with Hello Robot Stretch 3 (`env/get_robot.py`), 6 Poly Haven CC0 textures, continuous stone breakwater with waterline foam and grounded lighthouse, directional sunlight, `znear=0.0015`, multi-part maritime catch items, and dual cameras (`d435i_camera_rgb` rotated upright + `d405_rgb`).
- Pure-stdlib `rules.py`, `detect.py`, `layout.py`, `trial.py`, `plans.py`, and tests (Python 3.9 compatible).
- 160-seed layout scan: 160 unique, 0 problems (`min_dock_gap_m` `0.238-0.276`, `latch_x_m` `0.6502-0.6698`).
- Frozen environment committed at `a957e9b`.
- All 80 trials (`0-15` across 4 conditions + held-out `100-115`), 5 preview PNGs, `scene.png`, `win.mp4`, `lose.mp4`, and 19 20 Hz `.jsonl.gz` logs recorded against `a957e9b`.

## Failed and why

- **Seed 5 `crab_pot` fell off hold edge (`e7f6ad3`):** `LOSE_CELLS["crab_pot"] = (0, 0, 2, 2)` perched the `2x2` trap asymmetrically at the outer edge while `place_in_hold()` kept pushing downward until `stall_z_steps` fired (`lift=0.669`, `37 mm` below handle), hooking `rubber_tip_left` beneath the handle and flinging `crab_pot` over the north rim (`incomplete_cargo_latched` instead of `cargo_stacked_over_rim`).
  - *Tried and reverted:* widening `FINGER_OPEN` to `0.038` fixed seed 5 but shortened closed grip time in `pick_item()` (causing `barracuda` shift / `cod` stacking on dev seeds `16-19`) and stalled `_move_until` at `dt=0.001`.
  - *Fixed in `a957e9b`:* kept `FINGER_OPEN = 0.026`, centered `LOSE_CELLS["crab_pot"]` at `(2, 0, 2, 2)` on a balanced 3-point tripod away from both outer coamings, added `_item_supported()` contact-guarded descent stopping immediately on confirmed non-robot touchdown while preserving `+0.022` `drop_z` wrist clearance above `coaming_s/n`, and used a fixed 28-step `0.030` release opening.
- **Earlier geometry/visual fixes (before `e7f6ad3`):** shrank `ITEM_BASE_DIMS` for `29-45 mm` cell margins, added `22 mm` N/S retaining lips, restored `self.active_action` after `drive_to()` so HUD labels update live, added `<map znear="0.0015"/>` so `d405_rgb` does not clip close-up props, tinted `rope_coil_*` warm hemp, raised `cp_buoy_w` to eliminate z-fighting, and replaced floating oval rocks with a continuous stone breakwater and lighthouse plinth.

## Open

- Live comparison against DREDGE, item rotation support, learned policy baselines, and real-robot evaluation.
