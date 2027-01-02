# Zelda: Tears of the Kingdom: Ancient Shrine Counterweight Bridge & Orb Puzzle

A wheeled Franka Emika Panda mobile manipulator must cross a deep shrine chasm spanned by a cantilevered, gravity-pivoting timber-and-bronze seesaw bridge to seat three glowing energy orbs into recessed sockets on the far altar and depress the spring-loaded pedestal switch that activates the shrine archway gate. Driving straight onto the unanchored bridge with a payload pitches the span past `18 deg` and tips the attempt into the chasm; instead, the robot must diagnose the mechanism, carry two heavy carved stone counterweights (`2.0 kg` each) onto the near anchor tray to level the deck, and physically push a sliding bronze fulcrum locking bolt over the bridge catch flange before crossing. A high score (`7/7` sub-goals, `100/100` benchmark points) means the policy stabilized the bridge mechanism, transported all three energy orbs solely by rigid-body friction grasps, and activated the shrine gate within the `270 s` benchmark clock.

![Ancient Shrine Counterweight Bridge preview (seed 100, main_cam)](results/preview.png)

## Task

- **Task ID**: `zelda-totk-shrine-bridge`
- **Companion robot folders**:
  - Robot 2: [`tasks/zelda-totk-shrine-bridge-ur5e-allegro/`](../zelda-totk-shrine-bridge-ur5e-allegro/README.md) (Wheeled Universal Robots UR5e + Wonik Allegro 16-DoF 4-finger dexterous hand on the identical shrine scene, rules, and seeds)
  - Robot 3: [`tasks/zelda-totk-shrine-bridge-tidybot/`](../zelda-totk-shrine-bridge-tidybot/README.md) (Stanford TidyBot — native holonomic wheeled base + Kinova Gen3 7-DoF arm + Robotiq 2F-85 2-finger parallel gripper on the identical shrine scene, rules, and seeds)
- **Proposal**: [primorLee/Game2Sim#119](https://github.com/primorLee/Game2Sim/issues/119)
- **Authors**: `@yisuanwang` (Junhao Chen) — task design, MuJoCo physics & procedural shrine scene, robot skills, rule/layout/detector verification, agent wrapper, videos, and full-state recordings.
- **Others who helped**: None.
- **Ability**: `Understanding mechanisms`
- **Decision being tested**: Whether the policy counterbalances and mechanically locks a cantilevered seesaw bridge before driving a heavy wheeled manipulator and energy orbs across it.
- **Non-grasp/place kinds of action in one winning trial**: `driving` (collision-free wheeled navigation across near terrace, locked seesaw bridge, and far altar), `pushing` (sliding the bronze fulcrum locking bolt `>= 0.13 m` with a closed gripper), and `pressing` (depressing the spring-loaded pedestal pressure switch `>= 0.038 m` downward).
- **Changes to the rules of the game**: Ultrahand gluing, climbing, jumping, paragliding, and Recall are replaced by rigid-body friction manipulation with a wheeled Franka Panda; a `270.0 s` benchmark deadline and a sliding bronze fulcrum lock are added. See [RULES.md](RULES.md) for the complete mechanic-by-mechanic table and sources.

## Environment

- **Simulator and version, hardware, dependencies**: MuJoCo `4.2.0` (`timestep = 0.002 s`, `cone = elliptic`, `impratio = 10`, `implicitfast` integrator), Python `3.12`, dependencies pinned in `env/requirements.txt` (`mujoco==4.2.0`, `numpy`, `scipy`, `pillow`). Runs headlessly on CPU (`~5-8 s` wall clock per full winning trial on 1 CPU core, `< 1.5 s` for losing/shortcut trials); offscreen rendering uses EGL (`MUJOCO_GL=egl`) or OSMesa (`MUJOCO_GL=osmesa`).
- **Robot**: Wheeled base, gripper, 1 in total. Official Franka Emika Panda (7-DoF arm + coupled two-finger gripper from `google-deepmind/mujoco_menagerie`, Apache-2.0) mounted on a `0.48 m x 0.48 m` omnidirectional wheeled mobile base (`base_x`, `base_y`, free gravity `base_z`, unlimited `base_yaw`; `52.5 kg` total mass). Every movable object is grasped purely through rigid-body friction (`40 N/finger`, pad `friction = 2.0`, `solref = "0.004 1"`, `priority = 1`).
- **What the policy sees**:
  - External agents (`env/agent.py`, `ShrineAgentEnv.observe()`): RGB images from `main_cam` (elevated shrine view) and `wrist_cam` (hand-mounted gripper view, see [results/wrist.png](results/wrist.png)), public HUD numbers (`seconds`, `time_limit_s`, `bridge_angle_deg`, `bridge_locked`, `counterweights_seated`, `orbs_socketed`, `gate_activated`, `source_score`, `benchmark_score`, `robot_base_pose`, `arm_qpos`, `gripper_gap_m`), and a neutral player instruction that does not reveal the counterweight/bolt solution. No hidden object positions, contact flags, or seeds are exposed.
  - Built-in reference plans (`policies/plans.py`): Read object and target poses from `ShrineSim` to verify task solvability and run the three checks; they do not test visual perception.
- **What the policy controls**:
  - Low-level controller (`ShrineSim.step_control`, `50 Hz`, `0.02 s` control period): base pose targets `(x [m], y [m], yaw [rad])` with velocity/acceleration profiling (`0.62 m/s` free, `0.44 m/s` loaded, `+/-260 N` linear, `+/-90 N*m` yaw), 7 Panda arm joint targets (`rad`), and coupled gripper aperture (`0.00-0.04 m/finger`).
  - External agent tool API (`env/agent.py`): `observe()`, `drive_to(x, y, yaw)`, `grasp_at(x, y, z, finger_yaw)`, `place_at(x, y, z, finger_yaw)`, `push_sweep(x0, y0, z0, x1, y1, z1, duration)`, and `wait(seconds)`, also servable over HTTP JSON (`python -m env.agent --serve --port 8765 --seed 100`).
- **Start and seeds**: Each integer `seed` deterministically randomizes the locking bolt / anchor tray side (`bolt_side in {-1, +1}`), bridge lateral offset (`bridge_y in [-0.20, +0.20] m`), robot start pose, positions of both carved stone counterweights and all 3 energy orbs on the near terrace, positions of the 3 recessed far-altar sockets and pedestal switch, and key-light azimuth.
  - Development & calibration seeds: `0..15`
  - Evaluation seeds (in `task.json`): `100..115`
  - Held-out new seeds (omitted from `task.json`): `200..215`
  - Programmatic layout scan (`scan_layouts.py --seeds 0-215`): 216/216 unique layouts with 0 faults (`results/layouts.csv`).
- **Your own policy**: Add a Python function `my_policy(robot)` in `policies/plans.py` and run `python skills/game2sim/scripts/run_trials.py tasks/zelda-totk-shrine-bridge --try my_policy --seeds 100-102` (leaves `results/trials.csv` untouched). A fair policy should read only `robot.render_camera(...)` and `robot.get_public_hud()` and act via `step_control` or the geometric tools in `env/agent.py`; built-in reference plans additionally inspect `robot.layout` and `robot.body_pos(...)`.
- **What is simplified**:
  - The wheeled base uses two horizontal slide joints (`base_x`, `base_y`), a free gravity vertical joint (`base_z`), and a yaw hinge (`base_yaw`) on low-friction omni-wheel contact spheres rather than actuated rolling wheels; the chassis cannot tip over independently of the bridge (`base_roll`/`base_pitch` are fixed), so bridge tipping is transferred directly via robot gravity load onto the real `bridge_hinge` joint.
  - Counterweights and energy orbs include flat parallel grab handles (`3.6-3.8 cm` wide) sized for two-finger friction grasping, and orbs have a flat bronze foot so they settle steadily in cradles and recessed sockets.
  - Glowing runes on the tray slots, bolt housing, orb sockets, pedestal, and shrine archway gate are visual indicators (`contype="0"`) updated from physical rule state.
  - No audio, dust particles, or destructible geometry are simulated.

## Run it

```bash
pip install -r tasks/zelda-totk-shrine-bridge/env/requirements.txt
python skills/game2sim/scripts/run_trials.py tasks/zelda-totk-shrine-bridge --try nothing --seeds 100  # one round in which nobody acts
python skills/game2sim/scripts/run_trials.py tasks/zelda-totk-shrine-bridge --replay --seeds 100-102
python skills/game2sim/scripts/check_task.py tasks/zelda-totk-shrine-bridge
```

Pure-stdlib CI check (no simulator required):

```bash
(cd tasks/zelda-totk-shrine-bridge && python -S -m unittest discover -s tests -t .)
```

Shortcut rule-off verification (confirms `hurl_orbs_across` launches orbs across the chasm and scores when `throw_and_parapet_enforcement` is disabled):

```bash
python skills/game2sim/scripts/run_trials.py tasks/zelda-totk-shrine-bridge --try hurl_orbs_across --off throw_and_parapet_enforcement --seeds 100-103
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `stabilize_then_cross` | 16/16 | 0 | 153.64 | 7 | 100 |
| Losing plan | `cross_unanchored` | 0/16 | 0 | 16.86 | 0 | 0 |
| Losing plan, tested rule off | `cross_unanchored` | 16/16 | 0 | 115.03 | 4 | 65 |
| Shortcut | `hurl_orbs_across` | 0/16 | 0 | 11.59 | 0 | 0 |
| Winning plan, new seeds | `stabilize_then_cross` | 16/16 | 0 | 150.53 | 7 | 100 |
<!-- /results -->

- **Pictures & Videos (single live MuJoCo EGL renderer)**:
  - Live EGL pictures (`v2` & `v3` releases): [scene.png](https://github.com/yisuanwang/Game2Sim/releases/download/v2-zelda-totk-shrine-bridge/scene.png), [closeup.png](https://github.com/yisuanwang/Game2Sim/releases/download/v2-zelda-totk-shrine-bridge/closeup.png), [robot1_work.png](https://github.com/yisuanwang/Game2Sim/releases/download/v2-zelda-totk-shrine-bridge/robot1_work.png) (Franka Panda), [robot2_work.png](https://github.com/yisuanwang/Game2Sim/releases/download/v2-zelda-totk-shrine-bridge/robot2_work.png) (UR5e + Allegro), [robot3_work.png](https://github.com/yisuanwang/Game2Sim/releases/download/v3-zelda-totk-shrine-bridge/robot3_work.png) (Stanford TidyBot), [model_view.png](https://github.com/yisuanwang/Game2Sim/releases/download/v2-zelda-totk-shrine-bridge/model_view.png)
  - Winning trial (`stabilize_then_cross`, seed 100, `7/7` sub-goals, `100/100` benchmark points): [win.mp4 (1280x720, H.264, wrist_cam PiP + HUD)](https://github.com/yisuanwang/Game2Sim/releases/download/zelda-totk-shrine-bridge-v1/win.mp4)
  - Losing trial (`cross_unanchored`, seed 100, `0/7` sub-goals, ends by `bridge_tipped`): [lose.mp4 (1280x720, H.264, wrist_cam PiP + HUD)](https://github.com/yisuanwang/Game2Sim/releases/download/zelda-totk-shrine-bridge-v1/lose.mp4)
  - Companion Robot 2 winning trial (UR5e + Allegro 4-finger dexterous hand, seed 100, `7/7` sub-goals, `100/100` points): [win_ur5e_allegro.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/v2-zelda-totk-shrine-bridge/win_ur5e_allegro.mp4)
  - Companion Robot 3 winning trial (Stanford TidyBot: Kinova Gen3 + Robotiq 2F-85, seed 100, `7/7` sub-goals, `100/100` points): [win_tidybot.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/v3-zelda-totk-shrine-bridge/win_tidybot.mp4)
  - Full-state 20 Hz recordings (`16` evaluation wins `100..115` + seed `100` loss): [recordings.zip](https://github.com/yisuanwang/Game2Sim/releases/download/zelda-totk-shrine-bridge-v1/recordings.zip) (SHA-256 verified against `results/artifacts.sha256`; see [ASSETS.md](ASSETS.md)).
- **Shortcut proof (`throw_and_parapet_enforcement` switched off)**: Verified via `run_trials.py tasks/zelda-totk-shrine-bridge --try hurl_orbs_across --off throw_and_parapet_enforcement --seeds 100-103`: all 4 seeds launch energy orbs across the `2.24 m` chasm onto the far altar without stabilizing or crossing the bridge, scoring `45/100` (`3/3` orbs on seeds `100` and `101`) and `30/100` (`2/3` orbs on seeds `102` and `103`), whereas with enforcement ON `hurl_orbs_across` scores `0/100` on `16/16` trials (`orb_thrown` at `~11.6 s`).
- **What was checked in the original game, and what only in simulation**:
  - Checked against public documentation of *Zelda: Tears of the Kingdom* (*Rotsumamu Shrine* seesaw counterbalance puzzle and *Shrine of Light* orb-socket / pressure-switch mechanics).
  - Not tested in the commercial game itself, not evaluated with a learned/VLM policy, and not executed on a physical Franka Emika Panda robot — all quantitative trials, timestep-halving invariance (`0.001 s` vs `0.002 s`), and grip-while-driving tests were measured in MuJoCo `4.2.0`.
- **Checks that do not pass or do not apply, and why**: All three checks pass (`Check 1`, `Check 2`, and `Check 3`).

## Work record

- **Human hours**: ~1.0 hour (task specification, mechanism scoping, visual and physics review).
- **What an AI assistant did, and who verified it**: Implemented the pure-stdlib rules, event detectors, seeded layout generator, MuJoCo 4.2.0 procedural shrine scene, robot skills, external agent wrapper, unit tests, visual previews, videos, and trial runs; verified via `check_task.py --write --strict`, `scan_layouts.py`, pure-stdlib & MuJoCo unit tests, timestep halving, visual inspection of renders and video keyframes, and deterministic replay (`@yisuanwang`).
- **Attempts that failed, and what fixed them**:
  - Menagerie default `actuator8` grip bias (`1.8 N`) dropped the `2.0 kg` counterweight -> upgraded to real Franka Hand `40 N/finger` stiffness with pad `friction = 2.0`, `solref = "0.004 1"`, `priority = 1`.
  - MuJoCo `4.2.0` rejected in-memory `.jpg` textures -> decoded Poly Haven CC0 `.jpg` textures into in-memory `.png` bytes once per process via Pillow.
  - `base_yaw` `[-4*pi, +4*pi]` limit pinned base rotation after multi-trip turns on dev seeds -> changed `base_yaw` to `limited="false"` with wide `ctrlrange`.
  - Near-terrace orbs occasionally spawned inside the bolt-pushing standing footprint -> reserved `bridge_gate`, `tray_approach`, and `bolt_approach` work zones in `env/layout.py`, inflated A* terrace obstacle radius to `0.50 m`, and added a layout fault check + unit test.
  - Early discus orb throw fell `0.15 m` short of the far altar when enforcement was off -> upgraded to a run-up + torso-twist + high discus launch landing orbs cleanly at `X = +1.46..+2.62 m`.
  - Far-altar recessed socket rims (`0.165 m` outer radius) snagged the rotating base corner on tight seeds (`110`, `202`, `206`, `210`) -> matched A* transit clearance to true physical extents (`0.52 m` sockets, `0.53 m` pedestal, `0.46 m` near objects) with clean `nearest_free` escape-cell routing, lifting completion to `16/16` dev, `16/16` eval, and `16/16` held-out new seeds.
- **Help from the core team**: Guided by the Game2Sim skill methodology, `REVIEW.md`, and `check_task.py` / `run_trials.py` / `scan_layouts.py` tooling.
- **Known limits**: Built-in reference plans use privileged object coordinates rather than visual perception; mobile base chassis pitch/roll are constrained while vertical gravity transfers load cleanly onto the seesaw bridge; visual perception difficulty with a VLM or learned policy has not yet been benchmarked.
