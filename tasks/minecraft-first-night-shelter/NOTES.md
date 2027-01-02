# Build Notes: `minecraft-first-night-shelter`

## Design & dev calibration (`seeds 0..7`)

- Modeled the community-invited Minecraft survival opening (**"From empty hands to a small shelter with a door before the first night"**) while deliberately leaving the iron pickaxe progression track untouched for the core team.
- Grounded the core long-horizon planning decision in Minecraft's actual Wooden Door crafting cost (`6 oak planks = 2 oak logs`, since `1 oak log -> 4 oak planks`). Starting with a finite budget of `6` oak logs on the clearing woodpile, `2` logs must be reserved for the Crafting Bench to craft, hang, and close the Wooden Door, leaving exactly `4` logs for the `4` open shelter wall bays. Two visually distinct golden-trimmed optional front parapet bolster slots (`+25 pts` each) create a natural greedy trap: filling walls + bolsters first exhausts all `6` logs before the doorway can be sealed.
- Both `win` and `lose` execute the exact same shared function `_build_shelter(env, craft_door_first=...)` and identical pure-physics manipulation skills (`drive_to`, `grasp_timber`, `insert_timber`, `pull_craft_lever`, `hang_door`, `close_door`), separated solely by whether the policy reserves 2 logs to craft and close the Wooden Door first.
- Calibrated `first_nightfall_s = 220.0 s` on development seeds `0..7` (`win`: `8/8`, `134.68–137.62 s`, `1000 pts`; `lose`: `0/8`, `112.03–116.92 s`, `450 pts`, `timber_budget_exhausted`; `lose_rule_off`: `8/8`, `176.65–180.31 s`, `1050 pts`; `shortcut` ON: `0/8`, `220.00 s`, `400 pts`, `8/8` `uncrafted_doorway_plug`; `shortcut` with `door_craft_enforcement` OFF on seed 0: `94.57 s`, `1000 pts`, `41.26 s` faster than `win`).

## Failed and why

1. **Initial obstacle overlap across 97/216 scanned seeds (`scan_layouts.py --seeds 0-215`)**:
   - *Symptom*: `boulder_nw` and `supply_se` collided with the clearance envelopes around `crafting_bench`, `bolster_1`, `woodpile`, and `bolster_0`, triggering `overlap_at_start` and `shelter_slot_unreachable`.
   - *Fix*: Tightened `bolster_nw_x`, `bolster_se_y`, and `woodpile` ranges and placed `boulder_nw` at `[-4.48..-4.32, 1.45..1.85]` and `supply_se` at `[3.40..3.85, -3.45..-3.22]`. Re-scanning `0..215` passed **216/216 layouts with 0 problems** (`north_aisle_m` `2.14–2.54 m`, `south_aisle_m` `1.48–2.14 m`, `win_way_m` `45.65–50.41 m`).
2. **Runtime `geom_contype` 0->1 ignored by MuJoCo 4.2.0 broadphase on `shelter_door_leaf`**:
   - *Symptom*: In the first seed-0 smoke test, `win` crafted and hung the Wooden Door (`700 pts`), drove to `doorway_close`, and swept the closed gripper right through the hinged door lug with zero contacts (`door_hinge_angle = 0.0`). An isolated MuJoCo 4.2.0 test confirmed that geoms compiled with `contype="0" conaffinity="0"` are omitted from the collision broadphase even if `model.geom_contype` is flipped to `1` at runtime.
   - *Fix*: Compiled `shelter_door_leaf_c` and `shelter_door_lug_c` active (`contype="1" conaffinity="1"`) while parking `shelter_door_leaf` underground at `z = -5.0 m` until `door_hung` moves `model.body_pos[door_leaf_bid, 2]` to `0.0 m`. Also centered `DOOR_CLOSE_STAND_LOCAL = (-0.02, -0.78)` in front of the 0°->86° door arc and lengthened `q_pre`/`q_gr` arm transitions so the Panda wrist cleanly grasps the brass lug and swings the hinged door past `75 deg` on every seed.
3. **Mobile-base coasting velocity causing `reserve_0` first-pick miss in `lose_rule_off`**:
   - *Symptom*: After placing `bolster_1` and driving straight South to `reserve_0_pick`, `drive_to` exited after a fixed 8-step pause while the rover was still coasting at `0.35 m/s`. During the subsequent `solve_ik` grasp descent, the rover slid `6.3 cm` forward, shifting the gripper `4.9 cm` past the handle.
   - *Fix*: Added a braking speed envelope `sqrt(2 * 1.6 * dist)` on the final waypoint approach and waited in `drive_to` until both planar speed `< 0.012 m/s` and yaw rate `< 0.03 rad/s` before returning. After this fix, `lose_rule_off` passed **8/8** dev seeds cleanly with zero missed grasps.
4. **Visual QA defects caught on dev seed 0 renders**:
   - *Symptom*: (a) Coplanar cobblestone walkway boxes (`z = 0.002`) exhibited z-fighting below the Crafting Bench; (b) `attenuation="0.02 ..."` on `door_torch_light` amplified close-range point lighting 50× (`1/0.02`), overexposing the white Panda at the doorway; (c) the `0.41 m` woodpile backing rail obscured the lower half of the 6 oak logs from `main_cam`; (d) the Crafting Bench 3×3 grid lines were faint under sunlight.
   - *Fix*: Staggered cobblestone strip Z-heights (`0.0016`, `0.0030`, `0.0042`, `0.0048`), corrected point-light attenuation to physical `1.0 0.18 0.06` with balanced sun/headlight fill, lowered the woodpile backing curb to `0.12 m`, and deepened the 3×3 carpentry grid grooves in `proc_bench_top.png`. Re-inspection confirmed zero z-fighting, crisp exposure on the Panda, and clear visibility of all 6 oak logs and the bench grid.

## Self-Audit (Ten Questions per `skills/game2sim/references/review.md`)

Level 4 of 5. Pictures 4 of 5. Close to the game: 54% (5 lines kept, 3 changed, 4 missing across 12 Day-1 shelter essentials).
Robots (3/3 complete — three distinct manufacturers and two differing hand types: parallel gripper vs 16-DOF 4-finger dexterous hand):
- Robot 1 (`tasks/minecraft-first-night-shelter/`): Wheeled base + Franka Emika Panda 7-DOF arm + 2-finger parallel-jaw gripper (`{"base": "wheeled", "hand": "gripper", "robots": 1}`), played all 80 trials (64 declared `100..115` + 16 unseen `200..215`), 3/3 PASS.
- Robot 2 (`tasks/minecraft-first-night-shelter-ur5e-allegro/`): Wheeled base + Universal Robots UR5e 6-DOF arm + Wonik Allegro 16-DOF 4-finger dexterous right hand (`{"base": "wheeled", "hand": "dexterous", "robots": 1}`), played all 80 trials (64 declared `100..115` + 16 unseen `200..215`), 3/3 PASS.
- Robot 3 (`tasks/minecraft-first-night-shelter-tidybot/`): Stanford TidyBot (native holonomic mobile base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 2-finger parallel gripper, `{"base": "wheeled", "hand": "gripper", "robots": 1}`), played all 80 trials (64 declared `100..115` + 16 unseen `200..215`), 3/3 PASS.

What is good: The fenced survival clearing, voxel oak trees, pitched oak-plank cabin with chimney and wall torch, cobblestone walkway, and 3×3 Crafting Bench with redstone lever are immediately recognizable as *Minecraft* without any text signs. All three distinct robot models (Franka Panda, UR5e + Allegro 16-DOF dexterous hand, and Stanford TidyBot with Kinova Gen3 + Robotiq 2F-85) physically drive 45–50 m, pinch timber logs and the crafted Wooden Door purely via MuJoCo contact friction (zero welds), pull the hinged craft lever, mount the door on hinges, and swing the hinged door shut. Every image, model view, and video frame comes from the single live MuJoCo 4.2.0 EGL renderer.

What to change first:
1. Align scoring or clarify survival pass/fail vs milestone points (`RULES.md` / Q5): *Minecraft* survival has no numeric points during Day-1 shelter construction, whereas the task adds milestone scores (`0..1000`) and optional golden bolsters (`+25 pts`) to drive the long-horizon trap.
2. Refine prop silhouettes (`closeup.png` / Q8): oak logs and the Wooden Door include bright amber/brass top grasp handles and status LEDs for robot manipulability and readability rather than purely natural timber blocks.
3. Itemize omitted Day-1 survival mechanics (bed, torches, tools, hostile mobs, health) individually in `RULES.md`.

| Question | Yes or no | What shows it |
|---|---|---|
| 1. Would a player recognize it? | Yes | `results/preview.png`, `v2/scene.png` — voxel oak trees, oak-plank cabin with cobblestone base & chimney, wall torch, cobblestone path, 3×3 Crafting Bench top with mallet/lantern/lever, wooden chest; zero text labels needed. |
| 2. Is it complete? | Yes | `win.mp4`, `win_ur5e_allegro.mp4`, `win_tidybot.mp4` — all 3 robots play the entire Day-1 opening from empty hands to crafted & closed Wooden Door + 4 sealed walls before first nightfall. |
| 3. Is everything there that matters? | Yes | 54% of the 12-item Day-1 checklist is kept/changed (Wooden Door 2-log crafting cost, Crafting Bench prerequisite, hinged door closing, 4 walls, finite timber budget, dusk cutoff); nothing that determines win/loss is omitted. |
| 4. Does the robot do the real work? | Yes | `robot1_work.png`, `robot2_work.png`, `robot3_work.png`, `win.mp4`, `win_ur5e_allegro.mp4`, `win_tidybot.mp4` — all 3 wheeled robots drive 45–50 m, lift/carry logs & door via bilateral friction contact, pull the hinged craft lever, mount the door, and swing it shut. |
| 5. Does it count like the game? | No | `RULES.md` — *Minecraft* Survival is un-scored (survive night 1), whereas this task introduces milestone points (`0..1000`) and `+25 pt` optional bolsters to evaluate long-horizon planning. |
| 6. Are the materials real? | Yes | `scene.png`, `closeup.png` — 7 Poly Haven CC0 1K PBR diffuse textures (oak planks, rough bark, worn wood, cobblestone, mossy rock, steel, rusty iron) + 3 procedural textures; no large flat-color surfaces. |
| 7. Is the light real? | Yes | `scene.png`, `robot1_work.png`, `robot2_work.png` — directional late-afternoon sun + localized torch/lantern point lights (`attenuation="1.0 0.18 0.06"`), crisp grounded shadows, clear visibility throughout. |
| 8. Are the shapes real? | No | `closeup.png`, `results/wrist.png` — logs and Wooden Door carry synthetic brass grasp handle bars and status-LED spheres for robotic grasping and HUD clarity; trees are intentionally voxel-cubic. |
| 9. Is the place finished? | Yes | `scene.png` — fenced clearing bounded by forest trees, finished cabin roof/chimney/interior floor behind doorway and wall bays, cobblestone path, crafting bench props, boulder, and chest. |
| 10. Does the model see the same? | Yes | `v2/model_view.png`, `results/wrist.png` — `main_cam` and `wrist_cam` render through the exact same live MuJoCo 4.2.0 EGL renderer as all stills/videos, clearly framing the fingers and brass handle bar. |

Faults found:
- Three rule-driven object appearance/vanishing transitions (`door_crafted`, `door_hung`, `reserve_timber_replenished`) exist by design and are transparently disclosed in `RULES.md`; all manipulation uses real MuJoCo contact with zero welds or carry teleportation.

Missing in the table of `RULES.md`:
- Crafting a bed, torches, or stone/wooden tools, and hostile nightfall mobs / player health are summarized in one combined "Left out" row rather than separate individual lines.

Not shown, or not checked:
- Playing the winning or losing plans inside the commercial *Minecraft* client, training or evaluating a learned/VLM policy from pixels, or deploying on physical robot hardware.
