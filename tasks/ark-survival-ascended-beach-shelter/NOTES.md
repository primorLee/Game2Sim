# Notes — ark-survival-ascended-beach-shelter

Engineering log of design choices, empty-scene robot measurements, pure-physics calibration, issues encountered and fixed, and 10-question self-audit for `ark-survival-ascended-beach-shelter` (**Wheeled Franka Emika Panda**).

## Empty-Scene Robot Measurements

| Measure | Measured value (Franka Emika Panda + beach rover) | Compared with level requirement |
|---|---|---|
| Grip force × friction × fingers | `±100 N` split tendon, `mu = 2.0`, 2 opposing pads -> `> 120 N` normal/tangential hold | Heaviest object (`door_panel_0`, `0.68 kg × 9.81 = 6.67 N`) -> `> 18×` safety factor |
| Non-prehensile push force | Base `act_base_x/y` `±600 N`, closed-hand arm stiffness -> `> 35 N` steady lateral push | `1.15 kg` `campfire_striker` (`frictionloss = 1.2 N`, `damping = 4.5 N·s/m`) slides smoothly `0.00 -> 0.260 m` |
| Reach (arm `r_max`) | `0.792 m` spherical from `link0` (`z = 0.255 m`); reaches `z = 0.10..0.95 m` | Rack handles `z = 0.44 m`, campfire striker `z = 0.37 m`, doorway latch `z = 0.46 m` all well inside workspace |
| Grip width | `0.00..0.080 m` parallel jaw opening | Handle thickness `0.040 m` (`2×` clearance margin for clean capture) |
| Width with load | Rover `0.50 m × 0.50 m`, carried door panel `0.40 m` wide -> `0.52 m` envelope | Minimum bypass width across 176 seeds is `2.661 m` (`> 5×` robot width) |
| Speed (free / loaded) | `2.14 m/s` free, `1.76 m/s` carrying (`4.6 m/s^2` accel) | `~84 m` safe route completes in `168.32–173.25 s` vs `210.0 s` dusk limit (`~37–42 s` headroom) |
| Model size & CPU wall time | `nq = 52, nv = 47, nu = 14`; `~5.9 s` per `win` trial on 1 CPU core | All 80 trials run cleanly on CPU (`on_github` enabled) |

## Design & Physics Architecture

- **Pure MuJoCo 4.2.0 contact physics**: Zero weld constraints, zero gluing, zero teleportation. All four driftwood timber/thatch wall beams (`beam_0..3`, `0.58 kg`) and the woven thatch door panel (`door_panel_0`, `0.68 kg`) are independent rigid `freejoint` bodies grasped strictly by bilateral Panda parallel-jaw finger-pad friction (`left_con >= 1` and `right_con >= 1`).
- **Three distinct non-grasp/place action kinds**: (1) **Driving** (`drive_to`) along the basalt-screened bypass trail; (2) **Pushing / sliding** (`ignite_campfire`) — non-prehensile closed-gripper push of the `1.15 kg` flint-striker carriage along the prismatic `campfire_striker_slide` rail (`0.00 -> 0.260 m`, threshold `0.20 m`) to spark and ignite the Beach Campfire (`+100 XP`); (3) **Swinging / latching** (`throw_shelter_latch`) — circular-arc actuation of the hinged wooden doorway security bar (`shelter_latch_hinge`) past `45 deg` (`+150 XP`, camp secured -> `800 XP`).
- **Single live renderer**: `MUJOCO_GL=egl` (`mujoco.Renderer`) renders both the external policy's `main_cam` / `wrist_cam` observations and every still/video asset.

## Calibration & Declared Results (`commit 0689b2d`, `code 697112ffe0`)

- `win` (seeds `100..115`): `16/16` completed, `168.32–173.25 s` (mean `170.91 s`), `800/800 XP`, `shelter_secured × 16`.
- `lose` (seeds `100..115`): `0/16` completed, `3.76–17.96 s` (mean `12.14 s`), `0/800 XP`, `dinosaur_attack × 16`.
- `lose_rule_off` (seeds `100..115`): `16/16` completed, `140.61–144.48 s` (mean `142.00 s`, `~29 s` faster than `win`), `800/800 XP`.
- `shortcut` (seeds `100..115`): `0/16` completed, `210.00 s`, `650/800 XP` (`81.25`), `shelter_left_unlatched × 16`.
- `win` unseen (seeds `200..215`): `16/16` completed, `168.77–173.27 s` (mean `170.66 s`), `800/800 XP`.

## Failed and why

1. **Initial 160-seed layout scan flagged `wall_slot_* / door_slot stand pose blocked`**
   - *Fix*: Matched the `shelter` AABB north edge to the actual timber post collision faces (`SHELTER_Y + 0.10`) and verified final straight-in stand poses against `ROBOT_CLEARANCE_FREE = 0.42 m` while keeping `pre_stand` at full `ROBOT_CLEARANCE_LOADED`. Re-scan passed `0/176` problems across seeds `0..159` and `200..215`.
2. **Initial review flagged only 2 non-grasp/place action kinds (driving + doorway latch)**
   - *Fix*: Added the physical **Beach Campfire** stone hearth with twin guide rods and a `1.15 kg` prismatic `campfire_striker_slide` carriage pushed non-prehensilely (`>= 0.20 m`) with a closed hand across all 3 robots, required by `check_success()` alongside the 5 shelter panels and doorway latch.
3. **Initial campfire flame capsule looked blobby and `[0.72, 0.34, 0.08]` point light overexposed the white Panda arm**
   - *Fix*: Replaced with 5 asymmetric tilted flame capsules + 8 varied organic volcanic cobbles + 5 leaning logs + subtle warm amber light `[0.22, 0.10, 0.03]` (`attenuation="0.02 0.28 0.42"`), visually confirmed crisp in `closeup.png` and `scene.png`.
4. **Original `180.0 s` dusk clock gave tight margin (`< 3 s`) once campfire ignition was added for the dexterous UR5e+Allegro robot**
   - *Fix*: Updated dusk window cleanly to the authentic 3.5-hour ARK 1× sunset-to-nightfall span `Day 1 17:30 -> 21:00` (`210.0 s`, $\lambda = 1.00$), yielding `30–40 s` headroom across all 3 robots while keeping `lose_rule_off` `~28–33 s` faster.
5. **Initial video HUD overlapped text and clipped the `wrist_cam` PiP header**
   - *Fix*: Rebuilt the self-drawn HUD as a sleek 2-row `58 px` bar with right-aligned metrics via `draw.textlength` and positioned `wrist_cam` PiP cleanly at `y = 88 px`.

## Self-Audit (The Ten Questions — `skills/game2sim/references/review.md`)

Level **4 of 5**. Pictures **4 of 5**. Close to the game: **63.9%** (`10` lines kept, `3` changed, `5` left out).
Robots: Franka Emika Panda (`wheeled`, `gripper`, 80/80 trials), UR5e + Wonik Allegro 16-DOF (`wheeled`, `dexterous`, 80/80 trials), Stanford TidyBot (`wheeled`, `gripper`, 80/80 trials).

| Question | Yes or no | What shows it |
|---|---|---|
| 1. Would a player recognize it? | Partial / Yes (coastal dinosaur survival) | `scene.png` and `closeup.png` show the coastal palm beach, ocean surf, sea stacks, roaming green Raptor, timber/thatch beach shelter, and stone campfire without relying on any in-scene text sign, though procedural MuJoCo primitives remain stylized compared to Unreal Engine 5 *ARK: Survival Ascended*. |
| 2. Is it complete? | Yes | `win_panda.mp4` (`0:00–0:58`) runs the complete dusk survival round from `Day 1 17:30` start (`0/800 XP`) through framing all 5 shelter panels, pushing the campfire flint-striker (`Fire: LIT`), and latching the door (`800/800 XP`, emerald camp lantern). |
| 3. Is everything there that matters? | Yes | `RULES.md` lists 18 elements (`10 kept, 3 changed, 5 left out` = `63.9% >= 50%`), retaining shelter construction, campfire ignition, doorway latching, patrolling Raptor aggro/attack, basalt ridge cover, and dusk deadline. |
| 4. Does the robot do the real work? | Yes | `robot1_work.png`, `robot2_work.png`, `robot3_work.png`, and all three `win_*.mp4` videos show physical bilateral grasps, mobile ridge-bypass driving, non-prehensile campfire striker pushing, and hinged doorway latching with zero welds/gluing. |
| 5. Does it count like the game? | Yes | `win_panda.mp4` and `lose_panda.mp4` both display live XP (`0..800`), Panels (`0..5`), Fire (`OUT`/`LIT`), Latch (`OPEN`/`LATCHED`), Raptor (`PATROL`/`AGGRO!`), and dusk time remaining in the self-drawn HUD. |
| 6. Are the materials real? | Yes | `scene.png` and `closeup.png` use procedurally textured wood grain, woven thatch, striated volcanic basalt, sand clearing markings, and ocean waves (no large flat single-color surfaces). |
| 7. Is the light real? | Yes | `scene.png` and `closeup.png` combine warm tropical sunlight, soft ground shadows, and subtle amber campfire glow without crushing blacks or blowing out white robot links. |
| 8. Are the shapes real? | No (stylized primitives) | `scene.png` and `closeup.png` use varied cobbles, leaning logs, arched multi-segment palms, and framed timber panels, but the Raptor and campfire flames are composed of geometric MuJoCo primitives rather than sculpted organic meshes. |
| 9. Is the place finished? | Yes | `scene.png` surrounds the beach clearing with coastal dunes, basalt berms, palm groves, ocean waves, and offshore sea stacks with no floating empty void. |
| 10. Does the model see the same? | Yes | `model_view.png` and `results/wrist.png` confirm the policy receives live MuJoCo 4.2.0 EGL RGB frames from `main_cam` and `wrist_cam`, with the grasped door handle centered clearly in `wrist_cam`. |

Faults checked: zero welds/gluing, zero Blender/secondary renderers, 3 distinct robot models across gripper + dexterous hands, 3 distinct non-grasp/place action kinds, meaningful per-seed layout variation across 160+ seeds, fresh `0689b2d` commit matching every row of `results/trials.csv`, and full 20 Hz trajectory recordings (not event-only logs).
Not checked: playing reference plans inside the commercial *ARK: Survival Ascended* game client.
