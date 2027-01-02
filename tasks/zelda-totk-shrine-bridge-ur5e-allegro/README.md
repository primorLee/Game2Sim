# Zelda: Tears of the Kingdom: Ancient Shrine Counterweight Bridge & Orb Puzzle (UR5e + Allegro 16-DOF Hand)

A wheeled Universal Robots UR5e 6-DoF arm equipped with a 16-DoF Wonik Allegro four-finger dexterous hand must cross a deep shrine chasm spanned by a cantilevered, gravity-pivoting timber-and-bronze seesaw bridge to seat three glowing energy orbs into recessed sockets on the far altar and depress the spring-loaded pedestal switch that activates the shrine archway gate. This is the second robot variant of [`zelda-totk-shrine-bridge`](../zelda-totk-shrine-bridge/README.md) (wheeled Franka Emika Panda parallel gripper), running the **exact same** shrine chamber, seesaw physics, seeded layouts, rules, `270.0 s` clock, and plans, replacing only the robot manipulator with a 4-finger dexterous hand using real bilateral multi-finger friction contact (`thumb_con >= 1` and `finger_con >= 1`, zero welds, zero gluing, zero teleportation). A high score (`7/7` sub-goals, `100/100` benchmark points) means the policy stabilized the bridge mechanism, transported all three energy orbs by multi-finger friction grasps, and activated the shrine gate within `270 s`.

![Ancient Shrine Counterweight Bridge — UR5e + Allegro preview (seed 100, main_cam)](results/preview.png)

## Task

- **Task ID**: `zelda-totk-shrine-bridge-ur5e-allegro`
- **Companion robot folders**:
  - Robot 1: [`tasks/zelda-totk-shrine-bridge/`](../zelda-totk-shrine-bridge/README.md) (Wheeled Franka Emika Panda, 7-DoF arm + 2-finger parallel gripper)
  - Robot 3: [`tasks/zelda-totk-shrine-bridge-tidybot/`](../zelda-totk-shrine-bridge-tidybot/README.md) (Stanford TidyBot — native holonomic wheeled base + Kinova Gen3 7-DoF arm + Robotiq 2F-85 2-finger parallel gripper)
- **Proposal**: [primorLee/Game2Sim#119](https://github.com/primorLee/Game2Sim/issues/119)
- **Authors**: `@yisuanwang` (Junhao Chen) — task design, MuJoCo physics & procedural shrine scene, UR5e + Allegro integration, multi-finger friction skills, verification, live EGL media, and full-state recordings.
- **Others who helped**: None.
- **Ability**: `Understanding mechanisms`
- **Decision being tested**: Whether the policy counterbalances and mechanically locks a cantilevered seesaw bridge before driving a heavy wheeled manipulator and energy orbs across it.
- **Non-grasp/place kinds of action in one winning trial**: `driving` (collision-free wheeled navigation across near terrace, locked seesaw bridge, and far altar), `pushing` (sliding the bronze fulcrum locking bolt `>= 0.13 m` with a closed Allegro fist), and `pressing` (depressing the spring-loaded pedestal pressure switch `>= 0.038 m` downward).
- **Changes to the rules of the game**: Ultrahand gluing, climbing, jumping, paragliding, and Recall are replaced by rigid-body four-finger friction manipulation with a wheeled UR5e + Allegro; a `270.0 s` benchmark deadline and a sliding bronze fulcrum lock are added. See [RULES.md](RULES.md) for the complete mechanic-by-mechanic table and sources.

## Environment

- **Simulator and version, hardware, dependencies**: MuJoCo `4.2.0` (`timestep = 0.002 s`, `cone = elliptic`, `impratio = 10`, `implicitfast` integrator), Python `3.12`, dependencies pinned in `env/requirements.txt` (`mujoco==4.2.0`, `numpy`, `scipy`, `pillow`). Runs headlessly on CPU (`~5-8 s` wall clock per full winning trial on 1 CPU core, `< 1.5 s` for losing/shortcut trials); offscreen rendering uses live EGL (`MUJOCO_GL=egl`) or OSMesa (`MUJOCO_GL=osmesa`).
- **Robot**: Wheeled base, dexterous hand, 1 in total. Official Universal Robots UR5e 6-DoF arm + Wonik Allegro Right 16-DoF four-finger hand (`google-deepmind/mujoco_menagerie@75baad4`, BSD-3-Clause) mounted on a `0.48 m x 0.48 m` omnidirectional wheeled mobile chassis (`base_x`, `base_y`, free gravity `base_z`, unlimited `base_yaw`; `55.64 kg` total mass, `nq = 64, nv = 59, nu = 25, neq = 0`). Every movable object is grasped purely through bilateral four-finger rigid-body friction (`thumb_con >= 1` and `finger_con >= 1`, fingertip `friction = 1.8 0.05 0.02`, `condim = 4`, zero welds).
- **What the policy sees**:
  - External agents (`env/agent.py`, `ShrineAgentEnv.observe()`): Live MuJoCo EGL RGB images from `main_cam` (elevated shrine view) and `wrist_cam` (palm-mounted Allegro view aimed right-side-up into the grasp zone, see [results/wrist.png](results/wrist.png) and [model_view.png](https://github.com/yisuanwang/Game2Sim/releases/download/v2-zelda-totk-shrine-bridge/model_view.png)), public HUD numbers (`seconds`, `time_limit_s`, `bridge_angle_deg`, `bridge_locked`, `counterweights_seated`, `orbs_socketed`, `gate_activated`, `source_score`, `benchmark_score`, `robot_base_pose`, `arm_qpos`, `hand_qpos`, `gripper_gap_m`), and a neutral player instruction that does not reveal the counterweight/bolt solution. No hidden object positions, contact flags, or seeds are exposed.
  - Built-in reference plans (`policies/plans.py`): Read object and target poses from `ShrineSim` to verify task solvability and run the three checks; they do not test visual perception.
- **What the policy controls**:
  - Low-level controller (`ShrineSim.step_control`, `50 Hz`, `0.02 s` control period): base pose targets `(x [m], y [m], yaw [rad])` (`0.62 m/s` free, `0.44 m/s` loaded, `+/-260 N` linear, `+/-90 N*m` yaw), 6 UR5e arm joint targets (`rad`, real `150/28 N*m` torque limits), and 16 independent Wonik Allegro finger/thumb joint targets (`rad`).
  - External agent tool API (`env/agent.py`): `observe()`, `drive_to(x, y, yaw)`, `grasp_at(x, y, z, finger_yaw)`, `place_at(x, y, z, finger_yaw)`, `push_sweep(x0, y0, z0, x1, y1, z1, duration)`, and `wait(seconds)`, also servable over HTTP JSON (`python -m env.agent --serve --port 8765 --seed 100`).
- **Start and seeds**: Identical deterministic `env/layout.py` to Robot 1 (matching `start` hashes on every seed): randomizes `bolt_side in {-1, +1}`, `bridge_y in [-0.20, +0.20] m`, robot start pose, both counterweights, 3 energy orbs, 3 recessed sockets, pedestal switch, and key-light azimuth.
  - Evaluation seeds (in `task.json`): `100..115`
  - Held-out new seeds (omitted from `task.json`): `200..215`
  - Programmatic layout scan (`scan_layouts.py --seeds 0-215`): 216/216 unique layouts with 0 faults (`results/layouts.csv`).
- **Your own policy**: Add a Python function `my_policy(robot)` in `policies/plans.py` and run `python skills/game2sim/scripts/run_trials.py tasks/zelda-totk-shrine-bridge-ur5e-allegro --try my_policy --seeds 100-102`.
- **What is simplified**:
  - The wheeled base uses two horizontal slide joints (`base_x`, `base_y`), a free gravity vertical joint (`base_z`), and an unlimited yaw hinge (`base_yaw`) on low-friction omni-wheel contact spheres rather than actuated rolling wheels; the chassis cannot roll/pitch independently, so bridge tipping is driven by real robot gravity load onto `bridge_hinge`.
  - Counterweights and energy orbs include flat grab handles (`3.6-3.8 cm` wide) sized for physical robotic pinching, and orbs have a flat bronze foot so they rest cleanly in cradles and sockets.
  - Glowing runes on the tray slots, bolt housing, orb sockets, pedestal, and shrine archway gate are visual indicators (`contype="0"`) updated from physical rule state.
  - No audio, dust particles, or destructible geometry are simulated.

## Run it

```bash
pip install -r tasks/zelda-totk-shrine-bridge-ur5e-allegro/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/zelda-totk-shrine-bridge-ur5e-allegro --try nothing --seeds 100  # one round in which nobody acts
python skills/game2sim/scripts/run_trials.py tasks/zelda-totk-shrine-bridge-ur5e-allegro --replay --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/zelda-totk-shrine-bridge-ur5e-allegro
```

Pure-stdlib CI check (no simulator required):

```bash
(cd tasks/zelda-totk-shrine-bridge-ur5e-allegro && python -S -m unittest discover -s tests -t .)
```

Shortcut rule-off verification (confirms `hurl_orbs_across` launches orbs across the chasm and scores when `throw_and_parapet_enforcement` is disabled):

```bash
python skills/game2sim/scripts/run_trials.py tasks/zelda-totk-shrine-bridge-ur5e-allegro --try hurl_orbs_across --off throw_and_parapet_enforcement --seeds 100-103
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `stabilize_then_cross` | 16/16 | 0 | 146.59 | 7 | 100 |
| Losing plan | `cross_unanchored` | 0/16 | 0 | 16.8 | 0 | 0 |
| Losing plan, tested rule off | `cross_unanchored` | 16/16 | 0 | 107.61 | 4 | 65 |
| Shortcut | `hurl_orbs_across` | 0/16 | 0 | 11.58 | 0 | 0 |
| Winning plan, new seeds | `stabilize_then_cross` | 16/16 | 0 | 148 | 7 | 100 |
<!-- /results -->

- **Pictures & Videos (single live MuJoCo EGL renderer, release `v2-zelda-totk-shrine-bridge`)**:
  - Whole scene: [scene.png](https://github.com/yisuanwang/Game2Sim/releases/download/v2-zelda-totk-shrine-bridge/scene.png)
  - Close-up of handled objects (counterweight + energy orb): [closeup.png](https://github.com/yisuanwang/Game2Sim/releases/download/v2-zelda-totk-shrine-bridge/closeup.png)
  - Robot 2 at work (UR5e + Allegro 4-finger bilateral grasp): [robot2_work.png](https://github.com/yisuanwang/Game2Sim/releases/download/v2-zelda-totk-shrine-bridge/robot2_work.png) (compare Robot 1 Franka Panda: [robot1_work.png](https://github.com/yisuanwang/Game2Sim/releases/download/v2-zelda-totk-shrine-bridge/robot1_work.png) and Robot 3 Stanford TidyBot: [robot3_work.png](https://github.com/yisuanwang/Game2Sim/releases/download/v3-zelda-totk-shrine-bridge/robot3_work.png))
  - Model view (`main_cam` + `wrist_cam` + public HUD): [model_view.png](https://github.com/yisuanwang/Game2Sim/releases/download/v2-zelda-totk-shrine-bridge/model_view.png)
  - Robot 2 winning video (`stabilize_then_cross`, seed 100, `7/7` sub-goals, `100/100` benchmark points, `5x` speed): [win_ur5e_allegro.mp4 (1280x720, H.264, wrist_cam PiP + HUD)](https://github.com/yisuanwang/Game2Sim/releases/download/v2-zelda-totk-shrine-bridge/win_ur5e_allegro.mp4) (compare Robot 3 Stanford TidyBot: [win_tidybot.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/v3-zelda-totk-shrine-bridge/win_tidybot.mp4))
  - Robot 2 full-state 20 Hz recordings (`16` evaluation wins `100..115` + seed `100` loss): [recordings_ur5e_allegro.zip](https://github.com/yisuanwang/Game2Sim/releases/download/v2-zelda-totk-shrine-bridge/recordings_ur5e_allegro.zip) (SHA-256 verified against `results/artifacts.sha256`; see [ASSETS.md](ASSETS.md)).
- **Shortcut proof (`throw_and_parapet_enforcement` switched off)**: Verified via `run_trials.py tasks/zelda-totk-shrine-bridge-ur5e-allegro --try hurl_orbs_across --off throw_and_parapet_enforcement --seeds 100-103`: all 4 seeds launch energy orbs across the `2.24 m` chasm onto the far altar without stabilizing or crossing the bridge, scoring `45/100` (seed 100), `15/100` (seed 101), `30/100` (seed 102), and `15/100` (seed 103), whereas with enforcement ON `hurl_orbs_across` scores `0/100` on `16/16` trials (`orb_thrown` at `~11.6 s`).
- **What was checked in the original game, and what only in simulation**:
  - Checked against public documentation of *Zelda: Tears of the Kingdom* (*Rotsumamu Shrine* seesaw counterbalance puzzle and *Shrine of Light* orb-socket / pressure-switch mechanics).
  - Not tested in the commercial game itself, not evaluated with a learned/VLM policy, and not executed on a physical UR5e + Allegro robot — all quantitative trials, bilateral contact tests, timestep-halving invariance (`0.001 s` vs `0.002 s`), and deterministic replay were measured in MuJoCo `4.2.0`.
- **Checks that do not pass or do not apply, and why**: All three checks pass (`Check 1`, `Check 2`, and `Check 3`). See [NOTES.md](NOTES.md) for the honest 10-question self-audit (`Level 4/5, Pictures 4/5`).

## Work record

- **Human hours**: ~1.5 hours total across Robot 1 and Robot 2 (task design, visual and physics review, PR audit).
- **What an AI assistant did, and who verified it**: Integrated the Menagerie UR5e + Wonik Allegro 16-DoF hand on the identical shrine scene, built the collision-free wrist-above-palm IK solver and bilateral multi-finger grasping/release skills, added the zero-weld bilateral contact unit test, ran all 80 trials, rendered live MuJoCo EGL pictures and 720p video, and drafted the 10-question self-audit; verified via `check_task.py --write --strict`, `scan_layouts.py`, pure-stdlib & MuJoCo unit tests, timestep halving, visual inspection of every PNG and video contact sheet, and deterministic replay (`@yisuanwang`).
- **Attempts that failed, and what fixed them**: See [NOTES.md](NOTES.md#failed-and-why) for all 6 logged failure-and-fix iterations (reflection matrix typo, Menagerie UR5e `kv=400/100` lag, upside-down wrist IK self-collision branch, crossbar gap hooking on seed 104, far-terrace A* pinch on seed 206, and upside-down `wrist_cam`).
- **Help from the core team**: Guided by the Game2Sim skill methodology, `REVIEW.md`, `references/review.md`, and `check_task.py` / `run_trials.py` / `scan_layouts.py` tooling.
- **Known limits**: Built-in reference plans use privileged object coordinates rather than visual perception; mobile base chassis pitch/roll are constrained while vertical gravity transfers load cleanly onto `bridge_hinge`; shadow-map edges show mild pixel aliasing; visual policy difficulty has not yet been benchmarked.
