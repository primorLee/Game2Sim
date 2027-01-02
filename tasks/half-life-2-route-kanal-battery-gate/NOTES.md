# Work record — Half-Life 2: Route Kanal Counterweight Seesaw, Combine Battery Forcefield & Sluice Gate

## Done

- Designed and implemented an original *Half-Life 2* Route Kanal storm-drain Combine checkpoint (`half-life-2-route-kanal-battery-gate`, Category: **Understanding mechanisms**) in pure MuJoCo 4.2.0 rigid-body contact physics with zero welds, zero gluing, and zero teleporting.
- Integrated real Franka Emika Panda (MuJoCo Menagerie commit `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0) on a 3-DOF wheeled Resistance canal rover with 7-DOF damped-LS IK and pure fingertip contact friction grasping (`condim="4"`, `friction="2.2 0.02 0.002"`, stock 100 N split-tendon finger actuator).
- Built five coupled physical mechanisms verified in unit tests and full benchmark trials:
  1. **Real Hinged Counterweight Basket Seesaw (`Route Kanal` cinderblock puzzle):** zero-actuator passive hinge (`axis="0 1 0"`, `-18.3 deg` UP to `0.0 deg` level DOWN) with `-43.52 N*m` West cast-iron counterweight bias. Loading 0, 1, or 2 Concrete Cinderblocks (`1.85 kg` each) leaves the beam firmly UP (with both Combine Energy Plugs caged beneath an overhead amber steel lockout shroud); loading all 3 cinderblocks tips the beam smoothly onto its lower stop (`0.0 deg`), lowering the battery tray into reach; removing both `0.35 kg` batteries retains `>= +3.0 N*m` holding margin, and removing 1 cinderblock swings the beam right back UP.
  2. **Twin Glowing Combine Energy Plugs & Physical Recessed Forcefield Sockets:** `battery_1` and `battery_2` (`0.35 kg` each) must be lifted from the lowered tray and seated upright (`dot(z_bat, z_world) >= 0.92`) inside physical square socket cavities (`socket_1`, `socket_2`).
  3. **Pulsing Combine Energy Barrier:** twin sliding leaves (`0.90 m` stroke) physically block West-to-East transit until both distinct batteries are seated upright, then retract cleanly (and re-close if a battery is removed).
  4. **Patrolling Combine Manhack Drone Hazard:** rail-guided hovering drone with continuously spinning rotary saw blades and overhead green/red transit beacons (`period_s` in `[6.4, 7.1] s`, `init_guard_s` in `[4.8, 5.8] s`, `open_s = 2.65 s`), cleanly ablated via `manhack_hazard_enforcement`.
  5. **Hinged Canal Sluice Valve Lever & Rusted Canal Bulkhead Gate:** circular-arc hinge pull past `45 deg` (`0.78 N*m` hinge frictionloss retains visible tilt after release) slides open the twin rusted floodgate leaves so the `1.50 kg` Lambda HEV Supply Crate can be delivered onto the East Extraction Dock.
- Wrote 38 unit tests (`tests/test_rules.py`, `tests/test_detect.py`, `tests/test_layout.py`, `tests/test_agent.py`, `tests/test_reset.py`): `38/38` pass with MuJoCo 4.2.0 and `31/31` pure-stdlib tests pass (`7` MuJoCo tests cleanly skipped) under `python3 -S`.
- Calibrated `lockdown_time_limit_s = 150.0 s` strictly from dev seeds `0..7` (`94.73–99.68 s`, `~1.50x` slowest dev win) without tuning on declared seeds `100..115` or unseen seeds `200..215`.
- Audited 216 procedural layouts (`seeds 0-215`): **0 problems** (`results/layouts.csv`).
- Verified all **80 benchmark trials** in `results/trials.csv` against clean core commit `39d7dc6` (code hash `260d7cddc3`):
  - `win` (`100..115`): **16/16** (`94.36–101.19 s`, mean `98.24 s`, `6/6` source, `100/100` benchmark).
  - `lose` (`100..115`): **0/16** (`61.22–66.35 s`, mean `63.80 s`, `4/6` source, `40/100` benchmark, all `manhack_blade_strike`).
  - `lose_rule_off` (`100..115`, `manhack_hazard_enforcement` OFF): **16/16** (`87.51–94.24 s`, mean `90.95 s`, faster than `win`, `6/6` source, `100/100` benchmark).
  - `shortcut` (`100..115`): **0/16** (`150.0 s` timeout, `0/6` source, `0/100` benchmark, `16/16` flagged `forcefield_bypass_attempt`; completes in `18.46 s`, `>5.3x` faster than `win`, when `combine_interlock_enforcement` is OFF).
  - `win` unseen held-out (`200..215`): **16/16** (`94.39–100.59 s`, mean `97.07 s`, `6/6` source, `100/100` benchmark).
  - Idle baseline (`--try nothing --seeds 100`): `0/6 (0/100)`, `lockdown_time_expired` at `150.0 s`.
  - Exact replay (`--replay --seeds 100-102`): **12/12 bit-for-bit identical**.
  - Strict verification (`check_task.py --strict`): **3/3 PASS ("The folder is ready for a review.")**.
- Added companion Robot 2 folder [`../half-life-2-route-kanal-battery-gate-ur5e-allegro/`](../half-life-2-route-kanal-battery-gate-ur5e-allegro/) (wheeled **Universal Robots UR5e** 6-DOF arm + **Wonik Allegro Right Hand** 16-DOF 4-finger dexterous hand) in the same PR on the exact same scene, rules, seeds, and single live **MuJoCo 4.2.0** renderer without altering Robot 1's code hash (`260d7cddc3`).

## Attempts that failed, and what fixed them

1. **Overhead lockout shroud clipping Panda wrist on seesaw approach:** Initial `ss_shroud_top_c` (`size_x = 0.16`, `pos_x = tx - 0.04`) extended over the East edge of the cinderblock cradle, causing the raised Panda wrist to clip the West corner of the shroud while approaching `bay_1`. Trimming the shroud cleanly over the battery tray (`size_x = 0.095, pos_x = tx + 0.02`) and moving its support posts to the West tray edge eliminated wrist clipping AND removed dark post occlusion from `wrist_cam`.
2. **Tilted seesaw bay reach & block bounce:** Initially `SEESAW_FULCRUM_Z = 0.36 m` placed the center bay (`bay_1`) near the top edge of the Panda downward-wrist envelope (`0.106 m` pre-place IK error), causing level-released blocks to tip on the `-19.5 deg` plank. Lowering `SEESAW_FULCRUM_Z` to `0.30 m` (`-0.32 rad` UP), widening bays to `20.5 cm` with low `2.8 cm` inner guide ribs and tall `6.0 cm` outer retaining walls, loading the center bay (`bay_1`) first while outer bays are empty, adding `Q_CARRY_HIGH`, and matching gripper pitch (`_rot_y(beam_pitch)`) seated all 3 blocks dead-center with zero bounce across all dev seeds (`0..7`).
3. **Cinderblock crossbar snagging on open fingers:** Bridge-style twin lifting posts left a `2.8 cm` undercut slot under the rebar handle that occasionally hooked a finger pad during vertical release on the tilted beam. Replacing the collision hull of the lifting bar with a solid raised industrial lug (zero undercut) and extending finger open dwell (`0.22 s`) + vertical clear retract fixed release cleanly (`8/8` dev wins, `0` drops).
4. **Main-camera occlusion of the East Extraction Dock & Combine Overwatch screen overlap:** Initial full-height (`2.4 m`) bulkhead walls hid the East Extraction Dock from `main_cam`, the Manhack overhead gantry beam passed across the blank solid-cyan wall screen, and floor `reflectance` created faint translucent ghost quads beside the barrier. Cutting away the South visual wall wings into waist-high industrial parapets (preserving full `2.4 m` collision height), shifting `main_cam` slightly East and higher (`(0.45, -6.50, 5.55)`), generating a crisp procedural Combine Overwatch CRT telemetry texture mounted clear of the sleeker gantry rail (`x = 2.18`), and setting matte storm-drain concrete `reflectance = 0.0` resolved every visual defect.

## Open / known limits

- Not played in the original Valve *Half-Life 2* game; mechanism fidelity is verified in MuJoCo 4.2.0 simulation only.
- Mobile rover uses a planar 3-DOF base (`base_x`, `base_y`, `base_yaw`) that cannot tip over; wheels are visual.
- Only scripted reference policies (`win`, `lose`, `shortcut`, `nothing`) were benchmarked; learned/VLM policy scores through `env/agent.py` have not yet been evaluated.
