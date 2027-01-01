# Notes — ark-survival-ascended-beach-shelter

Engineering log of design choices, layout invariants, pure-physics calibration, and issues encountered and fixed while building `ark-survival-ascended-beach-shelter`.

## Design & Physics Architecture

- **Pure MuJoCo 4.2.0 contact physics**: Zero weld constraints, zero gluing, zero teleportation. All four driftwood timber/thatch wall beams (`beam_0..3`, `0.58 kg` each) and the woven thatch door panel (`door_panel_0`, `0.68 kg`) are independent rigid `freejoint` bodies grasped strictly by Panda parallel-jaw finger-pad friction (`friction="2.0 0.01 0.001"`, `±100 N` split-tendon actuator), lifted along smooth IK splines, carried upright, and lowered cleanly into matching recessed South foundation slots (`wall_slot_0..3`, `door_slot`). The physical hinged wooden doorway security bar (`shelter_latch_hinge`, `axis="0 -1 0"`, damping `0.35`, frictionloss `0.45`) is grasped by its amber lug and swung past `45 deg` (`0.7854 rad`) across the doorway.
- **Flush tropical beach terrain without Z-fighting**: `env/scene.py` draws one master `2048×1664` sunlit sand-clearing texture in memory (including the red-striped Raptor patrol lane with footprint tracks, green-arrowed Coastal Boulder Ridge Bypass Trail, North driftwood rack apron, and South shelter timber deck pads) mapped onto a single flush ground slab, surrounded by non-colliding coastal dunes, turquoise surf, sea stacks, and arched coconut palms.
- **Single Awareness-of-Others decision**: `win` and `lose` execute the exact same `_build_beach_shelter` loop and identical shared manipulation skills (`grasp_material`, `seat_panel`, `throw_shelter_latch`, `drive_to`). The sole difference is `avoid_dinosaur_corridor=True` (routes behind the Volcanic Basalt Rock Ridge along the Coastal Boulder Ridge Bypass Trail and respects patrol clearance windows) vs. `avoid_dinosaur_corridor=False` (cuts straight across the shorter direct central sandy beach corridor right through the roaming Territorial Raptor's hunting lane).

## Calibration (Dev Seeds `0..7`, Excluded from `task.json`)

- Measured dev-seed performance under identical rover speed limits (`1.98 m/s` unloaded, `1.64 m/s` carrying) and `dusk_time_limit_s = 180.0 s` (authentic 3-hour ARK 1× dusk window `18:00` to `21:00`, $\lambda = 1.00$):
  - `win`: `8/8` completed (`162.91–165.84 s`, `800 XP`, `shelter_secured`, `~14–17 s` headroom).
  - `lose`: `0/8` completed (`3.78–18.43 s`, `0 XP`, `dinosaur_attack`).
  - `lose` (`dinosaur_aggro_enforcement` OFF): `8/8` completed (`131.95–135.65 s`, `800 XP`, `~30 s` faster than `win`).
  - `shortcut`: `0/4` completed (`180.00 s`, `550 XP`, fires `shelter_left_unlatched` on `4/4` seeds).
  - `shortcut` (`shelter_latch_enforcement` OFF): `4/4` completed (`155.90–158.51 s`, `800 XP`, `~7 s` faster than `win`).

## Failed and why

1. **Initial 160-seed layout scan flagged `wall_slot_* / door_slot stand pose blocked` on every seed**
   - *Cause*: The `shelter` static obstacle AABB extended to `SHELTER_Y + 0.16`, leaving `0.42 m` to `SHELTER_STAND_Y = SHELTER_Y + 0.58`, while the invariant check tested the final straight-in stand pose against `ROBOT_CLEARANCE_LOADED - 0.05 = 0.43 m`.
   - *Fix*: Matched the `shelter` AABB north edge to the actual timber post collision faces (`SHELTER_Y + 0.10`, leaving `0.48 m` to `SHELTER_STAND_Y`, `0.17 m` bumper margin) and checked final straight-in stand poses against `ROBOT_CLEARANCE_FREE = 0.42 m` while keeping `pre_stand` at `SHELTER_Y + 1.02` checked at full `ROBOT_CLEARANCE_LOADED`. Re-scan passed `0/160` problems (`0..159`) and `0/16` unseen seeds (`200..215`).
2. **Initial dev-seed `win` margin was tight (`172.74–175.06 s` vs. `180.0 s` dusk limit, `< 5 s` headroom)**
   - *Cause*: Initial unloaded/loaded mobile base speeds (`1.68 / 1.38 m/s`) across 5 round trips along the `~84 m` coastal bypass trail left only `4.9 s` under the `180.0 s` ARK 3-hour dusk clock.
   - *Fix*: Tuned the shared wheeled expedition rover cruise/acceleration limits identically for all plans (`1.98 m/s` free, `1.64 m/s` loaded, `4.2 m/s^2` accel). Grasp/carry stability remained `100%` (`0` drops across all 8 dev seeds), reducing dev `win` time to `162.91–165.84 s` (`~14–17 s` headroom, nearly 5× the `2.93 s` inter-seed spread) while keeping `lose_rule_off` `~30 s` faster and `shortcut` (latch OFF) `~7 s` faster.
3. **Public-agent leakage test flagged `"ridge"` inside the plain-English task instruction**
   - *Cause*: `tests/test_agent.py` checked `"ridge"` as a forbidden substring across `str(obs)`, matching the trail name `"Coastal Boulder Ridge Bypass Trail"` in the player-visible task instruction rather than hidden ground-truth geometry.
   - *Fix*: Updated the leakage assertion to check hidden ground-truth keys/fields (`"dino_patrol"`, `"patrol_x"`, `"phase"`, `"layout"`, `"seed"`, `"ridge_pos"`, `"amp_x"`, `"dino_xy"`); all `39/39` unit tests pass.
4. **First visual still (`preview.png`) showed exposed pale-blue sky flanks, flat palm blades, and low doorway eaves partially obscuring the security bar latch**
   - *Cause*: `beach_floor_v` ended at `±4.4 m × ±3.6 m`, palm fronds used single flat boxes, and the decorative thatch doorway gable sat at `z = 1.36 m` directly along `main_cam`'s sightline to the latch.
   - *Fix*: Added a non-colliding coastal sandy beach surround outside the basalt border berms, replaced flat palm blades with 7 arched two-segment coconut fronds per palm, raised/trimmed the decorative doorway thatch pergola (`z = 1.44 m`), and highlighted the hinged security bar in bright amber/brass so the latch swing is unmistakable from `main_cam` without altering any collision geometry.
