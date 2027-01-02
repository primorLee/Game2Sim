# Notes

Working engineering record and 10-question self-audit for `zelda-totk-shrine-bridge-ur5e-allegro` (*Zelda: Tears of the Kingdom* — Ancient Shrine Counterweight Bridge & Orb Puzzle, Robot 2: Wheeled UR5e + Wonik Allegro 16-DOF 4-Finger Dexterous Hand, ability: `Understanding mechanisms`).

## The brief

- **Proposal**: [primorLee/Game2Sim#119](https://github.com/primorLee/Game2Sim/issues/119).
- **Companion Robot 1**: [`tasks/zelda-totk-shrine-bridge/`](../zelda-totk-shrine-bridge/) (Wheeled Franka Emika Panda, 7-DoF arm + 2-finger parallel gripper, `{"base": "wheeled", "hand": "gripper", "robots": 1}`).
- **Companion Robot 3**: [`tasks/zelda-totk-shrine-bridge-tidybot/`](../zelda-totk-shrine-bridge-tidybot/) (Stanford TidyBot: holonomic wheeled base + Kinova Gen3 7-DoF arm + Robotiq 2F-85 2-finger parallel gripper, `{"base": "wheeled", "hand": "gripper", "robots": 1}`).
- **Robot 2 (this folder)**: Universal Robots UR5e 6-DoF arm + Wonik Allegro Right 16-DoF 4-finger dexterous hand (`google-deepmind/mujoco_menagerie@75baad4`, BSD-3-Clause) mounted on the identical `0.48 m x 0.48 m` wheeled mobile chassis (`55.639 kg` total mass, `{"base": "wheeled", "hand": "dexterous", "robots": 1}`).
- **Shared Scene & Parity**: Bit-for-bit identical shrine chamber, cantilevered seesaw bridge, counterweights, orbs, sockets, pedestal switch, seeded layouts (`start` hash matches Robot 1 on every seed), rules, `270.0 s` time limit (`1.0x`), scoring, and win/lose/shortcut plans. Every grasp uses real bilateral multi-finger friction contact (`thumb_con >= 1` and `finger_con >= 1`, `model.neq == 0` — zero welds, zero gluing, zero teleportation).
- **Seeds**: `100..115` declared evaluation seeds in `task.json`; `200..215` held-out new seeds (omitted from `task.json`).

## Measurements of the robot

Measured directly in MuJoCo `4.2.0` (`dt = 0.002 s`, `cone = elliptic`, `impratio = 10`, fingertip capsule `friction = 1.8 0.05 0.02`, `condim = 4`, `solref = "0.008 1.0"`, `kp = 6.0`, `kv = 0.35`, `forcerange = "-1.1 1.1"` per joint across 16 hand joints, `model.neq = 0`).

| Measure | Value | Compared with |
|---|---|---|
| Robot DOF & mass | `nq = 64`, `nv = 59`, `nu = 25` (`3` base + `6` UR5e + `16` Allegro), `neq = 0` (zero welds), total robot mass `55.639 kg` | Same `0.48 m x 0.48 m` wheeled chassis footprint as Robot 1 (`52.5 kg`) |
| Allegro hand aperture (`th_tip` to `mf_tip`) | `0.2044 m` open (`Q_AL_OPEN`), `0.2226 m` release (`Q_AL_UNPINCH`), `0.0223 m` closed (`Q_AL_CLOSE`) | Narrowest handle flats: counterweight `0.036 m`, orb crown `0.038 m` (`> 5x` open clearance) |
| Bilateral grasp & carry stability (counterweight `2.0 kg`) | `grasp_s = 6.72 s`, contacts `(thumb=1, fingers=2)` at close & after lift, `(4, 1)` after 4 turning + hard-stop maneuvers; max displacement `25.93 mm`, `final_z = 0.372 m`, zero drops | Real bilateral thumb + opposing finger friction (`thumb_con >= 1 and finger_con >= 1`) |
| Bilateral grasp & carry stability (energy orb `0.75 kg`) | `grasp_s = 7.12 s`, contacts `(thumb=2, fingers=3)` at close, `(2, 2)` after lift, `(1, 3)` after 4 turning + hard-stop maneuvers; max displacement `60.45 mm`, `final_z = 0.430 m`, zero drops | Real bilateral thumb + opposing finger friction, zero welds |
| Arm & base actuation | Base `+/-260 N` linear, `+/-90 N*m` yaw; UR5e `+/-150 N*m` (joints 1-3, `kp=2000, kv=100`), `+/-28 N*m` (wrists 1-3, `kp=500, kv=25`) | Real UR5e torque limits; bolt `frictionloss = 3.8 N`, switch spring `~14 N` |
| Collision-free IK workspace (golden wrist-above-palm branch) | `100%` (zero misses, zero self-collisions) across `d in [0.52, 0.68] m`, `z in [0.18, 0.60] m`, and all 8 yaw quadrants (`0..315 deg`); position error `< 1 mm` | Reaches all near/far handles, tray slots, bolt paddle, and pedestal across 216/216 scanned layouts |
| Timestep halving invariance (eval seed 100) | `dt = 0.002 s` vs `dt = 0.001 s`: `win` `144.54 s` vs `144.72 s` (`7.0/100`), `lose` `19.260 s` vs `19.261 s` (`bridge_tipped`), `lose_rule_off` `109.18 s` vs `109.20 s` (`4.0/65`), `shortcut` `13.086 s` vs `13.076 s` (`orb_thrown`) | Outcomes and scores 100% invariant to halving `dt` |

## Done

- Scanned 216 layouts (`seeds 0..215`) via `scan_layouts.py`: 0 problems, 216 unique layouts (`results/layouts.csv`), identical to Robot 1.
- Passed all 40 unit tests (`python -S -m unittest` pure-stdlib + MuJoCo 4.2.0 `test_agent.py`, `test_reset.py` including 60 s stillness and `test_bilateral_four_finger_grasp_without_welds`).
- Verified all 80 official trials on commit `5886240` (`code = f83df66019`): evaluation `seeds 100..115` (`win` `16/16` at mean `146.59 s`, `lose` `0/16` `bridge_tipped x 16` at mean `16.80 s`, `lose_rule_off` `16/16` at mean `107.61 s`, `shortcut` `0/16` `orb_thrown x 16` at mean `11.58 s`) + held-out new `seeds 200..215` (`win` `16/16` at mean `148.00 s`).
- Verified deterministic replay (`--replay --seeds 100-102`: `12/12` identical), idle trial (`--try nothing --seeds 100`: `0`, `270.0 s`, `time_limit_expired`), and shortcut rule-off proof (`--try hurl_orbs_across --off throw_and_parapet_enforcement --seeds 100-103`: scores `45, 15, 30, 15` across the chasm).
- Rendered live MuJoCo EGL (`MUJOCO_GL=egl`) pictures (`scene.png`, `closeup.png`, `robot1_work.png`, `robot2_work.png`, `model_view.png`, `results/preview.png`, `results/wrist.png`), recorded all 16 eval wins + seed 100 loss into `recordings_ur5e_allegro.zip`, rendered `win_ur5e_allegro.mp4` (`1280x720`, H.264, `wrist_cam` PiP + HUD), visually inspected every PNG and video contact sheet, and published immutable GitHub Release `v2-zelda-totk-shrine-bridge` with SHA-256 checksums in `results/artifacts.sha256`.

## Failed, and why

1. **Reflection matrix in top-down Allegro hand orientation (`det = -1`)**: An initial `_hand_down_mat` row had `[0, -1, 0]`, giving a reflection outside `SO(3)` (`rot_err = 2.0`), twisting the palm sideways so `ff_tip` rammed `cw_0` (`85 N`) and dropped it. **Fix**: Corrected row 1 to `[0, 1, 0]` (`det = +1`), immediately achieving clean bilateral `(2, 3)` grasps on both `2.0 kg` counterweights and `0.75 kg` orbs.
2. **Menagerie UR5e overdamped velocity bias (`kv = 400 / 100`)**: Standard Menagerie UR5e `biasprm="0 -2000 -400"` and `"0 -500 -100"` capped free joint speed at `150/400 = 0.375 rad/s` and `28/100 = 0.28 rad/s`, causing 12-30 cm tracking lag on `0.6 s` arm moves. **Fix**: Adjusted UR5e PD damping in `env/scene_builder.py` to critically damped `100 / 25` while preserving real `150 N*m / 28 N*m` UR5e torque limits.
3. **Upside-down UR5e wrist IK branch (`wrist_3 = +pi/2`, `wrist_1 = -4.3 rad`)**: Single-branch IK folded `wrist_2/wrist_3/palm` back into `forearm_link`, causing `forearm_link <-> palm` self-collisions on `orb_0`, `orb_2`, and `press_switch`. **Fix**: Constrained IK to the collision-free wrist-above-palm branch (`wrist_3 ~ -pi/2`, `wrist_1 in [-3.14, 0.40]`) with 4-seed fallback and exact quaternion axis-angle error (`0` self-collisions across the working envelope).
4. **Crossbar handle hooking on counterweight release (eval seed `104`)**: Grasping `cw_0` at `handle_z = 0.206` let fingertips dip into the `3.1 cm` open gap beneath the crossbar, and rotating `thj0` sideways hooked a handle post on lift. **Fix**: Raised counterweight grasp height to `0.218 m` (upper half of crossbar) and switched release to `Q_AL_UNPINCH` (extending fingers upward/outward while retracting the thumb straight back `-5.9 cm` clear of the posts before vertical lift).
5. **Far-terrace A* topological pinch between `socket_2` and chasm edge (held-out seed `206`)**: With `x_lo = 1.44` and `0.52 m` socket inflation, `socket_2` + `socket_0` + `pedestal` partitioned the far terrace so A* fell back to a straight line through `socket_2`. **Fix**: Set far `x_lo = FAR_X_MIN + ROBOT_HALF_W + 0.02 = 1.38 m` and added an `0.80` radius fallback (`0.416 m > 0.405 m` physical clearance), yielding `16/16` held-out wins.
6. **Upside-down `wrist_cam` orientation in base MJCF**: With `palm +X` pointing downward (`-Z_world`), the default `wrist_cam` `xyaxes="0 -1 0 0.94 0 0.34"` rendered the floor at the top of the frame. **Fix**: Updated `wrist_cam` in `env/scene_builder.py` to `pos="-0.08 0.0 -0.14" xyaxes="0 -1 0 -0.58 0 0.815" fovy="65"`, framing the target handle right-side-up dead center (`results/wrist.png`, `model_view.png`).

---

## Self-audit (the ten questions, per `skills/game2sim/references/review.md`)

Level 4 of 5. Pictures 4 of 5. Close to the game: 60% (5 lines kept, 2 changed, 3 missing out of 10).
Robots: (1) Wheeled Franka Emika Panda 7-DoF arm + 2-finger parallel gripper (`tasks/zelda-totk-shrine-bridge/`, played all 80 trials, 3/3 PASS); (2) Wheeled Universal Robots UR5e 6-DoF arm + 16-DoF Wonik Allegro four-finger dexterous hand (`tasks/zelda-totk-shrine-bridge-ur5e-allegro/`, played all 80 trials, 3/3 PASS); (3) Stanford TidyBot holonomic wheeled base + Kinova Gen3 7-DoF arm + Robotiq 2F-85 2-finger parallel gripper (`tasks/zelda-totk-shrine-bridge-tidybot/`, played all 80 trials, 3/3 PASS).
What is good: Three distinct robot models spanning both parallel grippers and a 16-DoF 4-finger dexterous hand solve the exact same cantilevered seesaw mechanism using real rigid-body friction grasps (zero weld constraints) and share bit-for-bit identical layouts, rules, physics, and deterministic replay. Every picture, model camera view, and 720p video comes from the single live MuJoCo EGL renderer, and all three automated checks pass cleanly with timestep-halving invariance across all three robots.
What to change first:
1. Add recognizable *Zelda: Tears of the Kingdom* Zonai architectural motifs (curved spiral shrine archway relief and stylized Zonai wall patterns) to `scene.png` so a player identifies the specific game from pictures alone without reading the title (Question 1).
2. Soften shadow-map edges (currently visibly stair-stepped on the flagstone floor in `scene.png` and `results/wrist.png`) and add subtle local light falloff around glowing cyan rune strips (Question 7).
3. Benchmark an external visual/VLM policy end-to-end via `env/agent.py` to establish a real visual baseline alongside the reference plans.

### Level comparison (`Rotsumamu Shrine` / *TotK* Shrine orb-bridge puzzle vs this task)

| In the game | In the task | Result |
|---|---|---|
| Deep shrine chasm spanned by a gravity-pivoting seesaw bridge | Deep chasm between near terrace (`X < -1.12`) and far altar (`X > +1.12`) spanned by `18.0 kg` timber-and-bronze `bridge_hinge` seesaw (`+24.5 N*m` bias) | kept |
| Heavy stone blocks used to counterbalance the seesaw | Two `2.0 kg` carved stone counterweights on anchor tray (`-30.6 N*m`) | kept |
| Stabilizing the bridge so the player can traverse safely with cargo | Sliding bronze fulcrum locking bolt (`0.18 m` slide joint) gated by level deck | changed |
| Carrying glowing shrine energy orbs into recessed floor sockets | Three `0.75 kg` glowing orbs placed into three recessed 8-segment floor sockets | kept |
| Floor pressure switch activating the shrine exit archway | Spring-loaded pedestal pressure switch illuminating archway emerald runes | kept |
| Unbalanced seesaw tipping player/cargo into the chasm | `bridge_tipping` (`>= 18 deg`) and `chasm_orb_loss` (`z < -0.35 m`) end the round | kept |
| Ultrahand telekinetic lifting and fusing of blocks | Replaced by physical friction grasps (Panda 2-finger / Allegro 4-finger, zero welds) | changed |
| Link jumping, climbing, paragliding, and Recall time reversal | Not there (wheeled mobile manipulators) | missing |
| Optional bonus treasure chest on high ledge | Not there | missing |
| Shrine interior ambient sound / Zonai statue blessing chamber | Not there | missing |

*(Exact tally across all 10 rows: `5 kept`, `2 changed`, `3 missing` -> `(5 + 2*0.5) / 10 = 6.0 / 10 = 60%`.)*

| Question | Yes or no | What shows it |
|---|---|---|
| 1. Would a player recognize it? | No | `scene.png` and `closeup.png` clearly read as an ancient stone-and-bronze seesaw shrine with glowing cyan orbs and emerald runes, but lack unmistakable *TotK* Zonai spiral-gate reliefs, so a blind viewer may guess a generic temple puzzle. |
| 2. Is it complete? | Yes | `win.mp4` (`0..166.35 s`), `win_ur5e_allegro.mp4` (`0..144.54 s`), and `win_tidybot.mp4` (`0..143.74 s`) play the complete shrine puzzle from near-terrace start to emerald gate activation (`shrine_gate_activated`). |
| 3. Is everything there that matters? | Yes | `60%` (`6.0/10`) of level elements are present (`RULES.md`), and every win/loss condition (bridge tipping, chasm orb loss, orb sockets, pedestal switch) is enforced. |
| 4. Does the robot do the real work? | Yes | `robot1_work.png`, `robot2_work.png`, `robot3_work.png`, `win.mp4`, `win_ur5e_allegro.mp4`, and `win_tidybot.mp4` show all three robots driving across the chamber, gripping heavy blocks and orbs by real friction (zero weld constraints), pushing the bronze bolt, and pressing the switch. |
| 5. Does it count like the game? | Yes | `win.mp4`, `lose.mp4`, `win_ur5e_allegro.mp4`, and `win_tidybot.mp4` display live HUD scores (`0..7` / `0..100`) alongside in-world emerald rune illumination on tray slots, bolt housing, orb sockets, pedestal, and archway. |
| 6. Are the materials real? | Yes | `scene.png` and `closeup.png` show 6 Poly Haven CC0 1K textures on all major stone, moss, flagstone, plank, timber, and bronze surfaces (minor flaw: glowing orbs, rune strips, and robot chassis deck are solid-shaded). |
| 7. Is the light real? | No | Lighting is clear and readable everywhere (`scene.png`, `robot2_work.png`, `robot3_work.png`), but shadow edges on the terrace flagstones show jagged shadow-map pixels (`scene.png`, `results/wrist.png`) and rune strips do not cast local light. |
| 8. Are the shapes real? | Yes | `closeup.png`, `robot1_work.png`, `robot2_work.png`, and `robot3_work.png` show multi-part fluted columns, recessed 8-segment sockets, ringed orbs, banded blocks, and authentic Menagerie Panda, UR5e+Allegro, and Stanford TidyBot meshes (minor flaw: rectangular grab handles are simplified for robotic tips). |
| 9. Is the place finished? | Yes | `scene.png` encloses the chamber with mossy walls, fluted columns, chasm cliffs, fulcrum pier, overhead ward lintel, and back shrine archway (minor note: dark slate exterior outside the cutaway camera side). |
| 10. Does the model see the same? | Yes | `model_view.png` and `results/wrist.png` show `main_cam` and right-side-up `wrist_cam` from the identical live MuJoCo EGL renderer with the orb handle clearly centered before grasp. |

- **Faults found**:
  - Shadow-map edge aliasing on terrace flagstones (Question 7).
  - Unmistakable *TotK*-specific Zonai iconography not yet sculpted (Question 1).
  - All other table faults checked and clear: 3 real named Menagerie robots (`panda`, `ur5e` + `allegro`, `stanford_tidybot` with Kinova Gen3 + Robotiq 2F-85) across both `gripper` and `dexterous` hand types, real friction grasps with zero `mjEQ_WELD` constraints and bilateral contacts verified, single live MuJoCo EGL renderer (zero Blender), 216 distinct seeded layouts, fresh commit-locked trials (`787676a` / `5886240` / `01be675`), full 20 Hz qpos/qvel/contact recordings (`recordings.zip` / `recordings_ur5e_allegro.zip` / `recordings_tidybot.zip`), non-grasp/place actions (`driving`, `pushing`, `pressing`) documented, and all RULES.md sources verified.
- **Missing in the table of `RULES.md`**: Ambient audio / blessing-chamber cutscene after gate activation (left out) and explicit distinction between seesaw tipping and chasm-loss mechanics (covered in Rules table above).
- **Not shown, or not checked**: Not evaluated with an external VLM or learned policy end-to-end; not verified inside the commercial Nintendo Switch game itself.
