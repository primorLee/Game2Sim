# Half-Life 2: Route Kanal Counterweight Seesaw, Combine Battery Forcefield & Sluice Gate (UR5e + Allegro Dexterous Hand)

A wheeled **Universal Robots UR5e** (6-DOF arm) equipped with a **Wonik Allegro Right Hand** (16-DOF 4-finger dexterous hand) clears the exact same *Half-Life 2* Route Kanal storm-drain Combine checkpoint as Robot 1 ([`../half-life-2-route-kanal-battery-gate/`](../half-life-2-route-kanal-battery-gate/), wheeled **Franka Emika Panda** with 2-finger parallel gripper), using pure **MuJoCo 4.2.0** rigid-body contact physics (no welds, no gluing, no teleporting; real bilateral thumb + finger contact friction). First, the robot carries and loads all **3 Concrete Cinderblocks** (`1.85 kg` each) into a passive, zero-actuator **Hinged Counterweight Basket Seesaw** (`1` or `2` blocks lack gravitational torque against the `-43.5 N*m` cast-iron counterweight; all `3` blocks physically tip the plank level onto its stop, lowering the elevated **Combine Battery Dispenser Tray** out from under an overhead steel lockout shroud). Next, the robot extracts both glowing blue-cyan **Combine Energy Plugs** (`0.35 kg` each) from the lowered tray using a 4-finger upper-housing power wrap and seats them upright inside two physical recessed **Combine Forcefield Sockets** so the pulsing **Combine Energy Barrier** slides open. Beyond the barrier, the robot times its transit past a **Patrolling Combine Manhack Drone**, swings a **Hinged Canal Sluice Valve Lever** past `45 deg` to slide open the heavy **Rusted Canal Bulkhead Gate**, and delivers the **Lambda HEV Supply Crate** (`1.50 kg`) onto the East Extraction Dock before the `150.0 s` Combine Lockdown timer expires.

![Half-Life 2 Route Kanal Combine checkpoint mid-trial preview — UR5e + Allegro](results/preview.png)

*Main observation view (`main_cam`, seed 100, rendered live in MuJoCo 4.2.0): the wheeled Universal Robots UR5e + Wonik Allegro 16-DOF dexterous hand navigates the identical Route Kanal storm-drain Combine checkpoint with the 3-block counterweight seesaw, dual glowing Combine Energy Plug sockets, pulsing Combine Energy Barrier, patrolling Manhack walkway, hinged canal sluice lever, rusted bulkhead gate, and East Extraction Dock.*

![UR5e + Wonik Allegro wrist camera grasping glowing Combine Energy Plug](results/wrist.png)

*Robot wrist camera (`wrist_cam`, seed 100, rendered live in MuJoCo 4.2.0): close-up alignment of the 4-finger Wonik Allegro dexterous hand wrapping around Combine Energy Plug #1 on the lowered seesaw dispenser tray.*

## Task

- **Task ID:** `half-life-2-route-kanal-battery-gate-ur5e-allegro`
- **Companion Robot 1 & Robot 3 folders:** [`tasks/half-life-2-route-kanal-battery-gate`](../half-life-2-route-kanal-battery-gate/) (wheeled **Franka Emika Panda**, 7-DOF arm + 2-finger parallel gripper) and [`tasks/half-life-2-route-kanal-battery-gate-tidybot`](../half-life-2-route-kanal-battery-gate-tidybot/) (**Stanford TidyBot** — holonomic base + **Kinova Gen3** 7-DOF arm + **Robotiq 2F-85** 2-finger parallel gripper); all three folders run the exact same scene, rules, seeds, score, and decisions.
- **Proposal:** [#202](https://github.com/primorLee/Game2Sim/issues/202)
- **Authors, three at most, and what each one did:** `@yisuanwang` — task design, Route Kanal MJCF & procedural textures, UR5e + Allegro 16-DOF dexterous integration, bilateral multi-finger contact detection, pure-gravity seesaw / recessed battery sockets / Combine forcefield / patrolling Manhack / hinged sluice lever physics, rule & detector suite, reference policies, 38 unit tests, 216-layout audit, 80-trial verification, and media/recordings.
- **Others who helped:** None.
- **Ability:** `Understanding mechanisms`
- **Decision being tested:** Whether the agent understands and respects all coupled physical mechanisms — loading all 3 cinderblocks to tip the counterweight seesaw, seating both glowing Combine batteries upright to drop the forcefield, timing crossings around the patrolling Combine Manhack drone, and pulling the hinged sluice lever to open the rusted bulkhead — rather than driving blindly across the active Manhack lane (`lose`) or attempting to haul the Lambda Supply Crate straight through the closed forcefield (`shortcut`).
- **Scored sub-goals and action kinds (excluding grasping and placing):** 6 physical milestones (`seesaw_tipped`, `socket_1`, `socket_2`, `forcefield_deactivated`, `sluice_gate_open`, `supply_crate_extracted`) executed through non-grasp/place action kinds: (1) mobile base navigation and doorway alignment across three canal chambers, (2) counterweight loading to physically tip a zero-actuator passive seesaw, (3) upright vertical recessed plug insertion (`>= 0.92` upright cosine), (4) temporal staging and timed transit across a periodically patrolling rotary-blade Manhack corridor, and (5) circular-arc pulling of a friction-retained hinged canal sluice valve lever past `45 deg` to open the heavy bulkhead gate.
- **Changes to the rules of the game:** Identical to Robot 1; see [RULES.md](RULES.md) for every rule, number, source, and the full kept / changed / left-out table (`4` kept, `3` changed, `2` left out).

## Environment

- **Simulator, live renderer, hardware, dependencies:** Single live renderer **MuJoCo 4.2.0** (EGL offscreen rendering for both `env/agent.py` model camera observations and all preview screenshots/videos — no offline or secondary renderer), Python `3.12` (pure-stdlib rule/detector/layout unit tests also pass on Python `3.9+` without MuJoCo), `numpy>=1.26,<3`, `pillow>=10.0` (`env/requirements.txt`). Runs headless on standard CPU (GitHub Actions `Replay` enabled via `on_github` in `task.json`) and GPU EGL for video rendering.
- **Robot:** `wheeled` base, `dexterous` hand, `1` robot in total — a 6-DOF **Universal Robots UR5e** arm + 16-DOF **Wonik Allegro Right Hand** 4-finger dexterous hand (Google DeepMind MuJoCo Menagerie commit `75baad4273c9baa79bbafd158a96098831a96b3a`, BSD-3-Clause, vendored in `env/ur5e_allegro/`) mounted on the identical 3-DOF wheeled Resistance canal rover (`0.48 m × 0.48 m` footprint). Uses `<option cone="elliptic" impratio="10"/>` and real bilateral contact detection (`thumb_gids` vs `ff/mf/rf` `finger_gids`) with zero welds, gluing, or teleportation.
- **What the policy sees:** Strictly player-visible observations (`env/agent.py`): RGB renders from `main_cam` (elevated canal overview) and `wrist_cam` (attached to the Allegro `palm`), robot proprioception (`base_xy`, `base_yaw`, `base_speed_mps`, 6-DOF `arm_q`, 16-DOF `hand_q`, `finger_gap_m`), and player-visible HUD/lamp states (lockdown clock, milestone/benchmark score, seesaw/socket/forcefield/lever/bulkhead lamps, green/red Manhack transit beacon). Zero hidden object coordinates, seeds, or patrol timetables are exposed.
- **What the policy controls:** Continuous 100 Hz control (`DT_CTRL = 0.01 s`, `5` MuJoCo substeps at `dt = 0.002 s`) over base velocity `(vx, vy, vyaw)` in `m/s` and `rad/s`, 6-DOF UR5e joint position targets (`rad`), and 16-DOF Allegro joint torque/position targets (`rad`, `±1.1 N*m` per joint), or high-level robot tools (`observe`, `drive_to`, `grasp_object`, `load_cinderblock_bay`, `insert_battery`, `cross_manhack_walkway`, `pull_sluice_lever`, `deliver_supply_crate`, `wait_seconds`) via `RouteKanalAgentInterface`.
- **Start and seeds:** Identical procedural generator (`env/layout.py`) to Robot 1. Every seed deterministically varies the North/South canal orientation (`y_sign`), Combine Energy Barrier X/Y placement, Manhack patrol period (`6.4–7.1 s`) and initial guard duration (`4.8–5.8 s`), counterweight seesaw fulcrum pose, 3 cinderblock and Lambda Supply Crate spawn poses, twin recessed socket positions, Canal Sluice Lever and Rusted Bulkhead Gate positions, East Extraction Dock placement, robot start pose, and key-light azimuth. Dev seeds `0..15` were used strictly for UR5e + Allegro kinematic calibration; declared benchmark seeds are `100..115` (16 seeds in `task.json`); unseen held-out test seeds are `200..215` (16 seeds); layouts `0..215` (216 seeds) are audited in `results/layouts.csv` with **0 problems**.
- **Your own policy:** Add a function `my_policy(env)` to `policies/plans.py` and run `python skills/game2sim/scripts/run_trials.py tasks/half-life-2-route-kanal-battery-gate-ur5e-allegro --try my_policy --seeds 100` (leaves `results/trials.csv` untouched), or connect an external VLM / embodied agent over Python (`from env.agent import RouteKanalAgentInterface`) or the stdlib JSON HTTP bridge (`python env/agent.py --seed 100 --port 8765`).
- **What is simplified:**
  - The wheeled rover uses a planar 3-DOF base (`base_x`, `base_y`, `base_yaw`) that cannot tip over; its four wheels are visual.
  - Cinderblocks and the Supply Crate retain the identical `34 mm` top lifting lug directly above their center of mass (matching Robot 1's scene geometry identically), while Combine Energy Plugs are grasped directly by their `88×88 mm` upper battery housing with a 4-finger Allegro wrap (thumb opposing index/middle/ring fingers).
  - South visual wings of the two interior partition walls are cut away at waist height (retaining full `2.4 m` physical collision barriers) so `main_cam` has an unobstructed sightline to the Combine Forcefield and East Extraction Dock.
  - Status indicator rings and header lamps update material color programmatically to reflect physical mechanism states; all physical motion is simulated in MuJoCo 4.2.0.

## Run it

```bash
pip install --no-cache-dir -r tasks/half-life-2-route-kanal-battery-gate-ur5e-allegro/env/requirements.txt
python -m unittest discover -s tasks/half-life-2-route-kanal-battery-gate-ur5e-allegro/tests -t tasks/half-life-2-route-kanal-battery-gate-ur5e-allegro
python skills/game2sim/scripts/run_trials.py tasks/half-life-2-route-kanal-battery-gate-ur5e-allegro --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/half-life-2-route-kanal-battery-gate-ur5e-allegro --replay --only win --seeds 100
python skills/game2sim/scripts/scan_layouts.py tasks/half-life-2-route-kanal-battery-gate-ur5e-allegro --seeds 0-215
python skills/game2sim/scripts/check_task.py tasks/half-life-2-route-kanal-battery-gate-ur5e-allegro --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 121.16 | 6 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 84.53 | 4.25 | 43.75 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 113.94 | 6 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 150 | 0 | 0 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 121.17 | 6 | 100 |
<!-- /results -->

- **Videos:**
  - Winning trial (`win`, seed 100, wheeled UR5e + Allegro 16-DOF dexterous hand, `124.8 s`, `6/6` milestones, `100/100` benchmark score, 720p H.264 with `wrist_cam` PiP and live HUD): [win_ur5e_allegro.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/half-life-2-route-kanal-battery-gate-v2/win_ur5e_allegro.mp4)
  - Companion Robot 1 winning trial (`win`, seed 100, wheeled Franka Emika Panda, `99.5 s`): [win.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/half-life-2-route-kanal-battery-gate-v2/win.mp4)
  - Companion Robot 1 losing trial (`lose`, seed 100, wheeled Franka Emika Panda, `65.47 s`, showing real `manhack_blade_strike` collision): [lose.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/half-life-2-route-kanal-battery-gate-v2/lose.mp4)
  - Companion Robot 3 winning trial (`win`, seed 100, Stanford TidyBot — Kinova Gen3 + Robotiq 2F-85, `108.87 s`, `6/6` milestones, `100/100` benchmark score, 720p H.264 with `wrist_cam` PiP and live HUD): [win_tidybot.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/half-life-2-route-kanal-battery-gate-v3/win_tidybot.mp4)
  - 20 Hz `.jsonl.gz` full-state recordings for all 16 declared winning seeds (`100..115`) plus `lose-seed-100` (UR5e + Allegro): [recordings_ur5e_allegro.zip](https://github.com/yisuanwang/Game2Sim/releases/download/half-life-2-route-kanal-battery-gate-v2/recordings_ur5e_allegro.zip) (companion Robot 1 recordings: [recordings.zip](https://github.com/yisuanwang/Game2Sim/releases/download/half-life-2-route-kanal-battery-gate-v2/recordings.zip); companion Robot 3 recordings: [recordings_tidybot.zip](https://github.com/yisuanwang/Game2Sim/releases/download/half-life-2-route-kanal-battery-gate-v3/recordings_tidybot.zip); immutable releases [half-life-2-route-kanal-battery-gate-v2](https://github.com/yisuanwang/Game2Sim/releases/tag/half-life-2-route-kanal-battery-gate-v2) and [half-life-2-route-kanal-battery-gate-v3](https://github.com/yisuanwang/Game2Sim/releases/tag/half-life-2-route-kanal-battery-gate-v3))
- **Shortcut ablation (`combine_interlock_enforcement` off):** Verified via `run_trials.py tasks/half-life-2-route-kanal-battery-gate-ur5e-allegro --try shortcut --off combine_interlock_enforcement --seeds 100`, where `shortcut` completes in `26.4 s` (`>4.5x` faster than `win` at `124.8 s`), confirming Check 3 actively blocks a working exploit.
- **Exact replay & idle baseline:** Verified bit-for-bit replay via `--replay --only win --seeds 100` (`All 1 trials came out the same.`) and idle baseline via `--try nothing --seeds 100` (`0/6`, `0/100`, `lockdown_time_expired` at `150.0 s`).
- **What was checked in the original game, and what only in simulation:** Rules and mechanism dependencies were checked against public *Half-Life 2* Route Kanal documentation ([RULES.md](RULES.md)); all trials, ablations, and scores were run in MuJoCo 4.2.0 simulation only. Not tested in the original game, not evaluated with a learned/VLM policy, and not deployed on physical hardware.
- **Checks that do not pass or do not apply, and why:** All 3 checks pass (`3/3 PASS`, `0` problems under `check_task.py --strict`), and all `16/16` unseen held-out seeds (`200..215`) complete cleanly.

## Work record

- **Human hours:** ~8 hours total across Robot 1 and Robot 2 (design review, UR5e + Allegro dexterous contact physics verification, visual QA across first-look stills and video contact sheets, and final submission checks).
- **What an AI assistant did, and who verified it:** An AI coding assistant helped draft the UR5e + Allegro MJCF loader, 6-DOF IK + 16-DOF hand controller, bilateral contact detector, unit tests, and media render scripts; `@yisuanwang` verified all 38 unit tests (both pure-stdlib `python3 -S` and full MuJoCo), the 216-layout scan, all 80 trials, exact replay, release asset integrity, and rendered images/video frames against `results/trials.csv`.
- **Attempts that failed, and what fixed them:** Detailed in [NOTES.md](NOTES.md) — switched Combine battery grasps to a 4-finger upper-housing power wrap (`jaw_yaw = robot_yaw`, `48 mm` lower) so all three fingers + opposing thumb engage the `88×88 mm` housing while keeping UR5e `wrist_1/2/3` East in open air; raised `Q_CARRY_HIGH` to `z = 1.02 m` to clear seesaw rims; tucked `Q_HOME` (`max_x = 0.353 m`) to clear the Manhack blade while waiting; added neutral `Q_IK_SEED` retry to avoid folded-elbow local minima; aligned held battery attitude once at `q_pre` with straight-up `ret_pos` after release; and added `sx_off = -0.14 m` for `y=-1` South-facing bay placement to compensate UR5e's `+0.145 m` left shoulder offset against the lockout shroud.
- **Help from the core team:** None needed so far.
- **Known limits:** Simulation-only verification (no original-game playthroughs); planar non-tipping wheeled rover base; scripted reference policies only (no learned policy benchmark yet).
