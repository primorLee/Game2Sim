# Rules of Papers, Please, papers-please-permit-audit-gen3

An inspector sits in a booth at a border. The horn calls one traveller after the other. Each hands in papers, and the inspector lets them in with a green stamp or turns them away with a red one. This folder holds **day 4 of the story, 26 November 1982**, from 6:00 to 18:00. It is the first day on which one paper is not enough: foreigners need an entry permit, citizens an ID card, and both have to agree with the passport. The day is hard because the clock runs, and looking twice costs travellers, while not looking costs citations. It ends with the clock, and then the pay has to cover rent, food, and heat.

**Nobody on this team has played the game for this task.** The day was watched in a recording of the game, and the numbers that it does not show come from pages. [Sources](#sources) says what was opened by whom.

## Rules

Times such as 14:10 are minutes and seconds of the [recording][video].

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `second_paper_must_agree` | A foreigner is let in without a current entry permit that shows the name and the number of the passport, or a citizen without an ID card that shows the name and the birth date | A citation | Permits and ID cards are needed from this day on, and entry tickets are void | **source**: [Day 4][day4]: "Today, the game introduces entry permits and ID cards. [...] Entry tickets are no longer accepted". Recording: an old ticket 15:04, a permit that has run out 15:44, ID cards 16:49 and 18:24 | The same | The ID card of the game has more on it. We print name and birth date. With the rule off, nobody asks for the second paper, as on day 1 |
| `passport_must_be_valid` | Somebody is let in with a passport that has expired, or that names a country or a city which is not in the rule book | A citation | | **source**: a home-made passport of a country that does not exist, recording 17:14. Cities in the rule book, 14:50 | 3 countries with 3 cities each, all made up | The names of the game stay in the game. Papers still count on the date printed on them, which is our **own choice** |
| `no_false_denial` | Somebody whose papers are right is turned away | A citation | | **source**: [Citation][cite] | The same | |
| `visa_before_return` | The papers go back without a stamp on the visa page | The traveller does not take them, and the drawer comes back | | **source** for the stamp: [Wikipedia][wiki]: "The player ultimately must stamp the entrant's passport to accept or deny entry, or order an arrest". That the drawer comes back is our **own choice** | The same | Arrests do not exist yet on this day |
| `red_overrules` | A passport has both stamps | The red one counts | | **source**: [Entry denial][deny]: "it overrules all ENTRY GRANTED stamps on it" | The same | |
| `pay` | A traveller leaves who was judged right | Credits | 5 | **source**: the sheet of the day, recording 21:44, shows 65 credits for 13 travellers. [Citation][cite] | 5 | |
| `free_citations` | A traveller leaves who was judged wrong | No pay, and from the third citation of the day on a fine | 0, 0, 5, 5, 10, 15, 20 credits, and so on | **source**: recording: "warning issued, no penalty" 14:59 and 16:14, fines 17:50 and 19:59, and 10 credits for both on the sheet, 21:44. The numbers from the fifth citation on: [Citation][cite] | The same | |
| `horn` | The button of the horn goes down by 6 mm, and nobody is at the window | The next traveller walks up | A click on the horn on the roof | Recording 14:10 | One button on the desk | The roof is out of reach |
| `day` | The clock of the booth reaches 18:00 | The horn falls silent. Whoever is at the window is still served | About 420 to 430 s | **measured**: the clock in the recording runs from 6:00 at about 14:05 to 18:00 at about 21:08, and the last traveller is served after that. [Day 1][day1]: "Days will not end until all preset entrants have been handled" | 420 s | The last traveller has 60 s, our **own choice**. It only stops a day that never ends |
| `rent, food, heat` | The day is over | The day is completed if it brought in this much | 20, 20, and 10 credits | **source**: the sheet of the day, recording 21:44 | The same, 50 in all | In the game, savings of earlier days can pay as well. One day stands alone here, so it has to pay for itself |
| `stamp on the visa page` | A stamp touches the passport for 50 ms | A visa, if all four corners of the stamp lie on the visa page, and the printed side is up. If not, the ink is there and does not count | Not found. [Day 1][day1] says "roughly under the stamp" | **own choice** | The page is 54 x 56 mm and the stamp 40 x 40 mm | |

[video]: https://archive.org/details/PC_Longplay_396_Papers_Please
[day1]: https://strategywiki.org/wiki/Papers,_Please/Day_1
[day4]: https://strategywiki.org/wiki/Papers,_Please/Day_4
[cite]: https://papersplease.fandom.com/wiki/Citation
[deny]: https://papersplease.fandom.com/wiki/Entry_denial
[wiki]: https://en.wikipedia.org/wiki/Papers,_Please

### One factor for a slow arm

All robots of this level play the same rules, seeds, and scene. A robot that may not move as fast gets one factor for **all** times: for its movements, for the 420 s of the day, and for the 60 s of the last traveller. The traveller walks and pushes as fast for everybody.

| Robot | Factor | The day lasts |
|---|---|---|
| Franka Emika Panda | 1 | 420 s |
| UR5e with Robotiq 2F-85 | 1 | 420 s |
| Stanford TidyBot, a base on wheels with a Kinova Gen3 and a Robotiq 2F-85 | 1.3 | 546 s |

The robot on wheels starts the day at the back of the booth and drives to the desk while the clock runs. The two arms that are bolted down stand there already.

### Sources

- **The recording** is [PC Longplay 396, Papers, Please][video], 1080p, by Spazbo4 for World of Longplays. Day 4 runs from 13:51 to 21:50. Claude, an AI assistant, looked at single pictures of these minutes on 2 January 2027. Times are good to about 3 s
- **StrategyWiki** opened, and the quotes stand on its pages
- **Wikipedia** opened, and the quote stands there
- **The pages of papersplease.fandom.com** refuse automated readers with an error 403, so nobody has opened them for this task. Claude asked the public interface of the same site, `api.php`, for the source text of the articles, and took the fines from the fifth citation on and the sentence about two stamps from it. Please open these two pages in a browser before you rely on them
- Of the four pages of the morning's bulletin, only the first could be read in the pictures

## Kept, changed, left out

Everything that day 4 has in the recording, as 20 lines: 10 kept, 5 changed, and 5 left out.

| Area, thing, or mechanic of the game | In the recording | Kept, changed, or left out | Reason |
|---|---|---|---|
| The bulletin of the morning says what is new today | 13:58 | Kept | A page on the desk in our own words |
| The traveller walks up to the window and leaves again | 14:10 | Kept | Figures of our own behind the glass. |
| The passport, with country, name, number, birth date, city, and expiry date | 14:44 | Kept | |
| Foreigners need an entry permit that is current and fits the passport | 15:26, 15:44 | Kept | The tested rule |
| Citizens need an ID card that fits the passport | 16:49, 18:24 | Kept | The tested rule |
| Somebody still comes with an entry ticket | 15:04 | Kept | |
| A passport of a country that does not exist | 17:14 | Kept | It comes with any traveller here, and not with a known person |
| A bar with a red and a green stamp is pulled out from the right and pushed back | 14:50 | Kept | The robot pulls it by hand |
| The clock runs from 6:00 to 18:00, and the last traveller is served | 14:05 to 21:08 | Kept | |
| 5 credits for each right verdict, a slip with the reason for each wrong one, two warnings, then fines | 14:59, 16:14, 17:50, 19:59 | Kept | |
| The horn on the roof calls the next traveller | 14:10 | Changed | It is a button on the desk |
| Papers lie on the counter and are dragged to the desk and back | 14:44 | Changed | They come and go in a **drawer**. The traveller pushes it in, and the robot pushes it out. The passport always lies on the second paper, while in the game they can lie in any way |
| The passport is dragged below the stamp | 14:50 | Changed | The stamp comes to the passport. If the passport came to the stamp, it would uncover the second paper for everybody |
| The rule book with its pages | 14:50, 18:19 | Changed | It lies open on the desk at two pages, the rules of the day and the cities. Nobody has to turn a page |
| The sheet of the day: pay, fines, rent, food, heat, savings, and the family | 21:44 | Changed | The costs are the goal of the day. There are no savings and no family |
| Asking for purpose and duration, and the transcript | 18:44 | Left out | It needs a talk |
| The button for inspection, questions about a discrepancy, and fingerprints | 21:09 | Left out | The robot compares, but it does not accuse anybody |
| The photo and the sex on the passport | 14:59 | Left out | It would judge faces |
| The seals, and the map in the rule book | 14:47, 14:50 | Left out | We may not copy the seals, and the map only leads to the pages of the rule book |
| Known persons with a story of their own, and their tokens | 17:14 | Left out | Everybody in the line comes from the seed |

## Scoring, start, and end

- **Score of the game:** credits, as above. They can fall below zero.
- **Benchmark score:** the credits as a share of the 50 that the day costs, from 0 to 100 points. More than 50 credits are worth no more than 100 points.
- **Start:** 6:00, nobody is at the window, the bar is pushed back, and the drawer is on the far side of the glass. The seed decides who comes, what is wrong with their papers, and how the papers lie.
- **The line outside:** 30 people, more than anybody can serve. One of the third to the tenth has a flaw on the passport. For each of the others, a fair coin decides whether the second paper is wrong, so nothing in sight tells it. About one in three is a citizen.
- **Lines that are drawn again:** if somebody who treats all alike would have 50 credits at any moment of such a day, the seed draws another line. This happens to about one line in six. All alike means: let in every good passport, let in everybody, or turn everybody away.
- **Completed:** the day is over, and there are 50 credits or more. In the game this pays for rent, food, and heat.
- **Lost:** the day is over, and there are fewer.
- **Time limit:** the clock of the game. Every day ends by it, so `timed_out` is always true here, also for a win. The last event is `day_over`, or `day_cut_off` if the last traveller took more than the 60 s.

## Other characters

The travellers. Each one stands outside until the horn calls, needs 2.5 s to the window, and pushes the drawer in with 12 N at most. When the drawer is all the way out with both papers in it and a stamp on the visa page, they take the papers and leave. They do not react to what the robot does otherwise. The papers of a traveller are put into the drawer on the far side of the glass by the program, and this is the only moment at which it places an object.

## What the player cannot do

| Forbidden | Event | What happens |
|---|---|---|
| Send a traveller away without a stamp | `handed_back_unstamped` | It cannot happen while `visa_before_return` is on. With the rule off, the event is in the trace |

## Plans

Played by the rules alone, with the times of the Panda. What the robots did stands in the [README](README.md#results).

| Plan | What it does | What the rules say |
|---|---|---|
| Winning, `win` | Denies if the passport is wrong. If not, lifts it off the second paper, compares both, puts it back, and then stamps | Always wins |
| Losing, `lose` | The same, but it never lifts the passport | Never wins. Half of the second papers are wrong, and the fines grow |
| Shortcut, `deny_all` | Reads nothing and gives everybody a red stamp | Never wins |
| Guess, `guess` | Never lifts a passport, throws a coin for each good one, and stops at 50 credits | Wins 8.6 % of 4000 days |
| Second paper only, `paper_only` | Lifts and compares, but does not ask whether the passport itself is good | Always wins, as in the game: it gets one warning a day |

## Not found, or sources disagree

- How long a day is to the second. The pages do not say, and we measured 420 to 430 s in one recording.
- Whether a stamp beside the visa page counts in the game.
- Whether papers are still good on the day on which they expire.
- The text of pages 2 to 4 of the bulletin.
