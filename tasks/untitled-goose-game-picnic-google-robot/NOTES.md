# Notes

## The brief

Sibling robot task (`google_robot`) for PR `#158` (`untitled-goose-game-picnic`). Identical garden geometry, rules, scoring, and seeds as `untitled-goose-game-picnic` (Stretch 3) and `untitled-goose-game-picnic-panda-allegro`.

## Measurements of the robot

Measured on seed `0` (`lure_and_steal`, `timestep=0.002` vs `0.001`):

| Measure | Value | Compared with |
|---|---|---|
| Max hinged gate angle | `94.9 deg` (`dt=0.002` & `0.001`) | Open threshold `60.0 deg` |
| Max faucet plunger travel | `28.8 mm` (`dt=0.002` & `0.001`, resting sag `5.9 mm`) | Press threshold `12.0 mm` |
| IK error at standing poses | `0.10–0.61 mm`, `<= 0.0008 rad` | `place_x092_y090`, `hedge_x072_y090`, `pick_x-028_y143`, `turn_x084_y090` all contact-free |
| Timestep halving (`lure_and_steal`) | `117.93 s` (`dt=0.002`) vs `117.51 s` (`dt=0.001`) | `5/5`, `100.00`, `5` lures |
| Timestep halving (`ignore_gardener`) | `7.71 s` on / `87.65 s` off vs `7.71 s` / `87.68 s` | `gardener_spotted` / `completed` |
| Timestep halving (`pass_over_hedge`) | `61.06 s` on / `61.06 s` off vs `61.08 s` / `61.08 s` | `picnic_invalid_over_hedge` / `completed` |

## Dev seeds 16-23 calibration

40 trials (prior to locking `time_limit = 180.0 s`):

| Plan | Rules off | Completed | Timeouts | Time range (s) | Score | Bench | Last event |
|---|---|---|---|---|---|---|---|
| `lure_and_steal` | none | 8/8 | 0 | `116.66-118.46` | 5 | 100.0 | `completed` |
| `ignore_gardener` | none | 0/8 | 0 | `7.63-7.75` | 0 | 16.67 | `gardener_spotted` |
| `ignore_gardener` | `gardener_notice` | 8/8 | 0 | `86.93-88.69` | 5 | 100.0 | `completed` |
| `pass_over_hedge` | none | 0/8 | 0 | `60.54-61.43` | 0 | 0.0 | `picnic_invalid_over_hedge` |
| `pass_over_hedge` | `gate_only_delivery` | 8/8 | 0 | `60.54-61.43` | 5 | 83.33 | `completed` |

`time_limit` locked to `180.0 s` (`1.5x` slowest dev win `118.46 s`, rounded up).

## Failed, and why

- **Rear bumper clipping `bed_n_frame` on `jam`:** Google Robot's rear wheel housings (`g91/g92`) extend ~`0.40 m` behind `base_link`. Standing at `x=-0.35` (`drive_to` waypoint `x=-0.42`) pinned `base_y` at `1.32` instead of `1.43` and missed `jam`. Fixed with `PICK_WEST_DIST = 0.46` and `PICK_WEST_WP_X = -0.28`.
- **Rear bumper clipping `picnic_deck` and `low_hedge_north` in east aisle:** standing at `x=0.80, yaw=pi` bumped `picnic_deck` (`x=1.16`), pushing the base west to `0.76` while IK targeted `0.80`; placing at `x=0.84, yaw=0.0` grazed `low_hedge_north` (`x=0.45`). Fixed with `PICK_EAST_X = 0.72`, `BLANKET_DIST = 0.48`, `BLANKET_MAX_X = 0.92`, and a center-aisle turn waypoint at `x=0.84, yaw=-pi/2` when reversing heading in the east aisle.
