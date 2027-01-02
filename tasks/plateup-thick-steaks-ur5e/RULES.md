# Rules of PlateUp!, plateup-thick-steaks

The player runs a small restaurant alone: takes orders, cooks, and carries dishes to the tables. In this part two tables of two guests order thick cut steaks at the same time, and the kitchen has the two starter hobs of the first day. A thick steak takes long to cook, and a table that has one dish waits only a short time for the other. The round ends when every guest has eaten as ordered, or when a table runs out of patience, which loses the run in the game.

## Rules

Game times are for one player. All times here are 4 times as long, because the robot is slower than the cook of the game.

The round stands for a later day of a run that began with steaks: the two starter hobs are those of the first day and were never replaced, and thick cut steaks come from a card that is chosen later. Here they are the only dish.

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `thinking` | A group sits down | It can order after this time | 2.5 s | [wiki, Customers](https://wiki.plateupgame.com/gameplay/Customers) | 10 s | one factor |
| `order patience` | A table is ready to order | It waits this long, then the run is lost | 200 s | the same page | 800 s | one factor |
| `food patience` | The order is taken | The first dish has to come within this time, or the run is lost | 120 s | the same page and [Multiplayer](https://wiki.plateupgame.com/gameplay/Multiplayer) | 480 s | one factor |
| `delivery patience` | The first dish is on the table | The rest has to come within this time, or the run is lost | 23.1 s | measured, see below. The wiki gives 20 s and 2.7 s for the delivery | 92.4 s | one factor |
| cooking | A steak lies on a hob | It turns rare, medium, well done, and burnt | 10, 18, 26, 34 s at speed 1 | [wiki, Steak](https://wiki.plateupgame.com/recipes/Steak) | 53.3, 96, 138.7, 181.3 s | speed of the hob and one factor |
| speed of the hob | | A starter hob cooks at 0.75 of the normal speed | 0.75 | [wiki, Starter Hob](https://wiki.plateupgame.com/appliances/StarterHob). Measured: 0.75 | 0.75 | |
| off the hob | A steak is taken away | It stays as it is | | measured: seen on a counter | the same | |
| washing | The robot moves the brush over a dirty dish in the sink | The dish is clean after this time. A pause does not undo what is done | 2.66 s | [wiki, Starter Sink](https://wiki.plateupgame.com/appliances/StarterSink), "2.66 seconds to clean a dirty plate". Its speed of 0.75 is in the number | 10.64 s | one factor |
| `clean dish` | A dirty dish with a steak reaches a table | No guest takes it | | [wiki, Plates](https://wiki.plateupgame.com/appliances/Plates), "must be clean" to be used again. Here a steak can lie in a dirty dish, but nobody eats it | the same | |
| dirty dishes | The round starts | Two of the four dishes are dirty and stand in the sink | | own choice: they are left from guests who sat here before. In the game plates get dirty when guests have eaten | 2 | |
| `right dish` | A dish reaches a table | A guest takes it only if it is done as ordered | | own reading of "Cook steaks multiple times to match the order" on the page Steak | the same | |
| price | A table has everything | It pays 5 coins for each steak | 5 | wiki, Steak | 5 | |
| one steak for one guest | A dish is taken | Its steak is gone | | own reading | the same | |
| one hob, one steak | A second steak lies on a hob | Only the first one cooks | | own reading: the game puts one thing on a hob | the same | |
| hobs | The day starts | The kitchen has two starter hobs | 2 | wiki, Steak and Starter Hob | 2 | |

### Measured in recordings of the original

One player, 30 pictures a second. From the picture in which the first of two guests gets the dish to the first darker picture of "Game Over":

| Recording | Day | Seconds |
|---|---|---|
| [7YI96Tf60EY](https://archive.org/details/youtube-7YI96Tf60EY), about 1:38:00 | 2, pizza | 23.1 |
| [IhjplyK7c-M](https://archive.org/details/youtube-IhjplyK7c-M), about 1:34:10 | 1, dumplings | 23.1 |
| [DHmn6cFGJyI](https://archive.org/details/youtube-DHmn6cFGJyI), about 23:55 | 3, dumplings | 21.0, the reason is not known |

Raw meat of the plain kind turned rare after 6.67 s and 6.66 s on a starter hob, and medium 2.70 s later. This is in the second recording, [IhjplyK7c-M](https://archive.org/details/youtube-IhjplyK7c-M), day 1, two pieces that go on the hob at about 1:33:32 and 1:33:46. The wiki gives 5 s and 2 s at speed 1, which is 6.67 s and 2.67 s at 0.75.

## Kept, changed, left out

One line for every thing, goal, and mechanic of the game that touches this part.

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Guests come in groups and sit down at a table together | Kept | Two groups of two |
| A group thinks first, and only then wants to order | Kept | |
| The cook goes to each table to take its order | Kept | The robot presses a button on the table, the player a key beside it |
| The order of a table is shown once it is taken, one dish for each guest | Kept | |
| Patience of a table in all its phases | Kept | It is the clock of this part |
| One table without patience loses the whole run | Kept | |
| Two starter hobs, slower than others, with room for one steak each | Kept | |
| A steak gets rare, medium, well done, and burnt, and only while it lies on a hob | Kept | |
| Steaks are served as they were ordered, each on a plate | Kept | |
| A dirty plate has to be washed before it is used again | Kept | Two dishes are still dirty from the guests before. From a dish of this round no second guest eats, and it cannot be washed for this round |
| Every steak brings coins | Kept | |
| Washing up at the sink | Changed | The player holds a button, and the robot moves a brush over the dish with its hand |
| The plate | Changed | It has a handle that the gripper can hold |
| A steak on a plate cannot be cooked any further ([wiki, Steak](https://wiki.plateupgame.com/recipes/Steak)) | Changed, own choice | Here it can go from a dish back onto a hob, because the dishes are the only place where the robot parks a hot steak. Neither the winning nor the losing plan does this |
| Raw meat comes from an appliance, one piece at a time | Changed | The four raw steaks of the round lie on the counter |
| Groups come one after the other during a day | Changed, own choice | Two groups come at once, so the decision is there from the first steak |
| Guests order rare steaks too | Left out | After a rare steak the partner can still be cooked in time, so the decision would not matter |
| A hob within two tiles of a table cuts its patience for the first dish by 20 % | Left out | The hobs stand farther away |
| A spoiled steak is thrown away and a new one is fetched | Left out | There are only the four steaks of the round, so a burnt one loses it |
| Mess on the floor | Left out | Not needed in one short service |
| Buying, cards, and the days of a run | Left out | This is one short service |
| Eating time | Left out | The round ends with the last dish |

That is 11 kept, 5 changed, and 6 left out.

## Scoring, start, and end

- Score of the game: coins, 20 in a complete round
- Benchmark score: orders taken, dishes washed, and dishes served, 8 in a complete round
- Start of a level: two groups have just sat down, all steaks are raw, both hobs are empty, two dishes are clean and two are dirty
- The level is completed when: all four guests have the steak they ordered
- The level is lost when: a table runs out of patience
- Time limit: none of its own. The patience of the tables is the clock of the game

## Other characters

The guests sit and do not move.

## What the player cannot do

- Throw. A dish, a steak, or the brush that leaves the robot and touches nothing for 0.07 s, a fall of 2.4 cm, is reported as `thrown`. It is not served and does not cook until the robot has lifted it again. Lifting a dish counts for the steak in it.
- Push a dish to a table. The counter and the tables do not touch, and neither do the two tables.
- Serve two steaks in one dish, or a dish that the robot still holds, or one that leans on something.
- Wash a dish by holding the brush still, outside the sink, upside down, or with a steak in the dish. The two fingers have to hold the brush from opposite sides, and it has to come 3 mm or more from where it was 0.1 s ago, which is 3 cm/s. A stop under 0.3 s ends nothing.
- Use a dish twice. A dish from which a guest has eaten goes to no other guest.
- Serve before the order is taken. Such a dish is not taken, and it has to be put down again. This is an own choice: how the game treats it was not checked.

Own choices of this version: a steak also cooks while the robot still holds it on the hob, a steak may be laid into a dish that already stands on a table, and a dish may hang over the edge of a table as long as its middle is above it.

What the player can do, and the robot too: take a steak off the hob early and park it, cook ahead of the orders, and hold a finished dish back. Parking differs in one point: the player needs a free counter for a steak that has to cook on, because a steak on a plate is done, and the robot parks it in a dish. Holding the first dish of a table back until its partner is done also wins with the cooking order of the losing plan. So the losing plan loses by two things together, its cooking order and the habit of serving at once, which both plans share. Both also wash the dishes in the same way, whenever nothing else can be done.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning | Cooks both steaks of a table, then those of the next | not played in the original | by the rules alone, see `tests/test_rules.py` |
| Losing | Cooks one steak for every table first, then the partners | The three recordings above show this end: one guest has a dish, the partner's is not ready, and the run is lost | by the rules alone |
| Shortcut | Serves raw steaks | not played in the original | by the rules alone |

## Not found, or sources disagree

- No recording of a thick steak on a hob was found. Of the 133 recordings in the list only 3 were looked at. Its times come from the wiki alone. Those of the plain steak on the same page agree with the recording.
- The bar over the table is empty about 19 s after the first dish, and the run ends about 4 s later. The time here is the one to the end of the run.
