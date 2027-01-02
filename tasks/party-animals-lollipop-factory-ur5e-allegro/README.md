# Party Animals: Haul Candies Past a Patrolling Rival to Your Trapdoor Chute in Lollipop Factory (UR5e + Allegro Dexterous Hand)

A mobile **Universal Robots UR5e 6-DOF arm + Wonik Allegro 16-DOF 4-finger dexterous right hand** must open the Blue Team's physical hinged floor trapdoor lever and haul the **Giant Swirled Lollipop (`+3 pts`)** plus **four wrapped candies (`+1 pt` each)** from the North factory conveyor into the recessed South trapdoor chute (`7 pts` target) before the round timer expires. A patrolling Red-Team Rival Brawler guards the shortest central factory corridor, charging and knocking out any hauler spotted unobstructed in its lane. This is Robot 2 (`wheeled` + `dexterous`) on the exact same scene, layout, rules, seeds, and scoring as Robot 1 ([`tasks/party-animals-lollipop-factory/`](../party-animals-lollipop-factory/README.md), Wheeled Franka Emika Panda parallel gripper).

![Candy factory overview from main_cam — UR5e + Allegro hauling Giant Lollipop](results/preview.png)

![Allegro 4-finger dexterous hand eye-in-hand camera gripping the Giant Swirled Lollipop handle](results/wrist.png)

## Task

- Task ID: `party-animals-lollipop-factory-ur5e-allegro`
- Proposal: [#147](https://github.com/primorLee/Game2Sim/issues/147)
- Companion robot folders:
  - [`tasks/party-animals-lollipop-factory/`](../party-animals-lollipop-factory/README.md) (Robot 1: Wheeled Franka Emika Panda 7-DOF + 2-finger parallel gripper)
  - [`tasks/party-animals-lollipop-factory-tidybot/`](../party-animals-lollipop-factory-tidybot/README.md) (Robot 3: Stanford TidyBot holonomic base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 2-finger parallel gripper)
- Authors, three at most, and what each one did:
  - Junhao Chen — game rule extraction, MuJoCo 4.2.0 candy-factory scene, UR5e + Wonik Allegro pure-physics bilateral 4-finger contact controller, procedural layout generator & invariant scanner, plans, unit tests, trial verification, self-audit, and live MuJoCo media rendering
- Others who helped: None
- Ability: Awareness of others
- Decision being tested: Respecting the patrolling Red-Team Rival Brawler by routing around the solid Factory Divider Vat through the occluded Safe Side Bypass Aisle (`win`) instead of driving greedily down the shortest central factory lane (`lose`).
- Scored sub-goals and kinds of action in one winning trial (excluding grasping and placing):
  - **6 physical sub-goals**: (1) pull the hinged trapdoor lever past `45 deg` to latch the double floor hatch open (`trapdoor_opened`), (2) haul and deposit `lollipop_0` (`+3 pts`), and (3–6) haul and deposit `candy_0`..`candy_3` (`+1 pt` each) to reach `7/7 pts`.
  - **Kinds of action (without grasping/placing)**: long-horizon **wheeled driving & obstacle/rival-corridor avoidance** (`~82 m` round-trip navigation along the bypass aisle), **swinging/pulling a hinged lever** along a circular arc past `45 deg`, **opening a motorized dual-leaf floor trapdoor**, and **carrying/hauling heavy (`0.72 kg`) and light (`0.38 kg`) rigid payloads** smoothly around tight corners under bilateral 4-finger friction without tripping floor-shove or ballistic-throw guards.
- Changes to the rules of the game: Identical to Robot 1 — keeps the *Party Animals: Lollipop Factory* small-candy vs. Giant Lollipop scoring structure (`1 pt` wrapped + `3 pts` Giant Lollipop = `7 pts` target), lever-operated floor trapdoor chute, patrolling rival knockout threat, and 3-minute round clock (scaled by $\lambda = 0.889$ to `160.0 s`); replaces button grabs with real bilateral 4-finger contact manipulation (`throw_chute_lever`, `grasp_candy`, `deposit_candy`, `drive_to`); leaves out 4v4 ragdoll combat, stamina bars, and moving conveyor belts. See [RULES.md](RULES.md).

## Environment

- Simulator and version, hardware, dependencies: MuJoCo `4.2.0` (`numpy>=1.26,<3`, `pillow>=10.0`), Python `3.12` (pure-stdlib unit tests run on Python `3.9+` with `-S`). Runs headlessly on CPU (`~4.5 s` wall time per `win` trial, `~0.4 s` per `lose` trial, `~3.1 s` per `lose_rule_off` trial on 1 core); EGL GPU rendering used only for live preview stills and videos.
- Robot: wheeled base, dexterous hand, 1 in total. Real **Universal Robots UR5e 6-DOF arm** + **Wonik Allegro 16-DOF 4-finger dexterous right hand** (`google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, BSD-3-Clause, `±150/±28 Nm` arm torques, `±1.1 Nm` per finger joint, measured `r_max = 0.947 m`, measured open/closed aperture `0.2044 m / 0.0238 m`) mounted on the exact same `0.50 m × 0.50 m` Blue-Team wheeled factory rover as Robot 1.
- What the policy sees:
  - **External / VLM policies** (`env/agent.py`): strictly player-visible observations (`render_camera("main_cam")` and `render_camera("wrist_cam")` from the live MuJoCo renderer, match clock, remaining time, current points out of `7.0`, candies delivered, visible trapdoor open/closed state, visible rival alert warning, and robot base/6-DOF arm/16-DOF hand proprioception — zero hidden ground-truth poses, zero seed, zero patrol timetable).
  - **Reference plans** (`policies/plans.py`, byte-identical to Robot 1): read `env.layout` waypoints to demonstrate that every layout is solvable with identical shared skills, not that poses are inferred from pixels.
- What the policy controls:
  - Low-level (`step_control`, `100 Hz` control / `500 Hz` physics at `dt = 0.002 s`): base velocity `(vx, vy, vw)` in `m/s` and `rad/s`, 6 UR5e arm joint position targets (`rad`), and 16 Wonik Allegro finger joint position targets (`rad`).
  - High-level tool interface (`env/agent.py` `TOOL_SCHEMAS` and `LollipopFactoryAgentInterface`): `observe`, `drive_to`, `throw_chute_lever`, `grasp_candy`, `deposit_candy`, `wait_seconds`.
- Start and seeds: Identical procedural layout generator and seed splits to Robot 1 — every seed deterministically varies bypass side (`East`/`West`), Factory Divider Vat placement and length, trapdoor chute & lever X positions, conveyor rack X offset, candy slot permutation, Rival Brawler patrol parameters, decorative crates, robot start pose, and skylight azimuth.
  - Declared evaluation set (`task.json`): 16 seeds `100..115` (`64` trials across 4 conditions).
  - Held-out unseen test set: 16 seeds `200..215` (evaluated with `win`, kept out of `task.json` so `check_task.py` reports them on their own line).
- Your own policy: Add `def my_policy(env): ...` in `policies/plans.py` calling only player-visible observations (`env.render_camera("main_cam" | "wrist_cam")` and `env.game` HUD fields) plus the shared skills (`env.drive_to`, `env.throw_chute_lever`, `env.grasp_candy`, `env.deposit_candy`, `env.wait_seconds`) or `step_control()`, then run:
  ```bash
  python skills/game2sim/scripts/run_trials.py tasks/party-animals-lollipop-factory-ur5e-allegro --try my_policy --seeds 100
  ```
- What is simplified:
  - Identical physics scope to Robot 1: planar wheeled base uses damped slide/hinge joints and cannot tip or slip; candies, crates, and walls are rigid bodies rather than soft rubbery props; single patrolling Rival Brawler in the central corridor; decorative sugar hoppers, candy-cane columns, floor stripes, status signal lamps, and rival caution ring are visual-only (`contype="0" conaffinity="0"`).
  - All manipulation (pulling the hinged lever, 4-finger + opposing thumb bilateral contact grasp with `thumb_con >= 1` and `finger_con >= 1`, carrying upright, zero-flick symmetric drop into the recessed pit) is 100% pure MuJoCo contact and friction — zero weld constraints, zero gluing, zero teleportation.

## Run it

```bash
pip install --no-cache-dir -r tasks/party-animals-lollipop-factory-ur5e-allegro/env/requirements.txt
python -S -m unittest discover -s tasks/party-animals-lollipop-factory-ur5e-allegro/tests -t tasks/party-animals-lollipop-factory-ur5e-allegro
python skills/game2sim/scripts/scan_layouts.py tasks/party-animals-lollipop-factory-ur5e-allegro --seeds 0-159
python skills/game2sim/scripts/run_trials.py tasks/party-animals-lollipop-factory-ur5e-allegro --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/party-animals-lollipop-factory-ur5e-allegro --try shortcut --off trapdoor_lever_enforcement --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/party-animals-lollipop-factory-ur5e-allegro --replay --only win --seeds 100
python skills/game2sim/scripts/check_task.py tasks/party-animals-lollipop-factory-ur5e-allegro --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 147.23 | 7 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 8.66 | 0 | 0 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 100.73 | 7 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 160 | 0 | 0 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 147.45 | 7 | 100 |
<!-- /results -->

- Videos & recordings (live MuJoCo 4.2.0 `MUJOCO_GL=egl`):
  - Robot 3 (Stanford TidyBot — Kinova Gen3 + Robotiq 2F-85): [Winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v3-party-animals-lollipop-factory/win_tidybot.mp4) · [Action still (`robot3_work.png`)](https://github.com/yisuanwang/Game2Sim/releases/download/v3-party-animals-lollipop-factory/robot3_work.png) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/v3-party-animals-lollipop-factory/recordings_tidybot.zip)
  - Robot 2 (UR5e + Allegro): [Winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-party-animals-lollipop-factory/win_ur5e_allegro.mp4) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/v2-party-animals-lollipop-factory/recordings_ur5e_allegro.zip)
  - Robot 1 (Franka Panda): [Winning trial — seed 100](https://github.com/yisuanwang/Game2Sim/releases/download/party-animals-lollipop-factory-v1/win.mp4) · [Losing trial — seed 100](https://github.com/yisuanwang/Game2Sim/releases/download/party-animals-lollipop-factory-v1/lose.mp4) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/party-animals-lollipop-factory-v1/recordings.zip)
- What was checked in the original game, and what only in simulation:
  - Checked in simulation only: all 80 Robot 2 trials (`64` declared across seeds `100..115` + `16` unseen `win` trials across seeds `200..215`), deterministic replay, shortcut rule-off ablation (`trapdoor_lever_enforcement`), 160-seed layout invariant scan, and 60 s idle physical stability test.
  - Not tested: playing the winning/losing plans inside the commercial *Party Animals* client, evaluating an external VLM policy, or deploying onto physical UR5e + Allegro hardware.
- Checks that do not pass or do not apply, and why: None — all three checks pass strictly (`--strict`).

## Work record

- Human hours: ~1.5 h total across Robot 1 + Robot 2 specification, visual QA review, self-audit, and verification oversight
- What an AI assistant did, and who verified it: Implemented the UR5e + Wonik Allegro MJCF integration, 6-DOF IK and 16-DOF bilateral 4-finger contact grasp/release controller, live MuJoCo review stills and video pipeline, unit tests, and 10-question self-audit; every check, asset license/checksum, render, unit test, and trial run was verified programmatically and visually by Junhao Chen.
- Attempts that failed, and what fixed them: See [NOTES.md](NOTES.md#failed-and-why) for all 5 measured UR5e + Allegro issues and fixes (initial `_hand_down_mat` `det = -1` reflection bug, extended `Q_HOME` pedestal collision, high `zoff = +0.025 m` thumb lift-off during turns, fast/asymmetric finger release triggering `candy_thrown`, and `znear = 0.03` clipping in `wrist_cam`).
- Help from the core team: None
- Known limits: Reference plans read layout coordinates to verify physical solvability (while external policies use strictly player-visible observations in `env/agent.py`); no comparison runs were recorded inside the commercial *Party Animals* client; candies are rigid bodies rather than soft rubbery props.
