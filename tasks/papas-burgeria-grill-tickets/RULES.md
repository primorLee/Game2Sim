# Rules of Papa's Burgeria, papas-burgeria-grill-tickets

A single mobile gripper robot works a three-ticket shift across a prep counter, a three-burner griddle, and a serving counter. Each ticket specifies a topping (`cheese`, `tomato`, or `lettuce`) stacked between a bottom bun, a patty cooked on both faces, and a top bun. Finishing all three tickets before the shift clock expires requires overlapping grill time across tickets instead of working one ticket at a time.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `tickets` | Shift starts | Three orders require one unique topping each | Varies per day | [Flipline Studios Wiki](https://fliplinestudios.fandom.com/wiki/Papa%27s_Burgeria_To_Go!) | 3 tickets | Fixed short shift for fast CPU evaluation |
| `patty_cooked` | A patty sits on the griddle with both local faces (`+Z` and `-Z`) meeting the minimum cook time and neither burning | Marks that patty cooked (`+1` of 6 benchmark sub-goals) | Visual doneness meter (Rare/Medium/Well-Done) | [Flipline Fandom](https://fliplinefandom.fandom.com/wiki/Papa%27s_Burgeria) + own choice | 16.0 s min / 22.0 s target per face | Scaled to robot pick/place cycle (~8.5 s round trip) |
| `patty_burned` | Either patty face exceeds the burn limit on the griddle | Clears cooked credit and marks patty burned | Overcooked patties lose Grill Station score | [Flipline Studios Wiki](https://fliplinestudios.fandom.com/wiki/Papa%27s_Burgeria_To_Go!) + own choice | 90.0 s per face | Generous margin so valid interleaved/serial shifts never burn accidentally |
| `bell_pressed` | Spring-loaded service bell plunger depresses past threshold for 0.06 s | Evaluates the lowest open ticket with a 4-layer tray stack (or lowest open ticket if none has 4 layers) | Ticket slot submission at Build Station | [Flipline Fandom](https://fliplinefandom.fandom.com/wiki/Papa%27s_Burgeria) + own choice | 0.012 m travel, 0.06 s hold | Physical plunger replaces dragging a paper ticket |
| `stack_order` | Bell evaluated on a tray | Requires exactly one `bbun`, `patty`, matching `topping`, `tbun` in ascending Z order within 8.5 cm of tray center | Bottom bun, patty, topping, top bun | [Flipline Fandom](https://fliplinefandom.fandom.com/wiki/Papa%27s_Burgeria) | 0.085 m radius, 4 layers | Rigid cuboid stack with deterministic order check |
| `cook_check` | Validly stacked burger is submitted at the bell | Rejects undercooked (`undercooked_patty_served`) or burned (`burned_patty_served`) patties with zero credit | Grill Station score drops sharply for raw/burnt meat | [Flipline Studios Wiki](https://fliplinestudios.fandom.com/wiki/Papa%27s_Burgeria_To_Go!) | Both faces >= 16.0 s and < 90.0 s | Binary gate so raw-patty shortcuts cannot win; toggleable via `rules_off=("cook_check",)` |
| `order_deadline` | Shift clock reaches the deadline | Ends shift immediately (`timed_out=True`, `order_deadline_expired`) | Waiting/lobby patience drives day score | [Flipline Studios Wiki](https://fliplinestudios.fandom.com/wiki/Papa%27s_Burgeria_To_Go!) + measured | 224.0 s | Measured midway between dev seeds 16-23 slowest win (180.67 s) and fastest serial loss (267.98 s) |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Three stations (prep, grill, build/serve) | Kept | Core spatial multitasking loop |
| Flipping patties to cook both sides evenly | Kept | Physical 180-degree wrist roll around patty center |
| Ticket-specific topping matching | Kept | Permuted across trays per seed (`cheese`, `tomato`, `lettuce`) |
| Exact rare/medium/well-done grading and sauces | Changed | Simplified to binary cooked-both-sides vs raw/burned; sauces left out |
| Continuous drag/drop UI controls | Changed | Replaced by wheeled base, lift, reach, wrist roll, and coupled parallel-jaw gripper |
| Lobby customer walk-in, tips, ranks, multi-day shop | Left out | Outside single-shift robotics benchmark scope |
| Paper ticket drag glitch | Left out | Replaced by physical spring-loaded service bell |

## Scoring, start, and end

- Score of the game (`source_score`): valid tickets served, 0 to 3.
- Benchmark score (`benchmark_score`): equal weight over 3 cooked patties and 3 served tickets, 0 to 100 (`round(100 * (cooked + served) / 6, 2)`).
- Start of a level: robot parked near `(0, -0.42)` with open gripper at carry height; 12 ingredients placed on West prep counter in shuffled per-group slots; 3 burners jittered on North griddle; 3 trays and service bell jittered on East counter.
- The level is completed when: all 3 tickets are validly served (`source_score == 3`).
- The level is lost when: the shift hits `order_deadline` (timeout), or all 3 tickets are resolved with at least one rejected (`shift_failed_bad_orders`).
- Time limit: added for this benchmark (`224.0 s`), calibrated on held-out dev seeds `16-23` before running reported seeds `0-15`.

## Other characters

None.

## What the player cannot do

Physics allows stacking raw patties, burnt patties, or wrong-order burgers and ringing the bell. These emit prohibited events listed in `task.json`:

- `undercooked_patty_served`: ringing the bell for a tray whose patty did not cook >= 16.0 s on both faces.
- `burned_patty_served`: ringing the bell for a tray whose patty reached >= 90.0 s on either face.
- `wrong_stack_order`: ringing the bell with missing layers, wrong vertical order, or wrong topping for that ticket.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning (`interleaved_grill`) | Loads all 3 patties first, stages bottom buns while side A cooks, flips all 3 patties, pulls all 3 off the grill when side A finishes, then tops and serves each ticket | Intended strategy (multitask grill and build stations) | 0 (not compared against live game) |
| Losing (`serial_tickets`) | Same low-level skills, processes Ticket 1 start-to-finish, then Ticket 2, then Ticket 3 | Too slow under multitask rush | 0 |
| Shortcut (`serve_raw_patty`) | Skips grill completely and serves raw patties for all 3 tickets | Rejected by Grill Station cook check | 0 |

## Not found, or sources disagree

The Flipline wikis do not publish exact per-face grill seconds for the original Flash/HTML5 build, nor exact numeric score deductions for raw vs burnt patties. The 16.0 s minimum cook time and 90.0 s burn time are own choices scaled to the robot cycle time, and `order_deadline` (224.0 s) is measured from dev seeds 16-23. No live comparison was run against the commercial game.
