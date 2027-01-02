# Party Animals: Haul Candies Past a Patrolling Rival to Your Trapdoor Chute in Lollipop Factory

A mobile Franka Emika Panda manipulator must open the Blue Team's physical hinged floor trapdoor lever and haul the **Giant Swirled Lollipop (`+3 pts`)** plus **four wrapped candies (`+1 pt` each)** from the North factory conveyor into the recessed South trapdoor chute (`7 pts` target) before the round timer expires. A patrolling Red-Team Rival Brawler guards the shortest central factory corridor, charging and knocking out any hauler spotted unobstructed in its lane. The task tests **Awareness of others** under pure contact physics: routing around the Factory Divider Vat through the Safe Side Bypass Aisle (`win`) delivers all `7/7 pts` cleanly, whereas cutting greedily through the central rival lane (`lose`) results in an immediate knockout (`rival_knockout`).

![Candy factory overview from main_cam](results/preview.png)

![Panda wrist camera approaching the Giant Swirled Lollipop](results/wrist.png)

## Task

- Task ID: `party-animals-lollipop-factory`
- Proposal: [#147](https://github.com/primorLee/Game2Sim/issues/147)
- Companion robot folders:
  - [`tasks/party-animals-lollipop-factory-ur5e-allegro/`](../party-animals-lollipop-factory-ur5e-allegro/README.md) (Robot 2: Wheeled Universal Robots UR5e 6-DOF arm + Wonik Allegro 16-DOF 4-finger dexterous hand on the identical scene, layout, rules, and seeds)
  - [`tasks/party-animals-lollipop-factory-tidybot/`](../party-animals-lollipop-factory-tidybot/README.md) (Robot 3: Stanford TidyBot holonomic base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 2-finger parallel gripper on the identical scene, layout, rules, and seeds)
- Authors, three at most, and what each one did:
  - Junhao Chen — game rule extraction, MuJoCo 4.2.0 candy-factory scene & pure-physics robot controller, procedural layout generator & invariant scanner, plans, unit tests, trial verification, and video rendering
- Others who helped: None
- Ability: Awareness of others
- Decision being tested: Respecting the patrolling Red-Team Rival Brawler by routing through the occluded Safe Side Bypass Aisle behind the Factory Divider Vat (`win`) instead of driving greedily down the shortest central factory lane (`lose`).
- Scored sub-goals and kinds of action in one winning trial (excluding grasping and placing):
  - **6 physical sub-goals**: (1) pull the hinged trapdoor lever past `45 deg` to latch the double floor hatch open (`trapdoor_opened`), (2) haul and deposit `lollipop_0` (`+3 pts`), and (3–6) haul and deposit `candy_0`..`candy_3` (`+1 pt` each) to reach `7/7 pts`.
  - **Kinds of action (without grasping/placing)**: long-horizon **wheeled driving & rival-corridor avoidance** (`~82 m` round-trip navigation along the bypass aisle), **swinging/pulling a hinged lever** along a circular arc past `45 deg`, **opening a motorized dual-leaf floor trapdoor**, and **carrying/hauling heavy (`0.72 kg`) and light (`0.38 kg`) payloads** around corners under parallel-jaw friction without tripping floor-shove or ballistic-throw guards.
- Changes to the rules of the game: Keeps the *Party Animals: Lollipop Factory* small-candy vs. Giant Lollipop scoring structure (scaled to `1 pt` wrapped + `3 pts` Giant Lollipop = `7 pts` target), lever-operated floor trapdoor chute, patrolling rival knockout threat, and 3-minute round clock (scaled by $\lambda = 0.889$ to `160.0 s`); replaces player button grabs with real contact manipulation (`throw_chute_lever`, `grasp_candy`, `deposit_candy`, `drive_to`); leaves out 4v4 ragdoll combat, stamina bars, and moving conveyor belts. See [RULES.md](RULES.md).

## Environment

- Simulator and version, hardware, dependencies: MuJoCo `4.2.0` (`numpy>=1.26,<3`, `pillow>=10.0`), Python `3.12` (pure-stdlib unit tests run on Python `3.9+` with `-S`). Runs headlessly on CPU (`~4.1 s` wall time per `win` trial, `~0.4 s` per `lose` trial, `~2.8 s` per `lose_rule_off` trial on 1 core); EGL GPU rendering used only for offline preview stills and videos.
- Robot: wheeled base, gripper, 1 in total. Real Franka Emika Panda 7-DOF arm and parallel-jaw hand (`google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0, `±87/±12 Nm` joint torques, `±100 N` gripper tendon, `r_max = 0.792 m`, `grip_gap = 0..0.080 m`) mounted on a `0.50 m × 0.50 m` Blue-Team wheeled factory rover base (matches `catalog.csv` for `party-animals`: `wheeled`, `gripper`, `1`).
- What the policy sees:
  - **External / VLM policies** (`env/agent.py`): strictly player-visible observations (`render_camera("main_cam")` and `render_camera("wrist_cam")`, match clock, remaining time, current points out of `7.0`, candies delivered, visible trapdoor open/closed state, visible rival alert warning, and robot base/arm/gripper proprioception — zero hidden ground-truth poses, zero seed, zero patrol timetable).
  - **Reference plans** (`policies/plans.py`): may read `env.layout` waypoints to demonstrate that every layout is solvable with identical shared skills, not that poses are inferred from pixels.
- What the policy controls:
  - Low-level (`step_control`, `100 Hz` control / `500 Hz` physics at `dt = 0.002 s`): base velocity `(vx, vy, vw)` in `m/s` and `rad/s`, 7 Panda arm joint position targets (`rad`), and gripper finger opening (`0.00..0.04 m`).
  - High-level tool interface (`env/agent.py` `TOOL_SCHEMAS` and `LollipopFactoryAgentInterface`): `observe`, `drive_to`, `throw_chute_lever`, `grasp_candy`, `deposit_candy`, `wait_seconds`.
- Start and seeds: Every seed deterministically varies the bypass side (`East` or `West`), Factory Divider Vat placement and length, trapdoor chute & lever X positions, conveyor rack X offset, slot permutation of the Giant Lollipop and 4 wrapped candies, Rival Brawler patrol amplitude/speed/phase/direction, decorative sugar crates, robot start pose, and overhead lighting angle.
  - Development & timer calibration: seeds `0..7` (excluded from `task.json`).
  - Training / tuning pool: seeds `20..99`.
  - Declared evaluation set (`task.json`): 16 seeds `100..115` (`64` trials across 4 conditions).
  - Held-out unseen test set: 16 seeds `200..215` (evaluated with `win`, kept out of `task.json` so `check_task.py` reports them on their own line).
- Your own policy: Add a function `def my_policy(env): ...` in `policies/plans.py` calling only player-visible observations (`env.render_camera("main_cam" | "wrist_cam")` and `env.game` HUD fields) plus the shared skill methods (`env.drive_to`, `env.throw_chute_lever`, `env.grasp_candy`, `env.deposit_candy`, `env.wait_seconds`) or `step_control()`, then test it without modifying `results/trials.csv` via:
  ```bash
  python skills/game2sim/scripts/run_trials.py tasks/party-animals-lollipop-factory --try my_policy --seeds 100
  ```
  For external LLM/VLM tool-calling agents, import `LollipopFactoryAgentInterface` / `TOOL_SCHEMAS` from `env/agent.py` or run the built-in stdlib JSON HTTP server (`python -m env.agent --seed 100 --port 8765`).
- What is simplified:
  - The planar mobile base uses damped slide/hinge joints and cannot tip over or slip.
  - Candies, crates, and walls are rigid bodies rather than deformable rubbery props.
  - Only one patrolling Rival Brawler operates in the central corridor (no 4v4 ragdoll combat or stamina bars).
  - Decorative overhead sugar hoppers, candy-cane columns, floor stripes, status signal lamps, and rival caution ring are visual-only (`contype="0" conaffinity="0"`).
  - All manipulation (pulling the hinged trapdoor lever, grasping candy handles, carrying upright, dropping through the recessed trapdoor pit) is 100% pure MuJoCo contact and friction — zero weld constraints, zero gluing, zero teleportation.

## Run it

```bash
pip install --no-cache-dir -r tasks/party-animals-lollipop-factory/env/requirements.txt
python -S -m unittest discover -s tasks/party-animals-lollipop-factory/tests -t tasks/party-animals-lollipop-factory
python skills/game2sim/scripts/scan_layouts.py tasks/party-animals-lollipop-factory --seeds 0-159
python skills/game2sim/scripts/run_trials.py tasks/party-animals-lollipop-factory --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/party-animals-lollipop-factory --try shortcut --off trapdoor_lever_enforcement --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/party-animals-lollipop-factory --replay --endings --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/party-animals-lollipop-factory --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 139.03 | 7 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 8.55 | 0 | 0 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 92.62 | 7 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 160 | 0 | 0 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 139.21 | 7 | 100 |
<!-- /results -->

- Videos & review media (live MuJoCo 4.2.0 `MUJOCO_GL=egl`):
  - Robot 1 (Franka Panda): [Winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/party-animals-lollipop-factory-v1/win.mp4) · [Losing trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/party-animals-lollipop-factory-v1/lose.mp4) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/party-animals-lollipop-factory-v1/recordings.zip)
  - Robot 2 (UR5e + Allegro): [Winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-party-animals-lollipop-factory/win_ur5e_allegro.mp4) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/v2-party-animals-lollipop-factory/recordings_ur5e_allegro.zip) · [v2 review stills (`scene`, `closeup`, `robot1_work`, `robot2_work`, `model_view`)](https://github.com/yisuanwang/Game2Sim/releases/tag/v2-party-animals-lollipop-factory)
  - Robot 3 (Stanford TidyBot — Kinova Gen3 + Robotiq 2F-85): [Winning trial — seed 100 (720p, wrist PiP)](https://github.com/yisuanwang/Game2Sim/releases/download/v3-party-animals-lollipop-factory/win_tidybot.mp4) · [Action still (`robot3_work.png`)](https://github.com/yisuanwang/Game2Sim/releases/download/v3-party-animals-lollipop-factory/robot3_work.png) · [20 Hz state recordings for seeds 100–115](https://github.com/yisuanwang/Game2Sim/releases/download/v3-party-animals-lollipop-factory/recordings_tidybot.zip)
- What was checked in the original game, and what only in simulation:
  - Checked in simulation only: all 80 trials (64 declared across seeds `100..115` + 16 unseen `win` trials across seeds `200..215`), deterministic replay, shortcut rule-off ablation (`trapdoor_lever_enforcement`), 160-seed layout invariant scan, and 60 s idle physical stability test.
  - Not tested: playing the winning/losing plans inside the commercial *Party Animals* client, training or evaluating a learned/VLM policy, or deploying onto a physical Franka Panda rover.
- Checks that do not pass or do not apply, and why: None — all three checks pass strictly (`--strict`).

## Work record

- Human hours: ~1.0 h specification, visual QA review, and verification oversight
- What an AI assistant did, and who verified it: Implemented rules, physical detectors, procedural candy-factory layout generator, MuJoCo 4.2.0 scene & pure-physics controller, plans, unit tests, visual polish, and media scripts; every rule, asset license/checksum, preview render, unit test, layout scan, and trial check was verified programmatically and visually by Junhao Chen's automated pipeline.
- Attempts that failed, and what fixed them: See [NOTES.md](NOTES.md#failed-and-why) for all 7 measured issues and fixes (initial layout clearance bounds, trapdoor leaf hinge binding, chute deposit reach, damped Panda descent lag + North rail hand collision, 5th-candy chute spacing, direct-approach braking overshoot in `lose_rule_off`, and early render overexposure + `wrist_cam`/beacon alignment).
- Help from the core team: None
- Known limits: Reference plans read layout coordinates to verify physical solvability (while external policies use strictly player-visible observations in `env/agent.py`); no comparison runs were recorded inside the commercial *Party Animals* client; real-world robot dynamics (wheel slip, soft-body candy deformation) are simplified.
