# Deep Rock Galactic: Extract Five Aquarqs Past a Patrolling Glyphid Praetorian (Stanford TidyBot)

An unarmed **Stanford TidyBot** (native holonomic mobile base + **Kinova Gen3 7-DOF arm** + **Robotiq 2F-85 2-finger parallel gripper**) must extract **five glowing blue Aquarq crystals** from recessed basalt rock pockets around a dark volcanic Hoxxes IV cavern, haul them one by one under a **25% carry speed penalty** (`0.80 -> 0.60 m/s`) into the central industrial **Minehead** deposit chutes (`+25 XP` each, `125 XP` max), and physically press the spring-loaded red **Minehead Launch Button** to launch the extraction rig. This folder is Robot 3 alongside [`deep-rock-galactic-aquarq-extraction`](../deep-rock-galactic-aquarq-extraction/) (Robot 1: Wheeled Franka Emika Panda + 2-finger parallel gripper) and [`deep-rock-galactic-aquarq-extraction-ur5e-allegro`](../deep-rock-galactic-aquarq-extraction-ur5e-allegro/) (Robot 2: Wheeled Universal Robots UR5e + Wonik Allegro 16-DOF dexterous hand): all three robots play the **exact same cavern layouts, rules, seeds, scoring, and win/lose/shortcut decisions** under 100% pure MuJoCo contact physics (zero welds, zero gluing, zero teleportation).

![Hoxxes IV cavern overview from main_cam](results/preview.png)

![Stanford TidyBot wrist camera framing Aquarq 0 in its basalt rock pocket](results/wrist.png)

## Task

- Task ID: `deep-rock-galactic-aquarq-extraction-tidybot`
- Proposal: https://github.com/primorLee/Game2Sim/issues/145
- Sibling robot folders:
  - Robot 1: [`tasks/deep-rock-galactic-aquarq-extraction/`](../deep-rock-galactic-aquarq-extraction/) (Wheeled Franka Emika Panda + 2-finger parallel gripper)
  - Robot 2: [`tasks/deep-rock-galactic-aquarq-extraction-ur5e-allegro/`](../deep-rock-galactic-aquarq-extraction-ur5e-allegro/) (Wheeled Universal Robots UR5e + Wonik Allegro 16-DOF 4-finger dexterous hand)
- Authors, three at most, and what each one did:
  - Junhao Chen — game rule extraction, MuJoCo 4.2.0 Stanford TidyBot (Kinova Gen3 + Robotiq 2F-85) integration & bilateral contact controller, procedural cavern generator & invariant scanner, plans, unit tests, trial verification, self-audit, and live EGL video rendering
- Others who helped: None
- Ability: Awareness of others
- Decision being tested: Observing the patrolling Glyphid Praetorian's visible pose and heading to route behind outer basalt cover and wait for clear crossing windows (`win`, `patrol_aware_extract`) instead of driving directly between mineral pockets and the central Minehead (`lose`, `direct_extract`).
- Scored sub-goals per winning trial: **6** (`>= 5`: five `aquarq_deposited` crystal deposits worth `+25 XP` / `+18` benchmark pts each, plus one physical `minehead_launched` button press worth `+10` benchmark pts; **11** total progress events including five `aquarq_extracted` pocket pulls).
- Kinds of physical action (excluding grasping and placing): **3** (`>= 3`: **driving** the holonomic mobile base and holding behind pillar cover, **pulling/extracting** each Aquarq crystal vertically free of its recessed basalt rock socket, and **pressing** the spring-loaded red Minehead Launch Button past 22 mm; **5** total including **grasping** each 36 mm crystal neck by bilateral Robotiq 2F-85 silicone pad friction and **placing/depositing** each crystal over the 0.36 m raised steel hopper collar into its chute slot).
- Changes to the rules of the game: Keeps Aquarq extraction and Minehead deposit (`+25 XP` per crystal), the exact `25%` heavy-object carry speed penalty (`0.80 -> 0.60 m/s`), the armed red Minehead Launch Button finale, and the patrolling Glyphid Praetorian; scales the Length-2 Point Extraction quota from `7` to `5` Aquarqs for robot-time fit; replaces pickaxe/carry/interact button presses with pure-physics manipulation actions; leaves out firearms, Bosco/teammates, turrets, wave spawns, and destructible voxel terrain. See [RULES.md](RULES.md).

## Environment

- Simulator and version, hardware, dependencies: MuJoCo `4.2.0` (`numpy>=1.26,<3`, `pillow>=10.0`), Python `3.12` (pure-stdlib unit tests run on Python `3.9+` with `-S`). Runs headlessly on CPU (`~10–14 s` wall time per `win` trial, `~1.7 s` per `lose` trial, `~8 s` per `lose_rule_off` trial on 1 core); the same live MuJoCo EGL renderer (`MUJOCO_GL=egl`) draws both policy camera observations and offline preview stills/videos (zero Blender).
- Robot: wheeled base, gripper, 1 in total. Real **Stanford TidyBot** (native `0.568 m × 0.568 m` holonomic mobile base + **Kinova Gen3** 7-DOF arm with `0.90 m` reach and continuous joints `tb_joint_{1,3,5,7}` + **Robotiq 2F-85** 2-finger parallel gripper with `83.8 mm` open to `6.3 mm` closed silicone pad gap and ~80–110 N grip force; `google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, MIT License).
- What the policy sees:
  - **External / VLM policies** (`env/agent.py`): strictly player-visible observations (`render_camera("main_cam")` and `render_camera("wrist_cam")`, HUD mission clock, Aquarqs extracted/deposited, Launch Button armed status, XP score, robot base odometry, 7-DOF Kinova Gen3 arm joint angles, measured Robotiq 2F-85 inner pad gap, and the patrolling Glyphid Praetorian's visible pose, heading, speed, and active status — zero hidden seeds, zero layout dictionaries, and zero grasp-contact cheat flags).
  - **Reference plans** (`policies/plans.py`): read `env.layout` waypoints to verify physical solvability across seeds with shared low-level skills, while inferring Glyphid timing strictly from `env.visible_glyphid_state()`.
- What the policy controls:
  - Low-level (`step_control`, `100 Hz` control / `500 Hz` physics at `dt = 0.002 s`): base velocity `(vx, vy, vw)` in `m/s` and `rad/s` (capped at `0.80 m/s` unloaded and `0.60 m/s` carrying an Aquarq), 7 Kinova Gen3 arm joint position targets (`rad`), and 1 Robotiq 2F-85 gripper tendon target (`0..255`).
  - High-level tool interface (`env/agent.py` `TOOL_SCHEMAS` and `AquarqAgentInterface`): `observe`, `drive_to`, `extract_aquarq`, `deposit_aquarq`, `press_launch_button`, `wait_seconds`.
- Start and seeds: Byte-for-byte identical layout generator to [`deep-rock-galactic-aquarq-extraction`](../deep-rock-galactic-aquarq-extraction/) and [`deep-rock-galactic-aquarq-extraction-ur5e-allegro`](../deep-rock-galactic-aquarq-extraction-ur5e-allegro/):
  - Development & timeout calibration: seeds `0..7` (never reported in `task.json`).
  - Training / tuning pool: seeds `20..99`.
  - Declared evaluation set (`task.json`): 16 seeds `100..115` (`64` trials across 4 conditions).
  - Held-out unseen test set: 16 seeds `200..215` (evaluated with `win`, kept out of `task.json` so `check_task.py` reports them on their own line).
- Your own policy: Add a function `def my_policy(env): ...` in `policies/plans.py` calling `env.visible_glyphid_state()`, `env.render_camera("main_cam" | "wrist_cam")`, and the shared skill methods (`env.drive_to`, `env.extract_aquarq`, `env.deposit_aquarq`, `env.press_launch_button`, `env.wait_seconds`) or `step_control()`, then test it without modifying `results/trials.csv` via:
  ```bash
  python skills/game2sim/scripts/run_trials.py tasks/deep-rock-galactic-aquarq-extraction-tidybot --try my_policy --seeds 100
  ```
  For external LLM/VLM tool-calling agents, import `AquarqAgentInterface` / `TOOL_SCHEMAS` from `env/agent.py` or run the built-in stdlib JSON HTTP server (`env.agent.serve_http`).
- What is simplified:
  - The planar holonomic mobile base uses damped slide/hinge joints and cannot tip over or slip on uneven gravel.
  - Aquarq crystals and basalt rock sockets are rigid bodies that do not shatter, crumble, or require voxel digging.
  - The Glyphid Praetorian follows a velocity-controlled elliptical patrol without leg-ground locomotion physics or acid projectiles; its threat zone is evaluated geometrically with exact 2D line-of-sight occlusion against basalt pillars and the Minehead chassis.
  - Decorative crimson cavern crystals, patrol floor dashes, chute LEDs, floodlights, and the floor perception cone overlay are visual-only (`contype="0" conaffinity="0"`).
  - All object manipulation (bilateral Robotiq 2F-85 silicone pad grasping on 36 mm crystal necks requiring both `tb_left_pad` AND `tb_right_pad` contacts, pulling out of basalt pockets, carrying under the 25% speed penalty, placing into the raised hopper, ballistically hurling in `shortcut`, and depressing the spring-loaded Launch Button with closed gripper pads) is 100% pure MuJoCo rigid-body contact and friction — zero welds, zero gluing, zero teleportation.

## Run it

```bash
pip install --no-cache-dir -r tasks/deep-rock-galactic-aquarq-extraction-tidybot/env/requirements.txt
python -S -m unittest discover -s tasks/deep-rock-galactic-aquarq-extraction-tidybot/tests -t tasks/deep-rock-galactic-aquarq-extraction-tidybot
python skills/game2sim/scripts/scan_layouts.py tasks/deep-rock-galactic-aquarq-extraction-tidybot --seeds 0-215
python skills/game2sim/scripts/run_trials.py tasks/deep-rock-galactic-aquarq-extraction-tidybot --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/deep-rock-galactic-aquarq-extraction-tidybot --try hurl_aquarq_from_afar --off aquarq_thrown --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/deep-rock-galactic-aquarq-extraction-tidybot --replay --endings --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/deep-rock-galactic-aquarq-extraction-tidybot --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `patrol_aware_extract` | 16/16 | 0 | 259.35 | 125 | 100 |
| Losing plan | `direct_extract` | 0/16 | 0 | 25.33 | 21.88 | 15.75 |
| Losing plan, tested rule off | `direct_extract` | 16/16 | 0 | 138.27 | 125 | 100 |
| Shortcut | `hurl_aquarq_from_afar` | 0/16 | 0 | 255.97 | 0 | 0 |
| Winning plan, new seeds | `patrol_aware_extract` | 16/16 | 0 | 258.5 | 125 | 100 |
<!-- /results -->

- Shortcut rule-off check (`--try hurl_aquarq_from_afar --off aquarq_thrown --seeds 100`): verified to physically land hurled Aquarqs over the `0.36 m` raised steel collar into the hopper basin (`50.0 XP`, `benchmark_score = 36.0`, `2/5` landed on seed `100`, and `100.0 XP` / `4/5` on dev seed `0`) when `aquarq_thrown` is switched off, vs. `0.0 XP` (`completed = False`, `aquarq_thrown` × 5) when the guard is active.
- Media & recordings (`v3-deep-rock-galactic-aquarq-extraction`, single live MuJoCo EGL renderer):
  - [Winning trial — Stanford TidyBot, seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v3-deep-rock-galactic-aquarq-extraction/win_tidybot.mp4)
  - [20 Hz full-state recordings — Stanford TidyBot, seeds 100–115 + lose seed 100](https://github.com/yisuanwang/Game2Sim/releases/download/v3-deep-rock-galactic-aquarq-extraction/recordings_tidybot.zip)
  - [Robot 3 (Stanford TidyBot) at work](https://github.com/yisuanwang/Game2Sim/releases/download/v3-deep-rock-galactic-aquarq-extraction/robot3_work.png)
  - Shared stills (`v2`): [Whole scene](https://github.com/yisuanwang/Game2Sim/releases/download/v2-deep-rock-galactic-aquarq-extraction/scene.png) · [Close-up 4-finger Aquarq grasp](https://github.com/yisuanwang/Game2Sim/releases/download/v2-deep-rock-galactic-aquarq-extraction/closeup.png) · [Robot 1 (Panda) at work](https://github.com/yisuanwang/Game2Sim/releases/download/v2-deep-rock-galactic-aquarq-extraction/robot1_work.png) · [Robot 2 (UR5e + Allegro) at work](https://github.com/yisuanwang/Game2Sim/releases/download/v2-deep-rock-galactic-aquarq-extraction/robot2_work.png) · [What the model sees](https://github.com/yisuanwang/Game2Sim/releases/download/v2-deep-rock-galactic-aquarq-extraction/model_view.png)
  - Robot 1 & Robot 2 videos: [Panda win.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/deep-rock-galactic-aquarq-extraction-v1/win.mp4) · [Panda lose.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/deep-rock-galactic-aquarq-extraction-v1/lose.mp4) · [UR5e + Allegro win_ur5e_allegro.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/v2-deep-rock-galactic-aquarq-extraction/win_ur5e_allegro.mp4)
- What was checked in the original game, and what only in simulation:
  - Checked in simulation only: all 80 Robot 3 trials (64 declared across seeds `100..115` + 16 unseen `win` trials across seeds `200..215`), deterministic replay (`--replay --endings --seeds 100-102`), shortcut rule-off ablation (`--off aquarq_thrown`), `nothing` baseline, 216-seed layout invariant scan, and 60 s idle stability test.
  - Not tested: playing the winning/losing plans inside the original *Deep Rock Galactic* client, training or evaluating a learned/VLM policy, or deploying onto a physical Stanford TidyBot mobile manipulator.
- Checks that do not pass or do not apply, and why: None — all three checks pass strictly (`--strict`).

## Work record

- Human hours: ~2.0 h specification, visual review, self-audit, and verification oversight across all three robots
- What an AI assistant did, and who verified it: Integrated Stanford TidyBot (native holonomic mobile base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 gripper) into the shared Hoxxes IV cavern, implemented `mj_fwdPosition` IK with continuous-joint shortest-branch unwrapping and bilateral silicone pad contact grasping, diagnosed and fixed top-down chute reachability and wrist-damping grasp settling, ran all 80 trials, rendered live MuJoCo EGL media, and updated the 10-question self-audit; every rule, asset license/checksum, live still/video frame, unit test, layout scan, and trial check was verified programmatically and visually by Junhao Chen.
- Attempts that failed, and what fixed them: See [NOTES.md](NOTES.md#failed-and-why-stanford-tidybot-integration) for all 4 measured Stanford TidyBot issues and fixes (horizontal home posture / `0.56 m` chute standoff clearance, `tb_small_actuator` wrist-damping pre-grasp settle dwell for flush bilateral pad contact, ballistic `hurl_aquarq` release calibration, and eliminating the exposed `y = 0` mid-corridor stop on seed 113) plus the honest 10-question self-audit.
- Help from the core team: None
- Known limits: Reference plans read layout coordinates to verify physical solvability across seeds (while external policies use strictly player-visible observations in `env/agent.py`); no comparison runs were recorded inside the commercial *Deep Rock Galactic* game; real-world robot dynamics (wheel slip, rough cavern gravel, voxel terrain) are simplified.
