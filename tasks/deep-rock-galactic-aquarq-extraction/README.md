# Deep Rock Galactic: Extract Five Aquarqs Past a Patrolling Glyphid Praetorian

An unarmed wheeled Franka Emika Panda manipulator must extract **five glowing blue Aquarq crystals** from recessed basalt rock pockets around a dark volcanic Hoxxes IV cavern, haul them one by one under a **25% carry speed penalty** (`0.80 -> 0.60 m/s`) into the central industrial **Minehead** deposit chutes (`+25 XP` each, `125 XP` max), and physically press the spring-loaded red **Minehead Launch Button** to launch the extraction rig. The task tests **Awareness of others** under pure contact physics: an armored **Glyphid Praetorian** patrols a closed ring around the central Minehead with a visible, pillar-occluded perception cone (`2.25 m / ±45 deg`) and close proximity radius (`1.15 m`). Observing the Praetorian's pose and heading, using basalt pillars for cover, and timing every ring crossing completes every mission (`win`), whereas taking the direct unguarded route enters the Praetorian's threat zone and fails immediately (`lose`).

![Hoxxes IV cavern overview from main_cam](results/preview.png)

![Panda wrist camera watching the Glyphid Praetorian cross the Minehead bay](results/wrist.png)

## Task

- Task ID: `deep-rock-galactic-aquarq-extraction`
- Proposal: https://github.com/primorLee/Game2Sim/issues/145
- Sibling robot folders:
  - Robot 2: [`tasks/deep-rock-galactic-aquarq-extraction-ur5e-allegro/`](../deep-rock-galactic-aquarq-extraction-ur5e-allegro/) (Wheeled Universal Robots UR5e + Wonik Allegro 16-DOF 4-finger dexterous hand — identical cavern, rules, seeds, and scoring)
  - Robot 3: [`tasks/deep-rock-galactic-aquarq-extraction-tidybot/`](../deep-rock-galactic-aquarq-extraction-tidybot/) (Stanford TidyBot: holonomic mobile base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 2-finger gripper — identical cavern, rules, seeds, and scoring)
- Authors, three at most, and what each one did:
  - Junhao Chen — game rule extraction, MuJoCo 4.2.0 scene & pure-physics robot controller, procedural cavern generator & invariant scanner, plans, unit tests, trial verification, and video rendering
- Others who helped: None
- Ability: Awareness of others
- Decision being tested: Observing the patrolling Glyphid Praetorian's visible pose and heading to route behind outer basalt cover and wait for clear crossing windows (`win`, `patrol_aware_extract`) instead of driving directly between mineral pockets and the central Minehead (`lose`, `direct_extract`).
- Scored sub-goals per winning trial: **6** (`>= 5`: five `aquarq_deposited` crystal deposits worth `+25 XP` / `+18` benchmark pts each, plus one physical `minehead_launched` button press worth `+10` benchmark pts; **11** total progress events including five `aquarq_extracted` pocket pulls).
- Kinds of physical action (excluding grasping and placing): **3** (`>= 3`: **driving** the wheeled rover and holding behind pillar cover, **pulling/extracting** each Aquarq crystal vertically free of its recessed basalt rock socket, and **pressing** the spring-loaded red Minehead Launch Button past 22 mm; **5** total including **grasping** each 36 mm crystal neck with parallel-jaw friction and **placing/depositing** each crystal over the 0.36 m raised steel hopper collar into its chute slot).
- Changes to the rules of the game: Keeps Aquarq extraction and Minehead deposit (`+25 XP` per crystal), the exact `25%` heavy-object carry speed penalty (`0.80 -> 0.60 m/s`), the armed red Minehead Launch Button finale, and the patrolling Glyphid Praetorian; scales the Length-2 Point Extraction quota from `7` to `5` Aquarqs for robot-time fit; replaces pickaxe/carry/interact button presses with five pure-physics manipulation actions; leaves out firearms, Bosco/teammates, turrets, wave spawns, and destructible voxel terrain. See [RULES.md](RULES.md).

## Environment

- Simulator and version, hardware, dependencies: MuJoCo `4.2.0` (`numpy>=1.26,<3`, `pillow>=10.0`), Python `3.12` (pure-stdlib unit tests run on Python `3.9+` with `-S`). Runs headlessly on CPU (`~6.8 s` wall time per `win` trial, `~0.9 s` per `lose` trial, `~3.3 s` per `lose_rule_off` trial on 1 core); EGL GPU rendering is used only for offline preview stills and videos.
- Robot: wheeled base, gripper, 1 in total. Real Franka Emika Panda 7-DOF arm and parallel-jaw hand (`google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0, `±87/±12 Nm` joint torques, `±100 N` gripper tendon, `r_max = 0.792 m`, `grip_gap = 0..0.080 m`) mounted on a `0.50 m × 0.50 m` planar Clearpath Ridgeback-class wheeled rover base (matches `catalog.csv` for `deep-rock-galactic`: `wheeled`, `gripper`, `1`).
- What the policy sees:
  - **External / VLM policies** (`env/agent.py`): strictly player-visible observations (`render_camera("main_cam")` and `render_camera("wrist_cam")`, HUD mission clock, Aquarqs extracted/deposited, Launch Button armed status, XP score, robot base odometry, arm joint angles, gripper gap, and the patrolling Glyphid Praetorian's visible pose, heading, speed, and active status — zero hidden seeds, zero layout dictionaries, and zero grasp-contact cheat flags).
  - **Reference plans** (`policies/plans.py`): read `env.layout` waypoints to verify physical solvability across seeds with shared low-level skills, while inferring Glyphid timing strictly from `env.visible_glyphid_state()`.
- What the policy controls:
  - Low-level (`step_control`, `100 Hz` control / `500 Hz` physics at `dt = 0.002 s`): base velocity `(vx, vy, vw)` in `m/s` and `rad/s` (capped at `0.80 m/s` unloaded and `0.60 m/s` carrying an Aquarq), 7 Panda arm joint position targets (`rad`), and gripper finger opening (`0.00..0.04 m`).
  - High-level tool interface (`env/agent.py` `TOOL_SCHEMAS` and `AquarqAgentInterface`): `observe`, `drive_to`, `extract_aquarq`, `deposit_aquarq`, `press_launch_button`, `wait_seconds`.
- Start and seeds: Every seed deterministically varies the central Minehead offset, elliptical Praetorian patrol radii (`rx`, `ry`), spawn angle (`theta in [68 deg, 112 deg]` behind the Minehead), patrol direction (CW or CCW), all four basalt cover pillar positions/sizes, all five Aquarq rock pocket positions/orientations (`aquarq_4` alternating West/East), robot start pose, and cavern shaft lighting azimuth.
  - Development & timeout calibration: seeds `0..7` (never reported in `task.json`).
  - Training / tuning pool: seeds `20..99`.
  - Declared evaluation set (`task.json`): 16 seeds `100..115` (`64` trials across 4 conditions).
  - Held-out unseen test set: 16 seeds `200..215` (evaluated with `win`, kept out of `task.json` so `check_task.py` reports them on their own line).
- Your own policy: Add a function `def my_policy(env): ...` in `policies/plans.py` calling `env.visible_glyphid_state()`, `env.render_camera("main_cam" | "wrist_cam")`, and the shared skill methods (`env.drive_to`, `env.extract_aquarq`, `env.deposit_aquarq`, `env.press_launch_button`, `env.wait_seconds`) or `step_control()`, then test it without modifying `results/trials.csv` via:
  ```bash
  python skills/game2sim/scripts/run_trials.py tasks/deep-rock-galactic-aquarq-extraction --try my_policy --seeds 100
  ```
  For external LLM/VLM tool-calling agents, import `AquarqAgentInterface` / `TOOL_SCHEMAS` from `env/agent.py` or run the built-in stdlib JSON HTTP server (`env.agent.serve_http`).
- What is simplified:
  - The planar wheeled rover uses damped slide/hinge joints and cannot tip over or slip on uneven gravel.
  - Aquarq crystals and basalt rock sockets are rigid bodies that do not shatter, crumble, or require voxel digging.
  - The Glyphid Praetorian follows a velocity-controlled elliptical patrol without leg-ground locomotion physics or acid projectiles; its threat zone is evaluated geometrically with exact 2D line-of-sight occlusion against basalt pillars and the Minehead chassis.
  - Decorative crimson cavern crystals, patrol floor dashes, chute LEDs, floodlights, and the floor perception cone overlay are visual-only (`contype="0" conaffinity="0"`).
  - All object manipulation (grasping 36 mm crystal necks, pulling out of basalt pockets, carrying under the 25% speed penalty, placing into the raised hopper, ballistically hurling in `shortcut`, and depressing the spring-loaded Launch Button) is 100% pure MuJoCo rigid-body contact and friction — zero welds, zero gluing, zero teleportation.

## Run it

```bash
pip install --no-cache-dir -r tasks/deep-rock-galactic-aquarq-extraction/env/requirements.txt
python -S -m unittest discover -s tasks/deep-rock-galactic-aquarq-extraction/tests -t tasks/deep-rock-galactic-aquarq-extraction
python skills/game2sim/scripts/scan_layouts.py tasks/deep-rock-galactic-aquarq-extraction --seeds 0-215
python skills/game2sim/scripts/run_trials.py tasks/deep-rock-galactic-aquarq-extraction --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/deep-rock-galactic-aquarq-extraction --try hurl_aquarq_from_afar --off aquarq_thrown --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/deep-rock-galactic-aquarq-extraction --replay --endings --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/deep-rock-galactic-aquarq-extraction --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `patrol_aware_extract` | 16/16 | 0 | 255.97 | 125 | 100 |
| Losing plan | `direct_extract` | 0/16 | 0 | 24.89 | 21.88 | 15.75 |
| Losing plan, tested rule off | `direct_extract` | 16/16 | 0 | 131.91 | 125 | 100 |
| Shortcut | `hurl_aquarq_from_afar` | 0/16 | 0 | 256.98 | 0 | 0 |
| Winning plan, new seeds | `patrol_aware_extract` | 16/16 | 0 | 256.06 | 125 | 100 |
<!-- /results -->

- Shortcut rule-off check (`--try hurl_aquarq_from_afar --off aquarq_thrown --seeds 100`): verified to physically land hurled Aquarqs over the 0.36 m hopper collar and score `125 XP` (`completed = True`, `benchmark_score = 100.0`, `247.8 s`, `minehead_launched`) when `aquarq_thrown` is switched off, vs. `0 XP` (`completed = False`, `aquarq_thrown` × 5) when the guard is active.
- Videos & recordings: [Winning trial — Panda, seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/deep-rock-galactic-aquarq-extraction-v1/win.mp4) · [Losing trial — Panda, seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/deep-rock-galactic-aquarq-extraction-v1/lose.mp4) · [20 Hz state recordings — Panda, seeds 100–115 + lose seed 100](https://github.com/yisuanwang/Game2Sim/releases/download/deep-rock-galactic-aquarq-extraction-v1/recordings.zip)
- Robot 2 (UR5e + Wonik Allegro) & v2 live EGL review stills ([`v2-deep-rock-galactic-aquarq-extraction`](https://github.com/yisuanwang/Game2Sim/releases/tag/v2-deep-rock-galactic-aquarq-extraction)): [Winning trial — UR5e + Allegro](https://github.com/yisuanwang/Game2Sim/releases/download/v2-deep-rock-galactic-aquarq-extraction/win_ur5e_allegro.mp4) · [Recordings — UR5e + Allegro](https://github.com/yisuanwang/Game2Sim/releases/download/v2-deep-rock-galactic-aquarq-extraction/recordings_ur5e_allegro.zip) · [Whole scene](https://github.com/yisuanwang/Game2Sim/releases/download/v2-deep-rock-galactic-aquarq-extraction/scene.png) · [Close-up](https://github.com/yisuanwang/Game2Sim/releases/download/v2-deep-rock-galactic-aquarq-extraction/closeup.png) · [Robot 1 at work](https://github.com/yisuanwang/Game2Sim/releases/download/v2-deep-rock-galactic-aquarq-extraction/robot1_work.png) · [Robot 2 at work](https://github.com/yisuanwang/Game2Sim/releases/download/v2-deep-rock-galactic-aquarq-extraction/robot2_work.png) · [Model view](https://github.com/yisuanwang/Game2Sim/releases/download/v2-deep-rock-galactic-aquarq-extraction/model_view.png)
- Robot 3 (Stanford TidyBot, [`v3-deep-rock-galactic-aquarq-extraction`](https://github.com/yisuanwang/Game2Sim/releases/tag/v3-deep-rock-galactic-aquarq-extraction)): [Winning trial — Stanford TidyBot](https://github.com/yisuanwang/Game2Sim/releases/download/v3-deep-rock-galactic-aquarq-extraction/win_tidybot.mp4) · [Recordings — Stanford TidyBot](https://github.com/yisuanwang/Game2Sim/releases/download/v3-deep-rock-galactic-aquarq-extraction/recordings_tidybot.zip) · [Robot 3 at work](https://github.com/yisuanwang/Game2Sim/releases/download/v3-deep-rock-galactic-aquarq-extraction/robot3_work.png)
- What was checked in the original game, and what only in simulation:
  - Checked in simulation only: all 80 trials (64 declared across seeds `100..115` + 16 unseen `win` trials across seeds `200..215`), deterministic replay (`--replay --endings --seeds 100-102`), shortcut rule-off ablation (`--off aquarq_thrown`), `nothing` baseline, 216-seed layout invariant scan, and 60 s idle stability test.
  - Not tested: playing the winning/losing plans inside the original *Deep Rock Galactic* client, training or evaluating a learned/VLM policy, or deploying onto a physical Franka Emika Panda rover.
- Checks that do not pass or do not apply, and why: None — all three checks pass strictly (`--strict`).

## Work record

- Human hours: ~1.0 h specification, visual review, and verification oversight
- What an AI assistant did, and who verified it: Implemented rules, physical event detectors, procedural Hoxxes IV cavern generator, MuJoCo 4.2.0 scene & pure-physics controller, plans, unit tests, visual polish, and media scripts; every rule, asset license/checksum, preview render, unit test, layout scan, and trial check was verified programmatically and visually by Junhao Chen's automated pipeline.
- Attempts that failed, and what fixed them: See [NOTES.md](NOTES.md#failed-and-why) for all 8 measured issues and fixes (initial 216-seed layout geometry, Launch Button resting sag on `stiffness=42`, diagonal `chute_4` lip clip, static lane-wait stall vs. time-indexed trajectory prediction, outer corridor `aquarq_4` pocket/cone clearance, `aquarq_4` inward backup grazing `2.25 m` cone on dev seeds 1/2/6/7, ballistic throw standoff + lighting exposure wash-out, and detour-guarded carried pillar clearance padding).
- Help from the core team: None
- Known limits: Reference plans read layout coordinates to verify physical solvability across seeds (while external policies use strictly player-visible observations in `env/agent.py`); no comparison runs were recorded inside the commercial *Deep Rock Galactic* game; real-world robot dynamics (wheel slip, rough cavern gravel, voxel terrain) are simplified.
