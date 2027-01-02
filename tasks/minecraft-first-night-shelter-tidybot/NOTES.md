# Build Notes: `minecraft-first-night-shelter-tidybot`

## Robot 3 specs (empty-scene measured in MuJoCo 4.2.0)

- **Robot model**: Stanford TidyBot (`stanford_tidybot`, MIT License) — native Stanford holonomic mobile base (`0.568 m × 0.568 m`, `tb_bumper` half-width `0.284 m`) + **Kinova Gen3 7-DOF arm** (`tb_joint_1..7`, continuous unlimited joints `tb_joint_{1,3,5,7}`, limited joints `tb_joint_{2,4,6}`) + **Robotiq 2F-85 2-finger parallel gripper** (`tb_fingers_actuator`, 4-bar linkage with `tb_split` tendon and equality constraints), pinned to `google-deepmind/mujoco_menagerie@75baad4273c9baa79bbafd158a96098831a96b3a`.
- **Arm reach**: `0.90 m` (`z = 0.045 m` floor reach at `0.28 mm` IK error to `z = 1.25 m` high shelf at `0.48 mm` IK error).
- **Gripper**: Robotiq 2F-85 (`GRIP_OPEN = 0.0` -> `83.8 mm` measured inner pad gap, `GRIP_CLOSE = 255.0` -> `6.3 mm` closed gap), actuator force `±20` (~80–110 N real grip force, within the official 20–235 N datasheet), silicone pad friction `1.1–1.2` with `condim="4"` torsional friction and elliptic contact cone (`impratio="10"`).
- **Measured payload & contact detection**: Empty-scene verified lifting a `1.5 kg` floor cube (`L=2, R=2` contacts) and carrying `1.3 m` at `1.1 m/s` (`~9.3 ms / 1,000 steps` on 1 CPU core). In-task grasps require strict bilateral contact (`tb_left_pad` AND `tb_right_pad` both touching the handled body, zero welds, zero gluing, zero carry teleportation).
- **Scene & rules parity**: Keeps the exact same procedural clearing layout, obstacle clearances, object masses (`0.68 kg` oak logs, `0.76 kg` Wooden Door), rules, scoring (`0..1000`), dusk deadline (`220.0 s`), seeds (`100..115` declared + `200..215` unseen), and reference policy file (`policies/plans.py`) as Robot 1 (`tasks/minecraft-first-night-shelter/`) and Robot 2 (`tasks/minecraft-first-night-shelter-ur5e-allegro/`).

## Failed and why

1. **Robotiq 2F-85 pad-opening axis offset (`±Y` vs `±X`) caught in initial MuJoCo probe**:
   - *Symptom*: Using Robot 1's `_rot_z(yaw + pi/2)` top-down matrix opened `tb_left_pad` and `tb_right_pad` along world `±Y` instead of `±X` (`pad_vec = [0.0, -0.0921, 0.0]`), parallel to the `144 mm`-long oak log handle rather than straddling its `36 mm` thickness.
   - *Fix*: Removed the `+pi/2` offset (`_gripper_down_mat(yaw) = _rot_z(yaw) @ [[1,0,0],[0,-1,0],[0,0,-1]]`), aligning the Robotiq pads cleanly perpendicular to the handle bar (`gap = 0.0358 m` on the `36 mm` handle with bilateral contacts on both pads).
2. **Horizontal reference `Q_CARRY` tilting carried oak logs into TidyBot's mobile base**:
   - *Symptom*: Moving straight from a vertical top-down lift to the default horizontal `Q_CARRY` pose tilted the `0.68 kg` oak log sideways against `tb_base_link`, breaking bilateral pad contact (`held=None`, `0/8` smoke trials).
   - *Fix*: Solved zero-self-collision top-down poses `Q_HOME = [-0.1682, 0.2507, 3.3810, -1.3169, -0.0592, -1.5805, 0.0638]` (`grip_site = [0.420, 0.000, 0.719]`) and `Q_CARRY = [-0.1632, 0.3059, 3.3792, -1.3660, -0.0712, -1.4781, 0.0703]` (`grip_site = [0.440, 0.000, 0.680]`) with shortest-branch unwrapping on continuous Kinova joints `tb_joint_{1,3,5,7}`, keeping carried logs upright and `>7 cm` clear of the `0.284 m` bumper.
3. **Crafted Wooden Door clipping TidyBot's `0.284 m` front bumper during `hang_door()` 90° yaw rotation**:
   - *Symptom*: Rotating the `0.37 m`-wide `wooden_door` `90°` simultaneously while translating toward `hang_pos` swung its rear edge to `y = 2.330 m` against `tb_bumper` (`y = 2.332 m`), tipping the door (`tilt = 98.3°`) on 3/4 initial smoke seeds (`100, 102, 103`).
   - *Fix*: Split `hang_door()` into (a) translate forward to `p_above` (`z = 0.68 m`) while keeping the door's thin edge toward the bumper, (b) smoothly rotate `90°` above bumper height, and (c) lower straight to `z = 0.417 m` with a `0.12 s` settle pause before opening the pads. Immediate re-test passed **8/8** smoke trials (`100..103` `win`, `lose`, `lose_off`, `shortcut`, `shortcut_off`).
4. **Narrow default `wrist_cam` FOV (`41.8°`) and near-plane clipping caught during visual QA**:
   - *Symptom*: The default Kinova Gen3 `wrist_cam` cropped the Robotiq finger pads at grasp distance, and MuJoCo's scaled `znear="0.03"` (`0.225 m` with `extent="7.5"`) clipped the wrist housing when pulled back.
   - *Fix*: Repositioned `wrist_cam` to `pos="0 -0.185 0.055"`, `xyaxes="1 0 0 0 0.804 0.595"`, `fovy="66"`, and lowered `<map znear="0.01"/>` (`0.075 m`). Re-rendering `results/wrist.png` confirmed crystal-clear, clip-free framing of the Kinova wrist, both Robotiq 2F-85 4-bar jaws, and the amber timber handle.

## Self-Audit (Ten Questions per `skills/game2sim/references/review.md`)

Level 4 of 5. Pictures 4 of 5. Close to the game: 54% (5 lines kept, 3 changed, 4 missing across 12 Day-1 shelter essentials).
Robots (3/3 complete — three distinct manufacturers and two differing hand types: parallel gripper vs 16-DOF 4-finger dexterous hand):
- Robot 1 (`tasks/minecraft-first-night-shelter/`): Wheeled base + **Franka Emika Panda** 7-DOF arm + 2-finger parallel-jaw gripper (`{"base": "wheeled", "hand": "gripper", "robots": 1}`), 80 trials (64 declared `100..115` + 16 unseen `200..215`), 3/3 PASS.
- Robot 2 (`tasks/minecraft-first-night-shelter-ur5e-allegro/`): Wheeled base + **Universal Robots UR5e** 6-DOF arm + **Wonik Allegro** 16-DOF 4-finger dexterous right hand (`{"base": "wheeled", "hand": "dexterous", "robots": 1}`), 80 trials (64 declared `100..115` + 16 unseen `200..215`), 3/3 PASS.
- Robot 3 (`tasks/minecraft-first-night-shelter-tidybot/`): **Stanford TidyBot** (native holonomic mobile base + **Kinova Gen3** 7-DOF arm + **Robotiq 2F-85** 2-finger parallel gripper, `{"base": "wheeled", "hand": "gripper", "robots": 1}`), 80 trials (64 declared `100..115` + 16 unseen `200..215`), 3/3 PASS.

What is good: The fenced survival clearing, voxel oak trees, pitched oak-plank shelter with cobblestone base and chimney, wall torch, cobblestone walkway, and 3×3 Crafting Bench with hinged redstone lever read unmistakably as *Minecraft* without any text signs. All three distinct robot models (Franka Panda, UR5e + Allegro 16-DOF dexterous hand, and Stanford TidyBot with Kinova Gen3 + Robotiq 2F-85) solve the exact same clearing, rules, scoring, and seeds through genuine bilateral MuJoCo contact friction (zero welds, zero gluing, zero carry teleportation), rendered exclusively through one live MuJoCo 4.2.0 EGL renderer across model cameras, stills, and videos.

What to change first:
1. Align scoring or clarify survival pass/fail vs milestone points (`RULES.md` / Q5): *Minecraft* Survival Mode is un-scored during Day-1 shelter building, whereas this task adds milestone scores (`0..1000`) and `+25 pt` optional bolsters to evaluate long-horizon planning.
2. Refine prop silhouettes (`closeup.png` / Q8): oak timber logs and the Wooden Door carry synthetic amber/brass grasp handle bars and status-LED spheres for robot manipulability and legibility rather than purely natural timber blocks.
3. Expand individual "Left out" lines in `RULES.md` so omitted Day-1 survival mechanics (bed, torches, wooden/stone tools, hostile nightfall mobs, player health) are itemized individually rather than grouped in one combined row.

| Question | Yes or no | What shows it |
|---|---|---|
| 1. Would a player recognize it? | Yes | `results/preview.png`, `v2/scene.png` — voxel oak trees, oak-plank shelter with cobblestone foundation & chimney, wall torch, cobblestone walkway, 3×3 Crafting Bench with mallet/lantern/lever, wooden chest; zero text signs needed. |
| 2. Is it complete? | Yes | `win.mp4`, `win_ur5e_allegro.mp4`, `win_tidybot.mp4` — every robot plays the full Day-1 opening from empty hands to crafted & closed Wooden Door + 4 sealed wall bays before first nightfall. |
| 3. Is everything there that matters? | Yes | 54% of the 12-item Day-1 checklist is kept/changed (Wooden Door 2-log crafting cost, Crafting Bench prerequisite, hinged door closing, 4 walls, finite timber budget, dusk cutoff); every win/loss condition is present. |
| 4. Does the robot do the real work? | Yes | `v2/robot1_work.png`, `v2/robot2_work.png`, `v3/robot3_work.png`, and all 3 winning videos — each robot drives 45–50 m, pinches logs & door via bilateral contact friction, pulls the hinged craft lever past `50°`, hangs the door, and swings it shut past `75°`. |
| 5. Does it count like the game? | No | `RULES.md` — *Minecraft* Survival Mode has no numeric points; this task introduces milestone points (`0..1000`) and `+25 pt` optional bolsters to measure long-horizon planning progress and induce the greedy losing plan. |
| 6. Are the materials real? | Yes | `v2/scene.png`, `v2/closeup.png`, `v3/robot3_work.png` — 7 Poly Haven CC0 1K textures + 3 procedural textures; no large flat-color surfaces. |
| 7. Is the light real? | Yes | `v2/scene.png`, `v3/robot3_work.png` — directional late-afternoon sun + localized torch/lantern point lights (`attenuation="1.0 0.18 0.06"`), grounded shadows, clear visibility of all shelter bays and gripper contacts. |
| 8. Are the shapes real? | No | `v2/closeup.png`, `results/wrist.png` — oak logs and Wooden Door include amber/brass top grasp handles and status LEDs for robotic grasping and HUD clarity; trees are intentionally voxel-cubic. |
| 9. Is the place finished? | Yes | `v2/scene.png`, `results/preview.png` — fenced survival clearing surrounded by oak forest, complete pitched-roof cabin with chimney and interior floor behind open doorway/wall bays, cobblestone path, crafting bench props, boulder, and chest. |
| 10. Does the model see the same? | Yes | `v2/model_view.png`, `results/wrist.png` — both `main_cam` and `wrist_cam` render from the exact same live MuJoCo 4.2.0 EGL renderer used for stills and videos, clearly framing the gripper pads/fingers and handle bar. |

Faults found:
- Three rule-driven object appearance/vanishing transitions (`door_crafted`, `door_hung`, `reserve_timber_replenished`) exist by design and are transparently disclosed in `RULES.md`; all manipulation uses real MuJoCo bilateral contact with zero welds or carry teleportation.

Missing in the table of `RULES.md`:
- Crafting a bed, torches, or wooden/stone tools, and hostile nightfall mobs / player health are grouped in one combined "Left out" row rather than separate individual lines.

Not shown, or not checked:
- Playing the winning or losing plans inside the commercial *Minecraft* client, training or evaluating a learned/VLM policy from pixels, or deploying on physical Franka Panda, UR5e + Allegro, or Stanford TidyBot hardware.
