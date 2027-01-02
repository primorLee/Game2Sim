# Rules

We read these pages on 1 and 2 January 2027, and looked at pictures of the game. We found a video of the level (I), but YouTube asked us to sign in, so we could not play it, and saw only the still pictures that YouTube shows of it. ChenYX24 has played the game. For this task, the rules were taken from these pages, not from memory: an AI assistant read them.

| Letter | Source | What it says about the rules |
|---|---|---|
| A | [Wikipedia, Railbound](https://en.wikipedia.org/wiki/Railbound) | Track goes onto free cells of a grid, the number of pieces is limited in each level, tracks can fork, and the cars have to reach the locomotive in the order of their numbers |
| B | [Steam, store page](https://store.steampowered.com/app/1967510/Railbound/) | The cars are to be connected to the locomotive, and must not crash |
| C | [Steam, achievements](https://steamcommunity.com/stats/1967510/achievements) | "Almost There: Connected at least 3 cars in the wrong order" |
| D | [App Store, text of the editors](https://apps.apple.com/app/id1636439801) | One can hold a car up by sending it around a loop, so that another one comes first |
| E | [A solver for Railbound, by a player](https://thinhcorner.com/writing/railbound-constraint-solver) | All cars move at the same time, one cell for each tick. They follow the track, two cars never share a cell, and they leave in the order of their numbers |
| F | [gameplay.tips, a guide to all levels](https://gameplay.tips/guides/railbound-full-walkthrough.html), and its [picture of level 1-13A](https://gameplay.tips/wp-content/uploads/2022/09/1-13A.jpg) | The solved level with everything on the screen: the grid, the three cars, the track, the name of the level, the number of pieces that are left, and the keys |
| G | [The data of level 1-13A](https://github.com/Th1nhNg0/railbound_cp) for the solver of E | The size of the grid, the cells and headings of the cars, the way out, and 14 pieces at most |
| H | [steamah.com, a guide to all levels](https://steamah.com/railbound-complete-walkthrough-guide-for-all-level/) | The same solution of level 1-13A |
| I | [A video of level 1-13A](https://www.youtube.com/watch?v=vf7_fExqpQM), by Random Puzzles. We saw still pictures of it, and not the video itself | The same board and 14 pieces at most, another solution, and the train that drives off in the order 1, 2, 3 |

The page of the makers, afterburn.games, did not let us read it (error 429). So nothing here rests on it. No picture of the game is in this folder.

## Rules

### From the game

| Rule | In the game | Here | Source |
|---|---|---|---|
| Order | The cars reach the locomotive in the order of their numbers | the same: 1, 2, 3 (`coupling_order`) | A, C, E |
| Start | All cars start together and run equally fast | the same. A lever starts them, and each runs at 0.10 m/s | E |
| Way | A car follows the track that lies there, and nobody steers it | the same. It rolls on the pieces, and nothing else guides it | E |
| Number of pieces | Limited in each level, 14 in level 1-13A | at most 14 on the board of level 1-13A when the cars start, and 12 on the others (`piece_limit`), out of a tray of 16 | A and G. The 12 is our choice |
| Cells | Track goes onto the free cells of a grid. Some cells are taken | 5 columns and 6 rows in level 1-13A, and 5 columns and 4 rows on the others. The cars stand on 3 cells. Ponds take 1 or 2 on the others | A, F, G. The size of the others is our choice |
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
| A limit of time | 240 s | It only stops a round that never ends. A winning round on seed 113 takes 122 to 160 s, which depends on the robot |

**This robot takes 1.3 times as long.** Every time in its skills is multiplied by 1.3, because the joints of the Gen3 turn more slowly than those of the other two arms. The cars, the detectors, and the limit of 240 s are the same as for them. So the limit was not loosened for it, and it has less time to spare. Its round begins with a drive of about 4 s to the table.

## Kept, changed, left out

The level is **1-13A** of the game. It is seed 113 here, the first one of every table. We read it from a picture of the solved level in two guides (F, H) and from the data of a solver (G), and compared both cell by cell. There is [a video of this level](https://www.youtube.com/watch?v=vf7_fExqpQM) (I). We could not play it, so no line names a second of it. Its still pictures show the same grid, the same cells and headings of the cars, the same way out, and 11 pieces left after the third one was laid, which makes 14. Two other videos with this name show the demo of the game, where 1-13A was another board.

| | In level 1-13A | Here | Source |
|---|---|---|---|
| **Kept** | The grid has 5 columns and 6 rows | the same | F, G |
| **Kept** | Car 1 stands at the left edge in the second row, car 2 at the right edge in the second row and looks at it, car 3 at the left edge in the sixth row | the same cells and headings. The whole board is turned, so that the sixth row lies nearest to the robot | F, G |
| **Kept** | The engine waits outside the grid, at the right end of the sixth row, behind one piece of track that lies there from the start | the same, in darker wood | F, G |
| **Kept** | At most 14 pieces | the same (`piece_limit`) | G. The picture shows that 0 are left |
| **Kept** | Nothing else stands in the way on the grid | the same | F, G |
| **Kept** | The solution in the guides: 14 pieces, and two of them are switches in which the ways of the cars join | our winning plan finds the same 14 pieces by itself, cell by cell. The video solves the level with another 14 pieces, see the line about the tray | F, H, I |
| **Kept** | The screen shows the name of the level and how many pieces are left | both are on our videos, and also the order that is asked for | F |
| **Kept** | The track is laid first, then everything starts at once, and nobody steers any more | the same | E, F |
| **Kept** | The cars have to arrive as 1, 2, 3, and a crash or a wrong order loses the level | the same | A, B, C |
| **Changed** | Each piece of track takes one tick, straight or curved | the length counts: a curve is 63 mm, a straight piece 80 mm, as on a real track | E |
| **Changed** | The player has 14 pieces of any shape, and the shape follows from where they are drawn | a tray with 16 wooden pieces: 5 straight ones, 7 curves, and 4 switches. The solution of the guides needs 5, 7, and 2. The one in the video needs 7, 5, and 2, so it cannot be laid here. Of the four right layouts with 14 pieces, our tray allows three | F |
| **Changed** | A click lays a piece, and another one rubs it out | the robot takes a piece out of the tray, turns it, and lays it into the cell | F |
| **Changed** | The space bar starts the cars | a lever does | F |
| **Changed** | A solved train drives off | the engine stands still, and the round is won when all three cars rest behind it | F shows the way out. The rest is our choice |
| **Changed** | Undo, and as many new tries as one likes | one start for each round. Pieces may still be moved before it | F |
| **Added** | No hand can touch a car | the rule `hands_off`, because a robot could carry the cars | |
| **Added** | A piece is always in its cell | the rule about loose pieces | |
| **Added** | No clock is on the screen | a round ends after 240 s | F |
| **Left out** | The forest, the river, and the buttons for the menu | a room with a table. Its top is only 40 cm above the floor, so that a robot on wheels can park with its front below it. This is our choice for all three robots | F |
| **Left out** | Both switches of the solution carry a white double arrow. We take it for a sign that a player can set them | a switch here only joins two tracks. In the solution, every car comes from an end where the tracks join, so nothing has to be set | F. What the arrow does is our guess |
| **Left out** | Other levels have tunnels, gates, switches that a car flips, and stations | none of them is in level 1-13A | A |

The other seeds are not levels of the game. They are drawn at random after the same rules, on a board of 5 columns and 4 rows with one or two ponds, and with at most 12 pieces.

**The length matters.** On the boards that are drawn at random, the smallest layout whose ways are in order by the number of cells is right in 72 % of the cases. The briefing for a model names both lengths.

## Scoring, start, and end

- **Start.** The board holds the three cars, each on a fixed piece of track with a buffer behind it. The engine waits in the station. 16 pieces lie in the tray: straight ones, curves, and both kinds of switches. The hand waits above the table.
- **Score of the game:** 1 if the level is solved, and 0 if not. The game keeps no points.
- **Benchmark score:** 100 points in eight equal parts: for each of the three cars, that the track links it to the engine (`car_linked`), the start (`dispatched`), for each of the three cars, that it stands behind the engine where it belongs (`coupled`), and the train at rest (`train_complete`). Each one counts once, and nothing is taken away. After the first car out of order, no further car counts.
- **The round is won** with `train_complete`.
- **The round is lost** with `wrong_coupling_order`, `cars_collided`, `car_derailed`, `car_stranded`, `too_many_pieces`, `loose_piece`, `car_touched`, `car_pushed`, or `track_touched_while_running`.
- **Timeout** after 240 s of simulated time (`round_too_long`).
- **The robot failed** (`robot_failed`): a movement took more than four times as long as it should, because the arm could not get there. This is no rule of the game. Such a trial is not won, it stays in the count, and the results name it apart.

## What a seed decides

Seed 113 is level 1-13A, and only what lies where in the tray is drawn. For every other seed: where the three cars stand and where they look, which number each one has, the row of the station, the ponds, what lies in the tray, and where. A puzzle is drawn again and again until it passes every test in `env/layout.py`. About one draw in a hundred thousand does. The tests are:

- **The smallest track is wrong.** All layouts with the fewest pieces bring the cars in one clear order, and this is not 1, 2, 3.
- **There is a right one.** It takes at least two pieces more and at least nine in all, and no car comes closer to the next one than 0.9 cells.
- **Luck is rare.** At least 20 layouts link all cars, and at most 8 % of them are right.
- **No habit on a list wins.** `env/habits.py` has one list for each wrong order. See [README.md](README.md#how-far-luck-and-habits-get).

Level 1-13A passes most of this by itself. With our tray, 534 layouts link all cars, and 3 of them are right, which is 0.6 %. The smallest one takes 10 pieces and is wrong, and the smallest right one takes 14, which is all that the level gives. Its smallest layouts come in more than one wrong order. We do not ask it for the last test, because it is the board of the game and we change nothing on it.

**Who has to go around changes.** On the smallest track the cars arrive as 1, 3, 2, or 2, 1, 3, or 2, 3, 1, or 3, 1, 2, each on a quarter of the seeds. Two seeds can have the same board with another tray, see the known limits in README.md. The fifth wrong order, 3, 2, 1, never comes up, because hardly any board with it passes the other tests.
