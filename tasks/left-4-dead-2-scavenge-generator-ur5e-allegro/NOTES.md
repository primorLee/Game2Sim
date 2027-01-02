# Notes

For the next person or assistant who works on this folder.

## The brief

- **Game & part**: *Left 4 Dead 2* (`left-4-dead-2`), Scavenge Mode (Dead Center Atrium) — exact same atrium layout, gas cans, diesel generator, patrolling Infected, rules, seeds, and scoring as Robot 1 (`tasks/left-4-dead-2-scavenge-generator/`), played here by Robot 2: a wheeled **Universal Robots UR5e** 6-DOF arm equipped with a **Wonik Allegro Right Hand** 16-DOF 4-finger dexterous hand (`{"base": "wheeled", "hand": "dexterous", "robots": 1}`).
- **Ability**: `Awareness of others` — navigating concrete structural piers and timing generator-apron runs against a patrolling Infected with a 3D ray-cast line-of-sight cone (`3.6 m`, `±55°`) and movement-noise hearing radius (`2.2 m` above `0.35 m/s`).
- **Robot**: One wheeled omnidirectional mobile base (`0.50 m × 0.50 m`, `34.00 kg`) carrying a 6-DOF UR5e arm (`20.99 kg`) and 16-DOF Wonik Allegro Right Hand (`0.64 kg`, BSD-3-Clause meshes from `google-deepmind/mujoco_menagerie@75baad42`, bundled in `env/ur5e_allegro/`). Grasps are purely physical bilateral 4-finger contact (`thumb_con >= 1` and `finger_con >= 1` on the handle; zero welds, zero gluing, zero teleportation).
- **Plans**: Identical shared policy structure (`policies/plans.py`) to Robot 1 (`flank_and_pour`, `direct_run`, `toss_and_skip`, `nothing`).
- **Left out**: Co-op teammates (scaled from 4 survivors / 16 cans to 1 robot / 5 cans), firearms, Special Infected, fire/explosion damage to cans, and multi-story balconies.

## Measurements of the robot

All measurements were taken directly in MuJoCo `4.2.0` (`env/scene.py`, `dt = 0.002 s`, `impratio = 10`, elliptic friction cone) on dev seed `0`.

| Measure | Value | Compared with |
|---|---|---|
| Horizontal arm reach (`base` to `grip_site`) | `0.811 m` (`0.850 m` UR5e wrist datasheet max) | Exceeds the `0.54 m` can stand offset, `0.62 m` funnel pour offset, and `0.60 m` lever stand offset |
| 4-finger Allegro aperture (`th_tip` to `mf_tip`) | `20.2–204.4 mm` (`Q_AL_CLOSE` to `Q_AL_OPEN`, 16 independent joints) | Comfortably wraps the `38 mm` jerrycan top handle and `32 mm` starter lever T-handle with bilateral thumb-vs-3-finger opposition (`thumb_con >= 1` & `finger_con >= 1`) |
| Payload & friction hold | Holds & pours `0.85 kg` jerrycan purely by 4-finger contact friction (zero welds/gluing) | Maintains `thumb_con >= 1` and `finger_con >= 4` throughout `60–80°` pour tilt across `160/160` cans (`32` eval + held-out seeds) |
| Mobile base + arm + hand mass & footprint | `55.64 kg` total (`34.00 kg` base + `20.99 kg` UR5e arm + `0.64 kg` Allegro hand); `0.50 m × 0.50 m` | Fits through all `>= 1.35 m` atrium passages (`>= 0.50 m` A* obstacle clearance) |
| Base cruise speed | `1.42 m/s` unloaded cap, `1.15 m/s` loaded cap (identical to Robot 1) | Matches Robot 1 mobility under uniform time scale $\lambda = 1.75\times$ |
| Turning clearance | In-place omnidirectional yaw (`1.15 rad/s` loaded cap); high-tucked `Q_CARRY` (`grip_site = [0.42, 0.0, 0.66]`) clears generator cabinet & `0.58 m` funnel rim | Clears every pillar corner and generator housing (`lever_stand` `0.60 m` south of lever pivot) |
| Timestep halving check (`dt = 0.002 s` vs `0.001 s`, dev seed `0`) | `flank_and_pour`: `6.0 / 100.0` at `262.54 s` (`dt=0.002`) vs `262.53 s` (`dt=0.001`); `direct_run`: `incapacitated` at `30.28 s` (`dt=0.002`) vs `30.28 s` (`dt=0.001`) | `0.004%` time drift and identical event outcomes on timestep halving |

## Done

- Ported the exact Robot 1 scene, rules, detectors, layout generator, policies, and agent interface to the wheeled UR5e + 16-DOF Wonik Allegro Right Hand (`env/ur5e_allegro/`).
- Verified `0` layout faults across `160` seeds (`results/layouts.csv`, identical to Robot 1).
- Verified `45` unit tests (`tests/test_{rules,detect,layout,agent,reset}.py`) under both `python3 -S` (no simulator) and MuJoCo `4.2.0`.
- Verified bilateral 4-finger contact grasping (`thumb_con >= 1` and `finger_con >= 1`, zero welds) across all 5 cans, pouring, and hinged lever pulls, plus timestep halving stability (`dt=0.002` vs `dt=0.001`).
- Completed all `80` official trials (`100–115` × 4 conditions + `200–215` held-out new seeds, plus `100–103` shortcut rule-off proof) with `check_task.py --strict` reporting `0` problems and `3/3 PASS` (`16/16` win, `0/16` lose, `16/16` lose rule-off, `0/16` shortcut, `16/16` held-out new seeds).
- Rendered and visually inspected live MuJoCo `4.2.0` EGL stills (`scene.png`, `closeup.png`, `robot1_work.png`, `robot2_work.png`, `model_view.png`, `results/preview.png`, `results/wrist.png`), `win_ur5e_allegro.mp4`, and 17 full-state 20 Hz recordings (`recordings_ur5e_allegro.zip`) uploaded to GitHub Release `v2-left-4-dead-2-scavenge-generator`.

## Open

- Material polish (adding worn painted-metal / scuffed HDPE textures to the generator chassis and jerrycans, softening shadow-map edges, and adding recognizable Dead Center mall upper-tier landmarks) remains open for visual fidelity improvement.

## Failed, and why

1. **Default `wrist_cam` inside `wrist_3_link` looking backward**: The upstream `ur5e_allegro.xml` `wrist_cam` sat inside `wrist_3_link` aimed backward at the UR5e elbow rather than at the grasped object. *Fix*: patched `wrist_cam` onto `palm` (`pos="-0.065 0.115 0.115"`, oblique aim toward `grip_site`, `fovy="68"`) in `env/scene.py` and visually verified all 4 Allegro fingers and jerrycan handle dead-center.
2. **Low `Q_CARRY` colliding with generator cabinet & funnel rim**: An initial `Q_CARRY` at `z = 0.56 m` grazed the `0.58 m` generator funnel while approaching `pour_xy`. *Fix*: raised/tucked `Q_CARRY` (`grip_site = [0.42, 0.0, 0.66]`), stepped `pour_xy` to `funnel.y - 0.62`, and added non-flipped angled behind-can stand search (`240/240` cans non-flipped across 48 seeds) plus `-0.055 m` UR5e `shoulder_lift` sag compensation and adaptive pour pitch trim (`1.44 -> 1.66 rad`).
3. **Open Allegro fingers brushing generator cabinet & starter lever during `pull_lever` and empty transit**: Driving past the generator front face with extended `Q_HOME + Q_AL_OPEN` caught the `10 cm` fingers on the cabinet or grazed the hinged lever on `lose_rule_off` seeds `111` and `112`. *Fix*: fold into `Q_CARRY + Q_AL_FIST` during empty transit and approach, settle mobile-base momentum (`dist < 0.012 m`, `speed < 0.04 m/s`), then swing smoothly (`0.65 s`) into `q_safe` parallel to the generator face -> `16/16` `lose_rule_off` passes.
4. **Heavy mobile base (`55.64 kg`) skidding past 90° turns & dropping spent cans onto unpoured cans**: At `1.42 m/s`, 90° A* corners skidded `~15 cm`, and `_cover_drop_xy` placed emptied cans within `0.43 m` of unpoured cans (`win` seeds `111, 208, 211`); closing `Q_AL_FIST` before lifting to `Q_CARRY` also accidentally re-grabbed just-dropped cans. *Fix*: tighten sharp-corner deceleration (`cos_turn < 0.50` within `0.75 m`), enforce `>= 0.95 m` unpoured-can clearance in `_cover_drop_xy`, and lift to `Q_CARRY` with `Q_AL_OPEN` (`0.30 s`) before closing `Q_AL_FIST` (`0.18 s`).
5. **UR5e `wrist_2` forearm-palm self-collision on large positive stand offsets (`seed 201 can_1`)**: At `+68.8°` stand offset, UR5e's left-offset shoulder wrapped `wrist_2` to `-2.80 rad` causing self-collision. *Fix*: test negative behind-can offsets (`-1.05, -1.25, -1.45 rad`) before large positive offsets so `wrist_2` stays near `+0.17 rad`.
6. **Allegro `grip_site` `+20.5 mm` lateral palm offset & thumb unloading during pour pitch (`win` seeds `114, 201, 203, 205`, dev seed `0`)**: In `ur5e_allegro.xml`, `grip_site` sits `+20.5 mm` along palm `+Y` relative to the three-finger midline (`mf_tip`), placing `rf_tip` at `-73.5 mm` onto the `-68 mm` jerrycan handle post during descent (`tilt = 47°`), while an under-curled thumb (`thj1=0.72, thj2=1.52, thj3=1.48`) briefly lost contact during the `0° -> 41°` wrist pitch into pour (`seed 201`, `seed 0`). *Fix*: compensate `grasp_p = handle_p + 0.0205 * R_grasp[:, 1]` so `mf_tip` centers at `y_handle = 0.0 mm` (`ff_tip`/`rf_tip` symmetric at `±53.0 mm`), and curl the opposing thumb firmly into the handle (`thj1=0.58, thj2=1.64, thj3=1.70`) -> `16/16` eval + `16/16` held-out new seeds (`100/100`, `0` drops).

## Self-Audit (10 Questions — `skills/game2sim/references/review.md`)

Level 4 of 5. Pictures 3 of 5. Close to the game: 50% (5 lines kept, 4 changed, 5 missing).
Robots: (1) Wheeled Franka Emika Panda 7-DOF + 2-finger parallel gripper (`tasks/left-4-dead-2-scavenge-generator/`, played all 80 trials: 16/16 win, 0/16 lose, 16/16 lose rule-off, 0/16 shortcut, 16/16 new seeds); (2) Wheeled Universal Robots UR5e 6-DOF + 16-DOF Wonik Allegro Right Hand (`tasks/left-4-dead-2-scavenge-generator-ur5e-allegro/`, played all 80 trials: 16/16 win, 0/16 lose, 16/16 lose rule-off, 0/16 shortcut, 16/16 new seeds); (3) Stanford TidyBot holonomic base + Kinova Gen3 7-DOF + Robotiq 2F-85 parallel gripper (`tasks/left-4-dead-2-scavenge-generator-tidybot/`, played all 80 trials: 16/16 win, 0/16 lose, 16/16 lose rule-off, 0/16 shortcut, 16/16 new seeds).
What is good: Three genuinely distinct robot models (spanning both 2-finger parallel grippers and a 16-DOF 4-finger dexterous hand) run the exact same physical pillared-atrium scene, seed generator, rules, and scoring under a single live MuJoCo `4.2.0` EGL renderer, executing every jerrycan grasp, continuous `3.5 s` spout-in-funnel pour, and hinged starter-lever pull purely through bilateral contact friction with zero welds or teleportation. Every check (`check_task.py --strict`, 45 unit tests, 160-seed layout scan, timestep halving, and shortcut rule-off proof) passes cleanly on all three robots.
What to change first:
1. **Material realism (`closeup.png`, `robot1_work.png`, `robot2_work.png`, `robot3_work.png`)**: The red diesel generator housing (`gen_body_v`, `gen_roof`), bright-yellow jerrycan bodies (`can_yellow`), and patrolling Infected limbs still have flat untextured colors; applying weathered painted-metal, scuffed plastic, and fabric textures with roughness variation is required for a yes on Question 6.
2. **Shadow-map softness and lighting fixtures (`closeup.png`, `ur5e_wrist.png`)**: MuJoCo's default shadow map produces visibly pixelated shadow edges on the concrete floor and generator panel, and the overhead lamps are not modeled visibly; increasing `shadowsize` / softening penumbra and adding ceiling lamp fixtures is required for a yes on Question 7.
3. **Level recognizability without title (`scene.png`)**: The single-floor concrete garage atrium with yellow fuel cans and red generator conveys a generic industrial refueling/stealth task rather than specifically *Left 4 Dead 2* Dead Center Atrium; adding upper shopping-mall balcony tiers, escalators, and Jimmy Gibbs Jr.'s central stock-car silhouette is required for a yes on Question 1.

| Question | Yes or no | What shows it |
|---|---|---|
| 1. Would a player recognize it? | No | `scene.png` and `robot2_work.png` show yellow gas cans, a red generator, concrete piers, and a hunched patrolling enemy, but lack Dead Center's multi-story mall balconies and stock car, so a player would not name L4D2 Dead Center Atrium from the pictures alone. |
| 2. Is it complete? | Yes | `win.mp4`, `win_ur5e_allegro.mp4`, `win_tidybot.mp4`, `lose.mp4`, and `env/rules.py:L16-L152` cover a complete Scavenge round from sheltered start through 5 continuous pours, clock bonuses, and starter ignition (`generator_started`), plus both loss modes (`incapacitated`, `scavenge_clock_expired`). |
| 3. Is everything there that matters? | Yes | 5 kept (yellow cans, carry to fueling target, continuous pour with reset on interrupt, countdown timer + capped per-can bonus, 100 HP & incapacitation), 4 changed (hinged lever ignition, single patrolling Infected with LOS+hearing, single-floor 4-pier atrium, 5-can 1-robot quota), 5 missing (firearms/melee combat, Special Infected, fire/explosion can destruction, co-op teammates/revive, multi-story balconies) = 7.0/14 (50%), with every win/loss condition preserved. |
| 4. Does the robot do the real work? | Yes | `robot1_work.png`, `robot2_work.png`, `robot3_work.png`, `closeup.png`, `ur5e_wrist.png`, and `env/sim.py` (lines 601–636, 990–1160) show all three wheeled robots navigating piers, grasping jerrycans by bilateral contact friction (`thumb_con >= 1` and `finger_con >= 1` / bilateral pads, zero welds), tilting `>= 55°` into the funnel for `3.5 s`, and physically pulling the hinged starter lever. |
| 5. Does it count like the game? | Yes | `win.mp4`, `lose.mp4`, `win_ur5e_allegro.mp4`, `win_tidybot.mp4`, and `env/rules.py:L79-L152` show each pour adding `+1` score and `+35.0 s` capped clock bonus, ignition completing `6/6` (`100/100`), and Infected melee strikes deducting `25 HP` down to `0 HP` incapacitation, all displayed on the self-drawn HUD and `env/agent.py`. |
| 6. Are the materials real? | No | `closeup.png` and `robot2_work.png` show Poly Haven 1K textures on concrete floor, walls, crates, steel deck, and rusted muffler, but flat untextured colors on the red generator panels (`gen_body_v`), yellow jerrycan body (`can_yellow`), and Infected clothes. |
| 7. Is the light real? | No | `scene.png` and `closeup.png` are clearly lit with consistent overhead shadows and no overly dark areas, but `closeup.png` and `ur5e_wrist.png` show visibly jagged/pixelated shadow edges on the floor and generator front panel. |
| 8. Are the shapes real? | Yes | `closeup.png`, `robot1_work.png`, `robot2_work.png`, `robot3_work.png`, and `ur5e_wrist.png` show real manufacturer CAD meshes for Franka Panda, UR5e + 16-DOF Wonik Allegro hand, and Stanford TidyBot (Kinova Gen3 + Robotiq 2F-85), ribbed jerrycans with recessed handles and angled spouts, and a detailed generator with roll-cage, louvers, gauge, muffler, funnel, and hinged lever. Minor flaw: the patrolling Infected uses simple geometric capsules/spheres (`scene.png`). |
| 9. Is the place finished? | Yes | `scene.png` shows an enclosed concrete atrium with perimeter dado walls, safety stripes, corrugated shutter doors, bollards, capped structural piers, bay lines, and wooden pallet crates. Minor flaw: the south wall is lowered to a curb for `main_cam` visibility, showing dark background outside the walls in the top corners. |
| 10. Does the model see the same? | Yes | `model_view.png`, `ur5e_wrist.png`, Robot 1 & Robot 3 `results/wrist.png`, and `env/agent.py:L74-L132` confirm both model inputs and videos use the exact same live MuJoCo `4.2.0` EGL renderer, and `wrist_cam` clearly shows the fingers/jaws framing the jerrycan handle prior to grasp. |

Faults found:
- Flat untextured solid colors remain on the red generator housing, yellow jerrycan bodies, and capsule-built Infected, and MuJoCo shadow-map edges appear jagged in close-ups (`closeup.png`, `ur5e_wrist.png`).
- Without the title, the single-floor garage atrium does not unmistakably identify *Left 4 Dead 2* Dead Center Atrium (`scene.png`).
- No welds, floating hands, hidden invisible counters, Blender/alternate renderers, stale trial hashes, or event-only recordings were found. All three required distinct robot models are present and pass 3/3 strict checks.

Missing in the table of `RULES.md`:
- `RULES.md`'s "Kept, changed, left out" table summarizes `7` grouped rows (2 kept, 3 changed, 2 left out) and omits separate rows for `100 HP` health/incapacitation (present in the rules table above it, kept) and co-op ally reviving (left out).

Not shown, or not checked:
- Direct side-by-side play-testing of the scripted plans inside the original *Left 4 Dead 2* game engine was not performed (timer/HP constants were verified against the L4D2 Wiki and Valve Developer Community Cvar documentation).
- End-to-end visuomotor/VLM policy evaluation through `env/agent.py` to full completion and physical hardware deployment were not tested.
