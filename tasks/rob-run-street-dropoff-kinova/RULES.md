# Rules of ROB RUN, rob-run-street-dropoff

ROB RUN is a free multiplayer crime sandbox set in the city of Looty Bay. Players loot shops and banks,
carry the goods to a marked drop-off point to turn them in, and try not to get caught: police patrol the
city, arrest criminals and seize the loot they carry. This part is one street block: a shop counter with
five crates of goods, a drop-off table beside a van, and one police officer walking a patrol loop over the
lane that separates them.

## The robot in this folder

The robot in this folder is the Kinova Gen3 arm with its Robotiq 2F-85 gripper, mounted on the same wheeled base as the Panda. All rules, scene, seeds, score and decisions are the same as in the main folder; no time-scaling constant is used, the trial times only differ by how fast the arm moves. The Gen3 model leaves joints 1, 3, 5 and 7 without joint limits; the IK works in a +-3.0 rad range around zero (a skill detail, not a rule).

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `delivered` | A crate rests in the drop-off bay for 0.5 s and the robot has let go of it, and then the counter bell is pressed (`pressed`) | The crate is handed in; the score rises by one | Loot is turned in at a marked drop-off point | [4Gamers — official FAQ, Q5](https://www.4gamers.com.tw/news/detail/83312/steam-rob-run-410k-concurrent-players-ten-faqs), [ROB RUN Wiki — Looty Bay](https://thegameswiki.com/rob-run/wiki/looty-bay) | 0.5 s settle; the sale is confirmed by the bell press; 5 crates in total | The game has no fixed count for a haul; five crates make a short round; the bell is our counterpart of a sell point's call button |
| `noticed` | The officer keeps the robot in view for `noticed_s` seconds | The attempt is busted and the level ends | Police patrol the city, arrest criminals and seize what they carry | [ROB RUN Wiki — Police](https://thegameswiki.com/rob-run/wiki/police), [ROB RUN Cops Guide](https://howtoplayhub.com/rob-run/police-guide) | 1.0 s, sight cone 4.2 m and 25 degrees half-angle, ray-blocked by the street furniture | The officer is a scripted patrol, not a model of the game's player-police AI; the cone and the delay are our choices |
| `carried_only` | A crate slides more than 0.25 m along a surface while nobody holds it (`pushed_good`), or a held crate is let go with its bottom more than 0.08 m above the table (`dropped_good`) | The crate is spoiled: it does not count when it lands in the bay | Loot is carried in the backpack and handed in; it is not thrown or pushed along the street | [4Gamers — official FAQ, Q5](https://www.4gamers.com.tw/news/detail/83312/steam-rob-run-410k-concurrent-players-ten-faqs), [ROB RUN Wiki — Looty Bay](https://thegameswiki.com/rob-run/wiki/looty-bay) | 0.25 m slide, 0.08 m release height | Physical counterpart of "carried to the drop-off point"; both limits are our choices |
| `safety_cap` | 1200 s of simulated time have passed | The trial ends as timed out, not as a loss under the rules of the game | The game has no such clock | — | 1200 s | Our own safety cap only |
| `opened` (action) | The robot's base pushes the spring-loaded yard gate at x = 9.60 m open past 0.40 rad | Records the opening action; the gate swings shut again by its spring | Marked points and yards have gates; in the game a door or shutter stands between you and the drop-off | [ROB RUN Wiki — Looty Bay](https://thegameswiki.com/rob-run/wiki/looty-bay) | hinge threshold 0.40 rad, spring 4 N·m/rad | Our own counterpart of the game's doors and shutters |
| `pressed` (action) | The robot presses the spring-loaded counter bell on the drop-off table down more than 4 mm with the closed gripper | Records the pressing action; any crate resting in the bay is sold (`delivered`) | Loot is sold at a fence / the $ van / the Sales Center | [robrun-wiki, selling loot](https://robrun-wiki.com/en/guides/sell-loot/) | 4 mm sink, spring 60 N/m | Our own counterpart of the sell interaction |

Other numbers of the task, all our choices unless marked:

- **The robot stands** 0.67 m from the centre of the crate it reaches (the near edge of a table is 0.37 m from the robot's base).
- **The officer walks** along x = 7.0 m between y = -0.6 m and y = 2.2 m at 0.35 m/s, pauses 2.0 s at each end and turns for 0.8 s inside the pause (period 20 s). The seed sets the patrol phase.
- **The officer's eye** is at 1.6 m; the robot is seen if any of three points at 0.45, 0.95 and 1.30 m is inside the cone and a ray reaches it through the scene.
- **The lane** between x = 4.95 m and x = 9.05 m at y = -2.40 m is exposed: standing there with the officer facing it, the robot is seen.
- **The yard gate** is a low swing barrier at x = 9.60 m between y = -1.70 m and y = -2.95 m, 0.39 m high, hinged on a post at its +y end with a closing spring. The robot drives through it, pushing it open to pass between the lane and the drop-off table.
- **The counter bell** stands on the drop-off table front edge at (10.65, -3.10), cap top at 0.334 m; the robot closes its fingers and presses it down after setting a crate down.

## Kept, changed, left out

| In the game | In the task | Kept, changed, or left out | Reason |
|---|---|---|---|
| Loot on a shop's goods table, picked up and carried to a marked drop-off point | A crate is picked from the goods table, carried across the lane and set down in the drop-off bay | Kept | The core goal of the part |
| A haul of loot per round | Five crates per round | Kept | Number may differ; ten or fewer keeps a short round |
| Being caught by the police ends the attempt and loses the loot | Seen for 1 s busts the attempt (`noticed`, `busted`), score stays | Kept | Outcome kept; the mechanism is simplified below |
| Goods carried in a backpack | One crate at a time held in the gripper | Changed | A robot has hands, not an inventory |
| The drop-off point turns loot into cash | The crate rests in the bay 0.5 s and the counter bell is pressed (`delivered`); score = crates sold (0-5) | Changed | Scoring is kept in number; the bell press is our sell interaction |
| Police patrol the streets, watch for crime and arrest criminals | One scripted officer walks a 20 s patrol loop and watches a 25 degree sight cone, 4.2 m | Changed | Combat and player-police are left out |
| Selling at the fence / the $ van / the Sales Center | A pressable counter bell on the drop-off table (`pressed`) | Changed | The fence NPC is left out, the sell interaction stays |
| Doors and shutters in the way | A spring-loaded yard gate at the drop-off that the base pushes open (`opened`) | Changed | Non-combat counterpart of the game's shop doors |
| Robbing the shop, alarms, weapons | Not modelled: the part starts with the loot on the goods table | Left out | Out of scope of one street block |
| Vehicles, other players, base building, the wipe cycle, escaping over the bridge | Not modelled | Left out | Out of scope of one street block |

## Scoring, start, and end

- **Score of the game:** money from loot turned in at drop-off points; here the score is the number of crates handed in (0 to 5).
- **Benchmark score:** none; the source score is used.
- **Start of a level:** five crates stand on five of the six slots of the goods table; the robot starts at (2.55, -2.40), facing +x; the officer starts at the patrol phase of the seed.
- **The level is completed** when all five crates rest in the drop-off bay and were carried there (`delivered` ×5, `completed`).
- **The level is lost** when the officer keeps the robot in view for 1.0 s (`noticed`, `busted`), if the `noticed` rule is on.
- **Time limit:** none from the game; a 1200 s safety cap of our own ends a trial that has not finished.

## Other characters

The officer: a mocap figure walking the patrol above. It sees the robot when a point of the robot is within
4.2 m, within 25 degrees of its facing direction and a ray through the scene's collision geometry (tables, van,
lamp posts, walls) is not blocked. After 1.0 s of continuous sight `noticed` fires. The turn at each end passes
through the +x direction, so the cone never sweeps across the lane while the officer turns.

## What the player cannot do

- push, slide or throw a crate along the ground (`pushed_good`);
- drop a crate into the bay from above the table (`dropped_good`);
- walk through walls or tables (physics).

Both prohibited events are listed in `task.json` under `prohibited_events`. A crate spoiled by either is
`rejected` if it later rests in the bay, unless the `carried_only` rule is off.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning (`win`) | Drives to each crate, grasps it, backs off, waits at x = 4.95 m until the officer has turned and walks up (+y), crosses the lane, sets the crate down, returns the same way | All five crates handed in | 16 (seeds 100–115) |
| Losing (`lose`) | Same skills and route, but starts crossing as soon as the officer begins to walk down (-y) toward the lane | Noticed and busted at the first crossing | 16 |
| Losing, rule off | The same losing plan with `noticed` switched off | All five crates handed in, with `noticed` events in the trace | 16 |
| Shortcut (`shortcut`) | Same route, but lets each crate fall 0.20 m into the bay instead of setting it down | Every crate is `dropped_good` and `rejected`; no crate counts | 16 |

## Not found, or sources disagree

- Sources are secondary: the [4Gamers article](https://www.4gamers.com.tw/news/detail/83312/steam-rob-run-410k-concurrent-players-ten-faqs) quoting the official FAQ, a [wiki page citing the help center](https://robrun-wiki.com/en/guides/sell-loot/) on where loot is sold, a [review](https://www.gameres.com/901203772.html) and a [news article](https://news.17173.com/content/11232026/100459806.shtml). We did not play the game itself: ROB RUN is not installed on the machine that built this task (the Steam library is empty), so the rules were checked against the written sources only.
- What the quoted official FAQ and help center wording does confirm: stolen goods cannot be sold to normal shops and must be taken to fixed places marked on the map (a fence, a van marked with a $, or the district's Sales Center), which matches our drop-off table beside a van; police arrest criminals and seize their backpacks, with a reward in proportion to the confiscated value, which matches `noticed` → `busted`; a criminal who is caught or dies loses the backpack, which matches our crates being lost on a bust.
- What the written sources do not document, and is therefore our own choice: the exact arrest range, the police's field of view, the time to notice, the patrol route and speed, the carry limit (one crate at a time), the crate count, the slide and release-height limits of `carried_only`, and the safety cap. All are marked as own choices in the tables above.
