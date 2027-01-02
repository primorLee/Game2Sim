# Work record — Half-Life 2: Route Kanal Counterweight Seesaw, Combine Battery Forcefield & Sluice Gate (UR5e + Allegro)

## Done

- Added Robot 2 (`half-life-2-route-kanal-battery-gate-ur5e-allegro`, `{"base": "wheeled", "hand": "dexterous", "robots": 1}`) in the same PR as Robot 1 (`half-life-2-route-kanal-battery-gate`, `{"base": "wheeled", "hand": "gripper", "robots": 1}`), keeping the entire Route Kanal industrial storm-drain scene, mechanisms, object masses, procedural textures, lighting, layout generator, rules, seeds (`100..115` declared, `200..215` unseen), scoring, and decisions **100% identical**.
- Integrated real **Universal Robots UR5e** (6-DOF arm, `universal_robots_ur5e`, BSD-3-Clause) + **Wonik Allegro Right Hand** (16-DOF 4-finger dexterous hand, `wonik_allegro`, BSD-3-Clause), pinned to Google DeepMind MuJoCo Menagerie commit `75baad4273c9baa79bbafd158a96098831a96b3a`, mounted on the identical 3-DOF wheeled canal rover base.
- Configured MuJoCo 4.2.0 `<option cone="elliptic" impratio="10"/>` (matching Menagerie Allegro) and real **bilateral multi-finger contact detection** (`thumb_gids` vs `ff/mf/rf` `finger_gids` feeding `Held`) with **zero welds, zero gluing, and zero teleportation**.
  - Empty-scene measured specs: UR5e reach `0.85 m` on `0.28 m` rover pedestal; Allegro aperture `204 mm` open to `8.6 mm` closed pinch across 16 actuated revolute joints (`±1.1 N*m` per joint, `~22 N` normal force per finger); lifts `1.5–3.0 kg` loads cleanly with bilateral thumb+finger contacts at `1.1 m/s` drive speed.
- Verified single live renderer (**MuJoCo 4.2.0** EGL) for both `env/agent.py` model camera observations (`main_cam` + `wrist_cam`, exposing 6-DOF `arm_q`, 16-DOF `hand_q`, and real `finger_gap_m`) and all preview renders/videos.
- Calibrated UR5e + Allegro manipulation skills strictly on dev seeds `0..15` (`16/16` dev wins, `114.7–125.3 s`, `6/6`, `100/100`, `0` prohibited events) — the existing `150.0 s` Combine Lockdown clock works natively with `~25–35 s` headroom and zero rule changes.
- Verified all 38 unit tests (`tests/test_rules.py`, `tests/test_detect.py`, `tests/test_layout.py`, `tests/test_agent.py`, `tests/test_reset.py`): `38/38` pass with MuJoCo 4.2.0 (`0` skipped) and `31/31` pure-stdlib tests pass (`7` MuJoCo tests cleanly skipped) under `python3 -S`.
- Audited 216 procedural layouts (`seeds 0-215`): **0 problems** (`results/layouts.csv`).
- Verified all **80 benchmark trials** in `results/trials.csv` against clean core commit `2358872` (code hash `8ba29cc059`):
  - `win` (`100..115`): **16/16** (`114.67–125.69 s`, mean `121.16 s`, seed 100 `124.8 s`, `6/6` source, `100/100` benchmark).
  - `lose` (`100..115`): **0/16** (`79.00–95.75 s`, mean `84.53 s`, `4.25/6` source, `43.75/100` benchmark, all `16/16` ended by `manhack_blade_strike` — on seeds where the blind Eastbound crossing happened to catch a brief green window, `lose` pulled the sluice lever and was struck on the blind Westbound return crossing).
  - `lose_rule_off` (`100..115`, `manhack_hazard_enforcement` OFF): **16/16** (`111.46–117.09 s`, mean `113.94 s`, faster than `win`, `6/6` source, `100/100` benchmark).
  - `shortcut` (`100..115`): **0/16** (`150.0 s` timeout, `0/6` source, `0/100` benchmark, `16/16` flagged `forcefield_bypass_attempt`; completes in `26.4 s`, `>4.5x` faster than `win`, when `combine_interlock_enforcement` is OFF).
  - `win` unseen held-out (`200..215`): **16/16** (`114.91–124.33 s`, mean `121.17 s`, `6/6` source, `100/100` benchmark).
  - Idle baseline (`--try nothing --seeds 100`): `0/6 (0/100)`, `lockdown_time_expired` at `150.0 s`.
  - Exact replay (`--replay --only win --seeds 100`): **All 1 trials came out the same.**
  - Strict verification (`check_task.py --strict`): **3/3 PASS ("The folder is ready for a review.")**.

## Attempts that failed, and what fixed them

1. **`Q_CARRY_HIGH` clipping seesaw cradle rims:** Initial high-carry joint preset (`z = 0.758 m`) clipped `cradle_s_c` (`z = 0.65 m`) while clearing the elevated seesaw cradle. Raising `Q_CARRY_HIGH` (`gp_z = 1.02 m`) cleared both the seesaw rims (`12 cm` margin) and rover pedestal (`13 cm` margin).
2. **Combine Energy Plug 1-fingertip snag vs 4-finger upper-housing power wrap:** Grasping the narrow `34 mm` battery lug at `jaw_yaw = ±pi/2` caused UR5e `wrist_1_link` to clip the adjacent battery and only engaged a single fingertip. Switching batteries to `jaw_yaw = robot_yaw` (`wrist_2 = -1.57`, wrist East in open air) and lowering `48 mm` onto the `88×88 mm` upper battery housing engaged all three fingers (`ff/mf/rf`) + opposing thumb cleanly well above tray cups and socket rims.
3. **Open-hand bump on `block_3` lifting lug:** Closing while still descending slightly bumped the top corner of `block_3`'s lug. Lowering the open Allegro hand cleanly around lug mid-height (`DELTA_OPEN = 0.068 m`), pausing `0.10 s` to settle, and closing in-place eliminated grasp bumps.
4. **Pendulum tilt & double-tilt feedback on `1.85 kg` cinderblocks:** Multi-finger compliant suspension allows `1.85 kg` cinderblocks to hang slightly off-center when lifted; naively re-estimating rotation during `q_set` created a double-tilt feedback loop. Using a gentle `0.65 * beam_pitch` placement orientation, updating only the translation offset `p_rel` at `q_set`, and aligning `battery` attitude once at `q_pre` with a straight-up `ret_pos = set_pos + [0, 0, 0.16..0.18]` retract after release seated every cinderblock and battery cleanly.
5. **Folded `Q_HOME` clipping Manhack blade & causing IK local minima:** The first `Q_HOME` (`gp_x = 0.513 m`) poked `rf_tip` into the patrolling Manhack blade at `west_stage`, while using a tightly tucked `Q_HOME` (`max_x = 0.353 m`) directly as `solve_ik` initial seed occasionally hit a folded-elbow local minimum on `block_1`. Keeping `Q_HOME` tightly tucked (`max_x = 0.353 m`) plus a `0.10 m` loaded stage setback cleared the Manhack blade, while adding a neutral mid-workspace `Q_IK_SEED` with automatic fallback retry inside `solve_ik()` eliminated every IK local minimum.
6. **`y=-1` South-facing bay approach clipping `ss_shroud_top_c`:** Because UR5e has a `+0.145 m` lateral shoulder offset, facing South (`stand_yaw = -pi/2`) shifted the elbow East toward the battery lockout shroud when loading `bay_1`. Adding `sx_off = -0.14 if bay_stand_yaw < 0.0 else 0.0` in `load_cinderblock_bay` gave `25 cm` clean shroud clearance across all `y=-1` dev seeds (`2, 8, 12, 13, 14, 15`).
7. **Allegro `wrist_cam` orientation looking backward into `wrist_3_link`:** Visual QA of Robot 2's rendered `results/wrist.png` caught that the initial `wrist_cam` `xyaxes` pointed `-Z` (backward into the UR5e wrist flange). Repositioning `wrist_cam` to `pos="0.072 -0.015 -0.168" xyaxes="0 -1 0 -0.925 0 0.38" fovy="65"` in `palm` frame gave a clean, unclipped view of the opposing thumb, articulated Allegro fingers, and target Combine Energy Plug both pre-grasp and during grasp.

## Open / known limits

- Not played in the original Valve *Half-Life 2* game; mechanism fidelity is verified in MuJoCo 4.2.0 simulation only.
- Mobile rover uses a planar 3-DOF base (`base_x`, `base_y`, `base_yaw`) that cannot tip over; wheels are visual.
- Only scripted reference policies (`win`, `lose`, `shortcut`, `nothing`) were benchmarked; learned/VLM policy scores through `env/agent.py` have not yet been evaluated.
