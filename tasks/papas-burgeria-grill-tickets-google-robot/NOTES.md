# Notes

## The brief

Google Robot (MuJoCo Menagerie `google_robot/robot.xml` @ `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0, zero `<equality>` constraints) plays the exact same Papa's Burgeria three-ticket diner shift (`papas-burgeria`, Time pressure) as Stretch 3 with identical scene geometry, cook times (`k=1.0`), scoring, and seeds.

- Winning plan (`interleaved_grill`), losing plan (`serial_tickets`), shortcut (`serve_raw_patty`), tested rule (`order_deadline = 274.0 s`).
- Added as the second of three distinct robot models in PR #156 (alongside Stretch 3 and Franka Panda + Wonik Allegro Hand).

## Measurements of the robot (Google Robot)

Empty-scene benchmark (`mujoco==4.2.0`, `timestep=0.002` vs `0.001`, `cone=elliptic`, `impratio=10`):

| Measure | `dt=0.002` | `dt=0.001` | Notes |
|---|---|---|---|
| `patty` (`0.18 kg`) lift / carry | `189.4 / 190.8 mm` | `189.6 / 190.9 mm` | `0.0 mm` yaw asymmetry (`0` vs `pi`) |
| `dish` lift / carry | `182.0 / 184.1 mm` | `181.9 / 184.0 mm` | `0.0 mm` yaw asymmetry |
| `heavy_iron` (`0.65 kg`) lift / carry | `168.7 / 170.8 mm` | `168.7 / 170.7 mm` | `0.0 mm` yaw asymmetry |
| Button press travel | `26.6 mm` | `26.6 mm` | Trigger threshold `12.0 mm` |
| Reach IK (`x=0.50, z=0.16..0.80`) | `0.12-0.87 mm` | `0.0002-0.0007 rad` | `r_down = diag(-1, 1, -1)` avoids `[-4.49, 1.35]` limit |
| Seed-0 full rollout `dt` parity (`interleaved_grill`) | `236.14 s` (3/3) | `236.94 s` (3/3) | `+0.80 s`, all 3 flips `-1.00` |
| Seed-0 `serial_tickets` (`order_deadline` off) | `313.45 s` (3/3) | `313.58 s` (3/3) | `+0.13 s`, all 3 flips `-1.00` |
| Seed-0 `serve_raw_patty` | `164.22 s` (0/3) | `164.30 s` (0/3) | `+0.08 s`, 3/3 `undercooked_patty_served` |

## Dev-seed calibration (seeds 16-23, held out from reported seeds 0-15)

| Condition | Completed | Elapsed range (s) | Source score | Last event |
|---|---|---|---|---|
| `interleaved_grill` (`order_deadline` off) | 8/8 | `235.11-236.84` | 3.00 | `completed` |
| `serial_tickets` (`order_deadline` off) | 8/8 | `311.94-313.33` | 3.00 | `completed` |
| `serve_raw_patty` (rules on) | 0/8 | `162.90-164.06` | 0.00 | `shift_failed_bad_orders` |
| `serve_raw_patty` (`cook_check` off) | 8/8 | `162.90-164.06` | 3.00 | `completed` |

Midpoint between slowest dev win (`236.84 s`) and fastest dev serial loss (`311.94 s`) is `274.39 s`; locked `order_deadline` at `274.0 s`.

## Done

- Built `env/google_robot_rig.py` with exact quaternion DLS-IK, unobstructed `head_camera`/`wrist_camera`, zero `<equality>`, and `base_link pos="0 0 0.0655"`.
- Frozen env commit `0b21a79`; completed 160-seed layout scan, all 5 preview PNGs visually verified, 80/80 base trials + 16/16 new-seed wins (`100-115`), `win.mp4`, and 19 recordings.

## Failed, and why

1. **Abandoned TidyBot (Robotiq 2F-85)**: 4-bar equality constraints caused `11-13 mm` pad Z-tilt and `dt=0.002/0.001` divergence. Replaced with Google Robot (zero equality constraints).
2. **`base_link` floor jam**: Menagerie default `pos="0 0 0.06205"` pressed wheel cylinders (`r=0.06435 m`) `-2.3 mm` into `z=0`, pinning the planar base. Raised to `pos="0 0 0.0655"`.
3. **IK yaw limit with `diag(1, -1, -1)`**: `joint_torso` and `joint_gripper` share `[-4.49, 1.35]`, causing `0.70 rad` error at `yaw=0, pi/2`. Switched to `r_down = diag(-1, 1, -1)` (`0.12-0.18 mm` across all yaws).
4. **IK branch jump during `-90 -> -180` flip**: `joint_forearm` jumped `-2.00 -> +0.99` on `patty_2`/`patty_3`, dropping both patties without inverting. Replaced the `-90 -> -180` IK calls with direct `joint_gripper` rotation (`q_lift[6] - pi/2`, `q_lift[6] - pi`) holding `q_lift[:6]` fixed.
5. **Base overshoot during flips**: raised base actuator gains to `kp=3600, kv=550, forcerange=±900` (`kp=900, kv=140, ±200` yaw) and capped default `max_base_v=1.10, max_yaw_v=2.4`.
6. **Leftover `world.step_ctrl` in `capture.py` idle loop**: replaced with `world.step_idle()`.
