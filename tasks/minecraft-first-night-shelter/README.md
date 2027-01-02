# Minecraft: First-Night Shelter with a Crafted Wooden Door

A mobile Franka Emika Panda manipulator starts with empty hands in a fenced survival clearing and must enclose a small shelter with a **crafted Wooden Door** before first nightfall (`220.0 s`). Six finite oak timber logs sit on the clearing woodpile, while the shelter facade has **4 open wall breach bays**, **1 open front doorway**, and **2 optional golden-trimmed front parapet bolster slots** (`+25 pts` each). Crafting the Wooden Door physically requires seating **2 oak logs** into the Crafting Bench's 2-slot timber jig, pulling the hinged craft lever past `50 deg`, carrying the crafted Wooden Door to the doorway hinge receiver, and swinging the hinged door leaf shut past `75 deg` (`450 pts` across crafting, hanging, and closing), leaving exactly **4 oak logs** to seal all 4 wall breach bays (`400 pts` + `150 pts` seal bonus = `1000 pts` max). The task tests **long-horizon planning** under pure contact physics: reserving 2 logs for the Wooden Door FIRST seals the shelter cleanly (`win`), whereas greedily filling walls and decorative front parapet bolsters first exhausts all 6 finite oak logs and leaves the shelter doorway unsealed (`lose`).

![Survival clearing overview from main_cam](results/preview.png)

![Panda wrist camera approaching oak timber logs](results/wrist.png)

## Task

- Task ID: `minecraft-first-night-shelter` (Robot 1 — wheeled Franka Emika Panda; companion Robot 2 folder: [`minecraft-first-night-shelter-ur5e-allegro`](../minecraft-first-night-shelter-ur5e-allegro/README.md) — wheeled UR5e + Wonik Allegro 16-DOF 4-finger dexterous hand; companion Robot 3 folder: [`minecraft-first-night-shelter-tidybot`](../minecraft-first-night-shelter-tidybot/README.md) — Stanford TidyBot holonomic base + Kinova Gen3 7-DOF + Robotiq 2F-85 gripper)
- Proposal: [#149](https://github.com/primorLee/Game2Sim/issues/149)
- Authors, three at most, and what each one did:
  - Junhao Chen — game rule extraction, MuJoCo 4.2.0 scene & pure-physics mobile Panda controller, procedural layout generator & invariant scanner, plans, unit tests, trial verification, and video rendering
- Others who helped: None
- Ability: Long-horizon planning
- Decision being tested: Reserving 2 of the 6 finite oak logs at the Crafting Bench to craft, hang, and close the Wooden Door FIRST before sealing the 4 wall bays (`win`), instead of greedily spending logs on the 4 wall bays plus 2 early-reward decorative parapet bolster slots and exhausting the timber budget (`lose`).
- Scored sub-goals and kinds of action (excluding grasping and placing): 10 scored sub-goals (`1000 pts`: 2 bench jig logs, craft lever pull / door crafting, doorway hinge mounting, hinged door closing, 4 wall bays, shelter seal bonus) spanning **4 non-grasp/place action kinds**: **wheeled navigation / driving** (`drive_to`), **pulling a hinged mechanical craft lever** past `50 deg` (`pull_craft_lever`), **mounting/hanging a door onto hinge pintles** (`hang_door`), and **swinging a hinged door leaf shut** past `75 deg` (`close_door`).
- Changes to the rules of the game: Keeps Minecraft's Wooden Door crafting cost (`6 oak planks = 2 oak logs`), Crafting Table prerequisite, and Day-1 nightfall pressure (scaled by $\lambda = 0.3385$ from `13000` ticks / `650 s` to `220.0 s`); replaces block-clicking and GUI crafting with six physical robot skills (`drive_to`, `grasp_timber`, `insert_timber`, `pull_craft_lever`, `hang_door`, `close_door`); leaves out tree chopping, tool durability, hunger, hostile mobs, and the iron pickaxe track (built separately by the core team). See [RULES.md](RULES.md).

## Environment

- Simulator and version, hardware, dependencies: MuJoCo `4.2.0` (`numpy>=1.26,<3`, `pillow>=10.0`), Python `3.12` (pure-stdlib unit tests run on Python `3.9+` with `-S`). Runs headlessly on CPU (`~4.5 s` wall time per `win` trial, `~3.8 s` per `lose` trial, `~5.8 s` per `lose_rule_off` trial on 1 core); EGL GPU rendering used only for offline preview stills and videos.
- Robot: wheeled base, gripper, 1 in total. Real Franka Emika Panda 7-DOF arm and parallel-jaw hand (`google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0, `±87/±12 Nm` joint torques, `±100 N` gripper tendon, `grip_gap = 0..0.080 m`) mounted on a `0.50 m × 0.50 m` planar wheeled rover base (matches `catalog.csv` for `minecraft`: `wheeled`, `gripper`, `1`).
- What the policy sees:
  - **External / VLM policies** (`env/agent.py`): strictly player-visible observations (`render_camera("main_cam")` and `render_camera("wrist_cam")`, Day-1 dusk clock, remaining time, current score, remaining woodpile budget, base odometry, arm joint angles, gripper opening, visible Crafting Bench jig/lever/door status, visible doorway state, and visible wall bay / bolster status — zero hidden ground-truth poses, zero seed, zero grasp-contact cheat flags).
  - **Reference plans** (`policies/plans.py`): may read `env.layout` waypoints to prove that every layout is physically solvable using shared skills, not that every pose is inferred from pixels.
- What the policy controls:
  - Low-level (`step_control`, `100 Hz` control / `500 Hz` physics at `dt = 0.002 s`): base velocity `(vx, vy, vw)` in `m/s` and `rad/s`, 7 Panda arm joint position targets (`rad`), and gripper finger opening (`0.00..0.04 m`).
  - High-level tool interface (`env/agent.py` `TOOL_SCHEMAS` and `ShelterAgentInterface`): `observe`, `drive_to`, `grasp_timber`, `insert_timber`, `pull_craft_lever`, `hang_door`, `close_door`, `wait_seconds`.
- Start and seeds: Every seed deterministically varies all 4 wall bay positions, both optional bolster positions, the front doorway X coordinate, the Crafting Bench coordinates, the woodpile coordinates, both natural clearing obstacles (`boulder_nw`, `supply_se`), the robot's start pose, and the late-afternoon sun angle/warmth.
  - Development & deadline calibration: seeds `0..7` (never reported in `task.json`).
  - Training / tuning pool: seeds `20..99`.
  - Declared evaluation set (`task.json`): 16 seeds `100..115` (`64` trials across 4 conditions).
  - Held-out unseen test set: 16 seeds `200..215` (evaluated with `win`, kept out of `task.json` so `check_task.py` reports them on their own row).
- Your own policy: Add a function `def my_policy(env): ...` in `policies/plans.py` calling only `env.public_observation()` (and `env.render_camera("main_cam" | "wrist_cam")`) plus the shared skills (`env.drive_to`, `env.grasp_timber`, `env.insert_timber`, `env.pull_craft_lever`, `env.hang_door`, `env.close_door`, `env.wait_seconds`) or `step_control()`, then evaluate without touching `results/trials.csv`:
  ```bash
  python skills/game2sim/scripts/run_trials.py tasks/minecraft-first-night-shelter --try my_policy --seeds 100
  ```
  For external LLM/VLM tool-calling agents, import `ShelterAgentInterface` / `TOOL_SCHEMAS` from `env/agent.py` or launch the built-in stdlib HTTP server (`python -m env.agent --seed 100 --port 8765`).
- What is simplified:
  - The planar wheeled rover uses damped slide/hinge joints and cannot tip over or slip on grass.
  - Oak logs, shelter timber walls, and the Wooden Door are rigid bodies that do not splinter or burn.
  - Three documented rule-driven object transformations occur on discrete game rules (`door_crafted`, `door_hung`, and `reserve_timber_replenished` when `finite_timber_budget` is OFF — see [RULES.md](RULES.md)); every grasp, carry, slot insertion, craft-lever pull, and hinged door swing runs purely on MuJoCo contact and friction with zero welds, zero gluing, and zero carry teleportation.
  - Exterior voxel-inspired oak trees, torches, split-rail fence, lantern, and status beacons are visual-only (`contype="0" conaffinity="0"`).

## Run it

```bash
pip install --no-cache-dir -r tasks/minecraft-first-night-shelter/env/requirements.txt
python -S -m unittest discover -s tasks/minecraft-first-night-shelter/tests -t tasks/minecraft-first-night-shelter
python skills/game2sim/scripts/scan_layouts.py tasks/minecraft-first-night-shelter --seeds 0-159
python skills/game2sim/scripts/run_trials.py tasks/minecraft-first-night-shelter --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/minecraft-first-night-shelter --try shortcut --off door_craft_enforcement --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/minecraft-first-night-shelter --replay --endings --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/minecraft-first-night-shelter --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 135.17 | 1000 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 115.11 | 450 | 45 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 178.25 | 1050 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 220 | 400 | 40 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 135.62 | 1000 | 100 |
<!-- /results -->

- Videos: [Winning trial — Robot 1 Panda, seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/minecraft-first-night-shelter-v1/win.mp4) · [Losing trial — Robot 1 Panda, seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/minecraft-first-night-shelter-v1/lose.mp4) · [Winning trial — Robot 2 UR5e + Allegro 16-DOF, seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-minecraft-first-night-shelter/win_ur5e_allegro.mp4) · [Winning trial — Robot 3 Stanford TidyBot, seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v3-minecraft-first-night-shelter/win_tidybot.mp4) · [Robot 1 20 Hz state recordings (seeds 100–115)](https://github.com/yisuanwang/Game2Sim/releases/download/minecraft-first-night-shelter-v1/recordings.zip) · [Robot 2 20 Hz state recordings (seeds 100–115)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-minecraft-first-night-shelter/recordings_ur5e_allegro.zip) · [Robot 3 20 Hz state recordings (seeds 100–115)](https://github.com/yisuanwang/Game2Sim/releases/download/v3-minecraft-first-night-shelter/recordings_tidybot.zip) · [v2 Live MuJoCo Stills (`scene.png`, `closeup.png`, `robot1_work.png`, `robot2_work.png`, `model_view.png`)](https://github.com/yisuanwang/Game2Sim/releases/tag/v2-minecraft-first-night-shelter) · [v3 TidyBot Media (`robot3_work.png`)](https://github.com/yisuanwang/Game2Sim/releases/tag/v3-minecraft-first-night-shelter)
- What was checked in the original game, and what only in simulation:
  - Checked in simulation only: all 80 trials (64 declared across seeds `100..115` + 16 unseen `win` trials across seeds `200..215`), deterministic replay, shortcut rule-off ablation (`door_craft_enforcement`), 216-seed layout invariant scan, and 60 s idle stability test.
  - Not tested: playing the winning/losing plans inside the commercial *Minecraft* client, training or evaluating a learned/VLM policy, or deploying onto a physical Franka Panda rover.
- Checks that do not pass or do not apply, and why: None — all three checks pass strictly (`--strict`).

## Work record

- Human hours: ~1.0 h specification, visual review, and verification oversight
- What an AI assistant did, and who verified it: Implemented rules, detectors, procedural layout generator, MuJoCo 4.2.0 scene & pure-physics controller, plans, unit tests, visual polish, and media scripts; every rule, asset license/checksum, preview render, unit test, layout scan, and trial check was verified programmatically and visually by Junhao Chen's automated pipeline.
- Attempts that failed, and what fixed them: See [NOTES.md](NOTES.md#failed-and-why) for the 4 measured issues and fixes (initial obstacle overlap across 97/216 scanned layouts, MuJoCo 4.2.0 runtime `geom_contype` broadphase behavior on the hinged door leaf, mobile-base coasting velocity during `drive_to` causing `reserve_0` first-pick drift, and visual QA lighting/z-fighting/visibility refinements).
- Help from the core team: None
- Known limits: Reference plans read layout coordinates to verify physical solvability (while external policies use strictly player-visible observations in `env/agent.py`); no comparison runs were recorded inside the commercial *Minecraft* game; real-world robot dynamics (wheel slip, non-rigid timber deformation) are simplified.
