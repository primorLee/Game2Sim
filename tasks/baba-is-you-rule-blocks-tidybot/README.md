# Baba Is You: Physical Rule-Block Chamber (Stanford TidyBot)

A **Stanford TidyBot** (native Stanford holonomic mobile base + **Kinova Gen3** 7-DOF arm + **Robotiq 2F-85** 2-finger parallel gripper) solves the exact same physical *Baba Is You* Word-Block Rule Manipulation Chamber as the sibling Franka Emika Panda ([`tasks/baba-is-you-rule-blocks/`](../baba-is-you-rule-blocks/)) and UR5e + Wonik Allegro ([`tasks/baba-is-you-rule-blocks-ur5e-allegro/`](../baba-is-you-rule-blocks-ur5e-allegro/)) folders, using pure MuJoCo `4.2.0` rigid-body contact physics (no welds, no gluing, no teleporting). Every room dimension, spring-loaded floor Rule-Slot Pedestal (`780 N/m`, `>= 18 mm` threshold), `2.00 kg` Word Block (`STOP`, `OPEN`, `WIN`), `1.20 kg` Baba Token, retracting Brick Barrier Wall, Locked Vault Door, patrolling `SKULL IS DEFEAT` hazard monolith, `105.0 s` chamber clock, seed set (`100..115`, unseen `200..215`), rule detector, and score is **100% identical** to Robots 1 & 2; only the mobile robot chassis/arm/gripper, 7-DOF Kinova Gen3 IK (with continuous revolute joints `tb_joint_{1,3,5,7}`), and Robotiq 2F-85 bilateral silicone pad contact detector (`tb_left_pad` AND `tb_right_pad`) change.

All model observations, preview stills, and demonstration videos are rendered by one single live renderer (**MuJoCo `4.2.0`**).

![Baba Is You Physical Rule-Block Chamber mid-trial preview with Stanford TidyBot](results/preview.png)

*Main observation view (`main_cam`, seed 100, MuJoCo `4.2.0`): `STOP` is parked on the `[X]` pad beside Slot 1 (`WALL IS [empty]`, West Brick Barrier Wall open with green overhead lamp), and Stanford TidyBot (Kinova Gen3 + Robotiq 2F-85) carries the `2.00 kg` cyan `OPEN` Word Block across the central chamber toward Slot 2 (`DOOR IS [slot]`).*

![Stanford TidyBot Kinova Gen3 wrist camera approaching the STOP Word Block](results/wrist.png)

*Robot wrist camera (`wrist_cam`, built-in Kinova Gen3 vision sensor, seed 100, MuJoCo `4.2.0`): close-up view of the two matte-black Robotiq 2F-85 silicone finger pads aligning over the crimson `STOP` Word Block's rubberized `34 mm` top lifting rail.*

## Sibling robot folders (same level, three distinct robot models)

- **Robot 1 (wheeled + 2-finger parallel gripper):** [`tasks/baba-is-you-rule-blocks/`](../baba-is-you-rule-blocks/) — 7-DOF **Franka Emika Panda** arm + 2-finger parallel gripper (`{"base": "wheeled", "hand": "gripper", "robots": 1}`).
- **Robot 2 (wheeled + 16-DOF 4-finger dexterous hand):** [`tasks/baba-is-you-rule-blocks-ur5e-allegro/`](../baba-is-you-rule-blocks-ur5e-allegro/) — 6-DOF **Universal Robots UR5e** arm + 16-DOF **Wonik Allegro Right Hand** (`{"base": "wheeled", "hand": "dexterous", "robots": 1}`).
- **Robot 3 (this folder — wheeled + 2-finger parallel gripper, distinct manufacturer/arm/gripper):** `tasks/baba-is-you-rule-blocks-tidybot/` — **Stanford TidyBot** (holonomic mobile base + **Kinova Gen3** 7-DOF arm + **Robotiq 2F-85** 2-finger parallel gripper, `{"base": "wheeled", "hand": "gripper", "robots": 1}`).

## Task

- **Task ID:** `baba-is-you-rule-blocks-tidybot`
- **Proposal:** [primorLee/Game2Sim#199](https://github.com/primorLee/Game2Sim/issues/199)
- **Authors, three at most, and what each one did:** `@yisuanwang` — task design, *Baba Is You* Rule-Block Chamber MJCF & procedural Pillow textures, Stanford TidyBot (Kinova Gen3 + Robotiq 2F-85) integration & bilateral silicone pad contact detection, pure-contact physics & spring-loaded rule-slot/door/hazard/flag mechanisms, rule & detector suite, reference policies, 33 unit tests, 216-layout audit, 80-trial verification, and release media/recordings.
- **Others who helped:** None.
- **Ability:** `Understanding mechanisms`
- **Decision being tested:** Whether the agent understands and respects the chamber's physical rule mechanisms — breaking `WALL IS STOP`, forming `DOOR IS OPEN`, timing transits across the patrolling `SKULL IS DEFEAT` monolith to retrieve `WIN`, and forming `FLAG IS WIN` before delivering the Baba Token — rather than driving blindly into the patrolling Skull (`lose`) or attempting a direct delivery to an unpowered Flag Pad (`shortcut`).
- **Scored sub-goals and kinds of action (excluding grasping and placing):**
  - **6 scored sub-goals:** (1) break `WALL IS STOP` by releasing Slot 1 spring rebound, (2) open the West Brick Barrier Wall, (3) form `DOOR IS OPEN` by depressing Slot 2 (`>= 18 mm`), (4) open the East Locked Vault Door, (5) form `FLAG IS WIN` by depressing Slot 3 (`>= 18 mm`, raising the Golden Flag mast `+0.42 m`), and (6) deliver the Baba Token onto the activated Golden Flag Pad (`6/6` milestones, `100/100` benchmark points).
  - **4 non-grasp/place action kinds in one winning trial:** (1) navigating/driving a holonomic wheeled base around multi-room barriers, doorways, and loose floor blocks; (2) releasing and depressing spring-loaded floor rule-slot pedestals (`780 N/m`) to mechanically actuate chamber doors and the flag mast; (3) waiting for and traversing motorized split sliding doors; and (4) staging, reading live green/red archway beacons, and timing two dashes across the patrolling `SKULL IS DEFEAT` hazard aisle (Eastbound empty and Westbound loaded). (Grasping and placing the four physical objects are handled by the Robotiq 2F-85 gripper and are not counted in these four kinds.)
- **Changes to the rules of the game:** Identical to [`tasks/baba-is-you-rule-blocks/RULES.md`](../baba-is-you-rule-blocks/RULES.md); see [RULES.md](RULES.md) for every rule, number, source, and the full 14-line kept / changed / left-out table (`7` kept, `4` changed, `3` left out).

## Environment

- **Simulator, renderer, hardware, dependencies:** **MuJoCo `4.2.0`** (single live renderer for all model camera observations, preview stills, and videos via `MUJOCO_GL=egl`), Python `3.12` (pure-stdlib rule/detector/layout unit tests pass on Python `3.9+` without MuJoCo), `numpy>=1.26,<3`, `pillow>=10.0` (`env/requirements.txt`). Runs headless on standard CPU (`~5 s` wall time per trial; GitHub Actions `Replay` enabled via `on_github` in `task.json`) and GPU/headless EGL for rendering.
- **Robot:** `wheeled` base, `gripper` hand, `1` robot in total — **Stanford TidyBot** (`stanford_tidybot`, MIT License, pinned to Google DeepMind MuJoCo Menagerie commit `75baad4273c9baa79bbafd158a96098831a96b3a` and vendored in `env/tidybot/`): native Stanford holonomic mobile base (`0.568 m × 0.568 m`, `60 kg`) + **Kinova Gen3** 7-DOF manipulator (`0.90 m` reach) + **Robotiq 2F-85** 2-finger parallel gripper (`83.8 mm` open, `6.3 mm` closed, 4-bar equality linkage, ~80–110 N grip force inside the official 20–235 N datasheet range). Uses `cone="elliptic" impratio="10"` and real bilateral silicone pad contact detection (`tb_left_pad` AND `tb_right_pad` touching the held object; zero welds, zero gluing, zero teleporting).
- **What the policy sees:** Strictly player-visible observations (`env/agent.py`): live MuJoCo `4.2.0` RGB renders from `main_cam` (`640×360`) and `wrist_cam` (`320×240`, built-in Kinova Gen3 vision module on `tb_bracelet_link`), robot proprioception (`base_xy`, `base_yaw`, `base_speed_mps`, 7-DOF `arm_q`, `finger_gap_m` measured between `tb_left_pad` and `tb_right_pad`), and player-visible chamber HUD/lamp states (clock, milestone/benchmark score, live `WALL IS STOP` / `DOOR IS OPEN` / `FLAG IS WIN` lamps, door open indicators, and green/red Skull aisle transit beacon). Zero hidden ground-truth object poses, seeds, or patrol timetables are exposed.
- **What the policy controls:** Continuous 100 Hz control (`DT_CTRL = 0.01 s`, `5` MuJoCo substeps at `dt = 0.002 s`) over planar base velocity `(vx, vy, vyaw)` in `m/s` and `rad/s`, 7-DOF Kinova Gen3 joint position targets (`tb_joint_1..7`), and Robotiq 2F-85 `tb_fingers_actuator` (`[0, 255]`), or high-level robot tools (`observe`, `drive_to`, `grasp_object`, `place_in_rule_slot`, `place_on_stop_park`, `place_on_flag_pad`, `cross_skull_aisle`, `wait_seconds`) via `BabaChamberAgentInterface`.
- **Start and seeds:** Byte-identical `env/layout.py` and seed set to Robots 1 & 2 (`0..7` dev calibration, `100..115` declared benchmark seeds in `task.json`, `200..215` unseen held-out test seeds; `216/216` layouts audited in `results/layouts.csv` with **0 problems**).
- **Your own policy:** Add a function `my_policy(env)` to `policies/plans.py` and run `python skills/game2sim/scripts/run_trials.py tasks/baba-is-you-rule-blocks-tidybot --try my_policy --seeds 100`, or connect an external VLM / embodied agent via Python (`from env.agent import BabaChamberAgentInterface`) or the stdlib JSON HTTP bridge (`python env/agent.py --seed 100 --port 8765`).
- **What is simplified:**
  - The Stanford TidyBot holonomic base moves via planar 3-DOF `base_x`, `base_y`, `base_yaw` joints that cannot tip over.
  - Heavy Word Blocks and the Baba Token carry the exact same centered `34 mm` rubberized top lifting rail over their center of mass as Robots 1 & 2 so all three robot hands lift `2.00 kg` blocks cleanly by pure contact friction without welds or magnetic attachment.
  - Status halos, overhead bars, and archway beacons switch material color programmatically to reflect physical mechanism states; all physical motion (all three `780 N/m` rule-slot springs, Brick Barrier Wall slides, Vault Door slides, patrolling Skull monolith, rising Golden Flag mast, and free-body block/token dynamics) is simulated in MuJoCo.

## Run it

```bash
pip install --no-cache-dir -r tasks/baba-is-you-rule-blocks-tidybot/env/requirements.txt
python -m unittest discover -s tasks/baba-is-you-rule-blocks-tidybot/tests -t tasks/baba-is-you-rule-blocks-tidybot
python skills/game2sim/scripts/run_trials.py tasks/baba-is-you-rule-blocks-tidybot --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/baba-is-you-rule-blocks-tidybot --replay --only win --seeds 100
python skills/game2sim/scripts/scan_layouts.py tasks/baba-is-you-rule-blocks-tidybot --seeds 0-215
python skills/game2sim/scripts/check_task.py tasks/baba-is-you-rule-blocks-tidybot --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 66.4 | 6 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 31.3 | 4 | 35 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 62.8 | 6 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 105 | 0 | 0 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 66.65 | 6 | 100 |
<!-- /results -->

- **Videos & Recordings (immutable release [baba-is-you-rule-blocks-v3](https://github.com/yisuanwang/Game2Sim/releases/tag/baba-is-you-rule-blocks-v3)):**
  - Winning trial with Robot 3 — Stanford TidyBot (`win`, seed 100, `66.28 s`, `6/6` milestones, `100/100` benchmark score, 720p H.264 with Kinova Gen3 `wrist_cam` PiP and live rule HUD): [win_tidybot.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v3/win_tidybot.mp4)
  - Close-up action still of Stanford TidyBot lifting `STOP` off Slot 1: [tidybot_at_work.png](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v3/tidybot_at_work.png)
  - 20 Hz `.jsonl.gz` full-state recordings for all 16 declared winning seeds (`100..115`, Stanford TidyBot): [recordings_tidybot.zip](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v3/recordings_tidybot.zip)
  - Sibling Robots 1 & 2 videos & recordings in immutable release [baba-is-you-rule-blocks-v2](https://github.com/yisuanwang/Game2Sim/releases/tag/baba-is-you-rule-blocks-v2): [win.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/win.mp4), [lose.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/lose.mp4), [win_ur5e_allegro.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/win_ur5e_allegro.mp4), [recordings.zip](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/recordings.zip), [recordings_ur5e_allegro.zip](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/recordings_ur5e_allegro.zip)
- **Shortcut ablation (`rule_logic_enforcement` off):** Verified via `run_trials.py tasks/baba-is-you-rule-blocks-tidybot --try shortcut --off rule_logic_enforcement --seeds 100`, where `shortcut` completes in `11.93 s` (`>5.5x` faster than `win`), confirming Check 3 actively blocks a working exploit.
- **Exact replay & idle baseline:** `--replay --only win --seeds 100` repeated bit-for-bit identically (`All 1 trials came out the same.`), and headless CPU `--try nothing --seeds 100` scored `0/6 (0/100)` with `chamber_time_expired` at `105.0 s`.
- **What was checked in the original game, and what only in simulation:** Rules and word-block mechanics were checked against public *Baba Is You* documentation ([RULES.md](RULES.md)); all trials, ablations, and scores were run in MuJoCo `4.2.0` simulation only. Not tested in the original game, not evaluated with a learned/VLM policy, and not deployed on physical Stanford TidyBot hardware.
- **Checks that do not pass or do not apply, and why:** All 3 checks pass (`3/3 PASS`, `0` problems under `check_task.py --strict`), and all `16/16` unseen held-out seeds (`200..215`) complete cleanly.

## Work record

- **Human hours:** ~1.5 hours for the Stanford TidyBot third-robot adaptation (on top of ~6 hours for Robot 1 and ~3 hours for Robot 2): sagittal top-down Kinova Gen3 `Q_HOME`/`Q_CARRY` calibration, Robotiq 2F-85 jaw-axis alignment & pad-depth tuning, 80-trial verification, and `v3` media/release QA.
- **What an AI assistant did, and who verified it:** An AI coding assistant helped draft the TidyBot MJCF integration, continuous-joint-aware 7-DOF Kinova Gen3 IK, Robotiq 2F-85 bilateral silicone pad contact detector, updated tests, and `v3` render pipeline; `@yisuanwang` verified all 33 unit tests (both pure-stdlib `python3 -S` and full MuJoCo), the 216-layout scan, all 80 trials, exact replay, release asset HTTP 206 integrity, and visual inspection of all stills and contact-sheet frames against `results/trials.csv`.
- **Attempts that failed, and what fixed them:** Detailed in [NOTES.md](NOTES.md) — replaced the horizontal default Kinova Gen3 home pose with sagittal-plane top-down `Q_HOME` / `Q_CARRY` poses (`grip_site +Z` straight down `-Z`) so lifting and carrying never tilts blocks sideways or triggers large `tb_joint_5` swings; preserved `q_lift[6]` wrist yaw into carry; and aligned `tgt_grasp` directly on `handle_p` (removing `-8 mm` over-descent that wedged the handle rail against `tb_base`), yielding 12 pure bilateral silicone pad contacts (`tb_left_pad` + `tb_right_pad`) with zero palm collision and `80/80` clean trials.
- **Help from the core team:** None needed so far.
- **Known limits:** Simulation-only verification (no original-game playthroughs); planar non-tipping holonomic mobile base; scripted reference policies only (no learned policy benchmark yet).
