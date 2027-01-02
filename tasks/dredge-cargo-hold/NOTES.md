# Notes

## The brief

Task 4 (Round 1 batch 2) for Game2Sim: `dredge-cargo-hold`, covering **Thinking ahead** with **Hello Robot Stretch 3** (`google-deepmind/mujoco_menagerie` @ `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0) in MuJoCo 4.2.0 CPU.

## Measurements of the robot

Measured on seed `0` after adding the real-gravity vaulted hinged hatch cover (`timestep=0.002` with `substeps=5` vs `timestep=0.001` with `substeps=10`):

| Measure | `dt=0.002` | `dt=0.001` | Notes |
|---|---|---|---|
| `pack_large_first` time / score | `119.08 s`, `8/8` (`hatch_latched`) | `119.21 s`, `8/8` (`hatch_latched`) | `+0.13 s` difference |
| `hatch_hinge` peak open / end angle (`win`) | `107.9°` / `0.0°` | `107.9°` / `0.0°` | Open threshold `70.0°`, close `<= 12.0°` |
| `pack_small_first` time / score | `120.60 s`, `7/8` (`cargo_stacked_over_rim`) | `120.71 s`, `7/8` (`cargo_stacked_over_rim`) | `+0.11 s` difference; `hatch_end = 6.2-6.3°` |
| `pack_small_first` (`single_layer_hold` off) | `120.60 s`, `8/8` (`hatch_latched`) | `120.71 s`, `8/8` (`hatch_latched`) | Lid underside clears stacked `crab_pot` |
| `latch_empty_hold` (on / off) | `11.24 s`, `0/8` / `1/8` | `11.25 s`, `0/8` / `1/8` | Hatch starts closed at `0.0°` |

## Dev seeds 16-23 calibration

40 trials on Stretch 3 with the hinged hatch (`time_limit = 185.0 s`):

| Plan | Rules off | Completed | Timeouts | Time range (s) | Score | Last event |
|---|---|---|---|---|---|---|
| `pack_large_first` | none | 8/8 | 0 | `114.85-123.21` | 8 | `hatch_latched` |
| `pack_small_first` | none | 0/8 | 0 | `115.99-123.53` | 7 | `cargo_stacked_over_rim` |
| `pack_small_first` | `single_layer_hold` | 8/8 | 0 | `115.99-123.53` | 8 | `hatch_latched` |
| `latch_empty_hold` | none | 0/8 | 0 | `11.21-11.28` | 0 | `incomplete_cargo_latched` |
| `latch_empty_hold` | `all_catch_required` | 8/8 | 0 | `11.21-11.28` | 1 | `hatch_latched` |

`1.5x` slowest dev win (`123.21 s`) is `184.82 s`, rounded up to `time_limit = 185.0 s`.

## Done

- Built moored trawler cargo hold and harbor pier with Hello Robot Stretch 3 (`env/get_robot.py`), vaulted real-gravity hinged timber cargo hatch (`hatch_hinge`, zero `gravcomp`, brass south peg), 6 Poly Haven CC0 textures, continuous stone breakwater with waterline foam and grounded lighthouse, directional sunlight, `znear=0.0015`, multi-part maritime catch items, and dual cameras (`d435i_camera_rgb` rotated upright + `d405_rgb`).
- Pure-stdlib `rules.py`, `detect.py`, `layout.py`, `trial.py`, `plans.py`, and `12/12` tests (Python 3.9 compatible).
- 160-seed layout scan: 160 unique, 0 problems (`min_dock_gap_m` `0.238-0.276`, `latch_x_m` `0.6502-0.6698`).

## Failed and why

- **Seed 5 `crab_pot` fell off hold edge (`e7f6ad3`):** `LOSE_CELLS["crab_pot"] = (0, 0, 2, 2)` perched the `2x2` trap asymmetrically at the outer edge while `place_in_hold()` kept pushing downward until `stall_z_steps` fired, hooking `rubber_tip_left` beneath the handle. Centered `LOSE_CELLS["crab_pot"]` at `(2, 0, 2, 2)` on a balanced 3-point tripod and added `_item_supported()` contact-guarded descent.
- **Release lift-off snagged `crab_pot` on dev seed `17` and `dt=0.001` seed `0` after widening west aisle to `wx = -1.22`:** `place_in_hold()` opened to `0.030` during dwell, then switched back to `FINGER_OPEN = 0.026` during lift-off, catching the cleat corner and dragging `crab_pot` `-41` to `-58 mm` west (causing `cod` to tilt). Holding `0.036` open through both dwell (`36` steps) and vertical lift-off fixed `10/10` seed-0 `dt=0.002/0.001` checks and `40/40` dev seeds `16-23`. Note: extra off-seed check `dt=0.001` on seed `17` still showed `cod` tilted (`z=0.609`) because `crab_pot` drifted `-65 mm` west on release under halved timestep.
- **Earlier geometry/visual fixes:** shrank `ITEM_BASE_DIMS` for `29-45 mm` cell margins, added `22 mm` N/S retaining lips, restored `self.active_action` after `drive_to()`, added `<map znear="0.0015"/>`, tinted `rope_coil_*` warm hemp, raised `cp_buoy_w`, and replaced floating oval rocks with a continuous stone breakwater and lighthouse plinth.

## Open

- Live comparison against DREDGE, item rotation support, learned policy baselines, and real-robot evaluation.
