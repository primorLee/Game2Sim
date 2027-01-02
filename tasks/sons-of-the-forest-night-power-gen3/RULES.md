# Night power at a forest camp

The player wants five lights that work after sunset. Both panels produce power while the sun is up. One charged battery is available. Only one panel feeds the lighting rail. Closing the switch also powers three hanging work lights. Watch the bulbs dim, then disconnect the spare lights before the circuit trips.

## Rules

[Endnight's Patch 11](https://store.steampowered.com/news/posts/?enddate=1694734411&feed=steam_community_announcements) explains the overnight battery requirement, grid limits and panel wiring. Find “Patch 11” and “large battery” on that page. The distinction between connected and disconnected branches comes from the wire topology. The layout and timing below are specific to this benchmark.

| Trigger | Effect | Source value or evidence | Simulation and rationale |
|---|---|---|---|
| Panel wired to a grid | Daylight feeds that grid | Patch 11, wired grids | Two isolated circuits, one lamp rail and one spare load terminal. The extra circuit creates a controlled choice. |
| Sunset | Generation falls to zero | Patch 11, night lighting needs a large battery | Twelve seconds of daylight after activation, including a three-second fade, followed by a five-second continuous night test. A blackout allows up to 16 seconds for repair. Both times are our choices to expose the change quickly. Disabling `sunset` keeps solar output on, leaving the clock and scoring unchanged. |
| Storage installed | Battery supplies only its own branch | Patch 11, battery requirement | A charged pack has 30 lamp-seconds. The connected load draws five per second after dark when isolated. A full night leaves five, shown as 17%. The scale is illustrative. |
| Module is seated | Release makes electrical contact persistent | Physical adaptation | Base on the assigned conductive pad for 150 ms, lateral error below 6 mm, bottom height within 1 mm of the 0.6 mm pad, local vertical dot product above 0.998, no finger contact. These tolerances fit the 7 mm clearance. |
| Close the lead | A conductive path is available | Patch 11 allows panel connections with wires | Pull the captive connector at least 55 mm along a 64 mm rail with both fingers in contact at the threshold for 30 ms. A mechanical coupling deploys two hinged panels. Both must tilt at least 0.48 rad. This avoids handling loose wire. |
| Rotate the isolator | Disconnect the three extra work lights | Engineering adaptation | Turn the crank at least 1.04 rad on its 1.24 rad arc with the same two-finger dwell. Powering five sockets and three extra lamps together exceeds capacity. The reference plan turns the crank after activation. Earlier isolation also works. |
| Switch depressed | Latch on and begin the test | Physical adaptation | At least 30 ms of finger contact beyond 6 mm of spring travel. This filters a brush of the cap. |
| More than five loads draw power | Lamps dim, then the breaker trips | Patch 11 describes dimming before overload | One connected bulb counts as one unit. Ten continuous seconds above capacity trip the grid and extinguish every light. Returning to five loads cancels the timer. The threshold and delay are benchmark settings. |

## Kept, changed, left out

| In a camp power installation | In this workcell | Result |
|---|---|---|
| Put solar panels on a support or in the open | Pulling the plug deploys both hinged panels on existing stands | Changed |
| Collect a large battery in the world | A charged pack starts within reach | Left out |
| Connect the panel and the load with wire | A guided two-pin plug closes the cable run | Changed |
| A grid is defined by its connections | Follow the lead from a dock to the lamp rail | Kept |
| Connect storage to the grid needing it | Seat a battery on either branch | Kept |
| Add bulbs to a wired structure | Fit five separate modules in wired seats on a bench | Changed |
| Turn lights on | A spring switch starts the test and the crank sheds the auxiliary load | Changed |
| Daylight powers a connected grid | Both panels supply power before sunset | Kept |
| Solar production stops in the dark | At dusk the panels supply nothing | Kept |
| Night lighting needs storage on the same grid | Only the connected pack supplies this rail | Kept |
| Lights go dark without a working supply | The lamps extinguish and the watch resets on loss of supply | Kept |
| Time passes outdoors | The switch starts a compressed day and night | Changed |
| Heavy loads dim the lights or overload the grid | Eight loads dim the lamps. Sustained excess trips the grid | Kept |

Scope is the lighting job at an existing camp. The benchmark ends at the night check. This sandbox has no authored mission or point total for that job. The support frame is already built. Scavenging precedes this job. The wiring, battery, capacity limit and changes in brightness are the mechanics tested here.

The repair opportunity and the compressed clock are benchmark additions. Moving the same battery between docks restores power if the lamps, lead and load are valid. A blown breaker, lost lead, missing module on test or exhausted pack ends the run.

## Scoring, start, and end

The original activity has no published point total. `source_score` is a binary proxy for keeping the lights on, 1 on completion and 0 otherwise. Ten live marks are worth ten points each. Before activation, the lead and deployed panels count together, a pack on either dock counts once, and each separate seated lamp counts once. Removing a part also removes its mark. With the switch closed, lighting all five lamps adds one mark and keeping demand within capacity adds one. A blackout or trip drops the active score to zero. Only five continuous seconds in the night phase at safe load award the final mark and a win. The benchmark has a separate 180 s watchdog. The three auxiliary work lights add demand but earn no marks.

A wrong dock looks plausible by day. At sunset there is a 16 s repair window. Restoring power starts a fresh watch. Running out the window or ending the plan early fails. When the sunset rule is disabled, the clock still advances into the night test but generation continues. The normal score and timers still apply.

The bench starts with a disconnected pack, five loose bulbs and the connector withdrawn, the auxiliary bank connected and the test switch open. Paired seeds change only the visible circuit routes and their graph. Each new pair samples loose-part offsets within 9 mm of each axis. There are no other characters.

## What the player cannot do

A part falling 50 mm below the bench is logged as `part_lost` and fails. Triggering the switch with the pack resting near a dock but outside its contacts logs `unseated_test`. The circuit then goes dark at sunset. The separate diagnostic disabling `terminals` accepts a released pack at bench height within 97 mm, demonstrating why the contact requirement matters. It does not alter the normal task.

## Plans

| Plan | Shared manipulation sequence | Prediction |
|---|---|---|
| win | Connect the lead, dock the pack on the lamp branch, install five bulbs, press and shed the spare load | Five lamps stay on |
| lose | Change just the battery destination | Five lamps by day, zero at night |
| lose with sunset disabled | Repeat the other-dock trial | Daylight generation keeps all five on |
| shortcut | Stop 90 mm beside the lamp dock | A near miss supplies no power |
| overload | Keep all eight loads powered | Lights dim and trip before sunset |
| repair | Start on the wrong branch, regrasp the pack after blackout and move it to the wired dock | Supply returns and the five-second test restarts |

The original game was not run for this contribution. The number of devices, durations, press and fit tolerances are design choices, not measurements of the game.

## Robot variants

All three folders use the same seeds, physical task layout, rule timers, success thresholds and simulator clock (time factor 1.0). Policy computation pauses that clock. A model can take longer to reach a waypoint. The minimum commanded duration is the larger of the scripted duration and the largest absolute joint displacement times 2.25 s/rad. Gen3 also allows at least 3.8 s per metre of tool travel. The seven-axis arm uses the Menagerie force bounds of 105 Nm on the first four axes and 52 Nm on the remaining three. Continuous joints use a ±4π software window. The joint gains are tuned for position tracking. The controller lengthens large joint moves and Cartesian transfers. The flange carries the Panda parallel hand.
