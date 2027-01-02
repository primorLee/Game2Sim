# Notes

Engineering log, UR5e + Wonik Allegro robot measurements, and 10-question self-audit for `7-days-to-die-horde-wall-ur5e-allegro`.

## The brief

- **Game & part**: *7 Days to Die* (`7-days-to-die`), Day-7 Blood Moon pre-horde perimeter fortification (`21:30`–`22:00`).
- **Ability**: `Time pressure` (`tested_rule = "blood_moon_deadline"`).
- **Companion robot**: Shares the exact same scene, layouts, rules, scoring, seeds (`100..115` declared, `200..215` unseen), deadline (`120.0 s`, $\lambda = 1.60$), and plans as [7-days-to-die-horde-wall](../7-days-to-die-horde-wall/) (Robot 1: wheeled Franka Emika Panda with 2-finger parallel gripper).
- **Robot 2**: 1 real **Universal Robots UR5e** 6-DOF arm + **Wonik Allegro 16-DOF 4-finger dexterous right hand** (`google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, BSD-3-Clause) mounted on the same `0.50 m × 0.50 m` planar wheeled outpost rover base in MuJoCo 4.2.0 (`{"base": "wheeled", "hand": "dexterous", "robots": 1}`).
- **Pure-physics bilateral dexterous grasp**: Zero welds, zero gluing, zero teleportation. Grasps require simultaneous opposing-thumb and multi-finger MuJoCo contacts (`thumb_con >= 1` AND `finger_con >= 1` with panel lifted off the rack).

## Measurements of the robot (UR5e + Wonik Allegro 16-DOF Right Hand)

Measured directly in MuJoCo 4.2.0 on the bundled `env/ur5e_allegro/ur5e_allegro.xml` mounted on the wheeled rover pedestal (`pos="0.08 0 0.28"`):

| Measure | Value | Compared with |
|---|---|---|
| Horizontal reach (`r_max` at `grip_site`) | `1.088 m` from mobile base center | Stand distances `0.54 m` (panels & bay slots) and `0.51 m` (latch lug) — comfortably inside 50% of reach |
| Vertical end-effector range (`grip_site z`) | `[-0.568, 1.465] m` above floor | Panel handle height `0.415 m`, carry clearance `0.64 m`, latch pivot `0.44 m` / tip `0.72 m` — all mid-workspace |
| Allegro opposing aperture (`th_tip`–`mf_tip`) | `0.204 m` (`Q_AL_OPEN`), `0.210 m` (`Q_AL_PRE` C-shape), `0.020 m` (`Q_AL_CLOSE`) | Panel grasp handle width `0.036 m` — wide `210 mm` C-pregrasp clears handle cleanly before closing to a firm 4-finger wrap |
| UR5e arm joint torque limits | `±150 Nm` (`shoulder_pan`, `shoulder_lift`, `elbow`), `±28 Nm` (`wrist_1..3`) | Peak measured arm torque during loaded carry: `19.41 Nm` (`timber_0`, `0.65 kg`) and `21.03 Nm` (`steel_0`, `1.15 kg`) — well inside real UR5e caps |
| Allegro finger torque & friction | `±1.1 Nm` across all 16 joints (`kp=6.0`, `kv=0.35`, fingertip friction `1.8`, `condim="4"`) | Verified bilateral contacts during `0.4 s` suspended hold: `timber_0` `thumb=3, finger=3` (`panel_z = 0.254 m`), `steel_0` `thumb=3, finger=3` (`panel_z = 0.252 m`) |
| Payload rating vs. panel mass | `5.0 kg` UR5e arm payload (Allegro hand ~`0.45 kg`) vs. `0.65 kg` timber / `1.15 kg` steel | `> 3×` arm payload margin; zero gluing or weld constraints |
| Mobile base footprint & speed | `0.50 m × 0.50 m` (`r = 0.36 m`), `1.25 m/s` unloaded / `0.96 m/s` loaded | Identical base limits to Robot 1; Forge Shed doorway `1.90–2.34 m`, aisle `1.49–1.76 m` (`> 2.8×` loaded envelope) |

## Dev-seed & full stress-test timing (`seeds 0..7, 100..115, 200..215`)

Measured across 136 trials spanning dev (`0..7`), declared (`100..115`), and unseen (`200..215`) seeds with zero crashes and zero unexpected prohibited events:

- `win` (dev `0..7` + declared `100..115`, 24/24 completed): `86.04 s` min, `89.28 s` mean, `92.34 s` max (`1200 XP`; declared `100..115` mean `89.93 s`, single-trial CPU replay `~10.9 s` on 1 core).
- `win` unseen (`200..215`, 16/16 completed): `86.57 s` min, `89.34 s` mean, `93.18 s` max (`1200 XP`).
- `lose` (`0..7` + `100..115`, 0/24 completed): all 24 hit `120.00 s` `blood_moon_deadline` (`400–600 XP`, declared mean `537.50 XP`).
- `lose_rule_off` (`0..7` + `100..115`, 24/24 completed): `177.41 s` min, `189.04 s` mean, `198.75 s` max (`1200 XP`; declared mean `189.79 s`).
- `shortcut` ON (`0..7` + `100..115`, 0/24 completed): all 24 flagged `bay_left_unlatched` × 5 (`500 XP`, `120.00 s`).
- `shortcut` OFF (`bay_latch_enforcement` off, `0..7` + `100..115`, 24/24 completed): `74.53 s` min, `77.72 s` mean, `80.77 s` max (`1200 XP`, ~`12 s` faster than `win`).
- Exact same `blood_moon_deadline_s = 120.0 s` ($\lambda = 1.60$) works cleanly for both Franka Panda and UR5e + Allegro without changing a single scene or rule constant.

## Done

- Pure-stdlib `env/{rules,detect,layout,trial,agent}.py` and `policies/plans.py` verified under `python3 -S -m unittest discover -s tests -t .` (`34` tests, `3` simulator tests skipped without `mujoco`; all `34/34` pass with `mujoco`).
- `scan_layouts.py --seeds 0-215`: 216/216 layouts pass with 0 problems (`results/layouts.csv`).
- Official 80-trial table (`results/trials.csv`: 64 declared on `100..115` + 16 unseen `win` on `200..215`) recorded cleanly on commit `30fb9c6` and verified deterministic via `--replay --only win --seeds 100-102`.
- Single live MuJoCo 4.2.0 EGL renderer (`MUJOCO_GL=egl`) used for all previews (`results/preview.png`, `results/wrist.png`), PR review stills (`scene.png`, `closeup.png`, `robot1_work.png`, `robot2_work.png`, `model_view.png`), and winning video (`win_ur5e_allegro.mp4`), plus 20 Hz full-state recordings for all 16 declared seeds (`recordings_ur5e_allegro.zip`).

## Open

- A third distinct robot model (for the 3-robot-model target in `references/robot.md`) is queued as the next follow-up commit to PR #142.
- Original-game playtesting, VLM/RL policy benchmarking, and physical hardware deployment remain untested.

## Failed, and why

1. **Reflected palm-down orientation matrix (`det = -1`)**: Initial `_hand_down_mat` used `[[0,0,1],[0,-1,0],[-1,0,0]]`, which has determinant `-1` and prevented damped-least-squares IK from converging. Fixed to proper SO(3) `[[0,0,1],[0,1,0],[-1,0,0]]` (`det = +1`).
2. **Stretched UR5e home pose snagged `timber_rack_c` in Forge Shed**: Initial `Q_HOME` extended `0.74 m` forward, colliding with the rack backing beam and stalling `drive_to` for `40 s`. Solved compact elbow-up palm-down `Q_HOME = [2.829, -1.698, 1.229, -0.076, -1.840, -1.731]` (`x <= 0.45 m`, arm/hand `z >= 0.65 m`) and matching-branch `Q_CARRY = [2.874, -1.647, 1.633, -0.525, -1.802, -1.707]` so the wrist never flips between driving and manipulation.
3. **Menagerie UR5e `0.20 s` damping lag caused `162 N` thumb impact on panel handle during descent**: Menagerie UR5e actuators have `kv/kp = 400/2000 = 0.20 s`, lagging `6.8 cm` high during fast descent while the thumb was semi-curled. Fixed with cubic velocity feedforward `q_ff = q_des + 0.18 * ds_dt * dq` inside `move_arm_smooth` (within real `±150/±28 Nm` torque caps), wide-open C-pregrasp `Q_AL_PRE` (`th=[0.35,-0.10,-0.15,-0.15]`, `210 mm` aperture), and flipped palm yaw (`yaw + pi`, putting the compact thumb toward the rack wall and 3 fingers toward the open aisle).
4. **Latch grip-and-pull stopped at `~42 deg` (below `45 deg` lock threshold)**: Grasping the hinged iron crossbar near the post restricted swing clearance. Replaced with `Q_AL_FIST` side-push sweep along the hinge arc (`0.05` to `1.42 rad`) + dwell check for `Held(0.12 s)`, reliably locking all North and East bays at `1.30–1.40 rad`.
5. **Light `0.65 kg` `timber_0` tipped `62 deg` onto `bay_0_backstop_c` in seeds 0, 3, 4, 6**: A `30 deg` hand pitch tilted the suspended timber panel `19 deg`, causing its foot to catch on top of `bay_0_backstop_c` (`y=+0.14, z=0.12`) upon release. Fixed by shifting `insert_panel` courtyard-ward to `local y = -0.065` with reduced hand pitch `16 deg` and `Q_AL_OPEN` release -> `136/136` stress-test trials passed with 0 failures.
6. **Upside-down default `wrist_cam` and `znear=0.03` clipping fingers at close range**: Visual inspection of early `wrist_cam` renders showed the stock `ur5e_allegro.xml` camera looked backward/upside-down and MuJoCo's `znear="0.03"` (`0.03 × extent 7.5 = 22.5 cm`) sliced through the Allegro fingers. Fixed by lowering `<map znear="0.004"/>` (`3.0 cm`) and placing `wrist_cam` cleanly on the dorsal wrist/palm side (`pos="-0.150 0.000 0.220"`, `fovy="62"`) so all 4 Allegro fingers and the panel handle render solid and right-side-up (`results/wrist.png`, `model_view.png`).

## Self-audit (10-question review per `skills/game2sim/references/review.md`)

Level 4 of 5. Pictures 4 of 5. Close to the game: 67% (7 lines kept, 2 changed, 3 missing).
Robots: (1) Franka Emika Panda (7-DOF arm + 2-finger parallel gripper on wheeled base, `tasks/7-days-to-die-horde-wall`, 80/80 trials played and passed); (2) Universal Robots UR5e + Wonik Allegro Right Hand (6-DOF arm + 16-DOF 4-finger dexterous hand on wheeled base, `tasks/7-days-to-die-horde-wall-ur5e-allegro`, 80/80 trials played and passed). A 3rd distinct robot model is queued next.
What is good: Both robots execute the exact same pure-contact multi-step perimeter fortification task under identical rules, seeds, and `120.0 s` Blood Moon deadline with zero welds or teleportation (`env/sim.py`). The dusk lighting, Poly Haven 1K textures, live HUD, and dorsal `wrist_cam` framing (`model_view.png`, `results/wrist.png`) come from one live MuJoCo 4.2.0 EGL renderer and clearly show all 4 Allegro fingers aligning over and physically gripping the timber panel handle (`closeup.png`, `robot2_work.png`).
What to change first:
1. Add a third distinct robot model (different arm/base model beyond Franka Panda and UR5e + Allegro) and run its full 80-trial verification (`references/robot.md`).
2. Improve *7 Days to Die* visual recognizability (Question 1): `scene.png` currently reads as a generic timber survival compound without the Blood Moon HUD; adding recognizable game landmarks (red blood-moon sky disc, voxel-framed upgrade blocks, exterior wooden log spikes, and workbench props) would make the game identifiable from pictures alone.
3. Replace primitive box/cylinder props (Question 8) and flat-colored high-vis handles/rack rails (minor Question 6 flaw) with sculpted mesh geometry for the reinforcement panels, iron latches, crates, and mobile rover chassis (`closeup.png`, `robot2_work.png`).

| Question | Yes or no | What shows it |
|---|---|---|
| 1. Would a player recognize it? | No | `scene.png`, `robot1_work.png`, and `robot2_work.png` show a dusk timber-palisade survival compound with a Forge Shed, which reads as a generic survival fort without the Day-7 22:00 Blood Moon title/HUD. Needs distinctive *7 Days to Die* landmarks (red blood-moon disc, log spikes, voxel-framed upgrade blocks) for a yes. |
| 2. Is it complete? | Yes | `win.mp4` (`0:00`–end) and `win_ur5e_allegro.mp4` (`0:00`–end, `88.18 s` sim) play one complete Day-7 `21:30–22:00` pre-horde fortification round from `0/5` bays to `5/5` `perimeter_sealed`, and `lose.mp4` plays through to `22:00` `blood_moon_deadline` timeout. |
| 3. Is everything there that matters? | Yes | 67% of the 12-line Day-7 pre-horde player checklist is present (`7` kept: 22:00 deadline, breached perimeter bays, timber vs. forged-steel trade-off, walled Forge Shed, 200 XP/bay reward, courtyard obstacle crates, dusk watchtower lighting; `2` changed: physical seating + latch throw replacing hammer click, visual exterior stakes; `3` missing: forge crafting wait timer, 22:00 zombie combat, stamina/tool durability), including both win and loss endings. |
| 4. Does the robot do the real work? | Yes | `robot1_work.png`, `robot2_work.png`, `closeup.png`, `win.mp4`, and `win_ur5e_allegro.mp4` show both robots navigating the entire courtyard, physically grasping and carrying `0.65–1.15 kg` panels via contact friction, seating them in recessed bay slots, and throwing hinged iron latches. |
| 5. Does it count like the game? | Yes | `env/rules.py` and the live HUD in `win.mp4`, `lose.mp4`, and `win_ur5e_allegro.mp4` display Day-7 `21:30–22:00` time remaining and Upgrade XP (`+100` seated, `+100` latched, `+200` seal bonus = `1200 XP` max; `lose.mp4` ends short of `1200 XP` at `22:00`). |
| 6. Are the materials real? | Yes | `scene.png` and `closeup.png` show 6 Poly Haven CC0 1K textures on all large surfaces (cracked concrete floor, weathered planks, rough wood framing, corrugated iron shed, forged steel, rusty iron). Small flaw: the amber panel handles, yellow staging rack rail, and rover bumpers use solid flat materials. |
| 7. Is the light real? | Yes | `scene.png`, `robot1_work.png`, and `robot2_work.png` show dusk Blood Moon directional sunlight casting soft shadows (`shadowsize="4096"`) supplemented by watchtower lanterns and Forge Shed hearth glow, keeping all bays, handles, and latches clearly legible. |
| 8. Are the shapes real? | No | While Franka Panda, UR5e, and Wonik Allegro use manufacturer CAD meshes (`robot1_work.png`, `robot2_work.png`), the reinforcement panels, crates, iron latches, and wheeled rover base are built from primitive boxes and cylinders (`closeup.png`). Needs sculpted meshes for props and rover base for a yes. |
| 9. Is the place finished? | Yes | `scene.png` shows an enclosed compound with perimeter palisade walls, watchtowers, partitioned Forge Shed with hearth & chimney, textured floor, staging racks, and crates. Small flaw: outside the outer palisade is a flat misty ground plane rather than hills or trees. |
| 10. Does the model see the same? | Yes | `model_view.png` and `results/wrist.png` are captured from the exact same live MuJoCo 4.2.0 EGL renderer as `win_ur5e_allegro.mp4`, and `wrist_cam` clearly shows all 4 Allegro fingers aligned directly over `timber_0`'s grasp handle. |

Faults found:
- Fewer than three robots of different models currently play the level (2 distinct models & hand types complete today: Franka Emika Panda + parallel gripper, and UR5e + Wonik Allegro 16-DOF dexterous hand; a 3rd model is queued next).
- Recognizability without title/HUD (Question 1) and primitive box/cylinder geometry for panels, latches, crates, and wheeled base (Question 8).
- Verified absent (zero occurrences): no welds/gluing/position resets during trials (`env/sim.py`); no Blender or alternate video renderer; recordings store full 20 Hz `qpos`/`qvel`/HUD state; seeds meaningfully vary bays, racks, crates, shed doorway (`1.90–2.34 m`), shed aisle (`1.49–1.76 m`), and start pose; all 3 wiki citations match `RULES.md`.

Missing in the table of `RULES.md`:
- The compact 6-row table in `RULES.md` omits three secondary pre-horde elements from the 12-line player checklist: (1) courtyard clutter/obstacle crates (kept), (2) dusk watchtower lighting & Forge hearth atmosphere (kept), and (3) exterior defensive wooden stakes (changed to non-colliding visuals) / forge crafting timers (missing).

Not shown, or not checked:
- None of the plans were played inside the commercial *7 Days to Die* client; no VLM/RL policy has been trained or benchmarked on the environment yet; a blind single-image recognition test by an independent human player has not been run yet.
