# Notes — sons-of-the-forest-log-shelter-tidybot

Engineering log of Stanford TidyBot (holonomic base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 gripper) integration, measured empty-scene robot specs, pure bilateral pad contact calibration, issues encountered and fixed, and 10-question self-audit.

## Measured Robot & Scene Specs

- **Robot model**: Stanford TidyBot (`google-deepmind/mujoco_menagerie` `stanford_tidybot`, commit `75baad4273c9baa79bbafd158a96098831a96b3a`, MIT License): holonomic wheeled mobile base (`tb_base_link`) + Kinova Gen3 7-DOF arm + Robotiq 2F-85 2-finger gripper.
- **Model dimensions** (full clearing scene, seed 100): `nq = 59`, `nv = 54`, `nu = 14` (3 holonomic base velocity actuators + 7 Kinova Gen3 arm position actuators + 1 Robotiq 2F-85 split-tendon gripper actuator + 3 Forest Raider patrol actuators).
- **Measured empty-scene kinematics & limits**:
  - Arm reach `r_max = 1.031 m`.
  - Robotiq 2F-85 clear pad aperture: `80.0 mm` open (`ctrl = 0`), `9.1 mm` closed (`ctrl = 255`), `±20 N` split-tendon force limit.
  - Kinova Gen3 arm torque limits: `±105 Nm` (J1–4), `±52 Nm` (J5–7).
- **Pure bilateral contact grasp**: `env/sim.py` requires `left_con >= 1` (`left_pad1`/`left_pad2`) AND `right_con >= 1` (`right_pad1`/`right_pad2`) simultaneously while the timber log is lifted (`z > 0.020 m`) and the gripper is closed (`pad_gap < 0.068 m`). Zero weld constraints, zero gluing, zero teleportation.

## Failed and why

1. **Robotiq 2F-85 closed-chain 4-bar linkage requires `mujoco.mj_fwdPosition` inside IK**
   - *Cause*: Calling only `mujoco.mj_kinematics` inside the damped least-squares IK loop leaves the Robotiq 2F-85 equality constraints and tendon kinematics un-evaluated, whereas `mujoco.mj_fwdPosition` updates both the 7-DOF Kinova Gen3 kinematics and the closed-chain gripper Jacobian cleanly.
   - *Fix*: Used `mujoco.mj_fwdPosition(self.model, self.ik_data)` on every IK iteration with joint damping (`1e-2`), solving every sapling, timber-log, bay-seating, and gate-latch pose to sub-millimeter precision on the very first pass (`80/80` trials passed immediately on commit `0e82e01` with `16/16` declared `win`, `16/16` unseen `win`, `16/16` `lose_rule_off`, `0/16` `lose`, and `0/16` `shortcut`).
2. **Initial `robot3_work.png` free-camera angle cropped the top of TidyBot's tall Kinova Gen3 elbow**
   - *Cause*: The Kinova Gen3 arm mounts higher off TidyBot's base (`z = 0.36 m` pedestal + tall elbow arch) than the Panda rover, so a `1.65 m` camera distance clipped the upper elbow joint at the top frame edge.
   - *Fix*: Adjusted the `robot3_work.png` live MuJoCo free camera to `distance = 1.92 m, lookat.z = 0.48 m`; visual inspection confirmed the full TidyBot base, 7-DOF Kinova arm, Robotiq 2F-85 gripper pinching the gold carry bail, cedar log, and 5-bay cabin frame fit cleanly in frame.

## Ten-Question Self-Audit

Evaluated against `skills/game2sim/references/review.md#the-ten-questions`:

- **Score**: Level **5 of 5**, Pictures **4 of 5** (stylized conifer ellipsoids and primitive Raider silhouette are the main visual limitation).
- **Robots**: Stanford TidyBot (holonomic mobile base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 gripper: `80/80` trials, `12/12` replay identical, `35/35` unit tests OK, `check_task.py --strict` 3/3 PASS), alongside Robot 1 (Franka Panda) and Robot 2 (UR5e + Wonik Allegro 16-DOF 4-finger hand) on the exact same level.

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Would a player recognize it? | Yes | `results/preview.png`, `scene.png`, and `robot3_work.png` show the pine forest clearing, felled saplings, cut timber logs seated into a 5-bay cabin wall beside a stone campfire, defensive gate post, and patrolling antler-hooded woodland raider without text signs. |
| 2 | Is it complete? | Yes | `win_tidybot.mp4` (`0:00` to `8/8 pts` victory) plays a full daytime shelter-building round from start (`2:55` clock) through 2 saplings felled, 5 logs seated, and gate latched; `lose.mp4` shows the raider ambush loss ending. |
| 3 | Is everything there that matters? | Yes | `RULES.md` retains the core *Sons of the Forest* shelter-building & raider-stealth loop (`4` kept rows, `1` grouped left-out row) with both win (`shelter_completed`) and loss (`raider_ambush`, `dusk_time_expired`) endings. |
| 4 | Does the robot do the real work? | Yes | `robot3_work.png` and `win_tidybot.mp4` show TidyBot driving through the boulder-screened stealth corridor, pulling both hinged saplings past `65 deg`, pinching rigid timber logs with Robotiq 2F-85 bilateral pad friction (`env/sim.py:555-565`), seating them into the 5 wall bays, and throwing the hinged gate crossbar past `45 deg`. |
| 5 | Does it count like the game? | Yes | `win_tidybot.mp4` top HUD steps `0/8 -> 8/8` synchronized with green stump blazes, bay sill lights, and gate camp-lantern (`env/sim.py:_update_visual_indicators`). |
| 6 | Are the materials real? | Yes | `scene.png`, `robot3_work.png`: procedural organic mossy clearing floor, 5 CC0 Poly Haven 1K diffuse textures (`env/textures/`) on logs, posts, boulders, and iron bands, and concentric sawn end-grain rings — no large flat-color surface. |
| 7 | Is the light real? | Yes | `scene.png`, `robot3_work.png`: seeded late-afternoon directional sun with coherent clearing shadows, campfire light, and crisp visibility of every prop and robot link. |
| 8 | Are the shapes real? | No (flaw noted) | Timber logs, bails, cabin bays, boulders, and TidyBot/Kinova/Robotiq hardware have crisp detailed silhouettes (`robot3_work.png`), while perimeter pine canopies use layered textured ellipsoids and the Forest Raider uses primitive body shapes (`env/scene.py`). |
| 9 | Is the place finished? | Yes | `scene.png`: double-ring conifer treeline surrounds the clearing over an expanded forest floor with outcrop ridge, boulders, campfire, timber crib, 5-bay cabin frame, and sky dome. |
| 10 | Does the model see the same? | Yes | `results/wrist.png`, `model_view.png`, and `env/agent.py:155-175`: both `main_cam` and `wrist_cam` use the exact same live MuJoCo 4.2.0 `mujoco.Renderer`, and `wrist_cam` clearly frames the emerald green forestry carry bail and timber log right before contact. |
