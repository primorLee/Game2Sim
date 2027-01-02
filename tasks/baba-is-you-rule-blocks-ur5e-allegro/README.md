# Baba Is You: Physical Rule-Block Chamber (UR5e + Wonik Allegro)

A wheeled **Universal Robots UR5e** (6-DOF arm) equipped with a **Wonik Allegro Right Hand** (16-DOF 4-finger dexterous hand) solves the exact same physical *Baba Is You* Word-Block Rule Manipulation Chamber as the sibling wheeled Franka Emika Panda task ([`tasks/baba-is-you-rule-blocks/`](../baba-is-you-rule-blocks/)), using pure MuJoCo 4.2.0 rigid-body contact physics (no welds, no gluing, no teleporting). Every room dimension, spring-loaded floor Rule-Slot Pedestal (`780 N/m`, `>= 18 mm` threshold), `2.00 kg` Word Block (`STOP`, `OPEN`, `WIN`), `1.20 kg` Baba Token, retracting Brick Barrier Wall, Locked Vault Door, patrolling `SKULL IS DEFEAT` hazard monolith, `105.0 s` chamber clock, seed set (`100..115`, unseen `200..215`), rule detector, and score is **100% identical** to Robot 1; only the manipulator arm, 16-DOF dexterous hand, IK, and bilateral multi-finger contact detector (`thumb` opposing `index/middle/ring` fingers) change.

All model observations, preview stills, and demonstration videos are rendered by one single live renderer (**MuJoCo `4.2.0`**).

![Baba Is You Physical Rule-Block Chamber mid-trial preview with UR5e + Allegro](results/preview.png)

*Main observation view (`main_cam`, seed 100, MuJoCo `4.2.0`): `STOP` is parked beside Slot 1 (`WALL IS [empty]`, West Brick Barrier Wall open), `OPEN` compresses Slot 2 (`DOOR IS OPEN`, cyan halo + open East Vault Door), `WIN` compresses Slot 3 (`FLAG IS WIN`, glowing Golden Flag Pad + raised Golden Flag), the crimson `SKULL IS DEFEAT` monolith patrols the middle aisle, and the wheeled UR5e + Wonik Allegro 16-DOF hand carries the Baba Token toward victory.*

![Wonik Allegro wrist camera approaching the WIN Word Block](results/wrist.png)

*Robot wrist camera (`wrist_cam` mounted on the Wonik Allegro `palm`, seed 100, MuJoCo `4.2.0`): close-up view of the four articulated Allegro fingers aligning over the golden `WIN` Word Block's rubberized `34 mm` lifting rail inside the East Vault.*

## Sibling robot folders (same level, three distinct robot models)

- **Robot 1 (wheeled + 2-finger parallel gripper):** [`tasks/baba-is-you-rule-blocks/`](../baba-is-you-rule-blocks/) — 7-DOF **Franka Emika Panda** arm + 2-finger parallel gripper (`{"base": "wheeled", "hand": "gripper", "robots": 1}`).
- **Robot 2 (this folder — wheeled + 16-DOF 4-finger dexterous hand):** `tasks/baba-is-you-rule-blocks-ur5e-allegro/` — 6-DOF **Universal Robots UR5e** arm + 16-DOF **Wonik Allegro Right Hand** (`{"base": "wheeled", "hand": "dexterous", "robots": 1}`).
- **Robot 3 (wheeled + 2-finger parallel gripper, distinct manufacturer/arm/gripper):** [`tasks/baba-is-you-rule-blocks-tidybot/`](../baba-is-you-rule-blocks-tidybot/) — **Stanford TidyBot** (holonomic mobile base + **Kinova Gen3** 7-DOF arm + **Robotiq 2F-85** 2-finger parallel gripper, `{"base": "wheeled", "hand": "gripper", "robots": 1}`).

## Task

- **Task ID:** `baba-is-you-rule-blocks-ur5e-allegro`
- **Proposal:** [primorLee/Game2Sim#199](https://github.com/primorLee/Game2Sim/issues/199)
- **Authors, three at most, and what each one did:** `@yisuanwang` — task design, *Baba Is You* Rule-Block Chamber MJCF & procedural Pillow textures, UR5e + Wonik Allegro dexterous-hand integration & bilateral thumb-vs-fingers contact detection, pure-contact physics & spring-loaded rule-slot/door/hazard/flag mechanisms, rule & detector suite, reference policies, 33 unit tests, 216-layout audit, 80-trial verification, and release media/recordings.
- **Others who helped:** None.
- **Ability:** `Understanding mechanisms`
- **Decision being tested:** Whether the agent understands and respects the chamber's physical rule mechanisms — breaking `WALL IS STOP`, forming `DOOR IS OPEN`, timing transits across the patrolling `SKULL IS DEFEAT` monolith to retrieve `WIN`, and forming `FLAG IS WIN` before delivering the Baba Token — rather than driving blindly into the patrolling Skull (`lose`) or attempting a direct delivery to an unpowered Flag Pad (`shortcut`).
- **Scored sub-goals and kinds of action (excluding grasping and placing):**
  - **6 scored sub-goals:** (1) break `WALL IS STOP` by releasing Slot 1 spring rebound, (2) open the West Brick Barrier Wall, (3) form `DOOR IS OPEN` by depressing Slot 2 (`>= 18 mm`), (4) open the East Locked Vault Door, (5) form `FLAG IS WIN` by depressing Slot 3 (`>= 18 mm`, raising the Golden Flag mast `+0.42 m`), and (6) deliver the Baba Token onto the activated Golden Flag Pad (`6/6` milestones, `100/100` benchmark points).
  - **4 non-grasp/place action kinds in one winning trial:** (1) navigating/driving a wheeled base around multi-room barriers, doorways, and loose floor blocks; (2) releasing and depressing spring-loaded floor rule-slot pedestals (`780 N/m`) to mechanically actuate chamber doors and the flag mast; (3) waiting for and traversing motorized split sliding doors; and (4) staging, reading live green/red archway beacons, and timing two dashes across the patrolling `SKULL IS DEFEAT` hazard aisle (Eastbound empty and Westbound loaded). (Grasping and placing the four physical objects are handled by the 16-DOF Allegro hand and are not counted in these four kinds.)
- **Changes to the rules of the game:** Identical to [`tasks/baba-is-you-rule-blocks/RULES.md`](../baba-is-you-rule-blocks/RULES.md); see [RULES.md](RULES.md) for every rule, number, source, and the full 14-line kept / changed / left-out table (`7` kept, `4` changed, `3` left out).

## Environment

- **Simulator, renderer, hardware, dependencies:** **MuJoCo `4.2.0`** (single live renderer for all model camera observations, preview stills, and videos via `MUJOCO_GL=egl`), Python `3.12` (pure-stdlib rule/detector/layout unit tests pass on Python `3.9+` without MuJoCo), `numpy>=1.26,<3`, `pillow>=10.0` (`env/requirements.txt`). Runs headless on standard CPU (`~4–7 s` wall time per trial; GitHub Actions `Replay` enabled via `on_github` in `task.json`) and GPU/headless EGL for rendering.
- **Robot:** `wheeled` base, `dexterous` hand, `1` robot in total — a 6-DOF **Universal Robots UR5e** arm (`universal_robots_ur5e`, BSD-3-Clause) + 16-DOF **Wonik Allegro Right Hand** (`wonik_allegro`, BSD-3-Clause), pinned to Google DeepMind MuJoCo Menagerie commit `75baad4273c9baa79bbafd158a96098831a96b3a` and vendored in `env/ur5e_allegro/`, mounted on the same 3-DOF wheeled mobile rover (`0.48 m × 0.48 m` footprint) on a `0.28 m` pedestal. Uses `cone="elliptic" impratio="10"` for crisp multi-finger friction and real bilateral contact detection (`thumb` geoms AND `index/middle/ring` finger geoms both touching the held object while closing; zero welds, zero gluing, zero teleporting).
- **What the policy sees:** Strictly player-visible observations (`env/agent.py`): live MuJoCo `4.2.0` RGB renders from `main_cam` (`640×360`) and `wrist_cam` (`320×240`, mounted on the Allegro `palm` looking directly into the fingers and object), robot proprioception (`base_xy`, `base_yaw`, `base_speed_mps`, 6-DOF `arm_q`, 16-DOF `hand_q`, `finger_aperture_m` between `th_tip` and `mf_tip`), and player-visible chamber HUD/lamp states (clock, milestone/benchmark score, live `WALL IS STOP` / `DOOR IS OPEN` / `FLAG IS WIN` lamps, door open indicators, and green/red Skull aisle transit beacon). Zero hidden ground-truth object poses, seeds, or patrol timetables are exposed.
- **What the policy controls:** Continuous 100 Hz control (`DT_CTRL = 0.01 s`, `5` MuJoCo substeps at `dt = 0.002 s`) over planar base velocity `(vx, vy, vyaw)` in `m/s` and `rad/s`, 6-DOF UR5e joint position targets (`rad`), and 16-DOF Wonik Allegro joint targets (`rad`, `±1.1 Nm` torque caps), or high-level robot tools (`observe`, `drive_to`, `grasp_object`, `place_in_rule_slot`, `place_on_stop_park`, `place_on_flag_pad`, `cross_skull_aisle`, `wait_seconds`) via `BabaChamberAgentInterface`.
- **Start and seeds:** Byte-identical `env/layout.py` and seed set to Robot 1 (`0..7` dev calibration, `100..115` declared benchmark seeds in `task.json`, `200..215` unseen held-out test seeds; `216/216` layouts audited in `results/layouts.csv` with **0 problems**).
- **Your own policy:** Add a function `my_policy(env)` to `policies/plans.py` and run `python skills/game2sim/scripts/run_trials.py tasks/baba-is-you-rule-blocks-ur5e-allegro --try my_policy --seeds 100`, or connect an external VLM / embodied agent via Python (`from env.agent import BabaChamberAgentInterface`) or the stdlib JSON HTTP bridge (`python env/agent.py --seed 100 --port 8765`).
- **What is simplified:**
  - The wheeled rover uses a planar 3-DOF base (`base_x`, `base_y`, `base_yaw`) that cannot tip over; its four wheels are visual.
  - Heavy Word Blocks and the Baba Token carry the same centered `34 mm` rubberized top lifting rail over their center of mass as Robot 1 so both the Panda parallel gripper and the 4-finger Wonik Allegro hand lift `2.00 kg` blocks cleanly by pure contact friction without welds or magnetic attachment.
  - Status halos, overhead bars, and archway beacons switch material color programmatically to reflect physical mechanism states; all physical motion (all three `780 N/m` rule-slot springs, Brick Barrier Wall slides, Vault Door slides, patrolling Skull monolith, rising Golden Flag mast, and free-body block/token dynamics) is simulated in MuJoCo.

## Run it

```bash
pip install --no-cache-dir -r tasks/baba-is-you-rule-blocks-ur5e-allegro/env/requirements.txt
python -m unittest discover -s tasks/baba-is-you-rule-blocks-ur5e-allegro/tests -t tasks/baba-is-you-rule-blocks-ur5e-allegro
python skills/game2sim/scripts/run_trials.py tasks/baba-is-you-rule-blocks-ur5e-allegro --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/baba-is-you-rule-blocks-ur5e-allegro --replay --only win --seeds 100
python skills/game2sim/scripts/scan_layouts.py tasks/baba-is-you-rule-blocks-ur5e-allegro --seeds 0-215
python skills/game2sim/scripts/check_task.py tasks/baba-is-you-rule-blocks-ur5e-allegro --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 70.48 | 6 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 33.45 | 4 | 35 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 67.92 | 6 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 105 | 0 | 0 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 70.31 | 6 | 100 |
<!-- /results -->

- **Videos & Recordings (immutable release [baba-is-you-rule-blocks-v2](https://github.com/yisuanwang/Game2Sim/releases/tag/baba-is-you-rule-blocks-v2)):**
  - Winning trial with Robot 2 — UR5e + Wonik Allegro (`win`, seed 100, `71.42 s`, `6/6` milestones, `100/100` benchmark score, 720p H.264 with `wrist_cam` PiP and live rule HUD): [win_ur5e_allegro.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/win_ur5e_allegro.mp4)
  - 20 Hz `.jsonl.gz` full-state recordings for all 16 declared winning seeds (`100..115`, UR5e + Allegro): [recordings_ur5e_allegro.zip](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/recordings_ur5e_allegro.zip)
  - Sibling Robot 1 (Franka Panda) videos & recordings in the same `v2` release: [win.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/win.mp4), [lose.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/lose.mp4), [recordings.zip](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v2/recordings.zip)
  - Sibling Robot 3 (Stanford TidyBot: Kinova Gen3 + Robotiq 2F-85) winning video, close-up still & 16-seed recordings in immutable release [baba-is-you-rule-blocks-v3](https://github.com/yisuanwang/Game2Sim/releases/tag/baba-is-you-rule-blocks-v3): [win_tidybot.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v3/win_tidybot.mp4), [tidybot_at_work.png](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v3/tidybot_at_work.png), [recordings_tidybot.zip](https://github.com/yisuanwang/Game2Sim/releases/download/baba-is-you-rule-blocks-v3/recordings_tidybot.zip)
- **Shortcut ablation (`rule_logic_enforcement` off):** Verified via `run_trials.py tasks/baba-is-you-rule-blocks-ur5e-allegro --try shortcut --off rule_logic_enforcement --seeds 100`, where `shortcut` completes in `13.13 s` (`>5.3x` faster than `win`), confirming Check 3 actively blocks a working exploit.
- **Exact replay & idle baseline:** `--replay --only win --seeds 100` repeated bit-for-bit identically (`All 1 trials came out the same.`), and headless CPU `--try nothing --seeds 100` scored `0/6 (0/100)` with `chamber_time_expired` at `105.0 s`.
- **What was checked in the original game, and what only in simulation:** Rules and word-block mechanics were checked against public *Baba Is You* documentation ([RULES.md](RULES.md)); all trials, ablations, and scores were run in MuJoCo `4.2.0` simulation only. Not tested in the original game, not evaluated with a learned/VLM policy, and not deployed on physical UR5e + Allegro hardware.
- **Checks that do not pass or do not apply, and why:** All 3 checks pass (`3/3 PASS`, `0` problems under `check_task.py --strict`), and all `16/16` unseen held-out seeds (`200..215`) complete cleanly.

## Work record

- **Human hours:** ~3 hours for the UR5e + Wonik Allegro second-robot adaptation (on top of ~6 hours for Robot 1): SO(3) palm-down kinematics, 4-finger pre-grasp/opposition/radial-unhook tuning, bilateral thumb-vs-finger contact validation, 80-trial verification, and `v2` media/release QA.
- **What an AI assistant did, and who verified it:** An AI coding assistant helped draft the UR5e + Allegro MJCF integration, 6-DOF IK + 16-DOF hand controller, bilateral contact detector, updated tests, and `v2` render pipeline; `@yisuanwang` verified all 33 unit tests (both pure-stdlib `python3 -S` and full MuJoCo), the 216-layout scan, all 80 trials, exact replay, release asset HTTP 200 integrity, and visual inspection of all stills and contact-sheet frames against `results/trials.csv`.
- **Attempts that failed, and what fixed them:** Detailed in [NOTES.md](NOTES.md) — fixed a `det = -1` reflection bug in the template top-down palm matrix to a proper `det = +1` SO(3) rotation; solved tucked palm-down `Q_HOME` / `Q_CARRY` (`wrist_3 = -pi/2`) so the low-hanging wrist never clips blocks on approach or flips carried blocks sideways; abducted the Allegro thumb (`thj0 = 0.40`) during open descent so `th_distal` clears the block top cleanly before wrapping under the `34 mm` handle rail at `dz = -0.022 m`; and added radial finger extension (`Q_AL_RELEASE`) plus a `-0.085 * finger_dir` unhook slide so 4-finger release leaves `2.00 kg` blocks seated squarely on the `780 N/m` rule slots with zero snag.
- **Help from the core team:** None needed so far.
- **Known limits:** Simulation-only verification (no original-game playthroughs); planar non-tipping wheeled rover base; scripted reference policies only (no learned policy benchmark yet).
