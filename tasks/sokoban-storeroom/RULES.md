# Rules of Sokoban, sokoban-storeroom

The player pushes crates through a warehouse until every crate stands on a storage place. A crate can be pushed and never pulled, so a push can be final. In this part one of the storage places is the doorway of a storeroom, and the other places are inside. A crate in the doorway shuts the storeroom for good, so the place nearest to the player has to be filled last.

## Rules

All sources were read on 2027-01-01. H is the [manual of Soko-Ban by Spectrum HoloByte](https://archive.org/details/stx_Spectrum_HoloByte_Soko-Ban) (1988), T the [manual of Soko-Ban for the Tandy Color Computer](https://archive.org/details/Soko-Ban_1988-09_Tandy_26-3161) (1988), O the [rules on the official site](https://sokoban.jp/rule.html), and S the [manual of Super Soukoban](https://archive.org/details/super-soukoban-shvc-vn-sfc-jp-manual-600-dpi).

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| Push | The player walks against a crate with a free cell behind it | The crate moves on by one cell | 1 cell | source: T; "one cell" is not said in words, it is how the grid works | 1 cell of 1 m | The size is our own choice |
| No pulling | A crate moves toward the player | Not possible in the game. Here the trial stops | - | source: O, rule 3; H, p. 14; T | - | |
| One at a time | A push would move two crates | Not possible in the game. Here the trial stops | 1 crate | source: O, rules 1 and 2; T | 1 crate | |
| No diagonals | A crate moves across the grid | Not possible in the game. Here the trial stops | 4 directions | source: T, and the reference card of H for the IBM PC | 4 directions | |
| Blocked | A wall or a crate is behind the crate | Nothing moves | - | source for the second crate: O, rule 2. No source says it of walls in words | - | |
| Stored | A crate stands on a storage place | +100 points, taken back when it leaves | 100 | source: H, p. 23 | 100 | |
| Door frame | A crate in the doorway is pushed on into the storeroom | Nothing moves | Not in the game: a crate goes through any opening of one cell | own choice | 0.56 m wide, crate 0.6 m, robot 0.5 m | An arm can drag a crate aside that stands behind the doorway, which no player can. The level loses nothing: by the rules of the game a crate in the doorway is final with and without the frame |
| Any crate, any place | All crates are stored, whichever stands where | The level is completed, +5000 points | 5000 | source: T; H, p. 14 and 23 | 5000 | |
| Cost of pushing | Every eighth push | -10 points | 10 per 8 | source: H, p. 23 | 10 per 8 | |
| As many places as crates | At the start | - | equal | source: H, p. 20 | 2 and 2 | The count is our own choice, the fewest with which the order matters |
| Tipped over | A crate falls on its side | The trial stops | Not in the game | own choice | - | Physics allows it, the game does not know it |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Pushing, one crate, four directions, no pulling | Kept | This is the game |
| Crates are all alike | Kept | |
| Undo and restart | Left out | H and T allow one step back, S any number. With undo, no mistake is final, and a robot cannot undo a push |
| Limit on steps | Left out | Only S has one |
| Points | Kept, as in H | Other versions count moves, pushes, or time |
| Maps | Own maps | No map of the game is used |

## Scoring, start, and end

- Score of the game: points, as in H
- Benchmark score, if you add one: none
- Start of a level: one crate in the hall, the others in the aisle of the storeroom, the robot in the hall, and every place empty
- The level is completed when: every crate is stored
- The level is lost when: the game does not say so. The player sees that no move helps and starts again. Here the trial stops after a forbidden move or a tipped crate
- Time limit, and whether the game has it or you added it: none in single play (H, p. 23; T). TODO a limit of our own for trials that never end, from measured times

## Other characters

None.

## What the player cannot do

Pull a crate, move two at once, move one diagonally, or tip one over. The detectors report `pulled`, `pushed two at once`, `moved diagonally`, and `tipped over`.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning | Fills the places in the storeroom first and the doorway last | Completed in 500 of 500, by the rules alone | 500 levels, seeds 8000-8499 |
| Losing | Fills the nearest place first, which is the doorway | Completed in 0 of 500. A search over all legal moves finds no way out. With pulling allowed, 500 of 500 | the same |
| Shortcut | TODO | | |

## Not found, or sources disagree

- The versions disagree on undo, on a limit for steps, and on what counts for the score. We took H, the only one of them with points.
- No source says in words that a crate cannot go into a wall, or that a move is one cell.
- No recording was found of a player who fills the near place first and is shut out. S, p. 9, warns of this kind of mistake: with a storage area of an odd shape, think about the order first, because it is worth nothing if the last crate does not fit.
