# Notes

## The brief

Single wheeled gripper robot works a three-ticket shift inspired by Papa's Burgeria (`papas-burgeria`, Time pressure). It transfers three patties onto a griddle, flips each 180 degrees with a wrist roll, builds three ticket-specific 4-layer burgers (`bbun`, `patty`, `topping`, `tbun`), and presses a spring-loaded service bell.

- Winning plan (`interleaved_grill`): puts all three patties on the grill first, stages bottom buns while side A cooks, flips all three, pulls all three off before topping/serving.
- Losing plan (`serial_tickets`): identical skills, one scheduling difference (completes Ticket 1, then Ticket 2, then Ticket 3).
- Shortcut (`serve_raw_patty`): skips the grill and rings the bell with raw patties (blocked by `cook_check`; wins ~45 s faster than `interleaved_grill` when `cook_check` is off).
- Tested rule: `order_deadline` (215.0 s, calibrated on dev seeds 16-23).

## Measurements of the robot

Measured in MuJoCo 4.2.0 (`timestep=0.002`, `cone=elliptic`, `impratio=10`, coupled fingers with `solref="0.004 1" priority="1"`, pad friction `1.6`) on seed 0:

| Measure | Value | Compared with |
|---|---|---|
| Total pad normal force (both pads) | 39.48 N | Heaviest item (`patty`, 0.18 kg) weight 1.77 N |
| Friction holding capacity | 63.16 N | 35.8x safety factor against gravity |
| Grip width | 0.000-0.110 m (open command 0.096 m) | Widest items (`bbun`/`tbun`) 0.070 m (1.3 cm margin/side) |
| Reach (base center to pad center) | 0.255-0.635 m | Counter item offset from stand 0.46 m (`reach=0.205 m`) |
| Lift wrist Z range | 0.300-0.640 m | Counter items 0.370-0.381 m; top bun on tray 0.451 m; carry 0.530 m |
| Chassis footprint | 0.36 x 0.34 m | Central aisle 2.50 x 2.10 m; 0.12 m+ clearance to north counter |
| Max base / lift / reach / roll slew | 1.60 m/s, 0.65 m/s, 0.80 m/s, 4.2 rad/s | Smooth slewed position commands at 100 Hz control |
| Single `pick_item` / `place_at` | 4.48 s / 4.03 s | Place XY error 1.02 mm on burner 0 |
| Single `flip_patty` (180 deg wrist roll) | 5.25 s | `up_z`: +1.000 -> -1.000, XY slip 1.34 mm |
| Single `press_bell` | 7.04 s (includes cross-kitchen drive) | Min bell slide travel -12.86 mm (trigger <= -12.0 mm) |

## Timestep-halving check (seed 0, `interleaved_grill`)

| Physics `timestep` | Completed | Timed out | Elapsed (s) | Source score | Benchmark score |
|---|---|---|---|---|---|
| 0.002 s | True | False | 169.650 | 3 | 100.0 |
| 0.001 s | True | False | 169.840 | 3 | 100.0 |

Difference: +0.19 s, identical outcome and score.

## Dev-seed calibration (seeds 16-23, held out from reported seeds 0-15)

| Condition | Completed | Elapsed range (s) | Source score | Last event |
|---|---|---|---|---|
| `interleaved_grill` (`order_deadline` off) | 8/8 | 169.42-170.52 (med 170.11) | 3 | `completed` |
| `serial_tickets` (`order_deadline` off) | 8/8 | 256.32-257.21 (med 256.79) | 3 | `completed` |
| `serve_raw_patty` (rules on) | 0/8 | 125.02-126.39 (med 125.53) | 0 | `shift_failed_bad_orders` |
| `serve_raw_patty` (`cook_check` off) | 8/8 | 125.02-126.39 (med 125.53) | 3 | `completed` |

Midpoint between slowest dev win (170.52 s) and fastest dev loss (256.32 s) is 213.42 s; locked `order_deadline` at 215.0 s.

## Done

- Pure-stdlib `env/rules.py`, `env/detect.py`, `env/layout.py`, and unit tests.
- MuJoCo world with coupled parallel-jaw fingers, 180-degree wrist roll, spring-loaded service bell, dual-face patty visuals, and offscreen cameras.
- Shared-skill policies (`interleaved_grill`, `serial_tickets`, `serve_raw_patty`, `nothing`).
- 160-seed layout scan (seeds 0-159, zero problems, 160 unique layouts).
- Dev-seed calibration (seeds 16-23) and timestep-halving check (seed 0).
- Visual realism pass: added 6 procedural PNG textures (`env/textures/`) and visual-only diner surroundings (range hood, menu board, ticket rail, pendant lamps, cabinet panels/pulls, griddle grates/guards, condiments); verified 8/8 identical replay on seeds 0-1 before re-running `--again`.

## Open

- Live comparison with the original game, learned policies, and real hardware remain untested.

## Failed, and why

1. **Slide-joint origin doubled**: `<body name="burgerbot" pos="{rx} {ry} 0">` added to `qpos` `base_x`/`base_y`, placing the robot at `(2*rx, 2*ry)`. Fixed by setting body origin to `(0, 0, 0)`.
2. **Service bell jammed against base ring**: `bell_dome` started flush against `bell_ring`, blocking downward travel at `-0.34 mm`. Fixed with `<contact><exclude body1="service_bell_base" body2="service_bell_plunger"/>`.
3. **`tbun_1`/`tbun_3` corner clip and Y clamp**: `base_y` upper range `0.72` clamped reach to upper west prep slots, and diagonal travel across `y > 0.56` clipped the SW corner of the north counter. Fixed by narrowing `NORTH_COUNTER` (`hx=0.62`, griddle `0.56`), expanding `base_y` range to `1.05`, and enforcing L-shaped corridor routing in `drive_to` for `y > 0.56`.
4. **Early patty burns during assembly**: transferring `patty_1` + topping + top bun before pulling `patty_2`/`patty_3` off the grill burned them under `burn_s=70 s`. Fixed by pulling all three cooked patties off before topping/serving and raising `burn_s` to `90 s`.
5. **Generator exhaustion check bug**: `next(moves, None) is None` matched every `yield` in `env/trial.py` and `capture.py`, inserting an extra idle step after every control tick (233 s vs 169.6 s). Fixed with `try: next(moves) except StopIteration:`.
