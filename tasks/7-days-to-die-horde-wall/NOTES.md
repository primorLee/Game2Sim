# Notes

Engineering log and robot measurements for `7-days-to-die-horde-wall`.

## The brief

- **Game & part**: *7 Days to Die* (`7-days-to-die`), Day-7 Blood Moon pre-horde perimeter fortification (`21:30`–`22:00`).
- **Ability**: `Time pressure` (`tested_rule = "blood_moon_deadline"`).
- **Goal**: Reinforce all 5 breached perimeter wall bays (`bay_0..4`) around the survivor outpost courtyard by physically seating a reinforcement panel in each recessed bay slot (`+100 XP`) and swinging each bay's hinged iron locking crossbar past `45 deg` (`+100 XP`) before 22:00 (`+200 XP` completion bonus = `1200 XP` max; 11 scored sub-goals per winning trial, 4 distinct physical action types).
- **Robot**: 1 real Franka Emika Panda 7-DOF manipulator (`google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0) mounted on a `0.50 m × 0.50 m` planar wheeled rover base in MuJoCo 4.2.0 (CPU-runnable).
- **Single tested decision**: Choosing fast, adequate **Reinforced Timber** panels (`0.65 kg`) from the Near Timber Staging Rack (`win`) vs. over-engineering with heavy **Forged-Steel** armor plates (`1.15 kg`) from the rear West Forge Shed (`lose`). Both plans call identical low-level skills (`drive_to`, `grasp_panel`, `insert_panel`, `throw_latch`).
- **Shortcut**: `skip_bay_latches` seats all 5 near timber panels in ~80 s without throwing the 5 iron locking latches (`bay_left_unlatched`), failing with `500 XP` when `bay_latch_enforcement` is ON and winning ~10 s faster than `win` when `bay_latch_enforcement` is OFF.
- **Left out**: Zombie combat, firearms, crafting menus, stamina/hunger, multi-story roof collapse.

## Measurements of the robot

Measured directly in MuJoCo 4.2.0 on the bundled Franka Emika Panda (`env/panda/panda.xml`, base pedestal at `z = 0.24 m`):

| Measure | Value | Compared with |
|---|---|---|
| Horizontal reach (`r_max`) | `0.792 m` from base center | Stand distances `0.54 m` (panels & bay slots) and `0.51 m` (latch lug) — safely inside 68% of reach |
| Vertical end-effector range (`hand_z`) | `[-0.192, 1.124] m` above floor | Panel handle height `0.415 m`, carry clearance `0.64 m`, latch pivot `0.44 m` / tip `0.72 m` — all mid-workspace |
| Parallel gripper gap (`grip_gap`) | `[0.000, 0.080] m` (`ctrlrange 0..0.04` per finger) | Panel grasp handle width `0.036 m`, latch lug width `0.032 m` — `> 22 mm` finger clearance each side |
| Arm joint torque limits | `±87 Nm` (joints 1–4), `±12 Nm` (joints 5–7) | Wrist torque checked under `1.15 kg` steel carry/insertion; Cartesian 7-step descent keeps wrist pitch strictly vertical within `±12 Nm` |
| Gripper closing force (`actuator8`) | `±100 N` split tendon (`50 N/finger`, friction `2.0`) | Real Franka Hand continuous `70 N` / max `140 N`; friction grip capacity `~200 N` (`~18×` safety factor over `1.15 kg` steel weight `11.3 N`) |
| Payload rating vs. panel mass | `3.0 kg` Panda payload vs. `0.65 kg` timber / `1.15 kg` steel | `2.6×`–`4.6×` payload margin; zero gluing or weld constraints |
| Mobile base footprint & speed | `0.50 m × 0.50 m` (`r = 0.36 m`), `1.10 m/s` unloaded / `0.85 m/s` loaded | Loaded clearance `0.52 m`; Forge Shed doorway `1.90–2.34 m`, shed aisle `1.49–1.76 m` (`> 2.8×` loaded envelope) |

## Dev-seed timing calibration (`seeds 0..7`, excluded from reported table)

Measured with `blood_moon_deadline` disabled on dev seeds `0..7` (24/24 trials completed with 0 prohibited events):

- `win` (Near Timber + latches): `88.77 s` min, `90.91 s` median, `93.16 s` max (`~3.8 s` wall time/trial on 1 CPU core).
- `lose_rule_off` (Far Forged Steel + latches): `182.73 s` min, `190.11 s` median, `200.61 s` max (`~7.5 s` wall time/trial on 1 CPU core).
- `shortcut_off` (`bay_latch_enforcement` off): `77.93 s` min, `80.22 s` median, `83.21 s` max (`~10.5 s` faster than `win` on every seed).
- Chosen deadline: `blood_moon_deadline_s = 120.0 s` ($\lambda = 1.60$ × `75.0 s` in-game 21:30–22:00 window) sits `+26.84 s` above slowest `win` and `-62.73 s` below fastest `lose_rule_off`. `safety_timeout_s = 260.0 s` sits `+59.39 s` above slowest `lose_rule_off`.

## Done

- Pure-stdlib `env/{rules,detect,layout,trial,agent}.py` and `policies/plans.py` verified under `python3 -S -m unittest discover -s tests -t .` (34 unit tests, 3 simulator tests skipped without `mujoco`; all 34/34 pass with `mujoco`).
- `scan_layouts.py --seeds 0-215`: 216/216 layouts pass with 0 problems (`win_way_m` 26.47–33.34 m, `lose_way_m` 101.16–127.80 m, `way_ratio` 3.31–4.42×).
- Pure-physics MuJoCo 4.2.0 scene with real Franka Emika Panda + 6 Poly Haven CC0 1K textures visually verified via `results/preview.png` and `results/wrist.png`.
- Full 80-trial verification (64 declared trials on seeds `100..115` + 16 held-out unseen `win` trials on seeds `200..215`), deterministic replay check, and 720p PiP videos + 20 Hz recordings generated.

## Open

- No open engineering defects. Original-game playtesting, VLM/RL policy benchmarking, and real-hardware deployment remain untested (documented in `README.md`).

## Failed, and why

1. **Seed 4 `overlap_at_start` & seed 176 `bay_unreachable`**: Initial central obstacle crate overlapped the timber rack exclusion margin on some seeds. Fixed by placing `crate_nw` in the open NW courtyard quadrant (`x ∈ [-1.42, -1.18]`, `y ∈ [1.50, 1.72]`) and expanding `faults()` to verify all 216 seeds.
2. **Carried panel snagged `bay_1_post_l_c` during diagonal approach (`t = 12 s`)**: Approaching `bay["stand"]` diagonally while rotating swung the `0.36 m` panel into the left bay post. Fixed by adding a squared-up `pre_stand` staging pose (`1.04 m` in front of each bay) and a `0.32 m` straight back-out after `grasp_panel`.
3. **Hinged iron latch missed (`err = 0.0757 m`)**: Placing the latch pivot only `7.5 cm` in front of the right bay post physically blocked the Panda hand body. Fixed by moving `BAY_LATCH_LOCAL` to `(0.31, -0.22, 0.44)` (`13 cm` clear of the post) and setting `latch_stand` to `(0.23, -0.72)`.
4. **Gripper closed `2.9 cm` above `timber_0` handle (`grip_z = 0.444 m` vs `handle_z = 0.415 m`)**: A `0.28 s` descent lagged behind damped Panda joint tracking. Fixed by increasing descent duration to `0.36 s` with a `0.06 s` settle pause and raising handle collision half-height to `0.022 m`.
5. **Heavy `1.15 kg` Forged-Steel plate slipped & triggered `panel_thrown` (`2.35 m/s`) during bay insertion**: Two distinct causes measured in MuJoCo traces: (a) `outer_n_c`/`outer_e_c` walls collided with `steel_2_foot_c` behind the bay backstop; fixed by offsetting outer containment walls `+0.12 m` outward; (b) `Q_CARRY` differed from `q_above` by `+0.406 rad` on `joint6`, saturating Panda's real `±12 Nm` wrist torque limit while `±87 Nm` shoulder/elbow joints surged ahead. Fixed by aligning `Q_CARRY` to `[0.0, -0.14, 0.0, -1.96, 0.0, 1.82, -0.785]` and replacing the single joint jump in `insert_panel` with a 7-step Cartesian IK descent.
6. **Dev seeds 1 & 5 `crate_nw` snag on `bay_0` (`t = 12.08 s`) and dev seeds 1 & 7 `bay_0_latch_bar_c` clip (`t = 22.73 s`)**: `crate_nw` at `y = 2.18` left only `0.255 m` below `bay_0["pre_stand"]` (`y = 2.68`), causing loaded A* to fall back to a straight line; and driving full speed through the `y = 2.70` corner overshot `+0.21 m` into `bay_0`'s latch. Fixed by moving `crate_nw` to `y ∈ [1.50, 1.72]`, raising `ROBOT_CLEARANCE_LOADED` to `0.52 m` + `BAY_PRE_STAND_DIST` to `1.04 m`, adding corner deceleration in `drive_to`, and adding `test_fault_injection_pre_stand_loaded_clearance` in `tests/test_layout.py` so `faults()` catches the regression automatically.
7. **Overexposed Forge Shed walls & harsh floor spotlight ring in early preview renders**: `texrepeat="9 8"` with `texuniform="true"` smeared concrete tiles into flat brown, `cutoff="45"` created a sharp circular ring on the floor, and summed light intensities clipped galvanized steel to white. Fixed by tuning `texuniform` scales (`0.45`–`1.40`), lowering ambient/diffuse intensities for authentic dusk contrast, setting `<statistic extent="7.5"/>` + `shadowclip="1.2"`, and adding structural iron ribs on the Forge Shed walls.

## Self-audit (10-question review per `skills/game2sim/references/review.md`)

Level 4 of 5. Pictures 4 of 5. Close to the game: 67% (7 lines kept, 2 changed, 3 missing).
Robots: (1) Franka Emika Panda (7-DOF arm + 2-finger parallel gripper on wheeled base, `tasks/7-days-to-die-horde-wall`, 80/80 trials played and passed); (2) Universal Robots UR5e + Wonik Allegro Right Hand (6-DOF arm + 16-DOF 4-finger dexterous hand on wheeled base, `tasks/7-days-to-die-horde-wall-ur5e-allegro`, 80/80 trials played and passed). A 3rd distinct robot model is queued next.
What is good: Both robots complete the exact same multi-step perimeter fortification loop under identical rules, seeds, and `120.0 s` Blood Moon deadline using pure MuJoCo contact physics with zero welds or teleportation. All model cameras, stills, and videos share one live MuJoCo 4.2.0 EGL renderer with Poly Haven 1K textures, dusk watchtower lighting, and clear wrist-camera visibility of the grasp target (`model_view.png`, `results/wrist.png`).
What to change first:
1. Add a third distinct robot model beyond Franka Panda and UR5e + Allegro (`references/robot.md`).
2. Improve *7 Days to Die* visual recognizability without the HUD (Question 1): add a red blood-moon sky disc, voxel-framed upgrade blocks, exterior wooden log spikes, and workbench landmarks so players identify the game from pictures alone (`scene.png`).
3. Replace primitive box/cylinder props (Question 8) and flat-colored high-vis handles/rack rails (minor Question 6 flaw) with sculpted meshes for reinforcement panels, hinges, crates, and the mobile rover chassis (`closeup.png`, `robot1_work.png`).

| Question | Yes or no | What shows it |
|---|---|---|
| 1. Would a player recognize it? | No | `scene.png`, `robot1_work.png`, and `robot2_work.png` depict a dusk timber survival fort with a Forge Shed, which reads as a generic survival compound without the Day-7 22:00 Blood Moon title/HUD. Needs distinctive *7 Days to Die* props for a yes. |
| 2. Is it complete? | Yes | `win.mp4` (`0:00`–end) and `win_ur5e_allegro.mp4` (`0:00`–end) play one full Day-7 `21:30–22:00` pre-horde fortification round from `0/5` bays to `5/5` `perimeter_sealed`, and `lose.mp4` plays through to `22:00` `blood_moon_deadline` timeout. |
| 3. Is everything there that matters? | Yes | 67% of the 12-line Day-7 pre-horde player checklist is present (`7` kept, `2` changed, `3` missing), including both win (`perimeter_sealed`) and loss (`blood_moon_deadline`) conditions. |
| 4. Does the robot do the real work? | Yes | `robot1_work.png`, `robot2_work.png`, `closeup.png`, `win.mp4`, and `win_ur5e_allegro.mp4` show both robots navigating the courtyard, physically grasping and seating `0.65–1.15 kg` panels via contact friction, and throwing hinged iron latches. |
| 5. Does it count like the game? | Yes | `env/rules.py` and the live HUD in `win.mp4`, `lose.mp4`, and `win_ur5e_allegro.mp4` show Day-7 `21:30–22:00` remaining time and Upgrade XP (`+100` seated, `+100` latched, `+200` seal bonus = `1200 XP` max). |
| 6. Are the materials real? | Yes | `scene.png`, `robot1_work.png`, and `closeup.png` show 6 Poly Haven CC0 1K textures on all large surfaces. Small flaw: panel handles, yellow rack top rail, and rover bumpers use flat solid materials. |
| 7. Is the light real? | Yes | `scene.png` and `robot1_work.png` show warm Blood Moon dusk directional sunlight with soft shadows (`shadowsize="4096"`), watchtower lanterns, and Forge Shed hearth glow; all bays and latches are clearly visible. |
| 8. Are the shapes real? | No | Manufacturer CAD meshes are used for Franka Panda, UR5e, and Wonik Allegro, but reinforcement panels, latches, crates, and rover base are primitive boxes and cylinders (`closeup.png`, `robot1_work.png`). Needs sculpted prop meshes for a yes. |
| 9. Is the place finished? | Yes | `scene.png` shows an enclosed perimeter compound with walls, watchtowers, partitioned Forge Shed with hearth & chimney, textured floor, racks, and crates. Small flaw: outer terrain beyond the palisade is a flat misty plane. |
| 10. Does the model see the same? | Yes | `model_view.png`, `results/wrist.png`, and `tasks/7-days-to-die-horde-wall-ur5e-allegro/results/wrist.png` come from the exact same live MuJoCo 4.2.0 EGL renderer as the videos, clearly showing the gripper/fingers aligned with the target. |

Faults found:
- Fewer than three distinct robot models currently play the level (2 models complete: Franka Emika Panda + parallel gripper, and UR5e + Wonik Allegro 16-DOF dexterous hand; a 3rd model is queued next).
- Recognizability without title/HUD (Question 1) and primitive box/cylinder geometry for panels, latches, crates, and rover base (Question 8).
- Verified absent: zero welds/gluing/position resets; no Blender or alternate video renderer; full 20 Hz state recordings; meaningful layout variation across seeds; all wiki sources verified.

Missing in the table of `RULES.md`:
- Courtyard obstacle crates (kept), dusk watchtower/forge lighting (kept), exterior visual stakes (changed), and forge crafting wait timers (missing) are not broken out as separate rows in the compact 6-row table in `RULES.md`.

Not shown, or not checked:
- No runs inside the commercial *7 Days to Die* client; no VLM/RL policy evaluation; no blind human player recognition test yet.
