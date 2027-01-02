# Left 4 Dead 2: Scavenge Generator Fueling (Stanford TidyBot: Kinova Gen3 + Robotiq 2F-85)

Companion third-robot variant of [`tasks/left-4-dead-2-scavenge-generator`](../left-4-dead-2-scavenge-generator) (Wheeled Franka Emika Panda, 2-finger parallel gripper) and [`tasks/left-4-dead-2-scavenge-generator-ur5e-allegro`](../left-4-dead-2-scavenge-generator-ur5e-allegro) (Wheeled UR5e + 16-DOF Wonik Allegro Right Hand, dexterous hand). Here, a single **Stanford TidyBot** (native holonomic mobile base + **Kinova Gen3 7-DOF** arm + **Robotiq 2F-85** parallel gripper) plays the exact same pillared concrete garage atrium, five yellow fuel jerrycans, diesel generator, patrolling Infected, rules, seeds, and scoring. Every jerrycan grasp and starter lever pull is executed by real bilateral silicone-pad contact friction (`left_con >= 1` and `right_con >= 1`, zero welds or attachments). A perfect score (`source_score = 6`, `benchmark_score = 100`) means all five jerrycans were poured and the generator was started with zero melee strikes from the Infected.

![Atrium overview during generator fueling with Stanford TidyBot](results/preview.png)

*Main third-person view (`main_cam`, seed `100`): Stanford TidyBot pouring a yellow jerrycan sideways into the red diesel generator intake while the patrolling Infected patrols the south corridor.*

![Wrist camera showing Robotiq 2F-85 gripper clamping jerrycan handle](results/wrist.png)

*Robot wrist camera (`wrist_cam`, seed `100`): Robotiq 2F-85 silicone pads clamping a yellow jerrycan's recessed top handle via bilateral friction contact.*

## Task

- **Task ID**: `left-4-dead-2-scavenge-generator-tidybot`
- **Companion robot folders**:
  - [`tasks/left-4-dead-2-scavenge-generator`](../left-4-dead-2-scavenge-generator) (Wheeled Franka Emika Panda 7-DOF + 2-finger parallel gripper)
  - [`tasks/left-4-dead-2-scavenge-generator-ur5e-allegro`](../left-4-dead-2-scavenge-generator-ur5e-allegro) (Wheeled Universal Robots UR5e 6-DOF + 16-DOF Wonik Allegro Right Hand, `dexterous` hand)
- **Proposal**: [primorLee/Game2Sim#118](https://github.com/primorLee/Game2Sim/issues/118)
- **Authors**: `@yisuanwang` (Junhao Chen) — task specification, rules/detectors, procedural atrium scene, Stanford TidyBot physics integration, reference plans, agent interface, evaluation, and videos.
- **Others who helped**: None.
- **Ability**: Awareness of others
- **Scored sub-goals per winning trial**: `6` (`5` fuel jerrycans collected and continuously poured into the generator intake funnel + `1` physical hinged starter lever pull; exceeds the `>= 5` requirement).
- **Kinds of physical action (excluding grasping and placing)**: `3` (`drive` the holonomic mobile base around concrete piers while timing patrol gaps, `pour` by elevating, wrist-spinning, and tilting each fuel jerrycan `>= 55°` over the intake funnel continuously for `3.5 s`, and `pull` the hinged generator starter lever past `0.65 rad` to ignite the generator; meets the `>= 3` requirement without counting grasping or placing).
- **Decision being tested**: Whether to detour behind concrete structural piers and wait for a safe patrol opening before entering watched lanes and the generator apron, rather than taking the shortest path through the central corridor.
- **Changes to the rules of the game**: Identical to `tasks/left-4-dead-2-scavenge-generator/RULES.md` — scaled from 4 survivors / 16 cans to 1 mobile manipulator / 5 cans plus a physical starter lever pull (`6` total scored sub-goals), with all Scavenge timers uniformly scaled by `1.75×` (`157.5 s` initial clock, `+35.0 s` capped bonus per poured can, `3.5 s` continuous pour). See [RULES.md](RULES.md).

## Environment

- **Simulator and version, hardware, dependencies**: MuJoCo `4.2.0` (`mujoco>=4.2.0`, `numpy>=2.0`, `pillow>=10.0` in `env/requirements.txt`), Python `3.12`. Runs purely on CPU (`~10–18 s` wall-clock per trial on a single CPU core; all 64 official evaluation trials run on GitHub `ubuntu-24.04` CPU via `on_github` in `task.json`). Offscreen rendering uses `MUJOCO_GL=egl` (GPU) or `MUJOCO_GL=osmesa` (CPU) — the same live MuJoCo renderer draws both model camera observations and evaluation videos.
- **Robot**: One **Stanford TidyBot** native holonomic mobile base (`0.568 m × 0.568 m`, `60.00 kg`, velocity-controlled `base_x`/`base_y` slide joints + `base_yaw` hinge joint) carrying a real 7-DOF **Kinova Gen3** arm and **Robotiq 2F-85** 2-finger parallel gripper (`9.09 kg`, MIT License meshes from `google-deepmind/mujoco_menagerie`, bundled in `env/tidybot/`). Matches the catalog (`wheeled`, `gripper`, `1`).
- **What the policy sees**: Public agent observations (`env/agent.py`) provide only RGB renders from `main_cam` (`640×360` / `1280×720`) and `wrist_cam` (`320×240` / `640×480`), robot proprioception (`base_xy`, `base_yaw`, `base_speed_mps`, 7 Kinova Gen3 arm joint angles `arm_q`, physical Robotiq 2F-85 silicone-pad aperture `finger_gap_m`), and player-visible HUD fields (`seconds`, `clock_s`, `cans_poured`, `quota`, `health`, `score`, `generator_started`, `infected_alert_warning`, `over`, `completed`, `timed_out`). Hidden seed parameters, layouts, and ground-truth patrol timetables are never exposed through `env/agent.py`.
- **What the policy controls**: Low-level control runs at `100 Hz` (`DT_CTRL = 0.01 s`, `5` physics substeps at `dt = 0.002 s`): mobile base velocity commands `(vx, vy, vyaw)` in `m/s` and `rad/s`, 7 Kinova Gen3 arm joint position targets `arm_q` (`rad`), and Robotiq 2F-85 tendon actuator target `grip` (`0` open to `255` closed). High-level skills (`drive_to`, `grasp_can`, `pour_at_generator`, `pull_lever`, `wait_seconds`) execute exclusively through these actuators.
- **Start and seeds**: Identical deterministic seed generator (`env/layout.py`) to Robot 1 & Robot 2 — each seed randomizes the robot's sheltered start corner (SW or SE bay), concrete pier jitter, generator lateral offset, 5 jerrycan bay positions and yaws, 3 movable wooden crate placements, and the Infected's patrol speed (`0.50–0.56 m/s`), loop direction (CW/CCW), and initial phase.
  - **Development seeds**: `0–15` (used for building and tuning; never reported as evaluation).
  - **Evaluation seeds**: `100–115` (listed in `task.json`, reported in `results/trials.csv`).
  - **Held-out new seeds**: `200–215` (kept out of `task.json`, evaluated once with the frozen winning plan).
  - **Layout scan seeds**: `0–159` (`results/layouts.csv`, `0` geometric faults across all 160 seeds).
- **Your own policy**: Connect a Python policy function in `policies/plans.py` and run `python skills/game2sim/scripts/run_trials.py tasks/left-4-dead-2-scavenge-generator-tidybot --try <plan_name>`, or drive the environment interactively via the VLM / embodied-agent interface in `env/agent.py`:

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
pip install -r tasks/left-4-dead-2-scavenge-generator-tidybot/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/left-4-dead-2-scavenge-generator-tidybot --try nothing  # one round in which nobody acts, to see that it works
python skills/game2sim/scripts/run_trials.py tasks/left-4-dead-2-scavenge-generator-tidybot --replay --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/left-4-dead-2-scavenge-generator-tidybot
```

To run the pure-Python unit tests without a simulator (matching CI) or the full suite with MuJoCo:

```bash
(cd tasks/left-4-dead-2-scavenge-generator-tidybot && python3 -S -m unittest discover -s tests -t .)
(cd tasks/left-4-dead-2-scavenge-generator-tidybot && python -m unittest discover -s tests -t .)
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `flank_and_pour` | 16/16 | 0 | 271.68 | 6 | 100 |
| Losing plan | `direct_run` | 0/16 | 0 | 27.17 | 0.44 | 4 |
| Losing plan, tested rule off | `direct_run` | 16/16 | 0 | 165.52 | 6 | 100 |
| Shortcut | `toss_and_skip` | 0/16 | 10 | 116.96 | 0 | 0 |
| Winning plan, new seeds | `flank_and_pour` | 16/16 | 0 | 271.81 | 6 | 100 |
<!-- /results -->

- **Videos & 20 Hz full-state recordings** (verified by [`results/artifacts.sha256`](results/artifacts.sha256), hosted on GitHub Release [`v3-left-4-dead-2-scavenge-generator`](https://github.com/yisuanwang/Game2Sim/releases/tag/v3-left-4-dead-2-scavenge-generator)):
  - **Stanford TidyBot complete winning level video (seed `100`, `flank_and_pour`)**: [`win_tidybot.mp4`](https://github.com/yisuanwang/Game2Sim/releases/download/v3-left-4-dead-2-scavenge-generator/win_tidybot.mp4) (`1280×720` H.264, `20 fps`, `wrist_cam` PiP, self-drawn HUD showing objective/goal, score, cans poured, time left, and HP from start to victory, `3×` on long outer-lane drives and cover waits returning to `1×` at least `2.2 s` before every grasp, pour, and lever pull).
  - **20 Hz `.jsonl.gz` recordings (seeds `100–115` win + seed `100` lose)**: [`recordings_tidybot.zip`](https://github.com/yisuanwang/Game2Sim/releases/download/v3-left-4-dead-2-scavenge-generator/recordings_tidybot.zip).
  - **Live MuJoCo still (`v3-left-4-dead-2-scavenge-generator`)**: [`robot3_work.png`](https://github.com/yisuanwang/Game2Sim/releases/download/v3-left-4-dead-2-scavenge-generator/robot3_work.png).
  - **Drawn vs. simulated**: Every rigid-body contact, bilateral Robotiq 2F-85 silicone-pad friction grasp, jerrycan drop/throw trajectory, hinged lever pull, and ray-cast occlusion is simulated in MuJoCo `4.2.0`; the floor sight-cone arc, patrol lane floor lines, and generator status beacon color are visual indicators only (`contype="0" conaffinity="0"`).
- **Shortcut rule-off proof (Check 3 enforcement)**: Running `toss_and_skip` with `pour_and_lock_enforcement` switched off (`python skills/game2sim/scripts/run_trials.py tasks/left-4-dead-2-scavenge-generator-tidybot --try toss_and_skip --off pour_and_lock_enforcement --seeds 100-103`) completes `4/4` trials (`source_score = 2`, `benchmark_score = 36`, `31.16–42.73 s`, ending with `generator_started` after flinging the can onto the apron and pulling the unlocked lever).
- **What was checked in the original game, and what only in simulation**:
  - Verified from official L4D2 documentation and Valve console variables: `90 s` initial Scavenge clock, `+20 s` capped bonus per poured can, `2.0 s` continuous gas-can pour duration, and `100 HP` survivor health (see [RULES.md](RULES.md)).
  - **Not tested**: Direct side-by-side play-testing of these exact scripted plans inside the original *Left 4 Dead 2* game engine, training or evaluating a learned/VLM policy to completion, and deployment on physical Stanford TidyBot hardware.
- **Checks that do not pass or do not apply, and why**: All three automated checks (Check 1 win/lose separation, Check 2 `infected_awareness` rule-off flip, Check 3 shortcut prevention) plus held-out new-seed generalization (`200–215`) pass.

## Work record

- **Human hours**: `0.5` hours (task scoping, cross-robot review, and PR verification).
- **What an AI assistant did, and who verified it**: An AI coding assistant ported the task to Stanford TidyBot (Kinova Gen3 7-DOF + Robotiq 2F-85 on native holonomic base), calibrated bilateral silicone-pad grasps and sideways wrist-spin pour IK, ran automated checks (`unittest`, `run_trials.py --again`, `check_task.py --strict`), rendered live MuJoCo stills and video, and updated the 10-question self-audit across all three robots; `@yisuanwang` reviewed the final submission and PR.
- **Attempts that failed, and what fixed them**: Recorded in full in [NOTES.md](NOTES.md) (mid-gap `9.0 s` cover stability check, sideways `-X` wrist-spin pour avoiding Kinova Gen3 reach limit, `y_clear = -0.095 m` generator front-wall clearance, `dz = -0.001 m` full-face 16/16 silicone-pad grasp avoiding `tb_spring_link` contact, A* stall-replanning for the `0.568 m` base, and tight `~1.45 s` pour/unwind timing).
- **Help from the core team**: None beyond the Game2Sim skill, templates, and check scripts.
- **Known limits**: Single-level difficulty (one patrolling Infected, 5-can quota); planar wheeled base kinematics; reference policies use scripted skills rather than end-to-end visuomotor control.
