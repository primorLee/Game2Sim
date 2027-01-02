# Minecraft: First-Night Shelter with a Crafted Wooden Door (UR5e + Allegro Dexterous Hand)

A mobile **Universal Robots UR5e 6-DOF arm** equipped with a **Wonik Allegro 16-DOF 4-finger dexterous right hand** starts with empty hands in the exact same fenced survival clearing as [Robot 1 (`minecraft-first-night-shelter`, Franka Emika Panda)](../minecraft-first-night-shelter/README.md) and must enclose a small shelter with a **crafted Wooden Door** before first nightfall (`220.0 s`). Six finite oak timber logs sit on the clearing woodpile, while the shelter facade has **4 open wall breach bays**, **1 open front doorway**, and **2 optional golden-trimmed front parapet bolster slots** (`+25 pts` each). Crafting the Wooden Door physically requires seating **2 oak logs** into the Crafting Bench's 2-slot timber jig, pulling the hinged craft lever past `50 deg`, carrying the crafted Wooden Door to the doorway hinge receiver, and swinging the hinged door leaf shut past `75 deg` (`450 pts` across crafting, hanging, and closing), leaving exactly **4 oak logs** to seal all 4 wall breach bays (`400 pts` + `150 pts` seal bonus = `1000 pts` max). Every grasp, carry, insertion, lever pull, and door swing uses pure MuJoCo contact and bilateral 4-finger opposition (`thumb_con >= 1` and `finger_con >= 1`, zero welds, zero gluing, zero carry teleportation).

![Survival clearing overview from main_cam with UR5e + Allegro rover](results/preview.png)

![Allegro palm wrist_cam approaching oak timber logs](results/wrist.png)

## Task

- Task ID: `minecraft-first-night-shelter-ur5e-allegro` (Robot 2 companion folder to [`minecraft-first-night-shelter`](../minecraft-first-night-shelter/README.md) and [`minecraft-first-night-shelter-tidybot`](../minecraft-first-night-shelter-tidybot/README.md))
- Proposal: [#149](https://github.com/primorLee/Game2Sim/issues/149)
- Authors, three at most, and what each one did:
  - Junhao Chen — game rule extraction, MuJoCo 4.2.0 scene & pure-physics mobile UR5e + Allegro 16-DOF dexterous controller, procedural layout generator & invariant scanner, plans, unit tests, trial verification, and live MuJoCo media rendering
- Others who helped: None
- Ability: Long-horizon planning
- Decision being tested: Reserving 2 of the 6 finite oak logs at the Crafting Bench to craft, hang, and close the Wooden Door FIRST before sealing the 4 wall bays (`win`), instead of greedily spending logs on the 4 wall bays plus 2 early-reward decorative parapet bolster slots and exhausting the timber budget (`lose`).
- Scored sub-goals and kinds of action (excluding grasping and placing): 10 scored sub-goals (`1000 pts`: 2 bench jig logs, craft lever pull / door crafting, doorway hinge mounting, hinged door closing, 4 wall bays, shelter seal bonus) spanning **4 non-grasp/place action kinds**: **wheeled navigation / driving** along obstacle-avoiding paths (`drive_to`), **pulling a hinged mechanical lever** past `50 deg` (`pull_craft_lever`), **mounting/hanging a door onto hinge pintles** (`hang_door`), and **swinging a hinged door leaf shut** past `75 deg` (`close_door`).
- Changes to the rules of the game: Identical to Robot 1 (`minecraft-first-night-shelter`). Keeps Minecraft's Wooden Door crafting cost (`6 oak planks = 2 oak logs`), Crafting Table prerequisite, and Day-1 nightfall pressure (scaled by $\lambda = 0.3385$ from `13000` ticks / `650 s` to `220.0 s`); replaces block-clicking and GUI crafting with six physical robot skills; leaves out tree chopping, tool durability, hunger, hostile mobs, and the iron pickaxe track (built separately by the core team). See [RULES.md](RULES.md).

## Environment

- Simulator and version, hardware, dependencies: MuJoCo `4.2.0` (`numpy>=1.26,<3`, `pillow>=10.0`), Python `3.12` (pure-stdlib unit tests run on Python `3.9+` with `-S`). Runs headlessly on CPU (`~14 s` wall time per `win` trial, `~12 s` per `lose` trial, `~19 s` per `lose_rule_off` trial on 1 core); EGL GPU rendering (`MUJOCO_GL=egl`) used for offline preview stills and videos from the exact same live MuJoCo renderer.
- Robot: wheeled base, dexterous hand, 1 in total (`{"base": "wheeled", "hand": "dexterous", "robots": 1}`). Real **Universal Robots UR5e** 6-DOF arm (`universal_robots_ur5e`, BSD-3-Clause, `±150/±28 Nm` joint torque limits) + **Wonik Allegro Right Hand** 16-DOF 4-finger dexterous hand (`wonik_allegro`, BSD-3-Clause, `±1.1 Nm` per finger joint, `204 mm` open span / `8.6 mm` closed pinch), pinned to `google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, mounted on the same `0.50 m × 0.50 m` planar wheeled rover base as Robot 1.
- What the policy sees:
  - **External / VLM policies** (`env/agent.py`): strictly player-visible observations (`render_camera("main_cam")` and `render_camera("wrist_cam")`, Day-1 dusk clock, remaining time, current score, remaining woodpile budget, base odometry, 6 UR5e arm joint angles, 16 Allegro hand joint angles, measured `mf_tip`-to-`th_tip` aperture, visible Crafting Bench jig/lever/door status, visible doorway state, and visible wall bay / bolster status — zero hidden ground-truth poses, zero seed, zero grasp-contact cheat flags).
  - **Reference plans** (`policies/plans.py`): identical file to Robot 1; reads `env.layout` waypoints to prove that every layout is physically solvable using shared pure-physics skills.
- What the policy controls:
  - Low-level (`step_control`, `100 Hz` control / `500 Hz` physics at `dt = 0.002 s`): base velocity `(vx, vy, vw)` in `m/s` and `rad/s`, 6 UR5e arm joint position targets (`rad`), and 16 Allegro finger joint position targets (`rad`, or scalar `[0..1]` interpolation between `Q_AL_CLOSE` and `Q_AL_OPEN`).
  - High-level tool interface (`env/agent.py` `TOOL_SCHEMAS` and `ShelterAgentInterface`): `observe`, `drive_to`, `grasp_timber`, `insert_timber`, `pull_craft_lever`, `hang_door`, `close_door`, `wait_seconds`.
- Start and seeds: Identical procedural layout generator and seed splits as Robot 1 (`minecraft-first-night-shelter`).
  - Development & deadline calibration: seeds `0..7` (never reported in `task.json`).
  - Training / tuning pool: seeds `20..99`.
  - Declared evaluation set (`task.json`): 16 seeds `100..115` (`64` trials across 4 conditions).
  - Held-out unseen test set: 16 seeds `200..215` (evaluated with `win`, kept out of `task.json` so `check_task.py` reports them on their own row).
- Your own policy: Add a function `def my_policy(env): ...` in `policies/plans.py` calling only `env.public_observation()` (and `env.render_camera("main_cam" | "wrist_cam")`) plus the shared skills (`env.drive_to`, `env.grasp_timber`, `env.insert_timber`, `env.pull_craft_lever`, `env.hang_door`, `env.close_door`, `env.wait_seconds`) or `step_control()`, then evaluate without touching `results/trials.csv`:
  ```bash
  python skills/game2sim/scripts/run_trials.py tasks/minecraft-first-night-shelter-ur5e-allegro --try my_policy --seeds 100
  ```
  For external LLM/VLM tool-calling agents, import `ShelterAgentInterface` / `TOOL_SCHEMAS` from `env/agent.py` or launch the built-in stdlib HTTP server (`python -m env.agent --seed 100 --port 8765`).
- What is simplified:
  - Identical to Robot 1: planar wheeled rover uses damped slide/hinge joints and cannot tip over or slip on grass; oak logs, walls, and the Wooden Door are rigid bodies; three documented rule-driven object transformations occur on discrete game rules (`door_crafted`, `door_hung`, and `reserve_timber_replenished` when `finite_timber_budget` is OFF — see [RULES.md](RULES.md)); every grasp, carry, slot insertion, craft-lever pull, and hinged door swing runs purely on MuJoCo contact and friction with bilateral thumb+finger opposition (`thumb_con >= 1 and finger_con >= 1`), zero welds, zero gluing, and zero carry teleportation; exterior trees, torches, split-rail fence, lantern, and status beacons are visual-only (`contype="0" conaffinity="0"`).

## Run it

```bash
pip install --no-cache-dir -r tasks/minecraft-first-night-shelter-ur5e-allegro/env/requirements.txt
python -S -m unittest discover -s tasks/minecraft-first-night-shelter-ur5e-allegro/tests -t tasks/minecraft-first-night-shelter-ur5e-allegro
python skills/game2sim/scripts/scan_layouts.py tasks/minecraft-first-night-shelter-ur5e-allegro --seeds 0-159
python skills/game2sim/scripts/run_trials.py tasks/minecraft-first-night-shelter-ur5e-allegro --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/minecraft-first-night-shelter-ur5e-allegro --try shortcut --off door_craft_enforcement --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/minecraft-first-night-shelter-ur5e-allegro --replay --endings --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/minecraft-first-night-shelter-ur5e-allegro --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 141.09 | 1000 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 119.31 | 450 | 45 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 185.22 | 1050 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 220 | 400 | 40 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 141.45 | 1000 | 100 |
<!-- /results -->

- Videos: [Winning trial — UR5e + Allegro, seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-minecraft-first-night-shelter/win_ur5e_allegro.mp4) · [Robot 1 Franka Panda winning trial — seed 100](https://github.com/yisuanwang/Game2Sim/releases/download/minecraft-first-night-shelter-v1/win.mp4) · [Robot 1 Franka Panda losing trial — seed 100](https://github.com/yisuanwang/Game2Sim/releases/download/minecraft-first-night-shelter-v1/lose.mp4) · [Robot 3 Stanford TidyBot winning trial — seed 100](https://github.com/yisuanwang/Game2Sim/releases/download/v3-minecraft-first-night-shelter/win_tidybot.mp4) · [20 Hz state recordings for UR5e + Allegro, seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/v2-minecraft-first-night-shelter/recordings_ur5e_allegro.zip) · [20 Hz state recordings for Stanford TidyBot, seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/v3-minecraft-first-night-shelter/recordings_tidybot.zip)
- What was checked in the original game, and what only in simulation:
  - Checked in simulation only: all 80 UR5e + Allegro trials (64 declared across seeds `100..115` + 16 unseen `win` trials across seeds `200..215`), deterministic replay, shortcut rule-off ablation (`door_craft_enforcement`), 160-seed layout invariant scan, and 60 s idle stability test.
  - Not tested: playing the winning/losing plans inside the commercial *Minecraft* client, training or evaluating a learned/VLM policy, or deploying onto a physical UR5e + Allegro mobile manipulator.
- Checks that do not pass or do not apply, and why: None — all three checks pass strictly (`--strict`).

## Work record

- Human hours: ~1.5 h specification, dexterous-hand integration oversight, visual review, and verification
- What an AI assistant did, and who verified it: Adapted the Robot 1 (`minecraft-first-night-shelter`) environment to the Universal Robots UR5e 6-DOF arm + Wonik Allegro 16-DOF 4-finger dexterous hand while keeping scene layout, rules, scoring, and seeds identical; implemented 6-DOF UR5e IK, proper SO(3) palm-down orientation, bilateral 4-finger contact detection (`thumb_con >= 1 and finger_con >= 1`), collision-free hinged door closing, unit tests, 80-trial verification, and live MuJoCo EGL media rendering; every rule, asset license/checksum, live MuJoCo still frame, unit test, layout scan, and trial check was verified programmatically and visually by Junhao Chen's pipeline.
- Attempts that failed, and what fixed them: See [NOTES.md](NOTES.md#failed-and-why) for the measured UR5e + Allegro kinematic, contact-grasp, and door-closing issues and fixes, plus the honest 10-question self-audit.
- Help from the core team: None
- Known limits: Reference plans read layout coordinates to verify physical solvability (while external policies use strictly player-visible observations in `env/agent.py`); no comparison runs were recorded inside the commercial *Minecraft* game; real-world robot dynamics (wheel slip, cable drag, deformable fingertip pads) are simplified.
