# Portal: Weighted Cube & Aperture Chamberlock (UR5e + Wonik Allegro)

A wheeled **Universal Robots UR5e** 6-DOF arm equipped with a **Wonik Allegro Right 16-DOF 4-finger dexterous hand** solves the exact same Aperture Science Weighted Cube Test Chamber as Robot 1 ([`portal-weighted-cube-chamber`](../portal-weighted-cube-chamber/), wheeled Franka Emika Panda + 2-finger gripper) using pure MuJoCo 4.2.0 rigid-body contact physics (no welds, no gluing, no teleporting). To unlock the Chamberlock Exit Door, the robot must grasp Weighted Storage Cube A (`2.20 kg`) by pure bilateral thumb-and-finger friction, seat it onto 1500 MW Super Button 1 to physically compress its `860 N/m` spring (`>= 18 mm`) and keep the linked Sliding Glass Security Gate open, time its crossing through twin sweeping Emancipation / Crusher Hazard Bars, physically swing the Hinged Aperture Release Lever past `45 deg` to drop Weighted Companion Cube B (`2.20 kg`) `0.68 m` by gravity from an elevated Pedestal Dropper, carry Companion Cube B back through the hazard corridor, and seat it on Super Button 2 while Cube A continues weighting Button 1. A high score (`6/6` milestones, `100/100` benchmark points) requires satisfying all coupled physical interlocks cleanly before the `80.0 s` test clock (`1.0x` time scale) expires.

![Aperture Science Test Chamber mid-trial preview with UR5e + Wonik Allegro](results/preview.png)

*Main observation view (`main_cam`, seed 100, rendered with the same live MuJoCo 4.2.0 renderer): Storage Cube A weighs down Super Button 1 (cyan halo + open Sliding Glass Security Gate), the Hinged Release Lever remains visibly tilted in the East Vault, and the wheeled UR5e + Wonik Allegro dexterous hand carries Companion Cube B across the central hazard corridor toward Super Button 2.*

![Wonik Allegro 4-finger wrist camera approaching Companion Cube B](results/wrist.png)

*Robot wrist camera (`wrist_cam`, seed 100, live MuJoCo 4.2.0 renderer): close-up alignment of the Wonik Allegro 4-finger dexterous hand over Companion Cube B's rubberized lifting bar on the Pedestal Dropper pickup tray.*

## Task

- **Task ID:** `portal-weighted-cube-chamber-ur5e-allegro` (Robot 2 companion to [`portal-weighted-cube-chamber`](../portal-weighted-cube-chamber/) [Franka Emika Panda] and [`portal-weighted-cube-chamber-tidybot`](../portal-weighted-cube-chamber-tidybot/) [Stanford TidyBot: Kinova Gen3 + Robotiq 2F-85])
- **Proposal:** [primorLee/Game2Sim#172](https://github.com/primorLee/Game2Sim/issues/172)
- **Authors, three at most, and what each one did:** `@yisuanwang` — task design, Aperture Test Chamber MJCF & procedural textures, UR5e + Wonik Allegro integration & 6-DOF IK / 16-DOF multi-finger grasp skills, pure-contact physics verification, 36 unit tests, 216-layout audit, 80-trial verification, and media/recordings.
- **Others who helped:** None.
- **Ability:** `Understanding mechanisms`
- **Decision being tested:** Identical to Robot 1 — whether the agent respects the coupled physical interlocks (keeping Button 1 weighted so the Glass Security Gate stays open, timing transits across the sweeping Emancipation / Crusher Hazard Bars, and pulling the Hinged Release Lever to drop Companion Cube B for Button 2) rather than driving blindly across the hazard (`lose`) or attempting a single-cube relay (`shortcut`).
- **Changes to the rules of the game:** Identical to Robot 1 (`1.0x` time scale, zero scene/rule/seed/mass changes). See [RULES.md](RULES.md) for every rule, number, source, and the full kept / changed / left-out table.

## Environment

- **Simulator, renderer, hardware, dependencies:** **MuJoCo `4.2.0`** (single live renderer `mujoco.Renderer` used for both model observations and all pictures/videos — no offline renderer or Blender), Python `3.12` (pure-stdlib rule/detector/layout unit tests also pass on Python `3.9+` without MuJoCo), `numpy>=1.26,<3`, `pillow>=10.0` (`env/requirements.txt`). Runs headless on standard CPU (`~3.1 s` wall time per trial; GitHub Actions `Replay` enabled via `on_github` in `task.json`) and EGL GPU for video rendering.
- **Robot:** `wheeled` base, `dexterous` hand, `1` robot in total — a 6-DOF **Universal Robots UR5e** arm + 16-DOF **Wonik Allegro Right Hand** (4 anthropomorphic fingers: index, middle, ring, opposing thumb; Google DeepMind MuJoCo Menagerie commit `75baad4273c9baa79bbafd158a96098831a96b3a`, BSD-3-Clause, vendored in `env/ur5e_allegro/`) mounted on the same 3-DOF wheeled Aperture mobile rover (`0.50 m × 0.50 m` footprint) as Robot 1 ([`portal-weighted-cube-chamber`](../portal-weighted-cube-chamber/), Franka Emika Panda + 2-finger parallel gripper), alongside Robot 3 ([`portal-weighted-cube-chamber-tidybot`](../portal-weighted-cube-chamber-tidybot/), Stanford TidyBot: holonomic base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 gripper). Having three distinct robot models across both 2-finger parallel grippers and a 16-DOF 4-finger dexterous hand tests whether a policy learns the chamber mechanisms rather than one manipulator body.
- **What the policy sees:** Strictly player-visible observations (`env/agent.py`): RGB renders from `main_cam` (elevated observation-room view) and `wrist_cam` (attached to the Allegro palm looking into the fingers) produced by the live MuJoCo 4.2.0 renderer, robot proprioception (`base_xy`, `base_yaw`, `base_speed_mps`, 6-DOF `arm_q`, 16-DOF `hand_q`, measured thumb-to-middle `finger_gap_m`), and player-visible HUD/lamp states (clock, milestone/benchmark score, cyan/orange mechanism lamps, green/red hazard transit beacon). Zero hidden ground-truth cube poses, seeds, or hazard timetables are exposed. (The scripted reference plans in `policies/plans.py` read live simulator state for deterministic benchmark verification.)
- **What the policy controls:** Continuous 100 Hz control (`DT_CTRL = 0.01 s`, `5` MuJoCo substeps at `dt = 0.002 s`) over base velocity `(vx, vy, vyaw)` in `m/s` and `rad/s`, 6-DOF UR5e joint position targets (`rad`), and 16-DOF Wonik Allegro finger joint targets (`rad`, `±1.1 Nm` stock torque limit per joint), or high-level robot tools (`observe`, `drive_to`, `grasp_cube`, `place_on_button`, `cross_hazard_corridor`, `pull_release_lever`, `wait_seconds`) via `PortalChamberAgentInterface`.
- **Start and seeds:** Identical deterministic seed generator to Robot 1 (`100..115` declared benchmark seeds in `task.json`; `200..215` unseen held-out seeds; `0..215` audited in `results/layouts.csv` with **0 problems**).
- **Your own policy:** Add a function `my_policy(env)` to `policies/plans.py` and run `python skills/game2sim/scripts/run_trials.py tasks/portal-weighted-cube-chamber-ur5e-allegro --try my_policy --seeds 100` (leaves `results/trials.csv` untouched), or connect an external VLM / embodied agent over Python (`from env.agent import PortalChamberAgentInterface`) or the stdlib JSON HTTP bridge (`python env/agent.py --seed 100 --port 8765`, exposing `GET /tools`, `GET /observe`, `POST /tool`).
- **What is simplified:**
  - The wheeled rover uses a planar 3-DOF base (`base_x`, `base_y`, `base_yaw`) that cannot tip over; its four wheels are visual.
  - Weighted Cubes have a top `34 mm` rubberized lifting bar directly over their center of mass so both the Franka Panda parallel gripper and the Wonik Allegro 4-finger dexterous hand lift `2.20 kg` cleanly by pure bilateral contact friction (`cone="elliptic"`, `impratio="10"`, zero welds or magnetic attachment).
  - Chamber surfaces cannot fracture, and non-Euclidean portals, turrets, and neurotoxin are omitted.
  - Illuminated floor conduits and status indicator rings change material color programmatically to reflect physical mechanism states; all physical motion (button springs, glass gate slides, hazard bar sweeps, lever hinge rotation, dropper rail retraction, Companion Cube gravity fall, and Exit Door slides) is simulated in MuJoCo.

## Run it

```bash
pip install --no-cache-dir -r tasks/portal-weighted-cube-chamber-ur5e-allegro/env/requirements.txt
python -m unittest discover -s tasks/portal-weighted-cube-chamber-ur5e-allegro/tests -t tasks/portal-weighted-cube-chamber-ur5e-allegro
python skills/game2sim/scripts/run_trials.py tasks/portal-weighted-cube-chamber-ur5e-allegro --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/portal-weighted-cube-chamber-ur5e-allegro --replay --only win --seeds 100
python skills/game2sim/scripts/scan_layouts.py tasks/portal-weighted-cube-chamber-ur5e-allegro --seeds 0-215
python skills/game2sim/scripts/check_task.py tasks/portal-weighted-cube-chamber-ur5e-allegro --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 53.77 | 6 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 17.12 | 2 | 5 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 47.48 | 6 | 100 |
| Shortcut | `shortcut` | 0/16 | 15 | 75.99 | 1.06 | 20.62 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 53.66 | 6 | 100 |
<!-- /results -->

- **Videos & Recordings (immutable release [portal-weighted-cube-chamber-v2](https://github.com/yisuanwang/Game2Sim/releases/tag/portal-weighted-cube-chamber-v2)):**
  - Winning trial with UR5e + Wonik Allegro (`win`, seed 100, 720p H.264 with `wrist_cam` PiP and live HUD, live MuJoCo 4.2.0 renderer): [win_ur5e_allegro.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/portal-weighted-cube-chamber-v2/win_ur5e_allegro.mp4)
  - 20 Hz `.jsonl.gz` full-state recordings for all 16 declared winning seeds (`100..115`) plus `lose-seed-100`: [recordings_ur5e_allegro.zip](https://github.com/yisuanwang/Game2Sim/releases/download/portal-weighted-cube-chamber-v2/recordings_ur5e_allegro.zip)
  - Robot 1 (Franka Emika Panda) videos & recordings in release `v2`: [win.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/portal-weighted-cube-chamber-v2/win.mp4), [lose.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/portal-weighted-cube-chamber-v2/lose.mp4), [recordings.zip](https://github.com/yisuanwang/Game2Sim/releases/download/portal-weighted-cube-chamber-v2/recordings.zip)
  - Robot 3 (Stanford TidyBot) video & recordings in release [portal-weighted-cube-chamber-v3](https://github.com/yisuanwang/Game2Sim/releases/tag/portal-weighted-cube-chamber-v3): [win_tidybot.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/portal-weighted-cube-chamber-v3/win_tidybot.mp4), [recordings_tidybot.zip](https://github.com/yisuanwang/Game2Sim/releases/download/portal-weighted-cube-chamber-v3/recordings_tidybot.zip)
- **Shortcut ablation (`dual_button_and_lever_enforcement` off):** Verified via `run_trials.py tasks/portal-weighted-cube-chamber-ur5e-allegro --try shortcut --off dual_button_and_lever_enforcement --seeds 100`, where `shortcut` completes in `22.00 s` (>2.4x faster than `win`), confirming Check 3 actively blocks a working exploit.
- **Exact replay & idle baseline:** Verified bit-for-bit identical via `run_trials.py tasks/portal-weighted-cube-chamber-ur5e-allegro --replay --only win --seeds 100` (`All 1 trials came out the same.`), and headless CPU `--try nothing --seeds 100` scored `0/6 (0/100)` with `test_time_expired` at `80.0 s`.
- **What was checked in the original game, and what only in simulation:** Rules and mechanism dependencies were checked against public *Portal* documentation ([RULES.md](RULES.md)); all trials, ablations, and scores were run in MuJoCo 4.2.0 simulation only. Not tested in the original game, not evaluated with a learned/VLM policy, and not deployed on physical UR5e + Wonik Allegro hardware.
- **Checks that do not pass or do not apply, and why:** All 3 checks pass (`3/3 PASS`, `0` problems under `check_task.py --strict`), and all `16/16` unseen held-out seeds (`200..215`) complete cleanly.

## Work record

- **Human hours:** ~2 additional hours on top of Robot 1's ~6 hours (UR5e + Wonik Allegro kinematic verification, multi-finger grasp/release debugging, 80-trial verification, visual QA across live renders and video contact sheets).
- **What an AI assistant did, and who verified it:** An AI coding assistant helped implement the UR5e + Allegro MJCF loader, exact-quaternion 6-DOF IK, bilateral thumb-and-finger contact detector, and media scripts; `@yisuanwang` verified all 36 unit tests, the 216-layout scan, all 80 trials, exact replay, visual inspection against the ten review questions, and release assets.
- **Attempts that failed, and what fixed them:** Detailed in [NOTES.md](NOTES.md) — fixed a `det=-1` reflection matrix and 180-deg IK singularity, added base-position recoil braking and 3-finger handle centering, constrained UR5e `wrist_2` to the collision-free `+Y` branch at the Pedestal Dropper, added a two-phase thumb-side-swing + synchronized wrist-lift release so lengthening Allegro fingers never hook the handle slot, and added a high-tucked lever approach pose to clear `lever_lug_c` on seed 115. Also documented the honest non-zero slip on `shortcut` seed 101 re-grasp (`0/16` completed).
- **Help from the core team:** None needed so far.
- **Known limits:** Simulation-only verification (no original-game playthroughs); planar non-tipping wheeled rover base; scripted reference policies only (no learned policy benchmark yet).
