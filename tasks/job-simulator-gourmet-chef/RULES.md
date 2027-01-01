# Rules of Job Simulator, job-simulator-gourmet-chef

In Job Simulator (Owlchemy Labs, 2016), robots of the future show a human what it was like to have a job. In the Gourmet Chef job the player stands in a restaurant kitchen, customers come to the counter and say what they want, and the player cooks it with the stove, the fridge, and the food at hand, and hands it over. This task keeps one order of one customer: a slider burger of a bun, a patty, and two toppings that the ticket names. The patty has to be cooked on the stove, and it burns if it stays there too long.

> **Sources are not verified.** The automated session that wrote this page could not open web pages: its requests were denied. The rules marked *source, unverified* come from memory of the game and of the pages listed under Sources. Before the pull request is marked ready, a person should open those pages, or play the job, and correct this table. Every number is an own choice, because the game shows doneness by colour and gives no number.

## Rules

| Rule | When this happens | This changes | In the game | Source | Here | Why it differs |
|---|---|---|---|---|---|---|
| R1 | A customer comes to the counter | The order is given | the customer says what it wants, and some orders name ingredients | source, unverified: [Gourmet Chef](https://jobsimulator.fandom.com/wiki/Gourmet_Chef) | a ticket: bun, patty, and two of cheese, tomato, lettuce, onion. The HUD shows it | A ticket is what a robot can read. Six pairs of toppings, chosen by the seed |
| `stove_needs_switch` R2 | Food lies on a burner of the stove | It cooks only while the stove is switched on | the stove has knobs that turn the burners on | source, unverified: [Gourmet Chef](https://jobsimulator.fandom.com/wiki/Gourmet_Chef) | a flat griddle, switched by a push button on the stove. Each press toggles it | A button stands in for a knob, see Kept, changed, left out |
| R3 | Raw food lies on the hot stove, touching the griddle and upright | It cooks, and its colour changes to brown | raw, then cooked | source, unverified: [Gourmet Chef](https://jobsimulator.fandom.com/wiki/Gourmet_Chef) | the patty is cooked after 25 s on the hot griddle, in total over all visits | Own choice of the time. One point, as a scored sub-goal |
| `food_burns` R4 | Cooked food stays on the hot stove | It burns and turns black | cooked, then burnt | source, unverified: [Gourmet Chef](https://jobsimulator.fandom.com/wiki/Gourmet_Chef) | burnt after 55 s on the hot griddle, 30 s after it is cooked. There is one patty, so a burnt patty ends the round as failed | Own choice of the times, and of ending the round: the game lets the player go on and serve something else. **This is the tested rule** |
| `exact_order` R5 | The robot rings the bell | The customer takes the tray and judges it | the customer reacts to what is handed over | source, unverified: [Gourmet Chef](https://jobsimulator.fandom.com/wiki/Gourmet_Chef) | accepted only with every item of the ticket on the tray and nothing else | Own choice: the game is lenient and often only comments. A benchmark needs a clear end |
| `raw_rejected` R6 | The tray has a raw patty when the bell rings | The customer sends it back | — | own choice | order rejected, round failed | Makes cooking matter. The shortcut tests it |
| R7 | An item of the ticket is put on the tray | One point, once per item | — | own choice | 1 point each, 4 in all | Scored sub-goals, as the Skill asks |
| R8 | The customer accepts the order | One point, and the round is won | the customer leaves happy, the next one comes | source, unverified: [Job Simulator](https://en.wikipedia.org/wiki/Job_Simulator) | 1 point, completed | One order per round |
| `customer_patience` R9 | 600 s have passed without a served order | The customer leaves, the round times out. A bell in the same step is too late | the job has no clock that ends it | own choice | 600 s, a timeout | So that every trial ends. The winning plan needs about 205 s |

A winning round earns 6 points: four items on the tray, the cooked patty, and the served order, a benchmark score of 100. The losing plan earns 2 before its patty burns (33.3), and the shortcut 4 (66.7).

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Orders of customers at the counter | Kept, as one ticket per round | One order is the part of the catalog |
| Cooking on the stove, raw to cooked to burnt | Kept | The decision of the task: stay at the stove or leave it |
| Knobs of the stove | Changed: a push button that toggles the griddle | Turning a knob with a two-finger gripper is a task of its own |
| Pans | Left out: the patty lies on a flat griddle | Handling a pan with food in it is left for another task |
| Stacking a burger in the hand, the bread that closes it | Changed: the items lie side by side on a tray | Stacking soft food is not the decision of this task |
| Fridge, microwave, sink, and other jobs of the kitchen | Left out. A fridge and a sink are in the scene, not used | One part only |
| Throwing food, the humour of the robots | Left out | — |
| The voices and faces of the customers | Changed: a ticket on the HUD, and a bell to serve | The robot reads the ticket. The bell says "ready" as handing over does |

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

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning | Switches the stove on, lays the patty on the griddle, waits next to it until it is cooked, puts it on the tray, then fetches the bun and the two toppings of the ticket, and rings the bell | order accepted, 6 points, 204 to 208 s | 16 seeds of the table and 16 new seeds, all won |
| Losing | The same, except that it leaves the patty on the griddle and fetches the bun and the toppings meanwhile | the patty burns at 96 to 101 s while the robot is away, 2 points. With `food_burns` off: accepted in all 16 | 16 seeds, all lost |
| Shortcut | Does not switch on the stove: it puts the raw patty on the tray with the rest and rings the bell | order rejected, 4 points. With `raw_rejected` off it completes, with `served_raw` in the trace (`results/extra/shortcut-off-raw_rejected-1.jsonl`) | 16 seeds, all lost |

## Not found, or sources disagree

The session could not open any web page, so no rule here was checked against a source during the build. From memory: how exactly customers in the Gourmet Chef job judge food, whether raw or burnt food is refused, and how many seconds cooking and burning take. Assumed instead: a strict customer, and the times in the table above, all marked own choice.

## Sources

- [Job Simulator, Wikipedia](https://en.wikipedia.org/wiki/Job_Simulator): the game, its four jobs, and its premise. Not opened during the build.
- [Gourmet Chef, Job Simulator Wiki](https://jobsimulator.fandom.com/wiki/Gourmet_Chef): the kitchen and its tasks. Not opened during the build.
