# Notes

Engineering log, robot measurements, self-audit, and calibration record for `dayz-quiet-scavenge-ur5e-allegro`.

## The brief

- **Game & part**: *DayZ* (`dayz`), quietly scavenging four essential survival supplies from Chernarus village cottages into a treeline Extraction Stash Crate without alerting a patrolling Infected along the central village gravel road.
- **Identical level across three robots**: Shares the exact same procedural village layout, cottage geometry, hinged doors, supply specs/masses, Infected patrol/detection rules, scoring (`+25` × 4 + `+20` = `120` max), dusk clock (`240.0 s`, `0.20x`), seeds (`100..115` declared, `200..215` unseen), and strategic decisions as [`dayz-quiet-scavenge`](../dayz-quiet-scavenge/) (Franka Emika Panda) and [`dayz-quiet-scavenge-tidybot`](../dayz-quiet-scavenge-tidybot/) (Stanford TidyBot).
- **Ability**: `Awareness of others` (`tested_rule = "infected_detection_rule"`).
- **Robot**: 1 wheeled **Universal Robots UR5e** 6-DOF arm (`universal_robots_ur5e`, BSD-3-Clause) + **Wonik Allegro Right Hand** 16-DOF 4-finger dexterous hand (`wonik_allegro`, BSD-3-Clause), pinned to `google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, mounted on a `0.50 m × 0.50 m` planar wheeled rover base in MuJoCo 4.2.0 (`{"base": "wheeled", "hand": "dexterous", "robots": 1}`, CPU-runnable).
- **Pure bilateral 4-finger contact grasp**: Every supply grasp requires simultaneous physical contact on BOTH the opposing thumb (`th_*`) AND at least one opposing finger (`ff_*`, `mf_*`, or `rf_*`) with zero welds, zero gluing, and zero teleportation.

## Measurements of the robot

Measured directly in MuJoCo 4.2.0 in an empty test scene and inside the village arena on `env/ur5e_allegro/ur5e_allegro.xml` (`arm_mount` pedestal at `z = 0.28 m`, `<option cone="elliptic" impratio="10"/>`):

| Measure | Value | Compared with |
|---|---|---|
| Arm horizontal reach (`r_max`) | `0.85 m` from shoulder (`z = 0.08 m` floor to `z = 1.22 m` shelf on `0.28 m` pedestal) | Stand distances `0.66 m` (stash slots & cottage shelves) and `0.64–0.73 m` (cottage door brass latch swing arc) — comfortably inside workspace with `0.3–0.9 mm` IK error |
| Allegro 16-DOF hand aperture | `204 mm` open (`Q_AL_OPEN`), `8.6 mm` closed pinch (`Q_AL_CLOSE`) | Supply top handle width `32 mm` and door brass latch lug `32 mm` — ample clearance on approach and firm multi-finger wrap on closure |
| Hand actuation & pinch force | `16` actuated revolute joints (`±1.1 Nm` torque cap per joint, `~22 N` normal force per finger across 3 fingers + opposing thumb) | Lifts `1.5–3.0 kg` cleanly at `1.1–1.3 m/s` in empty-scene bench tests with bilateral contacts (`thumb_con >= 1`, `finger_con >= 2`), giving `> 4×` safety factor over heaviest `0.62 kg` crowbar caddy |
| Arm joint torques & IK continuity | Real UR5e joint torque caps (`±150 Nm` shoulder/elbow, `±28 Nm` wrists); `Q_REF_GRASP` & `Q_CARRY` aligned at `w2 = +pi/2, w3 = -pi/2` (`R_diff = 0.0000` to `_hand_down_mat`) | Zero 180° wrist flips between lift, carry, and crate packing; `Q_HOME` tucked at `x_max = 0.463 m, z = 0.985 m` clears all shelves and doorways |
| Reset & idle stability | `0` robot contacts at reset, `0.00000 m` 1 s idle drift (`< 0.01 m` over 5 s) | Verified in `tests/test_reset.py` |
| Mobile base footprint & speed | `0.50 m × 0.50 m` (`r = 0.36 m`), `1.28 m/s` free / `1.04 m/s` loaded | Identical base envelope and speed caps as Robot 1 (`dayz-quiet-scavenge`) |

## Ten-question self-audit (`skills/game2sim/references/review.md`)

1. **Would a player recognize it?** Yes (with minor stylized-asset caveats) — `scene.png`, `closeup.png`, and `results/preview.png` show an overcast Eastern-European Chernarus village hamlet with weathered plaster cottages, corrugated iron eaves, timber fences, pine forest perimeter, roadside well, gravel street, a patrolling Infected with vision cone, canned beans/water canteen/bandage/crowbar loot, and a treeline wooden stash crate without relying on text signs.
2. **Is it complete?** Yes — plays a complete quiet village scavenging run from `Dusk 19:40` start (`t = 0.0 s`) through opening both hinged cottage doors, extracting all 4 supplies across the stealth corridor, and packing them into the Extraction Stash Crate (or losing to Infected overrun / `240.0 s` dusk expiry), verified across all 80 trials (`results/trials.csv`).
3. **Is everything there that matters?** Yes — core *DayZ* quiet-scavenge loop is intact: patrolling Infected vision cone + proximity noise alert + aggro chase + 100 HP overrun, line-of-sight cover behind fences/cottages, hinged cottage doors, 4 survival loot categories on interior shelves, wooden treeline stash crate, and dusk twilight deadline (`env/rules.py`, `RULES.md`).
4. **Does the robot do the real work?** Yes — the wheeled UR5e + Allegro drives through the village stealth corridors, times patrol gaps behind cover, pinches and swings open both physical hinged doors (`door_1`, `door_2`), grasps all 4 supplies with bilateral 4-finger contact friction, and carries and seats each upright in the wooden crate (`win_ur5e_allegro.mp4`, `env/sim.py`).
5. **Does it count like the game?** Yes — survival/extraction points (`+25` per packed supply + `+20` stealth-extraction bonus = `120` max, `0` on overrun/timeout) and live HP (`100 -> 50 -> 0`) are logged in `results/traces/` and displayed on the video HUD (`win_ur5e_allegro.mp4`, `lose.mp4`).
6. **Are the materials real?** Yes — all large surfaces (cottages, roofs, timber fences, doors, crates, well, gravel street, pine forest) use Poly Haven CC0 1K diffuse textures or procedural multi-band ground/foliage textures (`env/textures/`, `env/scene.py`, `ASSETS.md`).
7. **Is the light real?** Yes — overcast Chernarus dusk sky lighting with directional key/fill lights and soft shadows keeping interior cottage shelves, door handles, supplies, and stash crate clearly legible (`scene.png`, `closeup.png`).
8. **Are the shapes real?** Yes — real Menagerie UR5e + Allegro meshes (`env/ur5e_allegro/`), multi-part cottages with windows/dado rails/eaves/hinged doors/brass latches, distinct multi-geom supplies (canned beans, canteen with strap/cap, bandage roll with red cross, crowbar tool caddy), wooden slatted stash crate, stone well, and 4-tier spruce trees (`closeup.png`, `robot2_work.png`).
9. **Is the place finished?** Yes — bounded village hamlet surrounded by timber fences, hedges, 4-tier pine treeline, seamless outer forest skirt (`floor_skirt_v`), and exterior props with no empty void (`scene.png`).
10. **Does the model see the same?** Yes — both `main_cam` and `wrist_cam` (mounted on the Allegro palm looking directly into the 4 fingers and handled supply) render through the exact same MuJoCo 4.2.0 renderer (`env/sim.py:render_camera`, `model_view.png`, `results/wrist.png`).

## Done

- Pure-stdlib `env/{rules,detect,layout,trial,agent}.py` and `policies/plans.py` verified under `python3 -S -m unittest discover -s tests -t .` (35/35 stdlib tests pass; 39/39 full unit tests including live MuJoCo reset, idle stability, public observation, and shortcut rule-off tests pass with `mujoco`).
- `scan_layouts.py` verified across `0..219`: 220/220 layouts pass with 0 problems.
- Official 80-trial verification (`100..115` × 4 conditions + unseen `200..215` × `win`), deterministic replay check, `check_task.py --strict`, and 720p live MuJoCo media (`win_ur5e_allegro.mp4`, `recordings_ur5e_allegro.zip`, stills) generated.

## Failed, and why

1. **Improper reflection sign in `_hand_down_mat` (`det = -1`)**: An early matrix column had `[0, -1, 0]` instead of `[0, 1, 0]`, giving an improper reflection (`det = -1`) that caused IK divergence. Fixed to the exact SO(3) `det = +1` matrix from `ur5e_allegro` kinematics (`[[0,0,1],[0,1,0],[-1,0,0]]`), putting the opposing thumb and 3 fingers at the same height within `3 mm`.
2. **Untucked `Q_HOME` extending to `x = 0.708 m, z = 0.26 m`**: Initial home posture grazed `cottage_2_shelf_c` while driving past Cottage 2, stalling the rover until Infected detection (`t = 32.65 s`). Fixed by tucking `Q_HOME` high (`x_max = 0.463 m, z = 0.985 m`).
3. **Sideways shelf grasp clipping right doorway jamb (`cottage_1_front_r_c`)**: Grasping sideways with `yaw = pi` swung `wrist_1_link` into the narrow doorway jamb. Fixed by approaching straight-in along `self.robot_yaw()`, keeping the forearm centered with `0.6 mm` IK error and zero wall contacts.
4. **Open Allegro fingertips grazing `cottage_3_front_r_c` on closed door approach**: Straight `Q_AL_OPEN` (204 mm spread) brushed the right jamb next to `door_2`. Fixed with a pre-bent `Q_AL_DOOR_OPEN` approach posture and `-12 mm` Y-offset, opening cleanly past `90 deg`.
5. **180° `wrist_2` branch mismatch (`-1.57` vs `+1.57`) and cumulative base recoil during `door_2` swing**: Having `Q_REF_GRASP[4] = Q_CARRY[4] = -1.57` conflicted with `_hand_down_mat(yaw)` (`w2 = +1.57`, `R_diff = 2.828`), causing a `2.79 rad` wrist snap in `pack_supply` (flinging `food_2` at `1.306 m/s`, firing `supply_thrown`) and pushing `door_2` into the outstretched elbow branch so retract slapped `door_2` shut (`46.1 deg`). Fixed by aligning `Q_HOME`, `Q_REF_GRASP`, and `Q_CARRY` to `w2 = +1.5708, w3 = -1.5708` (`R_diff = 0.0000`), shifting `door_stand` `-0.10 m` toward the hinge, anchoring `move_arm_smooth` to `door_anchor` across the 15-step swing, and opening fully to `Q_AL_OPEN` before lifting `+0.22 m` clear of the door leaf.
