# Rules of Minecraft: First-Night Shelter with a Crafted Wooden Door

## Game and part

- **Game**: *Minecraft* (Mojang Studios, Survival Mode — Day 1 opening loop)
- **Part modeled**: *"From empty hands to a small shelter with a door before the first night."* (Explicitly excludes the iron pickaxe progression track built separately by the core team.)
- **Core long-horizon planning decision**: A fenced survival clearing contains a **finite budget of 6 oak timber logs** on a woodpile, a **Crafting Bench** with a 2-slot timber jig and physical hinged craft lever, **4 breached shelter wall bays**, **1 open front doorway**, and **2 optional decorative front parapet bolster slots** (`+25 pts` each). Crafting the required **Wooden Door** physically consumes **2 oak logs** at the Crafting Bench (`6 oak planks = 2 oak logs`, since 1 oak log crafts 4 oak planks), leaving exactly **4 oak logs** to seal all 4 wall breach bays. Reserving 2 logs to craft, hang, and close the Wooden Door before sealing the 4 wall bays completes the shelter before first nightfall (`win`, `1000 pts`); greedily filling the 4 wall bays plus the 2 early-reward decorative bolster slots exhausts all 6 logs and leaves the shelter doorway permanently unsealed (`lose`, `450 pts`).

## Sources consulted

- Minecraft Wiki — *Wooden Door* crafting recipe (6 matching planks in a 2×3 column on a Crafting Table -> Wooden Door; 1 Oak Log crafts 4 Oak Planks, so a minimum of 2 Oak Logs is required): https://minecraft.wiki/w/Door#Crafting
- Minecraft Wiki — *Oak Planks* (1 Oak Log -> 4 Oak Planks): https://minecraft.wiki/w/Planks#Crafting
- Minecraft Wiki — *Daylight cycle* (Day 1 daytime `0–12000` ticks = `600 s` plus sunset `12000–13000` ticks = `50 s`, reaching nightfall at `13000` ticks = `650 s` real time): https://minecraft.wiki/w/Daylight_cycle
- Minecraft Wiki — *Tutorials/Your first day* (gathering oak logs, placing a crafting table, crafting a wooden door, and enclosing a small shelter before first nightfall): https://minecraft.wiki/w/Tutorials/Your_first_day

## Kept, changed, left out

| Aspect | Status | Detail |
|---|---|---|
| Finite oak timber budget requiring prerequisite reservation for the Wooden Door | **Kept** | 6 finite oak logs on the clearing woodpile; Wooden Door requires 2 oak logs (`door_recipe_logs = 2`, matching `6 planks / 4 planks per log = 1.5 -> 2 logs`) and 4 wall bays require the remaining 4 logs |
| Crafting Bench 2-log -> Wooden Door prerequisite | **Kept** | Seating 2 oak logs into the Crafting Bench 2-slot jig and physically pulling the hinged craft lever past `50 deg` crafts the Wooden Door onto the bench output cradle |
| Hinged Wooden Door mounted and swung shut across the doorway | **Kept** | The crafted Wooden Door must be physically carried to the doorway hinge receiver, mounted, and swung shut past `75 deg` by friction grasp on its brass lug |
| Day 1 sunset / first nightfall deadline | **Scaled** | Minecraft Day 1 daytime + sunset (`13000` ticks = `650 s`) scaled by $\lambda = 0.3385$ to `220.0 s` so both `win` (~136 s) and `lose_rule_off` (~178 s) complete with comfortable margin while capping idle and failed shortcut trials |
| Block-clicking & GUI crafting grid | **Changed** | Replaced instant cursor clicks with real MuJoCo 4.2.0 contact physics on a Stanford TidyBot mobile manipulator (holonomic base + Kinova Gen3 7-DOF arm + Robotiq 2F-85 gripper): driving, bilateral friction grasping of oak logs / Wooden Door, upright slot insertion, physical craft-lever pull, and physical hinged door swing |
| Decorative front parapet bolsters | **Added (task trap)** | Two visually distinct golden-trimmed parapet slots (`+25 pts` each) beside the wall bays create an attractive greedy sub-goal that exhausts the finite 6-log budget if filled before crafting the door |
| Tree chopping, tool durability, furnace, iron pickaxe, hunger, hostile mobs, and multi-block voxel placement | **Left out** | Explicitly outside this part (iron pickaxe is built by the core team); oak logs start pre-felled on the woodpile and hostile nightfall is represented by the hard `first_nightfall` deadline |

## Rule-driven object transformations (transparent disclosure)

Every physical grasp, carry, upright insertion, craft-lever pull, and hinged door swing runs **100% on real MuJoCo contact and friction** (zero weld constraints, zero gluing, zero teleportation while carrying or placing). Three explicit **game-rule transformations** (appearance/vanishing upon satisfying a rule condition) are implemented in `env/sim.py:_apply_rule_transformations()`:

1. **`door_crafted`**: Once both Crafting Bench jig slots hold stationary upright oak logs (`jig_0`, `jig_1`) and the robot physically pulls `craft_lever_hinge` past `50 deg` (`0.8727 rad`) for `0.12 s`, the 2 consumed jig oak logs vanish to the underground off-stage pool (`z = -5.0 m`) and the crafted free-body `wooden_door` appears on the bench's `door_cradle` output pad.
2. **`door_hung`**: Once the robot physically carries `wooden_door` from the bench cradle to the shelter doorway's hinge receiver pad (`doorway_hang_zone`) and releases it upright and stationary for `0.15 s`, the free-body `wooden_door` vanishes to the off-stage pool and the real physical hinged `shelter_door_leaf` mounts onto `shelter_door_hinge` at `0 deg` (open), ready for the robot to physically grasp its brass lug and swing it shut past `75 deg`.
3. **`reserve_timber_replenished`** (*only when `finite_timber_budget` is switched OFF*): Once all 6 initial woodpile logs have been placed without crafting the door, 2 reserve oak logs (`reserve_0`, `reserve_1`) appear on the now-empty woodpile slots 0 and 1 so the exact same `lose` plan can complete crafting, hanging, and closing the door.

All off-stage bodies start parked underground at `z = -5.0 m` at `t = 0`, guaranteeing an **identical deterministic start state** across all conditions (`win`, `lose`, `lose_rule_off`, `shortcut`, `nothing`) for any given seed.

## Numbers

Every constant below matches `env/rules.py:NUMBERS`:

| Name | Value in game | Value here | Unit | Where it comes from |
|---|---:|---:|---|---|
| `woodpile_logs_total` | 6 | 6 | logs | own choice: six finite oak timber logs in the clearing (4 for shelter walls + 2 to craft the Wooden Door) |
| `wall_bays_total` | 4 | 4 | bays | own choice: four open timber wall breach bays on the small first-night shelter |
| `bolster_slots_total` | 2 | 2 | slots | own choice: two optional decorative front parapet bolster slots that lure greedy early placement |
| `door_recipe_logs` | 2 | 2 | logs | source: Minecraft Wooden Door recipe requires 6 oak planks (4 planks per oak log => minimum 2 oak logs) |
| `jig_log_seated_pts` | 50.0 | 50.0 | pts | own choice: crafting progress milestone per oak log seated into the 2-slot Crafting Bench jig |
| `door_crafted_pts` | 100.0 | 100.0 | pts | own choice: milestone reward when pulling the bench craft lever transforms 2 jig logs into a Wooden Door |
| `door_hung_pts` | 100.0 | 100.0 | pts | own choice: milestone reward when the crafted Wooden Door is seated upright on the doorway hinge receiver |
| `door_closed_pts` | 150.0 | 150.0 | pts | own choice: milestone reward when the hinged Wooden Door leaf is swung shut past 75 deg |
| `wall_bay_sealed_pts` | 100.0 | 100.0 | pts | own choice: milestone reward per sealed shelter wall breach bay (4 * 100 = 400 pts) |
| `bolster_placed_pts` | 25.0 | 25.0 | pts | own choice: small early decorative parapet score that creates the greedy long-horizon trap |
| `shelter_seal_bonus_pts` | 150.0 | 150.0 | pts | own choice: completion bonus once all 4 wall bays are sealed and the crafted door is closed before nightfall |
| `max_source_score_pts` | 1000.0 | 1000.0 | pts | derived: `2*50 (jig) + 100 (craft) + 100 (hang) + 150 (close) + 4*100 (walls) + 150 (seal bonus) = 1000 pts` |
| `first_nightfall_s` | 650.0 | 220.0 | s | source+measured: Minecraft Day-1 daylight+sunset (`13000` ticks = `650 s`) scaled by $\lambda = 0.3385$ to sit cleanly above `win` (~136 s) and `lose_rule_off` (~178 s) while capping idle/failed trials |
| `craft_lever_angle_rad` | 0.8727 | 0.8727 | rad | own choice: `50 deg` physical pull of the Crafting Bench hinged craft lever |
| `door_close_angle_rad` | 1.309 | 1.309 | rad | own choice: `75 deg` physical swing of the hinged Wooden Door leaf across the shelter doorway |
| `seat_hold_s` | 0.15 | 0.15 | s | own choice: oak log or crafted door must rest stationary after gripper release inside a slot |
| `lever_hold_s` | 0.12 | 0.12 | s | own choice: Crafting Bench lever must hold past `50 deg` to trigger door crafting |
| `door_close_hold_s` | 0.15 | 0.15 | s | own choice: hinged Wooden Door must hold past `75 deg` to latch shut |
| `floor_shove_dist_m` | 0.60 | 0.60 | m | own choice: maximum ungrasped horizontal floor slide before flagging `timber_shoved_on_floor` |
| `throw_speed_mps` | 1.25 | 1.25 | m/s | own choice: horizontal release speed threshold before flagging `timber_thrown` |
| `oak_log_mass_kg` | 0.68 | 0.68 | kg | own choice: scaled hewn oak timber log within Stanford TidyBot Kinova Gen3 + Robotiq 2F-85 payload (`1.5 kg` verified floor lift) |
| `wooden_door_mass_kg` | 0.76 | 0.76 | kg | own choice: scaled framed oak Wooden Door leaf within Stanford TidyBot Kinova Gen3 + Robotiq 2F-85 payload |

## Scoring, start, and end

- **Start**: The Stanford TidyBot mobile manipulator begins in the South-West clearing with empty hands (`0 pts`, Day 1 Afternoon `06000t`). Six upright hewn oak logs rest on the South-Center woodpile; the Crafting Bench sits in the West-Center clearing; the North and East shelter facades expose 4 open wall breach bays, 1 open front doorway, and 2 golden-trimmed optional front parapet bolster slots.
- **Scoring**:
  - `jig_log_seated`: `+50 pts` per bench jig slot (`2 × 50 = 100 pts`).
  - `door_crafted`: `+100 pts` on pulling the bench craft lever with 2 logs seated.
  - `door_hung`: `+100 pts` on seating the crafted Wooden Door onto the doorway hinge pad.
  - `door_closed`: `+150 pts` on swinging the hinged Wooden Door leaf past `75 deg`.
  - `wall_bay_sealed`: `+100 pts` per sealed shelter wall bay (`4 × 100 = 400 pts`).
  - `bolster_placed`: `+25 pts` per optional decorative front parapet bolster (`2 × 25 = 50 pts`).
  - `shelter_sealed` bonus: `+150 pts` when all 4 wall bays are sealed and the crafted Wooden Door is closed before `220.0 s` (`win` totals `1000 pts`; benchmark score = `clamp(100 * source_score / 1000, 0, 100)`).
- **End conditions**:
  1. `shelter_sealed` (`completed = True`, `timed_out = False`): all 4 wall bays sealed and crafted Wooden Door closed before `first_nightfall_s`.
  2. `timber_budget_exhausted` (`completed = False`, `timed_out = False`): all 6 finite oak logs placed outside the Crafting Bench while fewer than 2 logs are in the door jig (only when `finite_timber_budget` is ON).
  3. `first_nightfall` (`completed = False`, `timed_out = True`): simulation reaches `220.0 s` (`13000t`) before the shelter is sealed.

## Rules

- `finite_timber_budget` (*tested rule in `task.json`*): enforces the finite 6-log clearing supply. When switched OFF, 2 reserve oak logs replenish onto woodpile slots 0 and 1 once the initial 6 logs are placed without crafting the door, allowing the `lose` plan to complete 100% of trials.
- `door_craft_enforcement` (*shortcut guard*): prohibits plugging the shelter doorway with a raw uncrafted oak log (`uncrafted_doorway_plug`). When switched OFF, jamming a raw oak log straight into the doorway seals the doorway immediately without crafting, letting `shortcut` finish ~41 s faster than `win`.
- `handling_enforcement` (*physics integrity guard*): records `timber_shoved_on_floor` if an ungrasped log slides past `0.60 m` and `timber_thrown` if a released item exceeds `1.25 m/s` horizontally.

## Plans

All plans live in `policies/plans.py` and call the **exact same shared pure-physics manipulation skills** (`drive_to`, `grasp_timber`, `insert_timber`, `pull_craft_lever`, `hang_door`, `close_door`):

- **`win`**: Reserves 2 oak logs for the Crafting Bench FIRST (`jig_0`, `jig_1` -> `pull_craft_lever` -> `grasp_timber("wooden_door")` -> `hang_door` -> `close_door`), then seals `wall_0..wall_3` with the remaining 4 logs (`1000 pts`, `completed = True`).
- **`lose`**: Calls the exact same shared construction loop `_build_shelter(env, craft_door_first=False)`, greedily filling `wall_0..wall_3` and the 2 decorative front bolster slots (`bolster_0`, `bolster_1`) first -> spends all 6 logs (`450 pts`, `timber_budget_exhausted`) when `finite_timber_budget` is ON, and finishes crafting + hanging + closing the door (`1050 pts`, `completed = True`) when `finite_timber_budget` is OFF.
- **`shortcut`**: Skips the Crafting Bench completely by carrying a raw oak log straight into the open doorway gap before sealing the 4 wall bays. Triggers `uncrafted_doorway_plug` and fails (`400 pts`, `completed = False`) when `door_craft_enforcement` is ON; completes in ~94 s (`1000 pts`, faster than `win`) when `door_craft_enforcement` is OFF.
- **`nothing`**: Stands motionless until `first_nightfall` (`0 pts`, `timed_out = True`).
