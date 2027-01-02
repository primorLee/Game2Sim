# Rules of Pipe Mania, pipe-mania-flooz

The player lays pipe pieces on a board, taking them one by one from a dispenser that shows the next pieces, and cannot turn them. After a countdown a liquid, the flooz, leaves a fixed start piece and flows through every piece it reaches. The level is passed when the flooz has flowed through at least a minimum number of pieces, and here when it then enters the fixed end piece. It is lost when the flooz spills out of an open end or into an empty cell before that. What makes it hard is to lay the pieces in the order in which the flooz will need them, while it keeps coming.

The sources were found and quoted by a web search of an AI assistant (Codex) on 1 January 2027. Henry Shen has checked them and the task before submission; nothing was checked by playing the game. Sources: [computer manual of Pipe Dream](https://mirrors.apple2.org.za/ftp.apple.asimov.net/documentation/games/misc/Pipe_Dream-Manual.pdf) (M), [MobyGames](https://www.mobygames.com/game/2112/pipe-dream/) (Mo), [Wikipedia](https://en.wikipedia.org/wiki/Pipe_Mania) (Wi), [instructions of the Acorn Electron version](https://www.acornelectron.co.uk/info/electron/empire/Pipe-Mania.html) (A), [NES manual](https://www.world-of-nintendo.com/manuals/nes/pipe_dream.shtml) (N), [a review of the NES version](https://takeontheneslibrary.com/finished/110-pipe-dream/) (R).

## Rules

The names in `code` are the rules of `env/rules.py` that can be switched off, with `--off` of the runner.

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| G1 Dispenser | The level starts | The next pieces wait in a dispenser, and the player takes the one at its front | 5 shown, random order | **source**: M, "next five pipes in the dispenser"; Mo, "The pieces are offered in random order" | All pieces of the level lie in a rack of 10 places, in a row, front at the east end | **own choice**: the seed draws a queue that fits one route, so that every seed can be won. All of it lies on the rack, because a robot cannot take a piece that is not there |
| `queue_order` | A tile is taken from the rack that is not at the front | The level ends as `level_failed` | In the game only the front piece can be played | G1 | Same | The robot can reach every tile, so a rule forbids what the screen of the game makes impossible |
| `no_turning` | A tile is set into a socket turned by more than 20° from how it lay in the rack | The level ends as `level_failed` | | **source**: Wi, "Pieces cannot be rotated or flipped." | 20° | **own choice** of the limit. A tile turned by 90° would be another piece |
| G3 Replacing | A tile is set on a cell that holds an unfilled piece | The game replaces it, with a delay and a penalty | 50 points | **source**: A, "placing a new section on top of it", "short delay", "50 point penalty" | Not played: the tile is recorded as `on_top` and the old one stays | Left out, no plan needs it |
| `filled_locked` | A piece with flooz in it, or the start piece while the flooz runs, is lifted | The flooz spills and the level is lost | | **source**: A, "fills with flooz, you can no longer replace it." | Same | The game makes it impossible, a robot can still lift it, so lifting spills |
| `flooz_countdown` (tested) | The countdown ends | The flooz leaves the start piece | a countdown | **source**: R, "It counts down before the flooz starts flowing." | 25 s | **own choice** of the time, so that the robot can lay two to three tiles before it runs. Off: the flooz waits for the valve button |
| Flow | The flooz fills a piece | It goes on through the other open side into the next cell | | **source**: N, "When it reaches the end of the pipe, the round is over." | 20 s per piece | **own choice** of the time: the robot needs about 15 s for one tile, so it keeps ahead only when it builds from the start |
| Spill | The next cell is empty, off the board, or its piece is not open towards the flooz | The level ends as `flooz_spilled` | | **source**: N, as above. Wi, the round ends, and it is passed when the minimum length was reached | The level is lost when the minimum is not reached and the end piece not entered | Own choice: here the level is passed only by the end piece, so a spill always loses |
| G8 Fast flow | The valve button is pressed | The flooz runs fast, and each piece then gives double points | | **source**: N, "SELECT"; "score double points" | 2 s per piece, double points | **own choice** of the time. The button is the "fast flow" key of the game. Pressing it before the countdown ends starts the flooz at once |
| `minimum_length` | The flooz enters the end piece after fewer than the minimum number of pieces | The level ends as `level_failed` | a minimum for each level | **source**: N, "flooz must flow through a minimum number of pipe pieces"; N, a DIST counter "shows the remaining number of pipe pieces to be filled" | 7 pieces | **own choice** of the number; the first levels of the game were not found |
| `fixed_pieces` | The start piece or the end piece is lifted | The level ends as `level_failed`, with `moved_fixed_piece` in the trace | They cannot be moved in the game | **source**: M, "Start Pieces", and end pieces on some levels | Same | A robot can lift them, so a rule forbids it |
| End piece | The flooz enters the end piece, after the minimum | The level is passed (`reached_end_piece`), 1000 points | 1000 points | **source**: M, "When the flooz enters the end piece, you'll earn a 1000 point bonus." | Same | The NES review says the end piece is optional there (R, "You are not required to finish your pipeline with this piece"); here it is required, as in the computer manual |
| G6 Points per piece | The flooz has filled a piece | Points | 50 up to the minimum, 100 past it | **source**: A, "50 points for each section the flooz flows through until the minimum is reached"; "100 points for each extra section" | Same | |
| G9 Unused pieces | The level is passed with pieces on the board that the flooz did not reach | Points | -100 each | **source**: N, "Unused Piece -100" | Same | |
| Board | | | 10 x 7 cells | **source**: a review of the Apple IIgs version, "10 x 7 grid" ([Computist #76](https://mirrors.apple2.org.za/computist-project.net/Hardcore%20Computist/issue76.pdf#page=4)) | 5 x 5 sockets, 80 mm apart | **own choice**: the robot reaches the whole board from one row of stands |
| Own time limit | 600 s of simulated time pass | The trial ends as a timeout | none | **own choice** | 600 s | Only in case a policy never ends. The flooz ends every round long before |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Board, dispenser, pieces that cannot be turned, the countdown, the flooz, spilling, the minimum length, the end piece, fast flow, the points | Kept | They make the decision |
| The size of the board | Changed: 5 x 5 | Reach of the robot, and time |
| Random pieces | Changed: the seed draws a queue that holds exactly the pieces of one route | So that every seed can be won, and the decision is where each tile goes, not which to throw away |
| Cross pieces, bonus for crossing | Left out | Not needed by the routes here |
| Replacing a piece | Left out (a tile set on another is recorded, nothing else) | No plan needs it |
| Reservoirs, bonus pieces, obstacles, later levels | Left out | One level only |
| The screen of the game | Changed: the numbers come through `hud()` and the tools of `agent/tools.py`, and the video draws them | |

## Scoring, start, and end

- Score of the game: `source_score`, the points of G6 to G9 and the end piece
- Benchmark score: `benchmark_score`, own: one point for each piece of the route that the flooz filled and one for the level, as a share from 0 to 100. The points of the game are kept apart from it
- Start of a level: the start piece stands in column 0 and the end piece in column 4 of the board, in the rows the seed draws. The tiles lie in the rack in queue order. The robot stands south of the bench. The countdown starts at once
- The level is completed when: the flooz enters the end piece after at least 7 pieces
- The level is lost when: the flooz spills, a fixed piece is moved, a tile is taken out of queue order or set in turned, or a filled piece is lifted
- Time limit: 600 s of simulated time, which we added. The game has none, the flooz ends each round

## Other characters

None. The flooz is not a character: it moves by the clock of the rules, one piece per 20 s, or per 2 s after the valve.

## What the player cannot do

Move the fixed start or end piece. With the rule on it ends the level. With `fixed_pieces` off, the trace still has `moved_fixed_piece`, which `task.json` lists under `prohibited_events`.

Take a tile out of queue order (`out_of_queue`), set one in turned (`turned_piece`), or lift a filled one (`lifted_filled_piece`): each ends the level by its rule.

## Plans

| Plan | What it does | Result by the rules | Rounds played |
|---|---|---|---|
| Winning | Takes the tiles in queue order and sets each into the free cell of the route that the flooz reaches first, then presses the valve when the line is complete | The flooz enters the end piece, 1850 to 2000 points | 16 seeds in the simulation, 40 by the rules alone in the tests |
| Losing | The same tiles in the same order, each into the free cell of the route that takes it and lies nearest the end piece | The cell next to the start is still empty when the flooz leaves the start piece at 45 s, and it spills | 16 seeds in the simulation |
| Shortcut | Lifts the end piece and sets it right after the start piece, then presses the valve | The level ends at the lift (`moved_fixed_piece`). With the UR5e, on 5 of 16 seeds the 2F-85 does not lift the end piece, the plan presses the valve all the same, and the flooz spills. With the rule off, it is still too short for the minimum (played with the Panda) | 16 seeds in the simulation, once in the tests with the rule off |

## Not found, or sources disagree

The times of the countdown and of the flow, and the minimum length of the first levels, were not found; they are our own. The sources disagree on whether the end piece must be reached (computer manual: yes, NES review: no); we follow the computer manual. The sources describe several versions of the game (computer, Acorn Electron, NES), and we took each rule from the version that states it.

## Robots

Three robots of different models play this level, each in its own task folder, without the others, with the same rules, seeds, and plans: the Panda in [`pipe-mania-flooz`](../pipe-mania-flooz), the UR5e in [`pipe-mania-flooz-ur5e`](../pipe-mania-flooz-ur5e), and the Gen3 in [`pipe-mania-flooz-gen3`](../pipe-mania-flooz-gen3). No time is scaled for any of them (factor 1). Nothing in the scene changed for them. The column on the base that carries the arm belongs to the robot, see `env/robot.py`: the Panda and the UR5e on 0.30 m, 0.15 m ahead of the middle of the base, and the Gen3 on 0.50 m, 0.37 m ahead of the middle of the base.
