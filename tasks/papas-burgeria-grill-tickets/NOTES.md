# Notes

## The brief

Hello Robot Stretch 3 (MuJoCo Menagerie @ `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0) works a three-ticket diner shift inspired by Papa's Burgeria (`papas-burgeria`, Time pressure). It transfers three patties onto a griddle, flips each 180 degrees using `joint_wrist_roll`, builds three ticket-specific 4-layer burgers (`bbun`, `patty`, `topping`, `tbun`), and presses a spring-loaded brass service bell.

- Winning plan (`interleaved_grill`): puts all three patties on the grill first, stages bottom buns while side A cooks, flips all three, pulls all three off before topping/serving.
- Losing plan (`serial_tickets`): identical skills, one scheduling difference (completes Ticket 1, then Ticket 2, then Ticket 3).
- Shortcut (`serve_raw_patty`): skips the grill and rings the bell with raw patties (blocked by `cook_check`; wins ~35 s faster than `interleaved_grill` when `cook_check` is off).
- Tested rule: `order_deadline` (`224.0 s`, calibrated on dev seeds `16-23`).

## Measurements of the robot (Hello Robot Stretch 3)

Measured in MuJoCo 4.2.0 (`timestep=0.002`, `cone=elliptic`, `impratio=10`, `multiccd` enabled, published Stretch 3 compliant rubber fingertips and `±70 N` lift / `±56 N` arm limits) on seed `0`:

| Measure | Value | Compared with |
|---|---|---|
| Peak fingertip normal force (`close:patty_1`) | `58.27 N` | Heaviest item (`patty`, `0.18 kg`, weight `1.77 N`) |
| Grip opening range (`joint_gripper_slide`) | `-0.02..0.04 m` (`0.002..0.206 m` tip gap) | `FINGER_OPEN=0.026` clears `0.070 m` buns cleanly without brushing `0.17 m` neighbors |
| Telescoping reach (`link_grasp_center` `-Y`) | `0.415..0.935 m` | Counter items reachable from `west=-0.78`, `east=0.78`, `north=0.38` |
| Lift range (`link_grasp_center` Z) | `0.115..1.215 m` | Counters `0.580 m`, griddle `0.588 m`, carry `0.760 m` |
| Max service bell travel (`bell_slide`) | `-14.03 mm` | Trigger threshold `<= -12.0 mm` |
| Max base / lift / reach / roll slew | `1.60 m/s`, `0.65 m/s`, `0.80 m/s`, `4.2 rad/s` | Smooth slewed 100 Hz control commands |
| Timestep halving (`dt=0.002` vs `0.001`) | `180.30 s` vs `180.41 s` (`+0.11 s`) | Identical `3/3`, `100.0` |

## Dev-seed calibration (seeds 16-23, held out from reported seeds 0-15)

| Condition | Completed | Elapsed range (s) | Source score | Last event |
|---|---|---|---|---|
| `interleaved_grill` (rules on) | 8/8 | `179.72-180.67` | 3.00 | `completed` |
| `serial_tickets` (prior `215.0 s` clock) | 0/8 | `215.00` (8 TO) | 2.00 | `order_deadline_expired` |
| `serial_tickets` (`order_deadline` off) | 8/8 | `267.98-268.89` | 3.00 | `completed` |
| `serve_raw_patty` (rules on) | 0/8 | `144.90-145.55` | 0.00 | `shift_failed_bad_orders` |
| `serve_raw_patty` (`cook_check` off) | 8/8 | `144.90-145.55` | 3.00 | `completed` |

Midpoint between slowest dev win (`180.67 s`) and fastest dev loss (`267.98 s`) is `224.32 s`; locked `order_deadline` at `224.0 s`.

## Done

- Switched to real **Hello Robot Stretch 3** (`env/get_robot.py` pinned to MuJoCo Menagerie `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0, SHA-256 verified) with bounded planar `(base_x, base_y, base_yaw)` simplification and upright `d435i_camera_rgb` head camera.
- Upgraded diner enclosure with 6 Poly Haven CC0 scanned textures (`env/textures/`), matte checkered floor (no glare), tall tiled walls + soffit ceiling (no black void), recessed gastronorm prep pans, range hood, `BURGERIA` slate menu board, order tickets, clock, shelf, pendants, condiments, and multi-part food props.
- Frozen env commit `12e30e8`; re-ran all 80 trials (`--again`), 160-seed layout scan, 4 preview screenshots (`results/media/preview/`), both 720p PiP videos, and all 19 recordings.

## Open

- Live comparison with the original game, learned policies, and real hardware remain untested.

## Failed, and why

1. **Stretch 3 `lift`/`arm` steady-state sag**: upstream `stretch.xml` shipped `gainprm="400" biasprm="0 -200 -100"` on `lift` and `150/-100` on `arm`, causing `11-31 mm` tracking error. Fixed by setting unit-gain `gainprm=kp`, `biasprm="0 -kp -kv"` while keeping the published `±70 N` / `±56 N` force limits.
2. **Portrait-mounted `d435i_camera_rgb` orientation and framebuffer height**: Stretch 3's head RealSense renders rotated 90° and threw `Image height 1280 > framebuffer height 720`. Fixed by setting `offheight="1280"` and rotating rendered frames `90° CCW` (`np.rot90(..., k=1)`).
3. **Rubber fingertip bottom-out and narrow open gap**: `FINGER_OPEN=0.014` clipped `patty_2` edges and fingertip `20 mm` half-height hit counters when commanding `z=iz+0.002`. Fixed with `FINGER_OPEN=0.026`, `tol_yaw=0.020`, `grasp_z`/`drop_z >= surface_z + 0.022`, and `3.12 rad` roll (inside `[-3.14, 3.14]`).
4. **Wrist / D405 housing hit griddle front edge during flips**: `link_SG3_gripper_body` (at `roll=0`) and `link_d405` (at `roll=3.12`) contacted `griddle` at `y=0.82`, halting descent `37 mm` above `patty_1`. Recessed `NORTH_COUNTER` and `griddle` front edge to `y=0.91` (`~9 cm` clearance) and matched `on_grill` bounds.
5. **Topping slip on seed `2` (`lettuce`)**: `ITEM_DIMS["topping"]` had `hz=0.010` (top at `0.600`), `2 mm` below Stretch 3 fingertip grasp height `0.602`, causing ticket 3 rejection in both `win` and `lose_rule_off`. Raised `topping` to `(0.034, 0.034, 0.014)` (`6 mm` overlap) and lowered `shadowsize` to `2048` for faster OSMesa rendering.
6. **Earlier custom-robot issues** (resolved before switching to Stretch 3): slide-joint origin doubling, bell plunger contact exclude, Y-corridor routing, `burn_s=90 s`, and `StopIteration` generator check.
