# Notes — sons-of-the-forest-log-shelter

Engineering log of design choices, measured robot specs, layout invariants, pure-physics calibration, issues encountered and fixed, and 10-question self-audit for `sons-of-the-forest-log-shelter` (Robot 1: Wheeled Franka Emika Panda).

## Measured Robot & Scene Specs

- **Robot model**: Franka Emika Panda 7-DOF arm + parallel-jaw hand (`google-deepmind/mujoco_menagerie` commit `75baad4273c9baa79bbafd158a96098831a96b3a`, Apache-2.0) mounted on a `0.50 m × 0.50 m` planar wheeled forestry rover base.
- **Model dimensions** (full clearing scene, seed 100): `nq = 53`, `nv = 48`, `nu = 14` (3 mobile base velocity actuators + 7 arm position actuators + 1 split-tendon gripper actuator + 3 Forest Raider patrol actuators).
- **Measured kinematics & limits**: `r_max = 0.792 m`, gripper clear jaw aperture `80.0 mm` open / `0.0 mm` closed (`±100 N` split-tendon limit, fingertip friction `2.0`), arm joint torque limits `±87 Nm` (J1–4) / `±12 Nm` (J5–7).
- **Companion robots on the exact same scene, rules, and seeds**:
  - Robot 2: [`sons-of-the-forest-log-shelter-ur5e-allegro`](../sons-of-the-forest-log-shelter-ur5e-allegro/README.md) (Wheeled UR5e 6-DOF + Wonik Allegro 16-DOF 4-finger dexterous hand).
  - Robot 3: [`sons-of-the-forest-log-shelter-tidybot`](../sons-of-the-forest-log-shelter-tidybot/README.md) (Stanford TidyBot: holonomic base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 gripper).

## Design & Physics Architecture

- **Pure MuJoCo 4.2.0 contact physics**: Zero weld constraints, zero gluing, zero teleportation. Both notched pine saplings (`sapling_0`, `sapling_1`) rotate on real damped friction hinges (`range="0.0 1.44"`), all 5 timber logs (`log_0..4`, `0.58–0.62 kg`) are independent rigid `freejoint` bodies lifted strictly by Franka Panda finger-pad friction (`friction="2.0 0.01 0.001"`, `±100 N` split-tendon actuator), carried upright, and released by gravity into the 5-bay cabin wall frame, and the defensive shelter gate crossbar rotates on its own physical hinge (`range="0.0 1.40"`).
- **Five shared physical manipulation actions**: `drive_to`, `fell_sapling`, `grasp_log`, `seat_log`, and `throw_gate_latch` are called identically by every plan (`win`, `lose`, `shortcut`).
- **Single Awareness-of-Others decision**: `win` sets `avoid_raider_trail=True` (routing through the Boulder-Screened Treeline Stealth Corridor occluded behind the Mossy Boulder Outcrop & Fallen Deadfall Ridge) whereas `lose` sets `avoid_raider_trail=False` (marching straight across the shortest Open Central Dirt Clearing Trail guarded by the patrolling Forest Raider).
- **Rich original forest clearing visuals**: Combines 5 CC0 Poly Haven 1K diffuse textures (`rough_wood`, `brown_planks_03`, `lichen_rock`, `rock_surface`, `rusty_metal_02`) with deterministic Pillow procedural mossy clearing ground, sawn log end-grain growth rings, notched sapling bark, and layered conifer needles. Zero coplanar decals -> zero Z-fighting.

## Failed and why

1. **Initial 160-seed layout scan flagged defensive gate overlap & stand clearance (`all 160 seeds`)**
   - *Cause*: Initial `GATE_OFFSET_X = 1.66 m` placed the gate pedestal within `0.22 m` of the `shelter` AABB (`±1.44 m`), and `GATE_STAND_DIST = 0.54 m` placed the stand `0.40 m` from the gate box (`< ROBOT_CLEARANCE_FREE = 0.42 m`).
   - *Fix*: Increased `GATE_OFFSET_X` to `1.92 m` (giving a clean `0.34 m` shelter entryway gap) and `GATE_STAND_DIST` to `0.58 m`. Re-running `scan_layouts.py --seeds 0-159` and `200-215` yielded `0` problems across all 176 seeds.
2. **Franka hand collided with the defensive gate crossbar lug during final yaw alignment (`40 s drive_to timeout`)**
   - *Cause*: Setting `GATE_BASE_Z = 0.44 m` + `GATE_LEN = 0.28 m` positioned `gate_lug_c` at `z = 0.74 m`, directly at the forward-extended height of the Franka Panda `hand` in `Q_HOME` (`z = 0.72 m`). While aligning yaw at `gt["stand"]`, the hand bumped `gate_lug_c`, blocking the last `0.06 rad` of yaw rotation and stalling `drive_to` until its `40 s` timeout expired (which also caused `win` to time out at `175 s` and added `+40 s` to `lose_rule_off`).
   - *Fix*: Lowered `GATE_BASE_Z` to `0.34 m` and `GATE_LEN` to `0.26 m` so the crossbar lug sits at `z = 0.62 m` — matching the proven `sapling_grip` height (`0.62 m`), cleanly below the `Q_HOME` hand envelope. Gate arrival immediately dropped from `42 s` to `< 2.5 s`, and `lose_rule_off` dropped to `107.5 s` (`~38.4 s` faster than `win` at `145.9 s`).
3. **`GateUnlatchedMonitor` false-triggered during stationary arm motion**
   - *Cause*: Checking only mobile base speed (`<= 0.05 m/s`) could falsely count active arm manipulation at the gate post as idle if a drive leg took extra settling time.
   - *Fix*: Updated `GateUnlatchedMonitor` to check BOTH mobile base speed (`<= 0.05 m/s`) AND Panda arm joint speed (`||qvel_arm|| <= 0.08 rad/s`) continuously for `4.0 s` (with a `25.0 s` unlatched backstop), eliminating any false triggers while still flagging `shortcut` reliably on 100% of seeds.
4. **Early preview renders had cylinder-disc pine trees, overly bright red/white Raider colors, and specular bail glare**
   - *Cause*: Initial perimeter trees used stacked flat cylinders with open sky corners, the Forest Raider's red tunic + white belt/pauldrons read ambiguously from behind, and `forest_emerald` had high specular reflection under the overhead fill light.
   - *Fix*: Rebuilt perimeter trees and saplings as dense double-ring Pacific-Northwest layered `ellipsoid` conifer canopies over an expanded dark forest floor, restyled the Forest Raider in dark weathered pelts, crimson war-paint mask, bone straps, antler hood, and iron-studded wooden club, added warm cedar `bark_brown` tinting on timber logs, and lowered specular on the forestry carry bails. Visual inspection of `results/preview.png`, `results/wrist.png`, and `robot1_work.png` confirmed crisp readability and zero clipping.

## Ten-Question Self-Audit

Evaluated against `skills/game2sim/references/review.md#the-ten-questions`:

- **Score**: Level **5 of 5**, Pictures **4 of 5** (stylized geometric conifer ellipsoids & primitive Raider silhouette are the main visual limitation).
- **Robots**: (1) Wheeled Franka Emika Panda + parallel-jaw gripper (`80/80` trials, `check_task.py --strict` 3/3 PASS), (2) Wheeled Universal Robots UR5e + Wonik Allegro 16-DOF 4-finger dexterous hand (`80/80` trials, 3/3 PASS), (3) Stanford TidyBot with Kinova Gen3 7-DOF arm + Robotiq 2F-85 gripper (`80/80` trials, 3/3 PASS).

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Would a player recognize it? | Yes | `results/preview.png`, `scene.png`, `robot1_work.png` show the pine-forest clearing, notched saplings felled at stumps, sawn timber logs hauled into a 5-bay log-cabin wall frame beside a stone campfire, defensive gate post, and a patrolling antler-hooded woodland cannibal scout — without any text sign naming the game. |
| 2 | Is it complete? | Yes | `win.mp4` (`0:00` to victory at `8/8 pts`) plays one complete daytime shelter-building round from start (`2:55` clock) through felling 2 saplings, hauling/seating all 5 logs, and latching the defensive gate crossbar, while `lose.mp4` shows the patrolling Forest Raider ambush termination. |
| 3 | Is everything there that matters? | Yes | `RULES.md` retains the core *Sons of the Forest* daytime shelter-building loop (`4` kept mechanics vs. `1` grouped left-out row of combat/survival UI) with both win (`shelter_completed`) and loss (`raider_ambush`, `dusk_time_expired`) endings preserved. |
| 4 | Does the robot do the real work? | Yes | `robot1_work.png`, `closeup.png`, and `win.mp4` show the robot physically driving through the boulder-screened treeline corridor, pulling hinged saplings past `65 deg`, pinching & lifting rigid timber logs by pure finger-pad friction (zero welds in `env/sim.py`), seating them into the 5 wall bays, and throwing the physical hinged gate crossbar past `45 deg`. |
| 5 | Does it count like the game? | Yes | Both `win.mp4` (top HUD score stepping `0/8 -> 8/8` as each sapling, log bay, and gate lantern turns green) and `lose.mp4` (`0/8`, `raider_ambush`) show exact milestone scoring synchronized with visible in-scene bay/stump/gate indicators (`env/sim.py:_update_visual_indicators`). |
| 6 | Are the materials real? | Yes | `scene.png`, `closeup.png`, `robot1_work.png`: mossy clearing floor uses procedural organic dirt/moss blend; logs, cabin posts, boulders, deadfall ridge, and iron straps use 5 CC0 Poly Haven 1K diffuse textures (`env/textures/`) plus procedural concentric sawn end-grain rings; no large flat-color surface. |
| 7 | Is the light real? | Yes | `scene.png` and `robot1_work.png`: seeded late-afternoon directional sunlight casts coherent shadows across the clearing with warm campfire glow and soft ambient fill; every prop, sapling, log, and raider is clearly lit and readable. |
| 8 | Are the shapes real? | No (flaw noted) | Timber logs (beveled bark cylinders with growth-ring ends, iron bands, timber skids), cabin bays, stone campfire ring, and boulder deadfall ridge read cleanly (`closeup.png`, `robot1_work.png`), but the perimeter conifer canopies use stacked textured ellipsoids and the patrolling Forest Raider uses stylized capsule/sphere primitives (`env/scene.py`) rather than articulated organic meshes. |
| 9 | Is the place finished? | Yes | `scene.png`: dense double-ring pine treeline encloses the clearing over an expanded dark forest floor with mossy outcrop ridge, corner boulders, campfire ring, harvest crib, 5-bay cabin frame, and sky dome — nothing floats in an empty void. |
| 10 | Does the model see the same? | Yes | `model_view.png`, `results/wrist.png`, and `env/agent.py:155-175`: both `main_cam` and `wrist_cam` use the exact same live MuJoCo 4.2.0 `mujoco.Renderer` as the videos, and `wrist_cam` clearly frames the timber log and forestry carry bail right before contact. |
