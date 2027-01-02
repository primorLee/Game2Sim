# Notes

## The brief

Franka Emika Panda (`franka_emika_panda/panda_nohand.xml`, Apache-2.0) mounted on a wheeled pedestal + Wonik Allegro Hand (`wonik_allegro/right_hand.xml`, 16-DoF dexterous hand, BSD-3-Clause), both from MuJoCo Menagerie @ `75baad4273c9baa79bbafd158a96098831a96b3a`, plays the exact same Papa's Burgeria three-ticket diner shift (`papas-burgeria`, Time pressure) as Stretch 3 and Google Robot with identical scene geometry, cook times (`k=1.0`), scoring, and seeds.

- Winning plan (`interleaved_grill`), losing plan (`serial_tickets`), shortcut (`serve_raw_patty`), tested rule (`order_deadline = 243.0 s`).
- Added as the third of three distinct robot models in PR #156, crossing gripper vs dexterous-hand embodiments.

## Measurements of the robot (Panda + Allegro)

Empty-scene benchmark (`mujoco==4.2.0`, `timestep=0.002` vs `0.001`, `cone=elliptic`, `impratio=10`):

| Measure | `dt=0.002` | `dt=0.001` | Notes |
|---|---|---|---|
| `patty` (`0.18 kg`) lift / carry | `231.3 / 232.2 mm` | `227.7 / 229.7 mm` | `0.0 mm` yaw asymmetry (`0` vs `pi`) |
| `dish` lift / carry | `220.6 / 220.0 mm` | `222.2 / 223.4 mm` | `0.0 mm` yaw asymmetry |
| `heavy_iron` (`0.65 kg`) lift / carry | `213.5 / 214.6 mm` | `214.1 / 212.5 mm` | `0.0 mm` yaw asymmetry |
| Button press travel | `28.4 mm` (`27.5` heavy test) | `28.4 mm` (`14.4` heavy test) | Trigger threshold `12.0 mm` |
| Reach IK (`x=0.50, z=0.16..0.80`) | `0.09-0.44 mm` | `0.0004-0.0007 rad` | Clean down-facing seed |
| Seed-0 `interleaved_grill` (`order_deadline` off) | `202.96 s` (3/3) | `202.99 s` (3/3) | `+0.03 s`, all 3 flips `-1.00` |
| Seed-0 `serial_tickets` (`order_deadline` off) | `282.48 s` (3/3) | `285.46 s` (3/3) | `+2.98 s`, all 3 flips `-1.00` |
| Seed-0 `serve_raw_patty` | `148.23 s` (0/3) | `148.42 s` (0/3) | `+0.19 s`, 3/3 `undercooked_patty_served` |

## Dev-seed calibration (seeds 16-23, held out from reported seeds 0-15)

| Condition | Completed | Elapsed range (s) | Source score | Last event |
|---|---|---|---|---|
| `interleaved_grill` (`order_deadline` off) | 8/8 | `201.91-203.15` | 3.00 | `completed` |
| `serial_tickets` (`order_deadline` off) | 8/8 | `282.03-282.84` | 3.00 | `completed` |
| `serve_raw_patty` (rules on) | 0/8 | `147.33-148.42` | 0.00 | `shift_failed_bad_orders` |
| `serve_raw_patty` (`cook_check` off) | 8/8 | `147.33-148.42` | 3.00 | `completed` |

Midpoint between slowest dev win (`203.15 s`) and fastest dev serial loss (`282.03 s`) is `242.59 s`; locked `order_deadline` at `243.0 s`.

## Done

- Built `env/panda_allegro_rig.py` mounting Menagerie Panda + Allegro Hand on a simple wheeled pedestal with DLS-IK, unobstructed `head_camera`/`wrist_camera`, native `gravcomp="1"`, and 16-DoF fingertip contact grasping.
- Completed 160-seed layout scan, visually verified all 5 preview PNGs, verified 18/18 unit tests (3 skipped), passed 6/6 seed-0 `dt=0.002/0.001` checks, and calibrated `order_deadline = 243.0 s` on dev seeds `16-23` (32/32).

## Failed, and why

1. **Ingredient flings on 180-degree turns**: high speed + wrapped target yaw flung `lettuce`/`tbun_2` out of the Allegro hand. Fixed with `CARRY_R=0.36`, continuous `tyaw`, base gains `kp=3200/kv=480/±700` (`kp=900/kv=140/±200` yaw), and `MAX_BASE_V=0.62`, `MAX_YAW_V=1.3`.
2. **Flip corner slips on box-collision patties**: unaligned wrist yaw gripped patty corners (`1/4` flips). Aligning wrist yaw `mod 90°` to item `xmat` yaw turned flips to `5/5`, and tuning flip release height to `GRILL_Z + 0.145` with `-110°` roll eliminated corner slips.
3. **`link6` hitting neighboring patty during flip**: rolling at `GRILL_Z + 0.078` clipped `patty_2`. Raised flip roll to `fz = GRILL_Z + 0.185`, descended to `GRILL_Z + 0.145` for release, lifted to `GRILL_Z + 0.30` before unwinding `-60° -> 0°`.
4. **Square-box edge balance after flip (seed 14 `patty_3`, dev seeds 17/19, `dt=0.001` seed 0 `patty_2`)**: the rigid box patty (`0.034 x 0.034 x 0.013`) has a flat `26 mm` vertical edge, so vertical drops near `-110°..-122°` occasionally stood upright (`z=0.622`, top `0.656` vs flat top `0.614`). Added an unconditional open-loop finishing sweep at `z = GRILL_Z + 0.068` (`GRIP_PLUNGER_ARR` fist, `30 mm` above flat patties) that tips any edge-balanced patty flat without reading state.
5. **Closed-hand pocket shift and downward release sweep**: `ALLEGRO_RELEASE` (`j1=-0.10`) kicked `bbun_3` sideways at `dt=0.001`. Raised `DROP_Z_OFF=0.050`, opened sideways to `GRIP_OPEN_ARR` at `max_hand_v=6.0`, deepened grasp to `GRASP_Z_OFF=0.025` / `GRASP_MIN_GRILL_Z=GRASP_MIN_COUNTER_Z=0.038`, slowed loaded `place_at` arm extension to `max_arm_v=1.0`, and calibrated `PLACE_OFFSET_LOCAL=(0.016, 0.011)`.
6. **Base drift inside `_move_ee_mat`**: freezing `self.base_pose()` instead of holding commanded `(sx, sy, self.ctrl_cmd[2])` jerked `bbun_1` off-center (`+53 mm`). Holding `(sx, sy, float(self.ctrl_cmd[2]))` with `max_arm_v=1.6` stabilized placement.
7. **Rejected `noslip_iterations=2`**: passed seed 0 (`6/6`) but caused fingertip sticking during `GRIP_OPEN_ARR` release across dev seeds `16-23` (`win_off` dropped `8/8 -> 2/8`, `ser_off` `8/8 -> 4/8`, `raw_off` `8/8 -> 6/8`). Reverted to `noslip=0` and fixed carry creep via `GRASP_Z_OFF=0.025` + `place_at max_arm_v=1.0` instead.
8. **Leftover `world.step_ctrl` in `capture.py` idle loop**: replaced with `world.step_idle()`.
