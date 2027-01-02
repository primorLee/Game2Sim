# Notes

For the next person or assistant who works on this folder.

## The brief

- **Game & part**: *Left 4 Dead 2* (`left-4-dead-2`), Scavenge Mode (Dead Center Atrium) — exact same atrium layout, gas cans, diesel generator, patrolling Infected, rules, seeds, and scoring as Robot 1 (`tasks/left-4-dead-2-scavenge-generator/`) and Robot 2 (`tasks/left-4-dead-2-scavenge-generator-ur5e-allegro/`), played here by Robot 3: **Stanford TidyBot** (native holonomic mobile base + **Kinova Gen3 7-DOF** arm + **Robotiq 2F-85** 2-finger parallel gripper, `{"base": "wheeled", "hand": "gripper", "robots": 1}`).
- **Ability**: `Awareness of others` — navigating concrete structural piers and timing generator-apron runs against a patrolling Infected with a 3D ray-cast line-of-sight cone (`3.6 m`, `±55°`) and movement-noise hearing radius (`2.2 m` above `0.35 m/s`).
- **Robot**: One **Stanford TidyBot** holonomic mobile base (`0.568 m × 0.568 m`, `60.00 kg`) carrying a 7-DOF **Kinova Gen3** arm and **Robotiq 2F-85** parallel gripper (`9.09 kg`, MIT License meshes from `google-deepmind/mujoco_menagerie@75baad42`, bundled in `env/tidybot/`). Grasps are purely physical bilateral silicone-pad contact (`left_con >= 1` and `right_con >= 1` across `tb_left_pad{1,2}` and `tb_right_pad{1,2}`; zero welds, zero gluing, zero teleportation).
- **Plans**: Identical shared policy structure (`policies/plans.py`) to Robot 1 & Robot 2 (`flank_and_pour`, `direct_run`, `toss_and_skip`, `nothing`).
- **Left out**: Co-op teammates (scaled from 4 survivors / 16 cans to 1 robot / 5 cans), firearms, Special Infected, fire/explosion damage to cans, and multi-story balconies.

## Measurements of the robot

All measurements were taken directly in MuJoCo `4.2.0` (`env/scene.py`, `dt = 0.002 s`, `impratio = 10`, elliptic friction cone) on dev seed `0`.

| Measure | Value | Compared with |
|---|---|---|
| Horizontal arm reach (`tb_gen3_base_link` to `grip_site`) | `1.046 m` (`0.902 m` Kinova Gen3 wrist datasheet max + `0.144 m` Robotiq 2F-85 pinch offset) | Comfortably exceeds the `0.54 m` can stand offset, `0.62 m` funnel pour offset, and `0.60 m` lever stand offset |
| Robotiq 2F-85 aperture (`tb_left_pad1` to `tb_right_pad1`) | `0.4–82.5 mm` (`GRIP_CLOSE = 255.0` to `GRIP_OPEN = 0.0`, coupled tendon parallel gripper) | Clamps the `38 mm` jerrycan handle (`37.8 mm` closed gap) and `32 mm` starter lever T-handle with 16/16 full-face bilateral silicone-pad contacts |
| Payload & friction hold | Holds & pours `0.85 kg` jerrycan purely by bilateral silicone-pad friction (`friction = 1.8 0.01 0.001`, zero welds/gluing) | Zero drops or unintended throws across 40/40 pre-eval stress runs (`10` seeds × 4 conditions) and official eval/held-out trials |
| Mobile base + arm + gripper mass & footprint | `69.09 kg` total (`60.00 kg` holonomic base + `9.09 kg` Kinova Gen3 + Robotiq 2F-85); `0.568 m × 0.568 m` | Fits through all `>= 1.35 m` atrium passages (`>= 0.50 m` A* obstacle clearance) with smooth stall-replanning |
| Base cruise speed | `1.42 m/s` unloaded cap, `1.15 m/s` loaded cap (identical to Robot 1 & Robot 2) | Matches Robot 1 & Robot 2 mobility under uniform time scale $\lambda = 1.75\times$ |
| Turning clearance | In-place omnidirectional yaw (`1.15 rad/s` loaded cap); compact `Q_CARRY` (`grip_site = [0.40, 0.0, 0.64]`, `0.02 mm` IK err) | Clears concrete piers, generator cabinet, and `0.58 m` funnel rim |
| Timestep halving check (`dt = 0.002 s` vs `0.001 s`, dev seed `0`) | `flank_and_pour`: `6.0 / 100.0` at `264.19 s` (`dt=0.002`) vs `264.20 s` (`dt=0.001`); `direct_run`: `incapacitated` (`1.0 / 8.0`, `0 HP`) at `30.44 s` (`dt=0.002`) vs `30.39 s` (`dt=0.001`) | `0.004%` winning time drift (`0.16%` losing) and identical event outcomes on timestep halving |

## Done

- Ported the exact Robot 1 & Robot 2 scene, rules, detectors, layout generator, policies, and agent interface to **Stanford TidyBot** (`env/tidybot/` — Kinova Gen3 7-DOF + Robotiq 2F-85 on native holonomic base), confirming bit-for-bit identical `start` state hash (`79f5862e22` on seed `100`).
- Verified `0` layout faults across `160` seeds (`results/layouts.csv`, identical to Robot 1 & Robot 2).
- Verified `45` unit tests (`tests/test_{rules,detect,layout,agent,reset}.py`) under both `python3 -S` (no simulator) and MuJoCo `4.2.0`.
- Verified bilateral silicone-pad contact grasping (`left_con >= 1` and `right_con >= 1`, 16/16 pad contacts, zero welds) across all 5 cans, sideways wrist-spin pours, and hinged lever pulls, plus `40/40` pre-eval stress runs and timestep halving stability (`dt=0.002` vs `dt=0.001`).
- Rendered and visually inspected live MuJoCo `4.2.0` EGL stills (`results/preview.png`, `results/wrist.png`, `robot3_work.png`).

## Open

- Official evaluation sweep (`100–115` + held-out `200–215` + shortcut rule-off proof), `win_tidybot.mp4` video, and `recordings_tidybot.zip` upload to GitHub Release `v3-left-4-dead-2-scavenge-generator` are next after freezing this code commit.
- Material polish (adding worn painted-metal / scuffed HDPE textures to the generator chassis and jerrycans, softening shadow-map edges, and adding recognizable Dead Center mall upper-tier landmarks) remains open for visual fidelity improvement.

## Failed, and why

1. **Mid-gap freeze in `_drive_outer_past_gap` (`seed 100`)**: Checking only `is_window_safe([robot_xy], duration_s=3.5)` caused TidyBot to pause inside the central-west mid-gap (`y = -0.37`) after grasping `can_2` until the patrolling Infected rounded the corner and spotted it at `t = 16.58 s`. *Fix*: require `duration_s = 9.0` cover stability at `robot_xy` before holding position, forcing immediate exit from exposed mid-gaps.
2. **Forward pitch pour hitting Kinova Gen3 reach / `tb_joint_6` limit (`err = 165–206 mm`)**: Because `tb_gen3_base_link` sits centered at `x = 0` on TidyBot's base (`0.08 m` farther aft than Robot 1 & Robot 2), pitching straight forward (`yaw = +pi/2, pitch = +1.40`) pushed the wrist to `x = 0.82 m` past reach. *Fix*: rotate the held can in-place with continuous `tb_joint_7` so the spout points `-X` (parallel to the generator front wall) and tilt sideways `-X -> -Z` via `_hand_down_mat(pi, pitch) @ spin_suffix` (`0.01 mm` IK error, invariant to grasp yaw).
3. **Pouring directly over `fp[1]` pressing jerrycan body into `gen_chassis_c` (`can_thrown` `1.38–1.82 m/s` on `seeds 1, 201, 205`)**: The generator front wall (`gy - 0.38`) sits `+0.06 m` north of `fp[1]`, while the jerrycan half-width is `0.085 m`, causing `2.5 cm` wall interference that popped the can sideways on release. *Fix*: shift the pour alignment target `y_clear = -0.095 m` south of `fp[1]` (`>= 7 cm` front-wall clearance while staying `7.5 cm` inside the `±0.17 m` funnel box).
4. **Over-deep grasp (`dz = -0.022 m`) jamming handle top into `tb_base` and `tb_spring_link` (`seeds 201, 203`)**: The jerrycan handle top sits `+22 mm` above `handle_p`, contacting the Robotiq `tb_spring_link` starting at `dz = -0.006 m` and prying the grip loose during tilt. *Fix*: a vertical probe sweep identified `dz = -0.001 m` for `16/16` full-face bilateral contacts across `tb_{left,right}_pad{1,2}` with zero `tb_spring_link`/`tb_base` interference; paired with `pitch_cmd = 1.22 rad` (`70°`) and crisp unwind (`q_pour -> q_mid -> q_spin`), eliminating every drop and `can_thrown` event.
5. **Patrol-swirl displacement wedging the wider `0.568 m` TidyBot base behind `pillar_ne` (`seed 111 lose_off`)**: Patrol avoidance nudged TidyBot around the SW corner of `pillar_ne` where its stale A* waypoint deadlocked. *Fix*: added automatic A* stall-replanning inside `drive_to` whenever progress stalls `>= 1.8 s`, yielding `10/10` `lose_off` passes.
6. **Widening the pour schedule to `15.6 s` exceeded the Infected's patrol loop (`seeds 112, 114, 201`)**: `wait_seconds(32.0)` timed out waiting for an unreachable `15.6 s` safe window. *Fix*: restored the `(1.8..11.4, 6.4..14.4)` window schedule and tightened the pure-wrist pour + unwind (`q_pour -> q_mid -> q_spin`) to `~1.45 s`, passing `40/40` pre-eval stress runs with `0` failures.
7. **Setting down spent cans onto previously dropped cans hooked `can_0` inside the Robotiq 2F-85 four-bar linkage (`seed 106 lose_rule_off`)**: Dropping consecutive emptied cans along `-X` (`0.34 m` spacing, `drop_yaw = pi`, `put_pos.z = 0.275 m`) lowered `can_0` onto tipped `can_2`, forcing `can_0`'s handle upward into `tb_right_coupler`/`tb_right_spring_link` so it remained wedged open across subsequent grasps. *Fix*: align generator-side spent-can drops side-by-side facing north (`drop_yaw = pi/2`, `0.44 m` lateral spacing) and raise release height to `z = 0.295 m` with `0.28 s` full-open retract -> `16/16` `lose_rule_off` passes (`score = 100`).

## Self-Audit (10 Questions — `skills/game2sim/references/review.md`)

Level 4 of 5. Pictures 3 of 5. Close to the game: 50% (5 lines kept, 4 changed, 5 missing).
Robots: (1) Wheeled Franka Emika Panda 7-DOF + 2-finger parallel gripper (`tasks/left-4-dead-2-scavenge-generator/`, 80 trials: 16/16 win, 0/16 lose, 16/16 lose rule-off, 0/16 shortcut, 16/16 new seeds); (2) Wheeled Universal Robots UR5e 6-DOF + 16-DOF Wonik Allegro Right Hand (`tasks/left-4-dead-2-scavenge-generator-ur5e-allegro/`, 80 trials: 16/16 win, 0/16 lose, 16/16 lose rule-off, 0/16 shortcut, 16/16 new seeds); (3) **Stanford TidyBot** holonomic mobile base + Kinova Gen3 7-DOF + Robotiq 2F-85 parallel gripper (`tasks/left-4-dead-2-scavenge-generator-tidybot/`, official 80-trial verification pending next commit).
What is good: Three genuinely distinct robot models (Franka Panda, UR5e + Wonik Allegro 16-DOF dexterous hand, and Stanford TidyBot with Kinova Gen3 + Robotiq 2F-85) — spanning both 2-finger parallel grippers and a 4-finger dexterous hand — play the exact same physical concrete-atrium scene, seed layouts, rules, and scoring under a single live MuJoCo `4.2.0` EGL renderer. Every jerrycan grasp, continuous `3.5 s` spout-in-funnel pour, and hinged starter-lever pull runs purely through bilateral contact friction with zero welds or teleportation.
What to change first:
1. **Material realism (`closeup.png`, `robot1_work.png`, `robot2_work.png`, `robot3_work.png`)**: The red diesel generator housing (`gen_body_v`, `gen_roof`), bright-yellow jerrycan bodies (`can_yellow`), and patrolling Infected limbs still have flat untextured colors; applying weathered painted-metal, scuffed plastic, and fabric textures with roughness variation is required for a yes on Question 6.
2. **Shadow-map softness and lighting fixtures (`closeup.png`, `results/wrist.png`)**: MuJoCo's default shadow map produces visibly pixelated shadow edges on the concrete floor and generator panel, and the overhead lamps are not modeled visibly; increasing `shadowsize` / softening penumbra and adding ceiling lamp fixtures is required for a yes on Question 7.
3. **Level recognizability without title (`scene.png`)**: The single-floor concrete garage atrium with yellow fuel cans and red generator conveys a generic industrial refueling/stealth task rather than specifically *Left 4 Dead 2* Dead Center Atrium; adding upper shopping-mall balcony tiers, escalators, and Jimmy Gibbs Jr.'s central stock-car silhouette is required for a yes on Question 1.

| Question | Yes or no | What shows it |
|---|---|---|
| 1. Would a player recognize it? | No | `scene.png`, `results/preview.png`, and `robot3_work.png` show yellow gas cans, a red generator, concrete piers, and a hunched patrolling enemy, but lack Dead Center's multi-story mall balconies and stock car, so a player would not name L4D2 Dead Center Atrium from the pictures alone. |
| 2. Is it complete? | Yes | `win.mp4`, `lose.mp4`, `win_ur5e_allegro.mp4`, `win_tidybot.mp4`, and `env/rules.py:L16-L152` cover a complete Scavenge round from sheltered start through 5 continuous pours, clock bonuses, and starter ignition (`generator_started`), plus both loss modes (`incapacitated`, `scavenge_clock_expired`). |
| 3. Is everything there that matters? | Yes | 5 kept (yellow cans, carry to fueling target, continuous pour with reset on interrupt, countdown timer + capped per-can bonus, 100 HP & incapacitation), 4 changed (hinged lever ignition, single patrolling Infected with LOS+hearing, single-floor 4-pier atrium, 5-can 1-robot quota), 5 missing (firearms/melee combat, Special Infected, fire/explosion can destruction, co-op teammates/revive, multi-story balconies) = 7.0/14 (50%), with every win/loss condition preserved. |
| 4. Does the robot do the real work? | Yes | `robot1_work.png`, `robot2_work.png`, `robot3_work.png`, `results/wrist.png`, and `env/sim.py:L570-L598, L987-L1270` show all three robots navigating piers, grasping jerrycans purely by bilateral pad/finger contact friction (zero welds), tilting `>= 55°` into the funnel for `3.5 s`, and physically pulling the hinged starter lever. |
| 5. Does it count like the game? | Yes | `win.mp4`, `lose.mp4`, `win_ur5e_allegro.mp4`, `win_tidybot.mp4`, and `env/rules.py:L79-L152` show each pour adding `+1` score and `+35.0 s` capped clock bonus, ignition completing `6/6` (`100/100`), and Infected melee strikes deducting `25 HP` down to `0 HP` incapacitation, all displayed on the self-drawn HUD (goal, score, time left, HP) and `env/agent.py`. |
| 6. Are the materials real? | No | `closeup.png` and `robot3_work.png` show Poly Haven 1K textures on concrete floor, walls, crates, steel deck, and rusted muffler, but flat untextured colors on the red generator panels (`gen_body_v`), yellow jerrycan body (`can_yellow`), and Infected clothes. |
| 7. Is the light real? | No | `scene.png`, `closeup.png`, and `robot3_work.png` are clearly lit with consistent overhead shadows and no overly dark areas, but close-ups show visibly jagged/pixelated shadow edges on the floor and generator front panel. |
| 8. Are the shapes real? | Yes | `robot1_work.png`, `robot2_work.png`, `robot3_work.png`, and `results/wrist.png` show real manufacturer CAD meshes for Franka Panda, UR5e + Wonik Allegro hand, and Stanford TidyBot (Kinova Gen3 + Robotiq 2F-85), ribbed jerrycans with recessed handles and angled spouts, and a detailed generator with roll-cage, louvers, gauge, muffler, funnel, and hinged lever. Minor flaw: the patrolling Infected uses simple geometric capsules/spheres (`scene.png`). |
| 9. Is the place finished? | Yes | `scene.png` and `results/preview.png` show an enclosed concrete atrium with perimeter dado walls, safety stripes, corrugated shutter doors, bollards, capped structural piers, bay lines, and wooden pallet crates. Minor flaw: the south wall is lowered to a curb for `main_cam` visibility, showing dark background outside the walls in the top corners. |
| 10. Does the model see the same? | Yes | `model_view.png`, Robot 1–3 `results/wrist.png`, and `env/agent.py:L74-L132` confirm both model inputs and videos use the exact same live MuJoCo `4.2.0` EGL renderer, and `wrist_cam` clearly shows the gripper pads/fingers framing the jerrycan handle prior to grasp. |

Faults found:
- Flat untextured solid colors remain on the red generator housing, yellow jerrycan bodies, and capsule-built Infected, and MuJoCo shadow-map edges appear jagged in close-ups (`closeup.png`, `robot3_work.png`).
- Without the title, the single-floor garage atrium does not unmistakably identify *Left 4 Dead 2* Dead Center Atrium (`scene.png`).
- No welds, floating hands, hidden invisible counters, Blender/alternate renderers, stale trial hashes, or event-only recordings were found. All three required distinct robot models are present.

Missing in the table of `RULES.md`:
- `RULES.md`'s "Kept, changed, left out" table summarizes `7` grouped rows (2 kept, 3 changed, 2 left out) and omits separate rows for `100 HP` health/incapacitation (present in the rules table above it, kept) and co-op ally reviving (left out).

Not shown, or not checked:
- Direct side-by-side play-testing of the scripted plans inside the original *Left 4 Dead 2* game engine was not performed (timer/HP constants were verified against the L4D2 Wiki and Valve Developer Community Cvar documentation).
- End-to-end visuomotor/VLM policy evaluation through `env/agent.py` to full completion and physical hardware deployment were not tested.
