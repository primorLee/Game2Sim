# DayZ: Quietly Scavenge Four Village Cottages Without Alerting Patrolling Infected (Stanford TidyBot: Kinova Gen3 + Robotiq 2F-85)

A **Stanford TidyBot** (holonomic mobile base + **Kinova Gen3 7-DOF arm** + **Robotiq 2F-85 2-finger parallel gripper**) must quietly scavenge four essential survival supplies — **Canned Beans** (`food_1`), **Water Canteen** (`food_2`), **Bandage Roll** (`med_1`), and **Crowbar Tool** (`tool_1`) — from three Eastern-European village cottages and pack each cleanly upright inside the SW treeline **Extraction Stash Crate** before dusk expires (`240.0 s`). Two cottages are shut behind physical hinged wooden Dutch half-doors (`door_1`, `door_2`) that the Robotiq 2F-85 gripper must pinch and swing open past `55 deg` to reach the interior shelves (`+25` pts per packed supply + `+20` stealth-extraction bonus = `120` max). This folder runs the **exact same scene layout, props, rules, scoring, seeds, and awareness-of-others decision** as [`dayz-quiet-scavenge`](../dayz-quiet-scavenge/) and [`dayz-quiet-scavenge-ur5e-allegro`](../dayz-quiet-scavenge-ur5e-allegro/), played by a third distinct real-world mobile manipulator with pure bilateral silicone-pad contact friction (zero welds, zero gluing).

![Chernarus village overview with Stanford TidyBot from main_cam](results/preview.png)

![Stanford TidyBot Kinova Gen3 wrist camera approaching supply on cottage shelf](results/wrist.png)

## Task

- Task ID: `dayz-quiet-scavenge-tidybot`
- Companion robot folders (same scene, rules, scoring, and seeds played by three distinct robot models):
  - Robot 1: [`dayz-quiet-scavenge`](../dayz-quiet-scavenge/) — wheeled **Franka Emika Panda** 7-DOF arm + parallel-jaw gripper (`wheeled`, `gripper`, `1`)
  - Robot 2: [`dayz-quiet-scavenge-ur5e-allegro`](../dayz-quiet-scavenge-ur5e-allegro/) — wheeled **Universal Robots UR5e** 6-DOF arm + **Wonik Allegro** 16-DOF 4-finger dexterous hand (`wheeled`, `dexterous`, `1`)
  - Robot 3 (this folder): [`dayz-quiet-scavenge-tidybot`](../dayz-quiet-scavenge-tidybot/) — **Stanford TidyBot** (holonomic mobile base + **Kinova Gen3** 7-DOF arm + **Robotiq 2F-85** 2-finger parallel gripper; `wheeled`, `gripper`, `1`)
- Proposal: [#151](https://github.com/primorLee/Game2Sim/issues/151)
- Authors, three at most, and what each one did:
  - Junhao Chen — game rule extraction, MuJoCo 4.2.0 scene & pure-physics Stanford TidyBot controller, procedural layout generator & invariant scanner, plans, unit tests, trial verification, and video rendering
- Others who helped: None
- Ability: Awareness of others
- Decision being tested: Choosing the longer rear fence/hedge stealth corridor and timing crossings around the patrolling Infected's vision cone (`win`) instead of cutting straight across the shorter Central Village Gravel Street (`lose`).
- Scored sub-goals and non-grasp/place action kinds: **6 physical sub-goals** (`2` hinged cottage doors swung open past `55 deg` + `4` survival supplies packed upright inside the Extraction Stash Crate = `120` pts max). Excluding grasping and placing, the winning plan performs **3 distinct non-grasp/place action kinds**: (1) **stealth mobile driving / navigation** (`drive`) through rear fence/hedge corridors and cottage approaches, (2) **patrol-window cover waiting / timing** (`wait_cover` / `wait_*_crossing`) behind solid timber fences while the Infected passes, and (3) **hinged door opening** (`open_door`) by pinching and pulling physical wooden cottage doors along their hinge arc with coordinated holonomic base motion.
- Changes to the rules of the game: Identical to [`dayz-quiet-scavenge`](../dayz-quiet-scavenge/RULES.md) — keeps the patrolling Infected's forward vision cone (`±52 deg`), proximity alert, chase, `100 HP` survivor health, and dusk scavenging window (scaled by `0.20x` from ~20 min `1200 s` to `240.0 s`); replaces key-press door opening and inventory loot menus with physical driving, cover timing, hinged door pulling, bilateral Robotiq pad grasping, and crate packing; leaves out firearms, melee combat, bleeding/hunger meters, and multiplayer PvP. See [RULES.md](RULES.md).

## Environment

- Simulator and version, hardware, dependencies: MuJoCo `4.2.0` (`numpy>=1.26,<3`, `pillow>=10.0`), Python `3.12` (pure-stdlib unit tests run on Python `3.9+` with `-S`). Runs headlessly on CPU (`~8–12 s` wall time per full trial on 1 core); EGL GPU rendering used only for offline preview stills and videos.
- Robot: wheeled base, gripper, 1 in total. Real **Stanford TidyBot** (`stanford_tidybot`, MIT License, `google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`) combining a `0.568 m × 0.568 m` holonomic mobile base, **Kinova Gen3** 7-DOF arm (`0.90 m` reach), and **Robotiq 2F-85** 2-finger parallel gripper (`83.8 mm` open / `6.3 mm` closed aperture, `~80–110 N` grip force within datasheet `20–235 N`). Every grasp requires simultaneous left + right silicone pad contact (`tb_left_pad` AND `tb_right_pad`) with zero welds or gluing.
- What the policy sees:
  - **External / VLM policies** (`env/agent.py`): strictly player-visible observations (`render_camera("main_cam")` and `render_camera("wrist_cam")`, Chernarus dusk clock, remaining time, survivor HP, Infected alert state, opened doors count, supplies packed count, survival score, base odometry, 7 Kinova Gen3 arm joint angles, and Robotiq 2F-85 pad aperture — zero hidden ground-truth poses, zero patrol phase, zero seed, zero grasp-contact cheat flags).
  - **Reference plans** (`policies/plans.py`): identical to Robot 1, querying `env.layout` waypoints and patrol safety windows to demonstrate physical solvability with shared skills.
- What the policy controls:
  - Low-level (`step_control`, `100 Hz` control / `500 Hz` physics at `dt = 0.002 s`): holonomic base velocity `(vx, vy, vw)` in `m/s` and `rad/s`, 7 Kinova Gen3 arm joint position targets (`rad`), and Robotiq 2F-85 actuator command (`0..255`).
  - High-level tool interface (`env/agent.py` `TOOL_SCHEMAS` and `DayZScavengeAgentInterface`): `observe`, `drive_to`, `open_cottage_door`, `grasp_supply`, `pack_supply`, `wait_seconds`.
- Start and seeds: Identical deterministic procedural generator and seeds as Robot 1 (`100..115` declared in `task.json` = 64 trials across 4 conditions; `200..215` held-out unseen `win` set = 16 trials).
- Your own policy: Add `def my_policy(env): ...` in `policies/plans.py` using `env.public_observation()` and the shared skills or `step_control()`, then run:
  ```bash
  python skills/game2sim/scripts/run_trials.py tasks/dayz-quiet-scavenge-tidybot --try my_policy --seeds 100
  ```
- What is simplified: Same physical simplifications as [`dayz-quiet-scavenge`](../dayz-quiet-scavenge/README.md) (damped planar holonomic base, planar-actuated 65 kg Infected, Dutch cottage half-doors and rear cutaway eaves, visual-only perimeter trees/cones). All door swinging, Robotiq 2F-85 grasping, carrying, and crate packing are 100% pure MuJoCo contact and friction.

## Run it

```bash
pip install --no-cache-dir -r tasks/dayz-quiet-scavenge-tidybot/env/requirements.txt
python -S -m unittest discover -s tasks/dayz-quiet-scavenge-tidybot/tests -t tasks/dayz-quiet-scavenge-tidybot
python skills/game2sim/scripts/scan_layouts.py tasks/dayz-quiet-scavenge-tidybot --seeds 0-159
python skills/game2sim/scripts/run_trials.py tasks/dayz-quiet-scavenge-tidybot --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/dayz-quiet-scavenge-tidybot --try shortcut --off stash_packing_enforcement --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/dayz-quiet-scavenge-tidybot --replay --endings --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/dayz-quiet-scavenge-tidybot --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 199.48 | 120 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 7.68 | 0 | 0 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 150.85 | 120 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 240 | 0 | 0 |
| Winning plan, new seeds | `win` | 15/16 | 0 | 190.22 | 112.5 | 93.75 |
<!-- /results -->

- Videos & media: [Winning trial — Stanford TidyBot, seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-dayz-quiet-scavenge/win_tidybot.mp4) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/v2-dayz-quiet-scavenge/recordings_tidybot.zip) · [Robot 3 at work close-up](https://github.com/yisuanwang/Game2Sim/releases/download/v2-dayz-quiet-scavenge/robot3_work.png) · [Full v2 multi-robot release](https://github.com/yisuanwang/Game2Sim/releases/tag/v2-dayz-quiet-scavenge)
- What was checked in the original game, and what only in simulation:
  - Checked in simulation only: all 80 trials (64 declared across seeds `100..115` + 16 unseen `win` trials across seeds `200..215`), deterministic replay, shortcut rule-off ablation (`stash_packing_enforcement`), 220-seed layout invariant scan, and 5 s idle stability check.
  - Not tested: playing the plans inside the original *DayZ* client, training or evaluating a learned/VLM policy, or deploying onto a physical Stanford TidyBot.
- Checks that do not pass or do not apply, and why: None — all three checks pass strictly (`--strict`).
- Unseen-seed failure note: On held-out unseen seeds `200..215`, the winning plan completes **15/16** trials (`120.0` score) and fails on new seed **`212`** (`survivor_overrun` at `25.99 s`, score `0`): the Kinova Gen3 + Robotiq 2F-85 shelf grasp on Cottage 2's open porch takes ~`0.7 s` longer than the shared `9.8 s` central-gate crossing schedule calibrated for Panda, so the patrolling Infected spots TidyBot at `t = 20.61 s` while backing out of the porch. We leave this honestly reported rather than tuning plans to unseen seeds.

## Work record

- Human hours: ~1.0 h specification, visual review, and verification oversight
- What an AI assistant did, and who verified it: Adapted the MuJoCo 4.2.0 village task to Stanford TidyBot (holonomic base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 2-finger gripper), implemented bilateral silicone-pad contact detection, `mj_fwdPosition` 7-DOF IK, coordinated holonomic door opening, unit tests, trial verification, and live MuJoCo media rendering; every asset license/checksum, render, unit test, layout scan, and trial check was verified programmatically and visually.
- Attempts that failed, and what fixed them: See [NOTES.md](NOTES.md#failed-and-why) for all 5 Stanford TidyBot integration issues and fixes (centered Kinova mount stand offset, elbow-down branch alignment for `Q_HOME`/`Q_CARRY`, wrist-7 continuity during `pack_supply`, coordinated holonomic door-swing clearance, and southbound drop yaw in `shortcut`).
- Help from the core team: None
- Known limits: Same simulation scope and policy-interface notes as [`dayz-quiet-scavenge`](../dayz-quiet-scavenge/README.md).
