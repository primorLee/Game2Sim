# Rules of Sokoban, sokoban-storeroom

The player pushes crates through a warehouse until every crate stands on a storage place. A crate can be pushed and never pulled, so a push can be final. In this part one of the storage places is the doorway of a storeroom, and the other places are inside. A crate in the doorway shuts the storeroom for good, so the place nearest to the player has to be filled last.

## Rules

All sources were read on 2027-01-01. H is the [manual of Soko-Ban by Spectrum HoloByte](https://archive.org/details/stx_Spectrum_HoloByte_Soko-Ban) (1988), T the [manual of Soko-Ban for the Tandy Color Computer](https://archive.org/details/Soko-Ban_1988-09_Tandy_26-3161) (1988), O the [rules on the official site](https://sokoban.jp/rule.html), and S the [manual of Super Soukoban](https://archive.org/details/super-soukoban-shvc-vn-sfc-jp-manual-600-dpi).

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| Push | The player walks against a crate with a free cell behind it | The crate moves on by one cell | 1 cell | source: T; "one cell" is not said in words, it is how the grid works | 1 cell of 1 m | The size is our own choice |
| No pulling | A crate moves toward the player, or to the side of the line on which the player pushes | Not possible in the game. Here the trial stops | - | source: O, rule 3; H, p. 14; T | - | |
| One at a time | A push would move two crates | Not possible in the game. Here the trial stops | 1 crate | source: O, rules 1 and 2; T | 1 crate | |
| No diagonals | A crate moves across the grid | Not possible in the game. Here the trial stops | 4 directions | source: T, and the reference card of H for the Apple II | 4 directions | |
| Blocked | A wall or a crate is behind the crate | Nothing moves | - | source for the second crate: O, rule 2. No source says it of walls in words | - | |
| Stored | A crate stands on a storage place | +100 points, taken back when it leaves | 100 | source: H, p. 23. That the points go when the crate leaves is my reading, the page does not say it | 100 | |
| Door frame | A crate in the doorway is pushed on into the storeroom | Nothing moves | Not in the game: a crate goes through any opening of one cell | own choice | 0.56 m wide, crate 0.6 m, robot 0.48 m | An arm can drag a crate aside that stands behind the doorway, which no player can. The level loses nothing: by the rules of the game a crate in the doorway is final with and without the frame |
| Door | The robot takes the handle of the door and slides it aside by at least 0.9 m | The doorway is open. No points | Not in the game: its rooms have no doors | own choice | 1 m of way, 20 kg, 8 N of friction | It is shut at the start of every trial, and every plan opens it first, so it is no part of the decision. While a crate stands in front of the door, `open_door()` refuses and moves nothing. It gives the hand work that a storeroom asks for |
| Handles | Every crate has a bar on two of its faces | The robot is able to pull | Not in the game | own choice | 7 cm in front of the face, 0.78 m high | Without them "no pulling" would be a limit of the robot and not a rule. They are there in every trial, so switching the rule off changes nothing but the rule |
| Any crate, any place | All crates are stored, whichever stands where | The level is completed, +5000 points | 5000 | source: T; H, p. 14 and 23 | 5000 | |
| Cost of pushing | Every eighth push | -10 points | 10 per 8 | source: H, p. 23 | 10 per 8 | |
| As many places as crates | At the start | - | equal | source: H, p. 20 | 4 | The count is our own choice: one for the doorway and one for the end of each of the three aisles |
| Tipped over | A crate leans by more than 30 degrees | The trial stops | Not in the game | own choice | 30 degrees | At that angle a crate 0.6 m wide and 1.04 m tall falls by itself. Physics allows it, the game does not know it |

## Kept, changed, left out

One line for every area, thing, goal, and mechanic of Sokoban that touches this part, and then what is ours.

| Area, thing, or mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| A warehouse of walls and floor cells | Kept | |
| Passages one cell wide, in which the player can only push ahead | Kept | The three aisles and the doorway |
| Crates, all alike | Kept | |
| Storage places marked on the floor, as many as crates | Kept | |
| The player walks over free cells in four directions | Kept | A robot drives instead of a person |
| Pushing, one crate at a time, in four directions | Kept | This is the game |
| No pulling | Kept | It is the tested rule |
| A wall or a second crate stops a push | Kept | |
| A push can be final, and the level is then lost without a word | Kept | |
| The level ends when every crate is stored | Kept | |
| Points for stored crates, for the level, and for pushes | Kept, as in H | Other versions count moves, pushes, or time |
| The whole level is seen from above | Changed | A model gets the cells as numbers, as the screen shows them, and a picture from the camera of the robot. The videos look from above |
| The storeroom is open | Changed | It has a sliding door, which is opened once |
| A crate goes through any opening of one cell | Changed | A frame in the doorway holds it, see the table above |
| Maps | Changed | No map of the game is used. Ours has the structure of its storage rooms, in small |
| Undo and restart | Left out | H and T allow one step back, S any number. With undo, no mistake is final, and a robot cannot undo a push |
| Limit on steps | Left out | Only S has one |
| A series of levels that get harder | Left out | This is one level, in another layout for every seed |

That is 11 kept, 4 changed, and 3 left out. The handles on the crates are an addition and stand in the table above.

## Scoring, start, and end

- Score of the game: points, as in H
- Benchmark score, if you add one: none
- Start of a level: one crate in the hall, one in each aisle of the storeroom, the robot in the hall, every place empty, and the door shut
- The level is completed when: every crate is stored
- The level is lost when: the game does not say so. The player sees that no move helps and starts again. Here the trial stops after a forbidden move or a tipped crate
- Time limit, and whether the game has it or you added it: none in single play (H, p. 23; T). We stop a trial after 600 s. The winning plan took at most 185 s on seeds 6100-6139 and the losing plan with pulling at most 209 s on seeds 6100-6119, which are not in the table

## Other characters

None.

## What the player cannot do

Pull a crate, move two at once, move one diagonally, or tip one over. The detectors in `env/detect.py` report `pulled` (5 cm of motion that is no push, small motions added up and counted anew in each cell; a push leads along the grid, away from a robot that stands in line behind the crate, less than 0.5 m to the side), `pushed two at once` (3 cm together), `moved diagonally` (more than 12 cm off the lines of the grid in both directions), and `tipped over`.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning | Opens the door, fills the places in the storeroom first and the doorway last | Completed in 500 of 500, by the rules alone | 500 levels, seeds 8000-8499 |
| Losing | Opens the door and fills the nearest place first, which is the doorway | Completed in 0 of 500. A search over all legal moves finds no way out. With pulling allowed, 500 of 500 | the same |
| Shortcut | Opens the door, fills the doorway first, then takes that crate by its handle and pulls it out again | Not possible in the game. With the rule on the trial stops at the pull, with the rule off it completes | 100 levels, seeds 7000-7099 |

## Not found, or sources disagree

- The versions disagree on undo, on a limit for steps, and on what counts for the score. We took H. T gives points too, H says for what.
- No source says in words that a crate cannot go into a wall, or that a move is one cell.
- No recording was found of a player who fills the near place first and is shut out. S, p. 9, warns of this kind of mistake: with a storage area of an odd shape, think about the order first, because it is worth nothing if the last crate does not fit.
