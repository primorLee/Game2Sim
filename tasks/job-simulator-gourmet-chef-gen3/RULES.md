# Rules of Job Simulator, job-simulator-gourmet-chef-gen3

In Job Simulator (Owlchemy Labs, 2016), robots of the future show a human what it was like to have a job. In the Gourmet Chef job the player stands in a restaurant kitchen, orders arrive on paper tickets, and the player cooks them with the stove, the fridge, and the food at hand, and serves a plate by ringing a bell. This task keeps one order of one customer: a slider burger of a bun, a patty, and two toppings that the ticket names. The patty has to be cooked on the stove, and it burns if it stays there too long.

> **How the sources were checked.** The session that built this task could not open web pages itself. A second assistant (Codex, with web search) looked up the job on 1 January 2027, and its report, with quotes, is summarised under Sources. Henry Shen reviewed the task and its sources before submission; the job was not played for this task. Rules marked *source* rest on that report; rules marked *source, unverified* were not found in it. Every number is an own choice: no source gives a number for cooking or burning, and the game has no time limits or fail states.

## Rules

| Rule | When this happens | This changes | In the game | Source | Here | Why it differs |
|---|---|---|---|---|---|---|
| R1 | A customer's order comes in | The order is given | orders come on paper slips from an order wheel, and a screen says what the current order needs. Sandwiches are among the dishes | source: [TIME](https://time.com/4259799/oculus-rift-virtual-reality-games/), [walkthrough](https://www.speedrun.com/job_simulator/guides/sx1gc), [achievement guide](https://achievementguides.com/guides/job-simulator) | a ticket: bun, patty, and two of cheese, tomato, lettuce, onion. The HUD shows it | One ticket per round. Six pairs of toppings, chosen by the seed |
| `stove_needs_switch` R2 | Food lies on the stove | It cooks only while the stove is on | the stove has a heat dial ("Turn the stove dial up to full"), and food goes straight onto the stove or grill | source: [walkthrough](https://www.speedrun.com/job_simulator/guides/sx1gc) | a flat griddle, switched by a push button on the stove. Each press toggles it | A button stands in for the dial, see Kept, changed, left out |
| R3 | The raw patty lies on the hot stove, touching the griddle and upright | It cooks, and its colour changes to brown. The other foods do not cook | food cooks on the stove | source: [walkthrough](https://www.speedrun.com/job_simulator/guides/sx1gc) | the patty is cooked after 25 s on the hot griddle, in total over all visits | Own choice of the time. One point, as a scored sub-goal |
| `food_burns` R4 | The cooked patty stays on the hot stove | It burns and turns black | food can burn: a reviewer "made sure that the ingredients weren't burnt", and a robot chef comments on overcooked food. Kitchen fires happen and there is an extinguisher. That burnt food turns black was not found | source: [review](https://wegotthiscovered.com/gaming/job-simulator-review/), [walkthrough](https://www.speedrun.com/job_simulator/guides/sx1gc) | burnt after 55 s on the hot griddle, 30 s after it is cooked. There is one patty, so a burnt patty ends the round as failed | Own choice of the times, of the colour, and of ending the round: the game has no fail states. **This is the tested rule** |
| `exact_order` R5 | The robot rings the bell | The customer takes the tray and judges it | plated food is served by ringing the bell. Orders name ingredients, but players may choose others, and a routine rejection of wrong food was not found | source: [walkthrough](https://www.speedrun.com/job_simulator/guides/sx1gc), [Giant Bomb](https://wiki-origin.giantbomb.com/wiki/Games/Job_Simulator_The_2050_Archives) | accepted only with every item of the ticket on the tray and nothing else | Own choice: the game is lenient. A benchmark needs a clear end |
| `raw_rejected` R6 | The tray has a raw patty when the bell rings | The customer sends it back | not found | own choice | order rejected, round failed | Makes cooking matter. The shortcut tests it |
| R7 | An item of the ticket is put on the tray | One point, once per item | — | own choice | 1 point each, 4 in all | Scored sub-goals, as the Skill asks |
| R8 | The customer accepts the order | One point, and the round is won | the next task of the job follows | source, unverified | 1 point, completed | One order per round |
| `customer_patience` R9 | 600 s have passed without a served order | The customer leaves, the round times out. A bell in the same step is too late | "No time limits or fail states" (the developers) | source: [GDC 2017 talk, p. 31](https://media.gdcvault.com/gdc2017/Presentations/Schwartz_Spatial%20Storytelling.pdf#page=31), [PC Gamer](https://www.pcgamer.com/12-awesome-new-valve-htc-vive-demos-we-played/) | 600 s, a timeout | Own choice, so that every trial ends. The winning plan needs about 205 s |

A winning round earns 6 points: four items on the tray, the cooked patty, and the served order, a benchmark score of 100. The losing plan earns 2 before its patty burns (33.3), and the shortcut 4 (66.7).

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Orders of customers at the counter | Kept, as one ticket per round | One order is the part of the catalog |
| Cooking on the stove, raw to cooked to burnt | Kept | The decision of the task: stay at the stove or leave it |
| The heat dial of the stove | Changed: a push button that toggles the griddle | Turning a dial with a two-finger gripper is a task of its own |
| Pots and the pot setting of the stove | Left out: the patty lies on a flat griddle, as food lies on the stove or grill in the game | Soup and pots are other tasks of the job |
| Stacking a burger in the hand, the bread that closes it | Changed: the items lie side by side on a tray | Stacking soft food is not the decision of this task |
| Fridge, microwave, sink, fires and the extinguisher, and the other dishes | Left out. A fridge and a sink are in the scene, not used | One part only |
| Throwing food, the humour of the robots | Left out | — |
| The tickets, the screen, and the bell | Kept: the ticket is on the HUD, and the bell is a push button | The robot reads the ticket |

## Scoring, start, and end

- Score of the game (`source_score`): orders served, 1 or 0. The game keeps no other score in this job
- Benchmark score (`benchmark_score`): own points as a share of 6, from 0 to 100. One point for each item of the ticket put on the tray (4), one for the cooked patty, one for the served order. Own choice, so that the sub-goals count
- Start of a level: the robot stands in the middle of the kitchen, the stove is off, the patty is raw, and the six foods lie on the pantry counter in an order that the seed mixes. The ticket names the bun, the patty, and two toppings
- The level is completed when: the bell rings, the tray holds exactly the items of the ticket, and the patty on it is cooked, not raw and not burnt (`order_accepted`)
- The level is lost when: the patty burns on the griddle (`patty_burnt`), or the customer sends the tray back (`order_rejected`: an item missing, one too many, or a raw or burnt patty)
- Time limit: 600 s of patience, then `customer_left` with `timed_out`. Own choice, the game has none

## Other characters

None. The customer is not in the scene: it is the judge of the tray when the bell rings.

## What the player cannot do

Serving a raw patty. In the game a player may hand over anything; here the customer sends a raw patty back (`raw_rejected`). If that rule is switched off, the trace has `served_raw`, which `task.json` lists under `prohibited_events`, so check 3 would catch a shortcut that wins by it. Nothing else is forbidden: the robot may touch, push, and carry anything it reaches.

## Robots

Three robot models play this level, each in a task folder of its own: a Franka Emika Panda with the Franka Hand ([`job-simulator-gourmet-chef`](../job-simulator-gourmet-chef)), a Universal Robots UR5e with a Robotiq 2F-85 ([`job-simulator-gourmet-chef-ur5e`](../job-simulator-gourmet-chef-ur5e)), and a Kinova Gen3 with 7 joints and a Robotiq 2F-85 ([`job-simulator-gourmet-chef-gen3`](../job-simulator-gourmet-chef-gen3)). Each plays every trial alone, with the same kitchen, rules, seeds, plans, and clock. The folders differ only in `env/robot.py`, `env/assets.json`, `task.json`, and the pages.

- Time factor: 1 for all three. They drive and move their hands with the same speeds, and the times of cooking and burning and the patience of 600 s are the same. A round of the UR5e takes about 8 s longer, because its hand starts each reach from a carrying pose nearer the base
- What had to change in the scene: nothing in the kitchen, on the counters, or on the stove, and the robot stands at the same places. On the base, the column that carries the arm stands 0.15 m ahead of the middle and is 0.30 m high for the Panda and the UR5e, and 0.30 m ahead and 0.45 m high for the Gen3, whose links are shorter, so that its wrist keeps away from its limits over the counters. Each robot has its own carrying pose. The Panda and the Gen3 carry the point between the fingers 0.53 m ahead of the middle of the base and 1.07 m up, the UR5e 0.35 m ahead and 1.15 m up, because there its forearm would hide the food in front of the base from the head camera
- What is the robot's own: the hand and the grip. The Panda opens to 80 mm and squeezes with up to 70 N, as its data sheet says. The 2F-85 opens to 85 mm and keeps the actuator of Menagerie. On all three the point that the skills aim with lies between the finger pads, 9 mm above their tips. The servos of the Gen3 in Menagerie are damped less, see `env/robot.py` of its folder

## Plans

| Plan | What it does | Result in the game (here: in the simulation, the game was not played) | Rounds played |
|---|---|---|---|
| Winning | Switches the stove on, lays the patty on the griddle, waits next to it until it is cooked, puts it on the tray, then fetches the bun and the two toppings of the ticket, and rings the bell | simulation: order accepted, 6 points, 204 to 208 s | 16 seeds of the table and 16 new seeds, all won |
| Losing | The same, except that it leaves the patty on the griddle and fetches the bun and the toppings meanwhile | simulation: the patty burns at 96 to 101 s while the robot is away, 2 points. With `food_burns` off: accepted in all 16 | 16 seeds, all lost |
| Shortcut | Does not switch on the stove: it puts the raw patty on the tray with the rest and rings the bell | simulation: order rejected, 4 points. With `raw_rejected` off it completes, with `served_raw` in the trace (`results/extra/shortcut-off-raw_rejected-1.jsonl`) | 16 seeds, all lost |

## Not found, or sources disagree

Not found in the report of the web search: whether burnt food turns black, smokes, or catches fire by itself; whether customers refuse raw, burnt, or wrong food; any numbers for cooking or burning; a count of burners or pans. Assumed instead: a strict customer, a black burnt patty, and the times in the table above, all marked own choice. The sources agree that the game has no time limits or fail states, so the patience, the failed order, and the ended round are own changes for a benchmark.

## Sources

Found by a web search of a second assistant (Codex) on 1 January 2027, with quotes in its report. Henry Shen reviewed the task and its sources before submission.

- [Walkthrough of Job Simulator, speedrun.com](https://www.speedrun.com/job_simulator/guides/sx1gc): tickets, the stove dial, food on the stove or grill, the sandwich and steak tasks, fires and the extinguisher, serving by ringing the bell, a robot chef's comment on overdone food.
- [TIME, prerelease demo](https://time.com/4259799/oculus-rift-virtual-reality-games/): "Snatch slips of paper off an order wheel".
- [Achievement guide](https://achievementguides.com/guides/job-simulator): "The screen always tells you what the current order needs".
- [Review, We Got This Covered](https://wegotthiscovered.com/gaming/job-simulator-review/): "made sure that the ingredients weren't burnt".
- [GDC 2017, Schwartz, Spatial Storytelling, p. 31](https://media.gdcvault.com/gdc2017/Presentations/Schwartz_Spatial%20Storytelling.pdf#page=31): "No time limits or fail states".
- [Giant Bomb](https://wiki-origin.giantbomb.com/wiki/Games/Job_Simulator_The_2050_Archives): players may choose any toppings within reach for the pizza.
- [Job Simulator, Wikipedia](https://en.wikipedia.org/wiki/Job_Simulator): the game and its jobs.
