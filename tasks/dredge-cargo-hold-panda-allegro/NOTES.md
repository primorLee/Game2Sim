# Notes

## The brief

Sibling robot task for PR `#186`: `dredge-cargo-hold-panda-allegro`, running the exact same harbor dock, real-gravity vaulted hinged hatch, 6x2 cargo hold, rules, seeds, and scoring as `../dredge-cargo-hold` with **Franka Emika Panda + Wonik Allegro Hand** (16-DoF dexterous hand on a wheeled mobile pedestal, `google-deepmind/mujoco_menagerie` @ `75baad4273c9baa79bbafd158a96098831a96b3a`) in MuJoCo 4.2.0 CPU. Start-state hash on seed `0`: `99a04d9f05` (exact match across all 3 robots).

## Timestep parity (seed 0)

| Measure | `dt=0.002` (`substeps=5`) | `dt=0.001` (`substeps=10`) | Notes |
|---|---|---|---|
| `pack_large_first` | `116.86 s`, `8/8` (`hatch_latched`) | `118.10 s`, `8/8` (`hatch_latched`) | `hend=-0.0°`, `st=0` |
| `pack_small_first` | `114.76 s`, `7/8` (`cargo_stacked_over_rim`) | `114.81 s`, `7/8` (`cargo_stacked_over_rim`) | `hend=6.1°/7.3°`, `st=1` |
| `pack_small_first` (`single_layer_hold` off) | `114.76 s`, `8/8` (`hatch_latched`) | `114.81 s`, `8/8` (`hatch_latched`) | `hend=6.1°/7.3°`, `st=1` |
| `latch_empty_hold` (on / off) | `2.25 s`, `0/8` / `1/8` | `2.25 s`, `0/8` / `1/8` | Hatch starts closed at `0.0°` |

## Dev seeds 16-23 calibration

40 trials on Panda+Allegro with `CARRY_YAW_V = 0.38` and `PLACE_OFFSET_LOCAL = (0.040, -0.006)` (`time_limit = 175.0 s`):

| Plan | Rules off | Completed | Timeouts | Time range (s) | Score | Last event |
|---|---|---|---|---|---|---|
| `pack_large_first` | none | 8/8 | 0 | `109.40-116.31` | 8 | `hatch_latched` |
| `pack_small_first` | none | 0/8 | 0 | `106.99-112.72` | 7 | `cargo_stacked_over_rim` |
| `pack_small_first` | `single_layer_hold` | 8/8 | 0 | `106.99-112.72` | 8 | `hatch_latched` |
| `latch_empty_hold` | none | 0/8 | 0 | `2.07-2.28` | 0 | `incomplete_cargo_latched` |
| `latch_empty_hold` | `all_catch_required` | 8/8 | 0 | `2.07-2.28` | 1 | `hatch_latched` |

`1.5x` slowest dev win (`116.31 s`) is `174.47 s`, rounded up to `time_limit = 175.0 s`.

## Failed and why

- **West-aisle routing, unwrapped yaw, and `close_hatch` jam:** same fixes as `../dredge-cargo-hold-google-robot` (`EAST_AISLE_X = 1.24`, unwrapped `tyaw`, south-west pre-approach to `65°`, vertical descent waypoints).
- **`ALLEGRO_PINCH_TIGHT` scooped DREDGE's narrow `48 mm` handles:** tight curl popped lighter items (`0.14-0.22 kg`) `+60-66 mm` forward and up into the palm (`dz=0.000` vs `crab_pot`'s `dz=-0.050`). Switching to an inward-adducted 4-finger handle cage (`ffj0=-0.35`, `mfj0=0.0`, `rfj0=+0.35`, `GRASP_DX_LOCAL=-0.015`, `GRASP_DY_LOCAL=+0.008`, `GRASP_Z_OFF=0.044`) held all 6 items cleanly with zero drops across `dt=0.002` and `dt=0.001`.
- **`ALLEGRO_RELEASE` swept the thumb sideways across the handle:** dropping `thj0` (`1.38 -> 0.30`) and `thj1` (`0.96 -> -0.05`) slapped lighter items `-35..-58 mm` sideways on release. Keeping `thj0=1.38` and `thj1=0.96` constant (pure X-axis pull-back, `PLACE_OPEN_SPEED=4.0`, `OPEN_STEPS=42`) fixed the release sweep.
- **Seeds `7` and `109` clipped `barracuda` and `cod` at `8817a8d` (`CARRY_YAW_V = 0.55`, `PLACE_OFFSET_LOCAL = (0.046, -0.004)`):** `78/80` passed, with `barracuda`/`cod` overlapping slightly by `~10 mm`. Lowering `CARRY_YAW_V` to `0.38` and adjusting `PLACE_OFFSET_LOCAL` to `(0.040, -0.006)` passed `50/50` parity and dev `16-23` checks cleanly.
