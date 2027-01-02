# Notes — subnautica-cyclops-power-cells-ur5e-allegro

Engineering log, measured UR5e + Wonik Allegro robot specifications, failure diagnoses and fixes, and an honest 10-question self-audit (`skills/game2sim/references/review.md`) for `subnautica-cyclops-power-cells-ur5e-allegro`.

## Robot Specs (Measured in MuJoCo 4.2.0)

- **Manipulator**: Universal Robots UR5e 6-DOF industrial arm (`shoulder_pan`, `shoulder_lift`, `elbow`, `wrist_1`, `wrist_2`, `wrist_3`; `±150 Nm` proximal / `±28 Nm` wrist joint torque limits) paired with a Wonik Allegro Right 16-DOF 4-finger dexterous hand (`ff`, `mf`, `rf`, `th`, `4` joints per finger, `±0.70 Nm` per finger joint), sourced from `google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a` (`BSD-3-Clause`).
- **Measured workspace & aperture**:
  - Horizontal reach (`arm_mount` shoulder axis to `grip_site`): `r_max = 0.811 m`.
  - Hand aperture (`th_tip` to `mf_tip` Euclidean distance): `203.1 mm` open (`Q_AL_OPEN`), `57.5 mm` closed pinch (`Q_AL_CLOSE`), enveloping the `34 mm` power-cell and hull-patch carry bails cleanly.
  - Pure contact grasp verification: every pickup requires simultaneous real MuJoCo contact from both the opposing thumb (`thumb_con >= 1` across `th_*` geoms) and at least one opposing finger (`finger_con >= 1` across `ff_*`, `mf_*`, `rf_*` geoms) with the object lifted off the deck (`z > 0.015 m`) and closed finger command — zero welds, zero gluing, zero teleportation.
  - Multi-seed physical sweep (prior to trial freeze): `40/40` `win` passes across dev `0..7` + declared `100..115` + unseen `200..215` (`167.72–174.05 s`, `8/8 pts`, `0` prohibited events) and `16/16` `lose_rule_off` passes (`167.27–171.60 s`, `8/8 pts`).

## Failed and why

1. **Default outstretched `Q_CARRY` pose collided with North engine-bay back wall (`engine_back_c`) during `drive_to` (`40 s` navigation timeout)**
   - *Cause*: Initial carry posture placed `palm` at `x = +0.751 m, z = 0.377 m` forward of the rover base, which clipped the `0.56 m`-tall `engine_back_c` housing when maneuvering at `bay["stand"]` (`0.70 m` in front of `engine_back_c`).
   - *Fix*: Solved compact tucked `Q_HOME` and `Q_CARRY` poses holding `grip_site` at `x ≈ 0.42 m, z ≈ 0.64–0.72 m` (30 cm tighter and safely above `engine_back_c`), eliminating all transit collisions.
2. **Reflection matrix in initial `_hand_down_mat` produced `R_err = 2.0` in damped least-squares IK**
   - *Cause*: A candidate hand orientation frame had determinant `-1` (improper reflection instead of `SO(3)`), preventing the 6-DOF IK solver from converging in orientation.
   - *Fix*: Replaced with proper right-handed `SO(3)` matrices (`det = +1`) verified analytically and numerically before full trials.
3. **Pure vertical fingers-down (`90°`) bumped cell caps; pure flat palm-down (`0°`) collided with `engine_back_c` on North bays**
   - *Cause*: In `Q_AL_OPEN`, straight-down Allegro fingers extend `13.4 cm` below `grip_site`, clipping the cell cap (`7.7 cm` below the bail) and tilting cells ~30°. Conversely, flat palm-down either extended open fingers (`13.3 cm`) or `wrist_3_link` (`19 cm` along `palm -Z`) into `engine_back_c` (`14 cm` behind bay center).
   - *Fix*: Adopted a `63°` wrist-up natural reach frame (`_hand_down_mat`), keeping `wrist_1/2/3` up and back toward the rover while angling all 4 fingers cleanly onto the `34 mm` carry bail with `5°–9°` carry tilt and zero wall collisions.
4. **Asymmetric Right-hand pinch offset (`+4.6 cm`), joint-space lowering arc overshoot, and snappy finger uncurling caused charged cells to miss or tilt inside North engine bays (`bay_0`–`bay_3`)**
   - *Cause*: (a) Because Wonik Allegro Right is asymmetric, pinching a bar shifts the grasped handle `~3.2 cm` laterally toward the middle/ring fingers relative to `grip_site`. (b) Descending `42 cm` in one joint-interpolated `0.28 s` segment arced outward in `+Y` into `engine_back_c` and lagged `12–25 cm` in `Z`, so opening straight to `Q_AL_OPEN` while the cell was `6–16 cm` off the floor swept the hanging cell backward `-14 cm` (and once tripped `item_thrown`).
   - *Fix*: Applied pure-kinematic `+3.2 cm` lateral right-hand calibration in `_place_held_at`, aligned cleanly over `p_above` (`z = 0.56 m`) before a straight two-segment vertical descent (`p_above -> p_mid -> p_place`) until deck touchdown (`z <= 0.010 m`), and introduced a gentle release posture `Q_AL_RELEASE` before retracting to `p_above`. All 40 seeds (`0..7`, `100..115`, `200..215`) immediately achieved `100%` upright seating with `0` prohibited events.
5. **Initial `wrist_cam` mount pointed backward along `palm +X` toward the rover base instead of the fingers and bail**
   - *Cause*: Under the `63°` wrist-up reach, `palm +X` points back-down toward the chassis while `palm +Z` points down-forward toward the fingers and object.
   - *Fix*: Repositioned `wrist_cam` to `pos="-0.08 0.00 -0.18"` with `xyaxes="0 -1 0 -0.82 0 0.5724"`, `fovy="70"` on the wrist cuff; visually inspected `results/wrist.png` to confirm all 3 opposing fingertips and the cyan Power Cell carry bail are cleanly centered.

## Self-Audit: The Ten Questions (`references/review.md`)

Level 4 of 5. Pictures 4 of 5. Close to the game: 60% (5 lines kept, 3 changed, 4 missing across 12 Cyclops engine-room mechanics; `RULES.md` summarizes 5 kept mechanics and 1 grouped left-out row covering 6 exterior/survival mechanics).
Robots: Robot 1 (`tasks/subnautica-cyclops-power-cells`) is a Franka Emika Panda 7-DOF arm + 2-finger parallel-jaw gripper on a wheeled base (`{"base": "wheeled", "hand": "gripper", "robots": 1}`, 80/80 trials passed); Robot 2 (`tasks/subnautica-cyclops-power-cells-ur5e-allegro`) is a Universal Robots UR5e 6-DOF arm + Wonik Allegro Right 16-DOF 4-finger dexterous hand on the same wheeled base (`{"base": "wheeled", "hand": "dexterous", "robots": 1}`, 80/80 trials passed). A third distinct robot model is queued next to satisfy the new three-robot guideline.
What is good: Both robots execute the full multi-stage Cyclops repair (sealing the leaking hull breach, extracting 2 depleted power cells from walled pockets, seating 4 charged power cells via the turbine-shielded bypass corridor, and pulling the hinged propulsion breaker past 50 deg) strictly via MuJoCo 4.2.0 contact and friction with zero welds, using the exact same live EGL renderer for both model cameras and videos. The single Time-Pressure triage decision cleanly separates `win` (100%) from `lose` (0%, floods at 80.0 s) and flips to 100% when `hull_breach_flooding` is turned off.
What to change first:
1. Recognition from pictures alone (Question 1): In `main_cam` (`results/preview.png`), the room reads clearly as a sci-fi submarine power-cell engine room with abyssal ocean viewports, glowing cyan/orange power cells, and a reactor column, yet an unprimed *Subnautica* player would not necessarily identify the exact Cyclops interior from a high oblique third-person view without seeing the curved twin-tier Cyclops bulkhead silhouette and helm corridor cues. Adding a curved upper pressure-hull arch and port/starboard engine-bank wall mounts would push Question 1 to an unambiguous yes.
2. Material and geometry fidelity (Question 8): Although bulkheads and deck use 4 CC0 Poly Haven textures plus procedural deck seams and power-cell gauge graphics, the seawater breach spray plumes and power-cell carry bails remain simple geometric primitives (`cylinder`/`box` combinations) and close-up `wrist_cam` shadows show crisp shadow-map stair-stepping. Adding finer chamfered meshes for the power cells and a higher shadow-map resolution would improve macro realism.
3. Third robot model: PR #218 added a requirement for three distinct robot models across folders; this revision delivers two distinct kinds (`wheeled + gripper` Franka Panda and `wheeled + dexterous` UR5e + Wonik Allegro), with a third distinct robot model planned as the immediate follow-up commit.

| Question | Yes or no | What shows it |
|---|---|---|
| 1. Would a player recognize it? | No | `results/preview.png` and `scene.png` clearly show a deep-ocean submarine engine room with abyssal viewports, glowing cyan/red power cells, central reactor core, and leaking hull breach, but the high open-top oblique layout is stylized enough that a *Subnautica* player might guess "submarine power room" rather than specifically "Cyclops engine room" without the title. |
| 2. Is it complete? | Yes | Both `win.mp4` (Panda, 0–159 s) and `win_ur5e_allegro.mp4` (UR5e+Allegro, 0–171 s) play a complete Cyclops emergency repair episode from initial flooding (`0%`) through hull patch, 2 depleted removals, 4 charged installations, and hinged breaker restoration (`8/8 pts`, `propulsion_restored`). |
| 3. Is everything there that matters? | Yes | All core interior engine-room win/loss mechanics are present in `env/rules.py` and `env/sim.py` (escalating hull flooding, blocked depleted sockets, port/starboard charged bays, electrical arc hazard with turbine baffle occlusion, and interlocked propulsion breaker); 60% of the full Cyclops engine-room mechanic list is kept/adapted, and nothing that causes win or loss in the interior repair loop is missing. |
| 4. Does the robot do the real work? | Yes | `win_ur5e_allegro.mp4` and `win.mp4` show the wheeled robot driving through the bypass corridor, lifting the hull patch plate and seating it over the breach, vertically extracting 2 depleted cells, carrying and seating 4 charged cells, and physically pulling the hinged breaker lever past 50 deg with real contact friction (zero welds in `env/sim.py`). |
| 5. Does it count like the game? | Yes | `win.mp4`, `lose.mp4`, and `win_ur5e_allegro.mp4` HUD overlays display live reserve clock, hull flood %, hull integrity %, milestone score (`0..8 pts`), depleted/charged counts, and premature breaker fault penalties (`-1 pt` in `shortcut`), matching `env/rules.py` and `env/agent.py` player-visible observations. |
| 6. Are the materials real? | Yes | `env/scene.py` applies 4 CC0 Poly Haven 1K diffuse textures (`metal_plate_02`, `corrugated_iron`, `rusty_metal_02`, `concrete_wall_008`) plus procedural bolted steel deck plating, abyssal kelp/spore viewport art, caution chevrons, and power-cell gauge jackets across all large surfaces (`results/preview.png`, `scene.png`). |
| 7. Is the light real? | Yes | `results/preview.png` and `robot2_work.png` show directional overhead submarine lighting plus normalized local bay/deck fills (`attenuation="1.0 0.04 0.005"`), emissive cyan/amber/red status LEDs, and clear visibility of all bays, cells, and robot joints (minor flaw: close-up `wrist_cam` shadow edges show moderate shadow-map aliasing). |
| 8. Are the shapes real? | No | While both robots use real CAD STL/OBJ meshes (`franka_emika_panda`, `universal_robots_ur5e`, `wonik_allegro`) and power cells have distinct bases, cores, rings, caps, and bail posts (`closeup.png`), the leaking seawater spray jets, hull patch plate, and bay frames are still built from plain MuJoCo boxes and cylinders (`env/scene.py`). |
| 9. Is the place finished? | Yes | `scene.png` and `results/preview.png` enclose the engine room with four structural bulkheads, structural steel hull ribs, bolted deck floor, corner coolant tanks, three abyssal deep-ocean viewports with kelp silhouettes and bioluminescent spores behind them, central reactor column, and console equipment. |
| 10. Does the model see the same? | Yes | `env/agent.py:observe()` and the video renderer both call the exact same live MuJoCo 4.2.0 `env.render_camera("main_cam" | "wrist_cam")` EGL pipeline; `results/wrist.png` and `model_view.png` clearly center the Allegro fingertips directly above the cyan Power Cell carry bail. |

Faults found:
- Three-robot guideline (PR #218): Currently two distinct robot models/kinds (`Franka Emika Panda` gripper + `UR5e + Wonik Allegro` dexterous hand) are complete; a third distinct robot model is queued next.
- Seawater jets and breach patch plate are rigid primitive shapes (`env/scene.py`) rather than fluid/deformable meshes (explicitly documented as simplified in `README.md` and `RULES.md`).
- No welds, no gluing, no teleportation, no Blender rendering, no stale `code_hash`, no hidden-state leakage in `env/agent.py`, and full 20 Hz `qpos`/`qvel` recordings are packaged for every seed.

Missing in the table of `RULES.md`:
- `RULES.md`'s "Kept, changed, left out" table groups the 6 left-out exterior/survival mechanics onto one combined row and rolls the Repair Tool -> physical patch plate substitution and 6-to-4 bay scaling into the "Kept" descriptions rather than separating them into explicit "Changed" rows.

Not shown, or not checked:
- Playing `win` or `lose` inside the commercial *Subnautica* client (simulation-only verification).
- Evaluating a learned or VLM end-to-end policy from pixels.
- Third robot model (queued as the next commit to PR #173).
