# Rules of Left 4 Dead 2, left-4-dead-2-scavenge-generator-tidybot

In *Left 4 Dead 2* Scavenge mode (Dead Center Atrium), a survivor collects bright-yellow fuel jerrycans scattered across a pillared indoor atrium, carries each can to a diesel generator, pours its fuel continuously into the generator intake to earn bonus time on the countdown clock, and starts the generator once the quota is met. Here, a single **Stanford TidyBot** (native holonomic mobile base + **Kinova Gen3 7-DOF** arm + **Robotiq 2F-85** 2-finger parallel gripper) plays the exact same atrium layout, rules, seeds, and scoring as the companion Franka Panda (`tasks/left-4-dead-2-scavenge-generator/`) and UR5e + Allegro (`tasks/left-4-dead-2-scavenge-generator-ur5e-allegro/`) tasks: it must collect and pour 5 fuel jerrycans by bilateral silicone-pad contact friction and pull the hinged starter lever while avoiding a patrolling Infected whose line-of-sight cone and movement-noise hearing radius guard the central corridor and generator apron. A round ends in victory when all 5 cans are poured and the starter lever is pulled past its trigger angle, or in loss if the Infected incapacitates the robot (`0 HP`) or the Scavenge countdown clock expires (`0 s`).

## Rules

Every number is identical to `tasks/left-4-dead-2-scavenge-generator/RULES.md` and `tasks/left-4-dead-2-scavenge-generator-ur5e-allegro/RULES.md` and marked **source** (from game documentation or console variables), **measured** (from robot trials), or **own choice** (chosen for single-robot physical simulation). All game timers are scaled uniformly by $\lambda = T_r / T_g = 1.75\times$ measured from the mobile manipulator's travel and pouring speeds.

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `time_scale` | All timed rules (`initial_clock_s`, `bonus_per_can_s`, `pour_duration_s`) | Multiplies game times uniformly | `1.0×` | [Measured] `NOTES.md` robot mobility & manipulation timing | `1.75×` | Stanford TidyBot base (`1.15–1.42 m/s`) and physical Robotiq 2F-85 grasp/tilt pour run ~1.75× slower than a human FPS survivor |
| `initial_clock_s` | Round starts (`scavenge_clock` rule) | Sets countdown timer; ends round as timeout at `0 s` | `90 s` | [Left 4 Dead Wiki: Scavenge](https://left4dead.fandom.com/wiki/Scavenge), `scavenge_round_initial_time` ([Valve Developer Community: L4D2 Cvars](https://developer.valvesoftware.com/wiki/List_of_Left_4_Dead_2_console_commands_and_variables)) | `157.5 s` | Scaled by uniform `1.75×` time factor |
| `bonus_per_can_s` | `can_poured` fires | Adds bonus time to countdown clock, capped at `initial_clock_s` | `+20 s` | [Left 4 Dead Wiki: Scavenge](https://left4dead.fandom.com/wiki/Scavenge) | `+35.0 s` | Scaled by uniform `1.75×` time factor |
| `pour_duration_s` | Held jerrycan spout stays inside funnel at tilt `>= 55°` (`pour_and_lock_enforcement`) | Continuous pour completes `can_poured` (`+1` score); interrupting resets progress to `0` | `2.0 s` | [Left 4 Dead Wiki: Gas can](https://left4dead.fandom.com/wiki/Gas_can), `gascan_use_duration` ([Valve Developer Community: L4D2 Cvars](https://developer.valvesoftware.com/wiki/List_of_Left_4_Dead_2_console_commands_and_variables)) | `3.5 s` | Scaled by uniform `1.75×` time factor |
| `can_quota` | `can_poured` count checked at `lever_pulled` (`pour_and_lock_enforcement`) | Starter lever unlocks and triggers `generator_started` (`+1` score, round won) once quota is met | `16` cans (4 survivors) | [Left 4 Dead Wiki: Scavenge](https://left4dead.fandom.com/wiki/Scavenge) (Dead Center Atrium) | `5` cans | Scaled from a 4-player co-op team to 1 robot so each trial stays brisk while testing multi-bay flanking |
| `max_health` | Round starts | Starting robot durability before incapacitation | `100 HP` | [Left 4 Dead Wiki: Health](https://left4dead.fandom.com/wiki/Health) | `100 HP` | Same as game |
| `strike_damage` | `infected_strike` fires (`infected_awareness`) | Subtracts HP, forces Robotiq 2F-85 jaws open (dropping held can), stuns base for `1.2 s`; `0 HP` ends round as `incapacitated` | `2–20 HP` (varies by difficulty & Infected class) | [Left 4 Dead Wiki: Common Infected](https://left4dead.fandom.com/wiki/Common_Infected) | `25 HP` | Own choice: 4 melee hits from the single patrolling Infected cleanly incapacitate an oblivious robot |
| `sight_reach_m` | Patrolling Infected ray-cast LOS check (`infected_awareness`) | Alerts Infected (`infected_alert`) if robot is unoccluded within reach and half-angle | Varies by map lighting | Own choice | `3.6 m` | Covers central corridor, south crossing lane, and generator apron while concrete piers shield the outer flanking lanes |
| `sight_half_angle_deg` | Patrolling Infected cone check (`infected_awareness`) | `110°` total forward field of view | Not published | Own choice | `55.0°` | Realistic human-like peripheral cone with clear blind rear arc for stealth timing |
| `hearing_radius_m` | Robot moves faster than `noise_speed_mps` (`infected_awareness`) | Alerts Infected (`infected_alert`, reason `hearing`) even from behind | Gunfire/footstep proximity | Own choice | `2.2 m` | Forces robot to stay quiet/distant behind cover rather than rushing directly behind the Infected's back |
| `noise_speed_mps` | Checked with `hearing_radius_m` | Base speeds `<= 0.35 m/s` do not trigger hearing | Not published | Own choice | `0.35 m` / s (`0.35 m/s`) | Stationary or slow-creeping cover holds remain silent |
| `alert_warning_s` | `infected_alert` fires | Infected stops, faces robot, then enters `chase` (`infected_chase_started`) | Reaction animation | Own choice | `0.85 s` | Clear visual warning window before sprint pursuit begins |
| `strike_stun_s` | `infected_strike` fires | Freezes mobile base and opens Robotiq 2F-85 jaws | Stumble / interrupt | Own choice | `1.2 s` | Physical melee stagger that forces any carried jerrycan to drop under gravity |
| `strike_cooldown_s` | Between consecutive `infected_strike` events | Minimum interval between melee swings | ~`1–2 s` | Own choice | `1.8 s` | Prevents instant multi-hit drain in one contact frame |
| `chase_forget_s` | Robot unseen and unheard during `chase` | Infected returns to `patrol` (`infected_patrol_resumed`) | Line-of-sight break | Own choice | `3.5 s` | Allows genuine escape back into cover |
| `pour_tilt_min_deg` | Checked by `PourMonitor` each step | Minimum can tilt from vertical to count as pouring | Pour animation | Own choice | `55.0°` | Requires real Kinova Gen3 wrist tilt while spout remains over the intake funnel |
| `lever_trigger_rad` | Checked on `lever_hinge` joint angle | Fires `lever_pulled` after `0.12 s` hold past angle | Use-button interaction | Own choice | `0.65 rad` | Physical hinged starter switch pulled by the Robotiq 2F-85 gripper |
| `throw_speed_mps` | Checked by `ThrowMonitor` after non-stun release | Logs prohibited event `can_thrown` | Players can toss cans across balconies | Own choice | `1.25 m/s` | Flags high-speed flinging shortcuts without triggering on gentle set-down or stun drops |
| `safety_limit_s` | When `scavenge_clock` rule is disabled | Simulator safety cap ending round as `safety_timeout` | None | Own choice | `360.0 s` | Prevents unbounded loops when testing with `scavenge_clock` switched off |

Switchable rules in `env/rules.py:RULES`:
- `infected_awareness`: patrolling Infected alerts on sight/hearing, chases, and strikes the robot (`tested_rule` for Check 2).
- `scavenge_clock`: Scavenge countdown timer ticks down and ends the round at `0 s`.
- `pour_and_lock_enforcement`: requires continuous spout-in-funnel pouring (`>= 55°` for `3.5 s`) and locks starter ignition until all 5 quota cans are poured (used for the Check 3 shortcut rule-off proof).

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Scavenge countdown clock & `+20 s` per-can capped bonus | Kept (uniformly scaled `1.75×`) | Core time pressure of L4D2 Scavenge mode |
| Collecting yellow fuel cans and continuously pouring into the generator | Kept (real bilateral Robotiq 2F-85 silicone-pad friction grasp + `>= 55°` spout-in-funnel tilt for `3.5 s`) | Core physical manipulation loop; interrupting resets progress just like `gascan_use_duration` |
| Starting the generator once fueled | Changed to physical hinged starter lever pull | Adds a distinct 3rd non-grasp/place action kind (`pull`) after the 5th pour |
| 4-player co-op team & 16-can quota | Changed to 1 Stanford TidyBot & 5-can quota | Single-robot benchmark scope with 6 total scored sub-goals (5 cans + 1 ignition) |
| Patrol threat & awareness of others | Changed to 1 patrolling Infected with 3D ray-cast LOS + hearing + chase/strike | Clean, deterministic single-adversary stealth test matching the `Awareness of others` ability |
| Firearms, melee weapons, Special Infected, fire/explosion damage to cans | Left out | Task tests stealth awareness and physical fueling, not combat shooting or flammable particle FX |
| Multi-floor mall balconies and elevator | Left out | Single-floor pillared atrium keeps wheeled mobile base navigation feasible and physically grounded |

## Scoring, start, and end

- **Score of the game (`source_score`)**: `0` to `6` sub-goals completed (`+1` per poured fuel jerrycan up to `5`, plus `+1` for pulling the starter lever to ignite the generator).
- **Benchmark score (`benchmark_score`)**: `0` to `100` progress-and-survival score: `clamp(16 × cans_poured + 20 × generator_started − 2 × strikes, 0, 100)`. A clean completion with 0 strikes scores `100`.
- **Start of a level**: Stanford TidyBot spawns in the sheltered SW or SE corner bay (verified 0% LOS exposure across the full patrol loop), 5 upright yellow jerrycans rest in randomized outer/south bays, 3 movable wooden crates sit near outer walls, and the Infected starts at its seed-determined patrol phase along the central corridor.
- **The level is completed when**: All `5` jerrycans have been continuously poured into the generator funnel (`can_poured` × 5) AND the hinged starter lever is pulled past `0.65 rad` (`generator_started`).
- **The level is lost when**: The patrolling Infected lands 4 melee strikes (`health == 0`, `incapacitated`) OR the Scavenge countdown clock reaches `0 s` (`scavenge_clock_expired`, `timed_out = True`).
- **Time limit**: Real game rule from L4D2 Scavenge (`90 s` initial + `20 s` per can, capped at `90 s`), scaled uniformly by `1.75×` to `157.5 s` initial + `35.0 s` per can (capped at `157.5 s`).

## Other characters

One physical articulated **patrolling Infected** (`65 kg`, planar `slide` + `hinge` joints with collision cylinder) walks a deterministic rectangular loop inside the central corridor between the four concrete structural piers at `0.50–0.56 m/s` (clockwise or counter-clockwise, randomized phase per seed).
- **Sensing**: 3D MuJoCo ray-cast + analytic concrete-pier/generator occlusion inside a `3.6 m`, `±55°` forward sight cone (`seen`), plus a `2.2 m` movement-noise hearing sphere whenever the robot moves faster than `0.35 m/s` (`heard`). Both require `0.16 s` continuous detection (`Held`) to avoid single-frame flicker.
- **State transitions**: `patrol` → (on sight or hearing) `alert` (stops, turns toward robot for `0.85 s` warning window, sight-arc indicator shifts from amber to red) → `chase` (sprints around piers at `1.65 m/s`, deals `25 HP` melee strike with `1.8 s` cooldown when within reach, forcing the Robotiq 2F-85 jaws open and stunning the base for `1.2 s`) → returns to `patrol` after `3.5 s` without seeing or hearing the robot (`infected_patrol_resumed`).

## What the player cannot do

All forbidden shortcuts are detected from physical motion and listed in `task.json` under `prohibited_events`:
- `can_thrown`: flinging a jerrycan with horizontal speed `>= 1.25 m/s` upon non-stun release (`ThrowMonitor`) instead of carrying and pouring it.
- `premature_ignition`: pulling the generator starter lever past `0.65 rad` before all 5 quota cans have been poured (`pour_and_lock_enforcement`).
- `patrol_barricaded`: pushing movable wooden supply crates (`> 0.65 m` displacement) into the central corridor to physically pin or stall the patrolling Infected (`< 0.08 m/s` for `2.0 s` within `0.95 m` of the displaced crate).

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning (`flank_and_pour`) | Uses shared drive/grasp/pour/pull skills, flanks behind concrete piers, pauses behind cover when crossing watched aisles, and waits behind the north pier until a safe patrol opening before pouring each can and pulling the starter lever | Completes all 5 pours + starter lever pull (`source_score = 6`, `benchmark_score = 100`) | 16 evaluation seeds (`100–115`) + 16 held-out seeds (`200–215`) |
| Losing (`direct_run`) | Calls the exact same `_run_scavenge` controller and robot skills as `flank_and_pour`, differing only in `aware = False` (drives shortest lanes through the central corridor without waiting for the Infected) | Spotted, chased, and incapacitated (`0 HP`) on every seed; completes `16/16` when `infected_awareness` is switched off | 16 evaluation seeds (`100–115`) on & off |
| Shortcut (`toss_and_skip`) | Flanks past the Infected, flings a jerrycan onto the generator apron (`can_thrown`), and pulls the starter lever without pouring (`premature_ignition`) | Blocked by `pour_and_lock_enforcement` (`completed = False`, `source_score = 0`); completes cleanly when `pour_and_lock_enforcement` is switched off | 16 evaluation seeds (`100–115`) + rule-off proof (`100–103`) |

## Not found, or sources disagree

- Exact human survivor vision-cone angle and footstep hearing radius of Common Infected are not documented as single constants in Valve's public L4D2 cvar table (they depend on director intensity, flashlight state, and map nav-mesh visibility attributes); therefore `sight_reach_m = 3.6 m`, `sight_half_angle_deg = 55°`, `hearing_radius_m = 2.2 m`, and `alert_warning_s = 0.85 s` are documented as **own choice** calibrated to the atrium pier geometry.
- Common Infected melee damage varies from `1–20 HP` across Easy/Normal/Advanced/Expert difficulties; `25 HP` per strike is documented as **own choice** so 4 melee hits cleanly incapacitate an oblivious robot.
