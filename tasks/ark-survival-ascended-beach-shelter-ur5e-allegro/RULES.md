# Rules of ARK: Survival Ascended, ark-survival-ascended-beach-shelter-ur5e-allegro

In *ARK: Survival Ascended*'s opening island survival loop, a newly arrived survivor on the beach must gather driftwood timber and woven thatch, frame a protective beach-camp shelter wall and doorway, light a beach campfire, and bar the door before nightfall — all while territorial wild carnivores such as the roaming **Raptor** patrol the open shoreline and chase down anyone caught exposed in their hunting lane. This **Universal Robots UR5e + Wonik Allegro 16-DOF Dexterous Hand** folder shares the **exact same beach clearing, campfire hearth, rules, scoring, seeds, dusk timer (`210.0 s`, $\lambda = 1.00$), and Awareness-of-Others decision** as [`ark-survival-ascended-beach-shelter`](../ark-survival-ascended-beach-shelter/RULES.md) and [`ark-survival-ascended-beach-shelter-tidybot`](../ark-survival-ascended-beach-shelter-tidybot/RULES.md), swapping only the robot body, 6-DOF IK, and 4-finger thumb-opposition wrap grasp.

The single strategic **Awareness of others** decision separates the winning and losing plans while calling the exact same manipulation skills: routing behind the solid **Volcanic Basalt Rock Ridge** along the screened **Coastal Boulder Ridge Bypass Trail** and waiting for patrol clearance windows (`win`) builds the shelter, lights the campfire, and bars the door safely (`800/800 XP`), whereas cutting greedily across the shorter direct central sandy corridor ignoring the roaming Territorial Raptor (`lose`) triggers an immediate territorial aggro charge and physical attack (`dinosaur_attack`).

## Rules

Every number is recorded in `NUMBERS` inside `env/rules.py` with its origin (`source`, `measured`, or `own choice`). All durations use a single time scale factor $\lambda = 1.00$ against ARK's official 1× real-time day cycle (`~60 min` per 24 in-game hours = `60 s` per in-game hour -> 3.5 sunset-to-nightfall hours `Day 1 17:30` to `21:00` = `210.0 s`).

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `panel_seated` (wall beam) | A released driftwood timber/thatch wall beam (`beam_0..3`) rests upright (`<= 14 deg` tilt, `<= 0.16 m/s`, `0.00 <= z <= 0.08 m`) inside an open matching recessed wall slot (`wall_slot_0..3`) for `0.15 s` | Locks the wall slot as seated and awards `+100.0 XP` (`4` beams = `400.0 XP`) | Crafting & placing a Thatch/Wood Wall awards building XP | [ARK Wiki: Thatch Wall](https://ark.wiki.gg/wiki/Thatch_Wall), [Experience](https://ark.wiki.gg/wiki/Experience) (source + own choice) | `+100.0 XP` each (`4` beams), `0.15 s` rest hold | Scaled cleanly to a single-robot `800 XP` shelter & campfire build; upright slot tolerance and dwell are own choice |
| `panel_seated` (thatch door) | The released woven thatch door panel (`door_panel_0`) rests upright inside the recessed center doorway slot (`door_slot`) for `0.15 s` | Locks the doorway slot as seated and awards `+150.0 XP` | Crafting & placing a Thatch Door closes the shelter entrance | [ARK Wiki: Thatch Door](https://ark.wiki.gg/wiki/Thatch_Door) (source + own choice) | `+150.0 XP` (`1` panel), `0.15 s` rest hold | Emphasizes closing the doorway entrance before barring the latch |
| `campfire_ignited` | The physical `1.15 kg` stone-and-timber flint-striker carriage (`campfire_striker_slide`, prismatic `slide` joint `range="0.0 0.26"`, `frictionloss="1.2"`, `damping="4.5"`) is physically touched by the robot and pushed `>= 0.20 m` along the Beach Campfire hearth rails for `0.12 s` | Lights the 5-tongue campfire flames, embers, and warm amber hearth glow, sets `campfire_ignited = True`, and awards `+100.0 XP` | Crafting & lighting a Campfire provides warmth, light, and early survival XP at dusk | [ARK Wiki: Campfire](https://ark.wiki.gg/wiki/Campfire) (source + own choice) | `>= 0.20 m` slide displacement, `0.12 s` hold, `+100.0 XP` | Replaces an instant inventory `Light Fire` click with genuine non-prehensile pushing contact physics along a damped prismatic slide rail |
| `shelter_latch_thrown` -> `shelter_secured` | The physical hinged wooden doorway security bar (`shelter_latch_hinge`) is grasped and swung past `45 deg` (`0.7854 rad`) for `0.12 s` with all 5 shelter components seated AND the Beach Campfire ignited | Switches the camp signal lantern from Red-Orange to Emerald Green, awards `+150.0 XP` completion bonus (`800.0/800.0 XP`), and ends trial with `completed = True`, `timed_out = False` | Closing/locking the shelter door secures the survivor inside against beach predators | [ARK Wiki: Thatch Door](https://ark.wiki.gg/wiki/Thatch_Door) (source + own choice) | `45 deg` (`0.7854 rad`), `0.12 s` hold, `+150.0 XP` bonus | Replaces instant `E` key door-close button with continuous hinged-bar contact physics and ties camp completion to all 7 sub-goals |
| `dinosaur_aggro_enforcement` (tested rule) | Robot enters the roaming Territorial Raptor's central sandy corridor (`|y| <= 1.30 m`) within `4.10 m` unobstructed by the solid Volcanic Basalt Rock Ridge (or within `1.10 m` unobstructed anywhere) -> Raptor aggros, chases at `2.35 m/s`, and overlaps attack radius (`<= 0.88 m` or rigid contact) for `0.05 s` | Forces hand open and ends trial immediately with `completed = False`, `timed_out = False`, event `dinosaur_attack` | Wild Raptors patrol the beach, spot exposed survivors within aggro range, sprint in, and attack | [ARK Wiki: Raptor](https://ark.wiki.gg/wiki/Raptor) (source + own choice) | `4.10 m` LOS aggro radius, `0.88 m` attack radius, `0.05 s` hold | Continuous 3D MuJoCo patrol & LOS aggro mechanics; radii and hold time are own choice tuned so the central corridor is strictly unsafe while the basalt-screened bypass trail is 100% safe |
| `shelter_latch_enforcement` | All 5 shelter panels are seated upright and the Beach Campfire is ignited, the physical doorway latch remains `< 45 deg`, and the robot departs `> 0.90 m` from the doorway latch stand for `0.15 s` | Withholds the `+150.0 XP` completion bonus (capping score at `650.0 XP`, `completed = False`) and logs prohibited event `shelter_left_unlatched` | An unclosed/unlocked shelter doorway leaves the camp exposed at dusk | [ARK Wiki: Thatch Door](https://ark.wiki.gg/wiki/Thatch_Door) (source + own choice) | `0.90 m` departure distance, `0.15 s` hold | Blocks the shortcut of skipping the physical doorway security bar latch; when switched off, seating the 5th panel (with campfire lit) completes immediately so `shortcut` beats `win` by `~7 s` |
| `handling_enforcement` | An ungrasped wall beam or door panel slides `> 0.65 m` along the beach sand while pushed by the robot, OR is released with horizontal ballistic speed `> 1.20 m/s` | Logs prohibited event `material_shoved_on_floor` or `material_thrown` (and disqualifies thrown panels from scoring) | Building components are carried and placed upright, not ballistically hurled or pushed across the sand | Own choice (physical exploit guard) | `0.65 m` slide threshold, `1.20 m/s` release speed | Guards against rigid-body physics exploits |
| `dusk_time_limit` | Simulated island dusk clock reaches `210.0 s` (`Day 1 21:00`) before the shelter and campfire are secured | Ends trial with `completed = False`, `timed_out = True`, event `nightfall_timeout` | Official 1× ARK day cycle (~60 real-time minutes per 24 in-game hours -> 3.5 dusk hours `17:30` to `21:00` = `210.0 s`) | [ARK Wiki: Day and Night Cycle](https://ark.wiki.gg/wiki/Day_and_Night_Cycle) (source + measured) | `210.0 s` ($\lambda = 1.00$) | Authentic 3.5-hour evening dusk window shared across all three robots (`win` max `179.63 s` on UR5e+Allegro -> `~30–36 s` headroom) |

## Kept, changed, left out

Itemized comparison against the early-game *ARK: Survival Ascended* beach survival loop (**18 lines: 10 kept, 3 changed, 5 left out** -> `63.9%` close to the game).

| Area, thing, or mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Tropical island coastal beach clearing with ocean surf, sea stacks, dunes, and coconut palms | Kept | Recognizable shoreline setting of early-game *ARK: Survival Ascended* |
| North coastal driftwood supply rack holding pre-cut building components | Kept | Stages the beach timber/thatch stock opposite the shelter camp across the Raptor's territory |
| South beach-camp timber shelter foundation with 4 recessed wall slots and 1 center doorway slot | Kept | Core framed beach shelter footprint |
| Four driftwood timber/thatch wall beams framed upright into the shelter wall (`+100 XP` each) | Kept | Direct analog of framing four Thatch/Wood Walls for building XP |
| Woven thatch door panel closing the center shelter entrance (`+150 XP`) | Kept | Direct analog of framing and fitting the Thatch Door |
| Beach Campfire stone hearth beside the shelter providing firelight and camp readiness (`+100 XP`) | Kept | Essential first-night beach camp heat and light source |
| Volcanic Basalt Rock Ridge creating a screened rocky bypass trail behind cover | Kept | Natural terrain cover blocking predator line of sight |
| Territorial wild Raptor patrolling the exposed central beach corridor | Kept | Iconic early-game beach predator hazard |
| Raptor line-of-sight aggro sprint and lethal physical attack on exposed survivors | Kept | Core **Awareness of others** decision separating `win` from `lose` |
| Sunset-to-nightfall dusk clock (`Day 1 17:30` to `21:00` at 1× ARK pace = `210 s`) | Kept | Real survival deadline before darkness |
| Closing/barring the shelter doorway (`E` key toggle in game) | Changed | Replaced instant button toggle with physically swinging a hinged wooden doorway security bar (`>= 45 deg`, `+150 XP`) |
| Igniting the Beach Campfire (inventory `Light Fire` button in game) | Changed | Replaced instant menu click with non-prehensile physical pushing of a `1.15 kg` sliding flint-striker carriage (`>= 0.20 m`) along twin hearth guide rods |
| First-person survivor hauling & snap placement | Changed | Replaced first-person snap building with continuous wheeled mobile manipulator contact physics across three distinct robot models |
| Harvesting trees, bushes, and boulders with stone pickaxe/hatchet | Left out | Repetitive harvesting animations are outside single-robot physical assembly |
| Engram unlock trees, crafting queues, and inventory weight menus | Left out | Abstract UI menus do not require physical manipulation |
| Hunger, thirst, stamina, and body-temperature survival meters | Left out | Hidden physiological bars add menu management rather than spatial/physical awareness |
| Weapons, ranged combat, armor crafting, and dinosaur taming | Left out | Task isolates peaceful evasion and construction rather than combat or taming |
| Other island wildlife packs, weather storms, and multiplayer tribe structures | Left out | Single territorial predator cleanly isolates the **Awareness of others** decision |

## Scoring, start, and end

- **Score of the game (`source_score`)**: Survival building XP (`0.0` to `800.0 XP`): 4 timber wall beams (`+100.0 XP` each), 1 woven thatch door panel (`+150.0 XP`), igniting the Beach Campfire via the sliding flint-striker carriage (`+100.0 XP`), and swinging the doorway security bar latch past `45 deg` (`+150.0 XP`).
- **Benchmark score (`benchmark_score`)**: `round(100.0 * source_score / 800.0, 2)` on `[0, 100]`.
- **Start of a level**: Island dusk clock at `Day 1 17:30` (`210.0 s` until nightfall at `21:00`). The wheeled UR5e + Allegro 16-DOF robot starts on the South beach-camp apron facing north with open hand; all 5 panels stand upright on the North rack, the unlit Beach Campfire sits on the bypass flank with its striker at `0.00 m`, the doorway latch stands open (`0.0 rad`), and the Territorial Raptor patrols the central sandy corridor.
- **The level is completed when**: All 5 panels are seated upright AND the Beach Campfire is ignited (`>= 0.20 m`) AND the physical doorway latch is swung past `45 deg` before `t = 210.0 s` (`shelter_secured`).
- **The level is lost when**: The Territorial Raptor attacks the robot (`dinosaur_attack`, `timed_out = False`) OR dusk reaches `210.0 s` (`nightfall_timeout`, `timed_out = True`).
- **Time limit**: Real game mechanic (`210.0 s`, $\lambda = 1.00$); `280.0 s` `safety_timeout` fallback only if `dusk_time_limit` is disabled.

## Other characters

- **Roaming Territorial Raptor (`raptor_dino`)**: Identical patrol (`0.70–0.86 m/s`), line-of-sight aggro (`4.10 m` in corridor, `1.10 m` anywhere), chase (`2.35 m/s`), and attack (`<= 0.88 m` for `0.05 s`) behavior as the Panda and TidyBot folders.

## What the player cannot do

1. **`shelter_left_unlatched`**: Framing all 5 panels and igniting the campfire, then departing `> 0.90 m` for `0.15 s` without throwing the physical doorway security bar latch.
2. **`material_thrown`**: Ballistically throwing a panel (`> 1.20 m/s` horizontal release speed).
3. **`material_shoved_on_floor`**: Shoving an ungrasped panel `> 0.65 m` across the sand.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning (`win`) | Routes behind the Volcanic Basalt Rock Ridge (`avoid_dinosaur_corridor=True`), builds the 4 wall beams, ignites the Beach Campfire, seats the door panel, and throws the doorway latch (`800/800 XP`) | Not played in the original game (simulation only) | 0 in game; 16 declared (`100..115`) + 16 unseen (`200..215`) in simulation |
| Losing (`lose`) | Identical manipulation skills with `avoid_dinosaur_corridor=False`, cutting across the direct central corridor -> `dinosaur_attack` in `3.6–17.7 s` when ON; completes `800/800 XP` `~33 s` faster than `win` when OFF | Not played in the original game (simulation only) | 0 in game; 16 declared (`100..115`) ON + 16 OFF in simulation |
| Shortcut (`shortcut`) | Safe bypass route, seats all 5 panels and ignites the campfire, but skips throwing the doorway latch (`throw_latch=False`) -> logs `shelter_left_unlatched` (`650 XP`, `0/16` when ON; completes `800/800 XP` `~7 s` faster when OFF) | Not played in the original game (simulation only) | 0 in game; 16 declared (`100..115`) ON + verified OFF in unit tests |

## Not found, or sources disagree

- Server-configured day/night cycle speed (`DayCycleSpeedScale`, `NightTimeSpeedScale`) varies across *ARK: Survival Ascended* servers; we use the standard 1× default (`210.0 s` for `17:30 -> 21:00`).
- No scene or timer changes were needed between Panda, UR5e + Allegro, and TidyBot; UR5e + Allegro's rover base speed (`2.45 / 1.98 m/s`) accommodates the slightly longer 4-finger dexterous wrap/release choreography inside the shared `210.0 s` dusk window ($\lambda = 1.00$).
