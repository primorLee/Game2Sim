# Native Kinova Gen3 embodiment of the first-belt Factorio workcell
This task tests the exact same shared 76mm production workcell, recipe, rule controls, seeded layouts, physical hatch/drawer/selector and scoring as the Panda and xArm6 tasks. The 7-axis Kinova Gen3 model is translated from the pinned MIT MuJoCo Menagerie Stanford TidyBot arm source at 75baad4273c9baa79bbafd158a96098831a96b3a; every native link transform, mass, inertia orientation and collision/visual mesh is preserved. The source body-chain FK is independently checked against actual Bullet poses in 12 configurations. A real Franka Hand and fixed 30mm metal adapter attach at its original flange, preserving physical jaw contacts. The native arm motor and generated URDF both use OEM Vision V12 ROS effort caps (39 Nm on J1–4, 9 Nm on J5–7), with 1.10 rad/s commanded velocity, a 1.20 rad/s native speed cap and a 16 N mounted-hand jaw command. A native 0.049 mixed-unit articulation ceiling applies around actual hatch/drawer contact, beneath the Franka Hand per-finger 0.050 m/s travel specification. Synchronized low-jerk joint interpolation keeps the physical trajectory near its intended path. These are simulation envelopes, not hard fault thresholds or hardware certification.
The declared uniform 1.85 physical/source clock factor scales all source game durations/fuel/deadline; source seconds equal physical seconds /1.85, quantities, rules, scoring, shared scene and actual motor/solver physics are unchanged. This revision additionally stabilizes actual physical drawer travel after jaw release and selector motion with native measured re-pull; earlier 236.7s winning pilot refers only to the preceding runtime. The preceding physical runtime b2aa9cae67 was independently exercised on all 64 official cases and validated against all 16 native win recordings.

## Task
One complete catalog-scoped finite ore-to-first-belt production work order; supply fuel and ore, retrieve actual iron plates, craft gears, reserve direct plates for the belt recipes and deliver four belts. A losing strategy spends all plates on gears. Raw ore shipment is the shortcut control and scores zero.

## Environment
Exact PyBullet3.2.7 CPU DIRECT physical native Kinova Gen3 seven-axis model with physical 30mm adapter and native Franka Hand. The inherited source XML and native collision/visual meshes are hash-pinned MIT assets, and native FK is independently checked. Grounded workcell layout, friction-only physical jaws, no item welds/pose reset during trial. Actual limits, native overview/wrist observation and move/grasp/release/wait controls in env/. The physical gameplay clock is 1.85× source time (all durations, coal energy accounting and deadline scaled uniformly; source quantities and score unchanged). Original finite workcell abstraction and scope source evidence in RULES.md and ASSETS.md.

## Run it
From repo root with Python3.11: install tasks/factorio-belt-budget-gen3/env/requirements.txt, then python skills/game2sim/scripts/run_trials.py tasks/factorio-belt-budget-gen3 --again --only win,lose,lose_rule_off,shortcut --seeds 41-56 --repeats 1. For actual replay of one trial use --replay --only win --seeds 41; no GPU/network once dependencies installed. The native raw recordings and source commit are the exact reported revision.

## Results
<!-- results -->
| Condition | Plan | Completed | Timeouts | Mean time (s) | Mean score of the game | Mean benchmark score |
|---|---|---|---|---|---|---|
| Winning plan | `reserve_plates` | 16/16 | 0 | 329.86 | 4 | 100 |
| Losing plan | `all_gears` | 0/16 | 0 | 283.71 | 0 | 0 |
| Losing plan, tested rule off | `all_gears` | 16/16 | 0 | 327.83 | 4 | 100 |
| Shortcut | `raw_delivery` | 0/16 | 0 | 65.77 | 0 | 0 |
<!-- /results -->

## Work record
Xiao Cui directed the scoped task and evidence verification; OpenAI assistants assisted native Gen3 model adaptation, control improvements and physical comparison. The exact isolated reference task official 64 rows and16 native wins were produced by real simulator execution and independently validated. Earlier failed variants and CI runs are historical only; no original game executable or real hardware test is claimed.

## Official replay compatibility (console output only)

Current runtime digest `f18650a509`; native evidence media were produced on the previous digest `b2aa9cae67` and remain untouched. The compatibility change adds an output line boundary after `sim.close()` because Bullet leaves a warning mid-line; it also makes physical unit test discovery conditional on installed native dependencies. There is no simulator, robot, policy, scene, scoring, or rule change. [Independent validation run](https://github.com/2018cx/Game2Sim/actions/runs/53271634029) regenerated all 64 official rows, verified *every* non-source-metadata field and every event trace byte against the preceding run, independently replayed all 64 again through the upstream runner, and measured 3,869,831 real solver ticks with zero rate or effort overruns. All 16 genuine winning raw recordings and the recorded losing trajectory were regenerated and their entire decompressed bytes are SHA-256 identical to the prior immutable recordings. Consequently the original direct footage remains native source-state evidence for the physically identical current runtime; its original recording SHA and source digest are explicitly retained. [Complete current compatibility audit](results/native-stdout-compatibility-audit.json).
