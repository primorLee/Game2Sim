# 7 Days to Die: Reinforce Five Perimeter Wall Bays Before the 22:00 Blood Moon (Stanford TidyBot)

A **Stanford TidyBot** (native Stanford holonomic mobile base + **Kinova Gen3 7-DOF arm** + **Robotiq 2F-85 2-finger parallel gripper**) must reinforce all five breached timber perimeter wall bays around a survivor outpost courtyard before the Day-7 22:00 Blood Moon deadline expires. This folder is the third distinct robot embodiment of [7-days-to-die-horde-wall](../7-days-to-die-horde-wall/) (Robot 1: Franka Emika Panda) and [7-days-to-die-horde-wall-ur5e-allegro](../7-days-to-die-horde-wall-ur5e-allegro/) (Robot 2: UR5e + Wonik Allegro 16-DOF dexterous hand), sharing the exact same compound layout, reinforcement panels, hinged iron latches, seeds, scoring rules, and `120.0 s` deadline under 100% pure MuJoCo contact physics.

Each bay requires physically grasping and seating a reinforcement panel cleanly inside the recessed bay slot (`+100 XP`) via bilateral Robotiq 2F-85 silicone pad contact (`left_con >= 1` and `right_con >= 1`, zero welds) and swinging the bay's hinged iron locking crossbar past `45 deg` (`+100 XP`, plus `+200 XP` perimeter seal bonus = `1200 XP` max). Fast timber panels (`0.65 kg`) from the nearby courtyard staging rack seal all five bays before 22:00 (`win`), whereas fetching heavier Forged-Steel armor plates (`1.15 kg`) from the rear Forge Shed over-engineers individual bays and leaves the perimeter breached at 22:00 (`lose`).

![Survivor outpost overview from main_cam (Stanford TidyBot)](results/preview.png)

![Stanford TidyBot wrist camera aligned over timber_0 handle](results/wrist.png)

## Task

- Task ID: `7-days-to-die-horde-wall-tidybot`
- Companion robots:
  - Robot 1: [7-days-to-die-horde-wall](../7-days-to-die-horde-wall/) (wheeled Franka Emika Panda, 2-finger parallel gripper)
  - Robot 2: [7-days-to-die-horde-wall-ur5e-allegro](../7-days-to-die-horde-wall-ur5e-allegro/) (wheeled Universal Robots UR5e + Wonik Allegro 16-DOF 4-finger dexterous hand)
- Proposal: [#141](https://github.com/primorLee/Game2Sim/issues/141)
- Authors, three at most, and what each one did:
  - Junhao Chen — game rule extraction, MuJoCo 4.2.0 scene & pure-physics Stanford TidyBot (Kinova Gen3 + Robotiq 2F-85) controller, procedural layout generator & invariant scanner, plans, unit tests, trial verification, self-audit, and live MuJoCo EGL media rendering
- Others who helped: None
- Ability: Time pressure
- Decision being tested: Choosing quick, adequate Reinforced Timber panels from the near courtyard staging rack to beat the 22:00 Blood Moon deadline (`win`) instead of walking to the rear Forge Shed to over-fortify with heavy Forged-Steel plates (`lose`).
- Scored sub-goals and kinds of action (without grasping and placing): `11` scored sub-goals per winning trial (`5` `panel_seated` + `5` `bay_fortified` + `1` `perimeter_sealed`) and `2` non-grasp/place physical action kinds: (1) obstacle-aware mobile base navigation across the cluttered courtyard (`drive_to`) and (2) rotational actuation of hinged iron wall locking crossbars past `45 deg` (`throw_latch`).
- Changes to the rules of the game: Keeps the 22:00 Day-7 Blood Moon deadline (scaled by $\lambda = 1.60$ from 30 in-game minutes `75.0 s` to `120.0 s`) and `200 XP` per fortified bay; replaces hammer button-press upgrades with physical mobile navigation, parallel-gripper panel seating, and hinged latch swinging; leaves out zombie combat, crafting menus, and multi-story structural collapse. See [RULES.md](RULES.md).

## Environment

- Simulator and version, hardware, dependencies: MuJoCo `4.2.0` (`numpy>=1.26,<3`, `pillow>=10.0`), Python `3.12` (pure-stdlib unit tests run on Python `3.9` and `3.13` with `-S`). Runs headlessly on CPU (`~15.9 s` wall time per `win` replay on 1 CPU core, no GPU required); single live MuJoCo `4.2.0` EGL renderer (`MUJOCO_GL=egl`) is used for both model observations and offline stills/videos.
- Robot: wheeled base, gripper, 1 in total (`{"base": "wheeled", "hand": "gripper", "robots": 1}`). Real **Stanford TidyBot** (`stanford_tidybot`, `google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, MIT License): native `0.568 m × 0.568 m` (`60 kg`) Stanford holonomic mobile base + **Kinova Gen3 7-DOF arm** (`±105/±52 Nm` joint torques, `r_max = 1.045 m`) + **Robotiq 2F-85 2-finger parallel gripper** (`84.1 mm` open inner pad gap, `tb_fingers_actuator` `forcerange = [-20, 20]` within Robotiq 20–235 N datasheet, silicone pad friction `1.1–1.2`, `condim="4"`).
- What the policy sees:
  - **External / VLM policies** (`env/agent.py`): strictly player-visible observations (`render_camera("main_cam")` and `render_camera("wrist_cam")` from the same live MuJoCo renderer, in-game Day-7 clock, remaining time, current XP score, base odometry, 7-DOF Kinova Gen3 `arm_q`, Robotiq 2F-85 `finger_gap_m`, visible bay breach/seated/fortified LED status, and visible material rack status — zero hidden ground-truth poses, zero seed, zero grasp-contact cheat flags).
  - **Reference plans** (`policies/plans.py`): may read `env.layout` waypoints to demonstrate that every layout is solvable with shared skills, not that every pose is inferred from pixels.
- What the policy controls:
  - Low-level (`step_control`, `100 Hz` control / `500 Hz` physics at `dt = 0.002 s`): base velocity `(vx, vy, vw)` in `m/s` and `rad/s`, 7 Kinova Gen3 arm joint position targets (`rad`), and Robotiq 2F-85 gripper command (`0..255`).
  - High-level tool interface (`env/agent.py` `TOOL_SCHEMAS` and `HordeWallAgentInterface`): `drive_to`, `grasp_panel`, `insert_panel`, `throw_latch`, `wait_seconds`, `observe`.
- Start and seeds: Identical procedural generator (`env/layout.py`) to Robots 1 & 2 — every seed shifts all 5 perimeter bay positions (3 North, 2 East), Forge Shed doorway width (`1.90–2.34 m`), shed rack aisle (`1.49–1.76 m`), Near Timber Staging Rack coordinates, both courtyard obstacle crates, robot start pose, and dusk lighting tint.
  - Development & calibration: seeds `0..7` (excluded from `task.json`).
  - Training / tuning pool: seeds `20..99`.
  - Declared evaluation set (`task.json`): 16 seeds `100..115` (`64` trials across 4 conditions).
  - Held-out unseen test set: 16 seeds `200..215` (evaluated with `win`, kept out of `task.json` so `check_task.py` reports them on their own line).
- Your own policy: Add a function `def my_policy(env): ...` in `policies/plans.py` calling only `env.render_camera("main_cam" | "wrist_cam")` / `HordeWallAgentInterface` public observations plus the shared skill methods (`env.drive_to`, `env.grasp_panel`, `env.insert_panel`, `env.throw_latch`, `env.wait_seconds`) or `step_control()`, then test it without modifying `results/trials.csv` via:
  ```bash
  python skills/game2sim/scripts/run_trials.py tasks/7-days-to-die-horde-wall-tidybot --try my_policy --seeds 100
  ```
- What is simplified:
  - The planar mobile base uses damped slide/hinge joints and cannot tip over or skid on concrete.
  - Reinforcement panels and wooden palisades are rigid bodies that do not splinter, burn, or deform under impact.
  - No zombie agents spawn before 22:00; the Blood Moon horde arrival is represented by the hard `22:00` deadline (`blood_moon_deadline`).
  - Exterior defensive stakes, storm lanterns, forge embers, and bay status LEDs are visual-only (`contype="0" conaffinity="0"`).
  - All object motion (bilateral silicone-pad panel pickup, upright carry, recessed bay seating, swinging hinged iron latches) is 100% pure MuJoCo contact and friction — zero weld constraints, zero gluing, zero teleportation.

## Run it

```bash
pip install --no-cache-dir -r tasks/7-days-to-die-horde-wall-tidybot/env/requirements.txt
python -S -m unittest discover -s tasks/7-days-to-die-horde-wall-tidybot/tests -t tasks/7-days-to-die-horde-wall-tidybot
python skills/game2sim/scripts/scan_layouts.py tasks/7-days-to-die-horde-wall-tidybot --seeds 0-215
python skills/game2sim/scripts/run_trials.py tasks/7-days-to-die-horde-wall-tidybot --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/7-days-to-die-horde-wall-tidybot --try shortcut --off bay_latch_enforcement --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/7-days-to-die-horde-wall-tidybot --replay --only win --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/7-days-to-die-horde-wall-tidybot --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 96.97 | 1200 | 100 |
| Losing plan | `lose` | 0/16 | 16 | 120 | 518.75 | 43.23 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 194.66 | 1200 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 120 | 500 | 41.67 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 96.41 | 1200 | 100 |
<!-- /results -->

- Videos & recordings (`v3-7-days-to-die-horde-wall`, single live MuJoCo 4.2.0 EGL renderer): [Robot 3 winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v3-7-days-to-die-horde-wall/win_tidybot.mp4) · [Robot 3 20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/v3-7-days-to-die-horde-wall/recordings_tidybot.zip) · [Robot 3 working still](https://github.com/yisuanwang/Game2Sim/releases/download/v3-7-days-to-die-horde-wall/robot3_work.png)
- Companion Robot 1 & Robot 2 media: [Robot 1 Franka Panda (`v1`)](https://github.com/yisuanwang/Game2Sim/releases/tag/7-days-to-die-horde-wall-v1) · [Robot 2 UR5e + Allegro & review stills (`v2`)](https://github.com/yisuanwang/Game2Sim/releases/tag/v2-7-days-to-die-horde-wall)
- What was checked in the original game, and what only in simulation:
  - Checked in simulation only: all 80 trials (64 declared across seeds `100..115` + 16 unseen `win` trials across seeds `200..215`), deterministic replay (`100..102`), shortcut rule-off ablation (`bay_latch_enforcement`), 216-seed layout invariant scan, and 60 s idle stability test.
  - Not tested: playing the winning/losing plans inside the original *7 Days to Die* client, training or evaluating a learned/VLM policy, or deploying onto a physical Stanford TidyBot.
- Checks that do not pass or do not apply, and why: None — all three checks pass strictly (`--strict`).

## Work record

- Human hours: ~1.0 h specification, bilateral Robotiq 2F-85 grasp review, visual inspection, and verification oversight
- What an AI assistant did, and who verified it: Implemented the Stanford TidyBot (Kinova Gen3 7-DOF + Robotiq 2F-85) MuJoCo scene integration, active wheel-brake position holding, bilateral silicone-pad contact grasp & latch controller, 104-trial stress validation, live MuJoCo EGL media rendering, and updated 3-robot 10-question self-audit; every rule, asset license/checksum, preview render, unit test, layout scan, and trial check was verified programmatically and visually by Junhao Chen's pipeline.
- Attempts that failed, and what fixed them: See [NOTES.md](NOTES.md#failed-and-why) for all 4 measured Stanford TidyBot issues and fixes (continuous unlimited joint clipping, 90-degree gripper jaw yaw & compact elbow-up `Q_HOME`/`Q_CARRY` clearance above `tb_top_plate`, Newton's 3rd law `+2.6 cm` velocity-base recoil during arm extension causing `timber_1`/`timber_4` drops, and narrow `41.84 deg` stock `wrist_cam` FOV).
- Help from the core team: None
- Known limits: Reference plans read layout coordinates to verify physical solvability (while external policies use strictly player-visible observations in `env/agent.py`); no comparison runs were recorded inside the commercial *7 Days to Die* game; real-world robot dynamics (wheel slip, non-rigid wood splintering) are simplified.
