# Work record — Outer Wilds: Ash Twin Project Warp Core Extraction

## Done

- Designed and implemented an original Ash Twin Project & Vessel Bridge extraction task (`outer-wilds-ash-twin-warp-core`, Category: **Time pressure**) in pure MuJoCo 4.2.0 rigid-body contact physics with zero welds, zero gluing, and zero teleportation.
- Mounted the real 7-DOF **Franka Emika Panda** (MuJoCo Menagerie commit `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0) on a 3-DOF wheeled expedition rover with damped least-squares IK and pure fingertip contact-friction grasping (`condim="4"`, `friction="2.2 0.02 0.002"`, stock 100 N parallel-finger actuator).
- Built five physically coupled Ash Twin & Vessel mechanisms verified in unit tests and full benchmark runs:
  1. Two carved `1.90 kg` Nomai Projection Stones (`stone_a` sandstone-cyan and `stone_b` obsidian-gold) with chamfered prism ribs and top `34 mm` grip crowns over center of mass.
  2. Two spring-loaded Nomai Pedestal Sockets (`760 N/m` vertical slide springs: `0.0 mm` unloaded, `~8.5 mm` at `0.70 kg` < `18 mm` threshold, `~24.0 mm` at `1.90 kg` >= `18 mm` threshold).
  3. Hinged Nomai Orb-Track Lever (`45 deg` detent, `0.80 Nm` hinge frictionloss keeping the lever visibly tilted after release) coupled to the Split Armored Core Containment Shutter (`0.26 m` slide per leaf, opens ONLY once BOTH Projection Stones are seated AND the lever crosses `45 deg`).
  4. Fragile `1.45 kg` twin-helix glowing violet/gold Advanced Warp Core with real velocity-shock (`>= 1.35 m/s`) and topple (`>= 58 deg`) shattering verified by a real MuJoCo gravity-drop test (`test_fragile_warp_core_shatters_on_real_gravity_drop`).
  5. Sweeping twin Sand-Column / Solar-Flare Thermal Pulse curtains guarding the central Ash Twin archway (`period_s` in `[6.6, 7.4] s`, `open_s = 2.65 s`, `init_closed_s` in `[8.8, 9.8] s` synchronized to core extraction), leading to a physical `216 mm` recessed Vessel Warp Socket and sliding East Wall Star-Gate Iris under an `85.0 s` scaled Supernova countdown.
- Wrote 38 unit tests across `tests/test_rules.py`, `tests/test_detect.py`, `tests/test_layout.py`, `tests/test_agent.py`, and `tests/test_reset.py`: `38/38` pass with MuJoCo 4.2.0 and `29/29` pure-stdlib tests pass (`9` MuJoCo tests cleanly skipped) under `python3 -S`.
- Audited 216 procedural layouts (`seeds 0-215`) in `results/layouts.csv` with **0 problems**.
- Executed all 80 trials on clean commit `e92a7bf`:
  - `win` (`100..115`): **16/16** (`53.30 s` mean, `6/6` source, `100/100` benchmark)
  - `lose` (`100..115`): **0/16** (`43.32 s` mean, `5/6` source, `55/100` benchmark, all `thermal_pulse_strike`)
  - `lose_rule_off` (`100..115`, `thermal_pulse_enforcement` OFF): **16/16** (`49.69 s` mean, faster than `win`, `6/6` source, `100/100` benchmark)
  - `shortcut` (`100..115`): **0/16** (`85.00 s` timeout, `0/6` source, `0/100` benchmark, all flagged `premature_lever_bypass_attempt`; completes in `31.65 s` when `interlock_sequence_enforcement` is OFF)
  - `win` unseen new seeds (`200..215`): **16/16** (`53.41 s` mean, `6/6` source, `100/100` benchmark)
- Verified exact `12/12` bit-for-bit replay on seeds `100..102` and `check_task.py --strict` (`3/3 PASS`, `38/38` unit tests OK).
- Calibrated `supernova_time_limit_s = 85.0 s` exclusively from dev seeds `0..7` (`52.36–54.45 s`, `1.56x` slowest dev run) without tuning on declared seeds `100..115` or unseen seeds `200..215`.
- Added companion Robot 2 of another kind ([`outer-wilds-ash-twin-warp-core-ur5e-allegro`](../outer-wilds-ash-twin-warp-core-ur5e-allegro/): wheeled Universal Robots UR5e + Wonik Allegro 16-DOF 4-finger dexterous hand) sharing the exact same chamber, rules, layouts, seeds, policies, scoring, and single live MuJoCo 4.2.0 EGL renderer, and published unified immutable release `outer-wilds-ash-twin-warp-core-v2`.

## Attempts that failed, and what fixed them

1. **Open shutter leaf collision after core extraction (Dev Pass 1):** Initially, open Armored Containment Shutter leaves extended `±0.42 m` unmodeled in `static_obstacles()`, causing A* diagonal departure to graze `shutter_s_c`. Added explicit open shutter leaf pockets to `static_obstacles()`, added a `0.28 m` straight reverse (`clear_chamber`) after vertical lift, and compacted the shutter geometry flush to `-ph + 0.02` (`SHUTTER_STROKE_Y = 0.26 m`, `open_threshold = 0.22 m`).
2. **Recessed Vessel Warp Socket rim catch (Dev Pass 1, seed 4):** An initial `0.088 m` inner socket half-width left only `20 mm` radial margin around the `0.068 m` radius Warp Core, allowing slight pure-friction carry drift to catch the gold rim. Widened `VESSEL_SOCKET_INNER_HALF` to `0.108 m` (`40 mm` radial clearance, `VESSEL_PEDESTAL_HALF = 0.28 m`) and added a `0.12 s` hover settle above the rim before vertical lowering, eliminating rim catches cleanly.
3. **Approach grazing on `core_chamber` (Dev Pass 2):** Because the initial shutter pocket overlapped the inflated obstacle radius of `core_chamber_stand`, A* snapped the goal and brushed the shutter edge on seeds `3, 4, 6, 7`. Moving shutter leaves flush to `x in [cx - 0.21, cx - 0.14]` (leaving `0.37 m > 0.36 m` clearance at `cx - 0.58`) plus a straight pre-approach waypoint at `(cx - 0.88, cy)` resolved every stall (`8/8` dev seeds completed smoothly).
4. **Thermal Pulse timing drift vs `lose` arrival (Dev Pass 2 -> 3):** Activating the Thermal Pulse at shutter-open with `init_closed_s = [5.6, 6.8] s` allowed `lose` (which reaches `x_pulse` `~7.4–8.4 s` after core extraction) to slip through the opening pulse window on several dev seeds. Synchronizing pulse activation to `warp_core_extracted` and calibrating `init_closed_s` to `[8.8, 9.8] s` produced `8/8` clean `thermal_pulse_strike` failures for `lose` while keeping `win` staging brief (`~2.5–3.6 s`).
5. **Visual QA polish (`preview.png` & `wrist.png`):** Initial renders revealed (a) minor near-plane clipping of the Panda palm edge in `wrist_cam` when mounted along `-y`, (b) a south thermal curtain strut poking above the cut-down south bulkhead wall, (c) right-to-left ordering of the three East Wall Star-Gate header lamps, (d) a dim glass viewport on the North-East wall, and (e) subtle coplanar stippling between the shutter armor bar and LED strip. Remounting `wrist_cam` on the narrow `+x` palm face (`pos="0.095 0.0 0.042"`), replacing the protruding strut with a low bronze cap, ordering Star-Gate lamps left-to-right (`STONES | LEVER | CORE`), painting a procedural starfield + Hourglass Twins + Red-Giant Supernova viewport, and offsetting the shutter LED strip cleanly resolved every defect.

## Open / known limits

- Verification is simulation-only (MuJoCo 4.2.0); not tested inside Mobius Digital's original *Outer Wilds* game binary or on physical Panda hardware.
- Mobile rover base is a planar 3-DOF non-tipping platform (`base_x`, `base_y`, `base_yaw`); wheels are visual.
- Only scripted reference policies (`win`, `lose`, `shortcut`, `nothing`) are benchmarked so far; VLM / learned robot-use policies can connect directly via `env/agent.py`.
