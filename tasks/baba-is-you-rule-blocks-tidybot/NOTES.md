# Work notes for `baba-is-you-rule-blocks-tidybot`

## Design Summary

- **Task:** *Baba Is You* — Physical Word-Block Rule Manipulation Chamber (`Understanding mechanisms`), Robot 3 sibling of [`tasks/baba-is-you-rule-blocks/`](../baba-is-you-rule-blocks/) (Franka Emika Panda) and [`tasks/baba-is-you-rule-blocks-ur5e-allegro/`](../baba-is-you-rule-blocks-ur5e-allegro/) (UR5e + Wonik Allegro).
- **Robot 3:** **Stanford TidyBot** (`stanford_tidybot`, MIT License, Google DeepMind MuJoCo Menagerie `75baad4273c9baa79bbafd158a96098831a96b3a` — native Stanford holonomic mobile base + **Kinova Gen3** 7-DOF arm + **Robotiq 2F-85** 2-finger parallel gripper), running pure MuJoCo `4.2.0` contact physics (`cone="elliptic" impratio="10"`, zero welds, zero gluing, zero teleporting).
- **Empty-Scene Measured Robot 3 Specs (MuJoCo 4.2.0):**
  - Footprint: `0.568 m × 0.568 m` (`60 kg` native base); arm reach `0.90 m` (floor `z = 0.045 m` IK error `0.28 mm` to high shelf `z = 1.25 m` IK error `0.48 mm`).
  - Gripper aperture: `83.8 mm` open (`GRIP_OPEN = 0.0`), `6.3 mm` closed (`GRIP_CLOSE = 255.0`); actuator scaled within official Robotiq 2F-85 datasheet spec (`20–235 N`, ~`80–110 N` real grip force), silicone pad friction `1.1–1.2`, `condim="4"`.
  - Measured payload: `1.5–2.0 kg` floor objects picked cleanly with bilateral silicone pad contacts (`tb_left_pad` + `tb_right_pad`), carried at `1.1–1.35 m/s` with zero slip and zero welds; simulation speed `~9.3 ms / 1,000 steps` on 1 CPU core.
- **Chamber Parity with Robots 1 & 2:** `env/layout.py`, `env/rules.py`, `env/detect.py`, `env/trial.py`, and `policies/plans.py` are byte-identical to Robots 1 & 2. All three `2.00 kg` Word Blocks (`STOP`, `OPEN`, `WIN`), `1.20 kg` Baba Token, `780 N/m` rule-slot springs (`18 mm` threshold), sliding doors, patrolling `SKULL IS DEFEAT` cycle, `105.0 s` clock, seeds, and scores are 100% unchanged.

## Engineering Iterations & Fixes (Stanford TidyBot)

1. **Continuous unlimited joints in Kinova Gen3 IK (`env/sim.py`):**
   - `tb_joint_1`, `tb_joint_3`, `tb_joint_5`, and `tb_joint_7` are unlimited continuous revolute joints (`m.jnt_limited[j] == 0`, `m.jnt_range[j] == [0, 0]`).
   - Fix: clipped only limited joints (`tb_joint_{2,4,6}`) to `m.jnt_range`, wrapped continuous joint nullspace residuals via `_wrap_angle()`, and used `mujoco.mj_fwdPosition(m, dtmp)` inside damped-least-squares IK so `mj_jacSite` uses up-to-date `subtree_com`.
2. **Sagittal-plane top-down `Q_HOME` and `Q_CARRY` poses (`env/sim.py`):**
   - The default horizontal Kinova Gen3 home pose (`[0, 0.26, pi, -2.27, 0, 0.96, pi/2]`) aimed the gripper horizontally forward, forcing a `2.13 rad` `tb_joint_5` swing on every pick/carry transition that lagged behind `0.30 s` ramps (`140 mm` tracking error) and tilted carried blocks sideways.
   - Fix: solved clean sagittal-plane top-down poses `Q_HOME = [0.0, 0.3652, pi, -1.6030, 0.0, -1.1745, 0.0]` (`grip_site = [0.44, 0.0, 0.58] m`) and `Q_CARRY = [0.0, 0.3699, pi, -1.5287, 0.0, -1.2429, 0.0]` (`grip_site = [0.45, 0.0, 0.60] m`, `5+ cm` clear of the front bumper and above the `0.335 m` top deck), and preserved `q_lift[6]` wrist yaw into carry (`0.40–0.83 mm` IK accuracy, vertical orientation held throughout lift & transit).
3. **Robotiq 2F-85 jaw axis and silicone pad vertical alignment (`env/sim.py`):**
   - Because `tb_base` is mounted at `quat="0 -1 1 0"` inside `tb_bracelet_link` and `grip_site` at `quat="0 1 0 0"`, the Robotiq 2F-85 pads open along `±X_grip_site` (measured `[-0.0969, 0, 0]` in `grip_site` frame), so `_gripper_down_mat(yaw) = _rot_z(yaw) @ diag(1, -1, -1)` straddles the `34 mm` narrow thickness of each block's lifting rail cleanly (`|dot(pad_vec, block_Y)| = 1.0`).
   - Descending `-8 mm` below `handle_p` caused the 4-bar linkage's slight upward closing arc to wedge `baba_token_handle_c` against the rigid `tb_base` palm (`dist = -0.79 mm`), popping it out during high-yaw `shortcut` turns. Raising `tgt_grasp` directly to `handle_p` (`dz = 0.0`) with a smooth `0.48 s` carry ramp eliminated all `tb_base` palm contact and produced 12 pure bilateral silicone pad contacts (`tb_left_pad` + `tb_right_pad`) across every object and seed.

## Calibration & Verification Log

- **Unit tests:** `33/33` passing in MuJoCo `4.2.0` venv (`0` skipped); `25/25` pure-stdlib passing (`8` MuJoCo tests cleanly skipped) under `python3 -S`.
- **Layout audit:** `scan_layouts.py --seeds 0-215` -> `216/216` layouts, `0` problems.
- **Dev seeds (`0..7`):**
  - `win`: `8/8` clean pass (`0` prohibited events), `66.5–69.6 s` (`>35 s` spare margin under the unchanged `105.0 s` clock).
  - `lose` (rules ON): `8/8` terminated on `skull_defeat_contact` (`0` prohibited events); `lose` (`skull_defeat_enforcement` OFF): `8/8` completed faster than `win` (`61.5–65.4 s`).
  - `shortcut`: `8/8` blocked (`0/6`, `unpowered_flag_delivery_attempt`).
- **Full 80-trial verification (`results/trials.csv`, core commit `3bfeea8`, code hash `69034336f3`):**
  - `win` (`100..115`): `16/16` (`66.40 s` mean, `6/6` source, `100/100` benchmark, all `flag_victory_reached`).
  - `lose` (`100..115`): `0/16` (`31.30 s` mean, `4/6` source, `35/100` benchmark, all `skull_defeat_contact`).
  - `lose_rule_off` (`100..115`, `skull_defeat_enforcement` OFF): `16/16` (`62.80 s` mean, faster than `win`, `6/6` source, `100/100` benchmark).
  - `shortcut` (`100..115`): `0/16` (`105.0 s` timeout, `0/6` source, `0/100` benchmark, all 16 flagged `unpowered_flag_delivery_attempt`; completes in `11.93 s` when `rule_logic_enforcement` is OFF).
  - Unseen `win` (`200..215`): `16/16` (`66.65 s` mean, `6/6` source, `100/100` benchmark).
- **Exact replay & idle baseline:** `--replay --only win --seeds 100` -> `All 1 trials came out the same.`; `--try nothing --seeds 100` scored `0/6 (0/100)` with `chamber_time_expired` at `105.0 s`.
- **Checks & release:** `check_task.py --strict` reported `3/3 PASS` (`0` problems), and immutable GitHub Release `baba-is-you-rule-blocks-v3` hosts `tidybot_at_work.png`, `win_tidybot.mp4`, and `recordings_tidybot.zip`.
