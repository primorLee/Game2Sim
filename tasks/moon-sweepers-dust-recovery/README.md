# Moon Sweepers: recover five lunar dust samples with a brush

A real seven-degree-of-freedom **Franka Emika Panda** works in an original pressurised lunar materials cell. It picks up the supplied brush, sweeps five seeded compacted regolith samples along a low-friction tray and through their recovery gates, returns the brush, and presses the canister latch. The task tests tool-use dexterity rather than combat or locomotion.

![Whole cell rendered from render/scene.xml](results/media/preview/whole-room.jpg)

## Task

- **ID:** `moon-sweepers-dust-recovery`; **game:** Moon Sweepers (official Steam app `5335510`).
- **Proposal:** [#102](https://github.com/primorLee/Game2Sim/issues/102).
- **Human author and accountable owner:** **任柏伍 / @BoW-R**. He chose the part, fixed-base Panda and brush-tool rule. AI coding assistants are disclosed tools used for implementation, calibration, tests and documentation; they are not authors.
- **Ability:** Basic manipulation. Under the repository policy there is no losing plan; the required comparison is winning plan versus a shortcut.
- **Decision tested:** lunar dust counts only when handled with the supplied brush. The shortcut skips the brush and grabs each puck with the gripper; it is recorded as prohibited `direct_dust_handling`. With optional rule `tool_policy` off, the same shortcut completes, showing that the rule is what blocks it.
- **Rules:** see [RULES.md](RULES.md). No game assets, levels, artwork, audio, code or maps are used. The pressurised cleaning cell, five samples, brush, chute and canister latch are an original benchmark adaptation based only on the public game description.

## Environment

- **Simulator:** MuJoCo 4.2.0 CPU and Mink 1.5 inverse kinematics; dependencies pinned in [env/requirements.txt](env/requirements.txt).
- **Robot:** one Franka Emika Panda on a fixed pedestal, using the official MuJoCo Menagerie description at commit `75baad4273c9baa79bbafd158a96098831a96b3a` (Apache-2.0). The physics scene uses the compact collision model in `env/assets`; the presentation scene uses the complete official visual mesh set obtained by `tools/get_assets.py`.
- **Physics:** `env/scene.xml` is a compact collision-calibrated model: five free-body regolith pucks with seeded size/mass, a rigid 0.18 kg brush, a low-friction tray and parallel lanes into the recovery chute, and a spring-damped sliding latch. Arm commands go through force-limited position servos at 100 Hz; contacts, gravity and friction do the work. Trials never run on the presentation scene.
- **Presentation:** `render/scene.xml` is a visual-only high-detail bay built from 86 original procedural equipment meshes, 64 original surface textures, 36 readable signs, lights, the real Panda visuals and a lunar landscape. All render geoms are non-colliding and massless. `capture.py previews` and the wrist-camera interface use the same scene.
- **What a model sees:** `tools.interface.Session.observe()` returns a native 400×225 RGB wrist observation with time, accepted count, recovered mass, seal state and terminal flags. `Session.act()` accepts bounded `servo_to`, `grip`, `wait` calls. The reference plans are privileged scripts; no learned policy is claimed.
- **Seeds:** 16 declared seeds move sample x/y, height and mass, plus small brush-dock jitter. `describe(seed)` audits solvability without physics.

## Run it

From the repository root in Python 3.11+:

```bash
python -m pip install -r tasks/moon-sweepers-dust-recovery/env/requirements.txt
python -m unittest discover -s tasks/moon-sweepers-dust-recovery/tests -t tasks/moon-sweepers-dust-recovery -v
python skills/game2sim/scripts/scan_layouts.py tasks/moon-sweepers-dust-recovery --seeds 0-239
python skills/game2sim/scripts/run_trials.py tasks/moon-sweepers-dust-recovery --again
python skills/game2sim/scripts/check_task.py tasks/moon-sweepers-dust-recovery
```

To regenerate high-resolution media, run from the task folder:

```bash
python tools/get_assets.py                 # pinned official Menagerie visuals, SHA-256 checked
python tools/make_textures.py              # 64 original materials + 36 labels
python tools/make_meshes.py                # 86 original meshes
python capture.py previews --out results/media/preview
python capture.py render win 0 results/media/win.mp4 --speed 4
python capture.py render shortcut 0 results/media/shortcut.mp4 --speed 8
```

`downloads/` is generated, optional for physics and tests, and never required to replay a trial. Without it, `capture.py` falls back transparently to the compact scene and reports `high_fidelity=false`.

## Results

<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `sweep_and_seal` | 16/16 | 0 | 48.07 | 327.38 | 100 |
| Shortcut | `direct_dust_shortcut` | 0/16 | 16 | 180 | 0 | 0 |
<!-- /results -->

See [QUALITY.md](QUALITY.md) for the exact local verification ledger and limitations. The repository tightened its rules on 2 January after this task was built: three different robot models in separate folders, three non-grasp/place action kinds, soft-body handling when applicable and the new form are now required. This single-robot, rigid-puck recovery is therefore a **blocked draft baseline for rework**, not an accepted submission. The six review stills are in [results/media/preview](results/media/preview): whole cell, handled objects close-up, robot at work, wrist observation at 7 s (five pucks visible), lunar window and canister latch. The winning film is 1920×1080 and the shortcut is 1280×720; both are live MuJoCo renders from recorded physics states, with HUD and wrist inset. Full recordings are in `results/games/` (16 win seeds plus representative shortcut, rule-off and idle runs).

## Work record

- **What the AI assistants did:** the expert digital-employee run drafted the physics rules, detectors, Panda controller, plans, scene generators, renderer and initial media. A local Codex pass recovered the original delivery patch, regenerated the committed procedural assets and six previews from the supplied generators, restored the compact Panda collision meshes required by `env/scene.xml`, made render mesh paths portable inside the task, replaced an occluded wrist-camera sample with a visible five-sample frame at t=7.0 s, and authored/executed the local tests and verification records. The human owner remains accountable for checking the final code and evidence before merge.
- **Failed attempts and fixes:** see [NOTES.md](NOTES.md). Failures included mirrored signs, opaque window glass, brush-handle/palm collision, tendon clamp force, sample bridging at the tray/chute gap, intermittent stick-slip contact detection, latch overshoot and reset drift.
- **Not established:** independent human review, acceptance, PR points or authorship in the ICML paper are not yet earned. The AR visuals are a detailed original real-time 3D bay but visibly stylised, not photoreal scan-room quality; no 100× acceptance claim is made. See QUALITY.md for the measured gate status.
