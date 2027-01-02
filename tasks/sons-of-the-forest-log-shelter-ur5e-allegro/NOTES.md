# Notes — sons-of-the-forest-log-shelter-ur5e-allegro

Engineering log of UR5e + Wonik Allegro 16-DOF 4-finger dexterous hand integration, measured empty-scene robot specs, pure bilateral contact calibration, issues encountered and fixed, and 10-question self-audit.

## Measured Robot & Scene Specs

- **Robot model**: Universal Robots UR5e 6-DOF arm + Wonik Allegro 16-DOF 4-finger dexterous right hand (`google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, BSD-3-Clause) mounted on the exact same `0.50 m × 0.50 m` planar wheeled forestry rover base used by Robot 1.
- **Model dimensions** (full clearing scene, seed 100): `nq = 66`, `nv = 61`, `nu = 28` (3 mobile base velocity actuators + 6 UR5e arm position actuators + 16 Allegro finger position actuators + 3 Forest Raider patrol actuators).
- **Measured empty-scene kinematics & limits**:
  - Arm reach `r_max = 1.045 m`.
  - Allegro hand open tip-to-tip aperture `204.4 mm` (`180.4 mm` clear gap between fingertip pads); closed pinch tip-to-tip `22.3 mm` (`0.0 mm` clear gap).
  - Arm torque limits: `±150 Nm` (`shoulder_pan`, `shoulder_lift`, `elbow`), `±28 Nm` (`wrist_1`, `wrist_2`, `wrist_3`).
  - Dexterous hand actuator torque limits: `±1.1 Nm` across all 16 finger joints (`ff`, `mf`, `rf`, `th` × 4 DOF each).
- **Pure bilateral contact grasp**: `env/sim.py` requires `thumb_con >= 1` (`th_*` geoms) AND `finger_con >= 1` (`ff_*`/`mf_*`/`rf_*` geoms) simultaneously while the log sits off the ground (`z > 0.020 m`) and fingers are closed (`_hand_closed_frac() > 0.35`). Zero weld constraints, zero gluing, zero teleportation.

## Failed and why

1. **Initial `_hand_down_mat` orientation matrix had `det = -1` (reflection bug)**
   - *Cause*: An initial top-down palm frame matrix `[[0, 0, 1], [0, -1, 0], [-1, 0, 0]]` was improper (`det = -1`), preventing the damped least-squares IK orientation error from converging.
   - *Fix*: Derived the proper right-handed `det = +1` frame `_rot_z(yaw) @ [[-1, 0, 0], [0, 1, 0], [0, 0, -1]]` matching `ur5e_allegro.xml` (`palm +Z` pointing straight down along the fingers), achieving `< 0.0005` orientation residual across one clean elbow-up branch (`Q_HOME`, `Q_CARRY`).
2. **Initial 80-trial run scored only 8/16 `win` and 7/16 `lose_rule_off` due to asymmetric 3-finger roll torque and mid-air release**
   - *Cause 1 (roll torque)*: Closing all three fingers (`ff` at `-2.1 cm`, `mf` at `+2.1 cm`, `rf` at `+6.2 cm`) against the centered thumb (`th` at `0.0 cm`) applied a roll torque around the carry bail, tilting the lifted timber log by `22 deg` (`tilt_x = -11.7 cm`) so its lower end struck the cabin wall bay cheek.
   - *Cause 2 (over-curled proximal joints)*: Setting `ff/mf j1 = 1.55` pulled the carry bail off the thumb tip into the palm during fast turns, causing momentary `thumb_con == 0` dropouts (`log_4` on seed 211).
   - *Cause 3 (release snag & mid-air bounce)*: Switching to `Q_AL_OPEN` during upward lift allowed the thumb to re-hook the carry bail, and releasing at `z = 0.344 m` left the timber skids `6.7 cm` above the bay floor so opening fingers nudged the log outside `|dy| <= 0.13 m`.
   - *Fix*: Switched `Q_AL_CLOSE` to a symmetric zero-roll tripod pinch (`ff` + `mf` opposing `th` with `rf` relaxed at `[0, 0.1, 0.1, 0.1]`, `ff/mf j1 = 1.15`, `thj1 = 0.56` — cutting roll tilt from `-11.7 cm` to `-0.3 cm` and maintaining `th >= 2, fg >= 3` throughout high-speed turns); added East-West wrist yaw alignment and floor touchdown (`p_place = [bx, by - 0.010, 0.314]`) before opening into `Q_AL_RELEASE` and keeping the thumb retracted through vertical lift `q_ret`. Result jumped from 8/16 to **48/48 (16/16 `win`, 16/16 `win` unseen `200..215`, 16/16 `lose_rule_off`)** with zero retries.
3. **Visual QA caught `wrist_cam` pointing upward at the sky and near-plane clipping on the carry bail**
   - *Cause*: In `ur5e_allegro.xml`, `palm +Z` points down along the fingers, so the original `xyaxes="0 -1 0 0.94 0 0.34"` aimed `-Z` upward into empty sky; once flipped downward, `znear="0.03"` × `stat.extent (~10 m)` clipped the green carry bail bar within `0.30 m`.
   - *Fix*: Aimed `wrist_cam` downward at `pos="0.15 0.02 -0.16" xyaxes="0 1 0 0.96 0 0.28"` and tightened `<map znear="0.008" .../>` in `env/scene.py`. Visual inspection of `results/wrist.png` and `model_view.png` confirmed all four Allegro fingers and the green carry bail are crisply framed with zero clipping.

## Ten-Question Self-Audit

Evaluated against `skills/game2sim/references/review.md#the-ten-questions`:

- **Score**: Level **5 of 5**, Pictures **4 of 5** (stylized conifer ellipsoids and primitive Raider silhouette are the main visual limitation).
- **Robots**: Wheeled Universal Robots UR5e + Wonik Allegro 16-DOF 4-finger dexterous hand (`80/80` trials, `12/12` replay identical, `35/35` unit tests OK, `check_task.py --strict` 3/3 PASS), alongside Robot 1 (Franka Panda) and Robot 3 (Stanford TidyBot) on the exact same level.

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Would a player recognize it? | Yes | `results/preview.png`, `scene.png`, and `robot2_work.png` depict the pine forest clearing, felled saplings, cut timber logs with growth-ring ends seated into a 5-bay log-cabin wall beside a stone campfire, defensive gate post, and patrolling antler-hooded woodland raider without text signs. |
| 2 | Is it complete? | Yes | `win_ur5e_allegro.mp4` (`0:00` to `8/8 pts` victory) plays a full daytime shelter-building round from start (`2:55` clock) through 2 saplings felled, 5 logs seated, and gate latched; `lose.mp4` shows the raider ambush loss ending. |
| 3 | Is everything there that matters? | Yes | `RULES.md` retains the core *Sons of the Forest* shelter-building & raider-stealth loop (`4` kept rows, `1` grouped left-out row) with both win (`shelter_completed`) and loss (`raider_ambush`, `dusk_time_expired`) endings. |
| 4 | Does the robot do the real work? | Yes | `closeup.png`, `robot2_work.png`, and `win_ur5e_allegro.mp4` show the UR5e arm and 4-finger Allegro hand driving via the stealth corridor, pulling both hinged saplings past `65 deg`, pinching rigid timber logs by pure thumb+finger contact (`env/sim.py:570-575`), seating them in the 5 bays, and throwing the hinged gate crossbar past `45 deg`. |
| 5 | Does it count like the game? | Yes | `win_ur5e_allegro.mp4` top HUD steps `0/8 -> 8/8` synchronized with green stump blazes, bay sill lights, and gate camp-lantern (`env/sim.py:_update_visual_indicators`). |
| 6 | Are the materials real? | Yes | `scene.png`, `closeup.png`, `robot2_work.png`: procedural organic mossy clearing floor, 5 CC0 Poly Haven 1K diffuse textures (`env/textures/`) on logs, posts, boulders, and iron bands, and concentric sawn end-grain rings — no large flat-color surface. |
| 7 | Is the light real? | Yes | `scene.png`, `robot2_work.png`: seeded late-afternoon directional sun with coherent clearing shadows, campfire light, and clean readability across all props and robot joints. |
| 8 | Are the shapes real? | No (flaw noted) | Logs, bails, cabin wall bays, boulders, UR5e links, and 16-DOF Allegro fingers have detailed silhouettes (`closeup.png`, `robot2_work.png`), while perimeter pine canopies use layered textured ellipsoids and the Forest Raider uses primitive body shapes (`env/scene.py`). |
| 9 | Is the place finished? | Yes | `scene.png`: double-ring conifer treeline surrounds the clearing over an expanded forest floor with outcrop ridge, boulders, campfire, timber crib, 5-bay cabin frame, and sky dome. |
| 10 | Does the model see the same? | Yes | `model_view.png`, `results/wrist.png`, and `env/agent.py:155-175`: both `main_cam` and `wrist_cam` use the exact same live MuJoCo 4.2.0 `mujoco.Renderer`, and `wrist_cam` clearly shows all four Allegro fingers approaching the emerald green carry bail and timber log. |
