# Rules of 7 Days to Die, 7-days-to-die-horde-wall-tidybot

In *7 Days to Die*, every seventh night at 22:00 triggers the **Blood Moon Horde**, forcing the survivor to finish fortifying breached perimeter defenses before the clock strikes 22:00. In this task, a **Stanford TidyBot** (native Stanford holonomic mobile base + **Kinova Gen3 7-DOF arm** + **Robotiq 2F-85 2-finger parallel gripper**) plays the exact same compound, bay layouts, material masses, scoring rules, seeds, and deadline as [7-days-to-die-horde-wall](../7-days-to-die-horde-wall/) (Robot 1: Franka Emika Panda) and [7-days-to-die-horde-wall-ur5e-allegro](../7-days-to-die-horde-wall-ur5e-allegro/) (Robot 2: UR5e + Wonik Allegro). It must reinforce all **5 breached timber perimeter wall bays** (`bay_0`..`bay_4`) around the outpost courtyard by physically grasping and seating a reinforcement panel into each bay slot and swinging its hinged iron locking latch past `45 deg` before the 22:00 Blood Moon countdown expires.

## Rules

Every number is identical to `tasks/7-days-to-die-horde-wall/env/rules.py` and recorded in `NUMBERS` inside `env/rules.py` with its origin (`source`, `measured`, or `own choice`). All simulated time durations scale the real-time Day-7 dusk window (30 in-game minutes from 21:30 to 22:00 at default 60-minute day length = `75.0 s`) by a single factor $\lambda = 1.60$ (`120.0 s`).

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `panel_seated` | A reinforcement panel (timber or steel) is released by the gripper and rests stationary (`< 0.08 m/s`, tilt `< 18 deg`) inside an unseated bay slot for `0.15 s` | Marks bay seated; awards `+100 XP` (`+200 XP` total per bay once latched) | `200 XP` per wood-block fortification upgrade | [7 Days to Die Wiki: Upgrading](https://7daystodie.wiki.gg/wiki/Upgrading) (source) | `100 XP` seated + `100 XP` latched = `200 XP`/bay | Split cleanly across the two physical installation sub-steps (seat panel + throw latch); `0.15 s` hold is own choice for clean physical rest detection |
| `latch_thrown` -> `bay_fortified` | A bay's hinged iron fortification crossbar is physically rotated past `45 deg` (`0.7854 rad`) and held for `0.12 s` | Marks bay latched; if panel is seated, marks bay fortified and awards `+100 XP` | Upgrade action completes block fortification (`200 XP` total) | [7 Days to Die Wiki: Upgrading](https://7daystodie.wiki.gg/wiki/Upgrading) (source) | `45 deg` (`0.7854 rad`), `0.12 s` hold, `+100 XP` | Replaces single button-hold upgrade confirmation with physical hinge manipulation; angle and dwell are own choice |
| `perimeter_sealed` | All `5` perimeter wall bays reach fortified status before the deadline | Ends trial with `completed = True`, `timed_out = False`, awards `+200 XP` completion bonus (`1200 XP` max) | Perimeter holds at 22:00 when all perimeter wall gaps are fortified | [7 Days to Die Wiki: Blood Moon Horde](https://7daystodie.wiki.gg/wiki/Blood_Moon_Horde) (source) | `5` bays, `+200 XP` bonus (`1200 XP` max) | Bay count (`5`) and completion bonus (`+200 XP`) are own choice so total `source_score` cleanly distinguishes 5/5 partial seating from full fortification |
| `blood_moon_deadline` (tested rule) | Simulated clock reaches `120.0 s` (Day 7 `22:00`) with `< 5` bays fortified | Ends trial with `completed = False`, `timed_out = True`, event `blood_moon_deadline` | `22:00` Blood Moon start; 30 in-game min (21:30–22:00) = `75.0 s` at default 60-min day | [7 Days to Die Wiki: Time](https://7daystodie.wiki.gg/wiki/Time) & [Blood Moon Horde](https://7daystodie.wiki.gg/wiki/Blood_Moon_Horde) (source + measured) | `120.0 s` ($\lambda = 1.60$) | Scaled by $\lambda = 1.60$ from `75.0 s` so the exact same deadline cleanly separates fast timber (`win` max `99.85 s` on TidyBot) from slow forged steel (`lose_rule_off` min `182.34 s`) across all three robots |
| `safety_timeout` | When `blood_moon_deadline` is switched off and simulated clock reaches `260.0 s` | Ends trial with `completed = False`, `timed_out = True`, event `safety_timeout` | None (added fallback ceiling) | Own choice | `260.0 s` | Prevents infinite runs when the tested rule is disabled; sits well above slowest `lose_rule_off` (`203.65 s`) |
| `bay_latch_enforcement` | A robot seats a panel in a bay and departs `> 1.35 m` without throwing the iron latch | Logs prohibited event `bay_left_unlatched`; bay cannot become fortified until latch is thrown | Unfinished/un-upgraded wall frames fail to fortify the breach | [7 Days to Die Wiki: Upgrading](https://7daystodie.wiki.gg/wiki/Upgrading) (source) | `1.35 m` departure radius (own choice) | Blocks the shortcut of skipping all 5 physical latch throws; when disabled, seating alone fortifies a bay so the shortcut wins ~15 s faster than `win` |
| `handling_enforcement` | A panel slides `> 0.60 m` along the floor while pushed ungrasped, OR is released at horizontal speed `> 1.25 m/s` | Logs prohibited event `panel_shoved_on_floor` or `panel_thrown` | Blocks cannot be kicked across a yard or hurled ballistically into wall slots | Own choice (physical exploit guard) | `0.60 m` floor slide, `1.25 m/s` release speed | Detects floor-shoving and ballistic-throwing exploits allowed by rigid-body physics |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Hard 22:00 Day-7 Blood Moon deadline (`blood_moon_deadline`) | Kept (scaled by $\lambda = 1.60$) | Core time-pressure rule being tested |
| Wood vs. Forged-Steel fortification tier trade-off (fast adequate timber vs. slow heavy steel) | Kept | Core strategic decision tested by `win` vs. `lose` |
| 200 XP fortification reward per upgraded wall bay | Kept (`100` seated + `100` latched) | Direct score unit from *7 Days to Die* upgrading |
| Hammer right-click instant block upgrade | Changed to physical robot manipulation (mobile navigation, Robotiq 2F-85 grasping & bay insertion, hinged latch actuation) | Replaces button press with real contact & friction manipulation |
| Zombie horde combat, firearms, traps, stamina/hunger, crafting menus | Left out | Combat and menu crafting are outside physical manipulation; the perimeter preparation window before 22:00 is self-contained without zombies |
| Structural integrity collapse of multi-story roofs | Left out | Single-story perimeter palisade bays test wall fortification directly without unrelated building-collapse physics |

## Scoring, start, and end

- **Score of the game (`source_score`)**: Upgrade XP (`0` to `1200 XP`). Each of the 5 bays awards `+100 XP` on `panel_seated` and `+100 XP` on `bay_fortified` (`5 × 200 = 1000 XP`), plus `+200 XP` on `perimeter_sealed` when all 5 bays are fortified before 22:00.
- **Benchmark score (`benchmark_score`)**: Linear normalization `round(100.0 * source_score / 1200.0, 2)` on `[0, 100]`.
- **Start of a level**: Day 7 `21:30` (`t = 0.0 s`). The Stanford TidyBot starts in the south-central outpost courtyard facing north-east with an open Robotiq 2F-85 gripper (`84.1 mm` inner pad separation). All 5 breached wall bays (`bay_0..2` North, `bay_3..4` East) are open with red breach beacons and unlatched iron bars (`0 rad`). Five reinforced timber panels (`0.65 kg`) rest upright on the Near Timber Staging Rack; five forged-steel plates (`1.15 kg`) rest upright inside the West Forge Shed behind a corrugated-iron partition wall.
- **The level is completed when**: All 5 bays are fortified (`panel_seated` + `latch_thrown`) before `t = 120.0 s` (`perimeter_sealed` event).
- **The level is lost when**: The Blood Moon clock reaches `120.0 s` (`22:00`) with fewer than 5 bays fortified (`blood_moon_deadline` event, `timed_out = True`).
- **Time limit**: Real game mechanic (22:00 Day-7 Blood Moon deadline), scaled by $\lambda = 1.60$ from `75.0 s` (30 in-game minutes) to `120.0 s`. A `260.0 s` `safety_timeout` fallback applies only when `blood_moon_deadline` is switched off.

## Other characters

None. The task covers the final pre-horde fortification window (Day 7 `21:30`–`22:00`) prior to zombie spawns at `22:00`.

## What the player cannot do

All three physical shortcuts are detected directly in `env/detect.py` and listed under `prohibited_events` in `task.json`:

1. **`bay_left_unlatched`**: Leaving a seated reinforcement panel unlatched (`> 1.35 m` away without swinging the bay's hinged iron crossbar past `45 deg`).
2. **`panel_shoved_on_floor`**: Pushing or kicking an ungrasped reinforcement panel `> 0.60 m` horizontally across the courtyard floor instead of lifting and carrying it with the gripper.
3. **`panel_thrown`**: Releasing a panel at horizontal speed `> 1.25 m/s` to fling it ballistically into a wall bay.

## Plans

All plans call the exact same shared low-level skills (`drive_to`, `grasp_panel`, `insert_panel`, `throw_latch`) in `env/sim.py` and differ in a single high-level decision.

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning (`fortify_with_near_timber`) | Selects the Near Timber Staging Rack (`0.65 kg` panels) and fortifies + latches all 5 bays before 22:00 | Not played in the original game (simulation only) | 0 in game; 16 declared (`100..115`) + 16 unseen (`200..215`) in simulation |
| Losing (`overengineer_with_far_steel`) | Uses identical skills, but walks into the West Forge Shed to fetch heavy Forged-Steel plates (`1.15 kg`) for every bay — runs out of time at 22:00 with only 2–3 bays done, yet completes 5/5 when `blood_moon_deadline` is turned off | Not played in the original game (simulation only) | 0 in game; 16 declared (`100..115`) on + 16 off in simulation |
| Shortcut (`skip_bay_latches`) | Uses the Near Timber Staging Rack and seats all 5 panels cleanly in ~79–83 s, but skips throwing every bay's iron latch (`bay_left_unlatched` × 5). Scores `500 XP`, `0/16` completed when `bay_latch_enforcement` is ON; completes 5/5 (`1200 XP`) ~15 s faster than `win` when `bay_latch_enforcement` is switched OFF | Not played in the original game (simulation only) | 0 in game; 16 declared (`100..115`) ON + 16 verified OFF on seeds `100..115` |

## Not found, or sources disagree

- *7 Days to Die* lets server hosts customize day length (`10` to `120` real minutes per 24 in-game hours); we use the official default `60` real minutes/day (`2.5 s` per in-game minute, so `21:30–22:00` = `75.0 s`), scaled by $\lambda = 1.60$ to `120.0 s`.
- Exact real-world weights of wood frames and forged-steel plates are not physically simulated in *7 Days to Die*; scaled panel masses (`0.65 kg` timber, `1.15 kg` steel) are own choices sized cleanly inside the Franka Emika Panda (`3.0 kg`), Universal Robots UR5e (`5.0 kg`), and Kinova Gen3 (`4.0 kg` continuous) arm payload limits.
