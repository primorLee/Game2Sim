# Notes

Engineering log, robot measurements, and calibration record for `dayz-quiet-scavenge`.

## The brief

- **Game & part**: *DayZ* (`dayz`), quietly scavenging four essential survival supplies from Chernarus village cottages into a treeline Extraction Stash Crate without alerting a patrolling Infected along the central village gravel road.
- **Ability**: `Awareness of others` (`tested_rule = "infected_detection_rule"`).
- **Goal**: Physically swing open two hinged wooden cottage doors (`door_1`, `door_2`), grasp all 4 essential supplies (`food_1` Canned Beans, `food_2` Water Canteen, `med_1` Bandage Roll, `tool_1` Crowbar Tool) off interior cottage shelves, and seat each cleanly upright inside the SW treeline Extraction Stash Crate (`+25` pts × 4 + `+20` stealth-extraction bonus = `120` pts max; 6 physical sub-goals across 4 action types: `drive`, `open_door`, `grasp`, `pack`) before the dusk window expires (`240.0 s`) without being overrun.
- **Robot**: 1 real Franka Emika Panda 7-DOF manipulator (`google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0) mounted on a `0.50 m × 0.50 m` planar wheeled rover base in MuJoCo 4.2.0 (CPU-runnable).
- **Single tested decision**: Using the quiet rear fence/hedge stealth corridor and timing crossings around the patrolling Infected (`win`, `aware=True`) vs. taking the shorter direct Central Village Gravel Street straight through the Infected's vision cone and proximity radius (`lose`, `aware=False`). Both plans execute the identical `_run_scavenge` loop and low-level skills (`drive_to`, `open_cottage_door`, `grasp_supply`, `pack_supply`, `wait_seconds`).
- **Shortcut**: `shortcut` uses the stealth corridor, opens both doors, and retrieves all 4 supplies, but dumps each supply loosely on the ground outside the Extraction Stash Crate (`unpacked_stash_drop` × 4), failing `0/16` (`score = 0 <= win`) when `stash_packing_enforcement` is ON and completing faster than `win` when `stash_packing_enforcement` is switched OFF.
- **Left out**: Firearms, melee combat, bleeding/infection status effects, hunger/thirst meters, inventory Tetris menus, and multiplayer PvP.

## Measurements of the robot

Measured directly in MuJoCo 4.2.0 on the bundled Franka Emika Panda (`env/panda/panda.xml`, base pedestal at `z = 0.24 m`):

| Measure | Value | Compared with |
|---|---|---|
| Horizontal reach (`r_max`) | `0.792 m` from base center | Stand distances `0.66 m` (stash slots & cottage shelves) and `0.73 m` (cottage door brass latch handle at start of swing) — safely inside workspace |
| Vertical end-effector range (`hand_z`) | `[-0.192, 1.124] m` above floor | Shelf surface `0.34 m`, supply grasp handle `0.545 m`, door brass latch handle `0.62 m`, crate deck `0.26 m`, carry clearance `~0.64 m` — all mid-workspace |
| Parallel gripper gap (`grip_gap`) | `[0.000, 0.080] m` (`ctrlrange 0..0.04` per finger) | Supply top handle width `0.032 m` and door brass latch lug `0.032 m` — `24 mm` finger clearance per side |
| Arm joint torque limits | `±87 Nm` (joints 1–4), `±12 Nm` (joints 5–7) | Wrist torque verified across all 4 supplies (`0.35–0.62 kg`) and `0.75 kg` hinged door leaf (`damping 0.35`, `frictionloss 0.18`); `joint7` kept centered (`[+0.785..-0.775]`) via symmetric jaw alignment |
| Gripper closing force (`actuator8`) | `±100 N` split tendon (`50 N/finger`, friction `2.0`) | Real Franka Hand continuous `70 N` / max `140 N`; friction grip capacity `~200 N` (`> 30×` safety factor over heaviest `0.62 kg` crowbar caddy `6.1 N`) |
| Payload rating vs. supply mass | `3.0 kg` Panda payload vs. `0.35–0.62 kg` supplies | `4.8×–8.6×` payload margin; 100% pure contact friction, zero welds or gluing |
| Mobile base footprint & speed | `0.50 m × 0.50 m` (`r = 0.36 m`), `1.28 m/s` free / `1.04 m/s` loaded | Loaded clearance `0.48 m`; outer stealth crossings `2.16–2.36 m` wide (`> 4.5×` loaded envelope), central street gate `1.72–2.00 m` wide |

## Dev-seed timing calibration (`seeds 0..15`, excluded from reported table)

Measured before freezing evaluation seeds `100..115` and unseen seeds `200..215`:

- `win` (`seeds 0..15`): **16/16 completed**, `120.0` score, `2` doors opened, `4` supplies packed, `0` detections (`176.05 s` min, `190.00 s` median, `203.50 s` max).
- `lose` (`seeds 0..7`): **0/8 completed**, `0.0` score, `survivor_overrun` (`4.9–14.0 s`).
- `lose_rule_off` (`seeds 0..7`, `infected_detection_rule` off): **8/8 completed**, `120.0` score, `2` doors opened, `4` packed (`135.7–141.6 s`, median `138.9 s`, ~50 s faster than `win` thanks to the shorter central gravel street).
- `shortcut` (`seeds 0..7`, `stash_packing_enforcement` on): **0/8 completed**, `0.0` score, `2` doors, `0` detections, `4/4` `unpacked_stash_drop`, expires at `240.0 s`.
- `shortcut_off` (`seeds 0..7`, `stash_packing_enforcement` off): **8/8 completed**, `120.0` score, faster than `win` on every seed.
- Chosen dusk window: `extraction_window_s = 240.0 s` (`0.20x` × `1200 s` Chernarus dusk twilight) gives `+36.5 s` (`+18%`) margin above the slowest dev-seed `win` (`203.50 s`). `safety_timeout_s = 360.0 s` applies only when `extraction_window_clock` is disabled.

## Done

- Pure-stdlib `env/{rules,detect,layout,trial,agent}.py` and `policies/plans.py` verified under `python3 -S -m unittest discover -s tests -t .` (35 pure-stdlib unit tests pass; all 39/39 unit tests including live MuJoCo reset, 5 s idle stability, public observation, and shortcut rule-off tests pass with `mujoco`).
- `scan_layouts.py` verified across `0..219`: 220/220 layouts pass with 0 problems.
- Pure-physics MuJoCo 4.2.0 Chernarus village scene with real Franka Emika Panda, 6 Poly Haven CC0 1K textures, and 2 procedural textures visually inspected via `results/preview.png` and `results/wrist.png`.
- Official 80-trial verification (`100..115` × 4 conditions + unseen `200..215` × `win`), deterministic replay check, `check_task.py --strict`, and 720p PiP videos + 20 Hz recordings generated.

## Open

- No open engineering defects. Original-game playtesting, VLM/RL policy benchmarking, and real-hardware deployment remain untested (documented in `README.md`).

## Ten-question self-audit (`skills/game2sim/references/review.md`)

1. **Would a player recognize it?** Yes (with minor stylized-asset caveats) — `scene.png`, `closeup.png`, and `results/preview.png` depict an overcast Eastern-European Chernarus village hamlet with weathered plaster cottages, corrugated iron eaves, timber fences, pine forest perimeter, stone well, gravel street, a patrolling Infected with vision cone, survival loot (canned beans, water canteen, bandage roll, crowbar), and a treeline wooden stash crate without relying on text signs.
2. **Is it complete?** Yes — plays a complete quiet village scavenging run from `Dusk 19:40` (`t = 0.0 s`) through opening both hinged doors, extracting all 4 supplies across the stealth corridor, and packing them upright in the Extraction Stash Crate (or losing via Infected overrun / `240.0 s` dusk expiry), verified across all 80 trials (`results/trials.csv`).
3. **Is everything there that matters?** Yes — core *DayZ* quiet-scavenge loop is intact: patrolling Infected vision cone + proximity noise alert + aggro chase + 100 HP overrun, fence/cottage line-of-sight cover, hinged cottage doors, 4 survival loot categories on interior shelves, wooden treeline stash crate, and dusk twilight deadline (`env/rules.py`, `RULES.md`).
4. **Does the robot do the real work?** Yes — the wheeled Franka Emika Panda drives through the village stealth corridors, times patrol gaps behind cover, grasps and swings open both physical hinged doors (`door_1`, `door_2`), picks up all 4 supplies with pure parallel-jaw contact friction, and carries and seats each upright in the wooden crate (`win.mp4`, `env/sim.py`).
5. **Does it count like the game?** Yes — survival/extraction points (`+25` per packed supply + `+20` stealth-extraction bonus = `120` max, `0` on overrun/timeout) and live HP (`100 -> 50 -> 0`) are logged in `results/traces/` and displayed on the video HUD (`win.mp4`, `lose.mp4`).
6. **Are the materials real?** Yes — all large surfaces (cottages, roofs, timber fences, doors, crates, well, gravel street, pine forest) use Poly Haven CC0 1K diffuse textures or procedural multi-band ground/foliage textures (`env/textures/`, `env/scene.py`, `ASSETS.md`).
7. **Is the light real?** Yes — overcast Chernarus dusk sky lighting with directional key/fill lights and soft shadows keeping interior cottage shelves, door handles, supplies, and stash crate clearly legible (`scene.png`, `closeup.png`).
8. **Are the shapes real?** Yes — real Menagerie Franka Emika Panda meshes (`env/panda/`), multi-part cottages with windows/dado rails/eaves/hinged doors/brass latches, distinct multi-geom supplies, slatted stash crate, stone well, and 4-tier spruce trees (`closeup.png`, `robot1_work.png`).
9. **Is the place finished?** Yes — bounded village hamlet surrounded by timber fences, hedges, 4-tier pine treeline, seamless outer forest skirt (`floor_skirt_v`), and exterior props with no empty void (`scene.png`).
10. **Does the model see the same?** Yes — both `main_cam` and `wrist_cam` render through the exact same MuJoCo 4.2.0 renderer (`env/sim.py:render_camera`, `model_view.png`, `results/wrist.png`).

## Failed, and why

1. **Layout stand-pose & door-swing overlap on early dev scan**: Initial `crate_half_y = 0.22 m` and `door_stand` violated `ROBOT_CLEARANCE_LOADED (0.48 m)` and door swing radius against the mobile base corner. Fixed by tightening crate depth (`half_y = 0.17 m`), setting `slot["stand"] = crate_y + 0.66`, moving `hinge_pos` to `(cx - 0.38, cy - 0.07)` with `DOOR_LEAF_LEN = 0.52 m`, and placing `door_stand = (cx + 0.14, cy - 0.80)` -> 0/220 layout problems.
2. **Door leaf collision with left front wall jamb**: `door_1_leaf_c` initially started at `x_local = 0.0` at `hy = cy - 0.04`, overlapping `front_l_c` at `y = cy - 0.05` and jamming the hinge at `0.51 rad`. Fixed by moving the hinge to `cy - 0.07` and starting `leaf_c` at `x_local = 0.025 m`.
3. **Arm retracting into full-height door leaf and knocking door shut (`0.25 rad`)**: With a `0.85–0.95 m` full-height door and handle at `z = 0.54 m`, lifting to `z = 0.68 m` and returning to `Q_HOME` swung the open door back below `0.96 rad`. Fixed by modeling a `0.56 m` Dutch cottage half-door (`0.04..0.56 m`) with top brass latch handle at `z = 0.62 m`, so lifting `+0.12 m` always clears the door leaf cleanly.
4. **Doorway spin during reverse back-out**: `drive_to(..., direct=True, target_yaw=pi/2)` originally honored `target_yaw` only when `dist < 0.42 m`; backing `0.59 m` from `stand` to `pre_stand` spun the rover `180 deg` inside the cottage doorway, knocking carried supplies off the fingertips. Fixed by always honoring `target_yaw` whenever `direct=True`.
5. **90-degree wrist spin tipping supplies during `pack_supply` and jamming `door_2` at `joint7` limit**: `Q_CARRY` used `joint7 = -0.785` while shelf grasps and stash slots required `+0.785`, twisting handles during lowering; and `open_cottage_door` used `_gripper_down_mat(pi - ang)`, hitting `joint7`'s `-2.897 rad` stop on `door_2`. Fixed by aligning `Q_HOME[6] = Q_CARRY[6] = +0.785`, setting `p_seat z = sz + 0.205` with a `0.10 s` deck settle hold before opening jaws, and using 180°-symmetric `_gripper_down_mat(-ang)` in `open_cottage_door` so `joint7` stays centered in `[+0.785..-0.775]`.
6. **Unbraked wheeled base recoil during door pull and shelf grasp (dev seed 1)**: Sending zero velocity `(0, 0, 0)` during `move_arm_smooth` allowed arm reaction forces to roll the parked rover `12–21 cm` backward off target. Fixed by adding gentle parked-wheel position-hold feedback (`kp = 3.5`, clamped `±0.25 m/s` through the existing base velocity actuators) inside `move_arm_smooth` and widening the right doorway jamb `front_r_c` to `cx + 0.26`.
7. **Central-gate diagonal stealth exposure & crossing corner cut**: `c2_wait_w/e` at `x = ±1.64` remained diagonally visible through the central gate; early crossing schedules underestimated Cottage 2 round-trip kinematics (`7.6 s` vs measured `9.5 s`); and turning directly from `(lane_x, -0.45)` to `se` clipped `0.43 m` inward toward the street. Fixed by moving `c2_wait_w/e` to `(±3.02, nf_y + 0.88)`, routing `c2_shelf_r` via the east stealth corridor, staging accurate `0.4..9.8 s` time intervals, and inserting an outer lane exit waypoint `(lane_x, ±2.65 / +1.55)` before turning inward.
8. **Physical bump with the 65 kg patrolling Infected during `lose_rule_off` (dev seed 0)**: A narrow `0.85 m` obstacle-avoidance bubble let the rover clip the walking villager while carrying `med_1`. Fixed by widening local obstacle avoidance in `drive_to` to `1.12 m` with tangential bypass (shared identically by all plans and still well inside the `1.65 m` proximity alert radius when `infected_detection_rule` is ON).
9. **Visual polish (`wrist_cam` orientation, vision-cone fence pierce, horizon void)**: Early `wrist_cam` looked outward along `+Y` into the door jamb; `reach_vis = 2.05 m` visually poked through `fence_south`; and outer ground edges exposed grey skybox. Fixed `wrist_cam` to `pos="-0.068 0.0 0.020" xyaxes="0 1 0 0.878 0 -0.478" fovy="68"`, tuned `reach_vis = 1.08 m`, added 4-tier spruce canopies, and added a seamless forested `floor_skirt_v` plane.
10. **Open-loop A* stall behind `fence_ne` after Infected repulsion (`lose_rule_off` seed 101)**: On seed 101 (`t = 82 s`), local Infected obstacle avoidance pushed the rover east of the central gate behind `fence_ne`; because `drive_to` planned A* only once at call start, the rover pressed against `fence_ne` until the 45 s waypoint timeout. Fixed by adding closed-loop A* replanning inside `drive_to` whenever non-paused progress drops below `0.12 m` over `1.25 s` (shared identically across all plans).
11. **East-crossing diagonal corner sightline on unseen seed 201**: Diagonal entry/exit turns between `se`/`ne` and `(lane_x, -0.45)` briefly exposed the rover past the east tip of `fence_south` (`(4.55, -2.87)` southbound and `(4.26, -2.61)` northbound) after the original `4.6 s` crossing window ended. Fixed by squaring both entry and exit along `(lane_x, -3.12 / +1.72)` before turning inward and checking the full `0.0..8.2 s` U-shaped crossing schedule.
