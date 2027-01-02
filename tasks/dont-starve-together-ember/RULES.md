# Rules

## Kept, changed, left out

[Campfire refuelling](https://dontstarve.wiki.gg/wiki/Campfire/DST) and [danger in darkness](https://dontstarve.wiki.gg/wiki/Charlie/Darkness) motivate the scenario. All numerical values below are original benchmark settings. They are not asserted to be game constants. Gathering, crafting, player combat and alternative light sources are omitted to isolate delivery order.

## Scoring, start, and end

Start with six campers and deadlines of 40, 72 and 98 seconds. Every camp needs two deliveries because one log adds 105 seconds and dawn is at 212 seconds. Unequal deadlines create a conflict between distance and urgency.

A delivery needs contact with both finger pads, a lift above 0.30 m, transport above 0.29 m at arrival and a release within 0.20 m horizontally of the target and below 0.17 m. Each log counts once. Invalid deliveries fail the simulation checks.

The first expired camp loses two people and ends the trial. Success requires reaching dawn. Source score counts survivors, and benchmark score is elapsed simulation time divided by 212, capped at one. Disabling fire_expiry suppresses termination and the loss of campers. Deadlines still advance, and the nearest policy is unchanged. The attack animation adds no simulated survival time.
