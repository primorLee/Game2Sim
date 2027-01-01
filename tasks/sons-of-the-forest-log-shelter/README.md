# Sons of the Forest: Fell Saplings, Build a 5-Bay Log Shelter, and Latch the Gate Past a Patrolling Forest Raider

A mobile Franka Emika Panda forestry rover must build and secure a defensive log shelter in a sunlit pine forest clearing before dusk (`175.0 s`): physically fell **2 notched young pine saplings** on hinged stumps (`+1 pt` each), haul **5 cut timber logs** (`2` fresh sapling logs + `3` timber crib logs) from the North harvest edge into the **South 5-bay log-cabin shelter wall frame** (`+1 pt` each), and physically swing the **hinged defensive shelter gate crossbar** past `45 deg` (`+1 pt`, **`8 pts` target**). A patrolling **Forest Raider** scouts the shortest **Open Central Dirt Clearing Trail**, sprinting to ambush any builder spotted unobstructed in the open. The task tests **Awareness of others** under pure MuJoCo contact physics: routing through the **Boulder-Screened Treeline Stealth Corridor** behind the mossy boulder & fallen-deadfall ridge (`win`) completes `8/8 pts` cleanly, whereas marching straight across the open central trail (`lose`) ends in an immediate ambush (`raider_ambush`).

![Pine forest clearing overview from main_cam](results/preview.png)

![Panda wrist camera approaching cut timber log carry bail](results/wrist.png)

## Task

- Task ID: `sons-of-the-forest-log-shelter`
- Proposal: [#157](https://github.com/primorLee/Game2Sim/issues/157)
- Authors, three at most, and what each one did:
  - Junhao Chen — game rule extraction, MuJoCo 4.2.0 pine-forest clearing scene & pure-physics robot controller, procedural layout generator & invariant scanner, plans, unit tests, trial verification, and video rendering
- Others who helped: None
- Ability: Awareness of others
- Decision being tested: Respecting the patrolling Forest Raider by routing through the occluded Boulder-Screened Treeline Stealth Corridor behind the mossy outcrop ridge (`win`) instead of marching greedily across the shortest Open Central Dirt Clearing Trail (`lose`).
- Changes to the rules of the game: Keeps *Sons of the Forest*'s tree-felling -> timber-log hauling -> cabin-wall framing -> defensive gate securing loop, patrolling forest cannibal/raider trail hazard, and daytime dusk window (scaled by $\lambda = 0.1215$ from ~24 min `1440.0 s` to `175.0 s`); replaces axe-chop & placement prompts with five continuous contact-physics actions (`drive_to`, `fell_sapling`, `grasp_log`, `seat_log`, `throw_gate_latch`); leaves out melee/firearm combat, hunger/thirst meters, crafting UI, and companion orders. See [RULES.md](RULES.md).

## Environment

- Simulator and version, hardware, dependencies: MuJoCo `4.2.0` (`numpy>=1.26,<3`, `pillow>=10.0`), Python `3.12` (pure-stdlib unit tests run on Python `3.9+` with `-S`). Runs headlessly on CPU (`~4.5 s` wall time per `win` trial, `~0.3 s` per `lose` trial, `~3.2 s` per `lose_rule_off` trial on 1 core); EGL GPU rendering used only for offline preview stills and videos.
- Robot: wheeled base, gripper, 1 in total. Real Franka Emika Panda 7-DOF arm and parallel-jaw hand (`google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0, `±87/±12 Nm` joint torques, `±100 N` gripper tendon, `r_max = 0.792 m`, `grip_gap = 0..0.080 m`) mounted on a `0.50 m × 0.50 m` olive forestry wheeled rover base (matches `catalog.csv` for `sons-of-the-forest`: `wheeled`, `gripper`, `1`).
- What the policy sees:
  - **External / VLM policies** (`env/agent.py`): strictly player-visible observations (`render_camera("main_cam")` and `render_camera("wrist_cam")`, forest daylight clock, remaining time, score out of `8.0`, saplings felled, logs seated, visible gate latch state, visible raider alert warning, and robot base/arm/gripper proprioception — zero hidden ground-truth coordinates, zero seed, zero patrol timetable).
  - **Reference plans** (`policies/plans.py`): may read `env.layout` waypoints to demonstrate that every layout is solvable with identical shared skills, not that poses are inferred from pixels.
- What the policy controls:
  - Low-level (`step_control`, `100 Hz` control / `500 Hz` physics at `dt = 0.002 s`): base velocity `(vx, vy, vw)` in `m/s` and `rad/s`, 7 Panda arm joint position targets (`rad`), and gripper finger opening (`0.00..0.04 m`).
  - High-level tool interface (`env/agent.py` `TOOL_SCHEMAS` and `LogShelterAgentInterface`): `observe`, `drive_to`, `fell_sapling`, `grasp_log`, `seat_log`, `throw_gate_latch`, `wait_seconds`.
- Start and seeds: Every seed deterministically varies the stealth corridor side (`East` or `West`), Mossy Boulder Outcrop & Deadfall Ridge placement and length, South 5-bay log-cabin shelter & defensive gate X positions, campfire placement, North harvest crib offset, sapling heights and log crib slot permutation, Forest Raider patrol amplitude/speed/phase/direction, corner boulders, robot start pose, and late-afternoon sun azimuth.
  - Development & timer calibration: seeds `0..7` (excluded from `task.json`).
  - Training / tuning pool: seeds `20..99`.
  - Declared evaluation set (`task.json`): 16 seeds `100..115` (`64` trials across 4 conditions).
  - Held-out unseen test set: 16 seeds `200..215` (evaluated with `win`, kept out of `task.json` so `check_task.py` reports them on their own line).
- Your own policy: Add a function `def my_policy(env): ...` in `policies/plans.py` calling only player-visible observations (`env.render_camera("main_cam" | "wrist_cam")` and `env.game` HUD fields) plus the five shared skill methods (`env.drive_to`, `env.fell_sapling`, `env.grasp_log`, `env.seat_log`, `env.throw_gate_latch`, `env.wait_seconds`) or `step_control()`, then test it without modifying `results/trials.csv` via:
  ```bash
  python skills/game2sim/scripts/run_trials.py tasks/sons-of-the-forest-log-shelter --try my_policy --seeds 100
  ```
  For external LLM/VLM tool-calling agents, import `LogShelterAgentInterface` / `TOOL_SCHEMAS` from `env/agent.py` or start the built-in stdlib JSON HTTP server (`python -m env.agent --seed 100 --port 8765`).
- What is simplified:
  - The planar wheeled forestry rover uses damped slide/hinge joints and cannot tip over or slip on wet moss.
  - Saplings, logs, cabin posts, and boulders are rigid bodies rather than splintering wood.
  - Only one deterministic Forest Raider patrols the central clearing trail (no multi-cannibal raids, melee combat, or survival stat bars).
  - Perimeter conifer treeline, stone campfire flames, floor zone borders, status lanterns, and raider caution ring are visual-only (`contype="0" conaffinity="0"`).
  - All physical manipulation (pulling both hinged notched saplings past `65 deg`, pinching timber log carry bails, carrying upright, seating into cabin wall bays, swinging the hinged defensive gate crossbar past `45 deg`) is 100% pure MuJoCo contact and friction — zero weld constraints, zero gluing, zero teleportation.

## Run it

```bash
pip install --no-cache-dir -r tasks/sons-of-the-forest-log-shelter/env/requirements.txt
python -S -m unittest discover -s tasks/sons-of-the-forest-log-shelter/tests -t tasks/sons-of-the-forest-log-shelter
python skills/game2sim/scripts/scan_layouts.py tasks/sons-of-the-forest-log-shelter --seeds 0-159
python skills/game2sim/scripts/run_trials.py tasks/sons-of-the-forest-log-shelter --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/sons-of-the-forest-log-shelter --try shortcut --off gate_latch_enforcement --seeds 100-103
python skills/game2sim/scripts/run_trials.py tasks/sons-of-the-forest-log-shelter --replay --endings --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/sons-of-the-forest-log-shelter --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 146.64 | 8 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 3.7 | 0 | 0 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 107.5 | 8 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 175 | 7 | 87.5 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 146.48 | 8 | 100 |
<!-- /results -->

- Videos: [Winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/sons-of-the-forest-log-shelter-v1/win.mp4) · [Losing trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/sons-of-the-forest-log-shelter-v1/lose.mp4) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/sons-of-the-forest-log-shelter-v1/recordings.zip)
- What was checked in the original game, and what only in simulation:
  - Checked in simulation only: all 80 trials (64 declared across seeds `100..115` + 16 unseen `win` trials across seeds `200..215`), deterministic replay, shortcut rule-off ablation (`gate_latch_enforcement`), 160-seed layout invariant scan, and 60 s idle physical stability test.
  - Not tested: playing the winning/losing plans inside the commercial *Sons of the Forest* client, training or evaluating a learned/VLM policy, or deploying onto a physical Franka Panda rover.
- Checks that do not pass or do not apply, and why: None — all three checks pass strictly (`--strict`).

## Work record

- Human hours: ~1.0 h specification, visual QA review, and verification oversight
- What an AI assistant did, and who verified it: Implemented rules, physical detectors, procedural pine-forest layout generator, MuJoCo 4.2.0 scene & pure-physics controller, plans, unit tests, visual polish, and media scripts; every rule, asset license/checksum, preview render, unit test, layout scan, and trial check was verified programmatically and visually by Junhao Chen's automated pipeline.
- Attempts that failed, and what fixed them: See [NOTES.md](NOTES.md#failed-and-why) for all 4 measured issues and fixes (defensive gate pedestal overlap & stand clearance, Franka hand collision with high gate lug during yaw alignment, idle-arm awareness in `GateUnlatchedMonitor`, and visual polish of conifer trees, Forest Raider silhouette, and cedar timber material).
- Help from the core team: None
- Known limits: Reference plans read layout coordinates to verify physical solvability (while external policies use strictly player-visible observations in `env/agent.py`); no comparison runs were recorded inside the commercial *Sons of the Forest* client; real-world robot dynamics (wheel slip, splintering wood) are simplified.
