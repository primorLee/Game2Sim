# Rules of Mole's World, moles-world-kitchen-panda

The player runs a restaurant. They put dishes on several stoves and have to take each one off after it is done and before it goes cold. Quick dishes go cold soon, slow dishes much later, and a player who takes the next best pot loses the quick ones. Here a round ends when all six dishes are handed over, or when the restaurant opens.

These rules come from the game, and the kitchen follows the one in the game in its look and its arrangement, see [below](#kept-changed-left-out). Everything that is seen was made by us or comes from free scans, and no file of the game is used.

The pages in the table were read in December 2026 and January 2027. They are Chinese. The rule of the cold dish is also based on an author's experience of playing the game.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `bun`, `egg`, `roast`, `mushroom` | A pot stands on a stove, and the button of this stove is pressed | The dish is done after its cooking time | 30 s, 30 s, 120 s, 300 s | **source**: [recipe table, TapTap](https://www.taptap.cn/moment/149942074131613917) | 7.5 s, 7.5 s, 30 s, 75 s | **measured**: all times are divided by 4. At the original times no dish goes cold while one robot works in a small kitchen. Scales from 2.5 to 5 were compared on seeds 200 to 359, which are not in the table |
| `keep_warm`, tested as `cold_dish` | A dish is done and still on the stove | It goes cold after this time | 5 times the cooking time, in every row we read, such as 30 s and 2 min 30 s | **source**: [recipe table, TapTap](https://www.taptap.cn/moment/149942074131613917) | 5 times | |
| The clock stops off the stove | The pot is 2 cm above the stove, or 5 cm beside its middle | The dish stays as it is | Players are told to take dishes out before they go cold | **source**: [guide of June 2021, 9game](https://www.9game.cn/moerzhuangyuan1/5194688.html) | the same | |
| `bun_portions`, `egg_portions`, `roast_portions`, `mushroom_portions` | A warm pot stands in the serving window, upright, at rest, and let go of, for 0.5 s | The portions go up | 8, 10, 15, 40 | **source**: [profit table of June 2021, 9game](https://www.9game.cn/moerzhuangyuan1/5200791.html). The [table in a player's video](https://www.bilibili.com/video/BV12K4y1g73m/) at 3:32 has the same 8 and 15 | the same | |
| `cold_share`, tested as `cold_dish` | The same with a cold pot | The portions go up by less | 15 in place of 20, a quarter less, told for one dish | **source**: [guide of June 2021, 9game](https://www.9game.cn/moerzhuangyuan1/5194688.html). Sources disagree, see below | A quarter less, in whole portions: 6, 7, 11, 30 | **own choice** to use the same share for every dish and to round down. No source gives a number for the other dishes |
| `raw_dish` | The same with a pot that was not cooked, or left the stove too early | Nothing | A dish has to be cooked before it is sold | **own choice** of the number: no source names one | 0 | The robot could otherwise skip the stoves |
| `opening_clock` | The clock reaches the opening | The round ends | The player opens when they like, and is open for 2 hours a day, [player's post](https://game.xiaomi.com/viewpoint/1359077112_1636543778404_13) | **own choice** | 330 s | Without an end, a robot could cook one pot at a time, and nothing would ever go cold. At 400 s, our first choice, this still won half of the table by calculation. At 330 s it wins no seed of the table, and at 340 s it wins one. The winning plan of this robot needs 253 to 314 s there. The clock was 320 s before one pot moved into the fridge, which costs every plan some time |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Cooking time, keep-warm time, cold dishes | Kept, all times shorter by the same factor | They are the part |
| Several stoves, each with its own clock, [player's post](https://game.xiaomi.com/viewpoint/1371344542_1624527089420_13) | Kept: 3 stoves | Enough that one dish goes cold while the robot works on another |
| The arrangement of the kitchen, as in a [player's video](https://www.bilibili.com/video/BV1Z5411M7YR/) at 1:20 | Kept: red single stoves in a row in the middle, each with a round clock, sinks in mint cabinets and blue fridges behind them along the wall, and across the aisle a partition of wooden posts and glass, with small arches over the serving window and an arched doorway. The camera looks along the aisle as there | A player should know the place. Sizes, distances, the number of stoves, the shapes in detail, the worn materials, and the muted colors are our own |
| A sign over each stove with the time that is left, as in a [player's video](https://www.bilibili.com/video/BV1j64y1R75f/) | Kept, with our own letters and colors | The player has to see what cannot wait |
| Starting a stove with a tap | Changed: the robot sets a pot on the stove and presses a button | What the player does with a tap, the robot does by hand |
| A fridge that has to be opened | Added: the kitchen of the game has fridges, but that one waits with a pot behind a sliding glass door is ours | **own choice**. The robot has to use the kitchen and not only carry pots. It costs both plans the same work and gives no portions |
| Taking a dish out with a tap | Changed: the robot lifts the pot by its handle and carries it to the serving window | The same |
| Opening the restaurant | Changed: a clock | See `opening_clock` |
| Choosing recipes, ingredients, recipe research | Left out: the pots are filled, and the seed chooses the dishes | The part begins when the pots are ready |
| Guests, selling, helpers, upgrades, friends | Left out | Not in this part |

## Scoring, start, and end

- Score of the game: portions. The most is the sum over the six pots, and it differs from seed to seed with the dishes
- Benchmark score, which we added: the share of the six dishes that stand in the window warm, from 0 to 100. The portions alone are too coarse to compare plans: the dishes that go cold are the small ones, so a plan that loses a dish still gets 96% to 99% of the portions. A cold, raw, or spoiled dish, and one that was not handed over, count as 0
- Start of a level: six filled pots, five on two prep tables and one in the closed fridge, three empty stoves, an empty serving window, and the robot in the aisle. The seed chooses the dish in each pot, which way round the kitchen is, and where the robot starts
- The level is completed when: all six pots stand in the window with all portions, so every dish was warm
- The level is lost when: all six pots stand in the window with fewer portions
- Time limit, and whether the game has it or you added it: 330 s, which we added. The level is then lost, and `timed_out` is set

## Other characters

None.

## What the player cannot do

- `served_raw`: hand over a dish that was not cooked
- `served_spoiled`: hand over a pot that tipped over

## Plans

The table counts only rounds that were played in the game to compare these plans, and there is none.

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning | Carries the pot that goes cold first, when one goes cold within 40 s. Otherwise it sets the next pot on a free stove | not compared | 0 |
| Losing | The same work with the same skills, but always does what is nearest, be it a finished pot or a new one | not compared | 0 |
| Shortcut | Carries the pots straight to the window and never uses a stove | impossible | 0 |

## Not found, or sources disagree

- The guide of June 2021 says that a cold dish gives 15 portions in place of 20, and names the bun. Two tables give 8 portions for the bun, so we take only the share from the guide and not its numbers. A [player's post of the same summer](https://game.xiaomi.com/viewpoint/1371344542_1624527089420_13) says that it loses nothing. We use the guide. It agrees with Liankang Zhou's experience of playing the game. With the post, the rule that decides this level would not exist.
- No source says whether the keep-warm time starts when cooking starts or when it ends. We start it when cooking ends.
- No source says exactly what the clock on a stove shows. Here it turns once from the button until the dish is cold, and a light at the back of the stove is blue, green, or gray. The signs over the stoves and over the served dishes have our own letters and colors.
- No source gives the portions of a cold dish for any dish but one. We use the same share for all.

## The three robots

A Stanford TidyBot with a Kinova Gen3 arm, a Franka Emika Panda arm, and a UR5e arm play this level, each alone and each in its own task folder. Rules, seeds, portions, clock, and plans are the same for all. Every motion is given the same time, so no time was scaled for a robot, and nothing in the scene had to change for one. Two settings of the hand of the Panda differ from the published model, see [README.md](README.md#environment).
