# Notes — party-animals-lollipop-factory-tidybot

Engineering log of the **Stanford TidyBot** (holonomic mobile base + **Kinova Gen3 7-DOF arm** + **Robotiq 2F-85 2-finger parallel gripper**) port of `party-animals-lollipop-factory` (Robot 3), measured empty-scene robot specifications, failures encountered and fixed, and an honest 10-question self-audit across all three robots per `skills/game2sim/references/review.md`.

## Empty-Scene Robot Measurements (Stanford TidyBot — Kinova Gen3 + Robotiq 2F-85)

Measured directly in MuJoCo `4.2.0` (`env/sim.py`) on `tidybot.xml` (`stanford_tidybot`, MIT License, `google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`):

- **Base footprint**: `0.568 m × 0.568 m` native Stanford TidyBot holonomic chassis (`tb_base_link`, bumper bottom at `z ~ 0.01 m`, top deck at `z = 0.335 m`) driven by the scene's force-limited `base_x`, `base_y`, `base_yaw` actuators (`forcerange ±320 N / ±110 Nm`).
- **Kinematic reach (`Kinova Gen3 7-DOF arm`)**: `0.90 m` reach (`floor z = 0.045 m` IK error `0.28 mm` to high shelf `z = 1.25 m` IK error `0.48 mm`), with 4 continuous unlimited revolute joints (`tb_joint_{1,3,5,7}`) unwrapped onto the shortest arc in `solve_ik()` and `_unwrap_to_current()`.
- **Robotiq 2F-85 parallel gripper aperture**: Measured directly in scene via `gripper_gap_m()` (`tb_left_pad1` to `tb_right_pad1` inner gap): **`84.1 mm`** open (`ctrl = 0.0`), **`17.8 mm`** unloaded at candy grasp command (`GRIP_CLOSE = 185.0`, opening cleanly to `29.9 mm` around the `34 mm` handle bar at symmetric `~70–80 N` grip force), **`6.1 mm`** fully closed (`ctrl = 255.0`).
- **Actuator & contact limits**: Kinova Gen3 arm actuators per Menagerie spec; Robotiq 2F-85 4-bar linkage tendon actuator `tb_fingers_actuator` (`ctrlrange = [0, 255]`, `forcerange = [-20, 20]`, ~80–110 N grip force within the official 20–235 N Robotiq 2F-85 datasheet); authentic Menagerie silicone pad defaults (`condim = 3`, `friction = "1.2 0.02 0.005"`).
- **Payload & carry verification**: Grasps, lifts, carries upright (`Q_CARRY` `z = 0.781 m`, `7.4 cm` clearance above the `0.335 m` top deck), and drops both wrapped candies (`0.38 kg`) and the Giant Swirled Lollipop (`0.72 kg`) strictly through real bilateral pad contact (`name in left_touch and name in right_touch`, zero welds, zero gluing, zero teleportation).
- **Simulation speed**: `~9.3 ms / 1,000 steps` empty-scene on 1 CPU core (`~5.3 s` wall time per full `147 s` winning trial in the populated factory scene).
- **Shared wheeled base speed limits**: `1.88 m/s` unloaded (`2.15 rad/s` yaw), `1.32 m/s` loaded (`1.10 rad/s` yaw) — identical across `win`, `lose`, `lose_rule_off`, `shortcut`, and `nothing`.

## Failed and why

1. **Base drift during `throw_chute_lever` dropped A* start clearance below `0.34 m`, routing `win` straight through Rival turf (`t = 11.07 s` knockout)**
   - *Cause*: Pulling the hinged trapdoor lever pushed the TidyBot base `12.7 cm` south toward the lever pedestal, leaving `start_xy` at `0.333 m` from the pedestal (`< 0.34 m` grid clearance), causing `shortest_path_2d()` to return `None` and fall back to a straight line across the central corridor.
   - *Fix*: Added an explicit `+0.16 m` straight-up lift before retracting to elevated `Q_HOME`, a clean `+0.14 m` north step-back after `throw_chute_lever`, and safe descending clearance fallbacks `(clr, 0.38, 0.32, 0.26)` in `drive_to()`.
2. **Overriding `tb_pad_box` to `condim="4"` jammed the hinged lever at `29 deg`, and low initial `Q_HOME` (`z = 0.66 m < 0.74 m` lever tip) snagged the lever on backup (`40 s` timeout)**
   - *Cause*: Adding torsional friction (`condim="4"`) locked the flat silicone pad against the rotating cylindrical lever shaft, stalling the sweep at `29 deg` (below the `45 deg` latch), while retracting straight to a `0.66 m` arm pose hooked behind the `0.74 m` lever handle.
   - *Fix*: Kept authentic Menagerie `condim="3"` defaults on `tb_pad_box1/2`, raised planar downward poses to `Q_HOME = [0, 0.05, pi, -1.25, 0, -1.8416, 0]` (`z = 0.813 m`) and `Q_CARRY = [0, 0.10, pi, -1.30, 0, -1.7416, 0]` (`z = 0.781 m`), and lifted `+0.16 m` straight up before retracting. Lever now latches cleanly past `59 deg` (`1.038 rad`) every trial.
3. **Full `GRIP_CLOSE = 255.0` over-compressed `34 mm` candy handles at `~260 N`, causing `1.93 m/s` chatter and false `candy_thrown`**
   - *Cause*: Commanding `ctrl = 255.0` on the Robotiq 2F-85 4-bar linkage tried to close the pads to `6.1 mm` around a rigid `34 mm` handle, applying `260.8 N` / `253.7 N` normal force (`10.7 mm` over-compression) and inducing high-frequency solver chatter on the lightweight `0.38 kg` wrapped candies.
   - *Fix*: Swept grip commands `145..255` empirically and split `GRIP_CLOSE = 185.0` (`77.6 N / 63.8 N` symmetric pinch, `29.9 mm` loaded gap, `100/100` hold, zero chatter) for candy handles from `GRIP_CLOSE_LEVER = 245.0` for the high-friction hinged lever.
4. **Fast `0.32 s` lift-to-carry swing (`1.35 m/s`, `~1.4 G` stop) and `0.16 s` deposit swing momentarily unloaded one pad or exceeded `1.20 m/s` `ThrowMonitor` threshold**
   - *Cause*: Traversing the `0.49 m` jump from `q_lift` to `Q_CARRY` in `0.32 s` peaked at `1.35 m/s` (`> 1.20 m/s` throw threshold) and decelerated at `~1.4 G`, momentarily rocking the `0.38 kg` wrapped candy off one silicone pad on seed `214` (and `0.16 s` deposit swings tripped `candy_thrown`).
   - *Fix*: Preserved steady wrist roll (`q_carry[6] = q_lift[6]` and steady `R_drop` yaw), smoothed lift/carry interpolation (`0.38 s` / `0.54 s` + `0.08 s` settle) and deposit interpolation (`0.34 s` / `0.34 s`) with a `< 0.08 m/s` pre-release settle. Result: `32/32` winning seeds (`100..115` and `200..215`) complete cleanly (`146.4–152.8 s`, `0` transit drops, `0` `candy_thrown`).
5. **Initial `wrist_cam` mount (`pos="0 -0.110 -0.020"`) clipped the bottom 20% of the Kinova bracelet housing**
   - *Cause*: Mounting `wrist_cam` only `20 mm` below the bracelet origin intersected the lower rim of `tb_bracelet_link`.
   - *Fix*: Repositioned `wrist_cam` to `pos="0 -0.105 -0.068" xyaxes="-1 0 0 0 -0.7940 -0.6080" fovy="68"` with `znear="0.005"` (`3.75 cm`), giving a completely unobstructed eye-in-hand view of both black Robotiq 2F-85 pads gripping the Giant Swirled Lollipop handle (`results/wrist.png`).

## Self-audit (the ten questions from `references/review.md`)

Level **4 of 5**. Pictures **3 of 5**. Close to the game: **63%** (3 lines kept, 3 changed, 2 missing on an 8-line Lollipop Factory breakdown).

Robots (all three distinct robot models & manufacturers complete on the identical scene, rules, layout, seeds, and scoring):
1. `tasks/party-animals-lollipop-factory`: **Franka Emika Panda** (7-DOF arm + 2-finger parallel gripper, `wheeled` + `gripper`) — all 80 trials pass (`check_task.py --strict`: 3/3 PASS, 0 problems).
2. `tasks/party-animals-lollipop-factory-ur5e-allegro`: **Universal Robots UR5e** (6-DOF arm) + **Wonik Allegro** (16-DOF 4-finger dexterous right hand, `wheeled` + `dexterous`) — all 80 trials pass (`check_task.py --strict`: 3/3 PASS, 0 problems).
3. `tasks/party-animals-lollipop-factory-tidybot`: **Stanford TidyBot** (native holonomic mobile base + **Kinova Gen3** 7-DOF arm + **Robotiq 2F-85** 2-finger parallel gripper, `wheeled` + `gripper`) — all 80 trials pass (`check_task.py --strict`: 3/3 PASS, 0 problems).

What is good: All three completely distinct robots (including both 2-finger parallel grippers and a 16-DOF 4-finger dexterous hand) execute the exact same pure-physics candy-factory round (lever pull, 5 bilateral contact grasps with zero welds, bypass routing past a patrolling rival, gravity drop into recessed steel hatch) across 32 diverse seeds, with crisp live MuJoCo `wrist_cam` views (`results/wrist.png`) showing real bilateral contact on the lollipop handle.

What to change first:
1. Upgrade surface materials & geometry richness (`scene.png`, `closeup.png`): replace flat-colored conveyor yellow trim, uniform matte walls, and primitive red mascot capsules with textured PBR materials and richer mechanical factory props so Questions 6 & 8 reach a clear yes.
2. Add a moving candy-spawning conveyor belt and richer environmental lighting/soft shadows (`scene.png`) to reduce the toy-block feel and further close the visual gap to *Party Animals: Lollipop Factory*.
3. Expand the grouped left-out row in `RULES.md` into separate per-mechanic rows and evaluate an external VLM policy on the public `env/agent.py` camera interface.

| Question | Yes or no | What shows it |
|---|---|---|
| 1. Would a player recognize it? | no | `scene.png` and `closeup.png` show the Giant Swirled Lollipop, recessed dual-leaf trapdoor with lever, wrapped candies, and red corridor guard, which match Lollipop Factory mechanics, but without *Party Animals*' plush animal characters or moving dual-lane factory machinery a player seeing only stills could not reliably name the commercial game without context. |
| 2. Is it complete? | yes | `win.mp4`, `win_ur5e_allegro.mp4`, and `win_tidybot.mp4` play one complete round from the `2:40` start through pulling the trapdoor lever, hauling all 5 candies (`7/7 pts`), to `target_score_reached` (or immediate `rival_knockout` in `lose.mp4`). |
| 3. Is everything there that matters? | yes | `RULES.md` and `env/rules.py` include the high-value Giant Lollipop (`+3`) vs small candies (`+1`), hinged trapdoor lever opening the recessed chute, patrolling rival knockout threat, prohibited shortcuts, and round timer; leaving out 4v4 ragdoll brawling and stamina bars preserves the single-robot core loop (`> 50%` of essential mechanics). |
| 4. Does the robot do the real work? | yes | `robot1_work.png`, `robot2_work.png`, `robot3_work.png`, `win.mp4`, `win_ur5e_allegro.mp4`, and `win_tidybot.mp4` show all three wheeled manipulators driving across the full factory arena, physically pulling the hinged trapdoor lever past `45 deg`, grasping and hauling 5 candies around the divider vat, and dropping them into the open pit via real contact friction. |
| 5. Does it count like the game? | yes | All three winning videos show `+3` for the Giant Lollipop and `+1` per wrapped candy up to `7/7` on the HUD; `lose.mp4` shows `0/7` knockout in the central lane; `shortcut` logs `closed_trapdoor_dump` (`0/7`). |
| 6. Are the materials real? | no | `scene.png` and `closeup.png` have procedural textures on the floor tiles, swirl lollipop, candy wrappers, divider vat, and steel hatch leaves, but large areas (conveyor top bar, yellow rim trim, wooden crate lids, blue team apron border, and rival mascot body) still use flat single colors. |
| 7. Is the light real? | yes | `scene.png`, `robot2_work.png`, and `robot3_work.png` show directional skylight + north/south fill lighting with grounded shadows under every candy, crate, divider, rival, and robot; nothing that matters is too dark or clipped, though shadow edges on the floor tiles are slightly crisp. |
| 8. Are the shapes real? | no | `robot1_work.png`, `robot2_work.png`, and `robot3_work.png` use authentic CAD meshes for Panda, UR5e + Allegro, and Stanford TidyBot (Kinova Gen3 + Robotiq 2F-85), and the hinged hatch leaves and swirl lollipop read clearly, but the Rival Brawler mascot (`scene.png`) and wrapped candies (`closeup.png`) are built from simple primitive boxes/cylinders/spheres. |
| 9. Is the place finished? | yes | `scene.png` shows a fully enclosed candy-factory arena with checkered tiled floor, recessed glowing pit, painted factory walls, corner candy-cane columns, divider vat with hoppers, north conveyor tubes, and storage crates — nothing floats in an empty void. |
| 10. Does the model see the same? | yes | `model_view.png` and `results/wrist.png` across all three robot folders come from the exact same live MuJoCo 4.2.0 renderer (`env/sim.py:render_camera`) used for the videos, and `results/wrist.png` shows both Robotiq 2F-85 silicone pads gripping the Giant Lollipop handle unmistakably. |

Faults found:
- Some flat-colored architectural trim and primitive-shape props (`Questions 6 and 8`).
- Visual recognizability from stills alone is limited without character assets (`Question 1`).
- No welds, gluing, teleportation, Blender post-rendering, hidden state leaks to `env/agent.py`, missing 3rd robot model, or stale code hashes were found.

Missing in the table of `RULES.md`:
- `RULES.md` lists 3 kept rows and 1 grouped left-out row (combining moving conveyor belt, dual team scoreboards, 4v4 ragdoll brawling, stamina bar, and throwable weapons); expanding these into separate rows in a future pass will make the line-by-line accounting even clearer.

Not shown, or not checked:
- Playing the plans inside the commercial *Party Animals* client (not available headlessly) and evaluating an external VLM policy.
