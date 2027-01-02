# Notes

Work log and self-audit for `deep-rock-galactic-aquarq-extraction-ur5e-allegro` (*Deep Rock Galactic* — Point Extraction, Wheeled Universal Robots UR5e + Wonik Allegro 16-DOF Dexterous Hand).

Sibling robot folders in the same PR:
- Robot 1: [`deep-rock-galactic-aquarq-extraction`](../deep-rock-galactic-aquarq-extraction/) (Wheeled Franka Emika Panda + 2-finger parallel gripper)
- Robot 3: [`deep-rock-galactic-aquarq-extraction-tidybot`](../deep-rock-galactic-aquarq-extraction-tidybot/) (Stanford TidyBot: holonomic mobile base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 2-finger gripper)

All three folders share byte-for-byte identical cavern layouts (`env/layout.py`), game rules (`env/rules.py`), physical detectors (`env/detect.py`), seed lists (`100..115` declared, `200..215` unseen), and high-level plans (`policies/plans.py`); only the robot MJCF, kinematics, and contact grasp change.

## Empty-scene robot measurements (UR5e + Wonik Allegro Right Hand)

Measured directly in MuJoCo 4.2.0 before integrating into the cavern scene:
- **Arm**: Universal Robots UR5e 6-DOF industrial arm (`google-deepmind/mujoco_menagerie@75baad4273c9baa79bbafd158a96098831a96b3a`, BSD-3-Clause), reach `0.85 m`, payload `5.0 kg`, joint torque limits `±150 Nm` (shoulder/elbow) and `±28 Nm` (wrists), mounted on the identical `0.50 × 0.50 m` planar Clearpath Ridgeback-class wheeled rover (`arm_mount` at `0.08, 0, 0.28 m`, pedestal at `0.08, 0, 0.25 m`).
- **Hand**: Wonik Allegro 16-DOF 4-finger dexterous right hand (`google-deepmind/mujoco_menagerie@75baad4273c9baa79bbafd158a96098831a96b3a`, BSD-3-Clause), `±1.1 Nm` finger joint torque limits (`kp = 6.0`), measured `204 mm` open tip-to-tip aperture (`Q_AL_OPEN`) down to `8.6 mm` closed pinch (`Q_AL_CLOSE`), bilateral contact pinch on the `36 mm` Aquarq neck (`thumb_con >= 1` and `finger_con >= 1`, measured `thumb_con = 2, finger_con = 2` on real 0.85 kg crystal lift with zero weld constraints, zero gluing, and zero teleportation).
- **Compact carry posture**: `Q_HOME = [2.282, -2.091, 2.537, 2.696, -0.711, 1.571]` and `Q_CARRY = [2.282, -2.148, 2.449, 2.840, -0.711, 1.571]` hold `grip_site` at robot-base `[0.44, 0.0, 0.68..0.72]` with `ncon = 0` self-contacts (more compact than Panda's `[0.53, 0.0, 0.69]`), allowing clean outer-pillar clearances across all 216 scanned seeds.
- **Distinct physical actions**: **3 non-grasp/place action kinds** (`driving` wheeled rover & pillar-cover timing, `pulling/extracting` Aquarq crystals vertically free of recessed basalt sockets, and `pressing` the spring-loaded red Minehead Launch Button past 22 mm) plus `grasping` (4-finger bilateral friction pinch) and `placing/depositing` (lifting over the 0.36 m steel hopper collar and releasing).

## Failed and why (UR5e + Allegro integration)

1. **Hand-down orientation reflection (`det = -1`) twisted fingers during IK**:
   - *Cause*: Initial `_hand_down_mat` row `[0, -1, 0]` formed an improper rotation (`det = -1`), causing damped-least-squares IK to twist the 3 fingers unevenly in Z.
   - *Fix*: Corrected row 1 to `[0, 1, 0]` (`det = +1`, proper SO(3) rotation with palm `+X` pointing world `-Z`). All 9 canonical cavern poses solve to `< 0.0001 m` with `ncon = 0`.
2. **Initial Launch Button press stopped at `0.010–0.014 m` on `lose_rule_off` seeds `106, 113`**:
   - *Cause*: Contact inspection revealed `wrist_2_link <-> world` collision (`dist = -0.0039 m`) against the Minehead console bezel/hull when approaching at `dyaw = 0 deg`, pushing the arm upward as deeper targets were commanded.
   - *Fix*: Rotated wrist yaw by `-90 deg` (`R_push = _hand_down_mat(stand_yaw - pi/2)`) so `wrist_2_link` sits completely clear in open air South/West of the Minehead hull, and tightened `tol_m = 0.020`. Verified `0.0421 m` depression depth (`nearly 2×` the `0.022 m` threshold) and `16/16` `minehead_launched` on `lose_rule_off`.
3. **Initial `deposit_aquarq` at `p_seat_z = 0.455` pinched `aquarq_4` against `chute_4` wall/floor and triggered false `aquarq_thrown` on 4/16 `win` seeds (`101, 109, 110, 112`) and 2/16 unseen seeds (`204, 215`)**:
   - *Cause*: In the 4-finger grip, `gp_z - aq_z = 0.277 m`, so commanding `gp_z = 0.455` pushed the crystal bottom (`z = 0.028 m`) into the `0.10 m` steel hopper floor and deflected the compliant fingers sideways until the crystal snapped free at `1.13–1.20 m/s`. A follow-up pass measuring `aq_xy - gp_xy` before rotating out of `Q_CARRY` still shifted `aquarq_3` into `chute_4` on seeds `102, 104`.
   - *Fix*: First lift vertically into `R_dep` orientation (`p_high`), THEN measure `off_xy = clip(aq_xy - gp_xy, -0.045, 0.045)` in vertical `R_dep` frame, and lower cleanly to `p_seat_z = 0.51 m` (`~1.5 cm` above hopper floor). Jumped `win` to **16/16** declared (`100..115`) and **16/16** unseen (`200..215`) with **0 prohibited events**!
4. **Initial `hurl_aquarq` flipped crystals upside-down (`0.49 m/s`) and one throw on seed `108` fell just under `1.05 m/s`**:
   - *Cause*: With `wrist_3 = +1.571`, the 3 fingers sat in front of the crystal blocking forward release; uncompensated wrist pitch tumbled the crystal past `z = 0.38 m`; at `n_whip = 20`, `1/80` crystals released at `~1.03 m/s`.
   - *Fix*: Rotated `wrist_3 = -1.571` so the 3 fingers cradle from behind, compensated `wrist_1 = pi - (lift + elbow)` to keep the crystal upright in flight, used `pan = 3.28` with smooth `0.65 s` wind-up and `n_whip = 18` releasing at step `11`. All `16/16` `shortcut` trials cleanly trigger `aquarq_thrown` and score `0 XP`, while `--off aquarq_thrown` lands hurled crystals over the `0.36 m` steel hopper collar and scores `75 XP` (`54.0` benchmark) on seed `100` (and `100 XP` / `4/5` on dev seed `0`).

## Shortcut rule-off verification (`--off aquarq_thrown`)

Verified explicitly with `run_trials.py` on commit `384a35b`:
- Command: `python skills/game2sim/scripts/run_trials.py tasks/deep-rock-galactic-aquarq-extraction-ur5e-allegro --try hurl_aquarq_from_afar --off aquarq_thrown --seeds 100`
- Result: physically hurls Aquarqs over the `0.36 m` raised steel collar into the hopper basin and scores `75.0 XP` (`benchmark_score = 54.0`, `3/5` landed cleanly inside the hopper without entering the bay) when `aquarq_thrown` is disabled, vs. `0.0 XP` (`completed = False`, `aquarq_thrown` × 5) when the guard is active — proving Check 3 is a real physics guard.

## Ten-question self-audit (`skills/game2sim/references/review.md`)

Level 4 of 5. Pictures 4 of 5. Close to the game: 57% (7 lines kept, 2 changed, 5 missing).
Robots:
- Robot 1: Franka Emika Panda (7-DOF arm, wheeled base, 2-finger parallel gripper) — played all 80 trials (64 declared `100..115` + 16 unseen `200..215`), 3/3 checks PASS.
- Robot 2: Universal Robots UR5e + Wonik Allegro Right Hand (6-DOF arm, wheeled base, 16-DOF 4-finger dexterous hand) — played all 80 trials (64 declared `100..115` + 16 unseen `200..215`), 3/3 checks PASS.
- Robot 3: Stanford TidyBot (native holonomic mobile base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 2-finger parallel gripper) — played all 80 trials (64 declared `100..115` + 16 unseen `200..215`), 3/3 checks PASS.

What is good: All three distinct robots (covering both parallel-gripper and 16-DOF 4-finger dexterous hand types) play the exact same procedural Hoxxes IV cavern, rules, seeds, and scoring under 100% pure MuJoCo contact physics (zero welds, zero gluing, zero teleportation), with bilateral 4-finger contact clearly visible in `closeup.png`. All stills, policy cameras, and trial videos come from the same live MuJoCo 4.2.0 EGL renderer, and all 80 trials per robot (240 total) pass deterministically with full 20 Hz state recordings.

What to change first:
1. Replace the primitive-geometry Glyphid Praetorian body, crimson cavern crystals, and stepped rectangular cavern walls with sculpted low-poly organic meshes so players immediately recognize *Deep Rock Galactic* Point Extraction from stills alone (Question 1 and Question 8 in `scene.png`).
2. Add subtle cavern ceiling/upper rock rim texture illumination so upper perimeter walls do not fall off into near-black darkness (`scene.png`).
3. Evaluate a learned or VLM agent through `env/agent.py` to complement the deterministic verification plans.

| Question | Yes or no | What shows it |
|---|---|---|
| 1. Would a player recognize it? | No | `scene.png` and `robot2_work.png` show the central Minehead silo, 5-slot hopper, red Launch Button, glowing cyan Aquarqs in rock sockets, and green-abdomen Praetorian, but stepped rectangular cave walls and primitive bug geometry mean a cold viewer without the title would likely guess a generic sci-fi mining cave rather than naming *Deep Rock Galactic* Point Extraction directly. Sculpted cave walls and an authentic Praetorian carapace mesh are needed for a yes. |
| 2. Is it complete? | Yes | `win_ur5e_allegro.mp4` (`0 s` to `247.5 s`) and Robot 1 `win.mp4` (`0 s` to `255.1 s`) play one whole Point Extraction round from start cove through extracting all 5 Aquarqs, depositing into the Minehead chutes, and launching the Minehead via the armed red button. |
| 3. Is everything there that matters? | Yes | 7 kept + 2 changed + 5 missing = `8.0 / 14 = 57%` (`>= 50%`) of core single-player Point Extraction mechanics (Aquarq sockets, 25% carry speed penalty, Minehead deposit `+25 XP`, Launch Button finale, patrolling Praetorian threat, rock cover, dark floodlit cavern); combat, Bosco, swarms, voxel digging, and drop-pod escape are explicitly left out (`RULES.md` lines 25-32). |
| 4. Does the robot do the real work? | Yes | `closeup.png`, `robot1_work.png`, `robot2_work.png`, and `win_ur5e_allegro.mp4` show both wheeled robots driving across the full cavern around cover, bilaterally gripping every 36 mm Aquarq neck by real contact (`env/sim.py` lines 515-527), pulling free of pockets, lifting over the 0.36 m steel collar, and depressing the spring-loaded Launch Button past 22 mm. |
| 5. Does it count like the game? | Yes | `+25 XP` per deposited Aquarq (`0..125 XP`), `0 XP` on thrown/shoved crystals, immediate loss on Praetorian intercept (`lose.mp4` at `t ~ 22–25 s`), shown live in the HUD bar and Minehead chute LEDs in both `win_ur5e_allegro.mp4` and `lose.mp4`. |
| 6. Are the materials real? | Yes | `scene.png`, `robot1_work.png`, and `robot2_work.png` show 5 Poly Haven CC0 1K textures (`env/textures/*.jpg`) across cavern floor, walls, basalt pillars, pockets, Minehead hull, rusty hopper, and corrugated silo; minor flaw: smaller accent geoms (Aquarqs, Launch Button, Praetorian carapace) use solid shaded colors. |
| 7. Is the light real? | Yes | `scene.png` and `closeup.png` are lit by overhead cavern shafts, twin Minehead floodlights, and Praetorian/Aquarq bioluminescence with soft shadow gradients and clear visibility of all manipulated objects; minor flaw: outer wall tops fade near black. |
| 8. Are the shapes real? | No | While both robots use real `mujoco_menagerie` CAD meshes (`closeup.png`, `robot1_work.png`, `robot2_work.png`), the Glyphid Praetorian, crimson crystals, and stepped outer cavern walls in `scene.png` are assembled from primitive boxes, capsules, and ellipsoids rather than organic meshes. |
| 9. Is the place finished? | Yes | `scene.png`, `robot1_work.png`, and `robot2_work.png` show an enclosed volcanic cavern floor, perimeter walls, four basalt cover pillars, five mineral pockets, central Minehead rig, and crimson crystal props with nothing floating in empty space. |
| 10. Does the model see the same? | Yes | `model_view.png` and `results/wrist.png` are captured from the exact same live MuJoCo 4.2.0 EGL renderer (`mujoco.Renderer`) as all videos, and `wrist_cam` clearly frames the glowing cyan Aquarq crystal in its basalt rock socket directly below the open hand before grasping. |

Faults found:
- Primitive shapes on the Glyphid Praetorian and stepped cavern walls (Question 1 and Question 8 above).
- Checked and confirmed ABSENT: three distinct robot models complete (`Franka Emika Panda`, `UR5e + Wonik Allegro`, `Stanford TidyBot` with Kinova Gen3 + Robotiq 2F-85), two differing hand types (`gripper` vs `dexterous`), no floating/unnamed robots, no welds/gluing/teleportation (`env/sim.py` uses pure MuJoCo bilateral contact), no hidden-only scoring (all XP, count, launch status, and Praetorian pose are visible to the model), no unsimulated soft bodies (all game objects are rigid rock/metal/crystal), no Blender or mismatched renderer (single live MuJoCo EGL renderer everywhere), grasping/placing are NOT counted toward the 3 non-grasp/place action kinds (`driving`, `pulling/extracting`, `pressing`), seeds vary Minehead/pillars/pockets/patrol radius/direction by meters (`scan_layouts.py`), trials match the latest commit (`check_task.py --strict`), recordings store full 20 Hz `qpos`/`qvel` frames (not event-only), and every DRG Wiki rule source matches `RULES.md`.

Missing in the table of `RULES.md`:
- `RULES.md` summarizes mechanics in 6 compact rows (`3 kept, 2 changed, 1 left out`), grouping several left-out mechanics (firearms, Bosco, turrets, waves, voxel destruction, drop-pod escape) into one row rather than listing each on its own line; expanding those into individual lines matches the 14-item audit breakdown (`7 kept, 2 changed, 5 missing`).

Not shown, or not checked:
- Playing `patrol_aware_extract` or `direct_extract` inside the commercial *Deep Rock Galactic* game client was not run (all trials are simulation-only).
- Training or evaluating a learned VLM/RL policy on `env/agent.py` was not run.
