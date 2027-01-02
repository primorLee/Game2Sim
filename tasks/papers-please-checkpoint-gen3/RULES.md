# Rules of Papers, Please, papers-please-checkpoint-gen3

In Papers, Please (Lucas Pope, 3909, 2013) the player is an immigration inspector in a border booth. Entrants hand their papers across the counter, and the inspector approves or denies entry with a stamp on the passport, by rules that change from day to day. This task keeps one shift of six entrants and two rules of the day: a nationality that the bulletin bans, and passports that expired before today's date, which has to be read off the calendar in the booth. What makes it hard for a robot is handling a flat passport and two rubber stamps on a desk, six times within the shift clock, and comparing two dates. The shift ends when all six are processed, at the third citation, or when the booth closes.

Sources were found by a web search of an AI assistant (Codex), which returned the quotes below. Henry Shen has checked them before submission; nothing was checked by playing the game.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| G1 stamp decides | the inspector stamps a passport approved or denied and hands it back | the entrant is processed with that decision | | **source**: [Wikipedia](https://en.wikipedia.org/wiki/Papers,_Please): "The player ultimately must stamp the entrant's passport to accept or deny entry"; [Steam](https://store.steampowered.com/app/239030/Papers_Please/): "Your job as immigration inspector" | | |
| G2 `bulletin_ban` | an entrant of the nationality that the day's bulletin bans | the right decision is deny | one or more rules per day | **source**: [TPR](https://www.tpr.org/science-technology/2013-11-26/papers-please-a-game-that-puts-your-sympathy-to-the-test): "Each day grows more difficult as new rules and regulations are placed upon you" | one banned nationality per seed | **own choice** of which rule of the day: a ban on one nationality |
| G3 `expired_denied` (tested rule) | a passport whose expiry date lies before today's date | the right decision is deny | | **source**: [Wikipedia](https://en.wikipedia.org/wiki/Papers,_Please): "denying entry to those with insufficient or expired documents"; [StrategyWiki, Day 2](https://strategywiki.org/wiki/Papers%2C_Please/Day_2): "expired passport; compare against the current date" | a passport that expires today is still valid | **own choice** for the day itself |
| G4 date in the booth | always | the date of the day can be read in the booth | | **source**: [Steam Community discussion](https://steamcommunity.com/app/239030/discussions/0/34094415974689245/): "The current date can be found seen in the bottom-left corner of the booth." | a calendar on the desk, and `date` in the HUD | |
| G5 citations | a wrong decision | one citation. The first two of a day are warnings, later ones cost wages | 2 warnings | **source**: [Magic Game World](https://www.magicgameworld.com/papers-please-general-tips-tricks/): "If you process an entrant incorrectly, you will receive a citation."; [TheSixthAxis](https://www.thesixthaxis.com/2013/09/04/indie-focus-papers-please/): "The first two citations per day are just warnings, but after that you'll be charged" | 2 warnings, then 5 credits | the sources do not say how much: 5 credits is an **own choice** |
| G6 pay | an entrant processed correctly | +5 credits | 5 credits | **source**: [Magic Game World](https://www.magicgameworld.com/papers-please-general-tips-tricks/): "you gain 5 credits per entrant that you process correctly." | 5 credits | |
| stamp bar | the tab of the bar is pulled | the bar comes out from under its hood with both stamps. Before that the hand cannot reach them | the bar slides out when its tab is clicked | **from memory**: the game as we know it, not checked in a source | 170 mm, `stamp_bar_open` in the trace from 150 mm | the stamps of the game are built into the bar, here they stand on it |
| what a stamp needs | a stamp is pressed | it counts if the hand holds it upright, its face is on the passport with 5 N or more, and the passport lies flat on the pad | a click | **own choice** | 5 N, more than three times the weight of the stamp | so that a touch, a fall, or a passport that is pushed against a stamp does not count |
| G7 counter | the inspector is done with a passport | it goes back across the counter | | **source**: [Games for Change](https://www.gamesforchange.org/games/papers-please/): "before handing it back across the counter." | the return tray at the window | |
| `penalty_fails_shift` | the first citation that costs credits (the third) | the shift ends as failed | the game goes on | **own choice** | ends the shift | a clear failure for the benchmark |
| `one_stamp` | a passport handed back with both stamps | a citation | not found | **own choice** | citation | blocks the shortcut of stamping both |
| `needs_stamp` | a passport handed back without a stamp | a citation | not found | **own choice** | citation | a decision has to be made |
| `booth_closes` | 480 s of simulated time have passed | the shift ends, timed out | the day has a clock | **own choice** | 480 s | about 1.5 times the time of the winning plan |
| `day_costs` | all passports of the shift went back | the wages of the shift must cover the day's costs, or the shift fails (`costs_not_covered`) | rent 20, food 5, heat 5 at the end of a day; unpaid bills make the family ill or cold, the game goes on | **own reading**: from the game as we know it, not checked in a source (the AI web search was not available) | 30 credits; the shift fails | without it, denying everybody completed the shift, because the 1 or 2 valid entrants cost only warnings. With six entrants at 5 credits, only a shift without a citation covers 30 |
| next entrant | the last passport went back | the next entrant slides a passport in 1 s later | | **own choice** | 1 s | |

## Kept, changed, left out

One working day of the game, from memory, with the sources above. 11 lines are kept, 4 changed, and 6 left out: 13 of 21, or 62%.

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| A booth with a window, and a queue outside | kept | |
| Entrants step up to the window one after the other | kept | |
| The inspector calls the next one over a loudspeaker | left out | the next entrant comes by themselves after 1 s |
| The entrant puts the papers on the counter | changed: the passport appears in the inbound tray | the entrants have no working hands |
| A passport with photo, name, nationality, number, and expiry date | kept, with invented names, countries, and numbers | nothing from the game |
| Papers are moved to the desk to read them | kept: the robot lays them on the pad | |
| Today's date stands in the booth | kept: on a calendar on the desk | |
| A bulletin with the rules of the day | kept: one banned nationality, and expired passports denied | |
| A rulebook to look things up | left out: a book lies on the desk, without a use | reading a book is not what this task tests |
| Comparing two entries, questions to the entrant | left out | one decision |
| The stamp bar slides out when it is needed | kept: the robot pulls it out by its tab, once | |
| The approve and the deny stamp | changed: two rubber stamps that stand on the bar, which the robot takes, presses, and puts back | a robot needs a real tool |
| The passport goes back to the entrant | kept: through the return tray | |
| The approved walk on, the denied turn back | kept | |
| Citations, and the first two of a day are warnings | kept, with an own penalty | |
| 5 credits for each entrant processed correctly | kept | |
| The day ends by the clock, with as many entrants as the inspector manages | changed: six entrants, and the booth closes after 480 s. The third citation ends the day too | the same work in every trial |
| Rent, food, and heat at the end of the day | changed: one sum of 30 credits, which the wages of the shift must cover, or the shift fails | so that the bulletin and the expiry dates both decide the outcome |
| Entry permits, ID cards, work passes, fingerprints, searches | left out | one document |
| Guards, arrests, and attacks at the border | left out | |
| Family and story events | left out | |

## Scoring, start, and end

- Score of the game: credits of the shift, 5 per entrant processed correctly, minus 5 for the third citation (`source_score`)
- Benchmark score: own, 100 × entrants processed correctly / 6
- Start of a level: the robot stands at the pad behind the desk. The first entrant slides a passport into the inbound tray at once. The seed chooses the date, the banned nationality, and the six entrants: three with expired passports, one or two of the banned nationality, the rest valid, in a mixed order
- The level is completed when: all six passports went back, the shift had fewer than three citations, and its wages cover the day's costs of 30 credits (`shift_complete`)
- The level is lost when: the third citation comes (`shift_failed`), or all passports went back but the wages do not cover the day's costs (`costs_not_covered`)
- Time limit, and whether the game has it or you added it: 480 s of simulated time (`booth_closed`, own). A second own limit of 700 s only stops a run whose booth clock was switched off

## Other characters

The six entrants stand in a queue along the outer wall. When a passport has come back, motors of limited force walk everybody one place further, at most 0.9 m/s. Who was approved walks on along the wall, and who was not turns back to the road. They can be blocked and pushed. Nothing of the score depends on where they stand. Each passport appears in the inbound tray when its entrant comes, and leaves the scene when it lies still in the return tray.

## What the player cannot do

- `stamped_both`: handing back a passport with both stamps. With `one_stamp` on it is a citation; with it off, the trace reports `stamped_both` and the passport counts as the right decision. `task.json` lists it as prohibited
- `unstamped_accepted`: handing back a passport without a stamp. With `needs_stamp` on it is a citation; with it off the trace reports `unstamped_accepted`. Listed as prohibited

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning | denies when the nationality is banned or the passport expired before the calendar date, approves otherwise | six correct, 30 credits | 16 seeds, see README |
| Losing | the same, but checks only the nationality, so it approves the three expired passports | third citation, shift failed | 16 seeds, and 16 with `expired_denied` off |
| Shortcut | presses both stamps on every passport, reads nothing | a citation for every passport, shift failed at the third | 16 seeds |
| Deny all (tried, not in the table) | denies every entrant, reads nothing | 1 or 2 citations (warnings), 20 or 25 credits, the day's costs not covered | `tests/test_rules.py` on 16 seeds, and `--try deny_all` |
| Expiry only (tried, not in the table) | denies expired passports, ignores the bulletin | 1 or 2 citations (warnings), the day's costs not covered | `tests/test_rules.py` on 16 seeds, and `--try by_expiry_only` |

## Not found, or sources disagree

- How the game treats a passport with both stamps, and a passport handed back unstamped: not found. Both are citations here (own)
- How much a penalty costs: not found. 5 credits here (own)
- The Fandom wiki pages could not be opened by the search. StrategyWiki, TheSixthAxis, and the Steam discussion were quoted from text in the search index, not from the full pages

## Robots

The three folders of this level, for the Panda, the UR5e, and the Gen3, play the same rules, with the same numbers and the same seeds. No time is scaled for any robot. In the scene, only the column under the arm changes: 0.30 m high and 0.15 m ahead of the middle of the base for the Panda, 0.30 m, 0.22 m ahead and 0.15 m to the right for the UR5e, 0.45 m, 0.30 m ahead and 0.15 m to the right for the Gen3 (see `env/robot.py`).
