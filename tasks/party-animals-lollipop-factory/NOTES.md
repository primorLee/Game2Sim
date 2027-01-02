# Notes — party-animals-lollipop-factory

Engineering log of design choices, layout invariants, pure-physics calibration, and issues encountered and fixed while building `party-animals-lollipop-factory`.

## Design & Physics Architecture

- **Pure MuJoCo 4.2.0 contact physics**: Zero weld constraints, zero gluing, zero teleportation. Every candy (`lollipop_0` `0.72 kg`, `candy_0..3` `0.38 kg`) is an independent rigid `freejoint` body grasped strictly by Panda parallel-jaw finger-pad friction (`friction="2.0 0.01 0.001"`, `±100 N` split-tendon actuator), lifted along smooth IK splines, carried upright, and dropped by gravity into the recessed trapdoor pit (`z = -0.24 m`) or onto the closed steel trapdoor lid (`z = +0.026 m`).
- **Pixel-exact recessed trapdoor pit without Z-fighting**: `env/scene.py` draws one master `2048×1664` candy-factory floor texture in memory and slices it into four exact slabs (`floor_n.png`, `floor_s.png`, `floor_w.png`, `floor_e.png`) framing the open pit, with zero coplanar floor decals.
- **Single Awareness-of-Others decision**: `win` and `lose` run the exact same `_haul_factory_candies` loop and identical low-level manipulation skills (`throw_chute_lever`, `grasp_candy`, `deposit_candy`, `drive_to`). The sole difference is `avoid_rival_turf=True` (routes around the solid Factory Divider Vat via the Safe Side Bypass Aisle) vs. `avoid_rival_turf=False` (drives straight down the shortest central factory corridor past the patrolling Rival Brawler).

## Failed and why

1. **Initial 160-seed layout scan flagged lever clearance & bypass path pinch (`seeds 19, 68, 73` + all lever stands)**
   - *Cause*: `LEVER_STAND_DIST = 0.56 m` placed the robot stand exactly on the `0.42 m` AABB boundary of the lever pedestal, and tall `div_hy` (`1.20–1.32 m`) + `div_y` (`±0.14 m`) overlapped the south apron on extreme seeds.
   - *Fix*: Increased `LEVER_STAND_DIST` to `0.58 m`, capped `div_hy` to `1.02–1.14 m` (`div_y` in `[-0.10, 0.10]`), and split chute arrival into `CHUTE_PRE_STAND_Y` + straight glide to `CHUTE_STAND_Y`. Result: `0/160` layout problems.
2. **Trapdoor leaves jammed at `39 deg` (`0.684 rad`) when opening**
   - *Cause*: Mounting the hinges inside the pit at `z = -0.012 m` caused the hinge edge of the rotating steel leaves to bind against `floor_w_c`/`floor_e_c`.
   - *Fix*: Mounted the hinge pins flush above the rim at `z = +0.015 m` with `+0.015 m` inward leaf offset so both leaves swing smoothly across `0..1.85 rad`.
3. **Panda arm out of reach on initial chute deposit (`0.83 m > r_max = 0.792 m`)**
   - *Cause*: Standing at `y = -1.98 m` to drop over `y = -2.85 m` exceeded Panda's `0.792 m` spherical reach.
   - *Fix*: Added `CHUTE_PRE_STAND_Y` staging plus a straight glide to `CHUTE_STAND_Y = -2.13 m` and drop target `CHUTE_Y + 0.10 = -2.75 m` (`0.62 m` reach, right in Panda's dexterous sweet spot).
4. **Damped Panda joints lagged `4–7 cm` behind grasp descent + `supply_rail_c` blocked hand**
   - *Cause*: Two stacked issues — Panda's damped `joint2`/`joint6` lagged behind the `0.36 s` descent ramp, and the North conveyor backing rail sat only `0.08 m` behind the candy centers, colliding with Panda's hand body and pushing the base backward `8 cm`.
   - *Fix*: Added a closed-loop `grip_site` settle check (`< 10 mm`) before closing jaws, shifted `supply_rail_c` north by `0.24 m` (`0.32 m` behind candy handles), and aligned `lollipop_0`'s collision box with its X-Z visual disc. Grasp reliability jumped immediately to `5/5` (`100%`).
5. **5th candy stacked on top of 4th candy inside narrow chute (`z = +0.112 m`)**
   - *Cause*: With `CHUTE_HALF_X = 0.54 m`, drop slots were only `18 cm` apart while wrapped candies are `15.6 cm` wide, so slight lateral bounce caused `candy_2` to land atop `candy_0`.
   - *Fix*: Widened the chute pit to `CHUTE_HALF_X = 0.66 m` (`23 cm` slot pitch), lowered release height slightly (`0.415 / 0.385 m`) to eliminate bounce, and adjusted `rival_x` outward by `0.08 m` to preserve `>= 0.95 m` passive clearance across all 160 seeds.
6. **Direct central approach overshot North candy stand by `10.5 cm` in `lose_rule_off`**
   - *Cause*: Approaching straight North (`+Y`) at `1.68 m/s` exited `drive_to` at `dist <= 0.03 m` before the `52 kg` rover decelerated to zero, coasting past `stand` while IK solved for the old pose.
   - *Fix*: Added a kinematic braking velocity envelope `sqrt(2.8 * dist)` on the final waypoint plus a velocity settle check (`<= 0.025 m/s`) before exiting `drive_to`. Result: `40/40` dev-seed trials (`0..7` × 5 conditions) passed cleanly (`win` `137.0–141.2 s`, `lose_off` `91.8–93.2 s`, `short_off` `130.7–134.6 s`).
7. **Early EGL renders overexposed floor tiles and mis-aimed `wrist_cam` & signal lamp**
   - *Cause*: Combined light intensities summed to `1.89` over bright pastel tiles (clipping to `#FFFFFF`), the signal lamp sat on the north side of its housing facing away from `main_cam`, and `wrist_cam` aimed outward along `+Y`.
   - *Fix*: Balanced skylight + fill lighting, deepened warm caramel floor tiles & cool slate skybox, mounted a 360-degree glowing signal orb on top of the lever post, and mounted `wrist_cam` on the robot-facing side of the hand looking forward-down across the jaws onto the Giant Lollipop.

## Self-audit (the ten questions from `references/review.md`)

Shared with Robot 2 (`tasks/party-animals-lollipop-factory-ur5e-allegro/NOTES.md`):

- **Summary**: Level **4 of 5**. Pictures **3 of 5**. Close to the game: **63%** (3 kept, 3 changed, 2 missing on an 8-line Lollipop Factory breakdown).
- **Robots**: Robot 1 (`party-animals-lollipop-factory`, Wheeled Franka Emika Panda 7-DOF + 2-finger gripper — 80/80 trials pass strictly) and Robot 2 (`party-animals-lollipop-factory-ur5e-allegro`, Wheeled Universal Robots UR5e 6-DOF + Wonik Allegro 16-DOF 4-finger dexterous hand — 80/80 trials pass strictly); a 3rd distinct robot model is queued as the next commit to this PR.
- **Full 10-question table, faults found, and priority improvements**: See [`../party-animals-lollipop-factory-ur5e-allegro/NOTES.md`](../party-animals-lollipop-factory-ur5e-allegro/NOTES.md#self-audit-the-ten-questions-from-referencesreviewmd) (`Q1: no`, `Q2: yes`, `Q3: yes`, `Q4: yes`, `Q5: yes`, `Q6: no`, `Q7: yes`, `Q8: no`, `Q9: yes`, `Q10: yes`).
