# Notes — sons-of-the-forest-log-shelter

Engineering log of design choices, layout invariants, pure-physics calibration, and issues encountered and fixed while building `sons-of-the-forest-log-shelter`.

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
   - *Fix*: Rebuilt perimeter trees and saplings as dense double-ring Pacific-Northwest layered `ellipsoid` conifer canopies over an expanded dark forest floor, restyled the Forest Raider in dark weathered pelts, crimson war-paint mask, bone straps, antler hood, and iron-studded wooden club, added warm cedar `bark_brown` tinting on timber logs, and lowered specular on the forestry carry bails. Visual inspection of `results/preview.png` and `results/wrist.png` confirmed crisp readability and zero clipping.
