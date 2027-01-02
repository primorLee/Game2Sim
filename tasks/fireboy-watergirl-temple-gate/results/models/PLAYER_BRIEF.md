# Player Brief — Hydraulic Temple Cooperative Benchmark (Three Robot Models)

You are an independent AI player tasked with writing clean Python control policies from scratch for a two-robot cooperative 3D physics benchmark (Isaac Sim 5.1 / CPU PhysX 200 Hz).

**STRICT FAIR-PLAY RULES:**
- Read ONLY files inside your own workspace directory (`PLAYER_BRIEF.md`, `seed0_survey.json`, and `cam_*.png`).
- Do NOT inspect or import any other files outside this folder.
- Your policy function `def play(env):` may ONLY use `from env.controls import Controller`, `env.survey` (initial static map of the room), and observations returned by `ctrl.observe()` / `ctrl.call(...)` (`obs["hud"]`, `obs["robots"]`).
- Strictly forbidden: writing poses, clock, or score; touching internal simulator/skill/scene attributes (`env._sim`, `env.pandas`, `env.arms`, `env.run`, etc.); or calling anything outside `Controller(env, render=False)`.

---

## 1. Objective & Rules of the Level

Two wheeled mobile manipulators (**Fire** in copper-orange, **Water** in slate-blue) start in Chamber 1 of a 24.8 m × 11.6 m × 3.8 m subterranean temple (walkable floor `x in [0, 24.8]`, `y in [-4.79, +4.79]`; decorative shelves outside `|y| > 4.79`).

- **Elemental roles:**
  - **Fire** (`*_fire`) may drive across `lava_pool` and `lava_wing` grates and lift **red** crystals (`red_gem_1`, `red_gem_2`, `red_gem_3`). Touching `water_pool` / `water_wing` kills Fire (`short_circuit`).
  - **Water** (`*_water`) may drive across `water_pool` and `water_wing` grates and lift **blue** crystals (`blue_gem_1`, `blue_gem_2`, `blue_gem_3`). Touching `lava_pool` / `lava_wing` kills Water (`overheat`).
  - **Toxic sump (`goo_pool`):** Lethal to **either** robot (`goo_contact`).
  - **Prohibited events (immediate disqualification):** `through_a_wall`, `gate_wedged` (stalling a closing gate > 0.85 s), `wrong_element_gem` (lifting the partner's crystal color).
- **Six connected chambers & gates (dividing walls along `x` at each door's `x`, thickness `0.29 m`, doorways at `[door_x, door_y, door_width]`):**
  1. **Entry Sluiceway** (`x < doors["entry"][0]`): Both robots start west of their elemental grates (`lava_pool`, `water_pool`). `red_gem_1` and `blue_gem_1` sit on plinths east of those grates. Pass through `doors["entry"]` into Chamber 2.
  2. **Gate A Handover Vestibule** (`doors["entry"][0] .. doors["gate_a"][0]`): Two parallel openings cross the `gate_a` divider wall:
     - `doors["gate_a"]` is closed by sliding **Gate A**. Two floor spring plates (`hold_button_a` on the west side, `hold_button_b` on the east side; each `0.93 × 0.93 m`, triggers at `>= 35 N` wheel load) control Gate A: **Gate A rises while either spring plate is held down, and closes ~0.70 s after both plates unload.**
     - `doors["bypass"]` is an open doorway, completely blocked wall-to-wall by the lethal `goo_pool`.
  3. **Lever Gallery & Elemental Wings** (`doors["gate_a"][0] .. doors["vault"][0]`):
     - West of `doors["gate_b"]` lie `red_basin_1`, `blue_basin_1`, `hold_button_b`, and the hinged wall lever `temple_lever` (mounted on the west face of the `gate_b` divider wall).
     - **Gate B** closes `doors["gate_b"]`. Sweeping the `temple_lever` roller from `-45°` past `+45°` latches **Gate B** permanently open.
     - East of `doors["gate_b"]`, two walled elemental wings have openings `wings[0]` (Fire/lava, guarded by `lava_wing`) and `wings[1]` (Water/water, guarded by `water_wing`). `wings[i]` is `[throat_x, lip_y, opening_width]`. Inside each wing sit crystals 2 and 3 (`red_gem_2/3` for Fire, `blue_gem_2/3` for Water); `red_basin_2` and `blue_basin_2` lie in the central gallery between the wings.
  4. **Counterweight Ramp & Ballast Vault** (`doors["vault"][0] .. doors["gate_c"][0]`):
     - Pass through open doorway `doors["vault"]`.
     - A `7.0 kg` wooden crate (`stone_crate`, `0.43 × 0.43 × 0.43 m`, half-width `0.215 m`) sits west of `plate_c` (`0.93 × 0.93 m` scale, same `y`). Pushing the crate with the robot chassis bumper along `+x` so its center stays within `0.145 m` of `plate_c` at speed `< 0.04 m/s` (`>= 65 N` for `0.25 s`) opens **Gate C** and keeps it open as long as the crate stays on `plate_c`.
  5. **Twin Airlock Sanctuary** (`x > doors["gate_c"][0]`):
     - Pass through open `doors["gate_c"]`, deposit `red_gem_3` into `red_basin_3` and `blue_gem_3` into `blue_basin_3`, then park **both** robots completely inside their matching exits (`fire_exit`, `water_exit`, half-extents `0.49 × 0.59 m`) simultaneously for `0.50 s` while all 6 crystals remain settled and the crate holds Gate C open!
- **Scored sub-goals (13 equal milestones, `benchmark_score = 100 * milestones / 13`; `source_score` 0–8 = 1 per settled crystal + 2 for joint exit):**
  - Milestones 1–2: First press of `hold_button_a` and `hold_button_b`.
  - Milestones 3–4: One forward crossing of `gate_a` per robot while Gate A is raised.
  - Milestones 5–10: Settled deposit of each crystal `1..3` into its exact matching color & number basin (`red_gem_k -> red_basin_k`, `blue_gem_k -> blue_basin_k`).
    - Lift: raise crystal foot `>= 0.08 m` above its plinth (`0.805 m`) with continuous fingertip contact (`> 0.10 N` on all fingers) for `0.30 s`.
    - Release & settle: carry without breaking contact, lower inside the matching tray rim (`bed z = 0.725 m`, `rim top = 0.777 m`, `0.368 m` inner opening, crystal foot within `0.040 m` of bed), release completely (`all finger contacts < 0.10 N`), and let the crystal rest upright on the bed (`>= 2.80 N` for `0.25 s`, speed `< 0.025 m/s`). Disturbing a scored crystal revokes its milestone.
  - Milestone 11: Latch `temple_lever` past `+45°` (opens Gate B).
  - Milestone 12: Settle `stone_crate` on `plate_c` (holds Gate C open).
  - Milestone 13: Both bases (`radius 0.25 m`) inside matching exits simultaneously for `0.50 s` with all 6 crystals settled.
- **Time limits:** `300 s` (Franka Panda & KUKA+Allegro), `329.22 s` (Kinova Jaco2).

---

## 2. Exact Physical Dimensions & Survey Format (`env.survey`)

See `seed0_survey.json` for a full example of `env.survey` (every seed randomizes `side` ±1, `holder` 0/1, room spans, door positions, wing openings, stations, lever `y`, crate travel, and exits — write a general policy using `env.survey` rather than hardcoding seed 0 coordinates!).

- **Robot chassis:** circular omnidirectional base of radius **`0.25 m`**, max drive speed `0.67 m/s` under `drive`.
- **Arm downward tool kinematics:**
  - `tool(z, reach)` positions the hand's grasp center downward at world coordinates:
    `(base_x + reach * cos(base_yaw), base_y + reach * sin(base_yaw), z)`
  - Valid ranges: `z in [0.05, 1.20]` m, `reach in [0.28, 0.76]` m. Nominal comfortable reach is **`0.552 m`**, safe carrying height is **`z = 1.04–1.095 m`** (clears all plinths, basins, and crate!).
  - To dock in front of a station at `(sx, sy)` from approach angle `yaw`, drive to `(sx - reach * cos(yaw), sy - reach * sin(yaw), yaw)` — ensuring the base stays clear of the plinth (`half = 0.205 m`), basin (`half = 0.210 m`), walls (`half = 0.145 m`), and partner base (`2 * 0.25 = 0.50 m` minimum center-to-center distance!).
- **Crystal & station heights:**
  - Plinth top: `PLINTH_Z = 0.805 m` (`half = 0.205 m`).
  - Crystal: height `0.097 m`, `0.35 kg`, parallel octagonal waist `0.050 m` wide; optimal grasp center height above crystal foot is **`0.058 m`**, so on a plinth the grasp height is **`z ≈ 0.863 m`** (`0.805 + 0.058`).
  - Basin bed: `BASIN_Z = 0.725 m` (`outer half = 0.210 m`, `rim height = 0.052 m`, rim top `0.777 m`). To place a crystal with foot within `0.040 m` of bed (`<= 0.765 m`), lower grasp center to **`z ≈ 0.785–0.805 m`** before opening fingers!
- **Wall lever (`temple_lever`):**
  - Pivot at `(lx, ly, 0.915 m)` where `(lx, ly) = env.survey["stations"]["temple_lever"]`.
  - Lever arm length `0.142 m`, roller radius `0.026 m`. Handle roller position at angle `a` (starts at `-pi/4` = `-45°`, must pass `+pi/4` = `+45°`):
    `hx = lx - 0.142 * cos(a)`, `hy = ly`, `hz = 0.915 - 0.142 * sin(a)`.
  - At `-45°`: `hx = lx - 0.100 m`, `hz = 1.015 m` (above pivot).
  - At `0°`: `hx = lx - 0.142 m`, `hz = 0.915 m`.
  - At `+45°`: `hx = lx - 0.100 m`, `hz = 0.815 m` (below pivot).
  - Note: Facing `+x` (`yaw = 0`) from west of the lever (`base_x = lx - 0.142 - 0.552` or similar with closed hand) and lowering `z` from `~1.08 m` down through `~0.76 m` while tracking `reach` sweeps the roller cleanly from `-45°` past `+45°`!
- **Ballast crate (`stone_crate` → `plate_c`):**
  - Crate is `0.43 × 0.43 × 0.43 m` (`half = 0.215 m`), starts at `env.survey["stations"]["stone_crate"]`, target scale at `env.survey["stations"]["plate_c"]` (always directly east along `+x`, same `y`).
  - Push with the robot's circular base bumper (`radius = 0.25 m`): align at `(crate_x - 0.60, crate_y, 0.0)` and drive steadily east to `(plate_c_x - 0.215 - 0.25, plate_c_y, 0.0)` (adjusting slightly for clearance/stopping so the crate centers within `0.145 m` of `plate_c`), then back away west!

---

## 3. Exact `Controller` Tool API (All Three Robot Models)

Your policy file defines `def play(env):` and interacts ONLY via `ctrl = Controller(env, render=False)`:

```python
from env.controls import Controller

def play(env):
    ctrl = Controller(env, render=False)
    obs = ctrl.observe()
    # obs["hud"]: {"clock", "deadline", "gems", "score", "milestones", "ended", "result"}
    # obs["robots"][robot_name]: {"q": [...], "dq": [...]}  (q[0], q[1], q[2] are world base x, y, yaw)
    # env.survey: dict matching seed0_survey.json for the current seed
    obs = ctrl.call({
        fire_name: {"action": "drive", "x": 1.0, "y": -2.2, "yaw": 0.0},
        water_name: {"action": "hold", "seconds": 0.5},
    }, budget_s=15.0)
```

- `ctrl.call(actions, budget_s=10.0)` executes both robots' actions **concurrently** until **BOTH** finish OR `budget_s` (max `30.0 s`) elapses OR `obs["hud"]["ended"]` becomes `True`. Any omitted robot holds still.
- **Exact robot names & `grip` arguments across the three models:**
  1. **Robot 1 — Franka Emika Panda** (`play_franka.py`):
     - Robot names: `"panda_fire"`, `"panda_water"`
     - Grip tool: `{"action": "grip", "gap": float}` — valid `gap in [0.0, 0.08]`. Open: `0.08`, closed on 50 mm crystal: `0.02` (or `0.020`, `0.010` when empty for lever push).
     - Carry `z`: `1.095 m`.
  2. **Robot 2 — Kinova Jaco2 J2N7S300** (`play_kinova.py`):
     - Robot names: `"jaco_fire"`, `"jaco_water"`
     - Grip tool: `{"action": "grip", "gap": float}` — valid `gap in [0.0, 0.08]`. Open: `0.08`, closed on 50 mm crystal: `0.0484` (three curved fingers preload around the 50 mm waist; `0.040` for closed lever sweep).
     - Carry `z`: `1.040 m`.
  3. **Robot 3 — KUKA LBR iiwa + 16-DoF Allegro Hand** (`play_kuka.py`):
     - Robot names: `"kuka_fire"`, `"kuka_water"`
     - Grip tool: `{"action": "grip", "index": f, "middle": f, "ring": f, "thumb": f}` — each digit in `[0.0, 1.0]` (`0.0` = open, `1.0` = closed/loaded onto 50 mm crystal!).
     - Carry `z`: `1.095 m`.

- **Important practical tips:**
  - Always check `if obs["hud"]["ended"]: return` between calls.
  - Because `drive` takes a straight-line path from current `(x, y)` to target `(x, y)`, route cleanly through doorways (`doors["entry"]`, `doors["gate_a"]`, `doors["gate_b"]`, `wings[0/1]`, `doors["vault"]`, `doors["gate_c"]`) and avoid cutting across divider walls, plinths, basins, forbidden hazards, or your partner's chassis (`>= 0.65 m` clearance).
  - You may write one clean shared planner parameterized by robot name & grip helper, or three tailored files: `play_franka.py`, `play_kinova.py`, `play_kuka.py` — each exporting `def play(env):`.
