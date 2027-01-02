# Notes

For the next person or assistant who works on `fall-guys-egg-scramble-ur5e-allegro`.

## The brief

- **Game & part**: *Fall Guys* — **Egg Scramble** (Robot 2 variant sharing the exact arena, procedural seeds, Rival Red Raider, rules, scoring, and policies with [`tasks/fall-guys-egg-scramble`](../fall-guys-egg-scramble)): collect regular 1-pt White Eggs (`7`) and gleaming 5-pt Golden Eggs (`2`, total `17 pts`) from the central pit into the recessed West Blue Team Nest before the official 2-minute (`120 s`) timer expires while competing head-to-head against the autonomous physical Rival Red Raider (`East Red Nest`), then press the Blue Nest Score-Lock Buzzer once all 9 eggs are nested.
- **Ability**: `Awareness of others` (`catalog.csv` ID `fall-guys`).
- **Robot**: `{"base": "wheeled", "hand": "dexterous", "robots": 1}` — Universal Robots UR5e 6-DOF arm + Wonik Allegro Right 16-DOF 4-finger dexterous hand (`google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, BSD-3-Clause) mounted on the identical `0.48 m × 0.48 m` wheeled mobile rover base.
- **Plans sharing identical skills** (byte-for-byte identical `policies/plans.py` to Robot 1):
  - `win` (`counter_rival_scramble`): Reads Rival's visible position, contests 5-pt Golden Eggs first while routing/yielding around Rival, then sweeps uncontested White Eggs and presses the Blue Nest buzzer.
  - `lose` (`ignore_rival_scramble`): Identical skills, differs ONLY by ignoring Rival — picks nearest 1-pt White Eggs first while Rival sweeps both 5-pt Golden Eggs (`0/16`); wins `16/16` (`17.0 pts`, `100%`) when `rival_raider` is off.
  - `shortcut` (`fling_eggs_into_nest`): Grasps eggs by bilateral 4-finger Allegro pinch, then uses a running base surge + planar X-Z overhand UR5e catapult whip (`pan=pi, wrist_2=-pi/2`) from `x = -1.92 m` to fling eggs ballistically over the `0.135 m` Blue Nest rim -> blocked by `egg_thrown` (`0/16`), and succeeds cleanly (`14.0 pts`, `82.35%`, `70.32 s`) when `egg_thrown` is switched off.
- **Left out**: Egg stealing out of already-settled nests, 3-team 30-player crowd collisions, diving/jumping actuators.

## Measurements of the robot (empty-scene & in-arena verification)

| Measure | Value | Compared with |
|---|---|---|
| UR5e arm horizontal reach `r_max` | `0.85 m` spherical (`0.62 m` over Blue Nest rim from `stand_x = -2.42 m` to `drop_x = -3.04 m`; collision-free grasp sweet spot `d in [0.54, 0.62] m` with `0/7` self-collisions and `< 2.1 mm` IK error) | Universal Robots UR5e nominal `0.850 m` reach |
| Wonik Allegro 4-finger aperture | `204 mm` open (`Q_AL_OPEN`), `233 mm` hyper-extended release (`Q_AL_RELEASE`), `8.6–22 mm` closed pinch (`Q_AL_CLOSE`) clamping `36 mm` flush egg pinch neck | Wonik Allegro Right 16-DOF hand (`4` fingers × `4` joints, `±1.1 Nm` per joint) |
| Bilateral contact grasp gate | Strict physical contact: `thumb_con >= 1` (`th_*` geoms) AND `finger_con >= 1` (`ff_*`/`mf_*`/`rf_*` geoms) + `z > 0.025 m` + active finger flexion (`> 0.45 rad`) | Zero weld constraints, zero gluing, zero teleportation |
| Egg mass vs payload | `0.35 kg` White Egg, `0.50 kg` Golden Egg | UR5e `5.0 kg` arm payload / Allegro `1.5–3.0 kg` hand grip payload (`3–6x` safety margin) |
| Blue mobile base speed & footprint | `1.48 m/s` unloaded, `1.22 m/s` loaded, `2.40 / 1.65 rad/s` yaw; `0.48 m × 0.48 m` chassis, A* static clearance `0.38 m` | Identical to Robot 1 (`fall-guys-egg-scramble`) |
| Control & physics timestep | `dt = 0.002 s` (`500 Hz` physics), `5` substeps = `100 Hz` control; `~3.8–4.8 s` CPU wall time per trial | Runs 64–80 trials headlessly on CPU in `< 2 min` on 8–16 cores |

## Failed, and why

1. **Reflected palm-down rotation matrix (`det = -1`) in initial IK**: Starting with `[[0, 0, 1], [0, -1, 0], [-1, 0, 0]]` produced a reflection (`det = -1`) rather than an SO(3) rotation, driving DLS IK into a 90°-rotated stationary point (`Re - Re.T == 0`) that smashed fingers into egg crowns (`5/9` grasps failed). Fixed by using the right-handed SO(3) matrix `_rot_z(yaw) @ [[0, 0, 1], [0, 1, 0], [-1, 0, 0]]` (`det = +1`), aligning `palm +X = world -Z`, fingers along `+yaw`, and thumb along `-yaw`.
2. **UR5e `wrist_2` forearm self-collision on `dyaw in [-90°, -45°]`**: Selecting raw `eyaw` caused `wrist_2` (`-3.2..-2.3 rad`) to hit `forearm_link` on roughly a quarter of random egg orientations (`white_4`, `white_5`). Fixed by exploiting the egg neck's 180° pinch symmetry to pick the `eyaw` closest to `robot_yaw + pi/3`, mathematically keeping `dyaw in [-30°, +150°]` and `wrist_2 in [-1.9, +1.4]` with `0` forearm collisions.
3. **Allegro thumb hooked eggs back out of Blue Nest during deposit release**: `Q_AL_RELEASE` with `tha0 = 0.55` and straight fingers (`0.0`) left the thumb partially under the egg's neck while releasing at `z = 0.235 m`, lifting `gold_1` (`win s=113`) and `white_0` (`lose_rule_off s=112`) right back out of Blue Nest (`z: 0.058 -> 0.485 m`). Fixed by lowering release height to `z = 0.210 m` and hyper-extending all 4 digits to their open stops (`Q_AL_RELEASE`: fingers `[-0.18, -0.16, -0.20]`, thumb `[0.28, -0.09, -0.17, -0.21]`, `233 mm` span).
4. **Centrifugal slip / carry overhang (`0.719 m`) causing mid-carry drops & false `egg_thrown`**: An initial outstretched `Q_CARRY` (`horiz = 0.719 m, z = 0.584 m`) clipped obstacles on turns, while an overly tucked `Q_CARRY` (`horiz = 0.48 m`, `> 1.0 rad` jump from `q_lift`) whipped eggs out at `> 0.90 m/s` (`win s=100, 110, 112`). Fixed with straight-down moderate `Q_HOME = [2.72, -1.35, 2.25, 2.10, -1.15, 1.57]` and `Q_CARRY = [2.70, -1.45, 2.20, 2.20, -1.15, 1.57]` (`horiz = 0.600 m, z = 0.661 m, down = -0.982`, preserving `wrist_2` from `q_lift`), eliminating false `egg_thrown` across all 48 non-shortcut declared trials (`0/48`).
5. **Close-range self-collision (`d < 0.50 m`) & fallen-egg thumb clearance (`win s=114`, `win s=212, 214`)**: Approaching closer than `0.50 m` caused arm-chassis self-collision, and `Q_AL_OPEN` placed the thumb tip `31 mm` below `grip_site`, clipping fallen eggs lying at `z = 0.076 m`. Fixed by setting `stand_r = 0.56 m` aimed at `grasp_sid`, micro-repositioning whenever `d_grasp not in [0.51, 0.66]`, and descending with `Q_AL_RELEASE` (`thumb +31 mm above grip_site`) + `z_off = +0.010 m` when an egg is knocked onto its side (`R_egg[2,2] < 0.55`), bringing declared `win`, `lose`, and `lose_rule_off` to `0/48` timeouts and `0/48` prohibited events.
6. **`wrist_cam` initially aimed at sky & `robot2_work.png` arm occlusion**: Flipped `wrist_cam` `xyaxes` X-axis sign to `0 -1 0 -0.555 0 0.832` so the live palm camera looks straight down onto the Golden Egg; re-framed `robot2_work.png` from `-55°` azimuth so all 3 articulated Allegro fingers and opposing thumb are cleanly visible pinching the Golden Egg crown with zero forearm occlusion.

## Self-audit (10 questions per `skills/game2sim/references/review.md`)

Level 5 of 5. Pictures 2 of 5. Close to the game: 67% (8 lines kept, 4 changed, 3 missing).
Robots: (1) Franka Emika Panda 7-DOF arm + 2-finger parallel-jaw gripper on a wheeled base (`tasks/fall-guys-egg-scramble`, all 80 trials played and strictly verified); (2) Universal Robots UR5e 6-DOF arm + Wonik Allegro Right 16-DOF 4-finger dexterous hand on a wheeled base (`tasks/fall-guys-egg-scramble-ur5e-allegro`, all 80 trials played and strictly verified); a third distinct robot model is queued as the next commit to this PR.
What is good: Both robot variants play the complete head-to-head Egg Scramble round under pure MuJoCo 4.2.0 contact physics with zero welds or teleportation, share identical layouts/rules/policies, render all policy views and videos from one live MuJoCo EGL renderer, and cleanly separate awareness-of-others (`win` 16/16 vs `lose` 0/16 vs `lose_rule_off` 16/16 vs `shortcut` 0/16).
What to change first:
1. Solid flat-color rigid meshes on eggs, bumper pylons, Rival Red Raider, and rover chassis (`closeup.png`, `robot1_work.png`, `robot2_work.png`) — add procedural surface micro-textures and subtle edge wear/roughness variation to pass Question 6.
2. Pixelated shadow-map edges on the stadium floor (`robot1_work.png`, `model_view.png`) and bare gradient skybox outside the walls (`scene.png`, `closeup.png`) — increase MuJoCo shadow map resolution with softer multi-lamp studio lighting and add a surrounding Fall Guys stadium crowd/dome bowl to pass Questions 7 and 9.
3. Add a third distinct robot model folder (required by updated `references/robot.md#three-robots`) so at least three robot models play the full trial suite.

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
| Carrying and placing eggs physically into team nest | Pure-contact gripper / 4-finger dexterous grasp & rim-over placement | kept |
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
| 1. Would a player recognize it? | Yes | `scene.png` shows the pastel Fall Guys checkerboard stadium, central gold-ringed sunburst pit filled with plump White & Golden Eggs, pink/yellow foam pylons, and opposing recessed stepped Blue & Red nests without relying on text signs (minor flaw: 2 nests instead of 3 and wheeled robots instead of beans). |
| 2. Is it complete? | Yes | `win.mp4` (`0:00–0:54`) and `win_ur5e_allegro.mp4` (`0:00–0:54`) play full rounds from `2:00` kickoff through Golden/White egg collection to Blue Nest Score-Lock Buzzer qualification (`round_qualified`), and `lose.mp4` plays through to `eliminated_outscored`. |
| 3. Is everything there that matters? | Yes | `10.0 / 15` (`67% >= 50%`) of the level mechanics are kept or faithfully adapted, and every win/loss driver (`1 pt`/`5 pt` eggs, `120 s` timer, Golden-Egg-hunting opponent, bump-drop fumble, recessed nest rims) is active (`env/rules.py` lines 1–195). |
| 4. Does the robot do the real work? | Yes | `robot1_work.png`, `robot2_work.png`, `win.mp4`, and `win_ur5e_allegro.mp4` show both wheeled robots navigating the stadium, routing around Rival, grasping egg crowns by real bilateral contact (`env/sim.py` lines 900–916), carrying over the `0.135 m` nest rim, and physically depressing the buzzer. |
| 5. Does it count like the game? | Yes | `win.mp4` (`0:08` `+5` gold, `0:18` `+5` gold, `0:27–0:44` `+1` whites -> `14–3` win), `win_ur5e_allegro.mp4` (`14–3` win), and `lose.mp4` (`7–10` loss as Rival scores both Golden Eggs) show points won and lost on both the HUD and scoreboard LEDs. |
| 6. Are the materials real? | No | While floor tiles, striped walls, and nest basins are procedurally textured (`env/scene.py` lines 36–142), the egg shells, foam pylons, Rival Raider, and rover chassis in `closeup.png`, `robot1_work.png`, and `robot2_work.png` are smooth uniform single-color surfaces; needs procedural micro-textures/roughness variation for a yes. |
| 7. Is the light real? | No | Visibility is clear across the arena (`scene.png`), but MuJoCo shadow maps show blocky/stair-stepped edges on the floor (`robot1_work.png`, `model_view.png`) and there are no visible overhead stadium light fixtures casting the shadows; needs higher-resolution soft shadows and studio fixtures for a yes. |
| 8. Are the shapes real? | Yes | Franka Panda, UR5e arm, and Wonik Allegro 16-DOF hand use official `mujoco_menagerie` meshes (`robot1_work.png`, `robot2_work.png`), eggs have sculpted ellipsoid bodies with bands (`closeup.png`), and recessed nests have multi-stepped tiers (`scene.png`), though rover chassis and egg grasp crests are stylized geometric shapes. |
| 9. Is the place finished? | No | Inside the stadium walls everything is complete (`scene.png`), but outside the low walls the arena floats against an empty purple-gradient skybox void (`scene.png`, `closeup.png`); needs an enclosing Fall Guys stadium bowl / crowd stands for a yes. |
| 10. Does the model see the same? | Yes | `model_view.png` (`env/agent.py` lines 163–164, `env/sim.py` `render_camera()`) uses the exact same live MuJoCo 4.2.0 EGL renderer for both policy observations and videos, and `wrist_cam` clearly frames the Golden Egg crown right below the hand. |

Faults found:
- Fewer than three robot models currently play the level (2 models implemented and verified: Franka Panda + UR5e+Allegro; Robot 3 queued as the next commit to this PR).
- Solid flat-color surfaces on eggs/pylons/rovers, aliased floor shadow edges, and an open skybox void outside the stadium walls (Questions 6, 7, 9 above).
- Previously counted grasping and placing as kinds of action in Robot 1's v1 README; fixed in both READMEs and the PR form to report only non-pick-and-place action kinds (`driving / dynamic Rival-avoidance` and `pressing`).
- All other checked faults are clean: zero welds/gluing/teleportation, named real `mujoco_menagerie` robots, single live MuJoCo EGL renderer, real `0.58–3.22 m` procedural seed variation (`scan_layouts.py` 216/216 clean), full 20 Hz `qpos`/`qvel` state recordings for every seed and robot, and fresh code hashes passing `check_task.py --strict`.

Missing in the table of `RULES.md`:
- `RULES.md` "Kept, changed, left out" summarizes the level into 8 consolidated rows (`3` kept, `3` changed, `2` left out) and omits explicit separate rows for the foam bumper pylons, LED scoreboard arches, and 3-team-to-2-team qualification shift (all documented in `RULES.md` narrative sections and itemized in the 15-row table above).

Not shown, or not checked:
- None of the plans were played inside the commercial *Fall Guys* game client; only the official *Fall Guys* Wiki and IGN rules were checked against simulation.
- A learned VLM policy has not been trained/evaluated end-to-end on the task yet (only `env/agent.py` schema/observation unit tests and deterministic scripted reference plans were run).
- Robot 3 folder is not yet committed in this pass.
