# Rules

| Item | Source value | Simulation | Source |
| --- | --- | --- | --- |
| Basic Ore Tea | Yellow, blue, yellow, blue | YBYB | [Recipe rows](https://rustpotato.com/wiki/items/deployables/mixing-table/) and [second listing](https://rustexplore.com/items/items/mixingtable) |
| Basic Wood Tea | Red, blue, red, blue | RBRB | [Recipe rows](https://rustpotato.com/wiki/items/deployables/mixing-table/) and [second listing](https://rustexplore.com/items/items/mixingtable) |
| Mix | One tea after 5 s | 1 after 5 simulated seconds | [Publisher item data](https://wiki.facepunch.com/rust/item/mixingtable) and [recipe data](https://rustpotato.com/wiki/items/deployables/mixing-table/) |
| Ordering | Match quantity and order | Validate final slot assignment only | [Developer update](https://rust.facepunch.com/news/mixing-table-update) |
| Input | Manual and optional automatic filling | Manual only | [Developer update](https://rust.facepunch.com/news/armed-and-animated) |

## Kept, changed, left out

The unit of play is one manual order at a stocked mixing table. The comparison covers the actions and choices around that order. More recipes, farming and later use of the tea belong outside the trial.

| In the game | At this station | Result |
| --- | --- | --- |
| Choose a tea to make | A visible order requests Ore or Wood, alternate seeds | Changed |
| Access the mixing table | Slide its protective cover to expose the seats | Changed |
| Consult a recipe | Read four colour positions on the station and the HUD | Kept |
| Choose which recipe to follow | Turn a physical pointer to the requested product | Changed |
| Draw berry units from inventory | Transfer loaded rigid cups from a rack | Changed |
| Basic Ore Tea | Two yellow and two blue units in YBYB | Kept |
| Basic Wood Tea | Two red and two blue units in RBRB | Kept |
| Ingredient availability | A unit moved between positions leaves the old position empty | Kept |
| Manual distribution | Set each ingredient position individually | Kept |
| Order of ingredients | Final positions determine a match | Kept |
| Start mixing | Depress a spring-loaded switch | Changed |
| Wait for the batch | Five seconds on the simulation clock | Kept |
| Receive one matching item | One requested tea in the output counter | Kept |
| Invalid combination makes no tea | No output, and the first attempt terminates the trial | Changed |
| Consume and collect physical inventory | No subsequent item transfer, cups stay in place | Left out |
| Optional automatic loading | Only manual loading | Left out |
| Stacks, extra inventory slots and repeated batches | Single units, four seats, one order | Left out |

8 kept, 6 changed, 3 left out. With half credit for changes, 11 of 17 lines remain (65%). The cover and selector are original physical equivalents of access and selection. Their hardware and interlocks are benchmark design choices. The source checks above use documentation and recipe listings. Live client behaviour has not been tested. The game supplies no artwork, sound or code.

## Scoring, start, and end

Each seed shuffles six portions and jitters their placement by at most 5 mm on each horizontal axis. Requests alternate across the 16 declared seeds. Each robot uses the identical fixture and seed schedule. All time factors are 1.0. Controller paths and base mounting vary by arm. The first valid finger contact with 4 mm of switch travel commits the batch. Current occupancy must still be physically supported and released. A seat requires 25 consecutive 10 ms readings, less than 9 mm lateral error, less than 2 mm height error, a near-vertical cup, low linear and angular speeds, and no detectable finger contact.

Only a requested product earns a game output of one. Each correctly occupied slot earns 20 benchmark points. The finished batch adds 20, for a maximum of 100. Without a batch, even four correct slots cap the score at 80. With order off the number of matching slots becomes the multiset intersection size. No historical placement score accumulates. A bad first attempt ends the trial. The 180 s deadline, first-attempt cutoff, sensors and arrangement are benchmark choices. Completion exactly at the cutoff wins. Empty, duplicate or wrong-color inputs cannot pass the order ablation.

| Condition | Controlled decision |
| --- | --- |
| Winning | Assign four selected portions to alternating slots. |
| Losing | Exchange destination slots 2 and 3 while retaining the physical pick order. |
| Losing with slot_order off | Accept a matching multiset with all physical preconditions kept. |
| Shortcut | Move two portions from the first pair of slots to the second pair, then press with two empty slots. |


## Physical thresholds and failure modes

- A 155 g sliding cover has a 76 mm travel limit. The hand must contact its handle under load and slide it at least 64 mm to clear the seats. A 58 g hinged selector has stops at ±0.67 rad. Its knob must register finger contact and reach an angle of at least 0.41 rad in magnitude, negative for Ore and positive for Wood. The two contacts latch for this episode. Both current joint readings must still qualify at the first press. Closing the cover or selecting the other tea prevents mixing even with order off. These thresholds leave clearance and room for contact compliance. Opening and selecting gate the result without adding points.
- A 45 g loaded portion has a 38 mm square gripping surface and 57 mm body height. Its contents are fixed to the cup, which can fall or tip. The flat grip and the 52 mm inner seat allow a parallel hand to release one portion without touching the next.
- The tray reads upward seat contact with normal load of at least 0.005 N. The cup's local up direction must have vertical component above 0.985. Speed must be below 0.015 m/s and angular speed below 0.18 rad/s. A loaded finger contact clears the hold counter. These simulation thresholds filter contact chatter and reject a cup sliding through, tipping or still held. Losing support clears credit at the next reading.
- The spring travels up to 8 mm with stiffness 240 N/m and damping 4 N s/m. The 4 mm threshold rejects transient touches. A press locks the input reading. The five-second processing interval then runs automatically, with no additional credit for holding the switch.
- The first press ends an invalid attempt to make the decision measurable. An empty slot yields `invalid_press`. A mismatch in quantities yields `wrong_ingredients`. A matching multiset in the wrong positions yields `wrong_order`. Simultaneous duplicate IDs indicate an invalid observation and terminate as `duplicate_id`. A stalled policy ends as `episode_timeout` at 180 s. This generous safety limit was chosen to make order the deciding factor.
- The `live_occupancy` diagnostic deliberately remembers past fills after removal. It models a bug in which two portions can serve four slots. It is never disabled in the official table. The separate `slot_order` comparison keeps the live detector active.
