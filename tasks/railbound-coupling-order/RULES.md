# Rules

We read these pages on 1 and 2 January 2027. Nobody on our team has played the game for this task yet.

| Letter | Source | What it says about the rules |
|---|---|---|
| A | [Wikipedia, Railbound](https://en.wikipedia.org/wiki/Railbound) | Track goes onto free cells of a grid, the number of pieces is limited in each level, tracks can fork, and the cars have to reach the locomotive in the order of their numbers |
| B | [Steam, store page](https://store.steampowered.com/app/1967510/Railbound/) | The cars are to be connected to the locomotive, and must not crash |
| C | [Steam, achievements](https://steamcommunity.com/stats/1967510/achievements) | "Almost There: Connected at least 3 cars in the wrong order" |
| D | [App Store, text of the editors](https://apps.apple.com/app/id1636439801) | One can hold a car up by sending it around a loop, so that another one comes first |
| E | [A solver for Railbound, by a player](https://thinhcorner.com/writing/railbound-constraint-solver) | All cars move at the same time, one cell for each tick. They follow the track, two cars never share a cell, and they leave in the order of their numbers |

The page of the makers, afterburn.games, did not let us read it (error 429), and neither did two pages with walkthroughs. So nothing here rests on them.

## Rules

### From the game

| Rule | In the game | Here | Source |
|---|---|---|---|
| Order | The cars reach the locomotive in the order of their numbers | the same: 1, 2, 3 (`coupling_order`) | A, C, E |
| Start | All cars start together and run equally fast | the same. A lever starts them, and each runs at 0.10 m/s | E |
| Way | A car follows the track that lies there, and nobody steers it | the same. It rolls on the pieces, and nothing else guides it | E |
| Number of pieces | Limited in each level | at most 12 on the board when the cars start (`piece_limit`), out of a tray of 16 | A for the limit. The number is our choice |
| Cells | Track goes onto the free cells of a grid. Some cells are taken | 5 columns and 4 rows. The cars stand on 3 cells, and ponds take 1 or 2 | A. The size is our choice |
| Forks | Tracks can join | two kinds of switches, in which a curve joins a straight piece | A |
| Crash | Two cars that run into each other lose the level | the same (`cars_collided`) | B, E |
| No track | A car that runs off the track loses the level | the same (`car_derailed`), and also a car that stands still for 1.5 s (`car_stranded`) | Our choice. We found no page that describes it |

### What we add

| Rule | Number | Reason |
|---|---|---|
| Hands off (`hands_off`). The robot never touches a car, and never pushes one with a thing in its hand. Once the cars run, it touches no track either | touches add up over the whole round, and 0.03 s in all are too many: for each car, and for the track while the cars run. A car also counts as pushed when it is more than 4 mm from its start before the lever is pulled, or when it gains or loses more than 6 mm in the 0.3 s after a touch, all touches added up | In the game, the player only lays track. A hand could carry the cars into the right order, and this is our shortcut |
| No loose piece on the board at the start (`loose_piece`) | a piece counts as laid within 2.5 mm and 4 degrees of its cell | A piece across the track could hold up a car. It is also looked for while the cars run |
| One start | the lever works once | In the game, a player who fails starts the level again. Here, a trial is one round, and nobody may try out a track first |
| The train has to stand | all three cars slower than 0.01 m/s for 0.3 s | The round ends with a train, and not with a bump |
| A limit of time | 240 s | It only stops a round that never ends. A winning round takes about 90 s |

## Kept, changed, left out

- **Kept:** numbered cars that have to arrive in order, a grid, a limited number of pieces, free choice of the track, cars that start together and run equally fast, and crashes.
- **Changed:** a curve is shorter than a straight piece, 63 mm against 80 mm, as on a real track. In the game, each cell takes one tick, so there only the number of cells counts. Here the length counts. This matters: on the 80 boards of the table, the smallest layout whose ways are in order by the number of cells is right in 72 % of the cases. The briefing for a model names both lengths. A round has one start.
- **Added:** the lever, the tray, the rule about hands, and the rule about loose pieces.
- **Left out:** tunnels, gates, switches that a car flips, stations with passengers, and several locomotives.

## Scoring, start, and end

- **Start.** The board holds the three cars, each on a fixed piece of track with a buffer behind it. The engine waits in the station. 16 pieces lie in the tray: straight ones, curves, and both kinds of switches. The hand waits above the table.
- **Score of the game:** 1 if the level is solved, and 0 if not. The game keeps no points.
- **Benchmark score:** 100 points in eight equal parts: for each of the three cars, that the track links it to the engine (`car_linked`), the start (`dispatched`), for each of the three cars, that it stands behind the engine where it belongs (`coupled`), and the train at rest (`train_complete`). Each one counts once, and nothing is taken away. After the first car out of order, no further car counts.
- **The round is won** with `train_complete`.
- **The round is lost** with `wrong_coupling_order`, `cars_collided`, `car_derailed`, `car_stranded`, `too_many_pieces`, `loose_piece`, `car_touched`, `car_pushed`, or `track_touched_while_running`.
- **Timeout** after 240 s of simulated time (`round_too_long`).

## What a seed decides

Where the three cars stand and where they look, which number each one has, the row of the station, the ponds, what lies in the tray, and where. A puzzle is drawn again and again until it passes every test in `env/layout.py`. About one draw in a hundred thousand does. The tests are:

- **The smallest track is wrong.** All layouts with the fewest pieces bring the cars in one clear order, and this is not 1, 2, 3.
- **There is a right one.** It takes at least two pieces more and at least nine in all, and no car comes closer to the next one than 0.9 cells.
- **Luck is rare.** At least 20 layouts link all cars, and at most 8 % of them are right.
- **No habit on a list wins.** `env/habits.py` has one list for each wrong order. See [README.md](README.md#how-far-luck-and-habits-get).

**Who has to go around changes.** On the smallest track the cars arrive as 1, 3, 2, or 2, 1, 3, or 2, 3, 1, or 3, 1, 2, each on a quarter of the seeds. Two seeds can have the same board with another tray, see the known limits in README.md. The fifth wrong order, 3, 2, 1, never comes up, because hardly any board with it passes the other tests.
