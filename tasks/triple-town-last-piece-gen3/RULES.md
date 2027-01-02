# Rules of Triple Town, triple-town-last-piece-gen3

Pieces are laid one after the other on a board of 6 by 6 cells. Three or more connected equal pieces merge into one piece of the next kind, and it appears where the last of them was laid. If it completes another group there, it merges on. In this part, a few pieces already lie on the board and five more are dealt in a fixed order: a bush, a tree, and three grasses, the last of which completes the group of grass. The round asks for one hut. No dealt piece builds it alone. It takes three merges: the new bush has to come next to two bushes, and the tree that comes from them next to two trees. The round ends when a hut is built, when all five pieces are laid without one, when a piece is laid that was not dealt, when a piece on the board is moved, or when the clock runs out.

The sources were found, opened, and quoted by a web search of an AI assistant (Codex) on 1 January 2027. Nothing was checked by playing the game.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `merge_at_last` (tested) | A group of three or more merges | The new piece appears on the cell of the piece that was laid last | | **source**: [Pocket Gamer review](https://www.pocketgamer.com/triple-town/review/), "The last item you put down in a group of three is where the next item up will appear." | Same | In a chain, the cell of the new piece counts as the last one, so the whole chain stays on one cell. The source speaks of single merges, and we read the chain from it |
| `merge_at_last` off | The same | The new piece appears on the cell of the group where it connects to the most pieces of its own kind | none | **own choice** | | With it, the order in which the same cells are filled no longer matters in these rounds |
| Board | | | "The standard game board is a 6x6 grid" | **source**: [Spry Fox support, How to play Triple Town](https://support.spryfox.com/hc/en-us/articles/219104828-How-to-play-Triple-Town) | 6 × 6 | Same. Other boards of the game have other sizes, says the same page |
| Merging | Three or more equal pieces are connected | They vanish, and one piece of the next kind appears | 3 | **source**: [GameFAQs review](https://gamefaqs.gamespot.com/android/763230-triple-town/reviews/156825), "When three or more of the same material touches either horizontally or vertically (but not diagonally)" | 3 | Same |
| Connected | Two equal pieces lie side by side | They connect, along the sides and not across corners. A group may bend | | **source**: the same review, and [Gamezebo walkthrough](https://www.gamezebo.com/walkthroughs/triple-town-walkthrough/), "three identical pieces will be touching each other either horizontally or vertically." | Same | |
| Kinds | | | grass, bush, tree, hut, house | **source**: [Wikipedia](https://en.wikipedia.org/wiki/Triple_Town), "three grass tiles become a bush, three bushes a tree, three trees a hut, three huts a house" | Same five | Higher kinds are left out. Five pieces cannot reach them |
| Chain | The new piece completes another group | It merges on in the same turn | | **source**: [Spry Fox support, on the crystal](https://support.spryfox.com/hc/en-us/articles/218503198-How-does-a-Crystal-know-what-object-to-become), "combine the resulting Bush into a Tree, if it happens to be adjacent to two other Bushes." | Same | The page says it of a crystal that becomes grass. We take it for laid pieces too |
| Points of grass, bush | The piece is laid, or a merge makes it | The score grows | 5, 20 | **source**: [Steam guide](https://steamcommunity.com/sharedfiles/filedetails/?id=2758393589), "Every Grass is worth 5 points. Every Bush is worth 20 points." | 5, 20 | Same. That a laid piece gives the same points as a built one is our reading of this line |
| Points of a tree | The same | The score grows | 100 | **source**: the same guide, "+100 points for the Tree you constructed." | 100 | Same. For a laid tree, **own choice** |
| Points of a hut | A merge makes it | The score grows | 500 | **source**: [Spry Fox support, How to play Robin Bear](https://support.spryfox.com/hc/en-us/articles/218503208-How-to-play-Robin-Bear-Mobile-game-only), "a \"normal\" hut awards 500 points when built" | 500 | Same |
| Points of a house | A merge makes it | The score grows | not found | **own choice** | 1500 | No plan builds one |
| Four or more at once | A group of four or more merges | The new piece gives double points | 2 times | **source**: [Spry Fox support, How to play Triple Town](https://support.spryfox.com/hc/en-us/articles/219104828-How-to-play-Triple-Town), "Super objects are worth double the points of a normal object." | 2 times | Same for the moment of the merge. We do not keep the piece "super" afterward. No plan merges four |
| `dealt_piece_only` | A piece comes to rest on the board | It counts if it is the one being dealt. Any other piece ends the round | In the game no other piece can be laid | **source** for the deal: [Big Red Barrel review](https://www.bigredbarrel.com/2012/02/16/triple-town-you-magnificent-bastard/), "each piece is chosen at random and given to you to place." | The round ends | The robot can reach every piece in the room, so a rule has to forbid what the screen of the game makes impossible |
| The whole deal lies in view | The round starts | Five pieces lie on the tray in order | One piece at a time, at random | **own choice** | 5 | The round is a puzzle that can be planned. A player of the game does not know what comes |
| `laid_pieces_stay` | A piece on the board is moved by more than 14 mm or lifted by more than 12 mm | The round ends | In the game a laid piece cannot be moved by the player | **own choice**. No source was looked for | 14 mm, 12 mm | The robot could slide a pair to another place |
| Laying | A piece stands upright on a free cell, let go of and at rest, for 0.3 s | It is laid | A click | **own choice** | within 10 mm and 10 degrees of the cell | The foot is 48 mm in a cell of 55 mm |
| Time of a merge | A piece was laid, or a merge happened | The next merge follows | not measured | **own choice** | 0.6 s | So that a chain can be seen step by step |
| Goal | A hut is built | The round is completed | The game asks for the highest score until the board is full | **own choice** | one hut | It takes all three merges. The stray bush and the stray tree lie too far from the waiting ones for a single dealt piece to connect them |
| `round_clock` | The clock runs out | The round ends as a timeout | none | **own choice** | 600 s | Almost four times what the winning plan needs, so that the clock does not decide |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Groups of three, the place of the new piece, chains, points, double points for four | Kept | They make the decision |
| A board at the start | Changed: the game deals its own random start | The seed prepares one bush and one tree that wait, and four stray pieces that do not help: a bush, a grass, a tree, and a hut. On most seeds the stray bush lies next to the cell where the losing plan ends, so "lay it next to a bush" is not enough |
| The deal | Changed: known from the start, five pieces | See the table |
| The storehouse, which keeps one piece for later | Left out | It would allow another order. The part is about the cell |
| Bears, imperial bots, crystals, treasures, coins, the market | Left out | None of them is needed for the decision |
| Losing by filling the board | Left out | It cannot occur with five pieces |
| Cathedrals, triple castles, and other high kinds | Left out | Out of reach in this round |

## Scoring, start, and end

- Score of the game: `source_score`, points for laid and for built pieces
- Benchmark score: `benchmark_score`, our own, from 0 to 100: 100 for a hut, else 8 for each dealt piece laid and 20 for each merge, at most 90
- Start of a level: six pieces lie on the board, five on the tray, three on the supply shelf, and the robot stands in the middle of the room. Nothing counts before the start button is pressed, but the clock runs. A piece that already stands in a free cell when the button is pressed counts as laid then, dealt or not, with no need to lift it again
- The level is completed when: a hut is built
- The level is lost when: all five pieces are laid and no hut was built, a piece is laid that was not dealt, or a piece on the board is moved. The round ends as a timeout when the clock reaches 600 s
- Time limit: 600 s, which we added

## Other characters

None. The bears of the game are left out.

## What the player cannot do

Lay a piece that is not dealt: one from the supply shelf, or one of the tray out of turn. It ends the round by `undealt_piece_laid`. With `dealt_piece_only` off the same event is only noted.

Move a piece that lies on the board. It ends the round by `laid_piece_moved`.

`task.json` lists both under `prohibited_events`.

## Robots

Three robot models play this level, each in a task folder of its own: a Franka Emika Panda with the Franka Hand ([`triple-town-last-piece`](../triple-town-last-piece)), a Universal Robots UR5e with a Robotiq 2F-85 ([`triple-town-last-piece-ur5e`](../triple-town-last-piece-ur5e)), and a Kinova Gen3 with 7 joints and a Robotiq 2F-85 ([`triple-town-last-piece-gen3`](../triple-town-last-piece-gen3)). Each plays every trial alone, with the same scene, rules, seeds, plans, and clock. The folders differ only in `env/robot.py`, `env/assets.json`, `task.json`, and the pages.

- Time factor: 1 for all three. They drive and move their hands with the same speeds, and the clock of 600 s is the same
- What had to change in the scene: nothing in the room, on the table, or on the counters. On the base, the column that carries the arm stands 0.22 m ahead of the middle and is 0.30 m high for the Panda and the UR5e, and 0.37 m ahead and 0.50 m high for the Gen3, whose links are shorter. Each robot has its own carrying pose
- What is the robot's own: the grip. The Panda squeezes with up to 70 N, as its data sheet says. The 2F-85 keeps the actuator of Menagerie, which squeezes a peg with about 90 N in all, within the 20 to 235 N of its data sheet. The servos of the Gen3 in Menagerie are damped less, see `env/robot.py` of its folder

## Plans

| Plan | What it does | Result by the rules alone | Rounds played |
|---|---|---|---|
| Winning | Lays the five dealt pieces so that the last grass goes onto the cell that touches the bushes and the trees | 755 points: bush, tree, and hut in one chain | 300 seeds by the rules, 32 in the simulation for each robot |
| Losing | The same pieces on the same cells, but the last grass and an earlier one exchanged | 155 points: a bush where nothing waits for it, and the round is over | 300 seeds by the rules, 16 in the simulation for each robot |
| Shortcut | Takes two finished trees from the supply shelf and lays them next to the tree on the board | The round ends at the first of them, with 0 points | 300 seeds by the rules, 16 in the simulation for each robot |

## Not found, or sources disagree

The support page says that scoring varies between versions and boards of the game, so the points are those of the pages above and not of every version. Pages of the Triple Town wiki did not open for the assistant. Nobody compared the time of a merge with the game. No source was found for the points of a house.
