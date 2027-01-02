# Notes

Working engineering record for `zelda-totk-shrine-bridge` (*Zelda: Tears of the Kingdom* — Ancient Shrine Counterweight Bridge & Orb Puzzle, ability: `Understanding mechanisms`).

## The brief

- **Proposal**: [primorLee/Game2Sim#119](https://github.com/primorLee/Game2Sim/issues/119).
- **Part**: Ancient shrine counterweight seesaw bridge and three-orb altar puzzle inspired by *Rotsumamu Shrine — A Balanced Plan*.
- **Robot**: Official Franka Emika Panda (7-DoF arm + coupled two-finger gripper from `google-deepmind/mujoco_menagerie`) mounted on a `0.48 m x 0.48 m` wheeled mobile base (`base_x`, `base_y`, free gravity `base_z`, unlimited `base_yaw`, total mass `52.5 kg`).
- **Mechanism & Decision Tested**: A cantilevered `18.0 kg` timber-and-bronze seesaw bridge (`bridge_hinge` joint, far-biased COM `+0.139 m` -> `+24.5 N*m` torque) pitches past `18.0 deg` when the robot crosses unanchored (`cross_unanchored` losing plan). Placing both `2.0 kg` stone counterweights onto the near anchor tray applies `-30.6 N*m` restoring torque, leveling the deck flush to `-0.23 deg` so the robot can physically push the sliding bronze locking bolt (`lock_bolt_joint`, `0.18 m` stroke) over the bridge catch flange before delivering 3 luminous energy orbs (`0.75 kg`) into far-altar recessed sockets and depressing the spring-loaded pedestal switch (`stabilize_then_cross` winning plan).
- **Shortcut**: `hurl_orbs_across` skips bridge stabilization and attempts a run-up + torso-twist discus throw to launch orbs airborne across the `2.24 m` chasm onto the far altar; stopped immediately by `orb_thrown` (`throw_and_parapet_enforcement`) and proven to score across the chasm when that rule is switched off.
- **Seeds**: `0..15` development & calibration; `100..115` declared evaluation seeds in `task.json`; `200..215` held-out new seeds (omitted from `task.json`).

## Measurements of the robot

Measured directly in MuJoCo 4.2.0 (`dt = 0.002 s`, `cone = elliptic`, `impratio = 10`, finger pad `friction = 2.0`, `solref = "0.004 1"`, `priority = 1`, coupled fingers `40 N/finger`).

| Measure | Value | Compared with |
|---|---|---|
| Grip hold force (counterweight `2.0 kg`) | `40 N x 2.0 x 2 = 160 N` tangential capacity (`8.15x` safety factor over `19.62 N` weight); 6-route turning + 4 hard-stop carry test: `21.76 mm` max displacement, zero drops (`final_z = 0.565 m`) | Target safety factor `>= 2.0` (`references/robot.md`) |
| Grip hold force (energy orb `0.75 kg`) | `160 N` tangential capacity (`21.7x` safety factor over `7.36 N` weight); 6-route turning + 4 hard-stop carry test: `17.23 mm` max displacement, zero drops (`final_z = 0.595 m`) | Target safety factor `>= 2.0` |
| Push force of wheeled base & arm | Base linear actuators `+/-260 N` (`X`, `Y`), `+/-90 N*m` (`yaw`); Panda arm `+/-87 N*m` (joints 1-4), `+/-12 N*m` (joints 5-7) | Bolt slide `frictionloss = 3.8 N` (`damping = 22 N*s/m`); pedestal spring `~14 N` at `0.038 m` depression |
| Horizontal & vertical arm reach | `0.34 m` to `0.68 m` comfortable horizontal reach from base center (`link0` at `(+0.06, 0, 0.30) m`); reaches floor handles (`z = 0.178-0.206 m`), bolt paddle (`z = 0.095 m`), and pedestal (`z = 0.370-0.420 m`) | All near/far objects, anchor tray slots (`X = -0.92, -0.64 m`), and bolt housing (`X = -0.82 m`) verified reachable on 216/216 scanned seeds |
| Gripper aperture width | `0.080 m` max opening (`2 x 0.040 m` coupled finger slides) | Narrowest handle flats: counterweight iron handle `0.036 m`, orb crown finial `0.038 m` (`> 2x` aperture clearance) |
| Robot footprint & turning clearance | `0.48 m x 0.48 m` base (`0.68 m` diagonal when rotating) | Unobstructed bridge driving lane `1.08 m` wide (`0.60 m` straight margin, `0.40 m` diagonal margin) |
| Driving speed (free vs loaded) | Free average `0.452 m/s` (`0.62 m/s` peak); carrying `2.0 kg` counterweight average `0.338 m/s` (`0.44 m/s` peak) | Median full winning route `35.6 m`; dev win mean `161.6 s`, max `197.2 s` vs `270.0 s` limit |
| Isolated action durations | Grasp `6.2-6.6 s`, place on tray `~5.8 s`, push lock bolt `~4.8 s`, place in socket `~6.0 s`, press switch `~3.8 s` | Fits cleanly inside `270.0 s` limit with `> 35%` headroom |
| Isolated bridge counterweight equilibrium | `0 CW`: `+2.50 deg` -> bolt blocked at `0.020 m` (`locked = False`); `1 CW`: `+0.53 deg` -> bolt blocked at `0.020 m` (`locked = False`); `2 CW`: `-0.23 deg` -> bolt slides full `0.180 m` (`locked = True`) | Proves both counterweights are physically necessary before bolt engagement |
| Timestep halving invariance (dev seed 0) | `dt = 0.002 s` vs `dt = 0.001 s`: `win` `159.53 s` vs `159.53 s` (`7.0/100`), `lose` `16.95 s` vs `16.95 s` (`bridge_tipped`), `lose_rule_off` `122.39 s` vs `122.37 s` (`4.0/65`), `shortcut` `11.20 s` vs `11.20 s` (`orb_thrown`) | Outcomes and scores 100% invariant to halving `dt` |

## Done

- Pure-stdlib rules (`env/rules.py`), event detectors (`env/detect.py`), seeded layout generator & fault checker (`env/layout.py`), and `env/trial.py` with full unit tests (`tests/test_rules.py`, `tests/test_detect.py`, `tests/test_layout.py`, `tests/test_agent.py`, `tests/test_reset.py`).
- Scanned 216 layouts (`seeds 0..215`) via `scan_layouts.py`: 0 problems, 216 unique layouts.
- Built procedural photorealistic shrine scene (`env/scene_builder.py`) with real Franka Emika Panda + 6 Poly Haven CC0 1K textures, visual-vs-collision separation (`contype=0` for decorative details), atmospheric lighting, `main_cam`, and `wrist_cam`.
- Verified all 64 development trials (`seeds 0..15`): `win` 16/16 (`7.0/100`, mean `161.6 s`, max `197.2 s`), `lose` 0/16 (`16x bridge_tipped`), `lose_rule_off` 16/16 (`4.0/65`), `shortcut` 0/16 (`16x orb_thrown`).
- Verified shortcut rule-off proof (`throw_and_parapet_enforcement` OFF on dev seeds `0..3`): orbs physically launch across the `2.24 m` chasm onto the far altar and score (`15-45` benchmark points, `3/3` orbs on seed 0) without counterweights or bridge locking.
- Built visual/proprioceptive external agent wrapper (`env/agent.py`) with optional HTTP JSON server and live MuJoCo tests (`tests/test_agent.py`).
- Visually inspected `results/preview.png` (`1280x720`) and `results/wrist.png` (`640x480`).

- Verified all 80 official trials on commit `787676a` (`code = 3c35b6ce40`): evaluation `seeds 100..115` (`win` `16/16` at mean `153.64 s`, `lose` `0/16` `16x bridge_tipped` at mean `16.86 s`, `lose_rule_off` `16/16` at mean `115.03 s`, `shortcut` `0/16` `16x orb_thrown` at mean `11.59 s`) + held-out new `seeds 200..215` (`win` `16/16` at mean `150.53 s`), `--try nothing --seeds 100` (`not completed, score 0, 270.0 s, time_limit_expired`), shortcut rule-off proof `--try hurl_orbs_across --off throw_and_parapet_enforcement --seeds 100-103` (scores `45, 45, 30, 30`), and `--replay --seeds 100-102` (`12/12` trials identical).
- Recorded 20 Hz full-state gzip-JSONL files for all 16 evaluation winning trials (`100..115`) plus seed `100` loss (`recordings.zip`), rendered `1280x720` H.264 `win.mp4` and `lose.mp4` with `wrist_cam` PiP and HUD, visually inspected 24-frame (`win`) and 12-frame (`lose`) contact sheets against `results/trials.csv`, and uploaded all artifacts to immutable GitHub Release `zelda-totk-shrine-bridge-v1` with SHA-256 verification in `results/artifacts.sha256`.

## Open

- Companion Robot 2 (`tasks/zelda-totk-shrine-bridge-ur5e-allegro/`, Wheeled UR5e + Wonik Allegro 16-DoF 4-finger dexterous hand) and Companion Robot 3 (`tasks/zelda-totk-shrine-bridge-tidybot/`, Stanford TidyBot with Kinova Gen3 7-DoF arm + Robotiq 2F-85 2-finger parallel gripper) — together with the full 10-question self-audit (`skills/game2sim/references/review.md`) across all three robots — are documented in [`../zelda-totk-shrine-bridge-ur5e-allegro/NOTES.md`](../zelda-totk-shrine-bridge-ur5e-allegro/NOTES.md) and [`../zelda-totk-shrine-bridge-tidybot/NOTES.md`](../zelda-totk-shrine-bridge-tidybot/NOTES.md).

## Failed, and why

1. **Menagerie Panda default gripper bias (`biasprm="0 -100 -10"`)**: Produced only `1.8 N` clamping force on a `3.6 cm` handle, dropping the `2.0 kg` counterweight on lift. **Fix**: Upgraded `actuator8` to real Franka Hand stiffness (`40 N/finger`, `forcerange="-80 80"`, `gainprm="4500"`, `biasprm="0 -4500 -80"`) plus pad `friction="2.0 0.01 0.001"`, `solref="0.004 1"`, `priority="1"`.
2. **MuJoCo 4.2.0 in-memory `.jpg` texture loading**: `from_xml_string(assets=...)` rejected `.jpg` bytes with `unsupported content type`. **Fix**: Decode the 6 CC0 `.jpg` textures to in-memory `.png` bytes once per process via Pillow in `load_binary_assets()`.
3. **Mobile base stuck on floor & actuator affine bias**: Terrace friction (`0.90`) overrode wheel rolling friction (`0.03`), and `<general>` omitted `biastype="affine"`. **Fix**: Added `priority="1"` to wheel contact spheres and `dyntype="none" biastype="affine"` to base actuators.
4. **Jacobian IK missing `mj_comPos`**: `mj_jacSite` returned zero Jacobian without calling `mj_comPos(model, ik_data)` after `mj_kinematics`. **Fix**: Added `mj_comPos` and pre-allocated a reusable `_ik_data` buffer.
5. **Unanchored wheels snagging on `+5.6 cm` bridge lip**: `5.5 cm` wheel radius was smaller than the initial bridge lip height. **Fix**: Increased wheel radius to `0.085 m` and tuned bridge equilibrium tilt to `+2.5 deg` (`+4.2 cm` lip < half wheel radius).
6. **`base_yaw` joint limit lockup (`[-12.566, +12.566]` rad) on multi-trip dev seeds**: Continuous shortest-angle wrapping accumulated beyond `-4*pi` on seeds `2, 6, 7, 8, 10, 11, 12, 14`, pinning the base heading until timeout. **Fix**: Set `base_yaw` `limited="false"` with wide `ctrlrange="-1000 1000"`.
7. **Near-terrace objects spawning inside bolt/tray standing zones (dev seeds `0, 2, 6, 12`)**: Orbs spawned within `0.33-0.51 m` of the robot's standing pose for `push_lock_bolt` and were nudged while aligning to the bolt. **Fix**: Reserved `bridge_gate`, `tray_approach`, and `bolt_approach` work zones in `env/layout.py`, inflated A* terrace obstacle clearance to `0.50 m`, and added an explicit `faults()` regression check + unit test in `tests/test_layout.py`.
8. **Early shortcut throw falling `0.15 m` short of far altar**: Low release height (`0.50 m`) and lateral yaw deflected orbs onto the far chasm lip. **Fix**: Added a synchronized forward run-up + base twist + high discus whip (`yaw0 = -0.30`, release step `15`), landing orbs cleanly across the chasm at `X = +1.46..+2.62 m` when `throw_and_parapet_enforcement` is switched off.
9. **`start` snapshot differed between `bridge_tipping` ON vs OFF**: Including settled `bridge_deg` in `_snapshot_start()` caused `win` (`2.50 deg`) and `lose_rule_off` (`0.17 deg`) on the same seed to report different start dictionaries. **Fix**: Removed `bridge_deg` from `_snapshot_start()` so all conditions on a seed share an identical initial layout snapshot.
10. **A* far-altar socket-rim snagging on tight layouts (eval seed `110`, held-out seeds `202`, `206`, `210`)**: Far-altar recessed socket brass rims have a `0.165 m` outer collision radius (`0.345 m` base half-diagonal + `0.165 m` = `0.51 m` clearance needed during transit), whereas initial A* radii (`0.43-0.44 m`) let the planner attempt narrow gaps between adjacent sockets or trapped `start_c` inside a just-placed socket's inflated circle. **Fix**: Matched A* clearance radii to true physical extents (`0.52 m` far sockets, `0.53 m` pedestal, `0.46 m` near objects; `_choose_standing_pose` strictly `+0.02 m` wider) and added clean `nearest_free()` escape-cell routing from adjacent manipulation poses — yielding `48/48` (`16/16` dev, `16/16` eval, `16/16` held-out) winning completions with `max t = 179.2 s`.
