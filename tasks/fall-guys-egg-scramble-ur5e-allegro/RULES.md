# Rules of Fall Guys, fall-guys-egg-scramble-ur5e-allegro

This folder runs the **exact same level, arena, procedural seeds, Rival Red Raider, rules, scoring, and policies** as [`tasks/fall-guys-egg-scramble`](../fall-guys-egg-scramble), swapping only the Blue robot from a wheeled Franka Emika Panda + parallel-jaw gripper to a wheeled **Universal Robots UR5e 6-DOF arm + Wonik Allegro 16-DOF 4-finger dexterous hand**.

In *Fall Guys: Egg Scramble*, competing teams race inside a bright game-show arena for two minutes to gather regular 1-point White Eggs and rare 5-point Golden Eggs from the central pit into their recessed team nest. What makes the round hard is **awareness of others**: an autonomous physical Rival Red Raider robot competes in real time for the exact same eggs, prioritizing high-value 5-point Golden Eggs and causing carrier bump-drop fumbles on contact. The round ends either early when all 9 arena eggs have settled inside the nests and the Blue Team locks its score buzzer, or when the official 2-minute (`120 s`) round timer expires; Blue qualifies if and only if `blue_score > red_score`.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `white_egg_points` | A regular white egg is released and rests stationary (`<= 0.22 m/s` for `0.16 s`) inside the recessed Blue or Red team nest basin (`egg_scored_blue` / `egg_scored_red`) | Awards `+1` point to that team's nest tally | `1` pt | **source**: [Fall Guys Wiki — Egg Scramble](https://fallguysultimateknockout.fandom.com/wiki/Egg_Scramble) | `1` pt | Identical to the game |
| `golden_egg_points` | A golden egg is released and rests stationary inside the recessed Blue or Red team nest basin (`egg_scored_blue` / `egg_scored_red`) | Awards `+5` points to that team's nest tally | `5` pts | **source**: [Fall Guys Wiki — Egg Scramble](https://fallguysultimateknockout.fandom.com/wiki/Egg_Scramble), [IGN Egg Scramble Guide](https://www.ign.com/wikis/fall-guys-ultimate-knockout/Egg_Scramble) | `5` pts | Identical to the game |
| `white_eggs_total` | Arena setup at `t = 0` | Spawns regular 1-point white eggs in the central pit | `43` eggs | **source**: [Fall Guys Wiki — Egg Scramble](https://fallguysultimateknockout.fandom.com/wiki/Egg_Scramble) | `7` eggs | **own choice**: scaled for a single wheeled manipulator within the official 120 s clock while guaranteeing `>= 5` scored egg sub-goals per winning trial |
| `golden_eggs_total` | Arena setup at `t = 0` | Spawns gleaming 5-point golden eggs in opposite pit wings (`>= 2.20 m` apart) | `3` eggs | **source**: [Fall Guys Wiki — Egg Scramble](https://fallguysultimateknockout.fandom.com/wiki/Egg_Scramble) | `2` eggs | **own choice**: scaled so 2 golden eggs (`10 pts`) strictly outweigh all 7 white eggs (`7 pts`), making Rival Golden-Egg awareness strictly decisive |
| `match_time_limit` | Simulated round clock reaches `match_duration_s` (`tick`) | Ends round (`over=True`, `timed_out=True`, `completed=(blue_score > red_score)`, event `match_time_expired`) | `120.0` s (`2:00`) | **source**: [Fall Guys Wiki — Egg Scramble](https://fallguysultimateknockout.fandom.com/wiki/Egg_Scramble) | `120.0` s (`\lambda = 1.00`) | Identical to the game (unscaled `2:00` match clock) |
| `rival_raider` | Autonomous physical Rival Red Raider operates in the arena (`rival_raider` ON) | Rival steers toward uncollected eggs (prioritizing 5-pt Golden Eggs), hugs/lifts/carries them by pure MuJoCo contact into the Red Nest (`egg_scored_red`), and triggers a `0.65 s` carrier stagger fumble (`rival_bump_drop`) on robot-to-robot contact while carrying | Multi-player opposing squads + grab/bump knock-loose | **source**: [IGN Egg Scramble Guide](https://www.ign.com/wikis/fall-guys-ultimate-knockout/Egg_Scramble) | `1` physical Rival wheeled bot (`0.36 m/s` free, `0.35 m/s` loaded, `0.65 s` bump-drop stagger) | **own choice**: distilled to one autonomous physical Rival robot for clean single-robot head-to-head awareness testing; switchable off for Check 2 |
| `nest_buzzer_lock` | All 9 arena eggs have settled inside nests and the robot physically depresses the spring-loaded Blue Nest Score-Lock Buzzer `>= 28 mm` for `0.08 s` (`nest_buzzer_pressed`) | Ends the round cleanly before 120 s (`timed_out=False`, `round_qualified` if `blue_score > red_score` else `eliminated_outscored`) | Wait out remaining 2:00 timer | **own choice** | `0.028` m depth, `0.08` s hold | **own choice**: adds a physical buzzer-press action and cleanly concludes rounds once all eggs are nested |
| `egg_thrown` | An egg is voluntarily released outside the Blue Nest deposit perimeter (`x > -2.62 m`) with horizontal speed `>= 0.90 m/s` (`egg_thrown`) | Logs prohibited event `egg_thrown` and disqualifies that egg from scoring in Blue Nest (`egg_throw_rejected`, `0` pts) | Dive-throw physics exploit | **own choice** | `0.90` m/s, `x > -2.62` m | **own choice**: blocks ballistic fling shortcuts from outside the nest perimeter while leaving normal rim-over placement (`x = -3.04 m`, `< 0.15 m/s`) untouched |
| `egg_shoved_on_floor` | An ungrasped egg slides `>= 0.65 m` along the floor while touched by the robot (`egg_shoved_on_floor`) | Logs prohibited event `egg_shoved_on_floor` | Pushing eggs with body | **own choice** | `0.65` m cumulative floor slide | **own choice**: ensures eggs are genuinely grasped and carried by bilateral 4-finger Allegro contact rather than plowed across the floor |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Regular White Eggs (`1 pt`) vs Golden Eggs (`5 pts`) | Kept | Exact 1:5 point ratio from *Fall Guys: Egg Scramble* |
| Official 2-minute (`120 s`) match timer | Kept | Unscaled (`\lambda = 1.00`) |
| Recessed team nests with raised front perimeter rim & stepped tiers | Kept | Forces real vertical lift-and-reach placement over the `0.135 m` rim |
| Competing opponent targeting Golden Eggs + carrier bump-drop | Changed | Distilled from 2 opposing human squads (3 teams) to 1 autonomous physical Rival Red Raider (2 teams head-to-head) so the awareness decision is deterministic and repeatable |
| Egg pool size (`43` white + `3` gold -> `7` white + `2` gold) | Changed | Fits one wheeled UR5e + Allegro manipulator inside 120 s while guaranteeing `>= 5` scored egg deposits per win and preserving `2 * 5 > 7 * 1` |
| Blue Nest Score-Lock Buzzer (`nest_buzzer_pressed`) | Changed (added) | Adds a physical `pressing` action and closes settled rounds cleanly |
| Stealing eggs already settled inside an opponent's recessed nest | Left out | Nests lock settled eggs to keep scoring monotonic and prevent infinite tug-of-war loops |
| Jumping, diving, 30-bean crowd physics, and grab-holding other players | Left out | Wheeled UR5e + Allegro rover has no legs or dive actuator; replaced with pure-contact driving/avoiding, 4-finger dexterous pinching, rim-over placement, and buzzer pressing |

## Scoring, start, and end

- **Score of the game**: `blue_score` (`0` to `17` pts: `1` pt per settled White Egg, `5` pts per settled Golden Egg in Blue Nest).
- **Benchmark score**: `round(100.0 * blue_score / 17.0, 2)` (`0.0` to `100.0`).
- **Start of a level**: Identical procedural layouts to `fall-guys-egg-scramble` for every seed — Blue UR5e + Allegro rover starts on the West side facing the central pit (`x in [-2.22, -1.96]`, `y in [-0.42, 0.42]`); Rival Red Raider starts on the East side facing West (`x in [2.04, 2.30]`, `y in [-0.42, 0.42]`); 2 Golden Eggs spawn in opposite North/South pit wings (`>= 2.20 m` apart) and 7 White Eggs spawn across the central pit (`>= 0.58 m` minimum pairwise spacing); 2 foam bumper pylons spawn in the far North/South wings.
- **The level is completed when**: All 9 arena eggs have settled and the Blue Nest buzzer is pressed with `blue_score > red_score` (`round_qualified`, `timed_out=False`), OR the `120 s` timer expires with `blue_score > red_score` (`match_time_expired`, `timed_out=True`).
- **The level is lost when**: All 9 eggs settle and the buzzer is pressed with `blue_score <= red_score` (`eliminated_outscored`, `timed_out=False`), OR the `120 s` timer expires with `blue_score <= red_score` (`match_time_expired`, `timed_out=True`). Ties count as elimination (`completed = (blue_score > red_score)`).
- **Time limit**: `120.0 s` — taken directly from *Fall Guys: Egg Scramble* (`2:00`, `\lambda = 1.00`). If `match_time_limit` is switched off, a `180.0 s` safety ceiling applies.

## Other characters

- **Rival Red Raider (`rival_raider`)**: Identical `32 kg` crimson wheeled robot with real MuJoCo telescoping reach (`0..0.44 m`), vertical lift (`0..0.30 m`), and twin high-friction padded hugging arms (`0.068..0.158 m` span with front retaining hooks). Operates 100% through real MuJoCo contact physics (zero welds/gluing):
  - **Sensing**: Scans all uncollected pit eggs at `idle_scan` and selects the closest **Golden Egg (`5 pts`)** whenever any Golden Egg remains loose on the pit floor, falling back to the closest White Egg (`1 pt`).
  - **Speed**: `0.36 m/s` unloaded, `0.35 m/s` carrying an egg, `1.50 rad/s` yaw rate, navigating via A* around non-target pit eggs.
  - **State transitions**: `idle_scan -> approach_pre -> dock_egg -> hug_and_lift -> carry_to_red -> extend_and_drop -> back_out -> idle_scan`.
  - **Bump-drop**: Any sustained physical contact (`>= 0.02 s`) between Rival and Blue while Blue carries an egg triggers `rival_bump_drop` (`0.65 s` hand-release stagger, `1.6 s` cooldown).
  - **When `rival_raider` is switched off**: Rival stays motionless at its East start bay, scores `0` points, and bump-drop is disabled.

## What the player cannot do

- **`egg_thrown`** (listed in `task.json` under `prohibited_events`): Launching or flinging an egg ballistically into the Blue Nest from outside the nest deposit perimeter (`x > -2.62 m`, horizontal speed `>= 0.90 m/s`). Thrown eggs are flagged and disqualified (`0` pts).
- **`egg_shoved_on_floor`** (listed in `task.json` under `prohibited_events`): Plowing or bowling an ungrasped egg `>= 0.65 m` across the pit floor instead of grasping and lifting it cleanly with bilateral Allegro finger-thumb contact.

## Plans

All plans are byte-for-byte identical to `fall-guys-egg-scramble` (`policies/plans.py`), executing the shared control loop (`_egg_scramble_loop`) and identical physical skills (`drive_to`, `grasp_egg`, `deposit_egg`, `press_nest_buzzer`).

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning (`counter_rival_scramble`) | Reads Rival Red Raider's visible position, contests 5-pt Golden Eggs first while routing/yielding around Rival, then sweeps uncontested White Eggs and presses the Blue Nest buzzer | Qualifies cleanly (`10–15 pts`, `5–6` Blue eggs vs Rival `2–7 pts`) | 16 declared + 16 unseen |
| Losing (`ignore_rival_scramble`) | Identical skills, differs ONLY by ignoring Rival — naively collects nearest 1-pt White Eggs first without Rival avoidance while Rival sweeps both 5-pt Golden Eggs | Eliminated (`5–7 pts` vs Rival `10–12 pts`, `0/16`); wins `16/16` (`17 pts`) when `rival_raider` is off | 16 + 16 rule-off |
| Shortcut (`fling_eggs_into_nest`) | Grasps eggs normally, then uses a running base surge + planar UR5e overhand catapult whip from `x = -1.92 m` to fling eggs ballistically over the Blue Nest rim | Blocked by `egg_thrown` (`0/16`, `0 pts`); wins with high score (`14 pts`, `~70 s`) when `egg_thrown` is switched off | 16 + rule-off verification |
| Idle (`nothing`) | Stands completely still until the `120 s` match clock expires | Eliminated on timeout (`0 pts`, `timed_out=True`) | Verification |

## Not found, or sources disagree

- Exact official egg mass and friction coefficients are not published by Mediatonic; scaled egg masses (`0.35 kg` white, `0.50 kg` gold) and contact friction are documented as **own choice** well inside the real Universal Robots UR5e (`5.0 kg`) and Wonik Allegro Hand (`1.5–3.0 kg`) payload limits.
- Some community wikis list 42 vs 43 regular eggs in the 3-team *Fall Guys* round (totaling 45–46 eggs including 3 golden eggs); we cite the Fall Guys Wiki figure (`43` white + `3` gold) and explicitly scale to `7` white + `2` gold for single-robot play.
