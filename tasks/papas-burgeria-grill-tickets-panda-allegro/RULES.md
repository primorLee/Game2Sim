# Rules of Papa's Burgeria, papas-burgeria-grill-tickets-panda-allegro

Identical game rules, kitchen geometry, scoring, seeds (`0-15`, held-out `100-115`), cook times (`k=1.0`, no cook-time scaling), and plans as [papas-burgeria-grill-tickets](../papas-burgeria-grill-tickets/RULES.md). Only the robot (`Franka Emika Panda` on a wheeled pedestal + `Wonik Allegro Hand`, 16-DoF dexterous hand) and the robot-calibrated `order_deadline` differ.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `tickets` | Shift starts | Three orders require one unique topping each | Varies per day | [Flipline Studios Wiki](https://fliplinestudios.fandom.com/wiki/Papa%27s_Burgeria_To_Go!) | 3 tickets | Fixed short shift for fast CPU evaluation |
| `patty_cooked` | A patty sits on the griddle with both local faces (`+Z` and `-Z`) meeting the minimum cook time and neither burning | Marks that patty cooked (`+1` of 6 benchmark sub-goals) | Visual doneness meter (Rare/Medium/Well-Done) | [Flipline Fandom](https://fliplinefandom.fandom.com/wiki/Papa%27s_Burgeria) + own choice | 16.0 s min / 22.0 s target per face | Identical to Stretch 3 (`k=1.0`) |
| `patty_burned` | Either patty face exceeds the burn limit on the griddle | Clears cooked credit and marks patty burned | Overcooked patties lose Grill Station score | [Flipline Studios Wiki](https://fliplinestudios.fandom.com/wiki/Papa%27s_Burgeria_To_Go!) + own choice | 90.0 s per face | Identical to Stretch 3 (`k=1.0`) |
| `bell_pressed` | Spring-loaded service bell plunger depresses past threshold for 0.06 s | Evaluates the lowest open ticket with a 4-layer tray stack (or lowest open ticket if none has 4 layers) | Ticket slot submission at Build Station | [Flipline Fandom](https://fliplinefandom.fandom.com/wiki/Papa%27s_Burgeria) + own choice | 0.012 m travel, 0.06 s hold | Physical plunger replaces dragging a paper ticket |
| `stack_order` | Bell evaluated on a tray | Requires exactly one `bbun`, `patty`, matching `topping`, `tbun` in ascending Z order within 8.5 cm of tray center | Bottom bun, patty, topping, top bun | [Flipline Fandom](https://fliplinefandom.fandom.com/wiki/Papa%27s_Burgeria) | 0.085 m radius, 4 layers | Rigid cuboid stack with deterministic order check |
| `cook_check` | Validly stacked burger is submitted at the bell | Rejects undercooked (`undercooked_patty_served`) or burned (`burned_patty_served`) patties with zero credit | Grill Station score drops sharply for raw/burnt meat | [Flipline Studios Wiki](https://fliplinestudios.fandom.com/wiki/Papa%27s_Burgeria_To_Go!) | Both faces >= 16.0 s and < 90.0 s | Binary gate blocking raw-patty shortcuts; toggleable via `rules_off=("cook_check",)` |
| `order_deadline` | Shift clock reaches the deadline | Ends shift immediately (`timed_out=True`, `order_deadline_expired`) | Waiting/lobby patience drives day score | [Flipline Studios Wiki](https://fliplinestudios.fandom.com/wiki/Papa%27s_Burgeria_To_Go!) + measured | 243.0 s | Measured midway between Panda+Allegro dev seeds 16-23 slowest win (203.15 s) and fastest serial loss (282.03 s) |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Three stations (prep, grill, build/serve) | Kept | Core spatial multitasking loop |
| Flipping patties to cook both sides evenly | Kept | Physical wrist roll (`-110°`) with yaw-aligned Allegro pinch grasp, controlled drop, and open-loop finishing sweep |
| Ticket-specific topping matching | Kept | Permuted across trays per seed (`cheese`, `tomato`, `lettuce`) |
| Exact rare/medium/well-done grading and sauces | Changed | Simplified to binary cooked-both-sides vs raw/burned; sauces left out |
| Continuous drag/drop UI controls | Changed | Replaced by wheeled pedestal, 7-DoF Panda arm, and 16-DoF Wonik Allegro dexterous hand |
| Lobby customer walk-in, tips, ranks, multi-day shop | Left out | Outside single-shift robotics benchmark scope |
| Paper ticket drag glitch | Left out | Replaced by physical spring-loaded service bell |

## Scoring, start, and end

- Score of the game (`source_score`): valid tickets served, 0 to 3.
- Benchmark score (`benchmark_score`): equal weight over 3 cooked patties and 3 served tickets, 0 to 100 (`round(100 * (cooked + served) / 6, 2)`).
- Start of a level: robot parked near `(0, -0.42)` with open Allegro hand at `CARRY_Z = 0.800 m`; 12 ingredients placed on West prep counter in shuffled per-group slots; 3 burners jittered on North griddle; 3 trays and service bell jittered on East counter.
- The level is completed when: all 3 tickets are validly served (`source_score == 3`).
- The level is lost when: the shift hits `order_deadline` (timeout), or all 3 tickets are resolved with at least one rejected (`shift_failed_bad_orders`).
- Time limit: `243.0 s`, calibrated on held-out dev seeds `16-23` before running reported seeds `0-15`.

## Other characters

None.

## What the player cannot do

- `undercooked_patty_served`: ringing the bell for a tray whose patty did not cook >= 16.0 s on both faces.
- `burned_patty_served`: ringing the bell for a tray whose patty reached >= 90.0 s on either face.
- `wrong_stack_order`: ringing the bell with missing layers, wrong vertical order, or wrong topping for that ticket.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning (`interleaved_grill`) | Loads all 3 patties first, stages bottom buns while side A cooks, flips all 3 patties, pulls all 3 off before topping/serving | Intended strategy (multitask grill and build stations) | 0 (sim only) |
| Losing (`serial_tickets`) | Same skills, completes Ticket 1 start-to-finish, then Ticket 2, then Ticket 3 | Too slow under multitask rush | 0 |
| Shortcut (`serve_raw_patty`) | Skips grill completely and serves raw patties for all 3 tickets | Rejected by Grill Station cook check | 0 |

## Not found, or sources disagree

Same as [papas-burgeria-grill-tickets](../papas-burgeria-grill-tickets/RULES.md): the Flipline wikis do not publish exact per-face grill seconds or exact deductions for raw vs burnt patties; `16.0 s` cook / `90.0 s` burn are unchanged (`k=1.0`), and `order_deadline` (`242.0 s`) is measured on dev seeds `16-23`.
