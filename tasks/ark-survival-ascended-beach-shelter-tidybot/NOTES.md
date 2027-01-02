# Notes — ark-survival-ascended-beach-shelter-tidybot

Engineering log of empty-scene measurements, Kinova Gen3 + Robotiq 2F-85 contact physics, issues encountered and fixed, and 10-question self-audit for `ark-survival-ascended-beach-shelter-tidybot` (**Stanford TidyBot**).

## Empty-Scene Robot Measurements

| Measure | Measured value (Stanford TidyBot: holonomic base + Kinova Gen3 + Robotiq 2F-85) | Compared with level requirement |
|---|---|---|
| Grip force × friction × fingers | Robotiq 2F-85 split-tendon parallel gripper (`0..255` command, `mu = 2.0`, 2 opposing pads) -> `> 60 N` hold | Heaviest object (`door_panel_0`, `0.68 kg × 9.81 = 6.67 N`) -> `> 9×` safety factor, zero drops across 80 trials |
| Non-prehensile push force | Holonomic base `act_base_x/y` `±600 N`, Kinova Gen3 arm + closed Robotiq 2F-85 -> `> 35 N` steady lateral push | `1.15 kg` `campfire_striker` (`frictionloss = 1.2 N`, `damping = 4.5 N·s/m`) slides smoothly `0.00 -> 0.260 m` |
| Reach (arm `r_max`) | `0.902 m` Kinova Gen3 7-DOF reach mounted on `0.36 m` TidyBot chassis | Rack handles `z = 0.44 m`, campfire striker `z = 0.37 m`, doorway latch `z = 0.46 m` all well inside workspace |
| Grip width | `0.00..0.085 m` Robotiq 2F-85 jaw opening | Handle thickness `0.040 m` (`2.1×` clearance margin for clean capture) |
| Width with load | TidyBot base `0.56 m` diameter, carried door panel `0.40 m` wide -> `0.56 m` envelope | Minimum bypass width across 176 seeds is `2.661 m` (`> 4.7×` robot width) |
| Speed (free / loaded) | `2.14 m/s` free, `1.74 m/s` carrying (`4.6 m/s^2` accel) | `~84 m` safe route completes in `170.00–173.04 s` vs `210.0 s` dusk limit (`~37–40 s` headroom) |
| Model size & CPU wall time | `nq = 58, nv = 53, nu = 14`; `~5.9 s` per `win` trial on 1 CPU core | All 80 trials run cleanly on CPU (`on_github` enabled) |

## Design & Physics Architecture

- **True Robotiq 2F-85 bilateral contact grasps**: Zero weld constraints, zero gluing, zero teleportation. Every wall beam (`0.58 kg`) and door panel (`0.68 kg`) is grasped strictly by simultaneous left and right Robotiq 2F-85 silicone pad friction (`left_con >= 1` and `right_con >= 1`, visible directly in `robot3_work.png`).
- **Kinova Gen3 7-DOF IK with `mujoco.mj_fwdPosition`**: Robotiq 2F-85 includes four-bar linkage equality constraints, so offline IK iterations call `mujoco.mj_fwdPosition` (never `mj_kinematics` alone) on a dedicated `ik_data` copy to keep gripper linkage kinematics exact and eliminate phantom constraint forces.
- **Three distinct non-grasp/place action kinds**: Identical to Robot 1 and Robot 2 — (1) **Driving** (`drive_to`), (2) **Non-prehensile pushing / sliding** (`ignite_campfire` pushing `campfire_striker` `0.00 -> 0.260 m` along the hearth slide rail with a closed Robotiq 2F-85 gripper), and (3) **Swinging / latching** (`throw_shelter_latch` swinging `shelter_latch_hinge` past `45 deg`).

## Calibration & Declared Results (`commit 0689b2d`, `code e4445b0dc7`)

- `win` (seeds `100..115`): `16/16` completed, `170.00–173.04 s` (mean `171.31 s`), `800/800 XP`, `shelter_secured × 16`.
- `lose` (seeds `100..115`): `0/16` completed, `3.84–18.39 s` (mean `12.21 s`), `0/800 XP`, `dinosaur_attack × 16`.
- `lose_rule_off` (seeds `100..115`): `16/16` completed, `141.67–145.36 s` (mean `143.18 s`, `~28 s` faster than `win`), `800/800 XP`.
- `shortcut` (seeds `100..115`): `0/16` completed, `210.00 s`, `650/800 XP` (`81.25`), `shelter_left_unlatched × 16`.
- `win` unseen (seeds `200..215`): `16/16` completed, `169.00–172.41 s` (mean `170.58 s`), `800/800 XP`.

## Failed and why

1. **Direct post-release retract swept Robotiq 2F-85 linkage through freshly seated panels and the doorway latch**
   - *Cause*: After releasing a seated panel or throwing the doorway security bar latch, slewing straight to `HOME_ARM_Q` dipped the lower forearm slightly in Y/Z.
   - *Fix*: Added a clean vertical lift clearance waypoint (`+0.18 m` Z) before transitioning back to `HOME_ARM_Q` after every seat, push, and latch release. Zero snags across all 80 trials.
2. **Robotiq 2F-85 four-bar linkage requires `mj_fwdPosition` in IK**
   - *Fix*: Used `mujoco.mj_fwdPosition(self.model, self.ik_data)` on every DLS IK step and mapped `finger_gap` linearly to the `0..255` Robotiq tendon actuator (`255` closed, `0` open).

## Self-Audit (The Ten Questions — `skills/game2sim/references/review.md`)

Level **4 of 5**. Pictures **4 of 5**. Close to the game: **63.9%** (`10` kept, `3` changed, `5` left out). Matches the shared 10-question audit in [`ark-survival-ascended-beach-shelter/NOTES.md`](../ark-survival-ascended-beach-shelter/NOTES.md#self-audit-the-ten-questions--skillsgame2simreferencesreviewmd), with Stanford TidyBot's Kinova Gen3 + Robotiq 2F-85 bilateral pad grasping explicitly visible in `robot3_work.png`, `results/preview.png`, `results/wrist.png`, and `win_tidybot.mp4`.
