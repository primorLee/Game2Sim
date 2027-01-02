# Left 4 Dead 2: Scavenge Generator Fueling

A single wheeled Franka Emika Panda manipulator must collect five bright-yellow fuel jerrycans across a pillared concrete garage atrium, carry each by real finger-pad friction to a diesel generator, pour fuel continuously into its intake funnel, and pull the hinged starter lever before the Scavenge countdown clock expires. The challenge is **Awareness of others**: a physical patrolling Infected sweeps the central corridor with a 3D ray-cast line-of-sight cone and a movement-noise hearing sphere, forcing the robot to flank behind concrete piers and time each apron run rather than driving the shortest path. A perfect score (`source_score = 6`, `benchmark_score = 100`) means all five jerrycans were poured and the generator was started with zero melee strikes from the Infected.

![Atrium overview during generator fueling](results/preview.png)

*Main third-person view (`main_cam`, seed `100`): wheeled Franka Panda pouring a yellow jerrycan into the red diesel generator intake while the patrolling Infected sweeps the central lane.*

![Wrist camera approaching jerrycan handle](results/wrist.png)

*Robot wrist camera (`wrist_cam`, seed `100`): both Panda fingers aligned directly above a jerrycan's recessed parallel top handle prior to friction grasp.*

## Task

- **Task ID**: `left-4-dead-2-scavenge-generator`
- **Companion robot folders**:
  - [`tasks/left-4-dead-2-scavenge-generator-ur5e-allegro`](../left-4-dead-2-scavenge-generator-ur5e-allegro) (Wheeled Universal Robots UR5e 6-DOF + 16-DOF Wonik Allegro Right Hand, `dexterous` hand on the exact same scene, rules, seeds, and scoring)
  - [`tasks/left-4-dead-2-scavenge-generator-tidybot`](../left-4-dead-2-scavenge-generator-tidybot) (Stanford TidyBot holonomic base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 parallel gripper on the exact same scene, rules, seeds, and scoring)
- **Proposal**: [primorLee/Game2Sim#118](https://github.com/primorLee/Game2Sim/issues/118)
- **Authors**: `@yisuanwang` (Junhao Chen) — task specification, rules/detectors, procedural atrium scene, physics integration, reference plans, agent interface, evaluation, and videos.
- **Others who helped**: None.
- **Ability**: Awareness of others
- **Scored sub-goals per winning trial**: `6` (`5` fuel jerrycans collected and continuously poured into the generator intake funnel + `1` physical hinged starter lever pull; exceeds the `>= 5` requirement).
- **Kinds of physical action (excluding grasping and placing)**: `3` (`drive` the wheeled base around concrete piers while timing patrol gaps, `pour` by lifting and tilting `>= 55°` over the intake funnel continuously for `3.5 s`, and `pull` the hinged ignition lever past `0.65 rad`; meets the `>= 3` requirement without counting grasping or placing).
- **Decision being tested**: Whether to detour behind concrete structural piers and wait for a safe patrol opening before entering watched lanes and the generator apron, rather than taking the shortest path through the central corridor.
- **Changes to the rules of the game**: Scaled from 4 survivors / 16 cans to 1 mobile manipulator / 5 cans plus a physical starter lever pull (`6` total scored sub-goals), with all Scavenge timers uniformly scaled by `1.75×` (`157.5 s` initial clock, `+35.0 s` capped bonus per poured can, `3.5 s` continuous pour). See the complete rule-by-rule table with sources in [RULES.md](RULES.md).

## Environment

- **Simulator and version, hardware, dependencies**: MuJoCo `4.2.0` (`mujoco>=4.2.0`, `numpy>=2.0`, `pillow>=10.0` in `env/requirements.txt`), Python `3.12`. Runs purely on CPU (`~5–12 s` wall-clock per trial on a single CPU core; all 64 evaluation trials finish in `< 4 min` on GitHub `ubuntu-24.04`). Offscreen rendering uses `MUJOCO_GL=egl` (GPU) or `MUJOCO_GL=osmesa` (CPU).
- **Robot**: One wheeled omnidirectional mobile base (`0.50 m × 0.50 m`, `34.0 kg`, velocity-controlled `base_x`/`base_y` slide joints + `base_yaw` hinge joint) carrying a real 7-DOF **Franka Emika Panda** arm and two-finger parallel gripper (`17.5 kg`, Apache-2.0 meshes from `google-deepmind/mujoco_menagerie`, bundled in `env/panda/`). Matches the catalog (`wheeled`, `gripper`, `1`).
- **What the policy sees**: Public agent observations (`env/agent.py`) provide only RGB renders from `main_cam` (`640×360` / `1280×720`) and `wrist_cam` (`320×240` / `640×480`), robot proprioception (`base_xy`, `base_yaw`, `base_speed_mps`, 7 joint angles `arm_q`, `finger_gap_m`), and player-visible HUD fields (`seconds`, `clock_s`, `cans_poured`, `quota`, `health`, `score`, `generator_started`, `infected_alert_warning`, `over`, `completed`, `timed_out`). Hidden seed parameters, layouts, and ground-truth patrol timetables are never exposed through `env/agent.py`.
- **What the policy controls**: Low-level control runs at `100 Hz` (`DT_CTRL = 0.01 s`, `5` physics substeps at `dt = 0.002 s`): mobile base velocity commands `(vx, vy, vyaw)` in `m/s` and `rad/s`, 7 arm joint position targets `arm_q` (`rad`), and parallel finger opening target `grip` (`0.00–0.04 m` per finger, `60 N/finger`). High-level skills (`drive_to`, `grasp_can`, `pour_at_generator`, `pull_lever`, `wait_seconds`) execute exclusively through these actuators.
- **Start and seeds**: Each seed deterministically randomizes the robot's sheltered start corner (SW or SE bay), concrete pier jitter, generator lateral offset, 5 jerrycan bay positions and yaws, 3 movable wooden crate placements, and the Infected's patrol speed (`0.50–0.56 m/s`), loop direction (CW/CCW), and initial phase.
  - **Development seeds**: `0–15` (used for building and tuning; never reported as evaluation).
  - **Evaluation seeds**: `100–115` (listed in `task.json`, reported in `results/trials.csv`).
  - **Held-out new seeds**: `200–215` (kept out of `task.json`, evaluated once with the frozen winning plan).
  - **Layout scan seeds**: `0–159` (`results/layouts.csv`, `0` geometric faults across all 160 seeds).
- **Your own policy**: Connect a Python policy function in `policies/plans.py` and run `python skills/game2sim/scripts/run_trials.py tasks/left-4-dead-2-scavenge-generator --try <plan_name>`, or drive the environment interactively via the VLM / embodied-agent interface in `env/agent.py`:

```python
from env.agent import ScavengeAgentInterface

agent = ScavengeAgentInterface(seed=100, render_images=True)
obs = agent.observe()  # main_cam_png_base64, wrist_cam_png_base64, hud, robot, instruction
res = agent.call_tool("drive_to", x=-4.8, y=-2.0, allow_central=False)
res = agent.call_tool("grasp_can", can_name="can_0")
res = agent.call_tool("pour_at_generator")
res = agent.call_tool("pull_lever")
agent.close()
```

Or launch the built-in JSON HTTP server (`GET /tools`, `GET /observe`, `POST /tool`):

```bash
python -c "from env.agent import serve_http; serve_http(port=8765, seed=100)"
```

- **What is simplified**:
  - The wheeled base moves on planar `slide` + `hinge` joints (`base_x`, `base_y`, `base_yaw`) rather than individually driven caster wheels, so the base cannot tip over or skid on uneven floor cracks.
  - Liquid fuel flow is represented by continuous spout-inside-funnel geometry (`tilt >= 55°` for `3.5 s`) rather than fluid particles; fuel cannot splash or ignite.
  - Jerrycan mass stays fixed at `0.85 kg` before and after pouring, and cans cannot dent, leak, or explode.
  - The patrolling Infected moves on planar `slide` + `hinge` joints with a rigid collision cylinder rather than legged bipedal walking, and its floor vision-cone arc and generator LED indicator are drawn purely as visual aids (`contype="0" conaffinity="0"`).
  - The reference winning plan (`flank_and_pour`) queries `env`'s analytic patrol predictor to represent a player watching the Infected's periodic corridor loop; external models should use `env/agent.py`, which exposes only rendered camera frames and public HUD readouts.

## Run it

```bash
pip install -r tasks/left-4-dead-2-scavenge-generator/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/left-4-dead-2-scavenge-generator --try nothing  # one round in which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/left-4-dead-2-scavenge-generator --replay --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/left-4-dead-2-scavenge-generator
```

To run the pure-Python unit tests without a simulator (matching CI) or the full suite with MuJoCo:

```bash
(cd tasks/left-4-dead-2-scavenge-generator && python3 -S -m unittest discover -s tests -t .)
(cd tasks/left-4-dead-2-scavenge-generator && python -m unittest discover -s tests -t .)
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `flank_and_pour` | 16/16 | 0 | 268.73 | 6 | 100 |
| Losing plan | `direct_run` | 0/16 | 0 | 34.13 | 0.88 | 9 |
| Losing plan, tested rule off | `direct_run` | 16/16 | 0 | 148.29 | 6 | 100 |
| Shortcut | `toss_and_skip` | 0/16 | 15 | 150.29 | 0 | 0 |
| Winning plan, new seeds | `flank_and_pour` | 16/16 | 0 | 265.76 | 6 | 100 |
<!-- /results -->

- **Videos & 20 Hz full-state recordings** (verified by [`results/artifacts.sha256`](results/artifacts.sha256), hosted on GitHub Release [`left-4-dead-2-scavenge-generator-v1`](https://github.com/yisuanwang/Game2Sim/releases/tag/left-4-dead-2-scavenge-generator-v1)):
  - **Winning trial video (seed `100`, `flank_and_pour`)**: [`win.mp4`](https://github.com/yisuanwang/Game2Sim/releases/download/left-4-dead-2-scavenge-generator-v1/win.mp4) (`1280×720` H.264, `wrist_cam` PiP, HUD bar, `2×` on long outer-lane drives returning to `1×` at least `2 s` before every grasp, pour, and lever pull).
  - **Losing trial video (seed `100`, `direct_run`)**: [`lose.mp4`](https://github.com/yisuanwang/Game2Sim/releases/download/left-4-dead-2-scavenge-generator-v1/lose.mp4) (`1280×720` H.264, `wrist_cam` PiP, HUD bar, full `1×` coverage of alert, chase, melee strikes dropping the held jerrycan, and incapacitation).
  - **20 Hz `.jsonl.gz` recordings (seeds `100–115` win + seed `100` lose)**: [`recordings.zip`](https://github.com/yisuanwang/Game2Sim/releases/download/left-4-dead-2-scavenge-generator-v1/recordings.zip).
  - **Companion UR5e + Allegro release & live MuJoCo `v2` stills** ([`v2-left-4-dead-2-scavenge-generator`](https://github.com/yisuanwang/Game2Sim/releases/tag/v2-left-4-dead-2-scavenge-generator)): [`scene.png`](https://github.com/yisuanwang/Game2Sim/releases/download/v2-left-4-dead-2-scavenge-generator/scene.png), [`closeup.png`](https://github.com/yisuanwang/Game2Sim/releases/download/v2-left-4-dead-2-scavenge-generator/closeup.png), [`robot1_work.png`](https://github.com/yisuanwang/Game2Sim/releases/download/v2-left-4-dead-2-scavenge-generator/robot1_work.png), [`robot2_work.png`](https://github.com/yisuanwang/Game2Sim/releases/download/v2-left-4-dead-2-scavenge-generator/robot2_work.png), [`model_view.png`](https://github.com/yisuanwang/Game2Sim/releases/download/v2-left-4-dead-2-scavenge-generator/model_view.png), [`win_ur5e_allegro.mp4`](https://github.com/yisuanwang/Game2Sim/releases/download/v2-left-4-dead-2-scavenge-generator/win_ur5e_allegro.mp4), and [`recordings_ur5e_allegro.zip`](https://github.com/yisuanwang/Game2Sim/releases/download/v2-left-4-dead-2-scavenge-generator/recordings_ur5e_allegro.zip).
  - **Companion Stanford TidyBot release (`v3-left-4-dead-2-scavenge-generator`)** ([`v3-left-4-dead-2-scavenge-generator`](https://github.com/yisuanwang/Game2Sim/releases/tag/v3-left-4-dead-2-scavenge-generator)): [`win_tidybot.mp4`](https://github.com/yisuanwang/Game2Sim/releases/download/v3-left-4-dead-2-scavenge-generator/win_tidybot.mp4), [`robot3_work.png`](https://github.com/yisuanwang/Game2Sim/releases/download/v3-left-4-dead-2-scavenge-generator/robot3_work.png), and [`recordings_tidybot.zip`](https://github.com/yisuanwang/Game2Sim/releases/download/v3-left-4-dead-2-scavenge-generator/recordings_tidybot.zip).
  - **Drawn vs. simulated**: Every rigid-body contact, friction grasp, jerrycan drop/throw trajectory, hinged lever pull, and ray-cast occlusion is simulated in MuJoCo `4.2.0`; the floor sight-cone arc, patrol lane floor lines, and generator status beacon color are visual indicators only (`contype="0" conaffinity="0"`).
- **Shortcut rule-off proof (Check 3 enforcement)**: Running the exact same `toss_and_skip` shortcut with `pour_and_lock_enforcement` switched off (`python skills/game2sim/scripts/run_trials.py tasks/left-4-dead-2-scavenge-generator --try toss_and_skip --off pour_and_lock_enforcement --seeds 100-103`) completes `4/4` trials (`source_score = 2`, `benchmark_score = 36`, `29.09–41.66 s`, ending with `generator_started` after flinging the can onto the apron and pulling the unlocked lever), proving that Check 3 fails with rules on because of active pouring and ignition-interlock enforcement rather than an incapable shortcut script.
- **What was checked in the original game, and what only in simulation**:
  - Verified from official L4D2 documentation and Valve console variables: `90 s` initial Scavenge clock, `+20 s` capped bonus per poured can, `2.0 s` continuous gas-can pour duration, and `100 HP` survivor health (see [RULES.md](RULES.md)).
  - **Not tested**: Direct side-by-side play-testing of these exact scripted plans inside the original *Left 4 Dead 2* game engine, training or evaluating a learned/VLM policy to completion, and deployment on physical Franka Panda hardware.
- **Checks that do not pass or do not apply, and why**: All three automated checks (Check 1 win/lose separation, Check 2 `infected_awareness` rule-off flip, Check 3 shortcut prevention) plus held-out new-seed generalization (`200–215`) pass.

## Work record

- **Human hours**: `0.5` hours (task selection, proposal scoping, and review).
- **What an AI assistant did, and who verified it**: An AI coding assistant authored the task code, procedural MuJoCo scene, tests, documentation, evaluation sweeps, and rendered videos under automated verification (`unittest`, `scan_layouts.py`, `run_trials.py --replay`, `check_task.py --strict`, and visual inspection of `preview.png`, `wrist.png`, and 24-frame video contact sheets); `@yisuanwang` reviewed the final submission and PR.
- **Attempts that failed, and what fixed them**: Recorded in full in [NOTES.md](NOTES.md) (gripper vertical lag compensation, A* corner-cutting and momentum deceleration, generator lever stand clearance, outer-wall spent-can bay, velocity-projected patrol sidestep, `1.75×` uniform time scaling, and `wrist_cam` orientation/`znear` fix).
- **Help from the core team**: None beyond the Game2Sim skill, templates, and check scripts.
- **Known limits**: Single-level difficulty (one patrolling Infected, 5-can quota); planar wheeled base kinematics; reference policies use scripted skills rather than end-to-end visuomotor control.
