# Rules

| Item | Source value | Simulation | Source |
| --- | --- | --- | --- |
| Basic Ore Tea | Yellow, blue, yellow, blue | YBYB | [Recipe rows](https://rustpotato.com/wiki/items/deployables/mixing-table/) and [second listing](https://rustexplore.com/items/items/mixingtable) |
| Basic Wood Tea | Red, blue, red, blue | RBRB | [Recipe rows](https://rustpotato.com/wiki/items/deployables/mixing-table/) and [second listing](https://rustexplore.com/items/items/mixingtable) |
| Mix | One tea after 5 s | 1 after 5 simulated seconds | [Publisher item data](https://wiki.facepunch.com/rust/item/mixingtable) and [recipe data](https://rustpotato.com/wiki/items/deployables/mixing-table/) |
| Ordering | Match quantity and order | Validate final slot assignment only | [Developer update](https://rust.facepunch.com/news/mixing-table-update) |
| Input | Manual and optional automatic filling | Manual only | [Developer update](https://rust.facepunch.com/news/armed-and-animated) |

## Kept, changed, left out

The desired output, quantities, ingredient order and processing time are retained. The four occupied slots are represented by physical recesses. A physical switch replaces a UI control. A small rigid portion cup replaces each inventory unit. Unused slots, inventory stacks, automatic loading, farming, combat, consumption and buffs are outside this slice. No game art, code or sounds enter the benchmark. These checks use published recipe rows and developer statements. Neither plan was played in a live Rust client.

## Scoring, start, and end

Each seed shuffles six portions and jitters their placement by at most 5 mm on each horizontal axis. Requests alternate across the 16 declared seeds. The first valid finger contact with 4 mm of switch travel commits the batch. Current occupancy must still be physically supported and released. A seat requires 25 consecutive 10 ms readings, less than 9 mm lateral error, less than 2 mm height error, a near-vertical cup, low linear and angular speeds, and no detectable finger contact.

Only a requested product earns a game output of one. Each correctly occupied slot earns 20 benchmark points. The finished batch adds 20, for a maximum of 100. Without a batch, even four correct slots cap the score at 80. With order off the number of matching slots becomes the multiset intersection size. No historical placement score accumulates. A bad first attempt ends the trial. The 180 s deadline, first-attempt cutoff, sensors and arrangement are benchmark choices. Completion exactly at the cutoff wins. Empty, duplicate or wrong-color inputs cannot pass the order ablation.

| Condition | Controlled decision |
| --- | --- |
| Winning | Assign four selected portions to alternating slots. |
| Losing | Exchange destination slots 2 and 3 while retaining the physical pick order. |
| Losing with slot_order off | Accept a matching multiset with all physical preconditions kept. |
| Shortcut | Move two portions from the first pair of slots to the second pair, then press with two empty slots. |


## Physical thresholds and failure modes

- A 45 g loaded portion has a 38 mm square gripping surface and 57 mm body height. Its contents are fixed to the cup, which can fall or tip. The flat grip and the 52 mm inner seat allow a parallel hand to release one portion without touching the next.
- The tray reads upward seat contact with normal load of at least 0.005 N. The cup's local up direction must have vertical component above 0.985. Speed must be below 0.015 m/s and angular speed below 0.18 rad/s. A loaded finger contact clears the hold counter. These simulation thresholds filter contact chatter and reject a cup sliding through, tipping or still held. Losing support clears credit at the next reading.
- The spring travels up to 8 mm with stiffness 240 N/m and damping 4 N s/m. The 4 mm threshold rejects transient touches. A press locks the input reading. The five-second processing interval then runs automatically, with no additional credit for holding the switch.
- The first press ends an invalid attempt to make the decision measurable. An empty slot yields `invalid_press`. A mismatch in quantities yields `wrong_ingredients`. A matching multiset in the wrong positions yields `wrong_order`. Simultaneous duplicate IDs indicate an invalid observation and terminate as `duplicate_id`. A stalled policy ends as `episode_timeout` at 180 s. This generous safety limit was chosen to make order the deciding factor.
- The `live_occupancy` diagnostic deliberately remembers past fills after removal. It models a bug in which two portions can serve four slots. It is never disabled in the official table. The separate `slot_order` comparison keeps the live detector active.
