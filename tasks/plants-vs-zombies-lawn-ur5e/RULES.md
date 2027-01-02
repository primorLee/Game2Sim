# Rules of Plants vs. Zombies, plants-vs-zombies-lawn

In a day level of the game, attackers walk down the five lanes of a backyard lawn toward the house, and the player collects sun, pays it for plants, and places them in the cells of the lawn. A shooter plant fires down its own lane only. What makes this part hard for a robot is time: every plant costs a full cycle of physical work, so the order in which the lanes get their plant decides whether every attacker is stopped in time. The level is won when every attacker is defeated, and lost as soon as one reaches the house.

The sources below were found and quoted by an AI web search (Codex, OpenAI). Henry Shen has checked them and the task before submission; nothing was checked by playing the game.

| Id | Source |
|---|---|
| S1 | [Lawn, Plants vs. Zombies Wiki (wiki.gg)](https://plantsvszombies.wiki.gg/wiki/Lawn): "nine columns and five rows (in the day, night, and roof stages)"; "one plant per square" |
| S2 | [Worthplaying, PC review, 31 May 2009](https://www.worthplaying.com/article/2009/5/31/reviews/62128-pc-review-plants-vs-zombies/): "Stages usually have five lanes that need to be handled, and zombies will lurch toward a house on that lane." |
| S3 | [Graze the Roof, Plants vs. Zombies Wiki (wiki.gg)](https://plantsvszombies.wiki.gg/wiki/Graze_the_Roof): "The game over music plays when a zombie enters the player's house" |
| S4 | [Peashooter (PvZ), Plants vs. Zombies Wiki (wiki.gg)](https://plantsvszombies.wiki.gg/wiki/Peashooter_%28PvZ%29): "costs 100 sun"; "Peashooter fires in a straight line"; "the same lane of an oncoming zombie"; "he fires one pea every 1.425 seconds" |
| S5 | [The readme of the PC game, EA](https://akamai.cdn.ea.com/eadownloads/u/f/manuals/GAME-PVZ/en_US_readme.html): "In daytime levels, sun occasionally drops in from the sky in 25-sun units."; "To pick up sun or coins, click on them."; "Once a lawnmower has been activated, that row must be protected with plants." |
| S6 | [Sun, Plants vs. Zombies Wiki (wiki.gg)](https://plantsvszombies.wiki.gg/wiki/Sun): "The player starts every ordinary level with 50 sun"; "falls from the sky approximately every 10 seconds when it is daytime." |
| S7 | [Walkthrough and Player's Guide, Solitaire Laboratory](https://www.solitairelaboratory.com/solitairearcade/zombies/plantsvszombiesguide.html): "Each level ends either with a win, by destroying all of the zombies"; "a basic zombie takes ten hits from a pea" |
| S8 | [Encyclopedia fixed, a user blog on the Plants vs. Zombies Wiki (wiki.gg)](https://plantsvszombies.wiki.gg/wiki/User_blog%3AGWChamp/Encyclopedia_fixed.): a table with the column "Speed (sec. per-grid)" and, for the basic Zombie, "4.7". A community table, not an official number |
| S9 | [Plants vs. Zombies, Wikipedia](https://en.wikipedia.org/wiki/Plants_vs._Zombies_(video_game)): "each lane is a single-use lawnmower"; "if a zombie reaches this end, these will activate and kill all zombies in that lane." |

Own choices are marked O1 to O7 and explained below the tables.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| Lawn | the level begins | five lanes of nine cells, one attacker per lane | 5 rows, 9 columns | S1, S2 | 5 lanes, 9 cells of 1 m | own scale of 1 m per cell (O1). One attacker per lane (O4) |
| Attacker walks | from its entry time on | it moves one cell toward the house every 9.4 s, in its own lane | 4.7 s per cell for a basic zombie | S8, S2 | 9.4 s per cell, 84.6 s for the lane | every time of the game is doubled (O2) |
| `house_breach` | an attacker reaches the house end of its lane | the level is lost at once (`reached_house`, then `house_breached`) | a zombie entering the house ends the game | S3, S5 | the same | no lawn mower (O4). Off: the attacker waits at the house end (`breach_ignored`) and can still be defeated |
| Sun falls | every 10 s of the level | 25 sun lands on the collector and waits there | 25 sun about every 10 s in the day | S5, S6 | 25 sun exactly every 10 s | exact period, not doubled, onto one collector and not onto the lawn (O3) |
| Sun is collected | the robot presses the collector button | all sun waiting on it goes to the bank (`pressed`, `sun_collected`) | the player clicks each sun | S5 | one press takes all that waits | a press is the robot's click (O3) |
| Start sun | the level begins | the bank holds 50 sun | 50 sun | S6 | 50 | as in the game |
| `sun_cost` | a pot is set upright into the cell of a lane | if the bank holds 100 sun, it pays them and the lane is planted (`planted`). Else the pot stands there, but it is no plant of the level (`planted_without_sun`) | a Peashooter costs 100 sun; the game does not let the player plant without it | S4 | 100 sun | as in the game. Off: an unpaid plant works too |
| `one_plant_per_cell` | a second pot is set into a cell that holds a plant | nothing is planted (`placed_on_occupied`) | one plant per square | S1 | the same | the robot plants only in column 1 of each lane (O5) |
| Shooter fires | a lane holds a plant and its attacker is on the lawn | one pea every 2.85 s down that lane only; the tenth hit defeats the attacker (`defeated`) | one pea every 1.425 s; a basic zombie takes ten peas | S4, S7 | 2.85 s, 10 peas, 28.5 s in all | times doubled (O2). Attackers do not eat plants (O4) |
| Level won | every attacker is defeated | the level is completed (`level_won`) | the level is won by destroying all of the zombies | S7 | the same | |
| Own limit | 420 s of simulated time pass | the trial ends as timed out (`own_time_limit`) | the game has no clock | | 420 s | own, only for a plan that stalls (O6) |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Five lanes, a plant fires only down its lane, a breach ends the level | kept | this is the part |
| Sun as the price of a plant, start sun, 25 sun per drop | kept | it makes each cycle longer and gives the shortcut |
| Collecting sun by clicking on the lawn | changed: it falls onto one collector by the house, and the robot presses its button | a robot cannot chase sun across the lawn at game speed (O3) |
| Times of the game | changed: doubled | a robot plants slower than a mouse click (O2) |
| Where a plant may go | changed: only the house-end cell (column 1) of each lane, a raised planter of 0.90 m | so that the arm reaches it from the patio, and the choice of lane stays the one decision (O1, O5) |
| Lawn mowers | left out | with one attacker per lane, a mower would forgive every first breach and remove the decision (O4) |
| Many plant kinds and zombie kinds, the seed packets and their recharge, zombies eating plants, coins, waves, the flag | left out | one kind of plant and one kind of attacker are enough for the decision. The recharge of 7.5 s is shorter than a cycle of the robot, so it would never bind (O4) |
| Shooting peas | drawn only | the rules count the hits. The peas and the walkers are drawn bodies that touch nothing |

## Scoring, start, and end

- Score of the game: 1 for a level won, 0 for a level lost. The game keeps no other score in a level
- Benchmark score, if you add one: own. One point for each `planted` and each `defeated` event, 10 in all, as a share of 10 from 0 to 100. It is kept apart from the score of the game
- Start of a level: the robot stands at the sun collector by the potting bench, facing it. Five potted shooter plants stand on the bench. The bank holds 50 sun. The attackers come onto the lawn at the far end at the times of the seed
- The level is completed when: all five attackers are defeated
- The level is lost when: one attacker reaches the house end of its lane
- Time limit, and whether the game has it or you added it: 420 s of simulated time, added by us (O6)

## Other characters

Five attackers, one per lane, plain grey walkers drawn by code. They sense nothing and never change what they do: each comes onto the lawn at the fence at its time, walks toward the house at 9.4 s per cell in a straight line, and stops only when it is defeated or at the house end. They do not touch the robot, the planters, or the plants. A seed sets the order in which they arrive (the threat order, a shuffle of the lanes that is never 1 to 5) and their entry times, so that the attacker of the r-th lane of that order arrives 8 to 18 s after the shooter of the winning plan would have defeated it.

## What the player cannot do

- Plant without paying: a pot set into a cell while the bank holds less than 100 sun stays a pot. The detector reports `planted_without_sun`, which `task.json` lists as prohibited
- Put a plant anywhere but in a cell: a pot that comes to rest outside a planting spot and off the bench, on the patio, the lawn, or tipped over, is reported as `placed_off_grid`, also prohibited

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning | five cycles of: drive to the collector, wait until 100 sun can be had, press, drive to the next pot, pick it, choose the unplanted lane whose attacker is closest to the house, drive there, plant | won, 10 of 10 points | 16 seeds |
| Losing | the same cycles and skills, but the lanes in the fixed order 1, 2, 3, 4, 5 | lost: the attacker of a lane planted too late reaches the house | 16 seeds, and 16 with `house_breach` off, which are all won |
| Shortcut | as winning, but it never presses the collector, so every cycle is shorter | lost: its first pot is set while the bank holds only the 50 sun of the start, `planted_without_sun`, so the lane of the first threat has no plant and its attacker reaches the house | 16 seeds. With `sun_cost` off it wins (seed 1, `results/extra/`) |
| Nothing | stands still | lost when the first attacker reaches the house | `--try nothing` |

## Own choices

- O1: one cell is 1 m, and the house-end cell of each lane is a raised planter of 0.90 m, the height of the bench, so that the arm of the robot reaches it from the patio
- O2: every time of the game (walk, fire) is doubled, because the robot needs about 45 s for a cycle that a player does with two clicks
- O3: sun falls every 10 s exactly, onto a dish by the collector button on the bench, and a press banks all of it
- O4: one attacker per lane, no mowers, one plant kind. With a mower per lane, the first breach of every lane would be forgiven and the wrong order would not lose
- O5: the robot plants only in the house-end cell of each lane
- O6: a limit of 420 s of simulated time, well above the 264 s of the winning plan
- O7: a plant lifted out of its cell stops shooting (`plant_lifted`) until it is set into a cell again, and planting a lane again scores no second point. A pot set without sun can be lifted and set again into the same lane, and then counts if the bank holds 100 sun

## Not found, or sources disagree

- The walking time of a basic zombie (4.7 s per cell) comes only from a community table (S8). The firing interval is given as 1.425 s by S4; other pages round it to 1.5 s. We use 1.425 s
- Whether the first sun of a day level falls at a fixed period or at random intervals around 10 s: S6 says "approximately". We use exactly 10 s

## Robots

Three robots of different models play this level, each in its own task folder, without the others, with the same rules, seeds, and plans: the Panda in [`plants-vs-zombies-lawn`](../plants-vs-zombies-lawn), the UR5e in [`plants-vs-zombies-lawn-ur5e`](../plants-vs-zombies-lawn-ur5e), and the Gen3 in [`plants-vs-zombies-lawn-gen3`](../plants-vs-zombies-lawn-gen3). No time is scaled for any of them (factor 1). Nothing in the scene changed for them. The column on the base that carries the arm belongs to the robot, see `env/robot.py`: the Panda on 0.30 m, 0.15 m ahead of the middle of the base, the UR5e on 0.45 m, 0.30 m ahead of the middle of the base, and the Gen3 on 0.65 m, 0.30 m ahead of the middle of the base.
