# Work notes for `baba-is-you-rule-blocks`

## Design Summary

- **Task:** *Baba Is You* — Physical Word-Block Rule Manipulation Chamber (`Understanding mechanisms`, non-catalog task).
- **Robot:** Wheeled 7-DOF Franka Emika Panda + 2-finger parallel gripper (MuJoCo Menagerie `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0) running pure MuJoCo `4.2.0` contact physics (no welds, no gluing, no teleporting).
- **Physical Mechanisms:**
  - Three `2.00 kg` physical Word Blocks (`STOP`, `OPEN`, `WIN`) and one `1.20 kg` Baba Token (`baba_token`), each with a centered `34 mm` rubberized top lifting rail for pure-friction grasping.
  - Three real spring-loaded Floor Rule-Slot Pedestals (`slot_wall`, `slot_door`, `slot_flag`; vertical slide joint `range="0 0.032"`, `stiffness="780"`, `damping="52"`, `springref="-0.0052"`):
    - Unloaded plate settles at `0.0 mm`.
    - `1.20 kg` Baba Token settles at `~14.9 mm < 18.0 mm` (cannot spoof a heavy Word Block).
    - `2.00 kg` Word Block settles at `~25.25 mm >= 18.0 mm` (`+7.25 mm` margin).
  - Real coupled architecture: lifting `STOP` off Slot 1 (`WALL IS [slot]`) releases the spring and physically slides open the split Brick Barrier Wall; seating `OPEN` into Slot 2 (`DOOR IS [slot]`) physically opens the Locked Vault Door (and lifting `OPEN` back off re-closes it); seating `WIN` into Slot 3 (`FLAG IS [slot]`) illuminates the Golden Flag Pad and physically raises the Golden Flag mast (`+0.42 m`).
  - Patrolling crimson `SKULL IS DEFEAT` hazard monolith sweeping across the middle archway (`period_s` in `[6.5, 7.2] s`, `init_block_s` in `[5.2, 6.2] s`, `open_s = 2.65 s`) with live green/red archway beacons.

## Engineering Iterations & Fixes

1. **Headless EGL OpenGL selection (`env/sim.py`):**
   - Initial headless render without `DISPLAY` raised `GLFWError: X11 DISPLAY missing`. Added automatic `os.environ.setdefault("MUJOCO_GL", "egl")` on Linux when `DISPLAY` is unset before importing `mujoco`.
2. **Skull aisle West staging clearance (`env/layout.py`):**
   - In v1 smoke tests on seed 100, `win` grazed the patrolling Skull monolith while staging at `x_skull - 0.90` because the Panda arm extends forward `~0.50 m` in `Q_HOME` and the Skull West face sits at `x_skull - 0.34`.
   - Fix: widened staging standoff to `x_skull - 1.15` (West) and `x_skull + 0.94` (East). Result: `win` cleared both Skull crossings cleanly on `8/8` dev seeds `0..7` and seed `100` with zero hazard contacts, while `lose` struck `skull_defeat_contact` on `8/8` dev seeds.
3. **Dynamic floor-object obstacle avoidance (`env/sim.py` & `env/layout.py`):**
   - In v1 smoke tests, carrying `OPEN` toward `slot_door` clipped `baba_token` en route (`block_shoved_on_floor` at `t=21.52 s`), delaying pickup by `~35 s`.
   - Fix: added dynamic avoidance of all loose unheld floor blocks (except `ignore_object`) to `drive_to()` A* planning and shifted `baba_token` spawn slightly to `(-2.12, -y_sign * 1.10)`. Result: zero prohibited events across all `win` and `lose_rule_off` trials, and `win` dropped from `92.98 s` to `64.19 s` on seed 100!
4. **Physical spring rebound latch on Slot 1 release (`env/detect.py`):**
   - In v1, `wall_stop_broken` fired the instant the fingers pinched `STOP` while the spring was still compressed at `33.57 mm`.
   - Fix: updated `RuleSlotSpringMonitor.step()` so an active slot stays latched until the spring physically rebounds below `18 mm` (verified `wall_stop_broken` now fires at `depression_mm = 1.22` after lift-off).
5. **Visual clarity & typography polish (`env/scene.py`):**
   - Replaced solid upper Brick/Vault partitions and Skull divider stubs with translucent observation glass and slimmed top cap mullions (`0.06 m × 0.045 m`), and raised `main_cam` to `(0.0, -6.70, 5.65)`, `fovy=47`, making `OPEN` (West Corridor) and `WIN` (East Vault) clearly visible at `t = 0`.
   - Moved Golden Flag mast to East edge (`pole_offset_x = +0.27, pole_offset_y = 0.0`) so it never overlaps the Baba Token on `flag_pad`.
   - Added dedicated unobstructed top-face textures (`tex_word_*_top.png`) with a recessed center grip-bar channel and bold twin word bands above/below the rail so both `main_cam` and `wrist_cam` read `STOP`, `OPEN`, and `WIN` crisply without bar overlap.

## Calibration & Verification Log

- **Dev calibration seeds (`0..7`):**
  - `win`: `8/8` clean pass (`0` prohibited events), `min = 62.66 s`, `max = 66.33 s`.
  - `chamber_time_limit_s = 105.0 s` (`1.58x` slowest dev win `66.33 s`).
  - `lose` (rules ON): `8/8` terminated on `skull_defeat_contact` (`27.70–31.93 s`).
  - `lose` (`skull_defeat_enforcement` OFF): `8/8` clean pass (`56.36–61.09 s`, faster than `win`).
- **Unit tests:** `33/33` passing in MuJoCo `4.2.0` venv; `25/25` pure-stdlib passing (`8` MuJoCo tests cleanly skipped) under `python3 -S`.
- **Layout audit:** `scan_layouts.py --seeds 0-215` -> `216/216` layouts, `0` problems.
- **Full 80-trial verification (`results/trials.csv`, core commit `4c1d4bb`, code hash `3ece6aa1a6`):**
  - `win` (`100..115`): `16/16` (`63.10 s` mean, `6/6` source, `100/100` benchmark, all `flag_victory_reached`).
  - `lose` (`100..115`): `0/16` (`29.28 s` mean, `4/6` source, `35/100` benchmark, all `skull_defeat_contact`).
  - `lose_rule_off` (`100..115`, `skull_defeat_enforcement` OFF): `16/16` (`58.89 s` mean, faster than `win`, `6/6` source, `100/100` benchmark).
  - `shortcut` (`100..115`): `0/16` (`105.0 s` timeout, `0/6` source, `0/100` benchmark, all 16 flagged `unpowered_flag_delivery_attempt`; completes in `10.94 s` when `rule_logic_enforcement` is OFF).
  - Unseen `win` (`200..215`): `16/16` (`63.05 s` mean, `6/6` source, `100/100` benchmark).
- **Exact replay & idle baseline:** `12/12` bit-for-bit identical on seeds `100..102`; `--try nothing --seeds 100` scored `0/6 (0/100)` with `chamber_time_expired` at `105.0 s`.
- **Checks & submission:** `check_task.py --strict` reported `3/3 PASS` ("The folder is ready for a review."), Proposal Issue `#199` opened, sibling Robot 2 folder [`../baba-is-you-rule-blocks-ur5e-allegro/`](../baba-is-you-rule-blocks-ur5e-allegro/) (wheeled UR5e + Wonik Allegro 16-DOF 4-finger dexterous hand) added and verified (`80/80` trials, `3/3 PASS`), and immutable GitHub Release `baba-is-you-rule-blocks-v2` published (`whole_scene.png`, `closeup_object.png`, `robot_at_work.png`, `model_camera_view.png`, `ur5e_allegro_at_work.png`, `win.mp4`, `lose.mp4`, `win_ur5e_allegro.mp4`, `recordings.zip`, `recordings_ur5e_allegro.zip`).
