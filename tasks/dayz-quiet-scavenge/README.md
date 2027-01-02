# DayZ: Quietly Scavenge Four Village Cottages Without Alerting Patrolling Infected

A mobile Franka Emika Panda manipulator must quietly scavenge four essential survival supplies — **Canned Beans** (`food_1`), **Water Canteen** (`food_2`), **Bandage Roll** (`med_1`), and **Crowbar Tool** (`tool_1`) — from three Eastern-European village cottages and pack each cleanly upright inside the SW treeline **Extraction Stash Crate** before dusk expires (`240.0 s`). Two cottages are shut behind physical hinged wooden Dutch half-doors (`door_1`, `door_2`) that the parallel-jaw gripper must swing open past `55 deg` to reach the interior shelves (`+25` pts per packed supply + `+20` stealth-extraction bonus = `120` max). The task tests **awareness of others** under pure MuJoCo contact physics: routing through the quiet rear fence/hedge stealth corridor and waiting behind cover while the patrolling Infected passes keeps the survivor unseen (`win`), whereas cutting along the shorter Central Village Gravel Street walks directly into the Infected's vision cone and proximity alert radius and gets overrun (`lose`).

![Chernarus village overview from main_cam](results/preview.png)

![Panda wrist camera approaching Water Canteen on cottage shelf](results/wrist.png)

## Task

- Task ID: `dayz-quiet-scavenge`
- Companion robot folders (same scene, rules, scoring, and seeds played by three distinct robot models):
  - Robot 1 (this folder): [`dayz-quiet-scavenge`](../dayz-quiet-scavenge/) — wheeled **Franka Emika Panda** 7-DOF arm + parallel-jaw gripper (`wheeled`, `gripper`, `1`)
  - Robot 2: [`dayz-quiet-scavenge-ur5e-allegro`](../dayz-quiet-scavenge-ur5e-allegro/) — wheeled **Universal Robots UR5e** 6-DOF arm + **Wonik Allegro** 16-DOF 4-finger dexterous hand (`wheeled`, `dexterous`, `1`)
  - Robot 3: [`dayz-quiet-scavenge-tidybot`](../dayz-quiet-scavenge-tidybot/) — **Stanford TidyBot** (holonomic mobile base + **Kinova Gen3** 7-DOF arm + **Robotiq 2F-85** 2-finger parallel gripper; `wheeled`, `gripper`, `1`)
- Proposal: [#151](https://github.com/primorLee/Game2Sim/issues/151)
- Authors, three at most, and what each one did:
  - Junhao Chen — game rule extraction, MuJoCo 4.2.0 scene & pure-physics robot controller, procedural layout generator & invariant scanner, plans, unit tests, trial verification, and video rendering
- Others who helped: None
- Ability: Awareness of others
- Decision being tested: Choosing the longer rear fence/hedge stealth corridor and timing crossings around the patrolling Infected's vision cone (`win`) instead of cutting straight across the shorter Central Village Gravel Street (`lose`).
- Scored sub-goals and non-grasp/place action kinds: **6 physical sub-goals** (`2` hinged cottage doors swung open past `55 deg` + `4` survival supplies packed upright inside the Extraction Stash Crate = `120` pts max). Excluding grasping and placing, the winning plan performs **3 distinct non-grasp/place action kinds**: (1) **stealth mobile driving / navigation** (`drive`) through rear fence/hedge corridors and cottage approaches, (2) **patrol-window cover waiting / timing** (`wait_cover` / `wait_*_crossing`) behind solid timber fences while the Infected passes, and (3) **hinged door opening** (`open_door`) by pulling physical wooden cottage doors along their hinge arc.
- Changes to the rules of the game: Keeps the patrolling Infected's forward vision cone (`±52 deg`), proximity alert, chase, `100 HP` survivor health, and dusk scavenging window (scaled by `0.20x` from ~20 min `1200 s` to `240.0 s`); replaces key-press door opening and inventory loot menus with physical robot driving, cover timing, hinged door pulling, grasping, and crate packing; leaves out firearms, melee combat, bleeding/hunger meters, and multiplayer PvP. See [RULES.md](RULES.md).

## Environment

- Simulator and version, hardware, dependencies: MuJoCo `4.2.0` (`numpy>=1.26,<3`, `pillow>=10.0`), Python `3.12` (pure-stdlib unit tests run on Python `3.9+` with `-S`). Runs headlessly on CPU (`~5–7 s` wall time per full trial on 1 core); EGL GPU rendering used only for offline preview stills and videos.
- Robot: wheeled base, gripper, 1 in total. Real Franka Emika Panda 7-DOF arm and parallel-jaw hand (`google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0, `±87/±12 Nm` joint torques, `±100 N` gripper tendon, `r_max = 0.792 m`, `grip_gap = 0..0.080 m`) mounted on a `0.50 m × 0.50 m` planar wheeled rover base (matches `catalog.csv` for `dayz`: `wheeled`, `gripper`, `1`).
- What the policy sees:
  - **External / VLM policies** (`env/agent.py`): strictly player-visible observations (`render_camera("main_cam")` and `render_camera("wrist_cam")`, Chernarus dusk clock, remaining time, survivor HP, Infected alert state, opened doors count, supplies packed count, survival score, base odometry, arm joint angles, and gripper opening — zero hidden ground-truth object poses, zero patrol phase, zero seed, zero grasp-contact cheat flags).
  - **Reference plans** (`policies/plans.py`): may query `env.layout` waypoints and patrol safety windows to demonstrate that every layout is solvable with shared skills, not that every pose is inferred from pixels.
- What the policy controls:
  - Low-level (`step_control`, `100 Hz` control / `500 Hz` physics at `dt = 0.002 s`): base velocity `(vx, vy, vw)` in `m/s` and `rad/s`, 7 Panda arm joint position targets (`rad`), and gripper finger opening (`0.00..0.04 m`).
  - High-level tool interface (`env/agent.py` `TOOL_SCHEMAS` and `DayZScavengeAgentInterface`): `observe`, `drive_to`, `open_cottage_door`, `grasp_supply`, `pack_supply`, `wait_seconds`.
- Start and seeds: Every seed deterministically permutes all 4 essential supplies across the 4 cottage shelves, shifts all 3 cottages, varies the north/south fence positions and central gate width (`1.72–2.00 m`), shifts the SW treeline Extraction Stash Crate and robot start pose, randomizes the Infected patrol speed (`0.79–0.91 m/s`), direction, and starting phase, and shifts village props and overcast sky tint.
  - Development & dusk-window calibration: seeds `0..15` (never reported in `task.json`).
  - Training / tuning pool: seeds `20..99`.
  - Declared evaluation set (`task.json`): 16 seeds `100..115` (`64` trials across 4 conditions).
  - Held-out unseen test set: 16 seeds `200..215` (evaluated with `win`, kept out of `task.json` so `check_task.py` reports them on their own line).
- Your own policy: Add a function `def my_policy(env): ...` in `policies/plans.py` calling only `env.public_observation()` (and `env.render_camera("main_cam" | "wrist_cam")`) plus the shared skill methods (`env.drive_to`, `env.open_cottage_door`, `env.grasp_supply`, `env.pack_supply`, `env.wait_seconds`) or `step_control()`, then test it without modifying `results/trials.csv` via:
  ```bash
  python skills/game2sim/scripts/run_trials.py tasks/dayz-quiet-scavenge --try my_policy --seeds 100
  ```
  For external LLM/VLM tool-calling agents, import `DayZScavengeAgentInterface` / `TOOL_SCHEMAS` from `env/agent.py` or launch the stdlib JSON HTTP bridge (`python -m env.agent --seed 100 --port 8765`).
- What is simplified:
  - The planar wheeled rover uses damped slide/hinge joints and cannot tip over or skid on muddy grass.
  - The patrolling Infected is modeled as a `65 kg` planar-actuated character with a deterministic street patrol and A* chase rather than a bipedal humanoid ragdoll.
  - Cottage doors are `0.56 m` weathered wooden Dutch half-doors with brass top latch handles sized cleanly to the Panda arm workspace, and cottage roofs use rear cutaway eaves so `main_cam` sees interior shelves clearly.
  - Perimeter spruce trees, hedge tufts, cottage window frames, status beacons, and the Infected's translucent ground sight-cone are visual-only (`contype="0" conaffinity="0"`).
  - All object motion (swinging hinged doors open, grasping supplies off shelves, carrying upright, seating into Extraction Stash Crate slots) is 100% pure MuJoCo contact and friction — zero weld constraints, zero gluing, zero teleportation.

## Run it

```bash
pip install --no-cache-dir -r tasks/dayz-quiet-scavenge/env/requirements.txt
python -S -m unittest discover -s tasks/dayz-quiet-scavenge/tests -t tasks/dayz-quiet-scavenge
python skills/game2sim/scripts/scan_layouts.py tasks/dayz-quiet-scavenge --seeds 0-159
python skills/game2sim/scripts/run_trials.py tasks/dayz-quiet-scavenge --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/dayz-quiet-scavenge --try shortcut --off stash_packing_enforcement --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/dayz-quiet-scavenge --replay --endings --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/dayz-quiet-scavenge --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 193.03 | 120 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 7.66 | 0 | 0 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 141.88 | 120 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 240 | 0 | 0 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 189.14 | 120 | 100 |
<!-- /results -->

- Videos & media: [Winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/dayz-quiet-scavenge-v1/win.mp4) · [Losing trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/dayz-quiet-scavenge-v1/lose.mp4) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/dayz-quiet-scavenge-v1/recordings.zip) · [v2 multi-robot gallery & companion videos](https://github.com/yisuanwang/Game2Sim/releases/tag/v2-dayz-quiet-scavenge) (`scene.png`, `closeup.png`, `robot1_work.png`, `model_view.png`, `win_ur5e_allegro.mp4`, `win_tidybot.mp4`)
- What was checked in the original game, and what only in simulation:
  - Checked in simulation only: all 80 trials (64 declared across seeds `100..115` + 16 unseen `win` trials across seeds `200..215`), deterministic replay, shortcut rule-off ablation (`stash_packing_enforcement`), 220-seed layout invariant scan, and 5 s idle stability check.
  - Not tested: playing the winning/losing plans inside the original *DayZ* client, training or evaluating a learned/VLM policy, or deploying onto a physical Franka Panda rover.
- Checks that do not pass or do not apply, and why: None — all three checks pass strictly (`--strict`).

## Work record

- Human hours: ~1.0 h specification, visual review, and verification oversight
- What an AI assistant did, and who verified it: Implemented rules, detectors, procedural Chernarus village layout generator, MuJoCo 4.2.0 scene & pure-physics controller, shared plans, unit tests, visual polish, and media rendering scripts; every rule, asset license/checksum, preview render, unit test, layout scan, and trial check was verified programmatically and visually by Junhao Chen's automated pipeline.
- Attempts that failed, and what fixed them: See [NOTES.md](NOTES.md#failed-and-why) for all 11 measured issues and fixes (layout clearance & door swing overlap, left jamb collision, full-height door retract knock, reverse doorway spin, `joint7` 90-degree wrist spin & limit stop, unbraked base recoil, central-gate diagonal exposure & crossing cut, 65 kg Infected bump during `lose_rule_off`, visual polish for `wrist_cam`/vision cone/ground skirt, closed-loop A* replanning after Infected repulsion on seed 101, and east-crossing late-exit sightline on seed 201).
- Help from the core team: None
- Known limits: Reference plans query layout coordinates and patrol windows to demonstrate physical solvability (while external policies use strictly player-visible observations in `env/agent.py`); no comparison runs were recorded inside the commercial *DayZ* game; wheel slip, bipedal Infected animation, and non-rigid doors/supplies are simplified.
