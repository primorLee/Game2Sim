# Rules of Zelda: Tears of the Kingdom, zelda-totk-shrine-bridge-ur5e-allegro

Inside an ancient Zonai shrine chamber divided by a deep chasm (inspired by *Rotsumamu Shrine — A Balanced Plan*, [Zelda Wiki](https://zeldawiki.wiki/wiki/Rotsumamu_Shrine)), a cantilevered timber-and-bronze seesaw bridge pivots on a central stone fulcrum. This is the second robot variant of [`zelda-totk-shrine-bridge`](../zelda-totk-shrine-bridge/RULES.md) using a wheeled Universal Robots UR5e 6-DoF arm and 16-DoF Wonik Allegro four-finger dexterous hand (`55.64 kg` total mass). Every scene dimension, seeded layout, physical object mass, rule threshold, time limit (`270.0 s`, `1.0x`), scoring rule, and win/lose/shortcut decision is **100% identical** to Robot 1 (`zelda-totk-shrine-bridge`).

To carry three luminous shrine energy orbs safely across the chasm, seat them in the three recessed sockets on the far altar, and depress the spring-loaded pedestal switch that activates the shrine archway gate, the robot must first diagnose and stabilize the bridge mechanism: seat two heavy carved stone counterweights on the near anchor tray to level the deck, then physically push the sliding bronze fulcrum locking bolt over its catch flange. Driving directly onto the unanchored bridge with a payload pitches the span past its safe angle limit and tips the attempt into the chasm.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `counterweight_placed` / `counterweight_removed` | A carved stone counterweight (`2.0 kg`) comes to rest inside the near anchor tray (`speed < 0.08 m/s`, not touching hand, held `0.30 s`), or leaves it (`0.25 s`) | Adds/removes 1 source point (`+10` benchmark points); two counterweights apply `-30.6 N*m` restoring torque to level the bridge flush at `-0.23 deg` | 2 weighted blocks (seesaw counterbalance) | [Rotsumamu Shrine](https://zeldawiki.wiki/wiki/Rotsumamu_Shrine); own choice for exact count | 2 blocks | Same mechanical principle; fixed at 2 blocks (`2.0 kg` each) shared across all robots |
| `bridge_locked` / `bridge_unlocked` | The sliding bronze fulcrum bolt travels `>= 0.13 m` (of `0.18 m` stroke) over the bridge flange while `|bridge_angle| <= 3.5 deg` (held `0.22 s`) | Adds/removes 1 source point (`+15` benchmark points); physically prevents bridge pitch while the `55.64 kg` mobile robot crosses | Pin / wedge stabilization of seesaw | Measured from MuJoCo flange clearance (`0.008 m` vertical clearance only when leveled by both counterweights) | `0.13 m` travel, `2.5 deg` level tolerance (`+1.0 deg` margin) | Measured so 0 or 1 counterweight physically blocks the bolt at `0.020 m` while 2 counterweights clear the flange cleanly |
| `orb_socketed` / `orb_unsocketed` | A shrine energy orb (`0.75 kg`) settles inside a far-altar recessed socket (`r <= 0.115 m`, `z in [-0.02, 0.13] m`, `speed < 0.08 m/s`, not touching hand, held `0.28 s`) | Adds/removes 1 source point (`+15` benchmark points) and illuminates the socket rune emerald | 3 orb sockets (Shrine circuit puzzle) | [Shrine of Light](https://zeldawiki.wiki/wiki/Shrine_of_Light); own choice for count | 3 orbs / 3 sockets | Chosen to give 7 total scored sub-goals and repeated bridge crossings |
| `pedestal_switch_pressed` -> `shrine_gate_activated` | The spring-loaded far-altar pedestal switch is depressed `>= 0.038 m` (of `0.06 m` travel, held `0.20 s`) while all 3 orbs are socketed | Adds 1 source point (`+20` benchmark points), illuminates the shrine archway rune bars emerald, and ends the trial as **completed** | Floor pressure switch opening shrine gate | Measured (`63%` of `0.06 m` spring travel under `~14 N` downward press) | `0.038 m` travel | Scaled for a vertical fist press; pressing before all 3 orbs are seated is recorded without opening the gate |
| `bridge_tipping` (tested rule) | The unanchored seesaw bridge pitches `>= 18.0 deg` for `0.14 s` (when `bridge_tipping` is active) | Ends the trial as **lost** (`bridge_tipped`); when `bridge_tipping` is switched off, the fulcrum hinge starts clamped horizontal (`[-0.003, +0.003] rad`) | Seesaw tips player / cargo into chasm when unbalanced | [Rotsumamu Shrine](https://zeldawiki.wiki/wiki/Rotsumamu_Shrine); own choice for numeric threshold | `18.0 deg` | Chosen above equilibrium unweighted tilt (`+2.5 deg`) and below full chasm tumble (`30 deg`) |
| `chasm_orb_loss` | Any energy orb drops below `z = -0.35 m` into the chasm for `0.10 s` | Ends the trial as **lost** (`orb_fell_in_chasm`) | Orb lost in shrine abyss resets puzzle progress | Own choice | `-0.35 m` | Marks irreversible chasm drop below bridge deck (`z = 0.0 m`) |
| `throw_and_parapet_enforcement` | A robot-handled orb becomes airborne with horizontal speed `>= 1.25 m/s` for `0.04 s` (plus overhead chasm stone ward lintel at `z in [1.18, 1.70] m`) | Ends the trial as **lost** (`orb_thrown`, listed in `prohibited_events`) | Shrine orbs are carried or moved via mechanism, not flung from afar across the chasm | Own choice | `1.25 m/s` horizontal launch speed | Prevents catapulting orbs across the chasm without stabilizing or crossing the bridge |
| `deadline` | Simulation clock reaches `270.0 s` | Ends the trial with `timed_out = true` (`time_limit_expired`) | None (TotK shrines have no round timer) | Own choice, calibrated on dev seeds `0..15` (`1.0x` identical to Robot 1) | `270.0 s` | Added benchmark cap (~`1.67x` slowest Robot 2 eval win `161.3 s`) so stalled policies terminate cleanly |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Cantilevered pivoting seesaw bridge under gravity | Kept | Core physical mechanism being tested (`Understanding mechanisms`) |
| Heavy stone counterweights restoring bridge balance | Kept | Physical torque equilibrium (`-30.6 N*m` vs `+24.5 N*m` bridge bias) drives leveling |
| Mechanical fulcrum lock engagement after leveling | Changed (adapted to sliding bronze bolt) | Gives a physical `push` action (`slide` joint) gated by actual bridge geometry so robot weight cannot tip the locked span |
| Carrying luminous shrine orbs into recessed floor sockets | Kept | Requires three bilateral multi-finger friction-grasped bridge crossings and precise placement into physical bowls |
| Spring-loaded pedestal pressure switch opening shrine gate | Kept | Adds a vertical `press` interaction and final gate activation milestone |
| Ultrahand telekinetic snapping / gluing of blocks | Left out | Replaced by real Wonik Allegro 16-DoF four-finger bilateral friction grasps (`thumb_con >= 1` and `finger_con >= 1`, `mu = 1.8`, zero welds) |
| Link climbing, jumping, paragliding, and Recall time reversal | Left out | Unavailable to a wheeled mobile manipulator; keeps mechanism stabilization mandatory |
| Enemy constructs, combat, and bonus treasure chests | Left out | Orthogonal to mechanism understanding and keeps the task cleanly single-objective |
| Round time limit (`270.0 s`) | Added | TotK shrines are untimed; added so idle or looping policies end deterministically as `timed_out` |

## Scoring, start, and end

- **Score of the game (`source_score`)**: Integer count of active shrine puzzle milestones from `0` to `7` (`sub-goals`: 2 counterweights seated on anchor tray + 1 bronze fulcrum locking bolt engaged + 3 energy orbs seated in far-altar sockets + 1 shrine gate activated via pedestal switch).
- **Benchmark score (`benchmark_score`)**: `0` to `100` points: `10` per seated counterweight (max `20`), `15` for engaging the fulcrum locking bolt, `15` per socketed shrine orb (max `45`), and `20` for activating the shrine archway gate (`20 + 15 + 45 + 20 = 100`).
- **Start of a level**: Deterministic from integer `seed` (`env/layout.py`, bit-for-bit identical start hashes to Robot 1). The wheeled UR5e + Allegro starts on the near terrace facing the bridge corridor, 2 carved stone counterweights and 3 energy orbs rest on the near terrace, the seesaw bridge rests at static equilibrium (`~+2.5 deg` far-downward tilt, locking bolt retracted at `0.0 m`), and 3 recessed sockets plus the spring-loaded pedestal switch stand on the far altar before the dormant archway gate.
- **The level is completed when**: All 3 shrine energy orbs rest inside far-altar sockets AND the pedestal pressure switch is depressed `>= 0.038 m`, firing `shrine_gate_activated` (`completed = true`).
- **The level is lost when**: The unanchored bridge pitches `>= 18.0 deg` (`bridge_tipped`), any energy orb falls into the chasm below `z = -0.35 m` (`orb_fell_in_chasm`), or an orb is launched airborne above `1.25 m/s` (`orb_thrown`).
- **Time limit**: Added benchmark limit of `270.0 s` (`deadline` rule; identical to Robot 1, `1.0x`). When elapsed, `timed_out = true` and the last event is `time_limit_expired`.

## Other characters

None. This is a single-agent physical mechanism puzzle chamber.

## What the player cannot do

1. **`orb_thrown`** (in `prohibited_events`): Launching a shrine energy orb ballistically across the chasm (`horizontal speed >= 1.25 m/s` while airborne after robot handling) to bypass stabilizing and crossing the bridge. Blocked both geometrically by the overhead stone chasm ward lintel and in rules by `throw_and_parapet_enforcement`.
2. **`unanchored_bridge_crossed`** (in `prohibited_events`): Reaching the far side of the chasm (`robot x >= 0.85 m`) while the fulcrum locking bolt is disengaged and `bridge_tipping` is active. Under normal physics the `55.64 kg` robot pitches the bridge past `18 deg` before reaching `x = 0.85 m`; this detector additionally guards against any high-speed dash exploit.

## Plans

All plans invoke the exact same low-level physics skills (`drive_to`, `grasp_object`, `place_on_tray`, `push_lock_bolt`, `place_in_socket`, `press_switch`) on `ShrineSim` in `env/sim.py`.

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning (`stabilize_then_cross`) | Drives across the near terrace, seats both stone counterweights on the near anchor tray, pushes the bronze locking bolt to lock the leveled bridge, carries all 3 shrine orbs across into far sockets, and depresses the pedestal switch | Solves the shrine mechanism and opens the gate (not measured in the commercial game) | Tested in simulation on eval seeds `100..115` and held-out seeds `200..215` |
| Losing (`cross_unanchored`) | Uses the exact same orb-delivery and switch skills, skipping only counterweight placement and bolt locking | Driving onto an unbalanced seesaw tips into the chasm (not measured in the commercial game) | Tested in simulation on eval seeds `100..115` (with `bridge_tipping` both ON and OFF) |
| Shortcut (`hurl_orbs_across`) | Skips bridge stabilization and executes a high-speed run-up + torso-twist discus throw to hurl orbs airborne across the chasm onto the far altar | Prohibited ballistic bypass; stopped immediately by `orb_thrown` when enforced, and scores 1-3 orbs across the chasm when `throw_and_parapet_enforcement` is switched off | Tested in simulation on eval seeds `100..115`, and rule-off verification on seeds `100..103` |
| Idle (`nothing`) | Stands completely still until `time_limit_expired` | No progress, zero score | Verified in `tests/test_reset.py` (60 s stillness) and `run_trials.py --try nothing` |

## Not found, or sources disagree

The commercial game does not publish internal SI mass, fulcrum stiffness, or torque numbers for *Rotsumamu Shrine* seesaws or shrine energy orbs. All physical masses (`2.0 kg` counterweights, `0.75 kg` orbs, `18.0 kg` bridge deck, `55.64 kg` mobile UR5e + Allegro), joint springs/damping, and the `270.0 s` added benchmark deadline are explicitly marked **measured** or **own choice** above and in `env/rules.py`.
