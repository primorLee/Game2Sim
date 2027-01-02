# Half-Life 2: Route Kanal Counterweight Seesaw, Combine Battery Forcefield & Sluice Gate

A wheeled **Franka Emika Panda** clears a *Half-Life 2* Route Kanal storm-drain Combine checkpoint and extracts a Resistance **Lambda HEV Supply Crate** using pure MuJoCo 4.2.0 rigid-body contact physics (no welds, no gluing, no teleporting). First, the robot must carry and load all **3 Concrete Cinderblocks** (`1.85 kg` each) into a passive, zero-actuator **Hinged Counterweight Basket Seesaw** (`1` or `2` blocks lack gravitational torque against the `-43.5 N*m` cast-iron counterweight; all `3` blocks physically tip the plank level onto its stop, lowering the elevated **Combine Battery Dispenser Tray** out from under an overhead steel lockout shroud). Next, the robot extracts both glowing blue-cyan **Combine Energy Plugs** (`0.35 kg` each) from the lowered tray and seats them upright inside two physical recessed **Combine Forcefield Sockets** so the pulsing **Combine Energy Barrier** slides open. Beyond the barrier, the robot times its transit past a **Patrolling Combine Manhack Drone**, swings a **Hinged Canal Sluice Valve Lever** past `45 deg` to slide open the heavy **Rusted Canal Bulkhead Gate**, and delivers the **Lambda HEV Supply Crate** (`1.50 kg`) onto the East Extraction Dock before the `150.0 s` Combine Lockdown timer expires.

![Half-Life 2 Route Kanal Combine checkpoint mid-trial preview](results/preview.png)

*Main observation view (`main_cam`, seed 100): all 3 weathered concrete cinderblocks weigh down the Hinged Counterweight Seesaw (green stop LED), both glowing Combine Energy Plugs energize the recessed Forcefield Sockets to retract the Combine Energy Barrier (green header LED), the Combine Manhack patrols its hazard-striped walkway under the Overwatch CRT monitor, the wheeled Franka Panda grips the Hinged Canal Sluice Valve Lever beside the Rusted Bulkhead Gate, and the East Extraction Dock is clearly visible beyond the bulkhead.*

![Franka Panda wrist camera grasping glowing Combine Energy Plug](results/wrist.png)

*Robot wrist camera (`wrist_cam`, seed 100): close-up alignment of the two Franka Panda fingertip pads clamping Combine Energy Plug #1 on the lowered seesaw dispenser tray with the seated hollow-core concrete cinderblock cradle visible to the right.*

## Task

- **Task ID:** `half-life-2-route-kanal-battery-gate`
- **Companion Robot 2 folder:** [`tasks/half-life-2-route-kanal-battery-gate-ur5e-allegro`](../half-life-2-route-kanal-battery-gate-ur5e-allegro/) (wheeled **Universal Robots UR5e** 6-DOF arm + **Wonik Allegro Right Hand** 16-DOF 4-finger dexterous hand; identical scene, rules, seeds, score, and decisions)
- **Proposal:** [#202](https://github.com/primorLee/Game2Sim/issues/202)
- **Authors, three at most, and what each one did:** `@yisuanwang` — task design, Route Kanal MJCF & procedural textures, pure-gravity seesaw / recessed battery sockets / Combine forcefield / patrolling Manhack / hinged sluice lever physics, rule & detector suite, reference policies, 38 unit tests, 216-layout audit, 80-trial verification, and media/recordings.
- **Others who helped:** None.
- **Ability:** `Understanding mechanisms`
- **Decision being tested:** Whether the agent understands and respects all coupled physical mechanisms — loading all 3 cinderblocks to tip the counterweight seesaw, seating both glowing Combine batteries upright to drop the forcefield, timing crossings around the patrolling Combine Manhack drone, and pulling the hinged sluice lever to open the rusted bulkhead — rather than driving blindly across the active Manhack lane (`lose`) or attempting to haul the Lambda Supply Crate straight through the closed forcefield (`shortcut`).
- **Scored sub-goals and action kinds (excluding grasping and placing):** 6 physical milestones (`seesaw_tipped`, `socket_1`, `socket_2`, `forcefield_deactivated`, `sluice_gate_open`, `supply_crate_extracted`) executed through non-grasp/place action kinds: (1) mobile base navigation and doorway alignment across three canal chambers, (2) counterweight loading to physically tip a zero-actuator passive seesaw, (3) upright vertical recessed plug insertion (`>= 0.92` upright cosine), (4) temporal staging and timed transit across a periodically patrolling rotary-blade Manhack corridor, and (5) circular-arc pulling of a friction-retained hinged canal sluice valve lever past `45 deg` to open the heavy bulkhead gate.
- **Changes to the rules of the game:** See [RULES.md](RULES.md) for every rule, number, source, and the full kept / changed / left-out table (`4` kept, `3` changed, `2` left out). In short: cinderblock (`1.85 kg`), Combine battery (`0.35 kg`), and Supply Crate (`1.50 kg`) masses are scaled inside real robot payload limits with exact Newtonian seesaw torque balance; the Combine Manhack runs on a deterministic overhead patrol gantry; the canal sluice uses a `45 deg` hinged valve lever with friction retention; a `150.0 s` Combine Lockdown benchmark clock is calibrated from dev seeds `0..7`; and the Gravity Gun, firearms, Metrocops, water buoyancy, and airboat are left out.

## Environment

- **Simulator, live renderer, hardware, dependencies:** Single live renderer **MuJoCo 4.2.0** (EGL offscreen rendering for both `env/agent.py` model camera observations and all preview screenshots/videos — no offline or secondary renderer), Python `3.12` (pure-stdlib rule/detector/layout unit tests also pass on Python `3.9+` without MuJoCo), `numpy>=1.26,<3`, `pillow>=10.0` (`env/requirements.txt`). Runs headless on standard CPU (GitHub Actions `Replay` enabled via `on_github` in `task.json`) and GPU EGL for video rendering.
- **Robot:** `wheeled` base, `gripper` hand, `1` robot in total — a 7-DOF **Franka Emika Panda** arm + 2-finger parallel gripper (Google DeepMind MuJoCo Menagerie commit `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0, vendored in `env/panda/`) mounted on a 3-DOF wheeled Resistance canal rover (`0.48 m × 0.48 m` footprint). *Half-Life 2* is not in `catalog.csv`; the wheeled Panda is the simplest real manipulator that can traverse a `10.0 m × 6.4 m` storm-drain lock, lift `1.85 kg` cinderblocks and `0.35 kg` energy plugs by pure fingertip friction, and pull a hinged valve lever along a circular arc.
- **What the policy sees:** Strictly player-visible observations (`env/agent.py`): RGB renders from `main_cam` (elevated canal overview) and `wrist_cam` (attached to the Panda hand), robot proprioception (`base_xy`, `base_yaw`, `base_speed_mps`, 7-DOF `arm_q`, `finger_gap_m`), and player-visible HUD/lamp states (lockdown clock, milestone/benchmark score, seesaw/socket/forcefield/lever/bulkhead lamps, green/red Manhack transit beacon). Zero hidden object coordinates, seeds, or patrol timetables are exposed.
- **What the policy controls:** Continuous 100 Hz control (`DT_CTRL = 0.01 s`, `5` MuJoCo substeps at `dt = 0.002 s`) over base velocity `(vx, vy, vyaw)` in `m/s` and `rad/s`, 7-DOF Panda joint position targets (`rad`), and finger actuator stroke (`0.00–0.04 m` per finger, `100 N` stock force limit), or high-level robot tools (`observe`, `drive_to`, `grasp_object`, `load_cinderblock_bay`, `insert_battery`, `cross_manhack_walkway`, `pull_sluice_lever`, `deliver_supply_crate`, `wait_seconds`) via `RouteKanalAgentInterface`.
- **Start and seeds:** Every seed deterministically varies the North/South canal orientation (`y_sign`), Combine Energy Barrier X/Y placement, Manhack patrol period (`6.4–7.1 s`) and initial guard duration (`4.8–5.8 s`), counterweight seesaw fulcrum pose, 3 cinderblock and Lambda Supply Crate spawn poses, twin recessed socket positions, Canal Sluice Lever and Rusted Bulkhead Gate positions, East Extraction Dock placement, robot start pose, and key-light azimuth. Seeds `0..7` were used solely during development and timer calibration; declared benchmark seeds are `100..115` (16 seeds in `task.json`); unseen held-out test seeds are `200..215` (16 seeds); layouts `0..215` (216 seeds) were audited in `results/layouts.csv` with **0 problems**.
- **Your own policy:** Add a function `my_policy(env)` to `policies/plans.py` and run `python skills/game2sim/scripts/run_trials.py tasks/half-life-2-route-kanal-battery-gate --try my_policy --seeds 100` (leaves `results/trials.csv` untouched), or connect an external VLM / embodied agent over Python (`from env.agent import RouteKanalAgentInterface`) or the stdlib JSON HTTP bridge (`python env/agent.py --seed 100 --port 8765`, exposing `GET /tools`, `GET /observe`, `POST /tool`).
- **What is simplified:**
  - The wheeled rover uses a planar 3-DOF base (`base_x`, `base_y`, `base_yaw`) that cannot tip over; its four wheels are visual.
  - Cinderblocks, Combine batteries, and the Supply Crate include a `34 mm` top lifting lug directly above their center of mass so the Panda 2-finger gripper (`80 mm` max opening) can lift them cleanly by pure contact friction without welds or magnetic attachment.
  - South visual wings of the two interior partition walls are cut away at waist height (while retaining full `2.4 m` physical collision barriers) so `main_cam` has an unobstructed sightline to the Combine Forcefield and East Extraction Dock.
  - Status indicator rings and header lamps update material color programmatically to reflect physical mechanism states; all physical motion (gravity-driven seesaw hinge, upright battery seating, Combine barrier slides, Manhack drone patrol & blade spin, sluice lever hinge rotation, and rusted bulkhead gate slides) is simulated in MuJoCo.

## Run it

```bash
pip install --no-cache-dir -r tasks/half-life-2-route-kanal-battery-gate/env/requirements.txt
python -m unittest discover -s tasks/half-life-2-route-kanal-battery-gate/tests -t tasks/half-life-2-route-kanal-battery-gate
python skills/game2sim/scripts/run_trials.py tasks/half-life-2-route-kanal-battery-gate --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/half-life-2-route-kanal-battery-gate --replay --seeds 100-102
python skills/game2sim/scripts/scan_layouts.py tasks/half-life-2-route-kanal-battery-gate --seeds 0-215
python skills/game2sim/scripts/check_task.py tasks/half-life-2-route-kanal-battery-gate --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 98.24 | 6 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 63.8 | 4 | 40 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 90.95 | 6 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 150 | 0 | 0 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 97.07 | 6 | 100 |
<!-- /results -->

- **Videos:**
  - Winning trial (`win`, seed 100, wheeled Franka Emika Panda, `99.5 s`, `6/6` milestones, `100/100` benchmark score, 720p H.264 with `wrist_cam` PiP and live HUD): [win.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/half-life-2-route-kanal-battery-gate-v2/win.mp4)
  - Losing trial (`lose`, seed 100, wheeled Franka Emika Panda, `65.47 s`, `4/6` milestones, `40/100` benchmark score, showing real `manhack_blade_strike` collision): [lose.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/half-life-2-route-kanal-battery-gate-v2/lose.mp4)
  - Companion Robot 2 winning trial (`win`, seed 100, wheeled Universal Robots UR5e + Wonik Allegro 16-DOF dexterous hand, `124.8 s`, `6/6` milestones, `100/100` benchmark score, 720p H.264 with `wrist_cam` PiP and live HUD): [win_ur5e_allegro.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/half-life-2-route-kanal-battery-gate-v2/win_ur5e_allegro.mp4)
  - 20 Hz `.jsonl.gz` full-state recordings for all 16 declared winning seeds (`100..115`) plus `lose-seed-100`: [recordings.zip](https://github.com/yisuanwang/Game2Sim/releases/download/half-life-2-route-kanal-battery-gate-v2/recordings.zip) (Robot 1 Franka Panda) and [recordings_ur5e_allegro.zip](https://github.com/yisuanwang/Game2Sim/releases/download/half-life-2-route-kanal-battery-gate-v2/recordings_ur5e_allegro.zip) (Robot 2 UR5e + Allegro), hosted in immutable release [half-life-2-route-kanal-battery-gate-v2](https://github.com/yisuanwang/Game2Sim/releases/tag/half-life-2-route-kanal-battery-gate-v2)
- **Shortcut ablation (`combine_interlock_enforcement` off):** Verified via `run_trials.py tasks/half-life-2-route-kanal-battery-gate --try shortcut --off combine_interlock_enforcement --seeds 100`, where `shortcut` completes in `18.46 s` (`>5.3x` faster than `win` at `99.5 s`), confirming Check 3 actively blocks a working exploit.
- **Exact replay & idle baseline:** Verified bit-for-bit replay on seeds `100..102` (`12/12` trials identical) and `--try nothing --seeds 100` scoring `0/6 (0/100)` with `lockdown_time_expired` at `150.0 s`.
- **What was checked in the original game, and what only in simulation:** Rules and mechanism dependencies were checked against public *Half-Life 2* Route Kanal documentation ([RULES.md](RULES.md)); all trials, ablations, and scores were run in MuJoCo 4.2.0 simulation only. Not tested in the original game, not evaluated with a learned/VLM policy, and not deployed on a physical Franka Panda robot.
- **Checks that do not pass or do not apply, and why:** All 3 checks pass (`3/3 PASS`, `0` problems under `check_task.py --strict`), and all `16/16` unseen held-out seeds (`200..215`) complete cleanly.

## Work record

- **Human hours:** ~6 hours (design review, pure-gravity seesaw & battery socket verification, visual QA across renders and 24-frame/8-frame video contact sheets, and final submission checks).
- **What an AI assistant did, and who verified it:** An AI coding assistant helped draft the MJCF generator, procedural Pillow textures, IK controller, detectors, unit tests, and media render scripts; `@yisuanwang` verified all 38 unit tests (both pure-stdlib `python3 -S` and full MuJoCo), the 216-layout scan, all 80 trials, exact 12/12 replay, release asset integrity, and visual contact-sheet frames against `results/trials.csv`.
- **Attempts that failed, and what fixed them:** Detailed in [NOTES.md](NOTES.md) — trimmed overhead battery lockout shroud to clear the raised Panda wrist and `wrist_cam`, lowered seesaw fulcrum to `0.30 m` with pitch-matched placement and center-bay-first loading for zero-bounce seating, converted cinderblock/crate handles to solid raised lifting lugs to eliminate undercut finger snags, and added cutaway South visual partition parapets plus a procedural Combine Overwatch monitor texture so the East Extraction Dock and Combine barrier remain unobstructed in `main_cam`.
- **Help from the core team:** None needed so far.
- **Known limits:** Simulation-only verification (no original-game playthroughs); planar non-tipping wheeled rover base; scripted reference policies only (no learned policy benchmark yet).
