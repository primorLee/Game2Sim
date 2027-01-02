# Work record — Portal: Weighted Cube & Aperture Chamberlock (Stanford TidyBot)

## Empty-scene robot measurements (Stanford TidyBot: Holonomic Base + Kinova Gen3 7-DOF + Robotiq 2F-85)

| Measure | Measured value (MuJoCo 4.2.0) | Chamber requirement |
|---|---|---|
| Model & provenance | Stanford TidyBot (`stanford_tidybot`, MIT License, Google DeepMind MuJoCo Menagerie SHA `75baad4273c9baa79bbafd158a96098831a96b3a`) | Third distinct robot model & manufacturer alongside Franka Emika Panda (Robot 1) and Universal Robots UR5e + Wonik Allegro (Robot 2) |
| Footprint & doorway clearance | `0.568 m × 0.568 m` native holonomic mobile base (`tb_bumper` half-width `0.284 m`) | `1.76 m` Sliding Glass Security Gate & Hazard Corridor doorway; `0.62 m` button standoff clears `0.28 m` button collar by `5.6 cm` |
| Arm reach & IK accuracy | `0.90 m` radial Kinova Gen3 7-DOF arm (`tb_joint_1..7`, 4 continuous joints + 3 limited joints); floor `z = 0.045 m` IK error `0.28 mm` to high shelf `z = 1.25 m` IK error `0.48 mm` | Cube handles at `z = 0.268–0.47 m`, Release Lever tip at `z = 0.65 m` (`0.55–0.62 m` stand offsets) |
| Gripper aperture & force | Robotiq 2F-85 4-bar linkage parallel gripper: `83.8 mm` open (`ctrl = 0`), `6.3 mm` closed (`ctrl = 255`); actuator scaled 4× within datasheet spec (`20–235 N`, ~`80–110 N` real grip force), silicone pad friction `1.1–1.2` | `34 mm` Weighted Cube lifting bar and `32 mm` Hinged Release Lever lug |
| Payload & bilateral contact | `1.5–2.20 kg` lifted cleanly from floor and Pedestal Dropper tray with real bilateral `tb_left_pad` + `tb_right_pad` contacts (`cone="elliptic"`, `impratio="10"`), carried at `1.24 m/s`, zero welds | `2.20 kg` Weighted Storage Cube A & Companion Cube B |
| Speed & simulation throughput | `1.62 m/s` free, `1.24 m/s` loaded (`2.05 / 1.25 rad/s` yaw); `~9.3 ms / 1,000 steps` empty-scene, `~3.2 s` per full chamber trial on 1 CPU core | `~18.96 m` median win route; completes in `~53.2 s` mean (`1.0x` time scale, `80.0 s` clock) |

## Done

- Created third distinct robot embodiment `portal-weighted-cube-chamber-tidybot` (`{"base": "wheeled", "hand": "gripper", "robots": 1}`) sharing the **100% identical** Aperture Science Test Chamber scene, procedural textures, 2.20 kg Weighted Cubes, 860 N/m Super Buttons, Sliding Glass Security Gate, sweeping Hazard Bars, Hinged Release Lever, Pedestal Dropper, Chamberlock Exit Door, rules, seeds (`100..115` declared, `200..215` unseen), scoring, and `80.0 s` clock (`1.0x` time scale) with Robot 1 (`../portal-weighted-cube-chamber/`) and Robot 2 (`../portal-weighted-cube-chamber-ur5e-allegro/`).
- Integrated Stanford TidyBot (`env/tidybot/{tidybot.xml,tidybot_assets.zip,LICENSE_TIDYBOT}`, MIT License) using `mujoco.mj_fwdPosition` inside exact-quaternion 7-DOF damped-LS IK, proper continuous-joint unwrapping for `tb_joint_{1,3,5,7}`, and strict bilateral `tb_left_pad` + `tb_right_pad` contact gating inside `Held`. Zero welds, zero gluing, zero teleportation.
- Verified `36/36` unit tests pass with MuJoCo (`29/29` pure-stdlib tests pass, `7` MuJoCo tests cleanly skipped under `python3 -S`) and `216/216` layouts (`seeds 0-215`) pass with **0 problems** (`results/layouts.csv`).
- Verified all 80 trials (`16×4` declared on `100..115` + `16` unseen `win` on `200..215`) with **16/16 `win`**, **0/16 `lose`**, **16/16 `lose_rule_off`**, **0/16 `shortcut`** (`16/16` clean timeouts at `80.0 s`, `20.64 s` completion when `dual_button_and_lever_enforcement` is OFF), **16/16 unseen `win`**, exact bit-for-bit replay, and idle baseline (`--try nothing --seeds 100`).

## Attempts that failed, and what fixed them

1. **Continuous Kinova Gen3 joints & horizontal default carry pose:** Initial probe showed `tb_joint_{1,3,5,7}` are unlimited (`jnt_limited == 0, jnt_range == [0, 0]`) and the Menagerie default home pose points the gripper horizontally forward (`x = +0.60 m`). Added `arm_limited`-aware joint clamping + `_wrap_arm_q` shortest-branch unwrapping and solved symmetric top-down vertical `Q_HOME` (`x = 0.36 m, z = 0.56 m`) and `Q_CARRY` (`x = 0.45 m, z = 0.60 m`) configurations.
2. **164-deg wrist whip during `shortcut` Button 2 placement:** In `place_on_button`, flipping symmetric handle yaw relative to `robot_yaw` instead of the live gripper pad axis caused `delta_q[6] = -2.86 rad` in `0.34 s` after a 180-deg turn, flinging Cube A off Button 2. Reading the live `grip_site` X-axis (`R_place = _hand_down_mat(atan2(g_x[1], g_x[0]))`) reduced placement wrist rotation to `~0 rad` and fixed `shortcut` (`16/16` clean Button 2 seatings when rule-off, `16/16` clean `single_cube_relay_attempt` timeouts when rule-on).
3. **Seed 101 Companion Cube lip graze at low carry height:** Carrying `cube_b` at `grip_site z = 0.52 m` left the cube bottom at `z = 0.252 m`, `4 mm` below the `0.256 m` Pedestal Dropper north alignment lip, tilting the cube during the Westbound turn on seed 101. Raising `Q_CARRY` to `z = 0.60 m` (cube bottom `z = 0.332 m`, `+7.6 cm` above the lip) and matching loaded speed/accel (`1.24 m/s`, `1.25 rad/s`, `3.0 m/s²`) brought all 80 trials to `100%` clean pass (`16/16 win`, `16/16 win_new`, `16/16 lose_rule_off`, `0/16 lose`, `0/16 shortcut`).

## Open / known limits

- Simulation-only verification (not played in original *Portal*, not tested on physical Stanford TidyBot hardware, and not yet evaluated with a learned/VLM policy).
- Mobile base uses a planar non-tipping 3-DOF base (`base_x`, `base_y`, `base_yaw`) inside `robot_base` carrying TidyBot's native holonomic chassis geometry.
