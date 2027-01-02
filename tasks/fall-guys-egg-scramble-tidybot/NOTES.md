# Notes

For the next person or assistant who works on `fall-guys-egg-scramble-tidybot`.

## The brief

- **Game & part**: *Fall Guys* — **Egg Scramble** (Robot 3 variant sharing the exact arena, procedural seeds, Rival Red Raider, rules, scoring, and policies with [`tasks/fall-guys-egg-scramble`](../fall-guys-egg-scramble) and [`tasks/fall-guys-egg-scramble-ur5e-allegro`](../fall-guys-egg-scramble-ur5e-allegro)): collect regular 1-pt White Eggs (`7`) and gleaming 5-pt Golden Eggs (`2`, total `17 pts`) from the central pit into the recessed West Blue Team Nest before the official 2-minute (`120 s`) timer expires while competing head-to-head against the autonomous physical Rival Red Raider (`East Red Nest`), then press the Blue Nest Score-Lock Buzzer once all 9 eggs are nested.
- **Ability**: `Awareness of others` (`catalog.csv` ID `fall-guys`).
- **Robot**: `{"base": "wheeled", "hand": "gripper", "robots": 1}` — **Stanford TidyBot** (native Stanford holonomic mobile base + **Kinova Gen3 7-DOF arm** + **Robotiq 2F-85 2-finger parallel gripper**, `google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, MIT License).
- **Plans sharing identical skills** (byte-for-byte identical `policies/plans.py` to Robots 1 & 2):
  - `win` (`counter_rival_scramble`): Reads Rival's visible position, contests 5-pt Golden Eggs first while routing/yielding around Rival, then sweeps uncontested White Eggs and presses the Blue Nest buzzer.
  - `lose` (`ignore_rival_scramble`): Identical skills, differs ONLY by ignoring Rival — picks nearest 1-pt White Eggs first while Rival sweeps both 5-pt Golden Eggs (`0/16`); wins `16/16` (`17.0 pts`, `100%`) when `rival_raider` is off.
  - `shortcut` (`fling_eggs_into_nest`): Grasps eggs by bilateral Robotiq 2F-85 silicone pad friction, then uses a running base surge + planar X-Z overhand Kinova Gen3 catapult whip (`j1=0, j3=pi, j5=0`) from `x = -1.45 m` to fling eggs ballistically over the `0.135 m` Blue Nest rim -> blocked by `egg_thrown` (`0/16`, `16/16` `egg_thrown`), and succeeds cleanly (`15.0 pts`, `88.24%`) when `egg_thrown` is switched off.
- **Left out**: Egg stealing out of already-settled nests, 3-team 30-player crowd collisions, diving/jumping actuators.

## Measurements of the robot (empty-scene & in-arena verification)

| Measure | Value | Compared with |
|---|---|---|
| Base footprint & bumper clearance | `0.568 m × 0.568 m` (`tb_bumper` half-width `0.241–0.284 m`, bottom `z = 0.0266 m` flush above floor) | Official Stanford TidyBot holonomic base (`google-deepmind/mujoco_menagerie@75baad4273c9baa79bbafd158a96098831a96b3a`) |
| Kinova Gen3 7-DOF arm reach `r_max` | `0.90 m` spherical (empty-scene floor `z = 0.045 m` IK err `0.28 mm` to high shelf `z = 1.25 m` IK err `0.48 mm`; in-arena egg crown `d = 0.50 m` IK err `1.89 mm`, Blue Nest rim drop `d = 0.62 m` IK err `2.36 mm`, Buzzer `d = 0.56 m` IK err `1.73 mm`) | Kinova Gen3 7-DOF nominal `0.902 m` reach |
| Continuous joints | `tb_joint_1`, `tb_joint_3`, `tb_joint_5`, `tb_joint_7` are unlimited continuous hinges (`jnt_limited=0`); IK uses `mujoco.mj_fwdPosition` and shortest-branch angular unwrapping | Kinova Gen3 7-DOF specification |
| Robotiq 2F-85 4-bar parallel gripper | `83.8 mm` open (`ctrl=0`), `6.3 mm` closed (`ctrl=255`), clamping `36 mm` upright / `72 mm` fallen egg crown neck; `forcerange=[-20, 20]` (`~80–110 N` real grip force), silicone pad friction `1.1–1.2` | Official Robotiq 2F-85 datasheet (`20–235 N`, `85 mm` stroke) |
| Bilateral contact grasp gate | Strict physical contact: `tb_left_pad` AND `tb_right_pad` touching egg + `z > 0.025 m` + `grip_cmd > 60` | Zero weld constraints, zero gluing, zero teleportation |
| Measured payload vs egg mass | Empty-scene `1.5 kg` floor cube picked cleanly (`L=2, R=2`), carried `1.3 m` at `1.1 m/s` (`0` slip); arena eggs `0.35 kg` White / `0.50 kg` Golden (`3–4.3x` safety margin) | Kinova Gen3 `4.0 kg` continuous payload |
| Blue mobile base speed & timestep | `1.48 m/s` unloaded, `1.22 m/s` loaded, `2.40 / 1.65 rad/s` yaw; `dt = 0.002 s` (`500 Hz` physics / `100 Hz` control); empty-scene `~9.3 ms / 1,000 steps`, full arena trial `~3.8–5.0 s` on 1 CPU core | Identical speed caps to Robots 1 & 2 |

## Failed, and why

1. **Robotiq 2F-85 pad-opening axis & horizontal default `Q_HOME`**: Probing `tidybot.xml` before writing `env/sim.py` showed that `tb_base` (`quat="0 -1 1 0"`) + `grip_site` (`quat="0 1 0 0"`) aligns `tb_left_pad - tb_right_pad` along `grip_site`'s **+X axis** (not ±Y) under `_hand_down_mat(yaw)`, and that the Menagerie default `Q_HOME` points the gripper horizontally forward (`site_z = [+1, 0, 0]`). Fixed by aligning `_hand_down_mat(eyaw)` directly with the egg's 36 mm neck normal and defining symmetric planar palm-down `Q_HOME = [0, 0.40, pi, -1.60, 0, -1.14, 0]` (`z = 0.566 m, site_z = -Z`) and `Q_CARRY = [0, 0.35, pi, -1.65, 0, -1.14, 0]` (`horiz = 0.431 m, z = 0.573 m`), while preserving `tb_joint_7` on tuck-to-carry so the wrist never spins an egg.
2. **Protruding decorative chassis stripes on rounded TidyBot corners (`robot3_work.png` visual check)**: Initial `0.34 m` wide team stripes clipped out past TidyBot's rounded `tb_body` corners in our pre-trial visual inspection. Removed them completely so TidyBot retains its clean, authentic Stanford Menagerie geometry, and widened `wrist_cam` `fovy` from `41.8°` to `64°` so the entire Golden Egg and pit context sit cleanly in frame.
3. **Ballistic shortcut launch point too close to Blue Nest deposit zone (`15/16` uncaught in initial diagnostic)**: Launching from `x = -1.92 m` (copied from Franka Panda) allowed the longer `0.90 m` Kinova Gen3 arm to reach past `x = -2.93 m` (`< deposit_zone_x_max = -2.62 m`) before the Robotiq jaws finished opening (`vh = 4.7–5.8 m/s`). Fixed by launching from `x = -1.45 m` so release occurs cleanly outside the deposit zone (`x ~ -2.38 m > -2.62 m`), bringing `shortcut` to `0/16` completed (`16/16` `egg_thrown`) while `--off egg_thrown` still scores `15.0 pts` (`88.24%`) in `68.6–101.6 s`.
4. **Fallen-egg floor clearance on `lose` seed 110**: After a Rival bump-drop knocked `white_0` onto its side, descending to `z_off = +0.002 m` scraped the silicone pad tips against the floor, causing `lose 110` to time out at `120.0 s`. Raising fallen-egg descent offset to `z_off = +0.012 m` fixed `lose 110` cleanly (`104.17 s`, `eliminated_outscored`), giving `0/48` timeouts across all declared `win`, `lose`, and `lose_rule_off` trials.

## Self-audit (10 questions per `skills/game2sim/references/review.md`)

Level 5 of 5. Pictures 2 of 5. Close to the game: 67% (8 lines kept, 4 changed, 3 missing).
Robots (3 distinct models, 2 distinct hand types — all 240 trials across 3 folders played and strictly verified):
1. **Franka Emika Panda** — 7-DOF arm + Panda Hand 2-finger parallel gripper on wheeled rover (`tasks/fall-guys-egg-scramble`, `{"base": "wheeled", "hand": "gripper", "robots": 1}`).
2. **Universal Robots UR5e + Wonik Allegro Right Hand** — 6-DOF arm + 16-DOF 4-finger dexterous hand on wheeled rover (`tasks/fall-guys-egg-scramble-ur5e-allegro`, `{"base": "wheeled", "hand": "dexterous", "robots": 1}`).
3. **Stanford TidyBot** — holonomic wheeled mobile base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 2-finger parallel gripper (`tasks/fall-guys-egg-scramble-tidybot`, `{"base": "wheeled", "hand": "gripper", "robots": 1}`).

What is good: All three distinct robot models play the exact same head-to-head *Fall Guys: Egg Scramble* arena under pure MuJoCo 4.2.0 contact physics with zero welds or teleportation, share byte-for-byte identical rules, seeds, Rival Red Raider, and policies, render all policy camera views and showcase videos from one live MuJoCo EGL renderer, and cleanly separate awareness-of-others across all 3 robots (`win` 16/16 vs `lose` 0/16 vs `lose_rule_off` 16/16 vs `shortcut` 0/16).
What to change first:
1. Solid flat-color rigid meshes on eggs, foam bumper pylons, Rival Red Raider, and rover chassis (`closeup.png`, `robot1_work.png`, `robot2_work.png`, `robot3_work.png`) — add procedural surface micro-textures and subtle edge wear/roughness variation to pass Question 6.
2. Pixelated shadow-map edges on the stadium floor (`robot1_work.png`, `robot3_work.png`, `model_view.png`) and bare gradient skybox outside the walls (`scene.png`, `closeup.png`) — increase MuJoCo shadow resolution with softer studio lights and add an enclosing Fall Guys stadium bowl/crowd stands to pass Questions 7 and 9.
3. Expand non-pick-and-place action diversity beyond navigation/evasive yielding and buzzer pressing (e.g., adding a movable spring-loaded gate or bumper lever) if a stricter 3-distinct-mechanism threshold is required alongside awareness-of-others.

### Level comparison against *Fall Guys: Egg Scramble*

| In the game | In the task | Result |
|---|---|---|
| Central circular pit where eggs spawn at round start | Procedural sunburst central pit with randomized egg spawns | kept |
| Regular White Eggs worth `1` point | White Eggs worth `1` pt (`7` eggs scaled from `43`) | kept |
| Rare Golden Eggs worth `5` points | Gleaming Golden Eggs worth `5` pts (`2` eggs scaled from `3`) | kept |
| Official 2-minute (`120 s`) match timer | Exact `120.0 s` round clock (`\lambda = 1.00`) | kept |
| Recessed team nests with raised rim and stepped tiers | Recessed West Blue & East Red terraced nests (`0.135 m` rim) | kept |
| Live score tally & match clock display | On-screen HUD + 7-bulb Blue/Red scoreboard LED arches | kept |
| Arena bumper obstacles obstructing straight runs | Two procedural pink/yellow foam bumper pylons | kept |
| Carrying and placing eggs physically into team nest | Pure-contact parallel gripper / 4-finger dexterous grasp & rim-over placement | kept |
| Two opposing multi-player squads chasing Golden Eggs | One autonomous physical Rival Red Raider robot targeting Golden Eggs first | changed |
| Grab/bump knock-loose dropping carried eggs | Sustained physical Rival-Blue contact triggers `rival_bump_drop` (`0.65 s` stagger) | changed |
| Round runs full 2:00 timer regardless of egg state | Added physical Blue Nest Score-Lock Buzzer (`>= 28 mm` press) to close settled rounds cleanly | changed |
| Three-team elimination (lowest of 3 eliminated) | Two-team head-to-head qualification (`blue_score > red_score`) | changed |
| Stealing eggs already settled in an opponent's nest | Not there (nests lock settled eggs for monotonic scoring) | missing |
| Jumping, diving, and dive-throwing eggs | Not there (wheeled robots; throwing blocked by `egg_thrown`) | missing |
| 30-bean crowd ragdoll collisions | Not there (1v1 physical robots) | missing |

### Ten questions

| Question | Yes or no | What shows it |
|---|---|---|
| 1. Would a player recognize it? | Yes | `scene.png` and `preview.png` show the pastel Fall Guys checkerboard stadium, central gold-ringed sunburst pit filled with plump White & Golden Eggs, pink/yellow foam pylons, and opposing recessed stepped Blue & Red nests without relying on text signs. |
| 2. Is it complete? | Yes | `win.mp4`, `win_ur5e_allegro.mp4`, and `win_tidybot.mp4` play full rounds from `2:00` kickoff through Golden/White egg collection to Blue Nest Score-Lock Buzzer qualification (`round_qualified`), and `lose.mp4` plays through to `eliminated_outscored`. |
| 3. Is everything there that matters? | Yes | `10.0 / 15` (`67% >= 50%`) of the level mechanics are kept or faithfully adapted, and every win/loss driver (`1 pt`/`5 pt` eggs, `120 s` timer, Golden-Egg-hunting opponent, bump-drop fumble, recessed nest rims) is active (`env/rules.py` lines 1–195). |
| 4. Does the robot do the real work? | Yes | `robot1_work.png`, `robot2_work.png`, `robot3_work.png`, and all 3 winning videos show all three wheeled robots navigating the stadium, routing around Rival, grasping egg crowns by strict bilateral contact (`env/sim.py`), carrying over the `0.135 m` nest rim, and physically depressing the buzzer. |
| 5. Does it count like the game? | Yes | All 3 winning videos (`14–15 pts` vs Red `2–3 pts`) and `lose.mp4` (`7–10` loss as Rival scores both Golden Eggs) show points won and lost live on both the HUD and scoreboard LEDs. |
| 6. Are the materials real? | No | While floor tiles, striped walls, and nest basins are procedurally textured (`env/scene.py`), the egg shells, foam pylons, Rival Raider, and chassis meshes (`closeup.png`, `robot1_work.png`, `robot2_work.png`, `robot3_work.png`) are smooth uniform surfaces; needs procedural micro-textures/roughness variation for a yes. |
| 7. Is the light real? | No | Visibility is clear across the arena (`scene.png`), but MuJoCo shadow maps show blocky/stair-stepped edges on the floor (`robot1_work.png`, `robot3_work.png`, `model_view.png`) and there are no visible overhead stadium light fixtures casting the shadows. |
| 8. Are the shapes real? | Yes | Franka Panda, UR5e + Wonik Allegro 16-DOF hand, and Stanford TidyBot (holonomic base + Kinova Gen3 + Robotiq 2F-85) use official `mujoco_menagerie` meshes (`robot1_work.png`, `robot2_work.png`, `robot3_work.png`), eggs have sculpted ellipsoid bodies with bands (`closeup.png`), and recessed nests have multi-stepped tiers (`scene.png`). |
| 9. Is the place finished? | No | Inside the stadium walls everything is complete (`scene.png`), but outside the low walls the arena floats against an empty purple-gradient skybox void (`scene.png`, `closeup.png`); needs an enclosing Fall Guys stadium bowl / crowd stands for a yes. |
| 10. Does the model see the same? | Yes | `model_view.png` and `results/wrist.png` (`env/agent.py`, `env/sim.py` `render_camera()`) use the exact same live MuJoCo 4.2.0 EGL renderer for both policy observations and showcase videos, and `wrist_cam` cleanly frames the Golden Egg below the gripper. |

Faults found:
- Solid flat-color surfaces on eggs/pylons/rovers, aliased floor shadow edges, and an open skybox void outside the stadium walls (Questions 6, 7, 9 above).
- Without counting grasping or placing, the winning plan's non-pick-and-place actions are holonomic arena driving, dynamic Rival-avoidance yielding, and physical buzzer pressing (`RULES.md` and `README.md` document this transparently without inflating pick/place sub-steps).
- All other checked faults are clean: 3 distinct real `mujoco_menagerie` robot models across 2 hand types (parallel gripper + 16-DOF dexterous hand), zero welds/gluing/teleportation, single live MuJoCo EGL renderer, real `0.58–3.22 m` procedural seed variation (`scan_layouts.py` 216/216 clean), full 20 Hz `qpos`/`qvel` state recordings for every seed and robot, and fresh code hashes passing `check_task.py --strict` on all 3 folders.

Missing in the table of `RULES.md`:
- `RULES.md` "Kept, changed, left out" summarizes the level into 8 consolidated rows (`3` kept, `3` changed, `2` left out) and omits explicit separate rows for the foam bumper pylons, LED scoreboard arches, and 3-team-to-2-team qualification shift (all documented in `RULES.md` narrative sections and itemized in the 15-row table above).

Not shown, or not checked:
- None of the plans were played inside the commercial *Fall Guys* game client; only the official *Fall Guys* Wiki and IGN rules were checked against simulation.
- A learned VLM policy has not been trained/evaluated end-to-end on the task yet (only `env/agent.py` schema/observation unit tests and deterministic scripted reference plans were run).
