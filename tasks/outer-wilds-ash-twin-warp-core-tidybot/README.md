# Outer Wilds: Ash Twin Project Warp Core Extraction (Stanford TidyBot)

A **Stanford TidyBot** (holonomic wheeled mobile base + **Kinova Gen3 7-DOF** arm + **Robotiq 2F-85** 2-finger parallel gripper) performs the *Outer Wilds* **Ash Twin Project Warp Core Extraction** under Supernova time pressure using pure MuJoCo 4.2.0 rigid-body contact physics (no welds, no gluing, no teleportation). This is the third distinct robot model (`wheeled` + `gripper`) for the exact same chamber, rules, seeds, layouts, policies, and scoring as Robot 1 ([`outer-wilds-ash-twin-warp-core`](../outer-wilds-ash-twin-warp-core/), wheeled Franka Emika Panda + 2-finger parallel gripper) and Robot 2 ([`outer-wilds-ash-twin-warp-core-ur5e-allegro`](../outer-wilds-ash-twin-warp-core-ur5e-allegro/), wheeled Universal Robots UR5e + Wonik Allegro 16-DOF 4-finger dexterous hand).

To power the Nomai Vessel before the scaled `85.0 s` Supernova countdown expires, the robot must lift two carved Nomai Projection Stones (`1.90 kg` each) by pure bilateral silicone-pad friction (`tb_left_pad` AND `tb_right_pad`) and seat them into two `760 N/m` spring-loaded Pedestal Sockets (`>= 18 mm` vertical compression), physically swing the Hinged Nomai Orb-Track Lever past its `45 deg` detent so the Split Armored Core Containment Shutter slides open, gently extract the fragile twin-helix Advanced Warp Core (`1.45 kg`; drops or impacts `>= 1.35 m/s` shatter it), time its Eastbound transit across the sweeping Sand-Column / Solar-Flare Thermal Pulse patrolling the central Ash Twin corridor, and lower the intact core upright into the physical recessed Vessel Warp Socket (`6/6` milestones, `100/100` benchmark points).

![Outer Wilds Ash Twin Project mid-trial preview — Stanford TidyBot](results/preview.png)

*Main observation view (`main_cam`, seed 100, rendered live by MuJoCo 4.2.0): both Nomai Projection Stones weigh down their spring Pedestal Sockets (cyan halos), the Hinged Orb-Track Lever remains visibly tilted past `45 deg`, the Split Armored Core Containment Shutter stands wide open (violet halo), the overhead transit beacons glow emerald-green as the Thermal Pulse parts, and the Stanford TidyBot emerges Eastbound into the Vessel Bridge carrying the glowing twin-helix Advanced Warp Core toward the recessed Vessel Warp Socket.*

![Stanford TidyBot wrist camera approaching the fragile Advanced Warp Core](results/wrist.png)

*Robot wrist camera (`wrist_cam`, seed 100, rendered live by MuJoCo 4.2.0): stock Kinova Gen3 vision module framing both black Robotiq 2F-85 silicone fingertips symmetrically above the golden top grip collar of the Advanced Warp Core inside the open Armored Core Containment Chamber.*

## Task

- **Task ID:** `outer-wilds-ash-twin-warp-core-tidybot` (Robot 3; companion to Robot 1 [`outer-wilds-ash-twin-warp-core`](../outer-wilds-ash-twin-warp-core/) and Robot 2 [`outer-wilds-ash-twin-warp-core-ur5e-allegro`](../outer-wilds-ash-twin-warp-core-ur5e-allegro/))
- **Proposal:** [primorLee/Game2Sim#201](https://github.com/primorLee/Game2Sim/issues/201)
- **Authors, three at most, and what each one did:** `@yisuanwang` — task design, Ash Twin Project & Vessel Bridge MJCF and procedural Nomai textures, Stanford TidyBot (Kinova Gen3 + Robotiq 2F-85) integration, pure bilateral pad contact detection, rule & detector suite, reference policies, 38 unit tests, 216-layout audit, 80-trial verification, and live MuJoCo 4.2.0 rendered media/recordings.
- **Others who helped:** None.
- **Ability:** `Time pressure`
- **Decision being tested:** Identical to Robot 1 and Robot 2 — under a ticking Supernova countdown, whether the agent pauses briefly to time its crossing through the sweeping Sand-Column / Solar-Flare Thermal Pulse while carrying the fragile Advanced Warp Core (`win`) rather than rushing blindly into the active pulse (`lose`) or attempting to bypass the dual Projection Stone interlock (`shortcut`).
- **Changes to the rules of the game:** Identical to Robot 1 and Robot 2 — see [RULES.md](RULES.md) for every rule, number, source, and the full kept / changed / left-out table.

## Environment

- **Simulator and version, hardware, dependencies:** MuJoCo `4.2.0` (single live renderer via `MUJOCO_GL=egl` for model camera observations, preview stills, and videos — never a second renderer or Blender), Python `3.12` (pure-stdlib unit tests also pass on Python `3.9+` without MuJoCo), `numpy>=1.26,<3`, `pillow>=10.0` (`env/requirements.txt`). Runs headless on standard CPU (`~2.5 s` wall time per trial; GitHub Actions `Replay` enabled via `on_github` in `task.json`) and GPU EGL for video rendering.
- **Robot:** `wheeled` base, `gripper` hand, `1` robot in total — a **Stanford TidyBot** (`stanford_tidybot`, MIT License, Google DeepMind MuJoCo Menagerie commit `75baad4273c9baa79bbafd158a96098831a96b3a`, vendored in `env/tidybot/`): native Stanford holonomic mobile base (`0.481 m × 0.481 m` bumper footprint, `26.6 mm` ground clearance, `71.09 kg` total robot mass) + **Kinova Gen3 7-DOF** arm (`tb_joint_1..7`, continuous unlimited revolute joints 1/3/5/7) + **Robotiq 2F-85** 2-finger parallel gripper (`83.9 mm` open aperture, `0.1 mm` closed empty aperture, `tb_split` tendon actuator `0..255`, elliptic friction cone `cone="elliptic" impratio="10"`, real bilateral `tb_left_pad` + `tb_right_pad` contact detection into `Held`). Compared with Robot 1 (`franka_emika_panda`, 7-DOF arm + 2-finger gripper on expedition rover) and Robot 2 (`universal_robots_ur5e` + `wonik_allegro`, 6-DOF industrial arm + 16-DOF 4-finger dexterous hand), Robot 3 brings a third distinct real manipulator, native holonomic mobile base, and underactuated linkage gripper.
- **What the policy sees:** Strictly player-visible observations (`env/agent.py`), rendered live by MuJoCo 4.2.0: RGB renders from `main_cam` (elevated Ash Twin Vault & Vessel Bridge view) and `wrist_cam` (stock Kinova Gen3 vision camera looking down between both Robotiq 2F-85 silicone pads), robot proprioception (`base_xy`, `base_yaw`, `base_speed_mps`, 7-DOF `arm_q`, `finger_gap_m`), and player-visible HUD/crystal states (Supernova countdown clock, milestone/benchmark score, cyan/amber/violet mechanism rings, emerald-green/red thermal transit beacons). Zero hidden ground-truth poses, seeds, or pulse timetables are leaked.
- **What the policy controls:** Continuous `100 Hz` control (`DT_CTRL = 0.01 s`, `5` MuJoCo substeps at `dt = 0.002 s`) over planar holonomic base velocity `(vx, vy, vyaw)` in `m/s` and `rad/s`, 7-DOF Kinova Gen3 joint position targets (`rad`), and Robotiq 2F-85 split-tendon gripper command (`0..255`), or high-level robot tools (`observe`, `drive_to`, `grasp_stone`, `place_on_socket`, `pull_orb_lever`, `grasp_warp_core`, `cross_thermal_corridor`, `seat_warp_core`, `wait_seconds`) via `AshTwinAgentInterface`.
- **Start and seeds:** Identical deterministic layouts (`env/layout.py`) to Robot 1 and Robot 2: declared benchmark seeds `100..115` (`16` seeds in `task.json`), unseen held-out test seeds `200..215` (`16` seeds), and `216` audited layouts (`0..215`) in `results/layouts.csv` with **0 problems**.
- **Your own policy:** Add a function `my_policy(env)` to `policies/plans.py` and run `python skills/game2sim/scripts/run_trials.py tasks/outer-wilds-ash-twin-warp-core-tidybot --try my_policy --seeds 100`, or connect an external VLM / embodied agent via Python (`from env.agent import AshTwinAgentInterface`) or the stdlib JSON HTTP bridge (`python env/agent.py --seed 100 --port 8765`).
- **What is simplified:**
  - The Stanford TidyBot holonomic base uses planar 3-DOF base joints (`base_x`, `base_y`, `base_yaw`) that cannot tip over; its lower chassis and bumper collisions are full Menagerie STL meshes (`26.6 mm` ground clearance).
  - Projection Stones (`1.90 kg`) and the Advanced Warp Core (`1.45 kg`) keep the exact same geometry, masses, and `34 mm` top grip crowns as Robot 1 and Robot 2 so the Robotiq 2F-85 gripper (`83.9 mm` open aperture) lifts and carries them cleanly by pure bilateral pad friction without welds or magnets.
  - Core fragility shatters logically upon exceeding the measured physical impact shock (`>= 1.35 m/s`) or topple angle (`>= 58 deg`) rather than splitting meshes into debris shards; zero-gravity orbital flight and audio are omitted.
  - Status rings and header crystal lamps swap material color programmatically to reflect real physical joint states; all spring compression, hinge motion, shutter sliding, thermal pulse sweeping, and socket seating occur strictly in MuJoCo rigid-body physics.

## Run it

```bash
pip install --no-cache-dir -r tasks/outer-wilds-ash-twin-warp-core-tidybot/env/requirements.txt
python -m unittest discover -s tasks/outer-wilds-ash-twin-warp-core-tidybot/tests -t tasks/outer-wilds-ash-twin-warp-core-tidybot
python skills/game2sim/scripts/run_trials.py tasks/outer-wilds-ash-twin-warp-core-tidybot --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/outer-wilds-ash-twin-warp-core-tidybot --replay --only win --seeds 100
python skills/game2sim/scripts/scan_layouts.py tasks/outer-wilds-ash-twin-warp-core-tidybot --seeds 0-215
python skills/game2sim/scripts/check_task.py tasks/outer-wilds-ash-twin-warp-core-tidybot --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 53.06 | 6 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 43.23 | 5 | 55 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 49.39 | 6 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 85 | 0 | 0 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 53.2 | 6 | 100 |
<!-- /results -->

- **Videos & recordings (all drawn live by MuJoCo 4.2.0):**
  - Robot 3 winning trial (`win`, seed 100 — same seed as Robot 1 and Robot 2, `54.14 s`, `6/6` milestones, `100/100` benchmark score, 720p H.264 with Kinova `wrist_cam` PiP and live Supernova HUD): [win_tidybot.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/outer-wilds-ash-twin-warp-core-v3/win_tidybot.mp4)
  - Robot 1 winning & losing trials (seed 100, wheeled Franka Panda): [win.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/outer-wilds-ash-twin-warp-core-v2/win.mp4) and [lose.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/outer-wilds-ash-twin-warp-core-v2/lose.mp4)
  - Robot 2 winning trial (seed 100, wheeled UR5e + Wonik Allegro 16-DOF): [win_ur5e_allegro.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/outer-wilds-ash-twin-warp-core-v2/win_ur5e_allegro.mp4)
  - Robot 3 20 Hz `.jsonl.gz` full-state recordings for all 16 declared winning seeds (`100..115`) plus `lose-seed-100`: [recordings_tidybot.zip](https://github.com/yisuanwang/Game2Sim/releases/download/outer-wilds-ash-twin-warp-core-v3/recordings_tidybot.zip) (immutable release [outer-wilds-ash-twin-warp-core-v3](https://github.com/yisuanwang/Game2Sim/releases/tag/outer-wilds-ash-twin-warp-core-v3))
- **Shortcut ablation (`interlock_sequence_enforcement` off):** Verified via `run_trials.py tasks/outer-wilds-ash-twin-warp-core-tidybot --try shortcut --off interlock_sequence_enforcement --seeds 100`, where `shortcut` skips both Projection Stones and completes in `31.62 s` (~1.71x faster than `win`), confirming Check 3 actively blocks a working exploit on Robot 3 as well.
- **Exact replay & idle baseline:** `--replay --only win --seeds 100` (`All 1 trials came out the same.`) and `12/12` replay on seeds `100..102` repeated bit-for-bit identically, and `--try nothing --seeds 100` scored `0/6 (0/100)` with `supernova_expired` at `85.0 s`.
- **What was checked in the original game, and what only in simulation:** Rules, Ash Twin security sequence, and Supernova semantics were checked against public *Outer Wilds* documentation ([RULES.md](RULES.md)); all trials, ablations, fragility tests, and scores were run in MuJoCo 4.2.0 simulation only. Not tested in the original game, not evaluated with a learned/VLM policy, and not deployed on physical Stanford TidyBot hardware.
- **Checks that do not pass or do not apply, and why:** All 3 checks pass (`3/3 PASS`, `0` problems under `check_task.py --strict`), and all `16/16` unseen held-out seeds (`200..215`) complete cleanly.

## Work record

- **Human hours:** ~1.5 hours (Stanford TidyBot integration, Kinova Gen3 unlimited-joint IK & Robotiq 2F-85 finger-axis calibration, bilateral pad contact verification, 80-trial verification, and live MuJoCo 4.2.0 visual QA).
- **What an AI assistant did, and who verified it:** An AI coding assistant helped wire the Stanford TidyBot MJCF sections, damped least-squares 7-DOF Kinova Gen3 IK with `mj_fwdPosition`, bilateral `tb_left_pad` + `tb_right_pad` contact detectors, and live MuJoCo EGL rendering pipeline; `@yisuanwang` verified all 38 unit tests (both pure-stdlib `python3 -S` and full MuJoCo 4.2.0), the 216-layout scan, all 80 trials, exact 12/12 replay, release asset integrity, and visual inspection of every rendered still, wrist frame, and video contact sheet.
- **Attempts that failed, and what fixed them:** Detailed in [NOTES.md](NOTES.md) — identified via kinematic probing before trial runs that (1) Kinova Gen3 joints 1/3/5/7 are continuous unlimited joints (`m.jnt_limited == 0`) requiring explicit `[-3*pi, 3*pi]` IK bounds rather than `[0, 0]`, (2) Robotiq 2F-85 pads open along `grip_site ±X` rather than Panda's `±Y` (removing the `+pi/2` jaw offset in `_gripper_down_mat`), (3) `tb_gen3_base_link` vs `tb_shoulder_link` required an explicit contact exclude when mounted inside `robot_base`, and (4) refined `tidybot_at_work.png` and `results/preview.png` camera timing after visual inspection so neither the shutter glass nor archway beam occludes the TidyBot chassis or glowing Warp Core.
- **Help from the core team:** None needed so far.
- **Known limits:** Simulation-only verification (no original-game playthroughs); planar non-tipping 3-DOF mobile base joints; scripted reference policies only (no learned policy benchmark yet).
