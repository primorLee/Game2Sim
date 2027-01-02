# Rules of Job Simulator, job-simulator-breakfast-gen3

In the Gourmet Chef job, the first order is the Classic Breakfast: the player pulls the order ticket, turns on the grill, takes a strip of bacon and an egg from the cold shelf, cracks the egg onto the grill, fries both, puts them on the plate, and rings the bell that then comes up. Nothing is timed and nothing is lost. What is hard is the work of the hands: a dial, a drawer, a thin strip, an egg that has to break where it should, and food that may only go onto the plate once it is cooked. The round ends when the bell is rung.

The game is Job Simulator by Owlchemy Labs (2016, later ports to PS VR and Quest). Nobody on the team owns it, so every number of the game was measured from a recording or taken from the pages below. The main recording is the [Gourmet Chef job on Quest 2 by JD Quad][jd] (uploaded 28 July 2021). Times such as 1:02.1 refer to it, read at 25 frames per second from a 720p copy. All pages were opened on 1 January 2027.

## This folder

This folder plays the level of [job-simulator-breakfast](../job-simulator-breakfast/RULES.md) with another robot: a Kinova Gen3 arm with a Wonik Allegro Hand, a hand with four fingers, instead of the Franka Panda with its gripper. The rules, the seeds, the score, and the two plans are the same. The time factor is **1.1** instead of 1, see below. The scene had to change in three places, all for this robot: its arm is shorter, the finger tips of the hand are round, and its thumb and curled ring finger take more room than the two jaws of a gripper:

- **The arm stands 7 cm further forward**, at x = 0.07 m. From the place of the Panda, the Gen3 cannot reach 10 cm above the tab of the ticket, 0.70 m away. With the base 4 cm forward the hand still misses that point by 7 mm, at 6 and 8 cm it reaches every station, at 10 cm it loses the dial (**measured** with the model).
- **The cabinet of the cold drawer is 8 cm wider**, x from 0.12 to 0.44 m instead of 0.16 to 0.40 m, and the food lies further apart in it: the egg cup at x = 0.35 m and 2 cm further in (0.32 m before), the bacon at x = 0.23 m (0.235 m before). Otherwise the thumb and the curled ring finger hit the walls of the drawer and the cup.
- **The bacon strip is 1.5 cm thick** instead of 1 cm. The round tips, 12 mm in radius, touch a strip 1 cm thick only at its upper edges and roll over it. With 1 cm, the best setting of the pinch served 12 of 16 winning trials; with 1.5 cm, 16 of 16 (**measured**).

## Rules

The Source column says where the number of the game comes from:

- **source**: the linked page says it.
- **measured**: read from the recording, with the time in it.
- **own choice**: the game has no such rule or we found no number, so this one is ours.

If the number here differs, the last column gives the reason. All times of the game are multiplied by one factor, $\lambda = T_r / T_g$: the winning plan with the robot over the same plan in the recording, from pulling the ticket to pressing the bell. The robot, a Kinova Gen3 with an Allegro Hand, needs $T_r$ = 60.1 s (mean of the build seeds 20 to 35, `python -m env.time_factor`). The player needs 61 s, of which 6.5 s (0:43.5 to 0:50) go to looking around the kitchen before the first step, so $T_g$ = 54.5 s. That gives **1.1** (**measured**), and all times of the game are multiplied by it. The Franka Panda of the first folder needs 52.0 s and uses 1. The Gen3 is slower mainly at each grasp: the hand closes its pinch over 0.4 s and waits 0.6 s until the round tips hold, and it lifts the food off its support slowly for the first centimetre.

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `ticket` | The order ticket is pulled | The order starts, and the board shows its first step | One pull. Orders wait until the player pulls the next ticket | **source**: [PC Gamer][pcg] ("you don't start until you grab another order"). **measured**: pulled at 0:35.5, board green at 0:36.5 | A ticket that sticks out of a slot is pulled out by 4 cm or more | The robot has to pull a real ticket. How far is our choice |
| `dial` | The dial of the grill is turned on | The grill gets hot | One turn | **measured**: dial turned at 0:41.0, green light at 0:42.0, steam at 0:42.5, board moves on at 0:43.5 | Turned by 60° or more | How far is our choice. A speedrun guide says to "max the stove dial" ([speedrun.com][sr], read only as a search snippet), so the dial may have levels. We found no effect of a level on the time, so here it is on or off |
| `bacon_cooked` | Bacon lies on the hot grill this long, added up | It is cooked, and its row of the board turns green | About 2 s | **measured**: 1:02.1 to 1:06.5. The player lifted the strip three times, so this is plus or minus 1 s | 2.2 s | Time factor 1.1 |
| `bacon_burnt` | Bacon lies on the hot grill this long, added up | It burns: black, with small flames | About 3.5 s | **measured**: black and burning at 1:10.6 | 3.85 s | Time factor 1.1 |
| `egg_crack` | A whole egg hits something this fast | It breaks, and a raw fried egg lies where it hit | Not found | **measured**: dropped onto the grill at 1:24.5, broken at 1:25.0. No page gives a speed | 1.0 m/s, a fall of about 5 cm | **own choice**: a drop cracks it, setting it down does not |
| `egg_cooked` | The cracked egg lies on the hot grill this long, added up | It is cooked, and its row turns green | About 2.5 s | **measured**: on the grill 1:25.0 to 1:26.5 and from 1:29.5, row green at about 1:30.5 | 2.75 s | Time factor 1.1 |
| `egg_burnt` | The cracked egg lies on the hot grill this long, added up | It burns | Not found. It is still golden after 6.5 s (1:34.5) | **own choice** | 8.8 s | 8 s, longer than the 6.5 s we saw, times the time factor 1.1 |
| `whole egg` | A whole egg lies on the hot grill | Nothing | Not found | **own choice** | It does not cook | The board asks for a fried egg. In the recording the egg breaks the moment it lands |
| `cooked_first` | The bacon and the egg lie on the plate, and the order has started | The bell comes up, but only if both are cooked or burnt. A raw one keeps it down | The bell comes up once all completed food lies on the plate. Undercooked egg or bacon keeps it down | **source**: [Steam discussion][bell1] (2017). **measured**: the egg goes onto the plate at 1:35.0 and the bell is up at 1:35.5 | The same | This is the rule that the shortcut tests |
| `bell down` | Food is taken off the plate while the bell is up | The bell goes down again | Taking the cup away hides the bell | **source**: [Steam discussion with a developer][bell2] (2019), about the cup of another order | The same | We assume the plate works like the cup |
| `burnt served` | Burnt food lies on the plate | It counts as done | Burnt eggs and bacon still complete the order | **source**: the [Classic Breakfast page of the wiki][wiki] (read only as a search snippet). **measured**: the bacon is black from 1:10.6 and the order is complete at 1:38.5 | The same | |
| `served` | The bell is pressed while it is up | The food leaves the plate, and the order is complete | One press | **source**: [Steam discussion with a developer][bell2] ("should ring if you press it like a button"). **measured**: pressed at 1:36.5, "TASK COMPLETE" at 1:38.5 | Pressed down by 5 mm or more | How far is our choice |
| `time_limit` | The clock reaches the limit | The trial ends as timed out | The game has no clock | none | 180 s | **own choice**, the same as for the Franka Panda of [job-simulator-breakfast](../job-simulator-breakfast/RULES.md): about 3 times its slowest win, 56.1 s. The slowest win of this robot on the build seeds 20 to 35 takes 64.3 s, so the limit is still 2.8 times that. The shortcut is never served, with or without it |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Ticket pulled from the wheel over the order window | Changed: a ticket pulled out of a slot on the counter | A fixed arm cannot reach over its head. The action, a pull, stays |
| Instruction board with its rows | Kept, as the score of the game | The policy gets it as numbers, as a player sees it |
| Grill dial on the front of the grill | Changed: a dial with an upright axis beside the grill | The hand turns it from above |
| Cold shelf with a door ("Shelf-O-Matic COLD") | Changed: a cold drawer that is pulled open by its handle | A fixed arm reaches into a drawer from above. Both are opened by pulling a handle |
| One strip of bacon, one egg | Kept (measured: one of each, two rows on the board) | |
| Bacon strip | Changed: a thick-cut strip of 12 by 3 by 1.5 cm, 20 g | A thin strip cannot be picked off a flat grill by two fingers, and the round tips of the Allegro Hand need 1.5 cm, see above |
| Egg cracked by dropping it onto the grill | Kept | |
| Two loose halves of the shell fly off when the egg cracks. Nothing asks the player to peel or clear them (**measured**: at 1:25.1 the halves come off the fried egg, one lies on the yolk until the player knocks it off while lifting the egg at 1:27.5, the other stays on the grill and burns) | Left out: the whole egg vanishes with its shell, and only the fried egg appears | They count for nothing on the board, and the plated egg was clean. We found nothing on whether a shell on the plate keeps the bell down. They may come back as loose pieces |
| Fried egg | Changed: touched as a block of 7 by 6 by 1.5 cm, 45 g, drawn as a round egg | A round disc is held at two points and swings out of the fingers (measured in step 2) |
| Cooking and burning by time on the hot grill | Kept. The times of the game are multiplied by the time factor 1.1 | |
| Plate, bell, serving | Kept. The bell comes up and goes down by the rules | |
| The player may walk around the kitchen | Changed: the arm stands still, and the stations stand within its reach | The player mostly stands at one place, with the stations to the left and right ([MCV UK][mcv], the developers) |
| Customers, JobBot, dialogue, music | Left out | No effect on this order |
| The other 16 or so orders, and the sink, toaster, blender, microwave, pantry | Left out | Not part of this order |
| Flames on burnt bacon, fire extinguisher | Left out | We saw no effect of the flames. They may come back as a look |

## Scoring, start, and end

- Score of the game: rows of the instruction board that are green, 0 to 4: the ticket, the grill, the bacon, the egg
- Benchmark score: none
- Start of a level: the ticket sits in its slot, the grill is off, the drawer is closed with one strip of bacon and one egg in a cup inside, and the plate stands on the counter. The arm stands in its ready pose with the hand open. The seed moves the food in the drawer, the plate, and the slot of the ticket a few centimetres
- The level is completed when: the bell is pressed while it is up
- The level is lost when: never. The game has no way to lose this order
- Time limit: 180 s, added by us, because a trial has to end: about 3 times the slowest win of the Franka Panda, and 2.8 times the slowest of this robot on the build seeds

## Other characters

None. The customer of the order is not in the scene.

## What the player cannot do

We found nothing that the game forbids. Throwing food or dropping it only brings a remark from a robot ([PC Gamer][pcg]). So `task.json` lists no prohibited events.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning, `win` | Pulls the ticket, turns on the grill, opens the drawer, lays the bacon on the grill, drops the egg onto the grill from 8 cm, waits until both are cooked, puts both onto the plate, and presses the bell | Complete: the recording shows the same steps, 0:35.5 to 1:38.5 | 0, nobody on the team owns the game |
| Shortcut, `shortcut` | Pulls the ticket and opens the drawer, but puts the raw bacon straight onto the plate, drops the egg onto the plate so that it cracks there raw, and presses where the bell comes up | Not complete, because raw food keeps the bell down ([Steam discussion][bell1]) | 0 |

## Not found, or sources disagree

- No page gives a cooking time. The times are measured from one recording, with an uncertainty of about 1 s, because the player kept lifting the bacon.
- No page says how hard an egg has to hit to break, whether a whole egg cooks on the grill, or whether it breaks on other surfaces. We chose: 1.0 m/s on any surface, and no cooking while whole.
- The dial may have levels. We found no effect, so it is on or off.
- We do not know whether the steps of the board must come in order. Here a step turns green whenever its condition holds after the ticket is pulled.
- We do not know whether extra food on the plate matters. Here it does not.
- Pages about the whole job disagree on how many orders it has (16, 17, or 18). This does not touch the first order.

[jd]: https://www.youtube.com/watch?v=50Oezvn7EuY
[pcg]: https://www.pcgamer.com/job-simulator-2/
[bell1]: https://steamcommunity.com/app/448280/discussions/0/3183345176712663317/
[bell2]: https://steamcommunity.com/app/448280/discussions/0/2646360366312221284/
[wiki]: https://jobsimulator.fandom.com/wiki/Classic_Breakfast
[sr]: https://www.speedrun.com/job_simulator/guides/sx1gc
[mcv]: https://mcvuk.com/development-news/unity-focus-overcoming-vr-design-quirks-in-job-simulator/
