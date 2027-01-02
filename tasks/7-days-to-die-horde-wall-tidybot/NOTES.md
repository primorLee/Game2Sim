# Notes

Engineering log, Stanford TidyBot (Kinova Gen3 + Robotiq 2F-85) measurements, and updated 3-robot 10-question self-audit for `7-days-to-die-horde-wall-tidybot`.

## The brief

- **Game & part**: *7 Days to Die* (`7-days-to-die`), Day-7 Blood Moon pre-horde perimeter fortification (`21:30`–`22:00`).
- **Ability**: `Time pressure` (`tested_rule = "blood_moon_deadline"`).
- **Companion robots**: Shares the exact same scene, layouts, rules, scoring, seeds (`100..115` declared, `200..215` unseen), deadline (`120.0 s`, $\lambda = 1.60$), and plans as [7-days-to-die-horde-wall](../7-days-to-die-horde-wall/) (Robot 1: wheeled Franka Emika Panda + parallel gripper) and [7-days-to-die-horde-wall-ur5e-allegro](../7-days-to-die-horde-wall-ur5e-allegro/) (Robot 2: wheeled UR5e + Wonik Allegro 16-DOF 4-finger dexterous hand).
- **Robot 3**: 1 real **Stanford TidyBot** (`stanford_tidybot`, `google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, MIT License — native Stanford holonomic mobile base + **Kinova Gen3 7-DOF arm** + **Robotiq 2F-85 2-finger parallel gripper**, `{"base": "wheeled", "hand": "gripper", "robots": 1}`).
- **Pure-physics bilateral contact grasp**: Zero welds, zero gluing, zero teleportation. Grasps require simultaneous opposing Robotiq 2F-85 silicone pad MuJoCo contacts (`left_con >= 1` on `tb_left_pad` AND `right_con >= 1` on `tb_right_pad` with panel lifted off the rack).

## Measurements of the robot (Stanford TidyBot: Kinova Gen3 7-DOF + Robotiq 2F-85)

Measured directly in MuJoCo 4.2.0 on the bundled `env/tidybot/tidybot.xml` mounted inside `robot_base` (`pos="0 0 0"`):

| Measure | Value | Compared with |
|---|---|---|
| Horizontal reach (`r_max` at `grip_site`) | `1.045 m` from mobile base center | Stand distances `0.54 m` (panels & bay slots) and `0.51 m` (latch lug) — comfortably mid-workspace |
| Vertical end-effector range (`grip_site z`) | `[-0.237, 1.663] m` above floor | Panel handle height `0.415 m`, carry clearance `0.79 m`, latch pivot `0.44 m` / tip `0.72 m` — all reachable |
| Robotiq 2F-85 inner pad aperture | `84.1 mm` open (`ctrl = 0`), `0.1 mm` closed empty (`ctrl = 255`) | Panel handle width `36 mm` and latch lug width `32 mm` — wide clearance on approach, firm parallel clamp on close |
| Kinova Gen3 arm joint torque limits | `±105 Nm` (`tb_joint_1..4`), `±52 Nm` (`tb_joint_5..7`) | Peak measured arm torque during real grasp & carry: `53.60 Nm` (`timber_0`, `0.65 kg`) and `61.97 Nm` (`steel_0`, `1.15 kg`) — well inside Kinova Gen3 caps |
| Robotiq 2F-85 gripper & bilateral contacts | `tb_fingers_actuator` `forcerange = [-20, 20]` (~80–110 N grip within Robotiq 20–235 N datasheet), silicone pad friction `1.1–1.2`, `condim="4"` | Verified bilateral contacts over `0.4 s` suspended carry: `timber_0` `left_con = 8..8, right_con = 8..8` (`panel_z = 0.373 m`), `steel_0` `left_con = 8..8, right_con = 8..8` (`panel_z = 0.373 m`) |
| Payload rating vs. panel mass | `4.0 kg` Kinova Gen3 continuous payload (Robotiq 2F-85 ~`0.93 kg`) vs. `0.65 kg` timber / `1.15 kg` steel | `> 2.5×` remaining arm payload margin; zero gluing or weld constraints |
| Mobile base footprint & speed | `0.568 m × 0.568 m` (`60 kg` native Stanford base), `1.25 m/s` unloaded / `0.96 m/s` loaded | Identical speed caps to Robots 1 & 2; clears Forge Shed doorway `1.90–2.34 m` and aisle `1.49–1.76 m` cleanly |

## Dev-seed & full stress-test timing (`seeds 0..7, 100..115, 200..215`)

Measured across 104 stress-test trials (`40` `win` spanning dev `0..7`, declared `100..115`, and unseen `200..215`, plus `64` declared `lose`, `lose_rule_off`, `shortcut`, and `shortcut_off`) with zero failures (`0/104` failures) and zero unexpected prohibited events:

- `win` (all 40 seeds `0..7, 100..115, 200..215`, 40/40 completed): `93.38 s` min, `96.38 s` mean, `99.85 s` max (`1200 XP`; declared `100..115` mean `96.97 s`, unseen `200..215` mean `96.41 s`, single-trial CPU replay `~15.9 s` on 1 core).
- `lose` (declared `100..115`, 0/16 completed): all 16 hit `120.00 s` `blood_moon_deadline` (`400–600 XP`, mean `518.75 XP`).
- `lose_rule_off` (declared `100..115`, 16/16 completed): `182.34 s` min, `194.66 s` mean, `203.65 s` max (`1200 XP`).
- `shortcut` ON (declared `100..115`, 0/16 completed): all 16 flagged `bay_left_unlatched` × 5 (`500 XP`, `120.00 s`).
- `shortcut` OFF (`bay_latch_enforcement` off, `100..115`, 16/16 completed): `78.51 s` min, `80.94 s` mean, `83.21 s` max (`1200 XP`, ~`16.0 s` faster than `win`).
- Exact same `blood_moon_deadline_s = 120.0 s` ($\lambda = 1.60$) works cleanly across all three robots (Franka Panda, UR5e + Allegro, Stanford TidyBot) without modifying a single scene or rule constant.

## Done

- Pure-stdlib `env/{rules,detect,layout,trial,agent}.py` and `policies/plans.py` verified under `python3 -S -m unittest discover -s tests -t .` (`34` tests, `3` simulator tests skipped without `mujoco`; all `34/34` pass with `mujoco`, including 60 s idle stability).
- `scan_layouts.py --seeds 0-215`: 216/216 layouts pass with 0 problems (`results/layouts.csv`).
- Official 80-trial table (`results/trials.csv`: 64 declared on `100..115` + 16 unseen `win` on `200..215`) recorded cleanly on commit `755aeb3` (`code = a9b12b90bd`) and verified deterministic via `--replay --only win --seeds 100-102`.
- Single live MuJoCo 4.2.0 EGL renderer (`MUJOCO_GL=egl`) used for Robot 3 previews (`results/preview.png`, `results/wrist.png`), `robot3_work.png`, and winning video (`win_tidybot.mp4`), plus 20 Hz full-state recordings for all 16 declared seeds (`recordings_tidybot.zip`).

## Open

- Original-game playtesting, VLM/RL policy benchmarking, and physical hardware deployment remain untested.

## Failed, and why

1. **Continuous Kinova Gen3 joints (`tb_joint_1/3/5/7`) have no XML `range` attribute (`jnt_limited == 0`)**: Blindly clipping IK joint angles to `model.jnt_range` would clamp unlimited joints to `[0, 0]`. Handled cleanly by checking `m.jnt_limited[j]` and setting `[-2*pi, 2*pi]` for continuous joints.
2. **90-degree gripper jaw yaw offset and stretched default `Q_HOME`/`Q_CARRY`**: First kinematics probe revealed `_rot_z(yaw + pi/2)` opened the Robotiq 2F-85 pads along `±Y` instead of `±X` (`(cos(yaw), sin(yaw), 0)`), and default `Q_HOME`/`Q_CARRY` held `grip_site` `0.60–0.65 m` ahead of robot center (risking panel collision with obstacles and `tb_bumper`). Removed the `+pi/2` offset so pads straddle the 36 mm handle thickness directly, and computed planar elbow-up `Q_HOME = [0, 0.11, pi, -1.35, 0, -1.6816, 0]` and `Q_CARRY = [0, 0.23, pi, -1.11, 0, -1.8016, 0]` (`grip_site` at `x = 0.402 m, z = 0.791 m`, lifting the panel foot to `0.376 m` strictly above `tb_top_plate` `0.335 m` and `3.3 cm` ahead of `tb_bumper` `0.284 m`).
3. **Newton's 3rd law base recoil (`+2.6 cm` drift) during arm extension caused `timber_1` and `timber_4` drops on seed 100**: Because `act_base_x/y` are velocity actuators (`kv = 240`, zero position stiffness) and TidyBot's native base weighs `60 kg`, residual braking momentum + arm extension recoil drifted `robot_base` backward `+2.6 cm` during `grasp_panel`, causing `tb_left_pad` to strike the top edge of `timber_1`'s handle and slip during lift. Fixed cleanly by settling `drive_to` until `robot_speed() < 0.015 m/s`, engaging closed-loop base position-hold (`vx/vy/vw` wheel brake feedback through the same force-limited velocity actuators) inside `move_arm_smooth`, and refreshing `handle_p` IK after `q_pre` -> `104/104` stress-test trials and `80/80` official trials passed with 0 drops.
4. **Narrow stock `wrist_cam` FOV (`41.84 deg`)**: Early visual inspection of `probe_wrist.png` showed the stock Kinova wrist camera zoomed tightly onto the handle bar; widening `wrist_cam` `fovy` to `68 deg` with `znear="0.004"` cleanly frames both Robotiq 2F-85 silicone pads, the 4-bar linkage, and the entire handle bar (`results/wrist.png`).

## Self-audit (10-question review per `skills/game2sim/references/review.md`)

Level 4 of 5. Pictures 4 of 5. Close to the game: 67% (7 lines kept, 2 changed, 3 missing).
Robots: (1) **Franka Emika Panda** (7-DOF arm + 2-finger parallel gripper on wheeled base, `tasks/7-days-to-die-horde-wall`, 80/80 trials passed); (2) **Universal Robots UR5e + Wonik Allegro Right Hand** (6-DOF arm + 16-DOF 4-finger dexterous hand on wheeled base, `tasks/7-days-to-die-horde-wall-ur5e-allegro`, 80/80 trials passed); (3) **Stanford TidyBot** (native Stanford holonomic mobile base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 2-finger parallel gripper, `tasks/7-days-to-die-horde-wall-tidybot`, 80/80 trials passed). Three distinct robot models AND two distinct hand types (2-finger parallel gripper vs. 16-DOF 4-finger dexterous hand) all play the exact same scene and rules!
What is good: All three robots execute the exact same pure-contact multi-step perimeter fortification task under identical rules, seeds, and `120.0 s` Blood Moon deadline with zero welds or teleportation (`env/sim.py`). The dusk lighting, Poly Haven 1K textures, live HUD, and `wrist_cam` framing (`model_view.png`, `results/wrist.png`) come from one live MuJoCo 4.2.0 EGL renderer and clearly show all three robots physically gripping and seating panels (`robot1_work.png`, `robot2_work.png`, `robot3_work.png`, `closeup.png`).
What to change first:
1. Improve *7 Days to Die* visual recognizability (Question 1): `scene.png` currently reads as a generic timber survival compound without the Blood Moon HUD; adding recognizable game landmarks (red blood-moon sky disc, voxel-framed upgrade blocks, exterior wooden log spikes, and workbench props) would make the game identifiable from pictures alone.
2. Replace primitive box/cylinder props (Question 8) and flat-colored high-vis handles/rack rails (minor Question 6 flaw) with sculpted mesh geometry for the reinforcement panels, iron latches, crates, and custom wheeled rover chassis (`closeup.png`, `robot1_work.png`, `robot2_work.png`).
3. Add outer-perimeter terrain or treeline silhouettes beyond the palisade wall so the background doesn't fade into a flat misty plane (minor Question 9 polish).

| Question | Yes or no | What shows it |
|---|---|---|
| 1. Would a player recognize it? | No | `scene.png`, `robot1_work.png`, `robot2_work.png`, and `robot3_work.png` show a dusk timber-palisade survival compound with a Forge Shed, which reads as a generic survival fort without the Day-7 22:00 Blood Moon title/HUD. Needs distinctive *7 Days to Die* landmarks (red blood-moon disc, log spikes, voxel-framed upgrade blocks) for a yes. |
| 2. Is it complete? | Yes | `win.mp4`, `win_ur5e_allegro.mp4`, and `win_tidybot.mp4` (`0:00`–end, `95.28 s` sim) each play one complete Day-7 `21:30–22:00` pre-horde fortification round from `0/5` bays to `5/5` `perimeter_sealed`, and `lose.mp4` plays through to `22:00` `blood_moon_deadline` timeout. |
| 3. Is everything there that matters? | Yes | 67% of the 12-line Day-7 pre-horde player checklist is present (`7` kept: 22:00 deadline, breached perimeter bays, timber vs. forged-steel trade-off, walled Forge Shed, 200 XP/bay reward, courtyard obstacle crates, dusk watchtower lighting; `2` changed: physical seating + latch throw replacing hammer click, visual exterior stakes; `3` missing: forge crafting wait timer, 22:00 zombie combat, stamina/tool durability), including both win and loss endings. |
| 4. Does the robot do the real work? | Yes | `robot1_work.png`, `robot2_work.png`, `robot3_work.png`, `closeup.png`, `win.mp4`, `win_ur5e_allegro.mp4`, and `win_tidybot.mp4` show all three robots navigating the entire courtyard, physically grasping and carrying `0.65–1.15 kg` panels via contact friction, seating them in recessed bay slots, and throwing hinged iron latches. |
| 5. Does it count like the game? | Yes | `env/rules.py` and the live HUD in `win.mp4`, `lose.mp4`, `win_ur5e_allegro.mp4`, and `win_tidybot.mp4` display Day-7 `21:30–22:00` time remaining and Upgrade XP (`+100` seated, `+100` latched, `+200` seal bonus = `1200 XP` max; `lose.mp4` ends short of `1200 XP` at `22:00`). |
| 6. Are the materials real? | Yes | `scene.png` and `closeup.png` show 6 Poly Haven CC0 1K textures on all large surfaces (cracked concrete floor, weathered planks, rough wood framing, corrugated iron shed, forged steel, rusty iron). Small flaw: the amber panel handles and yellow staging rack rail use solid flat materials. |
| 7. Is the light real? | Yes | `scene.png`, `robot1_work.png`, `robot2_work.png`, and `robot3_work.png` show dusk Blood Moon directional sunlight casting soft shadows (`shadowsize="4096"`) supplemented by watchtower lanterns and Forge Shed hearth glow, keeping all bays, handles, and latches clearly legible. |
| 8. Are the shapes real? | No | While Franka Panda, UR5e, Wonik Allegro, and Stanford TidyBot (native base + Kinova Gen3 + Robotiq 2F-85) all use manufacturer CAD meshes (`robot1_work.png`, `robot2_work.png`, `robot3_work.png`), the reinforcement panels, crates, and iron latches are built from primitive boxes and cylinders (`closeup.png`). Needs sculpted prop meshes for a yes. |
| 9. Is the place finished? | Yes | `scene.png` shows an enclosed compound with perimeter palisade walls, watchtowers, partitioned Forge Shed with hearth & chimney, textured floor, staging racks, and crates. Small flaw: outside the outer palisade is a flat misty ground plane rather than hills or trees. |
| 10. Does the model see the same? | Yes | `model_view.png` and `results/wrist.png` are captured from the exact same live MuJoCo 4.2.0 EGL renderer as all winning/losing videos, and `wrist_cam` clearly shows the gripper jaws/fingers aligned directly over `timber_0`'s grasp handle. |

Faults found:
- Recognizability without title/HUD (Question 1) and primitive box/cylinder geometry for panels, latches, and crates (Question 8).
- Verified absent (zero occurrences): all three distinct robot models (Franka Emika Panda, UR5e + Wonik Allegro, Stanford TidyBot) and two hand types (parallel gripper + 16-DOF dexterous hand) play and pass 80/80 trials each (`240/240` total); no welds/gluing/position resets during trials (`env/sim.py`); no Blender or alternate video renderer; recordings store full 20 Hz `qpos`/`qvel`/HUD state for all 16 declared seeds per robot; seeds meaningfully vary bays, racks, crates, shed doorway (`1.90–2.34 m`), shed aisle (`1.49–1.76 m`), and start pose; all 3 wiki citations match `RULES.md`.

Missing in the table of `RULES.md`:
- The compact 6-row table in `RULES.md` omits three secondary pre-horde elements from the 12-line player checklist: (1) courtyard clutter/obstacle crates (kept), (2) dusk watchtower lighting & Forge hearth atmosphere (kept), and (3) exterior defensive wooden stakes (changed to non-colliding visuals) / forge crafting timers (missing).

Not shown, or not checked:
- None of the plans were played inside the commercial *7 Days to Die* client; no VLM/RL policy has been trained or benchmarked on the environment yet; a blind single-image recognition test by an independent human player has not been run yet.
