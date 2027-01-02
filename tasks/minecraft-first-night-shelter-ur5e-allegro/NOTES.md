# Build Notes: `minecraft-first-night-shelter-ur5e-allegro`

## Robot 2 specs (empty-scene measured in MuJoCo 4.2.0)

- **Robot model**: Universal Robots UR5e 6-DOF arm (`universal_robots_ur5e`, BSD-3-Clause) + Wonik Allegro Right Hand 16-DOF 4-finger dexterous hand (`wonik_allegro`, BSD-3-Clause), pinned to `google-deepmind/mujoco_menagerie@75baad4273c9baa79bbafd158a96098831a96b3a`, mounted on the identical `0.50 m × 0.50 m` wheeled rover base (`arm_mount` at `pos="0.08 0 0.28"`).
- **Arm reach**: `0.85 m` (`z = 0.08 m` floor reach to `z = 1.22 m` overhead on `0.28 m` pedestal); 6 revolute joints (`±150 Nm` base/shoulder/elbow, `±28 Nm` wrist).
- **Dexterous hand**: 16 actuated revolute joints (`ff/mf/rf/th`, `±1.1 Nm` per joint), `204 mm` open aperture (`Q_AL_OPEN`), `8.6 mm` closed pinch (`Q_AL_CLOSE`), elliptic friction cone (`cone="elliptic" impratio="10"`).
- **Measured payload & contact detection**: Lifts `1.5–3.0 kg` cleanly from the floor and carries `0.68 kg` oak logs and `0.76 kg` Wooden Doors at up to `0.96 m/s` using strictly real bilateral multi-finger contact (`thumb_con >= 1` AND `finger_con >= 1` across `ff_/mf_/rf_` geoms), with zero welds, zero gluing, and zero carry teleportation.
- **Scene & rules parity**: Keeps the exact same procedural clearing layout, obstacle clearances, masses, rules, scoring (`0..1000`), dusk deadline (`220.0 s`), seeds (`100..115` declared + `200..215` unseen), and reference policy logic (`policies/plans.py`) as Robot 1 (`tasks/minecraft-first-night-shelter/`).

## Failed and why

1. **Improper reflection matrix (`det = -1`) in palm-down grasp target & low outstretched home pose**:
   - *Symptom*: Initial top-down grasp rotation matrix had `det = -1`, causing 6-DOF UR5e IK residuals of ~15 cm; default outstretched `Q_HOME` placed the palm at `z = 0.28 m`, colliding with `log_0` during approach.
   - *Fix*: Corrected `_hand_down_mat(yaw)` to proper `SO(3)` (`det = +1`: `_rot_z(yaw) @ [[0,0,1],[0,1,0],[-1,0,0]]`) and solved tucked, zero-self-collision same-branch poses `Q_HOME = [2.028, -2.362, 2.463, 3.039, -0.457, 1.572]` (`grip_site` at `z = 0.74 m`) and `Q_CARRY = [2.179, -2.150, 2.617, 2.674, -0.608, 1.571]` (`z = 0.66 m`).
2. **Thumb contact drop during carry braking & `wooden_door` lift**:
   - *Symptom*: With `th1 = 0.35..0.65`, `th_tip` sat ~2.5 cm higher than `mf_tip`, causing transient `thumb_con = 0` flickers when braking at `0.96 m/s` or lifting the `0.76 kg` `wooden_door`.
   - *Fix*: Centered the 3-finger span (`center_off = 0.020 * R[:, 1]`) between the handle posts, added a brief `_settle_arm()` before closing the 16 fingers, and tuned `Q_AL_CLOSE` thumb flexion to `[1.39, 0.05, 1.65, 1.60]` with `z_off = +0.020 m`. Measured across an 880-step pick-carry-insert trace: `zero_th = 0` (continuous bilateral thumb+finger contact throughout driving and braking) and 100% pickup/hang reliability on both logs and `wooden_door`.
3. **UR5e `wrist_1_link` colliding with `doorway_post_r_c` at `64°` during `close_door()`**:
   - *Symptom*: Rotating the palm along `ang + pi` during the `0° -> 86°` hinged door swing drove `wrist_1_link` laterally into the right doorway jamb (`doorway_post_r_c`), stalling the door at `64.8°` (short of the `75°` latch threshold).
   - *Fix*: Kept the Allegro palm at fixed orientation `R_close = _hand_down_mat(math.pi)` along the circular handle arc so all three opposing fingers drive the brass lug across `+X` while `wrist_1_link` stays clear of the jamb. Hinged door now reliably swings past `79°` (`door_closed = True`) on 16/16 declared and 16/16 unseen seeds.
4. **Backward-facing `wrist_cam` caught during visual inspection of `model_view.png`**:
   - *Symptom*: The default `wrist_cam` in `ur5e_allegro.xml` (`pos="0.02 0 -0.14"`, `xyaxes="0 -1 0 0.94 0 0.34"`) looked backward along `-Z` palm into the UR5e forearm instead of down at the fingertips and grasped handle.
   - *Fix*: Repositioned `wrist_cam` to `pos="-0.16 0.0 0.16" xyaxes="0 -1 0 0.48 0 0.88" fovy="65"`, verified via live EGL stills (`results/wrist.png`, `v2/model_view.png`) that all fingers, white fingertip pads, and the brass handle bar are framed cleanly with zero near-plane clipping, committed the fix, and re-ran all 80 trials.

## Self-Audit (Ten Questions per `skills/game2sim/references/review.md`)

Level 4 of 5. Pictures 4 of 5. Close to the game: 54% (5 lines kept, 3 changed, 4 missing across 12 Day-1 shelter essentials).
Robots (3/3 complete — three distinct manufacturers and two differing hand types: parallel gripper vs 16-DOF 4-finger dexterous hand):
- Robot 1 (`tasks/minecraft-first-night-shelter/`): Wheeled base + Franka Emika Panda 7-DOF arm + 2-finger parallel-jaw gripper (`{"base": "wheeled", "hand": "gripper", "robots": 1}`), played all 80 trials (64 declared `100..115` + 16 unseen `200..215`), 3/3 PASS.
- Robot 2 (`tasks/minecraft-first-night-shelter-ur5e-allegro/`): Wheeled base + Universal Robots UR5e 6-DOF arm + Wonik Allegro 16-DOF 4-finger dexterous right hand (`{"base": "wheeled", "hand": "dexterous", "robots": 1}`), played all 80 trials (64 declared `100..115` + 16 unseen `200..215`), 3/3 PASS.
- Robot 3 (`tasks/minecraft-first-night-shelter-tidybot/`): Stanford TidyBot (native holonomic mobile base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 2-finger parallel gripper, `{"base": "wheeled", "hand": "gripper", "robots": 1}`), played all 80 trials (64 declared `100..115` + 16 unseen `200..215`), 3/3 PASS.

What is good: The survival clearing, voxel oak trees, pitched oak-plank cabin with cobblestone base, wall torch, cobblestone walkway, and 3×3 Crafting Bench with hinged redstone lever read unmistakably as *Minecraft* without text signs. All three distinct robot models (Franka Panda, UR5e + Allegro 16-DOF dexterous hand, and Stanford TidyBot) complete all 80 trials on the exact same scene, rules, and seeds via real bilateral contact friction (zero welds) and a single live MuJoCo 4.2.0 EGL renderer across model cameras, stills, and videos.

What to change first:
1. Align scoring or clarify survival pass/fail vs milestone points (`RULES.md` / Q5): *Minecraft* Survival Mode is un-scored during Day-1 shelter building, whereas this task adds milestone scores (`0..1000`) and `+25 pt` optional bolsters to evaluate long-horizon planning.
2. Refine prop silhouettes (`closeup.png` / Q8): oak timber logs and the Wooden Door carry synthetic amber/brass grasp handle bars and status-LED spheres for robot manipulability and legibility rather than purely natural timber blocks.
3. Itemize omitted Day-1 survival mechanics (bed, torches, tools, hostile mobs, health) individually in `RULES.md`.

| Question | Yes or no | What shows it |
|---|---|---|
| 1. Would a player recognize it? | Yes | `results/preview.png`, `v2/scene.png` — voxel oak trees, oak-plank shelter with cobblestone foundation & chimney, wall torch, cobblestone walkway, 3×3 Crafting Bench with mallet/lantern/lever, wooden chest; zero text signs needed. |
| 2. Is it complete? | Yes | `win.mp4`, `win_ur5e_allegro.mp4`, `win_tidybot.mp4` — all 3 robots play the full Day-1 opening from empty hands to crafted & closed Wooden Door + 4 sealed wall bays before first nightfall. |
| 3. Is everything there that matters? | Yes | 54% of the 12-item Day-1 checklist is kept/changed (Wooden Door 2-log crafting cost, Crafting Bench prerequisite, hinged door closing, 4 walls, finite timber budget, dusk cutoff); every win/loss condition is present. |
| 4. Does the robot do the real work? | Yes | `v2/closeup.png`, `v2/robot1_work.png`, `v2/robot2_work.png`, `v3/robot3_work.png`, and all 3 winning videos — each robot drives 45–50 m, pinches logs & door via bilateral contact friction, pulls the hinged craft lever past `50°`, hangs the door, and swings it shut past `75°`. |
| 5. Does it count like the game? | No | `RULES.md` — *Minecraft* Survival Mode has no numeric points; this task introduces milestone points (`0..1000`) and `+25 pt` optional bolsters to measure long-horizon planning progress and induce the greedy losing plan. |
| 6. Are the materials real? | Yes | `v2/scene.png`, `v2/closeup.png` — 7 Poly Haven CC0 1K textures + 3 procedural textures; no large flat-color surfaces. |
| 7. Is the light real? | Yes | `v2/scene.png`, `v2/robot2_work.png` — directional late-afternoon sun + localized torch/lantern point lights (`attenuation="1.0 0.18 0.06"`), grounded shadows, clear visibility of all shelter bays and hand contacts. |
| 8. Are the shapes real? | No | `v2/closeup.png`, `results/wrist.png` — oak logs and Wooden Door include brass top grasp handles and status LEDs for robotic grasping and HUD clarity; trees are intentionally voxel-cubic. |
| 9. Is the place finished? | Yes | `v2/scene.png` — fenced survival clearing surrounded by oak forest, complete pitched-roof cabin with chimney and interior floor behind open doorway/wall bays, cobblestone path, crafting bench props, boulder, and chest. |
| 10. Does the model see the same? | Yes | `v2/model_view.png`, `results/wrist.png` — both `main_cam` and palm-mounted `wrist_cam` render from the exact same live MuJoCo 4.2.0 EGL renderer used for stills and videos, clearly framing the fingers and brass handle bar. |

Faults found:
- Three rule-driven object appearance/vanishing transitions (`door_crafted`, `door_hung`, `reserve_timber_replenished`) exist by design and are transparently disclosed in `RULES.md`; all manipulation uses real MuJoCo bilateral contact with zero welds or carry teleportation.

Missing in the table of `RULES.md`:
- Crafting a bed, torches, or wooden/stone tools, and hostile nightfall mobs / player health are grouped in one combined "Left out" row rather than separate individual lines.

Not shown, or not checked:
- Playing the winning or losing plans inside the commercial *Minecraft* client, training or evaluating a learned/VLM policy from pixels, or deploying on physical UR5e + Allegro hardware.
