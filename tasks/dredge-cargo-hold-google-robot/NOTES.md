# Notes

## The brief

Sibling robot task for PR `#186`: `dredge-cargo-hold-google-robot`, running the exact same harbor dock, real-gravity vaulted hinged hatch, 6x2 cargo hold, rules, seeds, and scoring as `../dredge-cargo-hold` with **Google Robot** (`google-deepmind/mujoco_menagerie` @ `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0) in MuJoCo 4.2.0 CPU. Start-state hash on seed `0`: `99a04d9f05` (exact match across all 3 robots).

## Timestep parity (seed 0)

| Measure | `dt=0.002` (`substeps=5`) | `dt=0.001` (`substeps=10`) | Notes |
|---|---|---|---|
| `pack_large_first` | `121.25 s`, `8/8` (`hatch_latched`) | `114.97 s`, `8/8` (`hatch_latched`) | `hmax=108.3°`, `hend=-0.0°`, all 6 items exact `z=0.580 m` |
| `pack_small_first` | `117.72 s`, `7/8` (`cargo_stacked_over_rim`) | `110.75 s`, `7/8` (`cargo_stacked_over_rim`) | `hend=5.7°`, `crab_pot=0.659 m` |
| `pack_small_first` (`single_layer_hold` off) | `117.72 s`, `8/8` (`hatch_latched`) | `110.75 s`, `8/8` (`hatch_latched`) | `hend=5.7°`, `st=1` |
| `latch_empty_hold` (on / off) | `2.69 s`, `0/8` / `1/8` | `2.68 s`, `0/8` / `1/8` | Hatch starts closed at `0.0°` |

## Dev seeds 16-23 calibration

40 trials on Google Robot (`time_limit = 170.0 s`):

| Plan | Rules off | Completed | Timeouts | Time range (s) | Score | Last event |
|---|---|---|---|---|---|---|
| `pack_large_first` | none | 8/8 | 0 | `94.71-110.46` | 8 | `hatch_latched` |
| `pack_small_first` | none | 0/8 | 0 | `103.16-114.05` | 7 | `cargo_stacked_over_rim` |
| `pack_small_first` | `single_layer_hold` | 8/8 | 0 | `103.16-114.05` | 8 | `hatch_latched` |
| `latch_empty_hold` | none | 0/8 | 0 | `2.56-2.70` | 0 | `incomplete_cargo_latched` |
| `latch_empty_hold` | `all_catch_required` | 8/8 | 0 | `2.56-2.70` | 1 | `hatch_latched` |

`1.5x` slowest dev win (`110.46 s`) is `165.69 s`, rounded up to `time_limit = 170.0 s`.

## Failed and why

- **West-aisle routing knocked the open hatch shut:** passing north along `WEST_AISLE_X = -1.36` then driving east at `(y=1.26, yaw=-90°)` swung the carried item at `y=0.78` directly into the west-hinged open hatch cover (`x=-0.78`). Routing around `EAST_AISLE_X = 1.24` eliminated all unintended hatch contact.
- **Unwrapped yaw commands in `_move_ee` and `place_in_hold`:** passing raw `±pi/2` against accumulated `ctrl_cmd[2]` (`+450°..+810°`) triggered unwinding spins. Unwrapping `tyaw` against `self.ctrl_cmd[2]` in `_drive_wp`, `_move_ee`, and `place_in_hold` fixed it.
- **`close_hatch()` jammed east of the open peg:** moving east-to-west directly to `wx_open - 0.075` pressed the gripper into the `107.7°` hard stop. Adding a south-west pre-approach waypoint (`py - 0.14`), pushing east to `65°`, lifting clear, and waiting `1.10 s` lets real gravity close the lid to `0.0°`.
- **Joint-space skew during vertical descent:** independent per-joint slew shifted heavy items `+31 mm` east and `-26 mm` south as the wrist lagged behind shoulder/elbow. Adding straight vertical Cartesian waypoints (`5 cm` steps) brought all 6 winning items down flat at exact `z=0.580 m` (`<= 11 mm` XY error).
