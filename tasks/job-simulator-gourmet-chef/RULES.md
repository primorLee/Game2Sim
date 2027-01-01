# Rules of Job Simulator, job-simulator-gourmet-chef

In Job Simulator (Owlchemy Labs, 2016), robots of the future show a human what it was like to have a job. In the Gourmet Chef job the player stands in a restaurant kitchen, customers come to the counter and say what they want, and the player cooks it with the stove, the fridge, and the food at hand, and hands it over. This task keeps one order of one customer: a slider burger of a bun, a patty, and two toppings that the ticket names. The patty has to be cooked on the stove, and it burns if it stays there too long.

> **Sources are not verified.** The automated session that wrote this page could not open web pages: its requests were denied. The rules marked *source, unverified* come from memory of the game and of the pages listed under Sources. Before the pull request is marked ready, a person should open those pages, or play the job, and correct this table. Every number is an own choice, because the game shows doneness by colour and gives no number.

## Rules

| Rule | When this happens | This changes | In the game | Source | Here | Why it differs |
|---|---|---|---|---|---|---|
| R1 | A customer comes to the counter | The order is given | the customer says what it wants, and some orders name ingredients | source, unverified: [Gourmet Chef](https://jobsimulator.fandom.com/wiki/Gourmet_Chef) | a ticket: bun, patty, and two of cheese, tomato, lettuce, onion. The HUD shows it | A ticket is what a robot can read. Six pairs of toppings, chosen by the seed |
| `stove_needs_switch` R2 | Food lies on a burner of the stove | It cooks only while the stove is switched on | the stove has knobs that turn the burners on | source, unverified: [Gourmet Chef](https://jobsimulator.fandom.com/wiki/Gourmet_Chef) | a flat griddle, switched by a push button on the stove. Each press toggles it | A button stands in for a knob, see Kept, changed, left out |
| R3 | Raw food lies on the hot stove | It cooks, and its colour changes to brown | raw, then cooked | source, unverified: [Gourmet Chef](https://jobsimulator.fandom.com/wiki/Gourmet_Chef) | the patty is cooked after 25 s on the hot griddle, in total over all visits | Own choice of the time. One point, as a scored sub-goal |
| `food_burns` R4 | Cooked food stays on the hot stove | It burns and turns black | cooked, then burnt | source, unverified: [Gourmet Chef](https://jobsimulator.fandom.com/wiki/Gourmet_Chef) | burnt after 55 s on the hot griddle, 30 s after it is cooked. There is one patty, so a burnt patty ends the round as failed | Own choice of the times, and of ending the round: the game lets the player go on and serve something else. **This is the tested rule** |
| `exact_order` R5 | The robot rings the bell | The customer takes the tray and judges it | the customer reacts to what is handed over | source, unverified: [Gourmet Chef](https://jobsimulator.fandom.com/wiki/Gourmet_Chef) | accepted only with every item of the ticket on the tray and nothing else | Own choice: the game is lenient and often only comments. A benchmark needs a clear end |
| `raw_rejected` R6 | The tray has a raw patty when the bell rings | The customer sends it back | — | own choice | order rejected, round failed | Makes cooking matter. The shortcut tests it |
| R7 | An item of the ticket is put on the tray | One point, once per item | — | own choice | 1 point each, 4 in all | Scored sub-goals, as the Skill asks |
| R8 | The customer accepts the order | One point, and the round is won | the customer leaves happy, the next one comes | source, unverified: [Job Simulator](https://en.wikipedia.org/wiki/Job_Simulator) | 1 point, completed | One order per round |
| `customer_patience` R9 | 600 s have passed without a served order | The customer leaves, the round times out | the job has no clock that ends it | own choice | 600 s, a timeout | So that every trial ends. The winning plan needs about 205 s |

The score of a winning round is 6: four items on the tray, the cooked patty, and the served order. The losing plan scores 1 or 2 before its patty burns, and the shortcut 4.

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

## Other characters

None. The customer is not in the scene: it is the judge of the tray when the bell rings.

## Sources

- [Job Simulator, Wikipedia](https://en.wikipedia.org/wiki/Job_Simulator): the game, its four jobs, and its premise. Not opened during the build.
- [Gourmet Chef, Job Simulator Wiki](https://jobsimulator.fandom.com/wiki/Gourmet_Chef): the kitchen and its tasks. Not opened during the build.
