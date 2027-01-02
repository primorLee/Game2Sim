# Work record — Outer Wilds: Ash Twin Project Warp Core Extraction (UR5e + Allegro 16-DOF)

## Done

- Built the second robot of another kind (`outer-wilds-ash-twin-warp-core-ur5e-allegro`, `{"base": "wheeled", "hand": "dexterous", "robots": 1}`) for the exact same Ash Twin Project & Vessel Bridge scene, rules (`env/rules.py`), detectors (`env/detect.py`), layouts (`env/layout.py`), seeds, policies (`policies/plans.py`), and scoring as Robot 1 (`outer-wilds-ash-twin-warp-core`, wheeled Franka Emika Panda + 2-finger parallel gripper).
- Mounted the real 6-DOF **Universal Robots UR5e** arm + 16-DOF 4-finger **Wonik Allegro Right Hand** (Google DeepMind MuJoCo Menagerie commit `75baad4273c9baa79bbafd158a96098831a96b3a`, BSD-3-Clause) on the identical 3-DOF wheeled expedition rover (`arm_mount` at `pos="0.08 0 0.28"`).
- Empty-scene measured robot specifications (MuJoCo 4.2.0, `cone="elliptic" impratio="10"`):
  - Arm reach: `0.85 m` (floor `z = 0.08 m` to elevated reach `z = 1.22 m` on `0.28 m` pedestal).
  - Hand aperture: `204 mm` open, `8.6 mm` closed pinch across `16` actuated revolute joints (`±1.1 Nm` torque cap per joint, `~22 N` normal force per finger across 3 fingers + opposing thumb).
  - Pure bilateral contact-friction payload: lifts `1.5–3.0 kg` cleanly from floor and carries at `1.1–1.3 m/s` with bilateral thumb + opposing finger contacts (`thumb_gids` AND `finger_gids` into `Held`) and zero welds, zero gluing, and zero teleportation.
- Used a single live renderer (**MuJoCo 4.2.0 EGL**) for all agent camera observations (`env/agent.py`), preview/wrist stills, and videos (`win_ur5e_allegro.mp4`).
- Verified all 38 unit tests across `tests/test_rules.py`, `tests/test_detect.py`, `tests/test_layout.py`, `tests/test_agent.py`, and `tests/test_reset.py`: `38/38` pass with MuJoCo 4.2.0 (0 skipped) and `29/29` pure-stdlib tests pass (`9` MuJoCo tests cleanly skipped) under `python3 -S`.
- Audited all 216 procedural layouts (`seeds 0-215`) in `results/layouts.csv` with **0 problems**.
- Executed all 80 official trials on clean commit `dc91f69`:
  - `win` (`100..115`): **16/16** (`60.16 s` mean, `6/6` source, `100/100` benchmark)
  - `lose` (`100..115`): **0/16** (`49.43 s` mean, `5/6` source, `55/100` benchmark, all `thermal_pulse_strike`)
  - `lose_rule_off` (`100..115`, `thermal_pulse_enforcement` OFF): **16/16** (`55.94 s` mean, faster than `win` by `4.22 s`, `6/6` source, `100/100` benchmark)
  - `shortcut` (`100..115`): **0/16** (`85.00 s` timeout, `0/6` source, `0/100` benchmark, all flagged `premature_lever_bypass_attempt` & `shutter_reach_through_attempt`; completes in `34.56 s` when `interlock_sequence_enforcement` is OFF)
  - `win` unseen held-out seeds (`200..215`): **16/16** (`60.27 s` mean, `6/6` source, `100/100` benchmark)
- Verified exact bit-for-bit replay (`--replay --only win --seeds 100` -> `All 1 trials came out the same.`, plus `12/12` on seeds `100..102`), idle `--try nothing` baseline (`0/6`, `supernova_expired` at `85.0 s`), and `check_task.py --strict` (`3/3 PASS`, `0` problems).

## Attempts that failed, and what fixed them

1. **Reflection matrix (`det = -1`) in `_hand_down_mat` & low `Q_HOME` sweeping stones:** Initial integration used `[[0, 0, 1], [0, -1, 0], [-1, 0, 0]]` (`det = -1`, an improper reflection rather than a proper `SO(3)` rotation), causing damped least-squares IK to stall at a 45° sideways tilt, while a low `Q_HOME` hung open fingers at `z = 0.25 m` and bumped `stone_a` on arrival. Corrected `_hand_down_mat(yaw)` to proper `SO(3)` `[[0, 0, 1], [0, 1, 0], [-1, 0, 0]]` (`det = +1`) and computed elbow-up high `Q_HOME` (`z = 0.68 m`) and upright `Q_CARRY` (`z = 0.56 m`), achieving `<= 2 mm` IK accuracy across all poses.
2. **Asymmetric finger engagement & carry slip during turn:** Default `Q_AL_CLOSE` engaged mainly `ff_tip + th_tip` while leaving `mf`/`rf` lightly loaded because `grip_site` is offset `+20.5 mm` in `palm +Y`. Adding `palm_y_off = 0.010 * R[:, 1]` centered the opposing thumb symmetrically between `ff_tip`, `mf_tip`, and `rf_tip`, and tuning `Q_AL_CLOSE` engaged all 4 digits simultaneously with zero slip on both `1.90 kg` Projection Stones and the `1.45 kg` Advanced Warp Core.
3. **Open thumb brushing Warp Core top cylinder & UR5e PD tracking lag:** `Q_AL_OPEN` (`thj0 = 1.25`) hung the distal thumb `24 mm` below `grip_site` while UR5e's PD actuator (`gainprm="2000"`, `biasprm="0 -2000 -400"`) had a `0.20 s` settling lag, causing fingers to close before reaching the handle. Widening `Q_AL_OPEN` (`thj0 = 0.45`), adding a two-stage close (`Q_AL_PRECLOSE -> Q_AL_CLOSE`), and adding `_settle_grip()` produced crisp 4-digit bilateral grasps (`ff_tip`, `mf_tip`, `rf_tip`, `th_distal` + `th_base`) on every seed.
4. **UR5e `wrist_1_link` catching South Containment Shutter leaf during `clear_chamber`:** Grasping the Warp Core with `jaw_yaw = +pi/2` placed UR5e's shoulder-offset `wrist_1_link` at `dy = -0.270 m` (catching the open South shutter leaf at `dy = -0.26 m`). Forcing the `jaw_yaw = -pi/2` branch placed `wrist_1_link` at `dy = +0.037 m` and `wrist_2_link` at `dy = +0.164 m` — centered in the `[-0.26, +0.26]` opening with `>= 9.6 cm` clearance on both sides, and matching `place_on_socket()`/`seat_warp_core()` jaw yaw to the current hand `+Z` orientation eliminated wrist flips during placement.
5. **Sideways `wrist_cam` caught during visual QA:** Inspecting the first rendered `results/wrist.png` revealed `ur5e_allegro.xml`'s stock `wrist_cam` pointed sideways toward the North wall instead of down onto the target handle. Repositioning `wrist_cam` to `pos="0.0400 0.0100 -0.1650" xyaxes="0.0000 -1.0000 0.0000 -0.8648 0.0000 0.5021" fovy="68"` produced a clip-free upright close-up framing all three Allegro fingertips, the opposing thumb, and the Warp Core collar cleanly, after which all 80 trials and media were cleanly re-run.

## Open / known limits

- Verification is simulation-only (MuJoCo 4.2.0); not tested inside Mobius Digital's original *Outer Wilds* game binary or on physical UR5e/Allegro hardware.
- Mobile rover base is a planar 3-DOF non-tipping platform (`base_x`, `base_y`, `base_yaw`); wheels are visual.
- Only scripted reference policies (`win`, `lose`, `shortcut`, `nothing`) are benchmarked so far; VLM / learned robot-use policies can connect directly via `env/agent.py`.
