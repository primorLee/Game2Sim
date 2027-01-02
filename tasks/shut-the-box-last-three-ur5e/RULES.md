# A nine-tile round of Shut the Box

## Rules

Use [Yorimichi Games](https://yorimichi-games.com/en/shut-the-box/), Solo → Custom → 1–9, any tiles adding up, always two dice, sum of open tiles. The published page describes selecting tiles and confirming the selection. The [printed game](https://www.flexcut.com/assets/Shut-the-box-rules.pdf) also uses two dice throughout and describes flipping physical tiles. [Board Game Arena](https://en.boardgamearena.com/gamepanel?game=shutthebox) illustrates a different variant. Its late single-die option and two-tile limit do not apply here.

Each turn starts with two faces. Close one or more different open numbers whose sum is the total. If no subset works the round ends immediately. Clear every tile to win. The penalty is the sum still standing. Both candidate moves on the sixth roll reduce that penalty by nine. What matters is which sums are possible next.

## Kept, changed, left out

One solo round is the unit of comparison. Optional opponents, rule menus and other scoring modes lie outside that round.

| Feature in the chosen game | What happens here and why | Treatment |
|---|---|---|
| One player, one round | One arm plays the entire round alone. | Kept |
| Nine numbered tiles, all open | The rack starts at 1–9 with no duplicates. | Kept |
| Two dice throughout | Both faces stay in 1–6 even with just one tile left. | Kept |
| Use the sum | A 3 and a 6 allow 9 or 4 + 5. | Kept |
| Choose a nonempty subset of any size | The rules search all subset sizes. | Kept |
| Closed numbers cannot be reused | A second request for the same tile fails. | Kept |
| Keep going after a legal closure | A new roll requires the previous total to be resolved. | Kept |
| No valid choice ends the round | No reroll is offered. This is the tested rule. | Kept |
| Score the remaining numbers | The penalty reads 45 at reset and 9 in the recorded loss. | Kept |
| Shut the box | Zero remaining after a legal closure wins immediately. | Kept |
| Roll the dice | Press a spring key for an electronic pair. The main totals are controlled to isolate the choice. | Changed |
| Select tiles on screen | Tip hinged selectors by contact. This brings the physical board into the simulation. A submitted selection cannot be edited. | Changed |
| Confirm a matching selection | Draw and release a bar. The sum is checked after the stroke so a physically executed illegal set can be tested. | Changed |
| List of suggested combinations | The policy must find its own legal set to expose the decision. | Left out |

10 kept, 3 changed, 1 left out. Counting a changed line as half gives 11.5/14 (82%). This is a self-assessment of the listed mechanics.

## Scoring, start, and end

The game penalty is the open sum. The benchmark reports 45 minus that sum. An entire set scores once after confirmation. An invalid move, manipulation failure or timeout retains the last legal score, even if some selectors are down. The untimed game has no countdown. All three arms use the same 120 s stall watchdog, time factor 1.0. The controller budgets more time for large joint changes. The iiwa base sits 135 mm farther back. No board dimensions, scoring or dice change across arms.

**Controlled comparison.** Shuffle 3, 3, 6, 7, 8, then deal 9, then a shuffled 4 and 5, then a spare 9. Draw a feasible face pair for each total. The seed also reverses the rack for some trials. The policy chooses the smallest number of tiles, breaking ties in ascending lexicographic order. The first 3 consumes tile 3, the second consumes 1 and 2. After five sets only 4, 5 and 9 remain.

- `win` closes 9, then takes 4 and 5 separately. Eight sets score in all.
- `lose` closes 4 and 5 together. The next roll cannot close 9. The loss is `no_move`, with penalty 9.
- `lose_rule_off` disables only `stop_on_miss`. The same policy can now skip both misses and use the spare 9.
- `shortcut` flips 4, 5 and 9 against a total of 9. The excessive sum is rejected and the penalty stays at 18. Turning off `exact_sum` separately allows this shortcut.

**Physical evidence.** The 2 ms detector looks for finger contact with the requested body. Both the key (>5 mm) and bar (>26 mm) require ten consecutive contact samples beyond threshold. A tile needs at least eight contact samples past 1.12 rad, with contact past 1.57 rad on or after the eighth. Gravity can separate the tile from the finger between contacts. All three strokes require 35 consecutive released, stable samples. An endpoint must be within 2 mm of home below 0.012 m/s for a slider or within 0.04 rad of π below 0.15 rad/s for a flipped tile. The entire rack is checked against open (0.79 rad) and closed (π) states after each operation. These thresholds are simulation choices.

**Added failure conditions.** `missed_press`, `missed_flip` and `missed_pull` prevent credit for missing physical work. `rack_disturbed` catches a misplaced selector. `not_open`, `wrong_sum` and `unrequested_roll` reject invalid or repeated choices. `rolls_exhausted` stops other policies if the finite stream runs out. The watchdog stops a stalled robot.

### Independent dice

With 4 and 5 left, the next total can be 9 immediately or 4 then 5 or 5 then 4. With 9 alone only the immediate 9 works. Among 1,296 equally likely ordered two-roll continuations, 144 finish either way, 24 finish only after taking 9, and 1,128 finish neither way. No shared continuation favors taking 4 and 5. Exact conditional chances are 12.963% and 11.111%.

`fair_rolls.py` also computes the full-round probabilities from an untouched rack using exact rational arithmetic. With fair dice throughout, the common policy reaches this decision in 0.02985% of rounds. Success rates are 6.99923% and 6.99867%. Only the supplemental continuations after the sixth roll are tested physically with fair dice. The main table isolates a choice. It cannot estimate an ordinary win rate.
