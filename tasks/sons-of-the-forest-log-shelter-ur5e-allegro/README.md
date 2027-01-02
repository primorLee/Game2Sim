# Sons of the Forest: Log Shelter — UR5e + Wonik Allegro 4-Finger Dexterous Hand

A wheeled **Universal Robots UR5e** 6-DOF arm fitted with a **Wonik Allegro** 16-DOF 4-finger dexterous hand must build and secure a defensive log shelter in a sunlit pine forest clearing before dusk (`175.0 s`): physically fell **2 notched young pine saplings** on hinged stumps (`+1 pt` each), haul **5 cut timber logs** (`2` fresh sapling logs + `3` timber crib logs) from the North harvest edge into the **South 5-bay log-cabin shelter wall frame** (`+1 pt` each) using pure bilateral 4-finger contact (`thumb_con >= 1` and `finger_con >= 1`, zero welds), and physically swing the **hinged defensive shelter gate crossbar** past `45 deg` (`+1 pt`, **`8 pts` target**). A patrolling **Forest Raider** scouts the shortest **Open Central Dirt Clearing Trail**, sprinting to ambush any builder spotted unobstructed in the open.

**Three robots of different models play this exact same level** (identical scene, props, rules, scoring, seeds, and win/lose/shortcut decisions):
1. **Robot 1**: Wheeled **Franka Emika Panda** 7-DOF arm + parallel-jaw gripper ([`sons-of-the-forest-log-shelter`](../sons-of-the-forest-log-shelter/README.md))
2. **Robot 2 (this folder)**: Wheeled **Universal Robots UR5e** 6-DOF arm + **Wonik Allegro** 16-DOF 4-finger dexterous hand (`sons-of-the-forest-log-shelter-ur5e-allegro`)
3. **Robot 3**: **Stanford TidyBot** (holonomic mobile base + **Kinova Gen3** 7-DOF arm + **Robotiq 2F-85** 2-finger gripper) ([`sons-of-the-forest-log-shelter-tidybot`](../sons-of-the-forest-log-shelter-tidybot/README.md))

![Pine forest clearing overview from main_cam — UR5e + Allegro carrying timber log along stealth corridor](results/preview.png)

![UR5e + Allegro wrist camera approaching cut timber log carry bail](results/wrist.png)

## Task

- Task ID: `sons-of-the-forest-log-shelter-ur5e-allegro`
- Proposal: [#157](https://github.com/primorLee/Game2Sim/issues/157)
- Authors, three at most, and what each one did:
  - Junhao Chen — game rule extraction, MuJoCo 4.2.0 pine-forest clearing scene, UR5e + Wonik Allegro 16-DOF pure-contact controller & IK integration, procedural layout generator & invariant scanner, plans, unit tests, trial verification, and live-MuJoCo media rendering
- Others who helped: None
- Ability: Awareness of others
- Decision being tested: Respecting the patrolling Forest Raider by routing through the occluded Boulder-Screened Treeline Stealth Corridor behind the mossy outcrop ridge (`win`) instead of marching greedily across the shortest Open Central Dirt Clearing Trail (`lose`).
- Scored sub-goals and action kinds in one winning trial (excluding grasping and placing):
  - **8 scored sub-goals**: `2` notched young pine saplings felled (`+1 pt` each) + `5` cut timber logs seated in the 5 shelter wall bays (`+1 pt` each) + `1` hinged defensive shelter gate crossbar latched (`+1 pt`).
  - **3 non-grasp/place action kinds**: (1) **driving / stealth navigation** around boulders and through the occluded treeline corridor behind the mossy outcrop ridge to evade the patrolling Forest Raider's line of sight, (2) **pulling / felling** the two hinged notched pine saplings on their stumps past `65 deg`, and (3) **swinging / latching** the hinged defensive shelter gate crossbar past `45 deg`. *(Grasping and placing the 5 timber logs are excluded from the action-kind count.)*
- Changes to the rules of the game: Identical to Robot 1 (`sons-of-the-forest-log-shelter`) — keeps *Sons of the Forest*'s tree-felling -> timber-log hauling -> cabin-wall framing -> defensive gate securing loop, patrolling forest cannibal/raider trail hazard, and daytime dusk window (`175.0 s`, $\lambda = 0.1215$); replaces axe-chop & placement prompts with five continuous contact-physics actions (`drive_to`, `fell_sapling`, `grasp_log`, `seat_log`, `throw_gate_latch`); leaves out melee/firearm combat, hunger/thirst meters, crafting UI, and companion orders. See [RULES.md](RULES.md).

## Environment

- Simulator and version, hardware, dependencies: MuJoCo `4.2.0` (`numpy>=1.26,<3`, `pillow>=10.0`), Python `3.12` (pure-stdlib unit tests run on Python `3.9+` with `-S`). Runs headlessly on CPU (`~5.5 s` wall time per `win` trial, `~0.4 s` per `lose` trial, `~4.1 s` per `lose_rule_off` trial on 1 core); single live MuJoCo `mujoco.Renderer` (`MUJOCO_GL=egl`) renders both model observations and offline stills/videos (never Blender).
- Robot: wheeled base, dexterous hand, 1 in total. Real **Universal Robots UR5e** 6-DOF arm (`±150 Nm` J1–3 / `±28 Nm` J4–6) fitted with a **Wonik Allegro** 16-DOF 4-finger dexterous right hand (`±1.1 Nm` × 16 finger actuators, `204.4 mm` tip-to-tip open aperture / `22.3 mm` closed, `r_max = 1.045 m`, both from `google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, BSD-3-Clause) mounted on a `0.50 m × 0.50 m` olive forestry wheeled rover base. Grasp detection requires genuine bilateral thumb + finger contact (`thumb_con >= 1` and `finger_con >= 1`) with zero welds, zero gluing, and zero teleportation.
- What the policy sees:
  - **External / VLM policies** (`env/agent.py`): strictly player-visible observations (`render_camera("main_cam")` and `render_camera("wrist_cam")`, forest daylight clock, remaining time, score out of `8.0`, saplings felled, logs seated, visible gate latch state, visible raider alert warning, and robot base/arm/hand proprioception — zero hidden ground-truth coordinates, zero seed, zero patrol timetable).
  - **Reference plans** (`policies/plans.py`): may read `env.layout` waypoints to demonstrate that every layout is solvable with identical shared skills, not that poses are inferred from pixels.
- What the policy controls:
  - Low-level (`step_control`, `100 Hz` control / `500 Hz` physics at `dt = 0.002 s`): base velocity `(vx, vy, vw)` in `m/s` and `rad/s`, 6 UR5e arm joint position targets (`rad`), and 16 Wonik Allegro finger joint targets (`rad`).
  - High-level tool interface (`env/agent.py` `TOOL_SCHEMAS` and `LogShelterAgentInterface`): `observe`, `drive_to`, `fell_sapling`, `grasp_log`, `seat_log`, `throw_gate_latch`, `wait_seconds`.
- Start and seeds: Exact same procedural layout generator (`env/layout.py`) and seed splits as Robot 1:
  - Development & timer calibration: seeds `0..7` (excluded from `task.json`).
  - Training / tuning pool: seeds `20..99`.
  - Declared evaluation set (`task.json`): 16 seeds `100..115` (`64` trials across 4 conditions).
  - Held-out unseen test set: 16 seeds `200..215` (evaluated with `win`, kept out of `task.json`).
- Your own policy: Add `def my_policy(env): ...` in `policies/plans.py` and run:
  ```bash
  python skills/game2sim/scripts/run_trials.py tasks/sons-of-the-forest-log-shelter-ur5e-allegro --try my_policy --seeds 100
  ```
- What is simplified:
  - The planar wheeled forestry rover uses damped slide/hinge joints and cannot tip over or slip on wet moss.
  - Saplings, logs, cabin posts, and boulders are rigid bodies rather than splintering wood.
  - Only one deterministic Forest Raider patrols the central clearing trail (no multi-cannibal raids, melee combat, or survival stat bars).
  - Perimeter conifer treeline, stone campfire flames, floor zone borders, status lanterns, and raider caution ring are visual-only (`contype="0" conaffinity="0"`).
  - All physical manipulation (pulling both hinged notched saplings past `65 deg`, pinching timber log carry bails with opposing Allegro thumb + index/middle tripod contacts, carrying upright, seating into cabin wall bays, swinging the hinged defensive gate crossbar past `45 deg`) is 100% pure MuJoCo contact and friction — zero weld constraints, zero gluing, zero teleportation.

## Run it

```bash
pip install --no-cache-dir -r tasks/sons-of-the-forest-log-shelter-ur5e-allegro/env/requirements.txt
python -S -m unittest discover -s tasks/sons-of-the-forest-log-shelter-ur5e-allegro/tests -t tasks/sons-of-the-forest-log-shelter-ur5e-allegro
python skills/game2sim/scripts/scan_layouts.py tasks/sons-of-the-forest-log-shelter-ur5e-allegro --seeds 0-159
python skills/game2sim/scripts/run_trials.py tasks/sons-of-the-forest-log-shelter-ur5e-allegro --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/sons-of-the-forest-log-shelter-ur5e-allegro --try shortcut --off gate_latch_enforcement --seeds 100-103
python skills/game2sim/scripts/run_trials.py tasks/sons-of-the-forest-log-shelter-ur5e-allegro --replay --endings --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/sons-of-the-forest-log-shelter-ur5e-allegro --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 157.49 | 8 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 3.71 | 0 | 0 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 118.06 | 8 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 175 | 7 | 87.5 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 157.23 | 8 | 100 |
<!-- /results -->

- Videos & recordings (single live MuJoCo `MUJOCO_GL=egl` renderer):
  - Robot 2 (this folder, UR5e + Allegro): [Winning trial — seed 100 (720p, wrist PiP + HUD)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-sons-of-the-forest-log-shelter/win_ur5e_allegro.mp4) · [20 Hz state recordings (seeds 100–115 + lose-100)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-sons-of-the-forest-log-shelter/recordings_ur5e_allegro.zip)
  - Companion robots: [Robot 1 (Panda) win.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/sons-of-the-forest-log-shelter-v1/win.mp4) · [Robot 1 lose.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/sons-of-the-forest-log-shelter-v1/lose.mp4) · [Robot 3 (TidyBot) win_tidybot.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/v2-sons-of-the-forest-log-shelter/win_tidybot.mp4)
  - Live MuJoCo stills (`v2` release): [scene.png](https://github.com/yisuanwang/Game2Sim/releases/download/v2-sons-of-the-forest-log-shelter/scene.png) · [closeup.png](https://github.com/yisuanwang/Game2Sim/releases/download/v2-sons-of-the-forest-log-shelter/closeup.png) · [robot2_work.png](https://github.com/yisuanwang/Game2Sim/releases/download/v2-sons-of-the-forest-log-shelter/robot2_work.png) · [model_view.png](https://github.com/yisuanwang/Game2Sim/releases/download/v2-sons-of-the-forest-log-shelter/model_view.png)
- What was checked in the original game, and what only in simulation:
  - Checked in simulation only: all 80 trials (64 declared across seeds `100..115` + 16 unseen `win` trials across seeds `200..215`), deterministic replay (`12/12` identical), shortcut rule-off ablation (`gate_latch_enforcement`), 160-seed layout invariant scan (`0` problems), and 60 s idle physical stability test.
  - Not tested: playing inside the commercial *Sons of the Forest* client, training/evaluating a learned policy, or deploying onto a physical UR5e + Allegro rover.
- Checks that do not pass or do not apply, and why: None — all three checks pass strictly (`--strict`).

## Work record

- Human hours: ~1.5 h specification, multi-robot visual QA review, and verification oversight (shared across all 3 robot folders)
- What an AI assistant did, and who verified it: Adapted `env/scene.py` and `env/sim.py` to integrate the Universal Robots UR5e 6-DOF arm and Wonik Allegro 16-DOF 4-finger dexterous hand under pure bilateral contact physics while keeping the exact same scene, rules, scoring, and seeds as Robot 1; verified via 35 unit tests, 160-seed layout scan, 80-trial verification, 12-trial deterministic replay, and visual inspection of all stills.
- Attempts that failed, and what fixed them: See [NOTES.md](NOTES.md#failed-and-why) for all measured UR5e + Allegro failures and fixes (reflection bug in `_hand_down_mat`, 3-finger vs. symmetric tripod roll torque, thumb contact retention during rapid turns, thumb snagging on bail lift, mid-air bay placement overshoot, and `wrist_cam` orientation & near-plane clipping).
- Help from the core team: None
- Known limits: Reference plans read layout coordinates to verify physical solvability (while external policies use strictly player-visible observations in `env/agent.py`); no comparison runs were recorded inside the commercial *Sons of the Forest* client; real-world robot dynamics (wheel slip, splintering wood) are simplified.
