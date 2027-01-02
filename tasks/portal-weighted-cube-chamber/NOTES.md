# Work record — Portal: Weighted Cube & Aperture Chamberlock

## Done

- Designed and implemented an original Aperture Science Test Chamber (`portal-weighted-cube-chamber`, Category: **Understanding mechanisms**) in pure MuJoCo 4.2.0 rigid-body contact physics with zero welds, zero gluing, and zero teleporting.
- Integrated real Franka Emika Panda (MuJoCo Menagerie commit `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0) on a 3-DOF wheeled Aperture mobile rover with 7-DOF damped-LS IK and pure fingertip contact friction grasping (`condim="4"`, `friction="2.2 0.02 0.002"`, stock 100 N finger actuator).
- Built five coupled physical mechanisms verified in unit tests and 80 full trials:
  1. Two 2.20 kg Weighted Cubes (Storage Cube A & Companion Cube B) with procedural Aperture panel textures and chamfered bumpers.
  2. Two 1500 MW Heavy-Duty Super-Colliding Super Buttons with real `860 N/m` vertical spring slide joints (`0.0 mm` unloaded, `8.7 mm` at `0.8 kg` < `18 mm` threshold, `24.7 mm` at `2.2 kg` >= `18 mm` threshold).
  3. Mechanically linked split Sliding Glass Security Gate coupled live to Button 1 depression (physically re-closes if Cube A is lifted off Button 1).
  4. Twin opposing sweeping Emancipation / Crusher Hazard Bars powered by Button 1 (`period_s` in `[6.4, 7.1] s`, `open_s = 2.50 s`, `init_closed_s` in `[5.2, 6.2] s`).
  5. Hinged Aperture Release Lever (`45 deg` detent, `0.78 Nm` hinge frictionloss so the lever visibly remains tilted at `~67.5 deg` after gripper release) unlatching retracting containment rails on an elevated Pedestal Dropper so Companion Cube B falls `0.68 m` by gravity onto an open-front pickup tray, plus a Chamberlock Exit Door with three live indicator lamps.
- Wrote 36 unit tests (`tests/test_rules.py`, `tests/test_detect.py`, `tests/test_layout.py`, `tests/test_agent.py`, `tests/test_reset.py`): `36/36` pass with MuJoCo and `29/29` pure-stdlib tests pass (`7` MuJoCo tests cleanly skipped) under `python3 -S`.
- Scanned 216 procedural layouts (`seeds 0-215`): **0 problems** (`results/layouts.csv`).
- Executed all 80 trials on clean commit `7bbcd1c`:
  - `win` (`100..115`): **16/16** (`47.17 s` mean, `6/6` source, `100/100` benchmark)
  - `lose` (`100..115`): **0/16** (`15.29 s` mean, `2/6` source, `5/100` benchmark, all `hazard_bar_strike`)
  - `lose_rule_off` (`100..115`, `hazard_bar_enforcement` OFF): **16/16** (`42.30 s` mean, faster than `win`, `6/6` source, `100/100` benchmark)
  - `shortcut` (`100..115`): **0/16** (`80.0 s` timeout, `1/6` source, `20/100` benchmark, all flagged `single_cube_relay_attempt`; completes in `19.06 s` when `dual_button_and_lever_enforcement` is OFF)
  - `win` unseen new seeds (`200..215`): **16/16** (`47.83 s` mean, `6/6` source, `100/100` benchmark)
- Calibrated `test_time_limit_s = 80.0 s` solely from dev seeds `0..7` (`44.89–51.38 s`, `1.56x` slowest dev run) without tuning on reported seeds `100..115` or unseen seeds `200..215`.

## Attempts that failed, and what fixed them

1. **Staging clearance near Emancipation Hazard Gantry:** On initial prototype seeds `100..101`, `west_stage` (`0.78 m` from hazard center) allowed the outstretched Panda gripper to graze the sweeping bar while staging. Widened `x_gate - x_hazard` to `1.66 m`, moved staging points to `-0.94 m / +0.92 m`, and tucked `Q_HOME` (`joint2=-0.58, joint4=-2.42`), eliminating false strikes across all 32 winning seeds (`100..115` and `200..215`).
2. **Seed-101 accidental Eastbound slip-through in `lose`:** Initial `init_closed_s` (`3.3–4.1 s`) occasionally coincided with the drive time from Button 1 to the hazard lane. Adjusting `init_closed_s` to `[5.2, 6.2] s` ensured blind crossing consistently collides with the closed sweeping bars (`0/16` in `lose`, `16/16` in `lose_rule_off`).
3. **Elbow collision against elevated Pedestal Dropper shroud:** During `grasp_cube("cube_b")`, the Panda elbow clipped `dropper_guide_w_c` at `z = 0.78–0.94 m`, causing a `35 s` drive timeout stall. Raising `DROPPER_RAIL_Z` to `0.88 m`, raising the visual/collision glass shroud base to `z = 1.00 m`, and tucking `Q_HOME` removed the stall completely (`win` time dropped from `~82 s` to `44.6–52.5 s`).
4. **Release Lever snapping back on gripper retreat:** Moving straight from the tilted lever pose back to `Q_HOME` swept the opened jaws through the lever lug, pushing it back to `5.5 deg`. Adding a `+0.15 m` vertical lift clear of the lug before returning to `Q_HOME` (with `frictionloss=0.78`) kept the lever visibly latched at `67.5 deg`.
5. **Wrist-camera near-plane clipping & exit door visual polish:** MuJoCo's default `znear="0.02"` (scaled by ~10 m scene extent -> `20 cm` near clip) clipped close-up Companion Cube wrist views, and open Chamberlock Exit leaves protruded past the header frame. Lowering `znear` to `0.004` (`~4 cm`), removing the redundant top cylinder over the painted heart face, adding recessed exit door pockets, moving the Chamber `04` signboard to `x = -4.02`, and adding a dark-slate gradient skybox resolved every visual defect.

## Open / known limits

- Not played in the original Valve *Portal* game; mechanism fidelity is verified in MuJoCo simulation only.
- Mobile rover uses a planar 3-DOF base (`base_x`, `base_y`, `base_yaw`) that cannot tip over; wheels are visual.
- Only scripted reference policies (`win`, `lose`, `shortcut`, `nothing`) were benchmarked; learned/VLM policy scores through `env/agent.py` have not yet been evaluated.
