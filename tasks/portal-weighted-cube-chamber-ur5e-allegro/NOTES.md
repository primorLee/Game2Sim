# Work record — Portal: Weighted Cube & Aperture Chamberlock (UR5e + Wonik Allegro)

## Empty-scene robot measurements (Universal Robots UR5e + Wonik Allegro Right Hand)

| Measure | Measured value (MuJoCo 4.2.0) | Chamber requirement |
|---|---|---|
| Arm reach (on `0.28 m` wheeled pedestal) | `0.85 m` radial (floor `z = 0.08 m` to shelf `z = 1.22 m`) | Cube handles at `z = 0.268–0.47 m`, Release Lever tip at `z = 0.65 m` (`0.55 m` stand offset) |
| Hand aperture & actuation | `204 mm` open (`~240 mm` hyper-extended release), `8.6 mm` closed pinch; 16 revolute joints, `±1.1 Nm` torque cap (~`22 N` normal force per finger across 3 fingers + opposing thumb) | `34 mm` cube handle bar and `32 mm` release lever lug |
| Payload & grip stability | `1.5–3.0 kg` lifted cleanly from floor and carried at `1.1–1.3 m/s` with real bilateral thumb+finger contacts (`thumb_con >= 1`, `finger_con >= 2`, `cone="elliptic"`, `impratio="10"`), zero welds | `2.20 kg` Weighted Storage Cube A & Companion Cube B carried at `1.20 m/s` |
| Rover footprint & doorway clearance | `0.50 m × 0.50 m` mobile base, tucked `Q_HOME` / `Q_CARRY` elbow height `< 0.86 m` | `1.76 m` Glass Security Gate & Hazard Corridor doorway; `1.00 m` Pedestal Dropper shroud bottom |
| Speed (free / loaded) | `1.62 m/s` free, `1.20 m/s` loaded (`2.05 / 1.25 rad/s` yaw) | `~18.96 m` median win route; completes in `~53.8 s` mean (`1.0x` time scale, `80.0 s` clock) |

## Done

- Created second robot embodiment `portal-weighted-cube-chamber-ur5e-allegro` (`{"base": "wheeled", "hand": "dexterous", "robots": 1}`) sharing the **100% identical** Aperture Science Test Chamber scene, procedural textures, 2.20 kg Weighted Cubes, 860 N/m Super Buttons, Sliding Glass Security Gate, sweeping Hazard Bars, Hinged Release Lever, Pedestal Dropper, Chamberlock Exit Door, rules, seeds (`100..115` declared, `200..215` unseen), scoring, and `80.0 s` clock (`1.0x` time scale) with Robot 1 (`../portal-weighted-cube-chamber/`).
- Integrated Universal Robots UR5e 6-DOF arm + Wonik Allegro Right 16-DOF 4-finger dexterous hand (Google DeepMind MuJoCo Menagerie commit `75baad4273c9baa79bbafd158a96098831a96b3a`, BSD-3-Clause) with exact-quaternion damped-LS 6-DOF IK, bilateral multi-finger contact detection (`thumb_gids` AND `finger_gids` required by `Held`), and elliptic friction cones (`cone="elliptic" impratio="10"`). Zero welds, zero gluing, zero teleportation.
- Verified `36/36` unit tests pass with MuJoCo (`29/29` pure-stdlib tests pass, `7` MuJoCo tests cleanly skipped under `python3 -S`) and `216/216` layouts (`seeds 0-215`) pass with **0 problems** (`results/layouts.csv`).
- Executed all 80 trials (`16×4` declared on `100..115` + `16` unseen `win` on `200..215`) plus `shortcut` rule-off ablation (`22.00 s` completion when `dual_button_and_lever_enforcement` is OFF), exact bit-for-bit replay verification, and idle baseline (`--try nothing --seeds 100`).

## Attempts that failed, and what fixed them

1. **Orientation reflection & 180-deg IK singularity:** An initial top-down hand matrix had `det = -1` (reflection) and a skew-symmetric rotation error `0.5*(Re - Re.T)` stalled near 180 deg. Replaced with a true right-handed SO(3) matrix (`_rot_z(yaw) @ [[0,0,1],[0,1,0],[-1,0,0]]`) and exact quaternion error (`mju_mat2Quat` + `mju_subQuat`), giving sub-millimeter IK convergence.
2. **Base recoil & off-center finger alignment during cube carry:** Velocity-actuated base recoil (`~5 cm`) during asymmetric UR5e arm swing and `grip_site`'s `+20.5 mm` palm-Y offset toward the index finger caused Cube A to slip during turns. Adding active base-position braking inside `move_arm_smooth`, centering the middle finger over the 136 mm handle bar (`+R @ [0, 0.0205, 0]`), and adding 1-step gravity-sag IK compensation produced solid 4-finger bilateral grasps.
3. **`forearm_link <-> palm` collision at Pedestal Dropper:** Approaching Companion Cube B with `rel_jaw = -pi/2` caused UR5e `wrist_2` self-collision. Restricting symmetric handle yaw to `rel_jaw in (-pi/4, +3*pi/4]` kept `wrist_2` on the collision-free `+Y` branch across all seeds.
4. **Allegro fingertips catching the hollow handle slot on button release:** Because anthropomorphic 12 cm fingers lengthen downward by ~4.5 cm as they uncurl, keeping the wrist stationary with the thumb rotated across (`tha0 = 1.25`) jammed the fingertips between the cube top and handle underside on seeds `105, 106, 108, 209`. Switching to a two-phase release (relax pinch + swing thumb sideways to `tha0 = 0.30..0.40`, then lift wrist `+8 cm` synchronously while hyper-extending fingers to `Q_AL_RELEASE`) eliminated release hooking across all 32 winning seeds (`16/16` declared + `16/16` unseen).
5. **Seed 115 lever arrival contact:** Outstretched Allegro fingers in `Q_HOME` (`z = 0.56–0.68 m`) grazed `lever_lug_c` when arriving at the lever stand on seed `115`. Lifting the arm to a high tucked approach pose (`Q_HOME + [0, -0.60, -0.45, 1.05, 0, 0]`, `min_z > 0.72 m`) before driving to the lever stand plus a fist follow-through fallback achieved `16/16` lever latches in both `win` and `lose_rule_off`.
6. **Honest non-zero drop on `shortcut` seed 101:** In `shortcut` (which attempts to re-grasp Cube A after seating it on the spring-loaded Button 1), Cube A settles rotated `-26 deg` on seed 101 and slips during re-lift (`1/16` `shortcut` seeds ends early at `15.87 s` while `15/16` reach `single_cube_relay_attempt` and time out at `80.0 s`; overall `shortcut` remains `0/16` completed).

## Open / known limits

- Simulation-only verification (not played in original *Portal*, not tested on physical UR5e + Allegro hardware, and not yet evaluated with a learned/VLM policy).
- Wheeled rover uses a planar non-tipping 3-DOF base (`base_x`, `base_y`, `base_yaw`); wheels are visual.
