# Rules of Tetris, tetris-hold-the-i-piece-gen3

Pieces of four blocks go into a well of ten columns. A full row vanishes, and more rows at once give more points for each. In this part, a stack already lies in the well with one column open, five pieces come in a fixed order, and the long I piece comes third. Played at once it clears some rows for a few points. Kept in the hold place until the other pieces lie, it clears four rows together. The round ends when the goal of 800 points is reached, when all five pieces are locked, when a piece is played out of turn, or when the clock runs out.

The sources were found and quoted by a web search of an AI assistant (Codex) on 1 January 2027. Henry Shen has checked them and the task before submission; nothing was checked by playing the game.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `lines_at_once` (tested) | One, two, three, or four rows are full after a piece locks | The score grows | 100, 300, 500, 800, times the level | **source**: [Scoring](https://tetris.wiki/Scoring), "100 × level", "300 × level", "500 × level", "800 × level" | 100, 300, 500, 800 | Same, at level 1 |
| `lines_at_once` off | The same | Every row gives the same | none | **own choice** | 200 per row | A quarter of a Tetris, so that the same four rows are worth the goal in any order |
| Well | | | 10 columns | **source**: [Gameplay overview](https://tetris.wiki/Gameplay_overview), "ten spaces across" | 10 columns, 8 rows | Nothing in this round is higher than the fourth row, so the upper rows of the game are left out |
| Clearing | A row is full | It vanishes, and the blocks above move down by as many rows | | **source**: [Gameplay overview](https://tetris.wiki/Gameplay_overview), "those full rows will clear", "Remaining blocks above will move down by the same number of lines cleared below them" | Same | |
| Shapes | | | 7 pieces of 4 blocks | **source**: [Tetromino](https://tetris.wiki/Tetromino), "The seven one-sided tetrominoes are I, O, T, S, Z, J, and L." | Same | |
| Four rows at once | The I piece stands upright in a column that is open for four rows | Four rows clear | | **source**: [Line clear](https://tetris.wiki/Line_clear), "In most games, this can only be done with a vertical I-Tetromino." | Same | |
| `queue_order` | A piece is laid into the well or on the hold plate | Allowed for the front of the queue and, in the well, for the piece in hold. Any other piece ends the round | In the game no other piece can be moved at all | **source** for the queue: [Random Generator](https://tetris.wiki/Random_Generator), "The resulting sequence of seven tetrominoes is added to the queue" | The round ends | The robot can reach every piece on the rack, so a rule has to forbid what the screen of the game makes impossible |
| Five different pieces | The round starts | Five pieces are dealt | A bag holds each of the 7 pieces once | **source**: [Random Generator](https://tetris.wiki/Random_Generator) | 5 of the 7, none twice | **own choice** of five, so that a round lasts about three minutes. The order is drawn with the I piece third |
| Hold | The piece to play lies on the hold plate | It is kept for later, and the next piece is the one to play | | **source**: [Tetris Guideline](https://tetris.wiki/Tetris_Guideline), "store the active piece in the hold queue for later use." | Same | |
| Hold once | Hold was used since the last piece locked | It is refused until a piece locks | | **source**: [Tetris Guideline](https://tetris.wiki/Tetris_Guideline), "Hold cannot be used again until the piece locks down." | Same | |
| Taking from hold | The piece in hold is laid into the well, after another piece has locked since it went there | It locks like any other | The piece to play takes its place in hold: "move the tetromino that was in the hold space to the top of the playfield." ([Hold piece](https://tetris.wiki/Hold_piece)) | **source** | The piece to play stays at the front of the rack, and a second piece cannot be held while the plate is taken | One hand cannot swap two pieces. Every order that this allows is also possible in the game, but not the other way round. In the winning plan the queue is empty by then, and we let the last piece come out of hold without a swap (**own choice**) |
| Lock down | A piece lies flat and square in free cells, let go of and at rest | It locks after a delay | "immediately, or after a short delay" | **source**: [Drop](https://tetris.wiki/Drop) | 0.5 s | **own choice** of 0.5 s |
| Gravity | A piece is laid into the well | It locks only where it could have dropped straight down and has support. Anywhere else it is refused and can be taken out again | Pieces fall | **own choice** | | The well lies flat on a table, so this stands in for falling |
| Fit | | A block counts for a cell within 6 mm and 6 degrees, and the piece has to lie within 5 mm of flat on the well (`env/detect.py`) | | **own choice** | 6 mm, 6°, 5 mm | The blocks are 36 mm in cells of 40 mm, so a piece that lies between its neighbours always fits |
| Goal | The score reaches the goal | The round is completed | | **own choice** | 800 points | One Tetris |
| `round_clock` | The clock runs out | The round ends as a timeout | | **own choice** | 600 s | About three times what the winning plan needs, so that the clock does not decide |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Ten columns, seven shapes, full rows clear, points for rows at once, the queue, the hold | Kept | They make the decision |
| Turning a piece | Kept, the wrist of the robot turns it | |
| Falling pieces, speed, levels | Left out | The well lies flat. The part is about planning, and not about reaction |
| Points for soft and hard drops, T-spins, combos, back-to-back | Left out | Nothing falls, and none of them changes which plan wins. Combo points of 50 per step, a number from the assistant's memory and not from a source, would add at most 150 to a losing plan that clears rows with three pieces in a row, which has 500 |
| Ghost piece | Left out | |
| Losing by filling the well | Left out | It cannot occur with five pieces |
| A stack at the start | Changed: the game starts with an empty well | The round starts where the decision begins, as in a puzzle |

## Scoring, start, and end

- Score of the game: `source_score`, points for cleared rows
- Benchmark score: `benchmark_score`, the share of the goal of 800 points, from 0 to 100
- Start of a level: the stack lies in the well, five pieces lie on the rack, and the robot stands in the middle of the room. Nothing counts before the start button is pressed, which counts once its cap is in by 70 % of its travel, but the clock runs
- The level is completed when: the score reaches 800
- The level is lost when: all five pieces are locked with fewer points, or a piece is played out of turn
- Time limit: 600 s, which we added

## Other characters

None.

## What the player cannot do

Play a piece out of turn. With the rule on it ends the round by `out_of_turn`. With `queue_order` off the trace has `played_out_of_turn`, which `task.json` lists under `prohibited_events`.

Lay a piece where it could not have dropped, or where nothing supports it. It is `refused` and does not lock.

## Plans

| Plan | What it does | Result by the rules alone | Rounds played |
|---|---|---|---|
| Winning | Plays two pieces, puts the I piece into hold, plays the other two, and then the I piece | 800 points, four rows at once | 300 seeds by the rules, 32 in the simulation |
| Losing | The same pieces in the same columns, but the I piece when it is dealt | 500 or 600 points, the four rows in two or three steps | 300 seeds by the rules, 16 in the simulation |
| Shortcut | Plays the two later pieces before the I piece and leaves it on the rack meanwhile, without hold | The round ends at the first of them | 300 seeds by the rules, 16 in the simulation |

## The robot of this folder

Three robots of different models play this level, each in a folder of its own and each on the same seeds with the same rules: [`tetris-hold-the-i-piece`](../tetris-hold-the-i-piece) with a Franka Emika Panda, [`tetris-hold-the-i-piece-ur5e`](../tetris-hold-the-i-piece-ur5e) with a Universal Robots UR5e, and [`tetris-hold-the-i-piece-gen3`](../tetris-hold-the-i-piece-gen3) with a Kinova Gen3, all on the same wheeled base. This folder has a Kinova Gen3 with 7 joints and a Robotiq 2F-85 gripper. The folders differ only in `env/robot.py`, `env/assets.json`, `task.json`, and the pages that name the robot.

- Time factor: 1. No time of the level was scaled for this robot. The base drives with the same limits, and the clock of 600 s is the same
- What had to change in the scene: Nothing in the scene, only the column on the base: 0.50 m high in place of 0.30 m, and 0.37 m ahead of the middle of the base in place of 0.15 m, because the links of the Gen3 are shorter than those of the Panda. The 2F-85 opens to about 58 mm above a knob and to let go. Its pads close on the knob 6 mm above their lower end, so that they stay above the blocks of the stack beside a piece: with the middle of the pads on the knob, as first built, a piece of seed 0 did not lock and the round ended by `out_of_turn` (the lower ends of the pads then reach below the tops of those blocks; we did not check the contacts one by one). Its actuator is that of Menagerie, unchanged, and only its pads are made stiffer and rougher. The position servos of the Gen3 in Menagerie are damped so much that the joints trail their targets; with this damping and the new grip height, no piece of seed 0 locked either, and with it lowered all did. Their damping is lowered at load time (`ARM_KV` in `env/robot.py`), with the same stiffness and torque limits.

## Not found, or sources disagree

Older games give other points: the sources here are for the modern rules. We did not look for a second source of the numbers. Nobody compared the lock delay with the game.
