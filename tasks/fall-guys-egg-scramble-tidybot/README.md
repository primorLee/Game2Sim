# Fall Guys: Egg Scramble — Head-to-Head Recessed Nest Collection (Stanford TidyBot)

A **Stanford TidyBot** (native holonomic mobile base + **Kinova Gen3 7-DOF arm** + **Robotiq 2F-85 2-finger parallel gripper**) mobile manipulator competes in real time against an autonomous physical Rival Red Raider robot inside the exact same *Fall Guys: Egg Scramble* stadium arena as [`tasks/fall-guys-egg-scramble`](../fall-guys-egg-scramble) (Franka Emika Panda) and [`tasks/fall-guys-egg-scramble-ur5e-allegro`](../fall-guys-egg-scramble-ur5e-allegro) (Universal Robots UR5e + Wonik Allegro 16-DOF dexterous hand). All three robots share the identical arena, procedural seeds, 1-point White Eggs (`7`), 5-point Golden Eggs (`2`, `17 pts` total), recessed Blue/Red nests, Rival Red Raider, rules, scoring, and policies (`policies/plans.py`), swapping only the robot MJCF, actuators, inverse kinematics (using `mj_fwdPosition` and shortest-branch continuous-joint unwrapping), and strict bilateral silicone-pad contact grasp (`tb_left_pad` and `tb_right_pad`, zero welds/gluing/teleportation).

![Fall Guys Egg Scramble broadcast overview from main_cam (Stanford TidyBot)](results/preview.png)

![Stanford TidyBot Kinova Gen3 wrist_cam approaching a Golden Egg](results/wrist.png)

## Task

- Task ID: `fall-guys-egg-scramble-tidybot` (Robot 3 counterpart to [`fall-guys-egg-scramble`](../fall-guys-egg-scramble) and [`fall-guys-egg-scramble-ur5e-allegro`](../fall-guys-egg-scramble-ur5e-allegro))
- Proposal: [#143](https://github.com/primorLee/Game2Sim/issues/143)
- Authors, three at most, and what each one did:
  - Junhao Chen — game rule extraction, MuJoCo 4.2.0 stadium & pure-physics Rival/TidyBot runtime, bilateral Robotiq 2F-85 grasp & Kinova Gen3 catapult mechanics, procedural layout generator & 216-seed invariant scanner, reference plans, unit tests, trial verification, and live EGL media rendering
- Others who helped: None
- Ability: Awareness of others
- Decision being tested: Reading the visible Rival Red Raider's position to contest high-value 5-point Golden Eggs first and yield/route around the Rival (`win`) instead of ignoring the Rival and naively sweeping nearby 1-point White Eggs while the Rival secures both Golden Eggs (`lose`).
- Scored sub-goals per winning trial: `>= 5` (every declared winning trial on seeds `100..115` achieves `6–7` scored Blue Nest egg deposits `egg_scored_blue` including both Golden Eggs plus `1` Blue Nest score-lock buzzer press `nest_buzzer_pressed`, totaling `7–8` scored sub-goals with `0` timeouts).
- Kinds of physical action (excluding grasping and placing): `3` non-pick-and-place actions per winning trial — **driving** (holonomic wheeled A* pathing around foam bumper pylons and loose pit eggs), **dynamic Rival-avoidance yielding** (reactive lateral dodging and route replanning around the moving Rival Red Raider to avoid carrier bump-drop fumbles, logged as `rival_avoided`), and **pressing** (physically depressing the spring-loaded Blue Nest Score-Lock Buzzer `>= 28 mm` to lock the round tally). (Egg grasping and rim-over placement are excluded from this count.)
- Changes to the rules of the game: Identical to [`fall-guys-egg-scramble`](../fall-guys-egg-scramble) and [`fall-guys-egg-scramble-ur5e-allegro`](../fall-guys-egg-scramble-ur5e-allegro) — keeps exact `1 pt` White / `5 pt` Golden scoring and unscaled `120 s` (`2:00`, `\lambda = 1.00`) round clock; scales to 2 head-to-head teams (`7` white + `2` gold) with one autonomous physical Rival Red Raider and adds a physical nest score-lock buzzer; leaves out stealing already-nested eggs, jumping/diving, and 30-player crowd collisions. See [RULES.md](RULES.md).

## Environment

- Simulator and version, hardware, dependencies: MuJoCo `4.2.0` (`numpy>=1.26,<3`, `pillow>=10.0`), Python `3.12` (pure-stdlib unit tests run on Python `3.9+` with `-S`). Runs headlessly on CPU (`~3.8–5.0 s` wall time per trial on 1 core); MuJoCo EGL live rendering used for both policy cameras and offline preview stills/videos.
- Robot: wheeled base, gripper, 1 in total. Real **Stanford TidyBot** (holonomic wheeled base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 2-finger parallel gripper, `google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, MIT License).
- What the policy sees:
  - **External / VLM policies** (`env/agent.py`): strictly player-visible observations (`render_camera("main_cam")` and `render_camera("wrist_cam")` from the live MuJoCo EGL renderer, match clock, Blue vs Red scores & egg counts, robot base odometry, 7 Kinova Gen3 arm joint angles, Robotiq 2F-85 pad aperture, and visible Rival Red Raider position & heading — zero hidden seeds, zero secret grasp booleans).
  - **Reference plans** (`policies/plans.py`): byte-for-byte identical to `fall-guys-egg-scramble` and `fall-guys-egg-scramble-ur5e-allegro`, calling `env.available_pit_eggs()` and `env.rival_xy()` through shared skills.
- What the policy controls:
  - Low-level (`step_control`, `100 Hz` control / `500 Hz` physics at `dt = 0.002 s`): base velocity `(vx, vy, vw)` in `m/s` and `rad/s`, 7 Kinova Gen3 arm joint position targets (`rad`), and 1 Robotiq 2F-85 4-bar linkage tendon actuator (`[0, 255]`).
  - High-level tool interface (`env/agent.py` `TOOL_SCHEMAS` and `EggScrambleAgentInterface`): `observe`, `drive_to`, `grasp_egg`, `deposit_egg`, `press_nest_buzzer`, `wait_seconds`.
- Start and seeds: Identical deterministic seed generator (`env/layout.py`) to `fall-guys-egg-scramble` across all seeds (`0..7` dev, `20..99` train, `100..115` declared evaluation set, `200..215` held-out unseen evaluation set).
- Your own policy:
  ```bash
  python skills/game2sim/scripts/run_trials.py tasks/fall-guys-egg-scramble-tidybot --try my_policy --seeds 100
  ```
- What is simplified:
  - Both mobile bases use damped planar slide/hinge joints and cannot tip over or bounce vertically.
  - Eggs and stadium structures are rigid bodies; eggs do not crack or roll out once settled inside a recessed team nest.
  - Opponent competition is represented by one autonomous physical Rival Red Raider rather than two multi-player human squads.
  - All manipulation (bilateral Robotiq 2F-85 silicone-pad pinching, recessed nest release, planar Kinova Gen3 ballistic flings, Rival twin-arm hugging/carrying, and bump-drop collisions) runs purely through MuJoCo contacts and friction — zero weld constraints, zero gluing, zero teleportation.

## Run it

```bash
pip install --no-cache-dir -r tasks/fall-guys-egg-scramble-tidybot/env/requirements.txt
python -S -m unittest discover -s tasks/fall-guys-egg-scramble-tidybot/tests -t tasks/fall-guys-egg-scramble-tidybot
python skills/game2sim/scripts/scan_layouts.py tasks/fall-guys-egg-scramble-tidybot --seeds 0-215
python skills/game2sim/scripts/run_trials.py tasks/fall-guys-egg-scramble-tidybot --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/fall-guys-egg-scramble-tidybot --try fling_eggs_into_nest --off egg_thrown --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/fall-guys-egg-scramble-tidybot --replay --endings --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/fall-guys-egg-scramble-tidybot --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `counter_rival_scramble` | 16/16 | 0 | 67.46 | 14.75 | 86.77 |
| Losing plan | `ignore_rival_scramble` | 0/16 | 0 | 69.7 | 6.56 | 38.6 |
| Losing plan, tested rule off | `ignore_rival_scramble` | 16/16 | 0 | 79.37 | 17 | 100 |
| Shortcut | `fling_eggs_into_nest` | 0/16 | 1 | 78.41 | 0 | 0 |
| Winning plan, new seeds | `counter_rival_scramble` | 16/16 | 1 | 74.11 | 13.81 | 81.25 |
<!-- /results -->

- Shortcut rule-off check (`--try fling_eggs_into_nest --off egg_thrown --seeds 100`): **`completed`, benchmark score `88.24` (`15.0 pts`, 2 Golden + 5 White eggs) in `101.59 s` (`68.63 s` on seed 101), last event `round_qualified`** — proving Check 3 blocks a real, high-scoring physical Kinova Gen3 catapult shortcut.
- Idle baseline (`--try nothing --seeds 100`): **`not completed`, score `0`, `120.0 s`, last event `match_time_expired`**.
- Deterministic replay check (`--replay --endings --seeds 100-102`): **`12/12` trials came out the same** across `win`, `lose`, `lose_rule_off`, and `shortcut`.
- Live MuJoCo EGL pictures & videos ([Release `v3-fall-guys-egg-scramble`](https://github.com/yisuanwang/Game2Sim/releases/tag/v3-fall-guys-egg-scramble) & [Release `v2-fall-guys-egg-scramble`](https://github.com/yisuanwang/Game2Sim/releases/tag/v2-fall-guys-egg-scramble)):
  - Pictures: [Whole scene](https://github.com/yisuanwang/Game2Sim/releases/download/v2-fall-guys-egg-scramble/scene.png) · [Egg close-up](https://github.com/yisuanwang/Game2Sim/releases/download/v2-fall-guys-egg-scramble/closeup.png) · [Robot 1 (Franka Panda) at work](https://github.com/yisuanwang/Game2Sim/releases/download/v2-fall-guys-egg-scramble/robot1_work.png) · [Robot 2 (UR5e + Allegro) at work](https://github.com/yisuanwang/Game2Sim/releases/download/v2-fall-guys-egg-scramble/robot2_work.png) · [Robot 3 (Stanford TidyBot) at work](https://github.com/yisuanwang/Game2Sim/releases/download/v3-fall-guys-egg-scramble/robot3_work.png) · [Model view (`main_cam` + `wrist_cam`)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-fall-guys-egg-scramble/model_view.png)
  - Videos & recordings: [Robot 3 winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v3-fall-guys-egg-scramble/win_tidybot.mp4) · [Robot 3 20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/v3-fall-guys-egg-scramble/recordings_tidybot.zip) · [Robot 1 (Franka Panda)](../fall-guys-egg-scramble) · [Robot 2 (UR5e + Allegro)](../fall-guys-egg-scramble-ur5e-allegro)
- What was checked in the original game, and what only in simulation:
  - Checked in simulation only: all 80 trials (64 declared across seeds `100..115` + 16 unseen `win` trials across seeds `200..215`), deterministic replay (`--replay --endings --seeds 100-102`), shortcut rule-off ablation (`--try fling_eggs_into_nest --off egg_thrown`), idle baseline (`--try nothing`), and 216-seed layout invariant scan.
  - Not tested: running the plans inside the commercial *Fall Guys* client, training a learned/VLM policy, or deploying onto a physical Stanford TidyBot robot.
- Checks that do not pass or do not apply, and why: None — all three checks pass strictly (`--strict`).

## Work record

- Human hours: ~1.0 h Stanford TidyBot kinematics audit, visual review, and 3-robot verification oversight
- What an AI assistant did, and who verified it: Ported the verified arena to Stanford TidyBot (holonomic base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 2-finger parallel gripper), implemented `mj_fwdPosition` IK with continuous-joint shortest-branch unwrapping and strict bilateral silicone-pad contact detection, fixed catapult launch zone distance and fallen-egg pad clearance, ran all unit tests, layout scans, 80 trials, live EGL media capture, and updated the honest 10-question self-audit (`NOTES.md`); every image, video, rule, asset license, and strict check was verified programmatically and visually.
- Attempts that failed, and what fixed them: See [NOTES.md](NOTES.md#failed-and-why) (Robotiq pad-opening axis & palm-down `Q_HOME`/`Q_CARRY`, removing protruding stripes & widening `wrist_cam`, adjusting ballistic launch point to `-1.45 m`, and fallen-egg `z_off = +0.012 m`).
- Help from the core team: None
- Known limits: Reference plans read arena pit egg positions and Rival position to verify solvability (external policies use strictly player-visible observations in `env/agent.py`); no comparison runs were played inside the commercial *Fall Guys* client; planar wheeled dynamics simplify wheel slip and tipping; visual realism limits are honestly cataloged in [NOTES.md](NOTES.md#self-audit-10-questions-per-skillsgame2simreferencesreviewmd).
