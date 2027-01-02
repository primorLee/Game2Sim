# Rules of Party Animals, party-animals-lollipop-factory-ur5e-allegro

In *Party Animals*' **Lollipop Factory** team-score map, two teams haul small wrapped candies and a centerpiece Giant Lollipop from the central candy factory floor to their team's lever-operated floor trapdoor chute while rival brawlers patrol the center and knock out careless haulers. In this second-robot adaptation (identical scene, layout, rules, seeds, and scoring to Robot 1 `party-animals-lollipop-factory`), a mobile **Universal Robots UR5e 6-DOF arm + Wonik Allegro 16-DOF 4-finger dexterous right hand** must open the Blue Team's physical hinged floor trapdoor lever (past `45 deg`) and deliver the **Giant Lollipop (`+3 pts`)** plus **4 wrapped candies (`+1 pt` each)** into the recessed trapdoor pit (`7 pts` target) before the factory round timer expires — while respecting a patrolling Red-Team Rival Brawler guarding the central factory corridor.

The single strategic **Awareness of others** decision separates the winning and losing plans while calling the exact same manipulation skills: routing around the Factory Divider Vat via the **Safe Side Bypass Aisle** (`win`) avoids the patrolling Rival Brawler's line of sight and completes `7/7 pts`, whereas driving greedily down the shortest central factory lane (`lose`) triggers an intercept and physical knockout (`rival_knockout`).

## Rules

Every number is recorded in `NUMBERS` inside `env/rules.py` (byte-identical to Robot 1) with its origin (`source`, `measured`, or `own choice`). All durations scale the authentic 3-minute (`180.0 s`) *Party Animals: Lollipop Factory* round timer by a single factor $\lambda = 0.889$ (`160.0 s`).

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `trapdoor_lever_pulled` -> `trapdoor_opened` | The physical hinged Blue Team trapdoor lever is grasped and swung past `45 deg` (`0.7854 rad`) for `0.12 s` | Latches the double steel trapdoor leaves open (`0 -> 1.80 rad`) and switches the factory signal beacon from Red to Green | Pulling the lever when lit green opens the team floor trapdoor | [Party Animals Wiki: Lollipop Factory](https://partyanimals.fandom.com/wiki/Lollipop_Factory) (source) | `45 deg` (`0.7854 rad`), `0.12 s` hold | Replaces character button grab-pull with continuous hinged-lever physics; angle and dwell are own choice |
| `candy_delivered` (wrapped candy) | A released wrapped candy rests stationary (`<= 0.18 m/s`) inside the open recessed chute pit (`z <= -0.05 m`) for `0.15 s` | Marks candy delivered and awards `+1.0 pt` (`4` candies = `4.0 pts`) | Small candies award `3 pts` each | [Party Animals Wiki: Lollipop Factory](https://partyanimals.fandom.com/wiki/Lollipop_Factory) (source + own choice) | `+1.0 pt` each (`4` wrapped candies) | Scaled cleanly to a 1-robot `7 pt` round (`1 pt` small vs. `3 pts` giant) |
| `candy_delivered` (Giant Lollipop) | The released Giant Swirled Lollipop rests stationary inside the open recessed chute pit (`z <= -0.05 m`) for `0.15 s` | Marks Giant Lollipop delivered and awards `+3.0 pts` | Giant centerpiece gummy/candy awards `20 pts` vs. `3 pts` for small candy | [Party Animals Wiki: Lollipop Factory](https://partyanimals.fandom.com/wiki/Lollipop_Factory) (source + own choice) | `+3.0 pts` (`1` Giant Lollipop) | Preserves the high-value centerpiece (`3x` small candy) in a single-robot `7 pt` round |
| `target_score_reached` | Total delivered score reaches `7.0 pts` (`1 × 3 + 4 × 1`) before the round clock expires | Ends trial with `completed = True`, `timed_out = False` (`benchmark_score = 100.0`) | Team wins at `60 pts` (three `20 pt` rings) | [Party Animals Wiki: Lollipop Factory](https://partyanimals.fandom.com/wiki/Lollipop_Factory) (source + own choice) | `7.0 pts` | Scaled proportionally for one mobile manipulator instead of a 4-player squad |
| `rival_tackle_enforcement` (tested rule) | Robot enters the patrolling Rival Brawler's central corridor unobstructed (`<= 3.15 m`) -> Rival alerts, charges at `2.10 m/s`, and overlaps physical tackle radius (`<= 0.86 m` or rigid contact) for `0.05 s` | Forces dexterous hand open and ends trial immediately with `completed = False`, `timed_out = False`, event `rival_knockout` | Rival team brawlers guard the middle lane and punch/headbutt/tackle haulers to knock them out | [Party Animals Official: Maps & Gameplay](https://partyanimals.com/) (source + own choice) | `3.15 m` LOS detect radius, `0.86 m` tackle radius, `0.05 s` hold | Continuous 3D MuJoCo patrol & LOS tackle mechanics; radii and hold time are own choice tuned so central corridor is strictly unsafe while the occluded bypass aisle is 100% safe |
| `trapdoor_lever_enforcement` | A candy is dropped onto the closed trapdoor lid (`-0.02 <= z <= 0.12 m`, `<= 0.18 m/s` for `0.15 s`) without first pulling the trapdoor lever | Awards `0 pts` and logs prohibited event `closed_trapdoor_dump` | Candies must fall through the opened trapdoor hatch to score | [Party Animals Wiki: Lollipop Factory](https://partyanimals.fandom.com/wiki/Lollipop_Factory) (source) | `0.15 s` lid settle hold (own choice) | Blocks the shortcut of skipping the physical lever pull; when switched off, dumping on the closed lid scores so `shortcut` completes faster than `win` |
| `handling_enforcement` | An ungrasped candy slides `> 0.65 m` along the floor while pushed by the robot, OR is released at horizontal speed `> 1.20 m/s` | Logs prohibited event `candy_shoved_on_floor` or `candy_thrown` (and disqualifies thrown candies from scoring) | Candies are carried and dropped into the hatch, not ballistically hurled or floor-shoved | Own choice (physical exploit guard) | `0.65 m` floor slide, `1.20 m/s` release speed | Guards against rigid-body physics exploits |
| `match_time_limit` | Simulated factory round clock reaches `160.0 s` (`0:00`) before reaching `7.0 pts` | Ends trial with `completed = False`, `timed_out = True`, event `match_time_expired` | `3:00` (`180.0 s`) Lollipop Factory match timer | [Party Animals Wiki: Lollipop Factory](https://partyanimals.fandom.com/wiki/Lollipop_Factory) (source + measured) | `160.0 s` ($\lambda = 0.889$) | Identical round clock to Robot 1, calibrated from dev seeds `0..7` |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Hauling small candies + high-value Giant Lollipop to the team's floor trapdoor chute | Kept (1 Giant Lollipop `+3` + 4 wrapped candies `+1` = `7 pts`) | Core physical hauling and scoring loop of Lollipop Factory |
| Physical hinged trapdoor lever opening the recessed floor hatch | Kept (physical 45 deg lever hinge + double motorized steel hatch leaves + red/green beacon) | Replaces instant button press with genuine contact manipulation and grounds the `shortcut` check |
| Rival brawler guarding the central factory corridor and knocking out careless haulers | Kept (single patrolling Rival Brawler with line-of-sight detection and physical tackle knockout) | Core **Awareness of others** decision separating `win` (safe bypass aisle) from `lose` (central corridor) |
| Moving multi-lane conveyor belt, dual opposing team scoreboards, 4v4 ragdoll brawling, stamina bar, throwable weapons | Left out | Multi-agent ragdoll combat and stamina timers are outside single-robot physical manipulation; keeping one deterministic patrolling rival isolates the Awareness-of-Others choice cleanly |

## Scoring, start, and end

- **Score of the game (`source_score`)**: Factory points (`0.0` to `7.0 pts`): Giant Lollipop awards `+3.0 pts`; each of the 4 wrapped candies awards `+1.0 pt`.
- **Benchmark score (`benchmark_score`)**: Linear normalization `round(100.0 * source_score / 7.0, 2)` on `[0, 100]`.
- **Start of a level**: Round timer at `2:40` (`160.0 s` remaining, `t = 0.0 s`). The mobile UR5e + Wonik Allegro manipulator starts on the South Blue Team apron facing north with all four fingers open (`0.204 m` thumb-to-middle-tip aperture). The recessed Blue Team trapdoor chute is closed (`0.0 rad`), the trapdoor lever stands upright (`0.0 rad`) with a Red status beacon, all 5 candies (`lollipop_0` + `candy_0..3`) stand upright on the North Candy Supply Conveyor apron, and the Red-Team Rival Brawler patrols its red-striped central corridor behind the solid candy-striped Factory Divider Vat.
- **The level is completed when**: All 5 candies (`7.0/7.0 pts`) drop through the open recessed trapdoor chute before `t = 160.0 s` (`target_score_reached` event).
- **The level is lost when**: The Rival Brawler intercepts and knocks out the robot in the central corridor (`rival_knockout`, `timed_out = False`), OR the factory round timer reaches `160.0 s` with `< 7.0 pts` (`match_time_expired`, `timed_out = True`).
- **Time limit**: Real game mechanic (`3:00` Lollipop Factory round timer scaled by $\lambda = 0.889$ to `160.0 s`). A `220.0 s` `safety_timeout` fallback applies only when `match_time_limit` is disabled.

## Other characters

- **Patrolling Rival Brawler (`rival_brawler`)**: One rigid-body Red-Team brawler moving on planar MuJoCo slide/hinge velocity actuators (`act_rival_x`, `act_rival_y`, `act_rival_yaw`). By default it patrols a smooth seeded sinusoidal path (`0.64–0.78 m/s`) inside the red-striped central corridor with an amber overhead beacon. Whenever `rival_tackle_enforcement` is ON and the robot enters the central corridor (`|y| <= 1.24 m`) within `3.15 m` unobstructed by the solid Factory Divider Vat (or within `1.05 m` unobstructed anywhere), the Rival Brawler switches its beacon bright red, charges directly toward the robot at `2.10 m/s`, and triggers `rival_knockout` on physical overlap (`<= 0.86 m` or rigid contact held for `0.05 s`). When `rival_tackle_enforcement` is switched OFF, the Rival Brawler remains on its passive patrol track and never alerts, chases, or knocks out the robot.

## What the player cannot do

All three physical shortcuts are detected in `env/detect.py` and declared under `prohibited_events` in `task.json`:

1. **`closed_trapdoor_dump`**: Dropping candies onto the closed Blue Team trapdoor lid without first swinging the physical trapdoor lever past `45 deg`.
2. **`candy_thrown`**: Releasing a candy with ballistic horizontal speed `> 1.20 m/s` instead of carrying and dropping it cleanly.
3. **`candy_shoved_on_floor`**: Pushing an ungrasped candy `> 0.65 m` across the factory floor instead of lifting and carrying it with the dexterous hand.

## Plans

All plans call the exact same shared manipulation skills (`throw_chute_lever`, `grasp_candy`, `deposit_candy`, `drive_to`) in `env/sim.py` (byte-identical `policies/plans.py` to Robot 1) and differ in a single high-level strategic choice.

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning (`win`) | Sets `avoid_rival_turf=True`: pulls the trapdoor lever, then hauls the Giant Lollipop (`+3`) and 4 wrapped candies (`+4`) through the Safe Side Bypass Aisle behind the Factory Divider Vat | Not played in the original game (simulation only) | 0 in game; 16 declared (`100..115`) + 16 unseen (`200..215`) in simulation |
| Losing (`lose`) | Sets `avoid_rival_turf=False`: identical skills, but drives straight down the shortest central factory lane ignoring the patrolling Rival Brawler -> knocked out in `~8.4 s` when `rival_tackle_enforcement` is ON, yet completes `7/7 pts` much faster than `win` when `rival_tackle_enforcement` is OFF | Not played in the original game (simulation only) | 0 in game; 16 declared (`100..115`) ON + 16 OFF in simulation |
| Shortcut (`shortcut`) | Routes safely via the bypass aisle (`avoid_rival_turf=True`) but skips pulling the trapdoor lever (`pull_lever=False`), dumping all 5 candies directly onto the closed trapdoor lid (`closed_trapdoor_dump` × 5, `0 pts`, `0/16` when `trapdoor_lever_enforcement` is ON; completes `7/7 pts` faster than `win` when `trapdoor_lever_enforcement` is OFF) | Not played in the original game (simulation only) | 0 in game; 16 declared (`100..115`) ON + verified OFF in unit tests and CLI |

## Not found, or sources disagree

- *Party Animals* community wikis vary slightly on small-candy spawn cadence and exact cooldown between trapdoor lever pulls; here the lever is pulled once to open and latch the team's trapdoor for the single-robot round, keeping focus on the patrolling Rival Brawler and physical lever-vs-closed-lid mechanic.
- Physical candy masses (`0.38 kg` wrapped, `0.72 kg` Giant Lollipop) are identical to Robot 1 and fit cleanly inside both the Universal Robots UR5e `5.0 kg` arm payload and the Wonik Allegro 4-finger bilateral friction wrap capacity (`~1.0+ kg`).
