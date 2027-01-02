# Notes

## The brief

Sibling dexterous-hand robot task (`franka_emika_panda` + `wonik_allegro` on wheeled pedestal) for PR `#158` (`untitled-goose-game-picnic`). Identical garden geometry, rules, scoring, and seeds as `untitled-goose-game-picnic` (Stretch 3) and `untitled-goose-game-picnic-google-robot`.

## Measurements of the robot

Measured on seed `0` (`lure_and_steal`, `timestep=0.002` vs `0.001`):

| Measure | Value | Compared with |
|---|---|---|
| Max hinged gate angle | `95.1 deg` (`dt=0.002` & `0.001`) | Open threshold `60.0 deg` |
| Max faucet plunger travel | `24.9 mm` (`dt=0.002`) / `25.0 mm` (`dt=0.001`), resting sag `5.9 mm` | Press threshold `12.0 mm` |
| Timestep halving (`lure_and_steal`) | `107.21 s` (`dt=0.002`) vs `107.27 s` (`dt=0.001`) | `5/5`, `100.00`, `5` lures |
| Timestep halving (`ignore_gardener`) | `6.21 s` on / `85.45 s` off vs `6.22 s` / `85.50 s` | `gardener_spotted` / `completed` |
| Timestep halving (`pass_over_hedge`) | `56.46 s` on / `56.46 s` off vs `56.55 s` / `56.55 s` | `picnic_invalid_over_hedge` / `completed` |

## Dev seeds 16-23 calibration

40 trials (prior to locking `time_limit = 165.0 s`):

| Plan | Rules off | Completed | Timeouts | Time range (s) | Score | Bench | Last event |
|---|---|---|---|---|---|---|---|
| `lure_and_steal` | none | 8/8 | 0 | `106.99-107.22` | 5 | 100.0 | `completed` |
| `ignore_gardener` | none | 0/8 | 0 | `6.17-6.25` | 0 | 16.67 | `gardener_spotted` |
| `ignore_gardener` | `gardener_notice` | 8/8 | 0 | `85.32-85.41` | 5 | 100.0 | `completed` |
| `pass_over_hedge` | none | 0/8 | 0 | `56.57-56.76` | 0 | 0.0 | `picnic_invalid_over_hedge` |
| `pass_over_hedge` | `gate_only_delivery` | 8/8 | 0 | `56.57-56.76` | 5 | 83.33 | `completed` |

`time_limit` locked to `165.0 s` (`1.5x` slowest dev win `107.22 s`, rounded up).

## Failed, and why

- **Faucet soft-stop overshoot at `FAUCET_PRESS_Z = 0.004`:** initial fist target pushed the `faucet_slide` plunger (`range="-0.024 0.0"`) past its joint limit to `37.2 mm`. Swept `0.018 / 0.026 / 0.032 / 0.038 m` and set `FAUCET_PRESS_Z = 0.032`, yielding `24.9 mm` (`dt=0.002`) / `25.0 mm` (`dt=0.001`).
- Note: reused Burgeria's validated non-drifting `_move_ee_mat`, `ALLEGRO_PINCH_TIGHT`, `GRASP_Z_OFF=0.025`, `DROP_Z_OFF=0.050`, `PLACE_OFFSET_LOCAL=(0.016, 0.011)`, `CARRY_BASE_V=0.62`, `CARRY_YAW_V=1.3`, and zero `noslip_iterations`.
