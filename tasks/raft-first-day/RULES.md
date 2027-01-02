# Rules of Raft, raft-first-day

A castaway lives through the first day on a raft of four foundations. Thirst and hunger fall all the time, so a robot makes fresh water from the sea, pulls in a barrel with a potato, and grills it. A shark circles the raft and bites one foundation after another through, with everything that stands on it. There is armor for two of the four. The day ends at the sunset, or earlier when the castaway dies or the robot falls in.

## Rules

**Source** means that a linked page says it, and **own choice** that we found no number or that we chose another one. The numbers stand in `env/rules.py`. The game runs on Normal mode. All its times are multiplied by 0.6, so that a day takes 8 minutes. Distances, amounts, and the order of events stay.

The tested rule is `shark`. When the trials switch it off, the shark comes and bites at the same times, and nothing breaks.

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `attack` | The time since the last attack is over | The shark bites an outer foundation | Every 5 min, and every 2 min on Hard. The foundation is random | **source**: [Gamer Empire on the shark][shark] | Every 180 s. The seed draws the order, and the shark takes the first foundation that is there and has no armor | Times 0.6 |
| `bite` | The shark has bitten for long enough | The foundation is gone, and everything built on it with it | It bites on until the foundation breaks. No page gives the seconds | **source**: [the same page][shark]. **own choice** for the time | 12 s | Enough to get off |
| `armor` | The plate lies within 7 cm and 12° of its slot at the edge, and both nails are in by 90 % | The shark never bites this foundation again | 1 metal ingot and 2 nails, set with the hammer. One point here | **source**: [the same page][shark], [Foundation Armor][armor] | 1 plate and 2 nails | The tolerances are **own choice**. In the game a building menu puts it in place |
| `armor`, during a bite | The armor is finished while the shark bites | It gives up | Not found | **own choice** | At once | |
| `nails` | A nail is driven in while its plate does not lie in a slot, or the plate is moved out of it | The nail holds nothing | No counterpart | **own choice** | | So nobody can nail on the bench |
| `thirst` | Time passes | Thirst falls, and at 0 the castaway dies | From 100 to 0 in 15 min 9 s. Then health drains for 2 min 13 s | **source**: [Thirst][thirst] | 545 s, and death at 0 | Times 0.6. There is no health, which is simpler |
| `hunger` | Time passes | The same with hunger | 18 min 31 s | **source**: [Hunger][hunger] | 667 s | Times 0.6 |
| `purify` | At least 0.7 cups of sea water are in the purifier | It becomes fresh water, which runs into the cup under the spout, or waits for one | 30 s, 1 unit at a time. Planks are the fuel | **source**: [Gamer Empire on water][water] | 18 s, 1 cup at a time, no fuel | Times 0.6. The 0.7 is **own choice** |
| `cup` | At least 0.7 cups of fresh water run into the canteen | Thirst rises, and it scores a point. Less gives its share and no point | 15 to 50 % on Normal and Hard, by an old version of the page | **source**: [Cup of Fresh Water][cup] | 18 points of 100 | **own choice** within this range. Three cups do not last until the sunset, and four do |
| `salt` | Sea water runs into the canteen | Thirst gets worse | It gets worse. No number | **source**: [Cup of Saltwater][salt] | 10 points for a cup | **own choice** |
| `barrel` | The hook has pulled the barrel to within 21 cm of the edge | It is opened, and a potato lies on the tray. One point | A barrel holds 4 to 6 items. Each is a potato with a chance of 3.3 % | **source**: [Barrel][barrel] | One barrel, with a potato. It passes at about 215 s, and about every 140 s again until one is caught | **own choice**. One sure potato stands for the search through many barrels |
| `cook` | The potato lies on the grill, and the robot does not touch it | It is cooked. One point | 50 s | **source**: [Raw Potato][potato], where the number stands without its label | 30 s | Times 0.6 |
| `meal` | A cooked potato lies on the dish, let go of | The castaway eats it. One point. A raw one gives nothing | 15 for a cooked potato and 10 for a raw one, by an old version of the page | **source**: [Raw Potato, older][old potato] | 50 points of 100 | **own choice**. One meal stands for all meals of the day |
| `start` | The day begins | Thirst and hunger are not full | Not found | **own choice** | Thirst 28 to 32, hunger 47 to 53, drawn from the seed | With full bars, nobody would need anything on the first day |
| `day` | The sun sets | The day is completed. One point | 13 min 15 s from waking up until one can sleep again. Others say 13 min of daylight | **source**: two threads of players, [1][day 1], [2][day 2] | 480 s | 800 s times 0.6 |
| `edge` | The middle of the robot's base is less than 0.20 m from open water | It falls in, and the day is lost | The player can swim | **own choice** | 0.20 m | A robot on wheels cannot swim |

## Kept, changed, left out

13 lines are kept, 8 are changed, and 8 are left out.

| Area, thing, or mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| A raft of four foundations in the open sea | Kept | It is the start of the game: an "initially four-panel raft" ([Wikipedia][wikipedia]) |
| The shark circles the raft all day | Kept | |
| It bites a random outer foundation at fixed times | Kept | It is half of the decision. All four are outer ones |
| A lost foundation takes everything on it with it | Kept | It is the other half |
| Foundation armor of metal and two nails, set with the hammer | Kept | |
| There is less armor than there are foundations, so valuable places come first | Kept | The wiki gives the same advice ([Foundation Armor][armor]) |
| Thirst falls faster than hunger, and both kill | Kept | |
| Sea water makes thirst worse | Kept | |
| The simple purifier: one cup of sea water in, fresh water out into a cup below | Kept | |
| The cup holds one unit, and is filled in the sea by hand | Kept | |
| Barrels drift by with the current, and the hook pulls them in | Kept | |
| The simple grill cooks one potato at a time | Kept | |
| Raw food is worth less than cooked food | Kept | |
| Purifier, grill, and tools have to be built first | Changed. They stand on the raft in the morning | Gathering and crafting would take the whole day, mostly in menus |
| Scrap and ore become metal and nails | Changed. Two plates with nails lie on the bench | The same reason |
| The hook is thrown on a rope | Changed. It is a pole with a prong | A throw would be luck for an arm |
| The player drinks from the cup and eats from the hand | Changed. The robot fills a canteen and a dish | The robot works for the castaway |
| A barrel gives wood, plastic, leaves, scrap, and sometimes a potato | Changed. The first one holds a potato | Nothing else is used here |
| Health drains when a bar is empty | Changed. The castaway dies at 0 | One number less to follow |
| The player swims, and the shark bites them in the water | Changed. The robot falls in, and the day is lost | It cannot swim |
| The building hammer places armor from a menu | Changed. The robot lays the plate and hits the nails | This is the work of the robot |
| Spears, shark bait, and fighting the shark | Left out | It is combat |
| Planks as fuel for purifier and grill | Left out | The same movement twice more, and no decision |
| Building more foundations, walls, and sails | Left out | One day is too short |
| The crafting menu and research | Left out | They give the hands nothing to do |
| Fishing, and other food | Left out | One meal is enough for a day |
| Islands, diving, and the story | Left out | They come after the first day |
| Night and sleep | Left out | The round ends at the sunset |
| Other players | Left out | The game can be played alone |

## Scoring, start, and end

- Score of the game: none. Raft keeps no points.
- Benchmark score: one point for each foundation armored, each cup drunk, the barrel, the potato cooked, the meal eaten, and the sunset. `source_score` holds this number.
- Start of a level: the robot stands in the middle of the raft, and everything is in its place. The seed turns and mirrors the raft and draws the side of the bench, the place of the robot, the order of the shark, the time and the speed of the barrel, and the first thirst and hunger.
- The level is completed when: the castaway is alive at the sunset.
- The level is lost when: thirst or hunger reaches 0, or the robot falls in. The last event of the trace says which.
- Time limit: none besides the day, which the game has. Thirst and hunger are needs and not clocks, so `timed_out` stays false.

## Other characters

The shark swims around the raft at 3.4 m from its middle with 0.6 m/s. About 15 s before an attack it turns to the foundation that it has chosen, with up to 1.3 m/s. During the bite it stays at the outer edge with its teeth in the wood. It harms only the raft. Nobody is told its choice. Everybody can see where it swims.

The castaway is not shown. They drink what is in the canteen and eat what is on the dish.

## What the player cannot do

Nothing is listed under `prohibited_events`, because the rules already refuse the ways around the work that we looked for:

- A plate without nails stops nothing. This is the shortcut of the trials.
- Nails that are driven in on the bench do not count, and neither do those of a plate that is moved afterward.
- Sea water in the canteen costs thirst, and a raw potato on the dish gives nothing.

## Plans

None of these plans was played in the original game.

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning, `protect` | Armors the foundations under the purifier and under the grill | Not played | 0 |
| Losing, `nearest` | Armors the two foundations whose middle is closest to the plates, and does everything else the same | Not played | 0 |
| Shortcut, `loose` | Lays the plates like `protect` and never drives the nails in | Not played | 0 |
| Extra test, `by_tools` | Like `protect`, with the tools of a model and only what a model is told | Not played | 0 |

By the rules alone, with a robot that only takes time (`python -m env.flat protect 0-199`), `protect` reaches the sunset on all of 200 seeds and `nearest` on none. With `shark` off, `nearest` reaches it on all.

`loose` is a gamble. In about half of the 200 days, the first bite takes a foundation that is not needed, and the second one comes after the meal. Then it survives with fewer points than `protect`.

## Not found, or sources disagree

- How many seconds or bites the shark needs for a foundation. We chose 12 s.
- The first values of thirst and hunger in a new game.
- How long a day is. Most players say about 20 min for day and night together. For the daylight they say 10 to 15 min, and we took the one value that somebody measured.
- Whether armor needs to cover the whole raft or only its edge. Players say both. With four foundations it makes no difference.
- Armor in early versions of the game was only harder to bite. In January 2020, [players wrote][steam armor] that the shark leaves it alone since a patch. They did not agree on which one.
- The pages of the wiki were read through a web search on 2 January 2027, some of them in old versions. Gamer Empire and the threads of the players were opened.

[shark]: https://gamerempire.net/raft-how-to-stop-shark-attacks/
[water]: https://gamerempire.net/raft-how-to-get-water/
[armor]: https://raft.gamepedia.com/Foundation_Armor
[thirst]: https://raft.fandom.com/wiki/Thirst?oldid=7825
[hunger]: https://raft.gamepedia.com/Hunger?oldid=8381
[cup]: https://raft.fandom.com/wiki/Cup_of_Fresh_Water?oldid=4697
[salt]: https://raft.fandom.com/wiki/Cup_of_Saltwater?oldid=7519
[barrel]: https://raft.fandom.com/wiki/Barrel
[potato]: https://raft.fandom.com/wiki/Raw_Potato
[old potato]: https://raft.gamepedia.com/Raw_Potato?oldid=7209
[day 1]: https://steamcommunity.com/app/648800/discussions/0/5673948479042064974
[day 2]: https://steamcommunity.com/app/648800/discussions/0/3819662797149669011
[steam armor]: https://steamcommunity.com/app/648800/discussions/0/3195801743621815171
[wikipedia]: https://en.wikipedia.org/wiki/Raft_(video_game)
