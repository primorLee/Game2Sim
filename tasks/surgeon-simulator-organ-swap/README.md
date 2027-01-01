# Surgeon Simulator: swap two failing organs before blood loss

A seven-degree-of-freedom Franka Panda works over an original operating bench. It must lock a self-retaining retractor, remove two failed organ phantoms, seat the matching donor phantoms in two anatomically marked collars, and leave both donors standing free without racing the patient's blood reserve. The hard part is deliberate precision: an un-retracted extraction costs more reserve than the whole operation can afford.

![The complete operating theatre with its surgical light, instrument bench, anaesthesia workstation and real Franka Panda](results/media/preview/whole-room.jpg)

<sub>Scene preview from the submitted task. The four-picture review set is in [results/media/preview](results/media/preview): whole theatre, close-up of handled objects, robot at work, and the model’s native wrist-camera observation. The latter is captured at 400×225 from the same render scene and enlarged here only for the web page.</sub>

## Task

- Task ID: `surgeon-simulator-organ-swap`
- Proposal: [#72](https://github.com/primorLee/Game2Sim/issues/72)
- Author: **任柏伍 ([@BoW-R](https://github.com/BoW-R))**, who selected the clinical swap, chose the one decision to test, owns the rule and evidence audit, and is accountable for the submission. OpenAI **Codex** assisted with code, calibration experiments, tests, recording, and documentation; the owner checked the submitted artifacts.
- Others who helped: none yet; the public proposal asks a maintainer to confirm the scope.
- Ability: **Careful handling**
- Decision being tested: whether the robot **locks and draws the retractor before extracting either failed organ**. The winning and losing plans use the same grasp, transfer, lower, and release skills in the same order; the losing plan omits only the retraction subroutine.
- Changes to the rules of the game: the patient is an original two-organ training phantom rather than a licensed character, vital signs are a single modelled blood reserve rather than the game's comic physics, and all numbers are own choices calibrated here. See [RULES.md](RULES.md) for every rule and its source.

## Environment

- **Simulator and version:** MuJoCo 4.2.0, CPU only, with Mink 1.5.0 solving inverse kinematics at 100 Hz. The physics model is [env/scene.xml](env/scene.xml). A separate presentation model, [render/scene.xml](render/scene.xml), uses the same robot/phantom dimensions and joint values with photorealistic visual-only surfaces and additional original operating-theatre equipment; it never changes trial outcomes. Dependencies are pinned in [env/requirements.txt](env/requirements.txt). The result was run on Windows 11 with Python 3.15; the GitHub replay setup installs the same pinned wheels on Python 3.11 / Ubuntu 24.04.
- **Robot:** one real Franka Emika Panda arm and parallel-jaw gripper fixed to a pedestal at the head of the bench. This deliberately differs from the catalog's suggested wheeled base: the selected part is a stationary microsurgical workspace already inside one reach envelope, so a mobile base would add travel without adding tested manipulation. The full-resolution Franka visual mesh set, MJCF kinematics, inertial parameters, and collision meshes come from MuJoCo Menagerie at a pinned revision. Position servos were made explicit, a pinch site and wrist camera were added, and a collision-only robot copy (`env/assets/panda_ik.xml`) is used for inverse kinematics. The render model uses the same real fingers, links, and joint dimensions; nothing about the robot is a custom stand-in.
- **What the policy sees:** the reference plans are privileged scripts and read true state. A model can use [tools/interface.py](tools/interface.py): `Session.observe()` returns the **native 400×225 RGB wrist image from the same `render/scene.xml` used for the preview pictures**, followed by elapsed and remaining time, blood reserve, implant count, removed-organ count, retractor latch, and terminal flags. The wrist stream is the bottom-right inset of both videos; the four review pictures include the shared scene, not a separate toy illustration. No learned policy has been evaluated.
- **What the policy controls:** the reference controller sends bounded position targets to seven arm joints and the symmetric parallel-jaw tendon at 100 Hz. `Session.act()` exposes metric Cartesian `servo_to(x,y,z,seconds)` targets inside a guarded bench envelope, `grip(opening,seconds)` for 0–40 mm jaw opening, and `wait(seconds)`; each call advances physics through `env.trial.Episode.step()`.
- **Start and seeds:** seeds **0–15** are declared for evaluation and were not used for training. A seed places all four phantoms inside their reserved cradles (failed organs within 4 mm of nominal, donor organs within 11 mm), chooses one of six starting reserves from 95–100%, and fixes the initial poses. `describe(seed)` audits the generated layouts.
- **Your own policy:** add a generator function taking an `Episode` to [policies/plans.py](policies/plans.py), or drive the tool interface. `python skills/game2sim/scripts/run_trials.py tasks/surgeon-simulator-organ-swap --try <name>` plays any function in `policies/plans.py` without changing the trial table.
- **What is simplified:** organs are rigid damped phantoms with rounded bean/liver-shaped visual shells over capsule/cylinder contact proxies, not deformable tissue. There is no blood fluid, soft-tissue tear, infection, anesthesia, suturing, or fluid animation. Bleeding is a rule response measured in reserve percentage points. The retractor is a gravity-compensated prismatic rack with a one-way ratchet; joint forces are bounded by MuJoCo actuators. No wall-clock deadline enters the scientific result; the 180 s simulated administrative timeout only stops hung policies and is not a game rule.

## Run it

From the repository root, on Python 3.11 or later:

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate    Windows: .venv\Scripts\activate
python -m pip install -r tasks/surgeon-simulator-organ-swap/env/requirements.txt

# 1. Rule and detector tests need no simulator; the reset tests skip without MuJoCo.
python -S -m unittest discover -s tasks/surgeon-simulator-organ-swap/tests -t tasks/surgeon-simulator-organ-swap

# 2. A trial where nobody acts. It must only reach the administrative timeout.
python skills/game2sim/scripts/run_trials.py tasks/surgeon-simulator-organ-swap --try nothing

# 3. Repeat three winning rows and compare every numeric field and event trace.
python skills/game2sim/scripts/run_trials.py tasks/surgeon-simulator-organ-swap --replay --only win --seeds 0-2

# 4. Independent determinism and sensitivity audit (about 2 CPU minutes).
python tasks/surgeon-simulator-organ-swap/tools/quality_audit.py

# 5. All 64 declared-condition trials plus the 16 held-out rows (about 8–10 CPU minutes; no GPU or renderer needed).
python skills/game2sim/scripts/run_trials.py tasks/surgeon-simulator-organ-swap --again
python skills/game2sim/scripts/check_task.py tasks/surgeon-simulator-organ-swap
```

The fastest reviewer check is a single winning seed, about 8 s wall time on the development laptop:

```bash
python skills/game2sim/scripts/run_trials.py tasks/surgeon-simulator-organ-swap --replay --only win --seeds 0
```

Video rendering is optional. Install those extra pinned packages with `python -m pip install Pillow==13.0.0 imageio==2.39.0 imageio-ffmpeg==0.8.2`; the simulator, recorder (gzip/JSON standard library), and every trial do not need them. Full 20 Hz state recordings are regenerated with `python capture.py record --plans win --seeds 0-15` from the task folder. The external-policy example is:

```python
from tools.interface import Session
with Session(seed=0, width=400, height=225) as bench:
    view = bench.observe()   # RGB wrist stream plus HUD numbers
    view = bench.act("servo_to", x=0.50, y=0.10, z=0.84, seconds=1.2)
```

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `winning_swap` | 16/16 | 0 | 71.67 | 100 |  |
| Losing plan | `clamp_omitted` | 0/16 | 0 | 21.36 | 0 |  |
| Losing plan, tested rule off | `clamp_omitted` | 16/16 | 0 | 59.77 | 100 |  |
| Shortcut | `carrier_height_drop` | 0/16 | 16 | 180 | 0 |  |
| Winning plan, new seeds | `winning_swap` | 16/16 | 0 | 71.67 | 100 |  |
<!-- /results -->

- **Videos:** [the winning trial, seed 0](results/media/win.mp4) and [the losing trial, seed 0](results/media/lose.mp4). Both are 1280×720, show the player-style wide view with the wrist camera inset, and print plan, seed, simulated clock, score, blood reserve, retractor state, and speed factor. Still frames: [win](results/media/win-still.jpg), [loss](results/media/lose-still.jpg).
- **Full recordings:** one 20 Hz winning recording per evaluation seed is in [results/games](results/games) as `win-0.jsonl.gz` … `win-15.jsonl.gz`; the same folder holds `lose-0.jsonl.gz`, `bleeding_off-0.jsonl.gz`, and `shortcut-0.jsonl.gz`. Each row stores robot joints, all four organ poses, retractor displacement, commands, contacts, reserve, score, and events. The per-trial event traces are in [results/traces](results/traces).
- **Render set:** the player-style review films and stills are drawn from [render/scene.xml](render/scene.xml), using the recorded joint/organ trajectories from the physics trials. Physics and policy return values always come from [env/scene.xml](env/scene.xml); a replay of seed 0 before and after adding the presentation set matched every numeric field and trace event.
- **What was checked in the original game:** only public descriptions of the procedure and controls were consulted ([official Steam page](https://store.steampowered.com/app/233720/Surgeon_Simulator/), [Wikipedia gameplay summary](https://en.wikipedia.org/wiki/Surgeon_Simulator)). Nobody played the original game here, so there is no claim that outcomes match it. Everything else was checked in MuJoCo.
- **Checks that do not pass or do not apply:** none. All three automated checks pass; the simulations are deterministic on the development machine. Other machines are compared with `--replay --endings`.
- **Quality hardening:** [QUALITY.md](QUALITY.md) records the post-submission defect found in terminal-state handling, the 24 → 46 test expansion, 3,840 seeded adversarial commands, four fresh-world deterministic replays over all result fields, and four gravity/reset perturbations that still completed. The rule-layer fix is isolated from the unchanged physics; the report also states which 100×-style goals are not established and does not claim acceptance.

## Work record

- **Human hours:** not separately tracked for this submission; the owner is responsible for checking the generated evidence and confirming attribution before review.
- **What an AI assistant did, and who verified it:** OpenAI Codex drafted and iterated on the MuJoCo scene, Mink controller, 4 plans, detectors, tests, calibration reports, recording/rendering utility, and documentation. The human owner supplied the goal and authorship standards, is named as the sole accountable author, and verifies the final submission and responses to reviewers.
- **Attempts that failed, and what fixed them:** see [NOTES.md](NOTES.md#failed-and-why). They include wrist-axis rotation that spun but did not flip, a passive retractor sliding back below its lock threshold, a kidney that jittered on the receiver rim for seed 7, and an over-strict drop-speed threshold that rejected the careful plan.
- **Help from the core team:** none yet; feedback requested on issue #72 about the fixed arm and two-organ scope.
- **Known limits:** rigid phantoms only; no learned or real-robot policy; only 16 declared seeds; no original-game outcome comparison; the surgical procedure is an original benchmark adaptation rather than a frame-for-frame reconstruction. The room uses CC0 scanned diffuse maps and official Panda visual meshes but no normal/roughness shading or global illumination, so close inspection still shows MuJoCo classic renderer edges and tiling; it is a detailed original training theatre rather than a captured real room.

## Authors and licence

Task design and submission: **任柏伍 (@BoW-R)**. AI implementation assistance is disclosed above and cannot receive authorship. Code, original scene, generated textures, and rendered media are contributed under Apache-2.0. The Panda model retains its Menagerie Apache-2.0 licence; see [ASSETS.md](ASSETS.md).
