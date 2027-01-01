# Notes

For the next person or assistant who works on this folder.

## The brief

- **Game & part**: *Left 4 Dead 2* (`left-4-dead-2`), Scavenge Mode (Dead Center Atrium) — collect 5 bright-yellow fuel jerrycans, carry each to the red industrial diesel generator, pour fuel continuously into the intake funnel (`>= 55°` tilt for `3.5 s`, uniformly scaled `1.75×` from the game's `2.0 s`), and pull the hinged yellow starter lever once all 5 cans are poured.
- **Ability**: `Awareness of others` — navigating concrete structural piers and timing generator-apron runs against a patrolling Infected with a 3D ray-cast line-of-sight cone (`3.6 m`, `±55°`) and movement-noise hearing radius (`2.2 m` above `0.35 m/s`).
- **Robot**: One wheeled mobile base (`0.50 m × 0.50 m`, planar `base_x`, `base_y`, `base_yaw` velocity/force-limited actuators) carrying a 7-DOF Franka Emika Panda arm and parallel two-finger gripper (`env/panda/panda.xml` + `panda_assets.zip`, Apache-2.0 from `google-deepmind/mujoco_menagerie@75baad42`).
- **Plans**:
  - `flank_and_pour` (win): flanks behind the four concrete piers and outer walls, waits behind cover until a time-staged opening clears the Infected's sight cone and hearing radius, pours all 5 cans, and pulls the starter lever.
  - `direct_run` (lose): calls the exact same `_run_scavenge` controller and low-level `drive_to` / `grasp_can` / `pour_at_generator` / `pull_lever` skills with `aware=False`, cutting straight across the central patrol corridor.
  - `toss_and_skip` (shortcut): flanks to a throw line near the generator, flings a jerrycan onto the apron (`can_thrown`), and pulls the starter lever before meeting the 5-can quota (`premature_ignition`). Blocked by `pour_and_lock_enforcement`; succeeds cleanly when `pour_and_lock_enforcement` is switched off.
- **Left out**: Co-op teammates (scaled from 4 survivors / 16 cans to 1 robot / 5 cans), firearms, Special Infected, fire/explosion damage to cans, and multi-story balconies.

## Measurements of the robot

All measurements were taken directly in MuJoCo `4.2.0` (`env/scene.py`, `dt = 0.002 s`, `impratio = 10`, elliptic friction cone) on dev seed `0`.

| Measure | Value | Compared with |
|---|---|---|
| Horizontal arm reach (`link0` to `grip_site`) | `0.784 m` (`0.855 m` datasheet max) | Exceeds the `0.54 m` can stand offset, `0.59 m` funnel pour offset, and `0.60 m` lever stand offset |
| Gripper jaw opening range | `0.000–0.080 m` (`60 N/finger` grasp limit) | Comfortably spans the `0.038 m` wide jerrycan top handle and `0.032 m` wide starter lever T-handle |
| Payload & friction hold | Holds & pours `0.85 kg` jerrycan purely by pad contact friction (`friction = 2.0 0.01 0.001`, zero welds/gluing) | `80/80` cans lifted, carried, and poured without slip across `16` dev seeds (`0–15`) |
| Mobile base mass & footprint | `51.5 kg` total (`34.0 kg` base + `17.5 kg` Panda arm/hand); `0.50 m × 0.50 m` (`0.707 m` corner diagonal) | Fits through all `>= 1.35 m` atrium passages (`>= 0.50 m` A* obstacle clearance) |
| Base cruise speed | `1.42 m/s` unloaded cap (`1.29 m/s` steady state), `1.15 m/s` loaded cap | Roughly `1.75×` slower than a human L4D2 survivor carrying gas cans; sets uniform time scale $\lambda = 1.75\times$ |
| Turning clearance | In-place omnidirectional yaw (`1.15 rad/s` loaded cap); `0.354 m` base half-diagonal + `0.46 m` tucked arm radius | Clears every pillar corner and generator housing (`lever_stand` `0.60 m` south of lever pivot) |
| Timestep halving check (`dt = 0.002 s` vs `0.001 s`, dev seed `0`) | `flank_and_pour`: `6.0 / 100.0` at `262.54 s` (`dt=0.002`) vs `262.49 s` (`dt=0.001`); `direct_run`: `incapacitated` at `30.27 s` (`dt=0.002`) vs `30.27 s` (`dt=0.001`) | `< 0.02%` time drift and identical event outcomes on timestep halving |

## Done

- Implemented pure-stdlib rule engine (`env/rules.py`), event detectors (`env/detect.py`), seed-driven layout generator + validator (`env/layout.py`), and `describe`/`run` entry point (`env/trial.py`).
- Bundled Apache-2.0 Franka Emika Panda (`env/panda/`) and 6 CC0 Poly Haven 1K textures (`env/surfaces/`), and built the textured concrete garage atrium, diesel generator with intake funnel and hinged starter lever, 5 yellow fuel jerrycans, 4 concrete piers, movable crates, articulated patrolling Infected, `main_cam`, and `wrist_cam` in `env/scene.py`.
- Implemented real-physics manipulation skills (`drive_to`, `grasp_can`, `pour_at_generator`, `pull_lever`, `wait_seconds`) in `env/sim.py`, shared across `flank_and_pour`, `direct_run`, `toss_and_skip`, and `nothing` in `policies/plans.py`.
- Implemented player-visible VLM / robot-use agent interface (`env/agent.py`: `ScavengeAgentInterface` + JSON HTTP server) exposing only `main_cam`/`wrist_cam` PNGs, robot proprioception, and public HUD numbers.
- Verified `0` layout faults across `500` seeds (`0–499`) and wrote `results/layouts.csv` for seeds `0–159`.
- Verified `45` unit tests (`tests/test_{rules,detect,layout,agent,reset}.py`) under both `python3 -S` (no simulator) and MuJoCo `4.2.0`.
- Verified all `72` dev-seed trials (`0–15`: `16/16` win, `0/16` lose by `incapacitated`, `16/16` lose rule-off, `0/16` shortcut, `4/4` shortcut rule-off, `4/4` nothing) before running official evaluation (`100–115`) and held-out (`200–215`) seeds.
- Rendered and visually inspected `results/preview.png` (`1280×720`) and `results/wrist.png` (`640×480`), plus evaluation videos (`win.mp4`, `lose.mp4`) and 20 Hz full-state recordings (`recordings.zip`) archived in GitHub Release `left-4-dead-2-scavenge-generator-v1`.

## Open

- Ready for reviewer verification; no unresolved bugs or open checks. Future extensions could add multiple difficulty tiers (e.g., faster patrol speeds or two patrolling Infected) as additional levels.

## Failed, and why

1. **Gripper finger-pad vertical offset (22 mm lag)**: Panda `actuator2` gravity/damping lag left `grip_site.z` ~`22 mm` higher than the IK target during a fast `0.35 s` descent, causing intermittent slip on 3/16 seeds. *Fix*: target `handle_p.z - 0.022 m` over `0.44 s` with a `0.10 s` pre-close settle -> `80/80` clean friction grasps across all 16 dev seeds.
2. **A* diagonal corner cutting & 90° corner momentum overshoot**: 8-connected grid A* without orthogonal neighbor checks cut across concrete pier corners, and full-speed (`1.42 m/s`) 90° turns overshot by `~16 cm`, wedging `base_chassis_c` against piers or grazing unpoured jerrycans. *Fix*: forbid diagonal corner cutting in `shortest_path_2d`, use `0.50 m` static clearance with `0.10 m` intermediate tolerance, and add smooth deceleration into turns sharper than `32°`.
3. **Generator lever forearm clearance**: Standing at `gy + LEVER_LOCAL[1] - 0.52` wedged the Panda forearm against the generator chassis while rotating to face `+Y`. *Fix*: shift `lever_stand` `8 cm` south (`-0.60`), cutting `pull_lever` from `36 s` (timeout) to `3.5 s`.
4. **Spent-can clutter in north pier cover**: Dropping emptied cans right behind the north pier blocked subsequent approach paths and caused unpoured cans to be bumped on retreat. *Fix*: drop emptied cans into the dedicated sheltered outer-wall bay (`x ≈ ±5.05`, `y ∈ [1.15, 1.92]`, `> 3.7 m` from patrol) while keeping unpoured floor cans in A* obstacles.
5. **Head-on patrol deadlock with `infected_awareness` off**: Purely radial repulsion between the mobile base and the `65 kg` walking Infected caused head-on deadlocks when `direct_run` crossed the central corridor with detection disabled. *Fix*: project out closing radial velocity and apply a cruise-clamped tangential sidestep during `patrol`.
6. **Uniform Scavenge time scale calibration (`1.5×` -> `1.75×`)**: At `1.5×` (`135 s` initial, `+30 s` bonus), cautious flanking runs on adverse patrol phases ran out of time mid-pour of can 5 with zero alerts. *Fix*: set uniform scale $\lambda = 1.75\times$ (`157.5 s` initial, `+35.0 s` bonus, `3.5 s` pour) matching measured mobile Panda speed.
7. **`wrist_cam` orientation & `znear` near-clip**: Initial `wrist_cam` sat on the finger side (`+Y`) with `znear = 0.04` (`~0.72 m` world clip plane), slicing away the jerrycan at `21 cm`. *Fix*: mount `wrist_cam` on the front `+X` face of `hand` aimed along `+Z` between both jaws and set `znear = 0.002` (`~3.6 cm`), verified visually in `results/wrist.png`.
