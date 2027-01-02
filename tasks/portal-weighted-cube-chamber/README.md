# Portal: Weighted Cube & Aperture Chamberlock

A wheeled **Franka Emika Panda** solves an Aperture Science Weighted Cube Test Chamber using pure MuJoCo 4.2.0 rigid-body contact physics (no welds, no gluing, no teleporting). To unlock the Chamberlock Exit Door, the robot must seat Weighted Storage Cube A (`2.20 kg`) onto 1500 MW Super Button 1 to physically compress its `860 N/m` spring (`>= 18 mm`) and keep the linked Sliding Glass Security Gate open, time its crossing through twin sweeping Emancipation / Crusher Hazard Bars, physically swing the Hinged Aperture Release Lever past `45 deg` to drop Weighted Companion Cube B (`2.20 kg`) `0.68 m` by gravity from an elevated Pedestal Dropper, carry Companion Cube B back through the hazard corridor, and seat it on Super Button 2 while Cube A continues weighting Button 1. A high score (`6/6` milestones, `100/100` benchmark points) requires understanding and satisfying all coupled physical interlocks cleanly before the `80.0 s` test clock expires.

![Aperture Science Test Chamber mid-trial preview](results/preview.png)

*Main observation view (`main_cam`, seed 100): Storage Cube A weighs down Super Button 1 (cyan halo + open Sliding Glass Security Gate), the Hinged Release Lever remains visibly tilted at `67.5 deg` in the East Vault, and the wheeled Franka Panda carries Companion Cube B across the central hazard corridor toward Super Button 2.*

![Franka Panda wrist camera approaching Companion Cube B](results/wrist.png)

*Robot wrist camera (`wrist_cam`, seed 100): close-up alignment of the two Franka Panda fingertip pads over Companion Cube B's rubberized lifting bar on the Pedestal Dropper pickup tray.*

## Task

- **Task ID:** `portal-weighted-cube-chamber` (Robot 1; companion Robot 2 with 16-DOF 4-finger dexterous hand: [`portal-weighted-cube-chamber-ur5e-allegro`](../portal-weighted-cube-chamber-ur5e-allegro/); companion Robot 3: [`portal-weighted-cube-chamber-tidybot`](../portal-weighted-cube-chamber-tidybot/) [Stanford TidyBot: Kinova Gen3 + Robotiq 2F-85])
- **Proposal:** [primorLee/Game2Sim#172](https://github.com/primorLee/Game2Sim/issues/172)
- **Authors, three at most, and what each one did:** `@yisuanwang` — task design, Aperture Test Chamber MJCF & procedural textures, pure-contact physics & spring/lever/dropper mechanisms, rule & detector suite, reference policies, 36 unit tests, 216-layout audit, 80-trial verification, and media/recordings.
- **Others who helped:** None.
- **Ability:** `Understanding mechanisms`
- **Decision being tested:** Whether the agent respects the coupled physical interlocks — keeping Button 1 weighted so the Glass Security Gate stays open, timing transits across the sweeping Emancipation / Crusher Hazard Bars, and pulling the Hinged Release Lever to drop Companion Cube B for Button 2 — rather than driving blindly across the hazard (`lose`) or attempting a single-cube relay (`shortcut`).
- **Changes to the rules of the game:** See [RULES.md](RULES.md) for every rule, number, source, and the full kept / changed / left-out table. In short: cube mass is scaled from `40 kg` to `2.20 kg` inside the real Franka Panda `3.0 kg` payload (`>= 1.80 kg` required to depress the `860 N/m` button spring past `18 mm`); the Vital Apparatus Vent uses a hinged `45 deg` release lever and retracting containment rails; twin sweeping Emancipation / Crusher Hazard Bars guard the central corridor; a `80.0 s` benchmark clock is calibrated from dev seeds `0..7`; and non-Euclidean portals, turrets, and narration are left out.

## Environment

- **Simulator and version, hardware, dependencies:** **MuJoCo `4.2.0`** (single live renderer `mujoco.Renderer` used for both model observations and all pictures/videos — no offline renderer or Blender), Python `3.12` (pure-stdlib rule/detector/layout unit tests also pass on Python `3.9+` without MuJoCo), `numpy>=1.26,<3`, `pillow>=10.0` (`env/requirements.txt`). Runs headless on standard CPU (`~2.3 s` wall time per trial; GitHub Actions `Replay` enabled via `on_github` in `task.json`) and GPU EGL for video rendering.
- **Robot:** `wheeled` base, `gripper` hand, `1` robot in total — a 7-DOF **Franka Emika Panda** arm + 2-finger parallel gripper (Google DeepMind MuJoCo Menagerie commit `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0, vendored in `env/panda/`) mounted on a 3-DOF wheeled Aperture mobile rover (`0.50 m × 0.50 m` footprint). Paired with two other distinct robot models on the exact same chamber, rules, seeds, and `80.0 s` clock: [`portal-weighted-cube-chamber-ur5e-allegro`](../portal-weighted-cube-chamber-ur5e-allegro/) (wheeled **Universal Robots UR5e** 6-DOF arm + **Wonik Allegro Right** 16-DOF 4-finger dexterous hand) and [`portal-weighted-cube-chamber-tidybot`](../portal-weighted-cube-chamber-tidybot/) (**Stanford TidyBot** holonomic base + **Kinova Gen3** 7-DOF arm + **Robotiq 2F-85** gripper). *Portal* is not in `catalog.csv`; the wheeled Panda is the simplest real manipulator that can navigate a `9.3 m × 6.2 m` chamber, lift `2.20 kg` cubes by pure friction, and pull a hinged lever along a circular arc.
- **What the policy sees:** Strictly player-visible observations (`env/agent.py`): RGB renders from `main_cam` (elevated observation-room view) and `wrist_cam` (attached to the Panda hand), robot proprioception (`base_xy`, `base_yaw`, `base_speed_mps`, 7-DOF `arm_q`, `finger_gap_m`), and player-visible HUD/lamp states (clock, milestone/benchmark score, cyan/orange mechanism lamps, green/red hazard transit beacon). Zero hidden ground-truth cube poses, seeds, or hazard timetables are exposed.
- **What the policy controls:** Continuous 20 Hz control (`DT_CTRL = 0.05 s`, `25` MuJoCo substeps at `dt = 0.002 s`) over base velocity `(vx, vy, vyaw)` in `m/s` and `rad/s`, 7-DOF Panda joint position targets (`rad`), and finger actuator stroke (`0.00–0.04 m` per finger, `100 N` stock force limit), or high-level robot tools (`observe`, `drive_to`, `grasp_cube`, `place_on_button`, `cross_hazard_corridor`, `pull_release_lever`, `wait_seconds`) via `PortalChamberAgentInterface`.
- **Start and seeds:** Every seed deterministically varies the North/South chamber layout orientation (`y_sign`), partition and Sliding Glass Security Gate X/Y position, Hazard Bar gantry X, sweep period (`6.4–7.1 s`) and initial closed duration (`5.2–6.2 s`), Super Button 1 & 2 positions, Storage Cube A spawn pose, Release Lever and Pedestal Dropper positions in the East Vault, Exit Door X placement, robot start pose, and key-light azimuth. Seeds `0..7` were used only during development and timer calibration; declared benchmark seeds are `100..115` (16 seeds in `task.json`); unseen held-out test seeds are `200..215` (16 seeds); layouts `0..215` (216 seeds) were audited in `results/layouts.csv` with **0 problems**.
- **Your own policy:** Add a function `my_policy(env)` to `policies/plans.py` and run `python skills/game2sim/scripts/run_trials.py tasks/portal-weighted-cube-chamber --try my_policy --seeds 100` (leaves `results/trials.csv` untouched), or connect an external VLM / embodied agent over Python (`from env.agent import PortalChamberAgentInterface`) or the stdlib JSON HTTP bridge (`python env/agent.py --seed 100 --port 8765`, exposing `GET /tools`, `GET /observe`, `POST /tool`).
- **What is simplified:**
  - The wheeled rover uses a planar 3-DOF base (`base_x`, `base_y`, `base_yaw`) that cannot tip over; its four wheels are visual.
  - Weighted Cubes have a top `34 mm` rubberized lifting bar directly over their center of mass so the Panda 2-finger gripper (`80 mm` max opening) can lift `2.20 kg` cleanly by pure contact friction without welds or magnetic attachment.
  - Chamber surfaces cannot fracture, and non-Euclidean portals, turrets, and neurotoxin are omitted.
  - Illuminated floor conduits and status indicator rings change material color programmatically to reflect physical mechanism states; all physical motion (button springs, glass gate slides, hazard bar sweeps, lever hinge rotation, dropper rail retraction, Companion Cube gravity fall, and Exit Door slides) is simulated in MuJoCo.

## Run it

```bash
pip install --no-cache-dir -r tasks/portal-weighted-cube-chamber/env/requirements.txt
python -m unittest discover -s tasks/portal-weighted-cube-chamber/tests -t tasks/portal-weighted-cube-chamber
python skills/game2sim/scripts/run_trials.py tasks/portal-weighted-cube-chamber --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/portal-weighted-cube-chamber --replay --seeds 100-102
python skills/game2sim/scripts/scan_layouts.py tasks/portal-weighted-cube-chamber --seeds 0-215
python skills/game2sim/scripts/check_task.py tasks/portal-weighted-cube-chamber --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 47.17 | 6 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 15.29 | 2 | 5 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 42.3 | 6 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 80 | 1 | 20 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 47.83 | 6 | 100 |
<!-- /results -->

- **Videos & Recordings (immutable release [portal-weighted-cube-chamber-v2](https://github.com/yisuanwang/Game2Sim/releases/tag/portal-weighted-cube-chamber-v2), single live MuJoCo 4.2.0 renderer):**
  - Winning trial (`win`, seed 100, `44.87 s`, `6/6` milestones, `100/100` benchmark score, 720p H.264 with `wrist_cam` PiP and live HUD): [win.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/portal-weighted-cube-chamber-v2/win.mp4)
  - Losing trial (`lose`, seed 100, `14.38 s`, `2/6` milestones, `5/100` benchmark score, showing real `hazard_bar_strike` collision): [lose.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/portal-weighted-cube-chamber-v2/lose.mp4)
  - Second robot winning trial (`win`, seed 100, wheeled UR5e + Wonik Allegro 16-DOF 4-finger dexterous hand): [win_ur5e_allegro.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/portal-weighted-cube-chamber-v2/win_ur5e_allegro.mp4)
  - Third robot winning trial (`win`, seed 100, Stanford TidyBot — Kinova Gen3 7-DOF + Robotiq 2F-85, release [portal-weighted-cube-chamber-v3](https://github.com/yisuanwang/Game2Sim/releases/tag/portal-weighted-cube-chamber-v3)): [win_tidybot.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/portal-weighted-cube-chamber-v3/win_tidybot.mp4)
  - 20 Hz `.jsonl.gz` full-state recordings for all 16 declared winning seeds (`100..115`) plus `lose-seed-100`: [recordings.zip](https://github.com/yisuanwang/Game2Sim/releases/download/portal-weighted-cube-chamber-v2/recordings.zip) (Robot 1 Panda), [recordings_ur5e_allegro.zip](https://github.com/yisuanwang/Game2Sim/releases/download/portal-weighted-cube-chamber-v2/recordings_ur5e_allegro.zip) (Robot 2 UR5e + Allegro), and [recordings_tidybot.zip](https://github.com/yisuanwang/Game2Sim/releases/download/portal-weighted-cube-chamber-v3/recordings_tidybot.zip) (Robot 3 Stanford TidyBot)
- **Shortcut ablation (`dual_button_and_lever_enforcement` off):** Verified via `run_trials.py tasks/portal-weighted-cube-chamber --try shortcut --off dual_button_and_lever_enforcement --seeds 100`, where `shortcut` completes in `19.06 s` (>2.3x faster than `win`), confirming Check 3 actively blocks a working exploit.
- **Exact replay & idle baseline:** `12/12` trials on seeds `100..102` repeated bit-for-bit identically (`All 12 trials came out the same.`), and headless CPU `--try nothing --seeds 100` scored `0/6 (0/100)` with `test_time_expired` at `80.0 s`.
- **What was checked in the original game, and what only in simulation:** Rules and mechanism dependencies were checked against public *Portal* documentation ([RULES.md](RULES.md)); all trials, ablations, and scores were run in MuJoCo 4.2.0 simulation only. Not tested in the original game, not evaluated with a learned/VLM policy, and not deployed on a physical Franka Panda robot.
- **Checks that do not pass or do not apply, and why:** All 3 checks pass (`3/3 PASS`, `0` problems under `check_task.py --strict`), and all `16/16` unseen held-out seeds (`200..215`) complete cleanly.

## Work record

- **Human hours:** ~6 hours (design review, mechanism physics verification, visual QA across renders and 24-frame/8-frame video contact sheets, and final submission checks).
- **What an AI assistant did, and who verified it:** An AI coding assistant helped draft the MJCF generator, procedural Pillow textures, IK controller, detectors, unit tests, and media render scripts; `@yisuanwang` verified all 36 unit tests (both pure-stdlib `python3 -S` and full MuJoCo), the 216-layout scan, all 80 trials, exact 12/12 replay, release asset integrity, and visual contact-sheet frames against `results/trials.csv`.
- **Attempts that failed, and what fixed them:** Detailed in [NOTES.md](NOTES.md) — fixed hazard gantry staging clearance (`-0.94 m / +0.92 m`, tucked `Q_HOME`), calibrated `init_closed_s` (`[5.2, 6.2] s`) so `lose` never slips through Eastbound by coincidence, raised Pedestal Dropper shroud bottom to `z = 1.00 m` to eliminate an elbow collision stall during Companion Cube retrieval, added a `+0.15 m` vertical lift after releasing the hinged lever so it stays visibly tilted at `67.5 deg`, and lowered MuJoCo `znear` to `0.004` to remove wrist-camera near-plane clipping.
- **Help from the core team:** None needed so far.
- **Known limits:** Simulation-only verification (no original-game playthroughs); planar non-tipping wheeled rover base; scripted reference policies only (no learned policy benchmark yet).
