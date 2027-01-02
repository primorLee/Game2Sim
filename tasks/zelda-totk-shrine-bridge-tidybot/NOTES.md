# Notes

Working engineering record and 10-question self-audit for `zelda-totk-shrine-bridge-tidybot` (*Zelda: Tears of the Kingdom* — Ancient Shrine Counterweight Bridge & Orb Puzzle, Robot 3: Stanford TidyBot — holonomic wheeled mobile base + Kinova Gen3 7-DoF arm + Robotiq 2F-85 2-finger parallel gripper, ability: `Understanding mechanisms`).

## The brief

- **Proposal**: [primorLee/Game2Sim#119](https://github.com/primorLee/Game2Sim/issues/119).
- **Companion Robot 1**: [`tasks/zelda-totk-shrine-bridge/`](../zelda-totk-shrine-bridge/) (Wheeled Franka Emika Panda, 7-DoF arm + 2-finger parallel gripper, `{"base": "wheeled", "hand": "gripper", "robots": 1}`).
- **Companion Robot 2**: [`tasks/zelda-totk-shrine-bridge-ur5e-allegro/`](../zelda-totk-shrine-bridge-ur5e-allegro/) (Wheeled Universal Robots UR5e 6-DoF arm + Wonik Allegro Right 16-DoF 4-finger dexterous hand, `{"base": "wheeled", "hand": "dexterous", "robots": 1}`).
- **Robot 3 (this folder)**: Official Stanford TidyBot (`google-deepmind/mujoco_menagerie@75baad4`, MIT License: holonomic mobile base + Kinova Gen3 7-DoF arm + Robotiq 2F-85 2-finger parallel gripper) mounted inside the gravity-loaded wheeled `mobile_base` (`69.101 kg` total mass, `{"base": "wheeled", "hand": "gripper", "robots": 1}`).
- **Shared Scene & Parity**: Bit-for-bit identical shrine chamber, cantilevered seesaw bridge, counterweights, orbs, sockets, pedestal switch, seeded layouts (`start` hash matches Robot 1 and Robot 2 across all 32 evaluation and held-out seeds), rules, `270.0 s` time limit (`1.0x`), scoring, and win/lose/shortcut plans. Every grasp uses real bilateral Robotiq 2F-85 left+right silicone pad friction contact (`left_con >= 1` and `right_con >= 1`, zero `mjEQ_WELD` constraints, zero gluing, zero teleportation).
- **Seeds**: `100..115` declared evaluation seeds in `task.json`; `200..215` held-out new seeds (omitted from `task.json`).

## Measurements of the robot

Measured directly in MuJoCo `4.2.0` (`dt = 0.002 s`, `cone = elliptic`, `impratio = 10`, Robotiq 2F-85 tendon actuator `0..255`, `neq = 3` internal Robotiq 4-bar linkage connect/joint equalities only — zero `mjEQ_WELD` constraints).

| Measure | Value | Compared with |
|---|---|---|
| Robot DOF & mass | `nq = 57`, `nv = 52`, `nu = 11` (`3` base + `7` Kinova Gen3 + `1` Robotiq 2F-85 tendon), `neq = 3` (zero `mjEQ_WELD` constraints), total robot mass `69.101 kg` | Same `0.48 m x 0.48 m` omni-wheel contact footprint as Robot 1 (`52.5 kg`) and Robot 2 (`55.64 kg`) |
| Robotiq 2F-85 pad aperture | `0.0825 m` open (`GRIP_OPEN = 0`), `0.0006 m` closed (`GRIP_CLOSE = 255`) | Narrowest handle flats: counterweight `0.036 m`, orb crown `0.038 m` (`> 2.1x` open clearance) |
| Bilateral grasp & carry stability (counterweight `2.0 kg`) | `grasp_s = 6.66 s`, pad contacts `(left=6, right=5)` at close, `(8, 4)` after lift, `(8, 8)` after 4 turning + hard-stop maneuvers; `final_z = 0.774 m`, zero drops | Real bilateral left+right Robotiq silicone pad friction (`left_con >= 1 and right_con >= 1`, zero welds) |
| Bilateral grasp & carry stability (energy orb `0.75 kg`) | `grasp_s = 7.02 s`, pad contacts `(left=8, right=8)` at close, `(4, 4)` after lift, `(8, 8)` after 4 turning + hard-stop maneuvers; `final_z = 0.813 m`, zero drops | Real bilateral left+right silicone pad friction, zero welds |
| Unweighted bridge equilibrium & step speed | Initial settled bridge tilt `+2.50 deg`; `1000 mj_step = 74.7 ms`; `1 solve_ik(16 iters) = 3.6 ms` (uses `mujoco.mj_fwdPosition`) | Identical `+2.50 deg` seesaw mechanics to Robot 1 & Robot 2; fast headless CPU execution |
| Arm & base actuation | Base `+/-260 N` linear, `+/-90 N*m` yaw; Kinova Gen3 `+/-39 N*m` (large joints 1-4), `+/-9 N*m` (small joints 5-7); Robotiq 2F-85 `0..255` (`forcerange="-5 5"` tendon) | Bolt `frictionloss = 3.8 N`, switch spring `~14 N` |
| Timestep halving invariance (eval seed 100) | `dt = 0.002 s` vs `dt = 0.001 s`: `win` `143.740 s` vs `143.744 s` (`7.0/100`), `lose` `19.066 s` vs `19.068 s` (`bridge_tipped`), `lose_rule_off` `108.802 s` vs `108.804 s` (`4.0/65`), `shortcut` `14.124 s` vs `14.125 s` (`orb_thrown`) | Outcomes and scores 100% invariant to halving `dt` |

## Done

- Scanned 216 layouts (`seeds 0..215`) via `scan_layouts.py`: 0 problems, 216 unique layouts (`results/layouts.csv`), bit-for-bit identical `start` hashes to Robot 1 and Robot 2 across all 32 evaluation and held-out seeds.
- Passed all 40 unit tests (`python3 -S -m unittest` pure-stdlib + MuJoCo 4.2.0 `test_agent.py`, `test_reset.py` including 60 s stillness and `test_bilateral_robotiq_pad_grasp_without_welds`).
- Verified all 80 official trials on commit `01be675` (`code = b4e0d25c67`): evaluation `seeds 100..115` (`win` `16/16` at mean `145.43 s`, `lose` `0/16` `bridge_tipped x 16` at mean `16.69 s`, `lose_rule_off` `16/16` at mean `106.64 s`, `shortcut` `0/16` `orb_thrown x 16` at mean `11.70 s`) + held-out new `seeds 200..215` (`win` `16/16` at mean `150.23 s`).
- Verified deterministic replay (`--replay --seeds 100-102`: `12/12` identical), idle trial (`--try nothing --seeds 100`: `0`, `270.0 s`, `time_limit_expired`), and shortcut rule-off proof (`--try hurl_orbs_across --off throw_and_parapet_enforcement --seeds 100-103`: scores `30, 30, 0, 30` across the chasm).
- Rendered live MuJoCo EGL (`MUJOCO_GL=egl`) pictures (`results/preview.png`, `results/wrist.png`, `robot3_work.png`), recorded all 16 eval wins + seed 100 loss into `recordings_tidybot.zip`, rendered `win_tidybot.mp4` (`1280x720`, H.264, `wrist_cam` PiP + HUD), visually inspected every PNG and video contact sheet, and published immutable GitHub Release `v3-zelda-totk-shrine-bridge` with SHA-256 checksums in `results/artifacts.sha256`.

## Failed, and why

1. **Robotiq 2F-85 90-degree jaw alignment offset (`tb_base quat="0 -1 1 0"`)**: Initial `_hand_down_mat(yaw)` opened the Robotiq pads along `+/-X` (`pad_vec = [0.09, 0, 0]`) instead of `+/-Y`, landing on top of the `0.12 m` counterweight crossbar instead of straddling its `3.6 cm` flat sides. **Fix**: Added `+math.pi / 2.0` yaw offset in `_hand_down_mat(yaw)`, immediately yielding `(6, 5) -> (8, 8)` bilateral silicone-pad contacts and a `143.74 s` (`7/7`, `100/100`) win on seed 100.
2. **Discus shortcut throw deflected into chasm (`tb_shoulder_link quat="0 1 0 0"`)**: Because Kinova Gen3's `tb_shoulder_link` inverts the `tb_joint_1` Z-axis, the initial lateral discus swing flung `orb_0` sideways into the chasm when `throw_and_parapet_enforcement` was switched off. **Fix**: Switched to a laser-straight overhead shoulder catapult (`tb_joint_2: -1.40 -> +1.15`, release at step `17`, `v_rel = [3.58, 0.00, 3.81] m/s`), landing orbs dead center on the far altar (`X = +2.07 m`, scoring `30/100` on seeds `100, 101, 103` when enforcement is off and triggering `orb_thrown` on `16/16` trials when enforcement is on).
3. **Far-terrace chasm parapet snag on held-out seeds `201` and `206` (`6/7`, `80/100` timeout)**: After seating `orb_2` in `socket_2`, A* routed through `(1.44, 0.97)` without accounting for `parapet_far_pos` (`X <= 1.21, Y >= bridge_y + 1.38`), wedging `wheel_col_rl` against `parapet_far_pos` and `wheel_col_fr` against `socket_2_rim_4`. **Fix**: Added exact parapet-box clearance (`parapet_hit(..., clear=0.35)`) into `_plan_terrace_path` and verified far-terrace standing-pose reachability in `_choose_standing_pose`.
4. **A* scale jump skipping wide outer corridor on held-out seed `212` (`6/7`, `80/100` timeout)**: When `_plan_terrace_path` stepped directly from `scale=1.0` to `0.88`, it skipped the wide-open north corridor around `socket_0` (valid at `0.95` and `0.90`) and squeezed through a `0.489 m` gap between `socket_0` and `socket_2` (`< 0.526 m` physical wheel-diagonal clearance). **Fix**: Set cascading scales `(1.0, 0.95, 0.90, 0.85)` in `_plan_terrace_path` and matching `(1.0, 0.95, 0.90)` reachability vetting in `_choose_standing_pose`, lifting held-out new seeds to `16/16` (`mean 150.23 s`).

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
| Ultrahand telekinetic lifting and fusing of blocks | Replaced by physical friction grasps (Panda 2-finger / Allegro 4-finger / Robotiq 2F-85, zero welds) | changed |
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
