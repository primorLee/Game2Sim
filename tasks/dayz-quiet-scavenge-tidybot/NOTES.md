# Notes

Engineering log, robot measurements, self-audit, and calibration record for `dayz-quiet-scavenge-tidybot`.

## The brief

- **Game & part**: *DayZ* (`dayz`), quietly scavenging four essential survival supplies from Chernarus village cottages into a treeline Extraction Stash Crate without alerting a patrolling Infected along the central village gravel road.
- **Identical level across three robots**: Shares the exact same procedural village layout, cottage geometry, hinged doors, supply specs/masses, Infected patrol/detection rules, scoring (`+25` × 4 + `+20` = `120` max), dusk clock (`240.0 s`, `0.20x`), seeds (`100..115` declared, `200..215` unseen), and strategic decisions as [`dayz-quiet-scavenge`](../dayz-quiet-scavenge/) (Franka Emika Panda) and [`dayz-quiet-scavenge-ur5e-allegro`](../dayz-quiet-scavenge-ur5e-allegro/) (Universal Robots UR5e + Wonik Allegro).
- **Ability**: `Awareness of others` (`tested_rule = "infected_detection_rule"`).
- **Robot**: 1 **Stanford TidyBot** (`stanford_tidybot`, MIT License, `google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a` — native Stanford holonomic mobile base + **Kinova Gen3 7-DOF arm** + **Robotiq 2F-85 2-finger parallel gripper**, `{"base": "wheeled", "hand": "gripper", "robots": 1}`, CPU-runnable in MuJoCo 4.2.0).
- **Pure bilateral pad contact grasp**: Every supply grasp requires simultaneous physical contact on BOTH opposing Robotiq 2F-85 silicone pads (`tb_left_pad` AND `tb_right_pad`) with zero welds, zero gluing, and zero teleportation.

## Measurements of the robot

Measured directly in MuJoCo 4.2.0 in an empty test scene and inside the village arena on `env/tidybot/tidybot.xml` (`tb_base_link` embedded inside `mobile_base` at floor `z = 0.0 m`, `<option cone="elliptic" impratio="10"/>`):

| Measure | Value | Compared with |
|---|---|---|
| Mobile base footprint | `0.568 m × 0.568 m` (`tb_bumper` half-width `0.284 m`) | Outer stealth crossings `2.16–2.32 m` wide and central gate `1.72–2.00 m` wide — generous clearance everywhere |
| Kinova Gen3 7-DOF arm reach | `0.90 m` reach (floor `z = 0.045 m` IK err `0.28 mm` to high shelf `z = 1.25 m` IK err `0.48 mm`) | Arm mounts at `x = 0.0 m` (base center); standing `+0.08 m` closer at shelves and `+0.09 m` closer at stash slots gives `< 1.5 mm` IK error across all 4 supplies and 4 crate slots |
| Robotiq 2F-85 parallel gripper gap | `83.8 mm` open (`ctrl = 0`), `6.3 mm` closed (`ctrl = 255`) | Supply top handle width `32 mm` and door brass latch lug `32 mm` — `26 mm` clearance per side |
| Gripper closing force & payload | `tb_fingers_actuator` `forcerange = [-20, 20]` (`~80–110 N` real grip force, within official Robotiq 2F-85 datasheet `20–235 N`), silicone pad friction `1.1–1.2` | Lifts `1.5 kg` cleanly at `~1.1 m/s` (`contacts L=2, R=4`, zero slip, zero welds) — `> 2.4×` margin over heaviest `0.62 kg` crowbar caddy |
| Reset & idle stability | `0` robot contacts at reset, `0.00000 m` 1 s idle drift (`< 0.01 m` over 5 s) | Verified in `tests/test_reset.py` |
| Simulation speed | `~9.3 ms / 1,000 steps` on 1 CPU core (`~8–12 s` per full 200 s trial) | Fast CPU-only execution on GitHub Actions |

## Ten-question self-audit (`skills/game2sim/references/review.md`)

1. **Would a player recognize it?** Yes (with minor stylized-asset caveats) — `scene.png`, `closeup.png`, and `results/preview.png` show an overcast Eastern-European Chernarus village hamlet with weathered plaster cottages, corrugated iron eaves, timber fences, pine forest perimeter, roadside well, gravel street, a patrolling Infected with vision cone, survival loot, and a treeline wooden stash crate without relying on text signs.
2. **Is it complete?** Yes — plays a complete quiet village scavenging run from `Dusk 19:40` start (`t = 0.0 s`) through opening both hinged cottage doors, extracting all 4 supplies across the stealth corridor, and packing them into the Extraction Stash Crate (or losing to Infected overrun / `240.0 s` dusk expiry), verified across all 80 trials (`results/trials.csv`).
3. **Is everything there that matters?** Yes — core *DayZ* quiet-scavenge loop is intact: patrolling Infected vision cone + proximity noise alert + aggro chase + 100 HP overrun, line-of-sight cover behind fences/cottages, hinged cottage doors, 4 survival loot categories on interior shelves, wooden treeline stash crate, and dusk twilight deadline (`env/rules.py`, `RULES.md`).
4. **Does the robot do the real work?** Yes — Stanford TidyBot drives through the village stealth corridors, waits behind cover for safe patrol windows, pulls open both physical hinged doors (`door_1`, `door_2`) with coordinated holonomic base motion, grasps all 4 supplies with bilateral Robotiq 2F-85 pad friction, and seats each upright in the wooden crate (`win_tidybot.mp4`, `env/sim.py`).
5. **Does it count like the game?** Yes — survival/extraction points (`+25` per packed supply + `+20` stealth-extraction bonus = `120` max, `0` on overrun/timeout) and live HP (`100 -> 50 -> 0`) are logged in `results/traces/` and displayed on the video HUD (`win_tidybot.mp4`, `lose.mp4`).
6. **Are the materials real?** Yes — all large surfaces (cottages, roofs, timber fences, doors, crates, well, gravel street, pine forest) use Poly Haven CC0 1K diffuse textures or procedural multi-band ground/foliage textures (`env/textures/`, `env/scene.py`, `ASSETS.md`).
7. **Is the light real?** Yes — overcast Chernarus dusk sky lighting with directional key/fill lights and soft shadows keeping interior cottage shelves, door handles, supplies, and stash crate clearly legible (`scene.png`, `closeup.png`).
8. **Are the shapes real?** Yes — real Menagerie Stanford TidyBot meshes (holonomic base, Kinova Gen3 7-DOF arm, Robotiq 2F-85 4-bar linkage gripper in `env/tidybot/`), multi-part cottages with windows/dado rails/eaves/hinged doors/brass latches, distinct multi-geom supplies, slatted stash crate, stone well, and 4-tier spruce trees (`closeup.png`, `robot3_work.png`).
9. **Is the place finished?** Yes — bounded village hamlet surrounded by timber fences, hedges, 4-tier pine treeline, seamless outer forest skirt (`floor_skirt_v`), and exterior props with no empty void (`scene.png`).
10. **Does the model see the same?** Yes — both `main_cam` and the Kinova Gen3 built-in `wrist_cam` render through the exact same MuJoCo 4.2.0 renderer (`env/sim.py:render_camera`, `model_view.png`, `results/wrist.png`).

## Done

- Pure-stdlib `env/{rules,detect,layout,trial,agent}.py` and `policies/plans.py` verified under `python3 -S -m unittest discover -s tests -t .` (35/35 stdlib tests pass; 39/39 full unit tests including live MuJoCo reset, idle stability, public observation, and shortcut rule-off tests pass with `mujoco`).
- `scan_layouts.py` verified across `0..219`: 220/220 layouts pass with 0 problems.
- Official 80-trial verification (`100..115` × 4 conditions + unseen `200..215` × `win`), deterministic replay check, `check_task.py --strict`, and 720p live MuJoCo media (`win_tidybot.mp4`, `recordings_tidybot.zip`, stills) generated.

## Failed, and why

1. **Kinova Gen3 centered mount offset vs. Panda forward pedestal**: Kinova Gen3 mounts at `x = 0.0 m` (center of `tb_base_link`, vs `+0.10 m` on Panda), leaving initial stand poses slightly outside ideal overhead reach. Fixed by standing `+0.08 m` closer at cottage shelves (`grasp_supply`) and `+0.09 m` closer at stash slots (`pack_supply`), yielding `< 1.5 mm` IK error and zero collisions.
2. **Elbow-branch mismatch between default `Q_HOME` (`tb_joint_6 = +0.96`) and top-down grasps (`tb_joint_6 = -1.25`)**: Caused a `150 deg` wrist flip during lift/carry with `127 mm` tracking lag that triggered `supply_thrown`. Fixed by placing `Q_HOME`, `Q_CARRY`, and `Q_REF_DOWN` on the same elbow-down branch (`tb_joint_6` in `[-1.55..-1.25]`), eliminating wrist flips and reducing idle drift to `0.00000 m`.
3. **180-degree `tb_joint_7` spin during `pack_supply`**: Fixed by preserving `q_carry[6] = q_lift[6]` during carry and choosing `R_pack` (`0` vs `pi`) matching the current `R_cur[0, 0]` sign.
4. **Holonomic bumper clearance during hinged cottage door swing**: TidyBot's wider `0.568 m` bumper needed extra clearance around the `0.52 m` door arc. Fixed with a coordinated holonomic base glide from `(hx + 0.56, hy - 0.62)` to `(hx + 0.44, hy - 0.84)` while pulling the brass latch, smoothly opening both doors past `80 deg` with zero bumper collisions.
5. **Loose drop landing in east/west departure path during `shortcut` (`supply_shoved_on_floor`)**: Turning the base to `target_yaw = -pi/2` in `drop_outside_stash` drops loose items cleanly south of the chassis so departure never nudges previously dropped supplies.
