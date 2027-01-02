# Notes

Work log for `deep-rock-galactic-aquarq-extraction` (*Deep Rock Galactic* — Point Extraction).

## Current state

- **Status**: Complete and verified locally (all 29 unit tests pass with 0 skipped in simulator venv; 27/27 pure-Python `-S` tests pass; 216/216 layout scan seeds pass with 0 problems; 80 full physics trials across seeds `100..115` and held-out unseen seeds `200..215`; deterministic replay and `check_task.py --strict` pass with 0 problems).
- **Scale**: 5 glowing cyan Aquarq crystals (`aquarq_0`..`aquarq_4`, scaled from Length-2 Point Extraction quota of 7) + physical red Minehead Launch Button (`6` scored completion sub-goals: `5` `aquarq_deposited` + `1` `minehead_launched`, `11` total milestone events including `5` `aquarq_extracted`).
- **Distinct physical actions (5)**: `driving` (wheeled rover navigation & pillar-cover timing), `grasping` (parallel-jaw Franka friction grip on 36 mm crystal neck), `pulling/extracting` (vertical pull clearing basalt mineral socket), `placing/depositing` (lifting over raised 0.36 m steel hopper collar, lowering, and releasing inside slot), and `pressing` (physically depressing the spring-loaded red Minehead Launch Button past 22 mm).

## Decisions & dev-seed calibration (`seeds 0..7`)

- **Robot & carry penalty**: Official Apache-2.0 Franka Emika Panda (`google-deepmind/mujoco_menagerie`, `±87/±12 Nm` joint torques, `±100 N` gripper tendon) mounted on a `0.50 × 0.50 m` planar Clearpath Ridgeback-class wheeled base. Exact *Deep Rock Galactic* `25%` heavy-object carry penalty (`0.80 m/s` unloaded -> `0.60 m/s` carrying an Aquarq).
- **Glyphid Praetorian patrol**: `0.70 m/s` elliptical patrol around the central Minehead (`lap = 11.95–12.53 m`, period `17.07–17.90 s`, randomized CW/CCW per seed), `2.25 m / ±45 deg` forward perception cone + `1.15 m` 360-degree proximity radius, occluded by solid basalt cover pillars and Minehead chassis. Spawns on the North arc (`theta in [68 deg, 112 deg]`) so `start` state digests are identical whether `glyphid_patrol` is ON or OFF; when OFF, the Praetorian remains dormant at spawn with its threat cone hidden and never obstructs direct haul lanes.
- **Dev-seed calibration (`0..7`, excluded from `task.json`)**:
  - `win` (`patrol_aware_extract`): `8/8` completed (`125.0 XP`, `100.0` benchmark, `242.2–262.1 s` sim time, `~6.8 s` CPU wall time).
  - `lose` (`direct_extract`): `0/8` completed (`25.0 XP`, `18.0` benchmark, `22.3–41.5 s`, `8/8` `glyphid_spotted`).
  - `lose_rule_off` (`direct_extract`, `--off glyphid_patrol`): `8/8` completed (`125.0 XP`, `100.0` benchmark, `124.9–130.1 s`).
  - `shortcut` (`hurl_aquarq_from_afar`): `0/8` completed (`0.0 XP`, `5/5` `aquarq_thrown` per seed).
  - `shortcut_off` (`hurl_aquarq_from_afar`, `--off aquarq_thrown`): `7/8` completed (`125.0 XP`, `100.0` benchmark; `39/40` ballistic throws landed cleanly inside the raised hopper basin!).
  - Calibrated `mission_timeout_s = 300.0 s` cleanly above slowest `win` (`262.1 s`) so `nothing` terminates cleanly with `timed_out = True, source_score = 0.0`.

## Failed and why

1. **Initial layout scan (`scan_layouts.py --seeds 0-215`) had chute clearance, cone overlap, and outer alcove graze errors**:
   - *Cause*: Initial cavern (`4.8 × 4.2 m`) placed `chute_*_stand` on the exact Minehead AABB edge (`ymin - 0.46`), initial cone (`2.05 m / 38 deg`) only swept chutes for `10–11%` of each lap, and `aquarq_4` / `pre_south_cover` grazed the outer cone tangent on `1–4%` of laps.
   - *Fix*: Widened cavern to `ARENA_HALF_X = 5.45, ARENA_HALF_Y = 4.85`; moved `aquarq_4` to alternating West/East outer alcoves (`x = ±4.84`); tuned Praetorian cone to `2.25 m / ±45 deg` + `1.15 m` proximity; set `CHUTE_STAND_OFFSET_Y = -0.66` with `aabb.ymin = my - 0.74`; shifted `pre_south_cover` to `my - 4.02` and `robot_start` to `y ~ -4.18`. Re-scan passed **216/216 seeds (`0 problems`)**.
2. **Launch Button false-triggered `launch_button_locked` at `t = 0.20 s` during `nothing` smoke test**:
   - *Cause*: `0.18 kg` button cap sagged `0.0284 m` under gravity on initial `stiffness = 42`, exceeding the `0.022 m` press threshold.
   - *Fix*: Increased spring stiffness to `260` (`damping = 12.0`, cap mass `0.12 kg`), reducing resting sag to `0.0045 m` while still depressing cleanly past `0.030 m` under Panda arm push. Verified zero spurious events across 60 s idle test and 300 s `nothing` trial.
3. **`lose_rule_off` clipped the Minehead hopper front lip on `aquarq_4` (seed 0)**:
   - *Cause*: Diagonal arrival to `chute_4` combined with `0.74 m` hover clearance left only `5.4 cm` margin over the initial `0.41 m` front collar.
   - *Fix*: Set front hopper collar height to `0.36 m` (still blocking floor-shoving and low tosses), raised deposit hover to `z = 0.79 m`, and added straight-South `pre_xy` alignment before entering the chute stand. All 5/5 Aquarqs now seat cleanly (`8/8` dev seeds).
4. **Static all-lane wait window stalled `win` at `south_cover` on dev seed 0**:
   - *Cause*: Checking all 4 lane points simultaneously clear for `11.4 s` exceeded the ~`10.5 s` simultaneous gap in a `17.5 s` patrol lap.
   - *Fix*: Replaced static wait with time-indexed trajectory prediction `_predict_trajectory_safe(schedule, time_slack_s=1.05)` computed strictly from the Glyphid's visible pose and heading.
5. **Outer corridor waypoint `(-4.18, -0.35)` hit `aquarq_4` pocket inflation (45 s stall) and `(-3.55, -0.35)` grazed the `2.25 m` cone tip**:
   - *Cause*: Sweeping all 216 seeds revealed `x = ±3.55..3.80` lies inside the Glyphid's diagonal corner-rounding sweep, while `x = ±4.55` (on the free side) and `x = ±4.08` (on the `aquarq_4` side with pillar-cover timing) have `0/216` collisions.
   - *Fix*: Updated `_outer_waypoints_for_alcove` to `(±3.10, -3.95) -> (±4.08, -2.05) -> (±4.55 or ±4.08, 0.00) -> (±4.08, +2.05)` with `_drive_outer_waypoints` timing check.
6. **Post-extract `0.10–0.26 m` inward backup at `aquarq_4` stepped into the `2.25 m` cone tip on dev seeds 1, 2, 6, 7**:
   - *Cause*: `aquarq_4` faces outward (`±X`), so backing up `-0.10 * cos(yaw)` moved the rover inward to `x ≈ ±4.05` where waiting exposed it at `2.205–2.224 m`.
   - *Fix*: Removed the unnecessary inward backup in `extract_aquarq` (the `0.62 m` stand already has `19.5 cm` turning clearance from the pocket collar and is verified `0%` danger across all 216 seeds). Immediately jumped `win` to **8/8 (100%)** on dev seeds `0..7`.
7. **Early ballistic throw (`hurl_aquarq`) landed short at `y = -1.00 m` and first visual renders washed out green/amber colors to white**:
   - *Cause*: Initial throw standoff (`hcy - 1.38`) fell `0.35 m` short of `hopper_aabb`, and combined diffuse light sum (`> 2.0`) clipped MuJoCo OpenGL fixed-function lighting to white.
   - *Fix*: Calibrated throw line to `hcy - 0.90` with `20`-step Panda arm whip releasing at step `14` (`~1.44 m/s`, cleanly triggering `aquarq_thrown` ON and landing `39/40` throws inside the hopper when OFF). Cut cavern lighting to moody Hoxxes IV exposure, replaced overlapping cone rays with seamless non-overlapping concentric arc bands, and moved the Praetorian glow light aft of its dark chitin carapace.
8. **`lose_rule_off` snagged its carried Aquarq crystal on `pillar_nw`/`pillar_ne` on 4/16 declared seeds (`102, 106, 108, 111`), and naive unconditional pillar padding pinched alcove doorways on 5/32 `win` seeds**:
   - *Cause*: In `Q_CARRY`, the held Aquarq rides at `z ~ 0.40 m` and extends `~0.53 m` ahead of the rover base center (`0.47 m` arm reach + `0.06 m` crystal half-width), exceeding `0.46 m` base-only A* clearance around tall basalt pillars. Conversely, unconditionally adding `+0.24 m` pillar padding pinched tight outer alcove gaps into long cross-cavern detours on 5 seeds (`104, 105, 115, 206, 214`).
   - *Fix*: Added detour-guarded loaded pillar padding (`+0.24 / +0.14 / +0.08 m` accepted only when within `+1.8 m` of the base collision-free path, always preserving `extra_obstacles`) plus dormant Glyphid hull avoidance when `glyphid_patrol` is off. Both `lose_rule_off` (`16/16`) and `win` (`32/32` across declared `100..115` and unseen `200..215`) now complete at **100%**.

## Shortcut rule-off verification (`--off aquarq_thrown`)

Verified explicitly with `run_trials.py` on commit `eb0a33d`:
- Command: `python skills/game2sim/scripts/run_trials.py tasks/deep-rock-galactic-aquarq-extraction --try hurl_aquarq_from_afar --off aquarq_thrown --seeds 100`
- Result: `completed = True`, `source_score = 125.0 XP`, `benchmark_score = 100.0`, `247.8 s`, last event `minehead_launched` (physically hurls Aquarqs over the `0.36 m` raised collar into the hopper basin and completes when `aquarq_thrown` is disabled, proving Check 3 is a real physics guard rather than a broken plan).

## Sibling robots & ten-question self-audit

- **Robot 2 folder**: [`tasks/deep-rock-galactic-aquarq-extraction-ur5e-allegro/`](../deep-rock-galactic-aquarq-extraction-ur5e-allegro/) runs the identical cavern, rules, seeds (`100..115` declared + `200..215` unseen), and scoring on a wheeled **Universal Robots UR5e + Wonik Allegro 16-DOF 4-finger dexterous hand** (`{"base": "wheeled", "hand": "dexterous", "robots": 1}`).
- **Robot 3 folder**: [`tasks/deep-rock-galactic-aquarq-extraction-tidybot/`](../deep-rock-galactic-aquarq-extraction-tidybot/) runs the identical cavern, rules, seeds (`100..115` declared + `200..215` unseen), and scoring on a **Stanford TidyBot** (native holonomic mobile base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 2-finger parallel gripper, `{"base": "wheeled", "hand": "gripper", "robots": 1}`).
- **Ten-question self-audit (`skills/game2sim/references/review.md`)**: See the full 3-robot self-audit in [`../deep-rock-galactic-aquarq-extraction-tidybot/NOTES.md`](../deep-rock-galactic-aquarq-extraction-tidybot/NOTES.md#ten-question-self-audit-skillsgame2simreferencesreviewmd) (`Level 4 of 5. Pictures 4 of 5. Close to the game: 57% (7 lines kept, 2 changed, 5 missing)`). Key open items: sculpted organic meshes for the Glyphid Praetorian and cavern walls would raise Question 1 and Question 8 to yes.
