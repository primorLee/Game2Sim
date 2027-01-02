# Notes

Work log and self-audit for `deep-rock-galactic-aquarq-extraction-tidybot` (*Deep Rock Galactic* — Point Extraction, Stanford TidyBot: native holonomic mobile base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 2-finger parallel gripper).

Sibling robot folders in the same PR:
- Robot 1: [`deep-rock-galactic-aquarq-extraction`](../deep-rock-galactic-aquarq-extraction/) (Wheeled Franka Emika Panda + 2-finger parallel gripper)
- Robot 2: [`deep-rock-galactic-aquarq-extraction-ur5e-allegro`](../deep-rock-galactic-aquarq-extraction-ur5e-allegro/) (Wheeled Universal Robots UR5e + Wonik Allegro 16-DOF 4-finger dexterous hand)

All three folders share byte-for-byte identical cavern layouts (`env/layout.py`), game rules (`env/rules.py`), physical detectors (`env/detect.py`), seed lists (`100..115` declared, `200..215` unseen), and high-level plans (`policies/plans.py`); only the robot MJCF, kinematics, and contact grasp change.

## Empty-scene robot measurements (Stanford TidyBot)

Measured directly in MuJoCo 4.2.0 before and during cavern integration:
- **Robot model**: Stanford TidyBot (`stanford_tidybot`, `google-deepmind/mujoco_menagerie@75baad4273c9baa79bbafd158a96098831a96b3a`, MIT License) — native holonomic mobile base (`0.568 m × 0.568 m` footprint, bumper half-width `0.284 m`, mounted flush at world `z = 0.0`) + **Kinova Gen3 7-DOF arm** (`0.90 m` reach; continuous joints `tb_joint_{1,3,5,7}` unwrapped to the shortest `2π` branch, limited joints `tb_joint_{2,4,6}`; IK solved with `mujoco.mj_fwdPosition`) + **Robotiq 2F-85 2-finger parallel gripper** (`tb_fingers_actuator`, 4-bar linkage with `tb_split` tendon and equality constraints).
- **Gripper aperture & payload**: `83.8 mm` open inner silicone pad gap (`GRIP_OPEN = 0`) down to `6.3 mm` closed (`GRIP_CLOSE = 255`, actuator `forcerange = ±20` -> ~80–110 N real grip force, squarely inside the Robotiq 2F-85 20–235 N datasheet spec; silicone pad friction `1.1–1.2`). Empty-scene verified with `1.5 kg` cube lift & `1.3 m` carry at `~1.1 m/s` (`contacts L=2, R=4`, zero welds); cavern Aquarq crystals (`0.85 kg`, `36 mm` neck) register as held only on real bilateral contact (`tb_left_pad` AND `tb_right_pad`), zero welds, zero gluing, zero teleportation.
- **Compact top-down posture**: `Q_HOME = [0.0, 0.3537, pi, -1.1659, 0.0, -1.6219, 0.0]` (`grip_site` at `[0.46, 0.0, 0.72]`, `ncon = 0`) and `Q_CARRY = [0.0, 0.3132, pi, -1.0953, 0.0, -1.7331, 0.0]` (`grip_site` at `[0.44, 0.0, 0.76]`, `ncon = 0`) keep the Kinova Gen3 arm on one smooth elbow-up / wrist-down kinematic branch (`0.14–1.33 mm` IK error across all pocket, chute, and Launch Button targets) while hanging carried Aquarq crystals vertically compact inside the turning footprint.
- **Simulation speed**: `~9.3 ms / 1,000 steps` empty-scene on 1 CPU core (`~10–14 s` wall time per 250 s cavern `win` trial on 1 CPU core).
- **Distinct physical actions**: **3 non-grasp/place action kinds** (`driving` the holonomic mobile base around cover, `pulling/extracting` each Aquarq vertically free of its recessed basalt socket, and `pressing` the spring-loaded red Minehead Launch Button past `22 mm`) plus `grasping` (bilateral Robotiq 2F-85 silicone pad friction) and `placing/depositing` (lifting over the `0.36 m` steel collar and releasing into the chute).

## Failed and why (Stanford TidyBot integration)

1. **Default horizontal `Q_HOME` caused `66.7 mm` IK error at high chute clearance (`z = 0.80 m`)**:
   - *Cause*: Starting damped-least-squares IK from the horizontal-forward guide posture (`tb_joint_6 = +0.96`) collided with the `tb_joint_6` limit (`±2.09 rad`), AND at `x = 0.66 m` standoff from Kinova Gen3's `z = 0.620 m` shoulder pivot, the `0.734 m` upper+forearm span limits straight-down `grip_site` height to `z = 0.675 m`.
   - *Fix*: Solved a clean elbow-up / wrist-down top-down `Q_HOME` (`[0.46, 0, 0.72]`, `tb_joint_6 = -1.622`) and `Q_CARRY` (`[0.44, 0, 0.76]`), and positioned TidyBot at `y = hcy - 0.56 m` (`9.6 cm` bumper clearance from the hopper front wall) for deposits and `y = by - 0.58 m` for the Launch Button. All canonical cavern targets solved to `0.14–1.33 mm` with `>11 cm` crystal clearance over the `0.36 m` steel lip.
2. **Shallow top-corner crystal neck grasp caused drops on 6/16 `lose_rule_off` seeds (`102, 105, 107, 111, 114, 115`) and 1/16 unseen `win` seed (`205`)**:
   - *Cause*: Because `tb_small_actuator` (`kp = 500, kv = 50`, `0.10 s` time constant on `tb_joint_{5,6,7}`) lagged slightly at the end of a `0.28 s` `q_pre` move, the gripper descended with `~3–5 cm` XY lag and `tb_left_pad1` grazed the top rim (`z = 0.346 m`) of the `36 mm` Aquarq neck (`gap = 46.8 mm` instead of `35.8 mm`), pinching only the top corner with `pad1` alone.
   - *Fix*: Added a `0.06 s` settle dwell above the crystal (`q_pre`, `0.36 s` + `0.06 s`) before descending straight vertically to `handle_p + [0, 0, -0.018]` (`0.36 s` + `0.06 s` settle) so both `tb_pad_box1` and `tb_pad_box2` clamp flush across the flat `36 mm` vertical faces (`35.8 mm` gap). Jumped all 7 previously failing seeds immediately to `125 XP / 100.0` (`minehead_launched`).
3. **Initial `hurl_aquarq` (`j2 = 0.92, j4 = -0.25, release k >= 10`) overshot the hopper at `4.07 m/s` (`1/5` landed with `--off aquarq_thrown`)**:
   - *Cause*: Excess forward whip velocity bounced crystals off the Minehead back wall out of the hopper basin.
   - *Fix*: Tuned `q_whip` to `tb_joint_2 = 0.72, tb_joint_4 = -0.45`, releasing at `k >= 11` (`~3.15 m/s` ballistic arc): `16/16` `shortcut` trials cleanly trigger `aquarq_thrown` (`0 XP`), while `--off aquarq_thrown` physically lands hurled crystals over the `0.36 m` collar into the hopper (`50 XP` / `2/5` on seed `100`, `100 XP` / `4/5` on dev seed `0`).
4. **Exposed mid-corridor wait on `win` seed `113` (`glyphid_spotted` at `2.223 m`)**:
   - *Cause*: After the grasp-settle timing shift, `patrol_aware_extract` paused at the unshielded `(-4.08, 0.00)` mid-corridor waypoint between the SW and NW basalt pillars while waiting for the next segment (`(-4.08, +2.05)`), grazing the outer `2.25 m` cone rim by `2.7 cm`.
   - *Fix*: Omitted the unshielded `(±4.08, 0.00)` intermediate stop in `_outer_waypoints_for_alcove` when `aquarq_4` occupies that side so the robot checks and traverses the entire `(±4.08, -2.05) -> (±4.08, +2.05)` pillar-to-pillar dash from behind pillar cover without pausing in the exposed gap. Jumped `win` to **16/16** declared (`100..115`) and **16/16** unseen (`200..215`).

## Shortcut rule-off verification (`--off aquarq_thrown`)

Verified explicitly with `run_trials.py`:
- Command: `python skills/game2sim/scripts/run_trials.py tasks/deep-rock-galactic-aquarq-extraction-tidybot --try hurl_aquarq_from_afar --off aquarq_thrown --seeds 100`
- Result: physically hurls Aquarq crystals over the `0.36 m` raised steel collar into the hopper basin and scores `50.0 XP` (`benchmark_score = 36.0`, `2/5` landed, seed `100`) and `100.0 XP` (`benchmark_score = 72.0`, `4/5` landed, dev seed `0`) when `aquarq_thrown` is switched off, vs. `0.0 XP` (`completed = False`, `aquarq_thrown` × 5) when the guard is active — confirming Check 3 is a real physics guard.

## Ten-question self-audit (`skills/game2sim/references/review.md`)

Level 4 of 5. Pictures 4 of 5. Close to the game: 57% (7 lines kept, 2 changed, 5 missing).
Robots (3 distinct models, 240 verified physics trials total):
- Robot 1: Franka Emika Panda (7-DOF arm, wheeled base, 2-finger parallel gripper) — 80 trials (`100..115` + unseen `200..215`), 3/3 checks PASS.
- Robot 2: Universal Robots UR5e + Wonik Allegro Right Hand (6-DOF arm, wheeled base, 16-DOF 4-finger dexterous hand) — 80 trials (`100..115` + unseen `200..215`), 3/3 checks PASS.
- Robot 3: Stanford TidyBot (native holonomic mobile base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 2-finger parallel gripper) — 80 trials (`100..115` + unseen `200..215`), 3/3 checks PASS.

What is good: All three distinct robot models (including both parallel-gripper and 16-DOF 4-finger dexterous hand types) play the exact same procedural Hoxxes IV cavern, rules, seeds, and scoring under 100% pure MuJoCo contact physics (zero welds, zero gluing, zero teleportation). Every policy camera view, review still, and winning/losing video comes from the single live MuJoCo 4.2.0 EGL renderer, and all 240 trials across the three robots pass strictly with full 20 Hz state recordings.

What to change first:
1. Replace the primitive-geometry Glyphid Praetorian body, crimson cavern crystals, and stepped rectangular cavern perimeter walls with sculpted low-poly organic meshes so players immediately recognize *Deep Rock Galactic* Point Extraction from stills alone (Question 1 and Question 8).
2. Add subtle cavern ceiling/upper rock rim bounce illumination so upper perimeter walls do not fall off into near-black darkness.
3. Evaluate a learned or VLM agent through `env/agent.py` to complement the deterministic verification plans.

| Question | Yes or no | What shows it |
|---|---|---|
| 1. Would a player recognize it? | No | `scene.png` and `robot3_work.png` show the central Minehead silo, 5-slot hopper, red Launch Button, glowing cyan Aquarqs in rock sockets, and green-abdomen Praetorian, but stepped rectangular cave walls and primitive bug geometry mean a cold viewer without the title would likely guess a generic sci-fi mining cave rather than naming *Deep Rock Galactic* Point Extraction directly. |
| 2. Is it complete? | Yes | `win.mp4` (Panda), `win_ur5e_allegro.mp4` (UR5e + Allegro), and `win_tidybot.mp4` (Stanford TidyBot) each play one complete Point Extraction round from start cove through extracting all 5 Aquarqs, depositing into the Minehead chutes, and physically pressing the armed red Launch Button. |
| 3. Is everything there that matters? | Yes | 7 kept + 2 changed + 5 missing = `8.0 / 14 = 57%` (`>= 50%`) of core single-player Point Extraction mechanics (Aquarq sockets, 25% carry speed penalty, Minehead deposit `+25 XP`, Launch Button finale, patrolling Praetorian threat, rock cover, dark floodlit cavern); combat, Bosco, swarms, voxel digging, and drop-pod escape are explicitly documented as left out in `RULES.md`. |
| 4. Does the robot do the real work? | Yes | `closeup.png`, `robot1_work.png`, `robot2_work.png`, `robot3_work.png`, and all three winning videos show all three distinct wheeled robots driving across the cavern around cover, bilaterally gripping every 36 mm Aquarq neck by real contact (Panda fingers, Allegro thumb+fingers, Robotiq 2F-85 left+right silicone pads), pulling free of pockets, lifting over the 0.36 m steel collar, and depressing the spring-loaded Launch Button past 22 mm. |
| 5. Does it count like the game? | Yes | `+25 XP` per deposited Aquarq (`0..125 XP`), `0 XP` on thrown/shoved crystals, immediate loss on Praetorian intercept (`lose.mp4` at `t ~ 22–25 s`), shown live in the HUD bar and Minehead chute LEDs across all videos. |
| 6. Are the materials real? | Yes | Five Poly Haven CC0 1K PBR textures (`env/textures/*.jpg`) across cavern floor, walls, basalt pillars, pockets, Minehead hull, rusty hopper, and corrugated silo; minor flaw: smaller accent geoms (Aquarqs, Launch Button, Praetorian carapace) use solid shaded colors. |
| 7. Is the light real? | Yes | Overhead cavern shaft key light, twin warm Minehead floodlights, and Praetorian/Aquarq bioluminescence cast soft shadows with crisp object visibility; minor flaw: upper outer walls fade near black. |
| 8. Are the shapes real? | No | While all three robots use real `mujoco_menagerie` CAD meshes, the Glyphid Praetorian, crimson crystals, and stepped outer cavern walls are assembled from primitive boxes, capsules, and ellipsoids rather than organic meshes. |
| 9. Is the place finished? | Yes | Enclosed volcanic cavern floor, perimeter walls, four basalt cover pillars, five mineral pockets, central Minehead rig, and crimson crystal props with nothing floating in empty space. |
| 10. Does the model see the same? | Yes | `model_view.png` and `results/wrist.png` come from the exact same live MuJoCo 4.2.0 EGL renderer (`mujoco.Renderer`) as all videos, and `wrist_cam` cleanly frames the glowing cyan Aquarq crystal in its basalt rock socket directly below the open gripper. |

Faults found:
- Primitive shapes on the Glyphid Praetorian and stepped cavern walls (Question 1 and Question 8 above).
- Checked and confirmed ABSENT: three distinct robot models complete (`Franka Emika Panda`, `UR5e + Wonik Allegro`, `Stanford TidyBot` with Kinova Gen3 + Robotiq 2F-85), two differing hand types (`gripper` vs `dexterous`), no welds/gluing/teleportation, no hidden-only scoring, no unsimulated soft bodies, single live MuJoCo EGL renderer everywhere (zero Blender), grasping/placing excluded from the 3 non-grasp/place action kinds (`driving`, `pulling/extracting`, `pressing`), multi-meter layout randomization (`scan_layouts.py`), trials match latest committed code (`check_task.py --strict`), full 20 Hz `qpos`/`qvel` recordings, and every DRG Wiki rule source verified.

Not shown, or not checked:
- Playing `patrol_aware_extract` or `direct_extract` inside the commercial *Deep Rock Galactic* game client was not run (simulation-only).
- Training or evaluating a learned VLM/RL policy on `env/agent.py` was not run.
