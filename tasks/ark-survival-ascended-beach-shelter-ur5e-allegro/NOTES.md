# Notes — ark-survival-ascended-beach-shelter-ur5e-allegro

Engineering log of empty-scene measurements, dexterous contact physics, issues encountered and fixed, and 10-question self-audit for `ark-survival-ascended-beach-shelter-ur5e-allegro` (**Wheeled Universal Robots UR5e + Wonik Allegro 16-DOF 4-Finger Dexterous Right Hand**).

## Empty-Scene Robot Measurements

| Measure | Measured value (UR5e + Allegro 16-DOF + beach rover) | Compared with level requirement |
|---|---|---|
| Grip force × friction × fingers | 16-DOF Allegro opposing thumb + 3 curled fingers (`rf`, `mf`, `ff`), high-friction fingertips -> `> 38 N` sustained bilateral hold | Heaviest object (`door_panel_0`, `0.68 kg × 9.81 = 6.67 N`) -> `> 5.7×` safety factor, zero drops across 80 trials |
| Non-prehensile push force | Base `act_base_x/y` `±600 N`, UR5e shoulder/elbow `150 Nm`, closed Allegro fist -> `> 40 N` steady lateral push | `1.15 kg` `campfire_striker` (`frictionloss = 1.2 N`, `damping = 4.5 N·s/m`) slides smoothly `0.00 -> 0.260 m` |
| Reach (arm `r_max`) | `0.850 m` UR5e arm reach + `0.14 m` Allegro palm (`~0.99 m` total) | Rack handles `z = 0.44 m`, campfire striker `z = 0.37 m`, doorway latch `z = 0.46 m` all well inside workspace |
| Grip aperture | `0.00..0.115 m` thumb-to-finger span (open pose to power-wrap closure) | Handle thickness `0.040 m` wrapped securely with opposing thumb + 3 fingers |
| Width with load | Rover `0.50 m × 0.50 m`, carried door panel `0.40 m` wide -> `0.52 m` envelope | Minimum bypass width across 176 seeds is `2.661 m` (`> 5×` robot width) |
| Speed (free / loaded) | `2.45 m/s` free, `1.98 m/s` carrying (`4.6 m/s^2` accel) | `~84 m` safe route completes in `173.74–179.63 s` vs `210.0 s` dusk limit (`~30–36 s` headroom) |
| Model size & CPU wall time | `nq = 65, nv = 60, nu = 28`; `~6.9 s` per `win` trial on 1 CPU core | All 80 trials run cleanly on CPU (`on_github` enabled) |

## Design & Physics Architecture

- **True 16-DOF bilateral dexterous contact grasps**: Zero weld constraints, zero gluing, zero teleportation. Every wall beam (`0.58 kg`) and door panel (`0.68 kg`) is grasped via physical opposing contacts between the Allegro thumb (`thumb_con >= 1`) and curled index/middle/ring fingers (`finger_con >= 1`) wrapping around the `0.040 m` timber handle (shown directly in `robot2_work.png`).
- **Three distinct non-grasp/place action kinds**: Identical to Robot 1 and Robot 3 — (1) **Driving** (`drive_to`), (2) **Non-prehensile pushing / sliding** (`ignite_campfire` with a closed Allegro fist pushing `campfire_striker` `0.00 -> 0.260 m` along the hearth slide rail), and (3) **Swinging / latching** (`throw_shelter_latch` swinging `shelter_latch_hinge` past `45 deg`).

## Calibration & Declared Results (`commit 0689b2d`, `code 176f6fc707`)

- `win` (seeds `100..115`): `16/16` completed, `173.74–179.63 s` (mean `176.69 s`), `800/800 XP`, `shelter_secured × 16`.
- `lose` (seeds `100..115`): `0/16` completed, `3.62–17.70 s` (mean `12.23 s`), `0/800 XP`, `dinosaur_attack × 16`.
- `lose_rule_off` (seeds `100..115`): `16/16` completed, `141.94–145.14 s` (mean `143.40 s`, `~33 s` faster than `win`), `800/800 XP`.
- `shortcut` (seeds `100..115`): `0/16` completed, `210.00 s`, `650/800 XP` (`81.25`), `shelter_left_unlatched × 16`.
- `win` unseen (seeds `200..215`): `16/16` completed, `174.11–178.41 s` (mean `176.42 s`), `800/800 XP`.

## Failed and why

1. **Curled Allegro fingertips snagged the underside of panel handles during post-seating vertical lift**
   - *Cause*: Opening the fingers while already translating upward caused proximal/medial phalanges to hook the bottom crossbar of the `0.040 m` timber handle, tilting freshly seated panels out of their recessed slot.
   - *Fix*: Hold the palm stationary for `0.18 s` while spreading thumb + fingers completely to the wide-open hand posture, then step laterally away from the palm-normal direction before rising cleanly out of the slot. Eliminated 100% of post-release tilt across all 80 trials.
2. **Initial UR5e `wrist_cam` pointed too steep along the forearm axis, clipping the approached door handle**
   - *Fix*: Re-oriented `wrist_cam` on `wrist_3_link` with a downward look-ahead pitch aimed directly at `grip_site`; verified in `results/wrist.png` and `model_view.png` that the approached handle sits squarely centered with clear 4-finger shadow alignment.
3. **Closed-fist non-prehensile campfire push needed clean contact alignment without finger snagging**
   - *Fix*: Configured `ignite_campfire` to close the Allegro hand into a compact fist, descend cleanly to the left flank of `campfire_striker` (`x - 0.105 m`), and drive smoothly `0.26 m` along `+X` across the twin hearth rails (`0.260 / 0.260 m` verified in unit tests and all 80 trials).

## Self-Audit (The Ten Questions — `skills/game2sim/references/review.md`)

Level **4 of 5**. Pictures **4 of 5**. Close to the game: **63.9%** (`10` kept, `3` changed, `5` left out). Matches the shared 10-question audit in [`ark-survival-ascended-beach-shelter/NOTES.md`](../ark-survival-ascended-beach-shelter/NOTES.md#self-audit-the-ten-questions--skillsgame2simreferencesreviewmd), with UR5e + Allegro 16-DOF bilateral 4-finger grasping explicitly visible in `robot2_work.png`, `results/preview.png`, `results/wrist.png`, `model_view.png`, and `win_ur5e_allegro.mp4`.
