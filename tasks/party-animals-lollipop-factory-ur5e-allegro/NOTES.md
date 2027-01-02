# Notes — party-animals-lollipop-factory-ur5e-allegro

Engineering log of the Universal Robots UR5e + Wonik Allegro 16-DOF dexterous hand port of `party-animals-lollipop-factory`, measured empty-scene robot specifications, failures encountered and fixed, and an honest 10-question self-audit per `skills/game2sim/references/review.md`.

## Empty-Scene Robot Measurements (UR5e + Wonik Allegro Right Hand)

Measured directly in MuJoCo `4.2.0` (`env/sim.py`) on `ur5e_allegro.xml` mounted on the same `0.50 m × 0.50 m` wheeled rover as Robot 1:

- **Kinematic reach (`shoulder_link` to `grip_site`)**: `0.947 m` horizontal reach (`UR5e` 6-DOF arm + Allegro palm extension).
- **4-finger dexterous aperture (`th_tip` to `mf_tip`)**: `0.2044 m` open (`Q_AL_OPEN`) down to `0.0238 m` closed wrap (`Q_AL_CLOSE`).
- **Actuator limits**: UR5e shoulder/upperarm/elbow `±150 Nm`, wrists `±28 Nm`; Allegro 16 finger joints `kp = 6.0`, `±1.1 Nm` per joint (`4` fingers × `4` joints, fingertip friction `2.0`).
- **Payload & carry verification**: Grasps, lifts, carries upright around 90° bypass corners, and deposits both wrapped candies (`0.38 kg`) and the Giant Swirled Lollipop (`0.72 kg`) strictly through real bilateral multi-finger contact (`thumb_con >= 1` and `finger_con >= 1`, zero welds, zero gluing, zero teleportation).
- **Shared wheeled base speed limits**: `1.80 m/s` unloaded (`2.15 rad/s` yaw), `1.28 m/s` loaded (`1.10 rad/s` yaw) — identical across `win`, `lose`, `lose_rule_off`, `shortcut`, and `nothing`.

## Failed and why

1. **Reflection bug (`det = -1`) in initial top-down hand frame matrix**
   - *Cause*: Initial `_hand_down_mat` matrix had determinant `-1` (a reflection rather than a proper `SO(3)` rotation), causing 6-DOF damped least-squares IK to stall at orientation error `rerr = 2.449`.
   - *Fix*: Replaced with the proper right-handed `SO(3)` rotation `[[0, 0, 1], [0, 1, 0], [-1, 0, 0]]` (`det = +1`), aligning `palm +X` straight down (`-Z`), the 3 fingers (`+Z`) along `+yaw`, and the thumb (`-Z`) along `-yaw`. IK converged immediately (`rerr < 0.002`, `perr <= 3 mm`).
2. **Initial extended `Q_HOME` collided with the `0.44 m` lever pedestal during `drive_to`**
   - *Cause*: A forward-reaching default UR5e home pose placed `grip_site` at `x = +0.64 m, z = 0.41 m`, snagging `lever_pedestal_c` on tight turns and timing out `drive_to` at `40 s`.
   - *Fix*: Solved single-branch elbow-up tucked configurations `Q_HOME = [2.310, -2.180, 2.050, 3.260, -0.740, 1.571]` (`z = 0.86 m`) and `Q_CARRY = [2.310, -2.174, 2.303, 3.012, -0.739, 1.571]` (`z = 0.78 m`) with `0` self-collisions and full clearance above all factory pedestals.
3. **High grasp offset (`zoff = +0.025 m`) and fast loaded yaw (`1.35 rad/s`) lifted the handle off the thumb during turns**
   - *Cause*: Positioning `grip_site` `25 mm` above the handle left the handle bar at the bottom tips of the fingers; during `1.23 rad/s` turns, centrifugal load pushed the `0.72 kg` lollipop handle `2 mm` into the 3 fingers + palm, momentarily dropping `thumb_con` to `0` while the lollipop stayed cradled in the palm, causing false `candy_dropped` aborts.
   - *Fix*: Lowered grasp target to `zoff = +0.005 m`, increased finger + thumb wrap torque (`Q_AL_CLOSE`), and smoothed `BASE_MAX_YAW_LOADED` to `1.10 rad/s`. Result: `0` mid-transit drops across `160/160` candy carries (`32` win seeds × `5` candies).
4. **Fast finger opening (`0.22 s`) and thumb-first release flicked wrapped candies sideways (`1.53–1.85 m/s` -> `candy_thrown`)**
   - *Cause*: Opening the curled Allegro fingers in `0.22 s` (`~7 rad/s`) or releasing the thumb while the 3 opposing fingers remained flexed at `1.1 Nm` launched the `0.38 kg` wrapped candies sideways across the `1.20 m/s` `ThrowMonitor` threshold, and the extra `~9.5 cm` handle height inside the wrapped palm cavity caused occasional chute-rim bounces.
   - *Fix*: Lowered `z_release` by `8 cm` (`0.345 m` lollipop, `0.315 m` wrapped) to match the actual palm-cavity handle height, added a pre-release candy velocity settle (`< 0.06 m/s`), and switched to a two-stage symmetric zero-flick uncurl (`Q_AL_RELEASE_1` `0.26 s` -> `Q_AL_RELEASE_2` `0.26 s` -> `Q_AL_OPEN`). Result: `16/16` declared `win`, `16/16` unseen `win`, `16/16` `lose_rule_off`, `0/16` `lose`, `0/16` `shortcut`, `4/4` `shortcut_rule_off`, `0` spurious `candy_thrown` events.
5. **Near-plane mesh clipping (`znear = 0.03 * 7.5 = 22.5 cm`) clipped Allegro fingers in early `wrist_cam` renders**
   - *Cause*: MuJoCo interprets `<map znear="0.03"/>` as a fraction of `<statistic extent="7.5"/>` (`22.5 cm`), clipping finger links close to the eye-in-hand camera.
   - *Fix*: Reduced `znear` to `0.005` (`3.75 cm`) and positioned `wrist_cam` at `pos="-0.04 -0.20 -0.10"` outside the wrist flange looking cleanly across all 4 Allegro fingertips onto the Giant Lollipop handle (`results/wrist.png`).

## Self-audit (the ten questions from `references/review.md`)

Level **4 of 5**. Pictures **3 of 5**. Close to the game: **63%** (3 lines kept, 3 changed, 2 missing on an 8-line Lollipop Factory breakdown).

Robots:
1. `tasks/party-animals-lollipop-factory`: Franka Emika Panda (7-DOF arm + 2-finger parallel gripper) on a wheeled base — all 80 trials pass (`check_task.py --strict`: 3/3 PASS, 0 problems).
2. `tasks/party-animals-lollipop-factory-ur5e-allegro`: Universal Robots UR5e (6-DOF arm) + Wonik Allegro (16-DOF 4-finger dexterous right hand) on a wheeled base — all 80 trials pass (`check_task.py --strict`: 3/3 PASS, 0 problems).
3. Third distinct robot model is queued as the next commit to this PR (flagged honestly below under Faults found).

What is good: Both robots execute the exact same pure-physics candy-factory round (lever pull, 5 bilateral contact grasps with zero welds, bypass routing past a patrolling rival, gravity drop into recessed steel hatch) across 32 diverse seeds, with crisp eye-in-hand views (`results/wrist.png`) showing real multi-finger contact on the lollipop handle.

What to change first:
1. Add a 3rd distinct robot model (different arm/base model beyond Panda and UR5e+Allegro) to meet the three-robot standard in `references/robot.md`.
2. Upgrade surface materials & geometry richness (`scene.png`, `closeup.png`): replace flat-colored conveyor yellow trim, uniform matte walls, and primitive red mascot capsules with textured PBR materials and richer mechanical factory props so Questions 6 & 8 reach a clear yes.
3. Add a moving candy-spawning conveyor belt and richer environmental lighting/soft shadows (`scene.png`) to reduce the toy-block feel and further close the visual gap to *Party Animals: Lollipop Factory*.

| Question | Yes or no | What shows it |
|---|---|---|
| 1. Would a player recognize it? | no | `scene.png` and `closeup.png` show the Giant Swirled Lollipop, recessed dual-leaf trapdoor with lever, wrapped candies, and red corridor guard, which match Lollipop Factory mechanics, but without *Party Animals*' plush animal characters or moving dual-lane factory machinery a player seeing only stills could not reliably name the commercial game without context. |
| 2. Is it complete? | yes | `win_ur5e_allegro.mp4` (`0:00`–`2:27`) and `win.mp4` play one complete round from the `2:40` start through pulling the trapdoor lever, hauling all 5 candies (`7/7 pts`), to `target_score_reached` (or immediate `rival_knockout` in `lose.mp4`). |
| 3. Is everything there that matters? | yes | `RULES.md` and `env/rules.py` include the high-value Giant Lollipop (`+3`) vs small candies (`+1`), hinged trapdoor lever opening the recessed chute, patrolling rival knockout threat, prohibited shortcuts, and round timer; leaving out 4v4 ragdoll brawling and stamina bars preserves the single-robot core loop (`> 50%` of essential mechanics). |
| 4. Does the robot do the real work? | yes | `robot1_work.png`, `robot2_work.png`, `win.mp4`, and `win_ur5e_allegro.mp4` show both wheeled manipulators driving across the full factory arena, physically pulling the hinged trapdoor lever past `45 deg`, grasping and hauling 5 candies around the divider vat, and dropping them into the open pit via real contact friction. |
| 5. Does it count like the game? | yes | `win.mp4` / `win_ur5e_allegro.mp4` show `+3` for the Giant Lollipop and `+1` per wrapped candy up to `7/7` on the HUD; `lose.mp4` shows `0/7` knockout in the central lane; `shortcut` logs `closed_trapdoor_dump` (`0/7`). |
| 6. Are the materials real? | no | `scene.png` and `closeup.png` have procedural textures on the floor tiles, swirl lollipop, candy wrappers, divider vat, and steel hatch leaves, but large areas (conveyor top bar, yellow rim trim, wooden crate lids, blue team apron border, and rival mascot body) still use flat single colors. |
| 7. Is the light real? | yes | `scene.png` and `robot2_work.png` show directional skylight + north/south fill lighting with grounded shadows under every candy, crate, divider, rival, and robot; nothing that matters is too dark or clipped, though shadow edges on the floor tiles are slightly crisp. |
| 8. Are the shapes real? | no | `robot1_work.png` and `robot2_work.png` use authentic CAD meshes for Panda, UR5e, and Allegro, and the hinged hatch leaves and swirl lollipop read clearly, but the Rival Brawler mascot (`scene.png`) and wrapped candies (`closeup.png`) are built from simple primitive boxes/cylinders/spheres. |
| 9. Is the place finished? | yes | `scene.png` shows a fully enclosed candy-factory arena with checkered tiled floor, recessed glowing pit, painted factory walls, corner candy-cane columns, divider vat with hoppers, north conveyor tubes, and storage crates — nothing floats in an empty void. |
| 10. Does the model see the same? | yes | `model_view.png` and `results/wrist.png` come from the exact same live MuJoCo 4.2.0 renderer (`env/sim.py:render_camera`) used for `win_ur5e_allegro.mp4`, and `results/wrist.png` shows all 4 Allegro fingertips gripping the Giant Lollipop handle unmistakably. |

Faults found:
- Fewer than three distinct robot models so far (2 complete robots in this revision: Wheeled Franka Panda and Wheeled UR5e + Wonik Allegro; a 3rd robot model is queued as a follow-up commit).
- Some flat-colored architectural trim and primitive-shape props (`Questions 6 and 8`).
- Visual recognizability from stills alone is limited without character assets (`Question 1`).
- No welds, gluing, teleportation, Blender post-rendering, hidden state leaks to `env/agent.py`, or stale code hashes were found.

Missing in the table of `RULES.md`:
- `RULES.md` lists 3 kept rows and 1 grouped left-out row (combining moving conveyor belt, dual team scoreboards, 4v4 ragdoll brawling, stamina bar, and throwable weapons); expanding these into separate rows in a future pass will make the line-by-line accounting even clearer.

Not shown, or not checked:
- Playing the plans inside the commercial *Party Animals* client (not available headlessly) and evaluating an external VLM policy.
