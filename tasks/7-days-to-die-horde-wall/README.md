# 7 Days to Die: Reinforce Five Perimeter Wall Bays Before the 22:00 Blood Moon

A mobile Franka Emika Panda manipulator must reinforce all five breached timber perimeter wall bays around a survivor outpost courtyard before the Day-7 22:00 Blood Moon deadline expires. Each bay requires two sequential physical actions — grasping and seating a reinforcement panel cleanly inside the recessed bay slot (`+100 XP`) and swinging the bay's hinged iron locking latch past `45 deg` (`+100 XP`, plus `+200 XP` perimeter seal bonus = `1200 XP` max). The task tests **time pressure** under pure contact physics: fast timber panels from the nearby courtyard staging rack seal all five bays before 22:00, whereas fetching heavier Forged-Steel armor plates from the rear Forge Shed over-engineers individual bays and leaves the perimeter breached at 22:00.

![Survivor outpost overview from main_cam](results/preview.png)

![Panda wrist camera approaching bay breach](results/wrist.png)

## Task

- Task ID: `7-days-to-die-horde-wall`
- Companion robots:
  - Robot 2: [7-days-to-die-horde-wall-ur5e-allegro](../7-days-to-die-horde-wall-ur5e-allegro/) (wheeled Universal Robots UR5e + Wonik Allegro 16-DOF 4-finger dexterous hand)
  - Robot 3: [7-days-to-die-horde-wall-tidybot](../7-days-to-die-horde-wall-tidybot/) (Stanford TidyBot: holonomic mobile base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 parallel gripper)
- Proposal: [#141](https://github.com/primorLee/Game2Sim/issues/141)
- Authors, three at most, and what each one did:
  - Junhao Chen — game rule extraction, MuJoCo 4.2.0 scene & pure-physics robot controller, procedural layout generator & invariant scanner, plans, unit tests, trial verification, and video rendering
- Others who helped: None
- Ability: Time pressure
- Decision being tested: Choosing quick, adequate Reinforced Timber panels from the near courtyard staging rack to beat the 22:00 Blood Moon deadline (`win`) instead of walking to the rear Forge Shed to over-fortify with heavy Forged-Steel plates (`lose`).
- Scored sub-goals and kinds of action (without grasping and placing): `11` scored sub-goals per winning trial (`5` `panel_seated` + `5` `bay_fortified` + `1` `perimeter_sealed`) and `2` non-grasp/place physical action kinds: (1) obstacle-aware mobile base navigation across the cluttered courtyard (`drive_to`) and (2) rotational actuation of hinged iron wall locking crossbars past `45 deg` (`throw_latch`).
- Changes to the rules of the game: Keeps the 22:00 Day-7 Blood Moon deadline (scaled by $\lambda = 1.60$ from 30 in-game minutes `75.0 s` to `120.0 s`) and `200 XP` per fortified bay; replaces hammer button-press upgrades with four physical manipulation actions (`drive`, `grasp_and_carry`, `insert_panel`, `throw_latch`); leaves out zombie combat, crafting menus, and multi-story structural collapse. See [RULES.md](RULES.md).

## Environment

- Simulator and version, hardware, dependencies: MuJoCo `4.2.0` (`numpy>=1.26,<3`, `pillow>=10.0`), Python `3.12` (pure-stdlib unit tests run on Python `3.9` and `3.13` with `-S`). Runs headlessly on CPU (`~3.8 s` wall time per `win` trial, `~4.6 s` per `lose` trial, `~7.5 s` per `lose_rule_off` trial on 1 core); EGL GPU rendering used only for offline preview stills and videos.
- Robot: wheeled base, gripper, 1 in total. Real Franka Emika Panda 7-DOF arm and parallel-jaw hand (`google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0, `±87/±12 Nm` joint torques, `±100 N` gripper tendon, `r_max = 0.792 m`, `grip_gap = 0..0.080 m`) mounted on a `0.50 m × 0.50 m` planar wheeled rover base (matches `catalog.csv` for `7-days-to-die`: `wheeled`, `gripper`, `1`).
- What the policy sees:
  - **External / VLM policies** (`env/agent.py`): strictly player-visible observations (`render_camera("main_cam")` and `render_camera("wrist_cam")`, in-game Day-7 clock, remaining time, current XP score, base odometry, arm joint angles, gripper opening, visible bay breach/seated/fortified status, and visible material rack status — zero hidden ground-truth poses, zero seed, zero grasp-contact cheat flags).
  - **Reference plans** (`policies/plans.py`): may read `env.layout` waypoints to demonstrate that every layout is solvable with shared skills, not that every pose is inferred from pixels.
- What the policy controls:
  - Low-level (`step_control`, `100 Hz` control / `500 Hz` physics at `dt = 0.002 s`): base velocity `(vx, vy, vw)` in `m/s` and `rad/s`, 7 Panda arm joint position targets (`rad`), and gripper finger opening (`0.00..0.04 m`).
  - High-level tool interface (`env/agent.py` `TOOL_SCHEMAS` and `HordeWallAgentInterface`): `drive_to_zone`, `grasp_panel`, `insert_panel`, `throw_latch`, `wait`, `get_observation`.
- Start and seeds: Every seed deterministically shifts all 5 perimeter bay positions (3 North, 2 East), the Forge Shed doorway width (`1.90–2.34 m`), the Forge Shed rack aisle (`1.49–1.76 m`), the Near Timber Staging Rack coordinates, both courtyard obstacle crates, the robot's start pose, and dusk lighting tint.
  - Development & deadline calibration: seeds `0..7` (never reported in `task.json`).
  - Training / tuning pool: seeds `20..99`.
  - Declared evaluation set (`task.json`): 16 seeds `100..115` (`64` trials across 4 conditions).
  - Held-out unseen test set: 16 seeds `200..215` (evaluated with `win`, kept out of `task.json` so `check_task.py` reports them on their own line).
- Your own policy: Add a function `def my_policy(env): ...` in `policies/plans.py` calling only the public observation method `env.public_observation()` (and `env.render_camera("main_cam" | "wrist_cam")`) plus the shared skill methods (`env.drive_to`, `env.grasp_panel`, `env.insert_panel`, `env.throw_latch`, `env.wait_seconds`) or `step_control()`, then test it without modifying `results/trials.csv` via:
  ```bash
  python skills/game2sim/scripts/run_trials.py tasks/7-days-to-die-horde-wall --try my_policy --seeds 100
  ```
  For external LLM/VLM tool-calling agents, import `HordeWallAgentInterface` / `TOOL_SCHEMAS` from `env/agent.py` or start the built-in stdlib JSON HTTP bridge (`python -m env.agent --seed 100 --port 8765`).
- What is simplified:
  - The planar mobile base uses damped slide/hinge joints and cannot tip over or skid on wet concrete.
  - Reinforcement panels and wooden palisades are rigid bodies that do not splinter, burn, or deform under impact.
  - No zombie agents spawn before 22:00; the Blood Moon horde arrival is represented by the hard `22:00` deadline (`blood_moon_deadline`).
  - Exterior defensive stakes, storm lanterns, forge embers, and bay status LEDs are visual-only (`contype="0" conaffinity="0"`).
  - All object motion (picking up panels, carrying upright, seating into recessed bay slots, swinging hinged iron latches) is 100% pure MuJoCo contact and friction — zero weld constraints, zero gluing, zero teleportation.

## Run it

```bash
pip install --no-cache-dir -r tasks/7-days-to-die-horde-wall/env/requirements.txt
python -S -m unittest discover -s tasks/7-days-to-die-horde-wall/tests -t tasks/7-days-to-die-horde-wall
python skills/game2sim/scripts/scan_layouts.py tasks/7-days-to-die-horde-wall --seeds 0-159
python skills/game2sim/scripts/run_trials.py tasks/7-days-to-die-horde-wall --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/7-days-to-die-horde-wall --try shortcut --off bay_latch_enforcement --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/7-days-to-die-horde-wall --replay --endings --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/7-days-to-die-horde-wall --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 92.67 | 1200 | 100 |
| Losing plan | `lose` | 0/16 | 16 | 120 | 531.25 | 44.27 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 192.25 | 1200 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 120 | 500 | 41.67 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 92.04 | 1200 | 100 |
<!-- /results -->

- Videos (Robot 1 — Franka Panda, `7-days-to-die-horde-wall-v1`): [Winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/7-days-to-die-horde-wall-v1/win.mp4) · [Losing trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/7-days-to-die-horde-wall-v1/lose.mp4) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/7-days-to-die-horde-wall-v1/recordings.zip)
- Companion Robot 2 & v2 live MuJoCo EGL stills (`v2-7-days-to-die-horde-wall`): [Winning trial — UR5e + Allegro seed 100](https://github.com/yisuanwang/Game2Sim/releases/download/v2-7-days-to-die-horde-wall/win_ur5e_allegro.mp4) · [Robot 2 20 Hz recordings (seeds 100–115)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-7-days-to-die-horde-wall/recordings_ur5e_allegro.zip) · [v2 review stills](https://github.com/yisuanwang/Game2Sim/releases/tag/v2-7-days-to-die-horde-wall)
- Companion Robot 3 (`v3-7-days-to-die-horde-wall`): [Winning trial — Stanford TidyBot seed 100](https://github.com/yisuanwang/Game2Sim/releases/download/v3-7-days-to-die-horde-wall/win_tidybot.mp4) · [Robot 3 20 Hz recordings (seeds 100–115)](https://github.com/yisuanwang/Game2Sim/releases/download/v3-7-days-to-die-horde-wall/recordings_tidybot.zip) · [Robot 3 working still](https://github.com/yisuanwang/Game2Sim/releases/download/v3-7-days-to-die-horde-wall/robot3_work.png)
- What was checked in the original game, and what only in simulation:
  - Checked in simulation only: all 80 trials (64 declared across seeds `100..115` + 16 unseen `win` trials across seeds `200..215`), deterministic replay, shortcut rule-off ablation (`bay_latch_enforcement`), 216-seed layout invariant scan, and 60 s idle stability test.
  - Not tested: playing the winning/losing plans inside the original *7 Days to Die* client, training or evaluating a learned/VLM policy, or deploying onto a physical Franka Panda rover.
- Checks that do not pass or do not apply, and why: None — all three checks pass strictly (`--strict`).

## Work record

- Human hours: ~1.0 h specification, visual review, and verification oversight
- What an AI assistant did, and who verified it: Implemented rules, detectors, procedural layout generator, MuJoCo 4.2.0 scene & pure-physics controller, plans, unit tests, visual polish, and media scripts; every rule, asset license/checksum, preview render, unit test, layout scan, and trial check was verified programmatically and visually by Junhao Chen's automated pipeline.
- Attempts that failed, and what fixed them: See [NOTES.md](NOTES.md#failed-and-why) for all 7 measured issues and fixes (obstacle overlap on seed 4, bay-post snag during diagonal approach, latch post clearance, grasp descent lag, `joint6` `±12 Nm` wrist torque saturation on `1.15 kg` steel insertion, loaded `pre_stand` clearance + corner overshoot on dev seeds 1/5/7, and texture scaling/exposure in early renders).
- Help from the core team: None
- Known limits: Reference plans read layout coordinates to verify physical solvability (while external policies use strictly player-visible observations in `env/agent.py`); no comparison runs were recorded inside the commercial *7 Days to Die* game; real-world robot dynamics (wheel slip, non-rigid wood splintering) are simplified.
