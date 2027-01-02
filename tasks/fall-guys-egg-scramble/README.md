# Fall Guys: Egg Scramble — Head-to-Head Recessed Nest Collection

A wheeled Franka Emika Panda mobile manipulator competes in real time against an autonomous physical Rival Red Raider robot inside a *Fall Guys: Egg Scramble* stadium arena to gather regular 1-point White Eggs (`7`) and gleaming 5-point Golden Eggs (`2`, `17 pts` total) from the central pit into its recessed West Blue Team Nest before the official 2-minute (`120 s`) match clock expires, then presses the spring-loaded Blue Nest Score-Lock Buzzer to finalize the tally. The task tests **awareness of others** under pure MuJoCo contact physics: reading the Rival's visible position to contest 5-point Golden Eggs first and route cleanly around the moving Rival (`counter_rival_scramble`) qualifies every round with `6–7` Blue eggs (`10–15 pts`), whereas ignoring the Rival and naively grabbing nearest 1-point White Eggs (`ignore_rival_scramble`) lets the Rival sweep both Golden Eggs (`10+ pts`) and lose every round.

![Fall Guys Egg Scramble broadcast overview from main_cam](results/preview.png)

![Franka Panda wrist camera approaching a Golden Egg](results/wrist.png)

## Task

- Task ID: `fall-guys-egg-scramble` (Robot 1; see Robot 2 [`fall-guys-egg-scramble-ur5e-allegro`](../fall-guys-egg-scramble-ur5e-allegro) and Robot 3 [`fall-guys-egg-scramble-tidybot`](../fall-guys-egg-scramble-tidybot))
- Proposal: [#143](https://github.com/primorLee/Game2Sim/issues/143)
- Authors, three at most, and what each one did:
  - Junhao Chen — game rule extraction, MuJoCo 4.2.0 stadium & pure-physics Rival/Panda runtime, procedural layout generator & 216-seed invariant scanner, reference plans, unit tests, trial verification, and video rendering
- Others who helped: None
- Ability: Awareness of others
- Decision being tested: Reading the visible Rival Red Raider's position to contest high-value 5-point Golden Eggs first and yield/route around the Rival (`win`) instead of ignoring the Rival and naively sweeping nearby 1-point White Eggs while the Rival secures both Golden Eggs (`lose`).
- Scored sub-goals per winning trial: `>= 5` (every declared winning trial on seeds `100..115` achieves `6–7` scored Blue Nest egg deposits `egg_scored_blue` including both Golden Eggs plus `1` Blue Nest score-lock buzzer press `nest_buzzer_pressed`, totaling `7–8` scored sub-goals; across all 16 held-out unseen seeds `200..215`, every trial achieves `5–8` scored sub-goals with `0` timeouts).
- Kinds of physical action (excluding grasping and placing): `3` non-pick-and-place actions per winning trial — **driving** (wheeled A* pathing around foam bumper pylons and loose pit eggs), **dynamic Rival-avoidance yielding** (reactive lateral dodging and route replanning around the moving Rival Red Raider, logged as `rival_avoided`), and **pressing** (physically depressing the spring-loaded Blue Nest Score-Lock Buzzer `>= 28 mm`). (Parallel-jaw egg grasping and rim-over placement are excluded from this count.)
- Changes to the rules of the game: Keeps the exact `1 pt` White Egg / `5 pt` Golden Egg scoring and unscaled `120 s` (`2:00`, `\lambda = 1.00`) round clock; scales from 3 teams (`43` white + `3` gold) to 2 head-to-head teams (`7` white + `2` gold, so `2 * 5 > 7 * 1`) with one autonomous physical Rival Red Raider and adds a physical nest score-lock buzzer; leaves out stealing already-nested eggs, jumping/diving, and 30-player crowd collisions. See [RULES.md](RULES.md).

## Environment

- Simulator and version, hardware, dependencies: MuJoCo `4.2.0` (`numpy>=1.26,<3`, `pillow>=10.0`), Python `3.12` (pure-stdlib unit tests run on Python `3.9+` with `-S`). Runs headlessly on CPU (`~3.2–4.0 s` wall time per trial on 1 core); EGL GPU rendering used only for offline preview stills and videos.
- Robot: wheeled base, gripper, 1 in total. Real Franka Emika Panda 7-DOF arm and parallel-jaw gripper (`google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0) mounted on a `0.48 m × 0.48 m` wheeled mobile rover base (matches `catalog.csv` for `fall-guys`: `wheeled`, `gripper`, `1`).
- What the policy sees:
  - **External / VLM policies** (`env/agent.py`): strictly player-visible observations (`render_camera("main_cam")` and `render_camera("wrist_cam")`, match clock, Blue vs Red scores & egg counts, robot base odometry, arm joint angles, gripper opening, and the visible Rival Red Raider's position & heading — zero hidden seeds, zero secret grasp booleans).
  - **Reference plans** (`policies/plans.py`): call `env.available_pit_eggs()` and `env.rival_xy()` to demonstrate physical solvability across all layouts using shared skills.
- What the policy controls:
  - Low-level (`step_control`, `100 Hz` control / `500 Hz` physics at `dt = 0.002 s`): base velocity `(vx, vy, vw)` in `m/s` and `rad/s`, 7 Panda arm joint position targets (`rad`), and gripper opening (`0.00..0.04 m`).
  - High-level tool interface (`env/agent.py` `TOOL_SCHEMAS` and `EggScrambleAgentInterface`): `observe`, `drive_to`, `grasp_egg`, `deposit_egg`, `press_nest_buzzer`, `wait_seconds`.
- Start and seeds: Every seed deterministically varies all 9 egg positions & orientations (`2` Golden Eggs in opposite North/South wings `>= 2.20 m` apart + `7` White Eggs with `>= 0.58 m` minimum spacing), both foam bumper pylon positions, both robots' start poses, and studio sun azimuth.
  - Development & calibration: seeds `0..7` (never reported in `task.json`).
  - Training / tuning pool: seeds `20..99`.
  - Declared evaluation set (`task.json`): 16 seeds `100..115` (`64` trials across 4 conditions).
  - Held-out unseen test set: 16 seeds `200..215` (evaluated with `win`, kept out of `task.json` so `check_task.py` reports them on their own line).
- Your own policy: Add a function `def my_policy(env): ...` in `policies/plans.py` using the shared skills (`drive_to`, `grasp_egg`, `deposit_egg`, `press_nest_buzzer`, `wait_seconds`) or `step_control()`, then run it without modifying `results/trials.csv`:
  ```bash
  python skills/game2sim/scripts/run_trials.py tasks/fall-guys-egg-scramble --try my_policy --seeds 100
  ```
  For external LLM/VLM agents, import `EggScrambleAgentInterface` / `TOOL_SCHEMAS` from `env/agent.py` or use `serve_http()` (`GET /tools`, `GET /observe`, `POST /tool`).
- What is simplified:
  - Both mobile bases use damped planar slide/hinge joints and cannot tip over or bounce vertically.
  - Eggs and stadium structures are rigid bodies; eggs do not crack or roll out once settled inside a recessed team nest.
  - Opponent competition is represented by one autonomous physical Rival Red Raider rather than two multi-player human squads.
  - All object manipulation (Panda gripper grasps, recessed nest drops, ballistic flings, Rival twin-arm hugging/lifting/carrying, and robot-to-robot bump-drop collisions) runs purely through MuJoCo contacts and friction — zero weld constraints, zero gluing, zero teleportation.

## Run it

```bash
pip install --no-cache-dir -r tasks/fall-guys-egg-scramble/env/requirements.txt
python -S -m unittest discover -s tasks/fall-guys-egg-scramble/tests -t tasks/fall-guys-egg-scramble
python skills/game2sim/scripts/scan_layouts.py tasks/fall-guys-egg-scramble --seeds 0-215
python skills/game2sim/scripts/run_trials.py tasks/fall-guys-egg-scramble --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/fall-guys-egg-scramble --try fling_eggs_into_nest --off egg_thrown --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/fall-guys-egg-scramble --replay --endings --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/fall-guys-egg-scramble --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `counter_rival_scramble` | 16/16 | 0 | 70.02 | 14.44 | 84.93 |
| Losing plan | `ignore_rival_scramble` | 0/16 | 0 | 61.76 | 6.56 | 38.6 |
| Losing plan, tested rule off | `ignore_rival_scramble` | 16/16 | 0 | 80.77 | 17 | 100 |
| Shortcut | `fling_eggs_into_nest` | 0/16 | 0 | 71.72 | 0 | 0 |
| Winning plan, new seeds | `counter_rival_scramble` | 16/16 | 0 | 72.25 | 13.62 | 80.15 |
<!-- /results -->

- Shortcut rule-off check (`--try fling_eggs_into_nest --off egg_thrown --seeds 100`): **`completed`, benchmark score `82.35` (`14.0 pts`, 2 Golden + 4 White eggs) in `71.48 s`, last event `round_qualified`** — proving Check 3 blocks a real, fast, high-scoring physical shortcut.
- Idle baseline (`--try nothing --seeds 100`): **`not completed`, score `0`, `120.0 s`, last event `match_time_expired`**.
- Deterministic replay check (`--replay --endings --seeds 100-102`): **`12/12` trials came out the same** across `win`, `lose`, `lose_rule_off`, and `shortcut`.
- Videos & live MuJoCo EGL media:
  - Robot 1 (Franka Panda): [Winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/fall-guys-egg-scramble-v1/win.mp4) · [Losing trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/fall-guys-egg-scramble-v1/lose.mp4) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/fall-guys-egg-scramble-v1/recordings.zip)
  - Robot 2 ([UR5e + Wonik Allegro 16-DOF hand](../fall-guys-egg-scramble-ur5e-allegro)) & v2 live EGL pictures ([Release `v2-fall-guys-egg-scramble`](https://github.com/yisuanwang/Game2Sim/releases/tag/v2-fall-guys-egg-scramble)): [Whole scene](https://github.com/yisuanwang/Game2Sim/releases/download/v2-fall-guys-egg-scramble/scene.png) · [Egg close-up](https://github.com/yisuanwang/Game2Sim/releases/download/v2-fall-guys-egg-scramble/closeup.png) · [Robot 1 at work](https://github.com/yisuanwang/Game2Sim/releases/download/v2-fall-guys-egg-scramble/robot1_work.png) · [Robot 2 at work](https://github.com/yisuanwang/Game2Sim/releases/download/v2-fall-guys-egg-scramble/robot2_work.png) · [Model view](https://github.com/yisuanwang/Game2Sim/releases/download/v2-fall-guys-egg-scramble/model_view.png) · [Robot 2 winning trial (seed 100)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-fall-guys-egg-scramble/win_ur5e_allegro.mp4) · [Robot 2 recordings (seeds 100–115)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-fall-guys-egg-scramble/recordings_ur5e_allegro.zip)
  - Robot 3 ([Stanford TidyBot: Kinova Gen3 + Robotiq 2F-85](../fall-guys-egg-scramble-tidybot), [Release `v3-fall-guys-egg-scramble`](https://github.com/yisuanwang/Game2Sim/releases/tag/v3-fall-guys-egg-scramble)): [Robot 3 at work](https://github.com/yisuanwang/Game2Sim/releases/download/v3-fall-guys-egg-scramble/robot3_work.png) · [Robot 3 winning trial (seed 100)](https://github.com/yisuanwang/Game2Sim/releases/download/v3-fall-guys-egg-scramble/win_tidybot.mp4) · [Robot 3 recordings (seeds 100–115)](https://github.com/yisuanwang/Game2Sim/releases/download/v3-fall-guys-egg-scramble/recordings_tidybot.zip)
- What was checked in the original game, and what only in simulation:
  - Checked in simulation only: all 80 trials (64 declared across seeds `100..115` + 16 unseen `win` trials across seeds `200..215`), deterministic replay (`--replay --endings --seeds 100-102`), shortcut rule-off ablation (`--try fling_eggs_into_nest --off egg_thrown`), idle baseline (`--try nothing`), 216-seed layout invariant scan, and 60 s idle stability test.
  - Not tested: running the plans inside the commercial *Fall Guys* client, training a learned/VLM policy, or deploying onto a physical Franka Panda rover.
- Checks that do not pass or do not apply, and why: None — all three checks pass strictly (`--strict`).

## Work record

- Human hours: ~1.0 h specification, visual review, and verification oversight
- What an AI assistant did, and who verified it: Implemented rules, detectors, procedural layout generator, MuJoCo 4.2.0 arena & pure-physics Rival/Panda runtime, shared-skill plans, unit tests, visual polish, and media scripts; every rule, asset license, preview render, unit test, layout scan, and strict trial check was verified programmatically and visually.
- Attempts that failed, and what fixed them: See [NOTES.md](NOTES.md#failed-and-why) for all 10 measured issues and fixes (Blue Nest stand clearance, studio exposure balance, egg crown overhang removal, Rival rim-snag fix during retraction, base coasting brake + IK settling, Rival front-hook form-closure clearance, planar catapult fling tuning, bump-drop grace timer, Rival transit lift above `27 mm` gravity droop, and yielding contested 1-pt end-game eggs to the buzzer staging area).
- Help from the core team: None
- Known limits: Reference plans read arena pit egg positions and Rival position to verify solvability (while external policies use strictly player-visible observations in `env/agent.py`); no comparison runs were played inside the commercial *Fall Guys* client; planar wheeled dynamics simplify wheel slip and tipping.
