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
| 4-finger Allegro aperture (`th_tip` to `mf_tip`) | `17.7–204.4 mm` (`Q_AL_CLOSE` to `Q_AL_OPEN`, 16 independent joints) | Comfortably wraps the `38 mm` jerrycan top handle and `32 mm` starter lever T-handle with bilateral thumb-vs-3-finger opposition (`thumb_con >= 1` & `finger_con >= 1`) |
| Payload & friction hold | Holds & pours `0.85 kg` jerrycan purely by 4-finger contact friction (zero welds/gluing) | Maintains `thumb_con >= 1` and `finger_con >= 4` throughout `60–75°` pour tilt |
| Mobile base + arm + hand mass & footprint | `55.64 kg` total (`34.00 kg` base + `20.99 kg` UR5e arm + `0.64 kg` Allegro hand); `0.50 m × 0.50 m` | Fits through all `>= 1.35 m` atrium passages (`>= 0.50 m` A* obstacle clearance) |
| Base cruise speed | `1.42 m/s` unloaded cap, `1.15 m/s` loaded cap (identical to Robot 1) | Matches Robot 1 mobility under uniform time scale $\lambda = 1.75\times$ |
| Turning clearance | In-place omnidirectional yaw (`1.15 rad/s` loaded cap); high-tucked `Q_CARRY` (`grip_site = [0.42, 0.0, 0.66]`) clears generator cabinet & `0.58 m` funnel rim | Clears every pillar corner and generator housing (`lever_stand` `0.60 m` south of lever pivot) |
| Timestep halving check (`dt = 0.002 s` vs `0.001 s`, dev seed `0`) | `flank_and_pour`: `6.0 / 100.0` at `265.09 s` (`dt=0.002`) vs `265.04 s` (`dt=0.001`); `direct_run`: `incapacitated` at `30.32 s` (`dt=0.002`) vs `30.32 s` (`dt=0.001`) | `< 0.02%` time drift and identical event outcomes on timestep halving |

## Done

- Ported the exact Robot 1 scene, rules, detectors, layout generator, policies, and agent interface to the wheeled UR5e + 16-DOF Wonik Allegro Right Hand (`env/ur5e_allegro/`).
- Verified `0` layout faults across `160` seeds (`results/layouts.csv`, identical to Robot 1).
- Verified `45` unit tests (`tests/test_{rules,detect,layout,agent,reset}.py`) under both `python3 -S` (no simulator) and MuJoCo `4.2.0`.
- Verified bilateral 4-finger contact grasping (`thumb_con >= 1` and `finger_con >= 1`, zero welds) across all 5 cans, pouring, and hinged lever pulls, plus timestep halving stability (`dt=0.002` vs `dt=0.001`).

## Open

- Official evaluation sweeps (`100–115`), held-out new seeds (`200–215`), live MuJoCo still/video rendering, and the 10-question self-audit are updated in the subsequent results commit.

## Failed, and why

1. **Default `wrist_cam` inside `wrist_3_link` looking backward**: The upstream `ur5e_allegro.xml` `wrist_cam` sat inside `wrist_3_link` aimed backward at the UR5e elbow rather than at the grasped object. *Fix*: patched `wrist_cam` onto `palm` (`pos="-0.065 0.115 0.115"`, oblique aim toward `grip_site`, `fovy="68"`) in `env/scene.py` and visually verified all 4 Allegro fingers and jerrycan handle dead-center.
2. **Low `Q_CARRY` colliding with generator cabinet & funnel rim**: An initial `Q_CARRY` at `z = 0.56 m` grazed the `0.58 m` generator funnel while approaching `pour_xy`. *Fix*: raised/tucked `Q_CARRY` (`grip_site = [0.42, 0.0, 0.66]`), stepped `pour_xy` to `funnel.y - 0.62`, and added non-flipped angled behind-can stand search (`240/240` cans non-flipped across 48 seeds) plus `-0.055 m` UR5e `shoulder_lift` sag compensation and adaptive pour pitch trim (`1.44 -> 1.66 rad`).
3. **Open Allegro fingers brushing generator cabinet during `pull_lever` approach**: Driving into `lever_stand` with `Q_HOME + Q_AL_OPEN` caught the extended `10 cm` Allegro fingers on the generator front wall (`36 s` drive timeout). *Fix*: fold into `Q_CARRY + Q_AL_FIST` during approach, settle mobile-base approach momentum (`dist < 0.012 m`, `speed < 0.04 m/s`), then open into a side-claw orientation (`yaw=0`, `q_lev_seed`, `0.65 s` swing to `q_safe`) parallel to the generator face.
4. **Heavy mobile base (`55.64 kg`) skidding past 90° turns into adjacent cans**: At full `1.42 m/s`, 90° A* corners around `can_4` on seed `100` skidded `~15 cm`, grazing the can before `grasp_can`. *Fix*: added tighter sharp-corner deceleration (`cos_turn < 0.50` within `0.75 m`) in `drive_to` plus post-arrival stand-pose re-check, base-momentum settle, and `base_pose=hold` IK in `grasp_can`.
