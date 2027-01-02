# Baba Is You: Physical Rule-Block Chamber

A wheeled **Franka Emika Panda** solves a physical *Baba Is You* Word-Block Rule Manipulation Chamber using pure MuJoCo 4.2.0 rigid-body contact physics (no welds, no gluing, no teleporting). Three heavy physical Word Blocks (`STOP`, `OPEN`, `WIN`, `2.00 kg` each) interact with three spring-loaded Floor Rule-Slot Pedestals (`WALL IS [slot]`, `DOOR IS [slot]`, `FLAG IS [slot]`, `780 N/m` vertical slide springs requiring `>= 1.60 kg` mass to depress `>= 18 mm`). At the start of every trial, `STOP` sits compressed in Slot 1 (`WALL IS STOP`), locking the heavy terracotta Brick Barrier Wall across the West Corridor. To win (`6/6` milestones, `100/100` benchmark points) before the `105.0 s` chamber clock expires, the robot must lift `STOP` off Slot 1 to retract the Brick Barrier Wall, carry `OPEN` from the West Corridor into Slot 2 (`DOOR IS OPEN`) to slide open the Locked Vault Door, time two transits across the patrolling `SKULL IS DEFEAT` hazard monolith to retrieve `WIN` from the East Vault, seat `WIN` into Slot 3 (`FLAG IS WIN`) to illuminate and raise the Golden Victory Flag, and deliver the lighter `1.20 kg` Baba Token onto the activated Golden Flag Pad.

All model observations, preview stills, and demonstration videos are rendered by one single live renderer (**MuJoCo `4.2.0`**).

![Baba Is You Physical Rule-Block Chamber mid-trial preview](results/preview.png)

*Main observation view (`main_cam`, seed 100, MuJoCo `4.2.0`): `STOP` is parked beside Slot 1 (`WALL IS [empty]`, West Brick Barrier Wall open with green overhead lamp), `OPEN` weighs down Slot 2 (`DOOR IS OPEN`, cyan halo + open East Vault Door), `WIN` weighs down Slot 3 (`FLAG IS WIN`, glowing Golden Flag Pad + raised Golden Flag), the crimson `SKULL IS DEFEAT` monolith patrols the striped middle aisle, and the wheeled Franka Panda carries the Baba Token toward victory.*

![Franka Panda wrist camera approaching the WIN Word Block](results/wrist.png)

*Robot wrist camera (`wrist_cam`, seed 100, MuJoCo `4.2.0`): close-up alignment of the two Franka Emika Panda fingertip pads over the golden `WIN` Word Block's rubberized lifting rail inside the East Vault.*

## Sibling robot folders (same level, three distinct robot models)

- **Robot 1 (this folder — wheeled + 2-finger parallel gripper):** `tasks/baba-is-you-rule-blocks/` — 7-DOF **Franka Emika Panda** arm + 2-finger parallel gripper (`{"base": "wheeled", "hand": "gripper", "robots": 1}`).
- **Robot 2 (wheeled + 16-DOF 4-finger dexterous hand):** [`tasks/baba-is-you-rule-blocks-ur5e-allegro/`](../baba-is-you-rule-blocks-ur5e-allegro/) — 6-DOF **Universal Robots UR5e** arm + 16-DOF **Wonik Allegro Right Hand** (`{"base": "wheeled", "hand": "dexterous", "robots": 1}`).
- **Robot 3 (wheeled + 2-finger parallel gripper, distinct manufacturer/arm/gripper):** [`tasks/baba-is-you-rule-blocks-tidybot/`](../baba-is-you-rule-blocks-tidybot/) — **Stanford TidyBot** (holonomic mobile base + **Kinova Gen3** 7-DOF arm + **Robotiq 2F-85** 2-finger parallel gripper, `{"base": "wheeled", "hand": "gripper", "robots": 1}`).

## Task

- **Task ID:** `baba-is-you-rule-blocks`
- **Proposal:** [primorLee/Game2Sim#199](https://github.com/primorLee/Game2Sim/issues/199)
- **Authors, three at most, and what each one did:** `@yisuanwang` — task design, *Baba Is You* Rule-Block Chamber MJCF & procedural Pillow textures, pure-contact physics & spring-loaded rule-slot/door/hazard/flag mechanisms, rule & detector suite, reference policies, 33 unit tests, 216-layout audit, 80-trial verification, and release media/recordings.
- **Others who helped:** None.
- **Ability:** `Understanding mechanisms`
- **Decision being tested:** Whether the agent understands and respects the chamber's physical rule mechanisms — breaking `WALL IS STOP`, forming `DOOR IS OPEN`, timing transits across the patrolling `SKULL IS DEFEAT` monolith to retrieve `WIN`, and forming `FLAG IS WIN` before delivering the Baba Token — rather than driving blindly into the patrolling Skull (`lose`) or attempting a direct delivery to an unpowered Flag Pad (`shortcut`).
- **Scored sub-goals and kinds of action (excluding grasping and placing):**
  - **6 scored sub-goals:** (1) break `WALL IS STOP` by releasing Slot 1 spring rebound, (2) open the West Brick Barrier Wall, (3) form `DOOR IS OPEN` by depressing Slot 2 (`>= 18 mm`), (4) open the East Locked Vault Door, (5) form `FLAG IS WIN` by depressing Slot 3 (`>= 18 mm`, raising the Golden Flag mast `+0.42 m`), and (6) deliver the Baba Token onto the activated Golden Flag Pad (`6/6` milestones, `100/100` benchmark points).
  - **4 non-grasp/place action kinds in one winning trial:** (1) navigating/driving a wheeled base around multi-room barriers, doorways, and loose floor blocks; (2) releasing and depressing spring-loaded floor rule-slot pedestals (`780 N/m`) to mechanically actuate chamber doors and the flag mast; (3) waiting for and traversing motorized split sliding doors; and (4) staging, reading live green/red archway beacons, and timing two dashes across the patrolling `SKULL IS DEFEAT` hazard aisle (Eastbound empty and Westbound loaded). (Grasping and placing the four physical objects are handled by the Panda gripper and are not counted in these four kinds.)
- **Changes to the rules of the game:** See [RULES.md](RULES.md) for every rule, number, source, and the full 14-line kept / changed / left-out table (`7` kept, `4` changed, `3` left out). In short: discrete 2D grid word adjacency becomes real `780 N/m` spring-loaded floor Rule-Slot Pedestals requiring `2.00 kg` Word Blocks (`>= 18 mm` depression; the `1.20 kg` Baba Token settles at `~14.9 mm < 18 mm` so it cannot spoof a rule word); `WALL IS STOP` and `DOOR IS OPEN` drive real solid sliding doors; `SKULL IS DEFEAT` becomes a continuous deterministic patrolling hazard monolith with green/red archway transit beacons; a `105.0 s` added benchmark clock is calibrated from dev seeds `0..7`; and arbitrary cross-noun meta-rules and turn-based undo are left out.

## Environment

- **Simulator, renderer, hardware, dependencies:** **MuJoCo `4.2.0`** (single live renderer for all model camera observations, preview stills, and videos via `MUJOCO_GL=egl`), Python `3.12` (pure-stdlib rule/detector/layout unit tests also pass on Python `3.9+` without MuJoCo), `numpy>=1.26,<3`, `pillow>=10.0` (`env/requirements.txt`). Runs headless on standard CPU (`~4.5 s` wall time per trial; GitHub Actions `Replay` enabled via `on_github` in `task.json`) and GPU/headless EGL for rendering.
- **Robot:** `wheeled` base, `gripper` hand, `1` robot in total — a 7-DOF **Franka Emika Panda** arm + 2-finger parallel gripper (Google DeepMind MuJoCo Menagerie commit `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0, vendored in `env/panda/`) mounted on a 3-DOF wheeled mobile rover (`0.48 m × 0.48 m` footprint). *Baba Is You* is not in `catalog.csv`; the wheeled Panda is the simplest real manipulator that can navigate a `10.4 m × 6.5 m` multi-zone chamber and lift/seat `2.00 kg` Word Blocks cleanly by pure fingertip friction. See [`tasks/baba-is-you-rule-blocks-ur5e-allegro/`](../baba-is-you-rule-blocks-ur5e-allegro/) for the sibling dexterous-hand robot (UR5e + Wonik Allegro 16-DOF hand).
- **What the policy sees:** Strictly player-visible observations (`env/agent.py`): live MuJoCo `4.2.0` RGB renders from `main_cam` (`640×360`, elevated observation view) and `wrist_cam` (`320×240`, mounted on the Panda hand), robot proprioception (`base_xy`, `base_yaw`, `base_speed_mps`, 7-DOF `arm_q`, `finger_gap_m`), and player-visible chamber HUD/lamp states (clock, milestone/benchmark score, live `WALL IS STOP` / `DOOR IS OPEN` / `FLAG IS WIN` lamps, door open indicators, and green/red Skull aisle transit beacon). Zero hidden ground-truth block poses, seeds, or patrol timetables are exposed.
- **What the policy controls:** Continuous 100 Hz control (`DT_CTRL = 0.01 s`, `5` MuJoCo substeps at `dt = 0.002 s`) over planar base velocity `(vx, vy, vyaw)` in `m/s` and `rad/s`, 7-DOF Panda joint position targets (`rad`), and finger actuator stroke (`0.00–0.04 m` per finger, `100 N` stock force limit), or high-level robot tools (`observe`, `drive_to`, `grasp_object`, `place_in_rule_slot`, `place_on_stop_park`, `place_on_flag_pad`, `cross_skull_aisle`, `wait_seconds`) via `BabaChamberAgentInterface`.
- **Start and seeds:** Every seed deterministically varies the North/South chamber orientation (`y_sign`), West Brick Barrier and East Vault Door X/Y placements, `SKULL IS DEFEAT` track X, patrol period (`6.5–7.2 s`) and initial block duration (`5.2–6.2 s`), all three Floor Rule-Slot positions, `STOP` park pad and Golden Flag Pad coordinates, `OPEN`, `WIN`, and Baba Token spawn poses, robot start pose, and key-light azimuth. Seeds `0..7` were used exclusively for development and timer calibration; declared benchmark seeds are `100..115` (16 seeds in `task.json`); unseen held-out test seeds are `200..215` (16 seeds); layouts `0..215` (216 seeds) were audited in `results/layouts.csv` with **0 problems**.
- **Your own policy:** Add a function `my_policy(env)` to `policies/plans.py` and run `python skills/game2sim/scripts/run_trials.py tasks/baba-is-you-rule-blocks --try my_policy --seeds 100` (leaves `results/trials.csv` untouched), or connect an external VLM / embodied agent via Python (`from env.agent import BabaChamberAgentInterface`) or the stdlib JSON HTTP bridge (`python env/agent.py --seed 100 --port 8765`, exposing `GET /tools`, `GET /observe`, `POST /tool`).
- **What is simplified:**
  - The wheeled rover uses a planar 3-DOF base (`base_x`, `base_y`, `base_yaw`) that cannot tip over; its four wheels are visual.
  - Heavy Word Blocks and the Baba Token carry a centered `34 mm` rubberized top lifting rail over their center of mass so the Panda 2-finger gripper (`80 mm` max opening) can lift `2.00 kg` blocks reliably by pure contact friction without welds or magnetic attachment.
  - Status halos, overhead bars, and archway beacons switch material color programmatically to reflect physical mechanism states; all physical motion (all three `780 N/m` rule-slot springs, Brick Barrier Wall slides, Vault Door slides, patrolling Skull monolith, rising Golden Flag mast, and free-body block/token dynamics) is simulated in MuJoCo.

## Run it

```bash
pip install --no-cache-dir -r tasks/baba-is-you-rule-blocks/env/requirements.txt
python -m unittest discover -s tasks/baba-is-you-rule-blocks/tests -t tasks/baba-is-you-rule-blocks
python skills/game2sim/scripts/run_trials.py tasks/baba-is-you-rule-blocks --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/baba-is-you-rule-blocks --replay --seeds 100-102
python skills/game2sim/scripts/scan_layouts.py tasks/baba-is-you-rule-blocks --seeds 0-215
python skills/game2sim/scripts/check_task.py tasks/baba-is-you-rule-blocks --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 63.1 | 6 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 29.28 | 4 | 35 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 58.89 | 6 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 105 | 0 | 0 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 63.05 | 6 | 100 |
<!-- /results -->

- **Videos & Recordings (immutable release [baba-is-you-rule-blocks-v2](https://github.com/yisuanwang/Game2Sim/releases/tag/baba-is-you-rule-blocks-v2)):**
  - Winning trial (`win`, seed 100, `64.19 s`, `6/6` milestones, `100/100` benchmark score, 720p H.264 with `wrist_cam` PiP and live rule HUD): [win.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/win.mp4)
  - Losing trial (`lose`, seed 100, `30.21 s`, `4/6` milestones, `35/100` benchmark score, showing real `skull_defeat_contact` collision): [lose.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/lose.mp4)
  - 20 Hz `.jsonl.gz` full-state recordings for all 16 declared winning seeds (`100..115`) plus `lose-seed-100`: [recordings.zip](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/recordings.zip)
  - Sibling Robot 2 (UR5e + Wonik Allegro 16-DOF hand) winning video & 16-seed recordings in `v2`: [win_ur5e_allegro.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/win_ur5e_allegro.mp4), [recordings_ur5e_allegro.zip](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/recordings_ur5e_allegro.zip)
  - Sibling Robot 3 (Stanford TidyBot: Kinova Gen3 + Robotiq 2F-85) winning video, close-up still & 16-seed recordings in immutable release [baba-is-you-rule-blocks-v3](https://github.com/yisuanwang/Game2Sim/releases/tag/baba-is-you-rule-blocks-v3): [win_tidybot.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v3/win_tidybot.mp4), [tidybot_at_work.png](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v3/tidybot_at_work.png), [recordings_tidybot.zip](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v3/recordings_tidybot.zip)
- **Shortcut ablation (`rule_logic_enforcement` off):** Verified via `run_trials.py tasks/baba-is-you-rule-blocks --try shortcut --off rule_logic_enforcement --seeds 100`, where `shortcut` completes in `10.94 s` (`>5.8x` faster than `win`), confirming Check 3 actively blocks a working exploit.
- **Exact replay & idle baseline:** `12/12` trials on seeds `100..102` repeated bit-for-bit identically (`All 12 trials came out the same.`), and headless CPU `--try nothing --seeds 100` scored `0/6 (0/100)` with `chamber_time_expired` at `105.0 s`.
- **What was checked in the original game, and what only in simulation:** Rules and word-block mechanics were checked against public *Baba Is You* documentation ([RULES.md](RULES.md)); all trials, ablations, and scores were run in MuJoCo `4.2.0` simulation only. Not tested in the original game, not evaluated with a learned/VLM policy, and not deployed on a physical Franka Panda robot.
- **Checks that do not pass or do not apply, and why:** All 3 checks pass (`3/3 PASS`, `0` problems under `check_task.py --strict`), and all `16/16` unseen held-out seeds (`200..215`) complete cleanly.

## Work record

- **Human hours:** ~6 hours for Robot 1 (mechanism design, pure-contact physics calibration, visual QA across renders and video contact sheets, and submission verification) plus ~3 hours for the sibling UR5e + Wonik Allegro Robot 2 adaptation and `v2` release.
- **What an AI assistant did, and who verified it:** An AI coding assistant helped draft the MJCF generator, procedural Pillow textures, IK controller, physical detectors, unit tests, and media render scripts; `@yisuanwang` verified all 33 unit tests (both pure-stdlib `python3 -S` and full MuJoCo), the 216-layout scan, all 80 trials, exact 12/12 replay, release asset integrity, and visual inspection of all stills and contact-sheet frames against `results/trials.csv`.
- **Attempts that failed, and what fixed them:** Detailed in [NOTES.md](NOTES.md) — widened `SKULL IS DEFEAT` West/East staging clearance (`-1.15 m / +0.94 m`) so the Panda arm in `Q_HOME` never grazes the patrolling monolith while waiting; added dynamic loose floor-block avoidance in `drive_to()` so carrying `OPEN` never clips `baba_token`; latched `RuleSlotSpringMonitor` release to physical spring rebound below `18 mm` (`1.22 mm` measured on lift-off); replaced solid upper partitions with translucent observation glass and added unobstructed top-face Word Block textures clear of the center lifting rail.
- **Help from the core team:** None needed so far.
- **Known limits:** Simulation-only verification (no original-game playthroughs); planar non-tipping wheeled rover base; scripted reference policies only (no learned policy benchmark yet).
