# Work record — Outer Wilds: Ash Twin Project Warp Core Extraction (Stanford TidyBot)

## Done

- Built the third distinct robot model (`outer-wilds-ash-twin-warp-core-tidybot`, `{"base": "wheeled", "hand": "gripper", "robots": 1}`) for the exact same Ash Twin Project & Vessel Bridge scene, rules (`env/rules.py`), detectors (`env/detect.py`), layouts (`env/layout.py`), seeds, policies (`policies/plans.py`), and scoring as Robot 1 (`outer-wilds-ash-twin-warp-core`, wheeled Franka Emika Panda + 2-finger gripper) and Robot 2 (`outer-wilds-ash-twin-warp-core-ur5e-allegro`, wheeled UR5e + Wonik Allegro 16-DOF 4-finger dexterous hand).
- Integrated the real **Stanford TidyBot** (`stanford_tidybot`, MIT License, Google DeepMind MuJoCo Menagerie commit `75baad4273c9baa79bbafd158a96098831a96b3a`): native holonomic mobile base + **Kinova Gen3 7-DOF** arm + **Robotiq 2F-85** 2-finger parallel gripper, mounted inside the planar 3-DOF `robot_base` (`base_x`, `base_y`, `base_yaw`, velocity actuators `kv=320, forcerange=±600 N` linear and `kv=140, forcerange=±240 Nm` yaw).
- Empty-scene & model measured specifications (MuJoCo 4.2.0, `cone="elliptic" impratio="10"`):
  - Total robot mass: `71.09 kg` (`60.0 kg` base body + `2.0 kg` chassis mount + `8.19 kg` Kinova Gen3 arm + `0.90 kg` Robotiq 2F-85 gripper); `0.481 m × 0.481 m` bumper footprint with `26.6 mm` ground clearance above `z = 0`.
  - Kinova Gen3 7-DOF reach: `0.90 m` arm reach (`0.01–0.08 mm` IK accuracy across all stone, lever, chamber, and Vessel socket poses; `zmax <= 1.04 m` in `Q_HOME` and `Q_CARRY`, well clear of the `1.14 m` chamber crown).
  - Robotiq 2F-85 aperture: `83.9 mm` open (`ctrl = 0`), `0.1 mm` closed empty (`ctrl = 255`), `34.8 mm` gripping the `34 mm` Nomai grip crown; bilateral pad contacts (`tb_left_pad` AND `tb_right_pad`) into `Held` with zero welds, zero gluing, and zero teleportation.
- Used a single live renderer (**MuJoCo 4.2.0 EGL**) for all agent camera observations (`env/agent.py`), preview/wrist stills, and videos (`win_tidybot.mp4`).
- Verified all 38 unit tests across `tests/test_rules.py`, `tests/test_detect.py`, `tests/test_layout.py`, `tests/test_agent.py`, and `tests/test_reset.py`: `38/38` pass with MuJoCo 4.2.0 (`0` skipped) and `29/29` pure-stdlib tests pass (`9` MuJoCo tests cleanly skipped) under `python3 -S`.
- Audited all 216 procedural layouts (`seeds 0-215`) in `results/layouts.csv` with **0 problems**.
- Executed all 80 official trials on clean commit `a5fb23c` (`code = dae9280da4`):
  - `win` (`100..115`): **16/16** (`53.06 s` mean, `6/6` source, `100/100` benchmark)
  - `lose` (`100..115`): **0/16** (`43.23 s` mean, `5/6` source, `55/100` benchmark, all `thermal_pulse_strike`)
  - `lose_rule_off` (`100..115`, `thermal_pulse_enforcement` OFF): **16/16** (`49.39 s` mean, faster than `win` by `3.67 s`, `6/6` source, `100/100` benchmark)
  - `shortcut` (`100..115`): **0/16** (`85.00 s` timeout, `0/6` source, `0/100` benchmark, all flagged `premature_lever_bypass_attempt` & `shutter_reach_through_attempt`; completes in `31.62 s` when `interlock_sequence_enforcement` is OFF)
  - `win` unseen held-out seeds (`200..215`): **16/16** (`53.20 s` mean, `6/6` source, `100/100` benchmark)
- Verified exact bit-for-bit replay (`--replay --only win --seeds 100` -> `All 1 trials came out the same.`, plus `12/12` on seeds `100..102`), idle `--try nothing` baseline (`0/6`, `supernova_expired` at `85.0 s`), and `check_task.py --strict` (`3/3 PASS`, `0` problems).

## Attempts that failed, and what fixed them

1. **Continuous unlimited Kinova Gen3 joints (`tb_joint_1/3/5/7`) have `[0, 0]` in `m.jnt_range`:** Probing `tidybot.xml` before writing `env/sim.py` showed `m.jnt_limited[j] == 0` on joints 1, 3, 5, and 7, so naive `m.jnt_range` clipping would lock 4 of 7 joints to zero. Assigning `[-3*pi, 3*pi]` bounds whenever `not m.jnt_limited[j]` and using `mujoco.mj_fwdPosition(m, dtmp)` inside `solve_ik()` delivered `<= 0.08 mm` IK accuracy across the full workspace.
2. **Robotiq 2F-85 pad-opening axis differs by 90° from Franka Panda:** Kinematic probing showed `tb_right_pad - tb_left_pad` lies along `grip_site ±X` (not Panda's `±Y`). Removing the `+pi/2` offset in `_gripper_down_mat(yaw)` kept the exact jaw-orientation contract identical across all grasp, lever, and placement skills so all 80/80 trials passed on the first sweep.
3. **Internal base-to-shoulder mesh overlap & visual still occlusion polish:** Probing contacts at `z = 0` caught an internal overlap between `tb_gen3_base_link` and `tb_shoulder_link`, resolved cleanly via explicit `<contact><exclude>` pairs in `env/scene.py`. Visual inspection of the first rendered `tidybot_at_work.png` and `results/preview.png` showed the amethyst shutter glass and overhead archway beam partially crossing the robot silhouette; shifting capture timing slightly (`drive:stage_east` at `az = -42 deg` for `tidybot_at_work.png`, and `rx >= px + 0.42` for `results/preview.png`) yielded completely unobstructed hero and preview frames.

## Open / known limits

- Verification is simulation-only (MuJoCo 4.2.0); not tested inside Mobius Digital's original *Outer Wilds* game binary or on physical Stanford TidyBot hardware.
- Mobile base uses planar 3-DOF non-tipping joints (`base_x`, `base_y`, `base_yaw`).
- Only scripted reference policies (`win`, `lose`, `shortcut`, `nothing`) are benchmarked so far; VLM / learned robot-use policies can connect directly via `env/agent.py`.
