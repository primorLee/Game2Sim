# Notes

## The brief

Franka Emika Panda (`franka_emika_panda/panda_nohand.xml`, Apache-2.0) mounted on a wheeled pedestal + Wonik Allegro Hand (`wonik_allegro/right_hand.xml`, 16-DoF dexterous hand, BSD-3-Clause), both from MuJoCo Menagerie @ `75baad4273c9baa79bbafd158a96098831a96b3a`, plays the exact same Papa's Burgeria three-ticket diner shift (`papas-burgeria`, Time pressure) as Stretch 3 and Google Robot with identical scene geometry, cook times (`k=1.0`), scoring, and seeds.

- Winning plan (`interleaved_grill`), losing plan (`serial_tickets`), shortcut (`serve_raw_patty`), tested rule (`order_deadline = 242.0 s`).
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
| Seed-0 `interleaved_grill` (`order_deadline` off) | `200.15 s` (3/3) | `200.66 s` (3/3) | `+0.51 s`, all 3 flips `-1.00` |
| Seed-0 `serial_tickets` (`order_deadline` off) | `283.60 s` (3/3) | `284.25 s` (3/3) | `+0.65 s`, all 3 flips `-1.00` |
| Seed-0 `serve_raw_patty` | `145.87 s` (0/3) | `146.10 s` (0/3) | `+0.23 s`, 3/3 `undercooked_patty_served` |

## Dev-seed calibration (seeds 16-23, held out from reported seeds 0-15)

| Condition | Completed | Elapsed range (s) | Source score | Last event |
|---|---|---|---|---|
| `interleaved_grill` (`order_deadline` off) | 8/8 | `199.12-201.03` | 3.00 | `completed` |
| `serial_tickets` (`order_deadline` off) | 8/8 | `283.01-284.41` | 3.00 | `completed` |
| `serve_raw_patty` (rules on) | 0/8 | `144.97-146.08` | 0.00 | `shift_failed_bad_orders` |
| `serve_raw_patty` (`cook_check` off) | 8/8 | `144.97-146.08` | 3.00 | `completed` |

Midpoint between slowest dev win (`201.03 s`) and fastest dev serial loss (`283.01 s`) is `242.02 s`; locked `order_deadline` at `242.0 s`.

## Done

- Built `env/panda_allegro_rig.py` mounting Menagerie Panda + Allegro Hand on a simple wheeled pedestal with DLS-IK, unobstructed `head_camera`/`wrist_camera`, native `gravcomp="1"`, and 16-DoF fingertip contact grasping.
- Completed 160-seed layout scan, visually verified all 5 preview PNGs, verified 18/18 unit tests (3 skipped), passed 6/6 seed-0 `dt=0.002/0.001` checks, and calibrated `order_deadline = 242.0 s` on dev seeds `16-23`.

## Failed, and why

1. **Ingredient flings on 180-degree turns**: high speed + wrapped target yaw flung `lettuce`/`tbun_2` out of the Allegro hand. Fixed with `CARRY_R=0.36`, continuous `tyaw`, base gains `kp=3200/kv=480/±700` (`kp=900/kv=140/±200` yaw), and `MAX_BASE_V=0.62`, `MAX_YAW_V=1.3`.
2. **Flip corner slips on box-collision patties**: unaligned wrist yaw gripped patty corners (`1/4` flips). Aligning wrist yaw `mod 90°` to item `xmat` yaw turned flips to `5/5`, and tuning flip roll angle to `-122°` gave `24/24` (`-128°` dropped to `18/24`, `-150°` to `0/3`).
3. **`link6` hitting neighboring patty during flip**: rolling at `GRILL_Z + 0.078` clipped `patty_2`. Raised flip roll to `fz = GRILL_Z + 0.185`, descended to `GRILL_Z + 0.125` for release, lifted to `GRILL_Z + 0.30` before unwinding `-60° -> 0°` (`85 mm` clearance above neighbor patties).
4. **Closed-hand pocket shift and downward release sweep**: `ALLEGRO_RELEASE` (`j1=-0.10`) kicked `bbun_3` sideways at `dt=0.001`, and `PLACE_OFFSET_LOCAL=(0.048, 0.015)` over-compensated by `27 mm` along tool-X. Raised `DROP_Z_OFF=0.050`, opened sideways to `GRIP_OPEN_ARR` at `max_hand_v=6.0`, and calibrated `PLACE_OFFSET_LOCAL=(0.021, 0.019)`.
5. **Base drift inside `_move_ee_mat` (`serial_tickets` `dt=0.001` ticket 1)**: freezing `self.base_pose()` instead of holding commanded `(sx, sy, self.ctrl_cmd[2])` and extending at `max_arm_v=2.2` jerked `bbun_1` off-center (`+53 mm`). Holding `(sx, sy, float(self.ctrl_cmd[2]))` with `max_arm_v=1.6` passed all 6/6 `dt=0.002/0.001` runs (`+0.23` to `+0.65 s` parity).
6. **Attempted thumb re-centering (`cand_pick`)**: lowering thumb `j13` to `0.70` reduced pinch stability (`interleaved_grill` failed). Reverted to `ALLEGRO_PINCH_TIGHT` plus non-drifting `_move_ee_mat`.
7. **Leftover `world.step_ctrl` in `capture.py` idle loop**: replaced with `world.step_idle()`.
