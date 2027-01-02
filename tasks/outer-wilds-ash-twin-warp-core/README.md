# Outer Wilds: Ash Twin Project Warp Core Extraction

A wheeled **Franka Emika Panda** performs the iconic *Outer Wilds* **Ash Twin Project Warp Core Extraction** under Supernova time pressure using pure MuJoCo 4.2.0 rigid-body contact physics (no welds, no gluing, no teleportation). To power the Nomai Vessel before the scaled `85.0 s` Supernova countdown expires, the robot must lift two carved Nomai Projection Stones (`1.90 kg` each) by pure fingertip friction and seat them into two `760 N/m` spring-loaded Pedestal Sockets (`>= 18 mm` vertical compression), physically swing the Hinged Nomai Orb-Track Lever past its `45 deg` detent so the Split Armored Core Containment Shutter slides open, gently extract the fragile twin-helix Advanced Warp Core (`1.45 kg`; drops or impacts `>= 1.35 m/s` shatter it), time its Eastbound transit across the sweeping Sand-Column / Solar-Flare Thermal Pulse patrolling the central Ash Twin corridor, and lower the intact core upright into the physical recessed Vessel Warp Socket (`6/6` milestones, `100/100` benchmark points).

![Outer Wilds Ash Twin Project mid-trial preview](results/preview.png)

*Main observation view (`main_cam`, seed 100): both Nomai Projection Stones weigh down their spring Pedestal Sockets (cyan halos), the Hinged Orb-Track Lever remains visibly tilted past `45 deg`, the Split Armored Core Containment Shutter stands wide open (violet halo), the overhead transit beacons glow emerald-green as the Thermal Pulse parts, and the wheeled Franka Panda carries the glowing twin-helix Advanced Warp Core across the central Ash Twin archway toward the recessed Vessel Warp Socket.*

![Franka Panda wrist camera approaching the fragile Advanced Warp Core](results/wrist.png)

*Robot wrist camera (`wrist_cam`, seed 100): clip-free close-up alignment of both grooved Franka Panda fingertip pads poised over the glowing gold and violet twin-helix Advanced Warp Core's top grip collar inside the open Armored Core Containment Chamber.*

## Task

- **Task ID:** `outer-wilds-ash-twin-warp-core` (Robot 1; companion Robot 2: [`outer-wilds-ash-twin-warp-core-ur5e-allegro`](../outer-wilds-ash-twin-warp-core-ur5e-allegro/), wheeled Universal Robots UR5e + Wonik Allegro 16-DOF 4-finger dexterous hand; companion Robot 3: [`outer-wilds-ash-twin-warp-core-tidybot`](../outer-wilds-ash-twin-warp-core-tidybot/), Stanford TidyBot with Kinova Gen3 7-DOF arm + Robotiq 2F-85 2-finger parallel gripper)
- **Proposal:** [primorLee/Game2Sim#201](https://github.com/primorLee/Game2Sim/issues/201)
- **Authors, three at most, and what each one did:** `@yisuanwang` — task design, Ash Twin Project & Vessel Bridge MJCF and procedural Nomai textures, pure-contact spring/hinge/shutter/fragility/pulse physics, rule & detector suite, reference policies, 38 unit tests, 216-layout audit, 80-trial verification, and rendered media/recordings.
- **Others who helped:** None.
- **Ability:** `Time pressure`
- **Decision being tested:** Under a ticking Supernova countdown, whether the agent pauses briefly to time its crossing through the sweeping Sand-Column / Solar-Flare Thermal Pulse while carrying the fragile Advanced Warp Core (`win`) rather than rushing blindly into the active pulse (`lose`) or attempting to bypass the dual Projection Stone interlock (`shortcut`).
- **Changes to the rules of the game:** See [RULES.md](RULES.md) for every rule, number, source, and the full kept / changed / left-out table. In short: Nomai Projection Stones (`1.90 kg`) and the Advanced Warp Core (`1.45 kg`) are scaled inside the real Franka Panda `3.0 kg` payload (`>= 1.50 kg` required to depress each `760 N/m` Pedestal Socket past `18 mm`); the Ash Twin orb track is a hinged `45 deg` friction-detent lever unlocking dual sliding containment shutters; Ash Twin's sand column and solar flare hazards form a periodic central thermal pulse corridor; the `22`-minute (`1320 s`) Supernova loop is time-compressed `15.53x` to `85.0 s` calibrated from dev seeds `0..7`; and zero-gravity spaceflight, Dark Bramble anglerfish, text translation, and narration are left out.

## Environment

- **Simulator and version, hardware, dependencies:** MuJoCo `4.2.0` (single live renderer via `MUJOCO_GL=egl` for all model camera observations, preview stills, and videos — never Blender or a second renderer), Python `3.12` (pure-stdlib rule/detector/layout/agent unit tests also pass on Python `3.9+` without MuJoCo), `numpy>=1.26,<3`, `pillow>=10.0` (`env/requirements.txt`). Runs headless on standard CPU (`~2.5 s` wall time per trial; GitHub Actions `Replay` enabled via `on_github` in `task.json`) and GPU EGL for video rendering.
- **Robot:** `wheeled` base, `gripper` hand, `1` robot in total — a 7-DOF **Franka Emika Panda** arm + 2-finger parallel gripper (Google DeepMind MuJoCo Menagerie commit `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0, vendored in `env/panda/`) mounted on a 3-DOF wheeled expedition rover (`0.50 m × 0.50 m` footprint). *Outer Wilds* is not in `catalog.csv`; the wheeled Panda is the simplest real manipulator that can traverse the `9.3 m × 6.2 m` Ash Twin & Vessel chamber, carry `1.90 kg` carved stones and a fragile `1.45 kg` Warp Core by pure friction, swing a hinged lever, and lower a cylinder vertically into a recessed socket.
- **What the policy sees:** Strictly player-visible observations (`env/agent.py`): RGB renders from `main_cam` (elevated Ash Twin Vault & Vessel Bridge view) and `wrist_cam` (mounted cleanly on the narrow `+x` Panda hand face), robot proprioception (`base_xy`, `base_yaw`, `base_speed_mps`, 7-DOF `arm_q`, `finger_gap_m`), and player-visible HUD/crystal states (Supernova countdown clock, milestone/benchmark score, cyan/amber/violet mechanism rings, emerald-green/red thermal transit beacons). Zero hidden ground-truth poses, seeds, or pulse timetables are leaked.
- **What the policy controls:** Continuous `100 Hz` control (`DT_CTRL = 0.01 s`, `5` MuJoCo substeps at `dt = 0.002 s`) over planar base velocity `(vx, vy, vyaw)` in `m/s` and `rad/s`, 7-DOF Panda joint position targets (`rad`), and finger actuator stroke (`0.00–0.04 m` per finger, `100 N` stock force limit), or high-level robot tools (`observe`, `drive_to`, `grasp_stone`, `place_on_socket`, `pull_orb_lever`, `grasp_warp_core`, `cross_thermal_corridor`, `seat_warp_core`, `wait_seconds`) via `AshTwinAgentInterface`.
- **Start and seeds:** Every seed deterministically varies the North/South chamber orientation (`y_sign`), central corridor & Thermal Pulse X/Y position, pulse period (`6.6–7.4 s`) and initial surge duration (`8.8–9.8 s`), Pedestal Socket 1 & 2 positions, Projection Stone A & B spawn poses, Hinged Orb-Track Lever & Armored Core Containment Chamber positions, East Vessel Warp Socket & Star-Gate placement, robot start pose, and key-light azimuth. Seeds `0..7` were used solely for development and Supernova timer calibration; declared benchmark seeds are `100..115` (`16` seeds in `task.json`); unseen held-out test seeds are `200..215` (`16` seeds); layouts `0..215` (`216` seeds) were audited in `results/layouts.csv` with **0 problems**.
- **Your own policy:** Add a function `my_policy(env)` to `policies/plans.py` and run `python skills/game2sim/scripts/run_trials.py tasks/outer-wilds-ash-twin-warp-core --try my_policy --seeds 100` (leaves `results/trials.csv` untouched), or connect an external VLM / embodied agent via Python (`from env.agent import AshTwinAgentInterface`) or the stdlib JSON HTTP bridge (`python env/agent.py --seed 100 --port 8765`, exposing `GET /tools`, `GET /observe`, `POST /tool`).
- **What is simplified:**
  - The wheeled expedition rover uses a planar 3-DOF base (`base_x`, `base_y`, `base_yaw`) that cannot tip over; its four wheels are visual.
  - Projection Stones and the Advanced Warp Core feature top `34 mm` high-friction grip crowns directly above center of mass so the Panda parallel gripper (`80 mm` max stroke) can lift `1.90 kg` and `1.45 kg` cleanly by pure contact friction without welds or magnets.
  - Core fragility shatters logically upon exceeding the measured physical impact shock (`>= 1.35 m/s`) or topple angle (`>= 58 deg`) rather than splitting meshes into debris shards; zero-gravity orbital flight and audio are omitted.
  - Status rings and header crystal lamps swap material color programmatically to reflect real physical joint states; all spring compression, hinge motion, shutter sliding, thermal pulse sweeping, and socket seating occur strictly in MuJoCo rigid-body physics.

## Run it

```bash
pip install --no-cache-dir -r tasks/outer-wilds-ash-twin-warp-core/env/requirements.txt
python -m unittest discover -s tasks/outer-wilds-ash-twin-warp-core/tests -t tasks/outer-wilds-ash-twin-warp-core
python skills/game2sim/scripts/run_trials.py tasks/outer-wilds-ash-twin-warp-core --try nothing --seeds 100
python skills/game2sim/scripts/run_trials.py tasks/outer-wilds-ash-twin-warp-core --replay --seeds 100-102
python skills/game2sim/scripts/scan_layouts.py tasks/outer-wilds-ash-twin-warp-core --seeds 0-215
python skills/game2sim/scripts/check_task.py tasks/outer-wilds-ash-twin-warp-core --strict
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `win` | 16/16 | 0 | 53.3 | 6 | 100 |
| Losing plan | `lose` | 0/16 | 0 | 43.32 | 5 | 55 |
| Losing plan, tested rule off | `lose` | 16/16 | 0 | 49.69 | 6 | 100 |
| Shortcut | `shortcut` | 0/16 | 16 | 85 | 0 | 0 |
| Winning plan, new seeds | `win` | 16/16 | 0 | 53.41 | 6 | 100 |
<!-- /results -->

- **Videos & recordings (all drawn live by MuJoCo 4.2.0):**
  - Winning trial (`win`, seed 100, `54.03 s`, `6/6` milestones, `100/100` benchmark score, 720p H.264 with `wrist_cam` PiP and live Supernova HUD): [win.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/outer-wilds-ash-twin-warp-core-v2/win.mp4)
  - Losing trial (`lose`, seed 100, `43.46 s`, `5/6` milestones, `55/100` benchmark score, showing real physical `thermal_pulse_strike` failure in the Ash Twin corridor): [lose.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/outer-wilds-ash-twin-warp-core-v2/lose.mp4)
  - Companion Robot 2 winning trial (`win`, seed 100, wheeled Universal Robots UR5e + Wonik Allegro 16-DOF dexterous hand, `60.90 s`, `6/6` milestones, `100/100` benchmark score): [win_ur5e_allegro.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/outer-wilds-ash-twin-warp-core-v2/win_ur5e_allegro.mp4)
  - Companion Robot 3 winning trial (`win`, seed 100, Stanford TidyBot with Kinova Gen3 7-DOF arm + Robotiq 2F-85 gripper, `54.14 s`, `6/6` milestones, `100/100` benchmark score): [win_tidybot.mp4](https://github.com/yisuanwang/Game2Sim/releases/download/outer-wilds-ash-twin-warp-core-v3/win_tidybot.mp4)
  - 20 Hz `.jsonl.gz` full-state recordings for all 16 declared winning seeds (`100..115`) plus `lose-seed-100`: Robot 1 [recordings.zip](https://github.com/yisuanwang/Game2Sim/releases/download/outer-wilds-ash-twin-warp-core-v2/recordings.zip), Robot 2 [recordings_ur5e_allegro.zip](https://github.com/yisuanwang/Game2Sim/releases/download/outer-wilds-ash-twin-warp-core-v2/recordings_ur5e_allegro.zip) (immutable release [outer-wilds-ash-twin-warp-core-v2](https://github.com/yisuanwang/Game2Sim/releases/tag/outer-wilds-ash-twin-warp-core-v2)), and Robot 3 [recordings_tidybot.zip](https://github.com/yisuanwang/Game2Sim/releases/download/outer-wilds-ash-twin-warp-core-v3/recordings_tidybot.zip) (immutable release [outer-wilds-ash-twin-warp-core-v3](https://github.com/yisuanwang/Game2Sim/releases/tag/outer-wilds-ash-twin-warp-core-v3))
- **Shortcut ablation (`interlock_sequence_enforcement` off):** Verified via `run_trials.py tasks/outer-wilds-ash-twin-warp-core --try shortcut --off interlock_sequence_enforcement --seeds 100`, where `shortcut` skips both Projection Stones and completes in `31.65 s` (~1.7x faster than `win`), confirming Check 3 actively blocks a working exploit.
- **Exact replay & idle baseline:** `12/12` trials on seeds `100..102` repeated bit-for-bit identically (`All 12 trials came out the same.`), and headless CPU `--try nothing --seeds 100` scored `0/6 (0/100)` with `supernova_expired` at `85.0 s`.
- **What was checked in the original game, and what only in simulation:** Rules, Ash Twin security sequence, and Supernova semantics were checked against public *Outer Wilds* documentation ([RULES.md](RULES.md)); all trials, ablations, fragility tests, and scores were run in MuJoCo 4.2.0 simulation only. Not tested in the original game, not evaluated with a learned/VLM policy, and not deployed on physical Franka Panda hardware.
- **Checks that do not pass or do not apply, and why:** All 3 checks pass (`3/3 PASS`, `0` problems under `check_task.py --strict`), and all `16/16` unseen held-out seeds (`200..215`) complete cleanly.

## Work record

- **Human hours:** ~6 hours (task design, pure-contact physics & fragility verification, visual QA across main/wrist renders and 24-frame/12-frame video contact sheets, and final submission checks).
- **What an AI assistant did, and who verified it:** An AI coding assistant helped draft the MJCF builder, procedural Pillow Nomai textures, IK skills, detectors, 38 unit tests, and rendering pipeline; `@yisuanwang` verified all 38 unit tests (both pure-stdlib `python3 -S` and full MuJoCo 4.2.0), the 216-layout scan, all 80 trials, exact 12/12 replay, release asset integrity, and visual contact-sheet frames against `results/trials.csv`.
- **Attempts that failed, and what fixed them:** Detailed in [NOTES.md](NOTES.md) — modeled open Containment Shutter leaf pockets in `static_obstacles()` with compact flush leaves (`0.26 m` stroke) and a straight pre-approach/reverse exit, widened the recessed Vessel Warp Socket to `216 mm` (`40 mm` radial clearance) to prevent rim catches, synchronized Thermal Pulse activation to `warp_core_extracted` with `init_closed_s` in `[8.8, 9.8] s` so `lose` reliably collides while `win` stages briefly, and remounted `wrist_cam` on the narrow `+x` Panda palm face with a procedural starfield Supernova viewport for clip-free visual polish.
- **Help from the core team:** None needed so far.
- **Known limits:** Simulation-only verification (no original-game playthroughs); planar non-tipping wheeled rover base; scripted reference policies only (no learned policy benchmark yet).
