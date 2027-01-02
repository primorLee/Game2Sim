# Work notes for `baba-is-you-rule-blocks-ur5e-allegro`

## Design Summary

- **Task:** *Baba Is You* — Physical Word-Block Rule Manipulation Chamber (`Understanding mechanisms`), Robot 2 sibling of [`tasks/baba-is-you-rule-blocks/`](../baba-is-you-rule-blocks/).
- **Robot 2:** Wheeled 6-DOF **Universal Robots UR5e** (`universal_robots_ur5e`, BSD-3-Clause) + 16-DOF **Wonik Allegro Right Hand** (`wonik_allegro`, BSD-3-Clause), pinned to Google DeepMind MuJoCo Menagerie `75baad4273c9baa79bbafd158a96098831a96b3a`, running pure MuJoCo `4.2.0` contact physics (`cone="elliptic" impratio="10"`, zero welds, zero gluing, zero teleporting).
- **Empty-Scene Measured Robot 2 Specs (MuJoCo 4.2.0):**
  - Arm reach: `0.85 m` (floor `z = 0.08 m` to elevated `z = 1.22 m` on `0.28 m` rover pedestal).
  - Dexterous hand aperture: `204 mm` open, `8.6 mm` closed pinch; `16` actuated revolute joints, `±1.1 Nm` torque cap per joint (`~22 N` normal force per finger across 3 opposing fingers + opposing thumb).
  - Measured payload: `1.5–3.0 kg` lifted cleanly from floor and carried at `1.1–1.2 m/s` with bilateral thumb + finger contacts (`thumb_con >= 1`, `finger_con >= 2`) and zero slip.
- **Chamber Parity with Robot 1:** `env/layout.py`, `env/rules.py`, `env/detect.py`, `env/trial.py`, and `policies/plans.py` are byte-identical to Robot 1 (`tasks/baba-is-you-rule-blocks/`). All three `2.00 kg` Word Blocks (`STOP`, `OPEN`, `WIN`), `1.20 kg` Baba Token, `780 N/m` rule-slot springs (`18 mm` threshold), sliding doors, patrolling `SKULL IS DEFEAT` cycle, `105.0 s` clock, seeds, and scores are 100% unchanged.

## Engineering Iterations & Fixes (UR5e + Wonik Allegro)

1. **SO(3) palm-down rotation matrix (`env/sim.py`):**
   - Initial top-down grasp orientation `[[0, 0, 1], [0, -1, 0], [-1, 0, 0]]` had `det = -1` (a reflection rather than a proper SO(3) rotation), preventing `solve_ik` orientation error from converging.
   - Fix: corrected to proper `det = +1` right-handed SO(3) rotation `_rot_z(yaw) @ [[0, 0, 1], [0, 1, 0], [-1, 0, 0]]` (palm `+X` straight down `-Z`, 3-finger row `+Y`, opposing finger extension `+Z` along `yaw`), achieving `< 1 mm` position error and `< 0.001 rad` orientation error.
2. **Tucked palm-down `Q_HOME` and carry orientation preservation (`env/sim.py`):**
   - Initial UR5e home pose hung low (`z = 0.279 m`, `wrist_3 = 0`), clipping `block_stop` on approach and rolling carried blocks 90° sideways.
   - Fix: solved symmetric tucked palm-down `Q_HOME = [2.3868, -2.0891, 2.3209, -0.2321, 0.8162, -1.5706]` (`grip z = 0.559 m`, clears all blocks and the patrolling Skull), added shortest-yaw branch selection (`yaw` vs `yaw + pi`) in `_choose_best_grasp_ik()`, and preserved palm-down grasp yaw during carry and placement with `xy_comp` centering so `2.00 kg` blocks land squarely on the `780 N/m` rule slots.
3. **4-finger pre-grasp thumb clearance & vertical descent settle (`env/sim.py`):**
   - With `thj0 = 1.25` during descent, `th_distal` hung `-20 mm` below `grip_site` and grazed the top of `block_open` (`z = 0.220 m`), deflecting the grasp. Furthermore, UR5e `size3` PD actuators (`kp = 2000, kv = 400`, time constant `0.20 s`) lagged behind short cubic ramps.
   - Fix: abducted the thumb up and clear in `Q_AL_OPEN` (`thj0 = 0.40`, raising `th_tip` `+34 mm` above `grip_site`), added brief convergence waits at `q_pre` and `q_grasp` so the hand descends straight vertically onto the `34 mm` lifting rail at `dz = -0.022 m`, then closed through `Q_AL_PRECLOSE -> Q_AL_CLOSE` for full bilateral thumb + 3-finger form-closure pinch.
4. **Snag-free 4-finger radial release & unhook (`env/sim.py`):**
   - Pulling straight upward after opening curled Allegro fingers snagged the underside of the handle bar, tilting released blocks off-slot.
   - Fix: released by extending all four fingers radially (`Q_AL_RELEASE`, keeping `thj0 = 1.25` so the thumb pulls straight out rather than sweeping the handle posts), then lifting the thumb (`Q_AL_OPEN`) while executing a `-0.085 * finger_dir + [0, 0, 0.030]` unhook slide. Blocks settle cleanly at `z = 0.000 m` / `~25.3 mm` slot depression with zero snag.

## Calibration & Verification Log

- **Unit tests:** `33/33` passing in MuJoCo `4.2.0` venv (0 skipped); `25/25` pure-stdlib passing (`8` MuJoCo tests cleanly skipped) under `python3 -S`.
- **Layout audit:** `scan_layouts.py --seeds 0-215` -> `216/216` layouts, `0` problems.
- **Dev seeds (`0..7`):**
  - `win`: `8/8` clean pass (`0` prohibited events), `69.24–73.81 s` (`>31 s` spare margin under the unchanged `105.0 s` clock).
  - `lose` (rules ON): `8/8` terminated on `skull_defeat_contact` (`31.52–35.90 s`, `0` prohibited events).
- **Full 80-trial verification (`results/trials.csv`, core commit `805195b`):**
  - `win` (`100..115`): `16/16` (`70.48 s` mean, `6/6` source, `100/100` benchmark, all `flag_victory_reached`).
  - `lose` (`100..115`): `0/16` (`33.45 s` mean, `4/6` source, `35/100` benchmark, all `skull_defeat_contact`).
  - `lose_rule_off` (`100..115`, `skull_defeat_enforcement` OFF): `16/16` (`67.92 s` mean, faster than `win`, `6/6` source, `100/100` benchmark).
  - `shortcut` (`100..115`): `0/16` (`105.0 s` timeout, `0/6` source, `0/100` benchmark, all 16 flagged `unpowered_flag_delivery_attempt`; completes in `13.13 s` when `rule_logic_enforcement` is OFF).
  - Unseen `win` (`200..215`): `16/16` (`70.31 s` mean, `6/6` source, `100/100` benchmark).
- **Exact replay & idle baseline:** `--replay --only win --seeds 100` -> `All 1 trials came out the same.`; `--try nothing --seeds 100` scored `0/6 (0/100)` with `chamber_time_expired` at `105.0 s`.
- **Checks & release:** `check_task.py --strict` reported `3/3 PASS` (`0` problems), and immutable GitHub Release `baba-is-you-rule-blocks-v2` hosts all stills, videos, and 20 Hz recordings for both robots.
