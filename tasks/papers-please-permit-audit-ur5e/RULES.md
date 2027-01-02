# Rules of Papers, Please, papers-please-permit-audit-ur5e

An inspector sits in a booth at a border. The horn calls one traveller after the other. Each hands in papers, and the inspector lets them in with a green stamp or turns them away with a red one. This folder holds **day 4 of the story, 26 November 1982**, from 6:00 to 18:00. It is the first day on which one paper is not enough: foreigners need an entry permit, citizens an ID card, and both have to agree with the passport. The day is hard because the clock runs, and looking twice costs travellers, while not looking costs citations. It ends with the clock, and then the pay has to cover rent, food, and heat.

@ChenYX24 has played the game. **For this task, the rules were taken from a recording of the game and from pages, not from memory:** an AI assistant looked at pictures of the recording, and the numbers that it does not show come from pages. [Sources](#sources) says what was opened by whom.

## Rules

Times such as 14:10 are minutes and seconds of the [recording][video].

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `second_paper_must_agree` | A foreigner is let in without a current entry permit that shows the name and the number of the passport, or a citizen without an ID card that shows the name and the birth date | A citation | Permits and ID cards are needed from this day on, and entry tickets are void | **source**: [Day 4][day4]: "Today, the game introduces entry permits and ID cards. [...] Entry tickets are no longer accepted". Recording: an old ticket 15:04, a permit that has run out 15:52, ID cards 16:56 and 18:24 | The same | The ID card of the game has more on it. We print name and birth date. With the rule off, nobody asks for the second paper, as on day 1 |
| `passport_must_be_valid` | Somebody is let in with a passport that has expired, or that names a country or a city which is not in the rule book | A citation | | **source**: a home-made passport of a country that does not exist, recording 17:18. Cities in the rule book, 14:50 | 3 countries with 3 cities each, all made up | The names of the game stay in the game. Papers still count on the date printed on them, which is our **own choice** |
| `no_false_denial` | Somebody whose papers are right is turned away | A citation | | **source**: [Citation][cite] | The same | |
| `visa_before_return` | The papers go back without a stamp on the visa page | The traveller does not take them, and the drawer comes back | | **source** for the stamp: [Wikipedia][wiki]: "The player ultimately must stamp the entrant's passport to accept or deny entry, or order an arrest". That the drawer comes back is our **own choice** | The same | Arrests do not exist yet on this day |
| `red_overrules` | A passport has both stamps | The red one counts | | **source**: [Entry denial][deny]: "it overrules all ENTRY GRANTED stamps on it" | The same | |
| `pay` | A traveller leaves who was judged right | Credits | 5 | **source**: the sheet of the day, recording 21:48, shows 65 credits for 13 travellers. [Citation][cite] | 5 | |
| `free_citations` | A traveller leaves who was judged wrong | No pay, and from the third citation of the day on a fine | 0, 0, 5, 5, 10, 15, 20 credits, and so on | **source**: recording: "warning issued, no penalty" 14:59 and 16:14, fines 17:50 and 19:59, and 10 credits for both on the sheet, 21:48. The numbers from the fifth citation on: [Citation][cite] | The same | |
| `horn` | The button of the horn goes down by 6 mm, and nobody is at the window | The next traveller walks up | A click on the horn on the roof | Recording 14:10 | One button on the desk | The roof is out of reach |
| `day` | The clock of the booth reaches 18:00 | The horn falls silent. Whoever is at the window is still served | About 420 to 430 s | **measured**: the clock in the recording runs from 6:00 at about 14:05 to 18:00 at about 21:08, and the last traveller is served after that. [Day 1][day1]: "Days will not end until all preset entrants have been handled" | 420 s | The last traveller has 60 s, our **own choice**. It only stops a day that never ends |
| `walk` and `papers` | The horn has called somebody | They need 5 s to the window, and the papers lie in the drawer 7.5 s later | Not measured | The sheet of the day, recording 21:48, pays for 13 travellers | 5 s and 7.5 s | **own choice**: with these two times, the robot that looks at everything serves 13 travellers in a day too |
| `who comes` | The seed draws the line | Three of the first twelve have a flaw on the passport. Half of the second papers are wrong. On some days most people are citizens, on the others most are foreigners | The same people in the same order each time | Not counted. We have not written down what was wrong with each traveller in the recording | See [Start](#scoring-start-and-end) | **own choice**. Twelve decide the day: ten right verdicts pay for it, and two citations are free. With three flaws on passports, it does not pay to leave out the passports, and with days of two kinds it pays only on some of them to leave out one kind of second paper |
| `rent, food, heat` | The day is over | The day is completed if it brought in this much | 20, 20, and 10 credits | **source**: the sheet of the day, recording 21:48 | The same, 50 in all | In the game, savings of earlier days can pay as well. One day stands alone here, so it has to pay for itself |
| `stamp on the visa page` | A stamp touches the passport for 50 ms | A visa, if all four corners of the stamp lie on the visa page, and the printed side is up. If not, the ink is there and does not count | Not found. [Day 1][day1] says "roughly under the stamp" | **own choice** | The page is 54 x 56 mm and the stamp 40 x 40 mm | |

[video]: https://archive.org/details/PC_Longplay_396_Papers_Please
[day1]: https://strategywiki.org/wiki/Papers,_Please/Day_1
[day4]: https://strategywiki.org/wiki/Papers,_Please/Day_4
[cite]: https://papersplease.fandom.com/wiki/Citation
[deny]: https://papersplease.fandom.com/wiki/Entry_denial
[wiki]: https://en.wikipedia.org/wiki/Papers,_Please

### One factor for a slow arm

All robots of this level play the same rules, seeds, and scene. A robot that may not move as fast gets one factor for **all** times: for its movements, for the 420 s of the day, for the 60 s of the last traveller, and for the 12.5 s from the horn until the papers lie in the drawer. Only the hand that pushes the drawer in is as fast for everybody. So each robot serves 13 travellers in a winning day.

| Robot | Factor | The day lasts, and the last traveller has |
|---|---|---|
| Franka Emika Panda | 1 | 420 s and 60 s |
| UR5e with Robotiq 2F-85 | 1 | 420 s and 60 s |
| Stanford TidyBot, a base on wheels with a Kinova Gen3 and a Robotiq 2F-85 | 1.3 | 546 s and 78 s |

The robot on wheels starts the day at the back of the booth and drives to the desk while the clock runs. The two arms that are bolted down stand there already.

### One height of the desk

The top of the desk is 0.55 m above the floor, for all three robots. That is lower than a usual desk, which is about 0.75 m high. The reason is the robot on wheels: the foot of its arm is only 0.335 m above the floor, and from there it would not reach the stamps on a higher desk. The level is the same for every robot, so the desk is low for the other two as well. The game does not tell how high its desk is.

### Sources

- **The recording** is [PC Longplay 396, Papers, Please][video], 1080p, by Spazbo4 for World of Longplays. Day 4 runs from 13:51 to 21:50. Claude, an AI assistant, looked at single pictures of these minutes on 2 January 2027. Seven times were looked at twice, at exact pictures: 14:05, 15:04, and 21:08 were right, and 15:52, 16:56, 17:18, and 21:48 had been 4 to 8 s too early in our first list and are corrected here. The other times were read once from pictures some seconds apart, so they can be early by as much
- **StrategyWiki** opened, and the quotes stand on its pages
- **Wikipedia** opened, and the quote stands there
- **The pages of papersplease.fandom.com** refuse automated readers with an error 403, so nobody has opened them for this task. Claude asked the public interface of the same site, `api.php`, for the source text of the articles, and took the fines from the fifth citation on and the sentence about two stamps from it. Please open these two pages in a browser before you rely on them
- Of the four pages of the morning's bulletin, only the first could be read in the pictures

## Kept, changed, left out

Everything that day 4 has in the recording, as 23 lines: 10 kept, 6 changed, and 7 left out.

| Area, thing, or mechanic of the game | In the recording | Kept, changed, or left out | Reason |
|---|---|---|---|
| The bulletin of the morning says what is new today | 13:58 | Kept | A page on the desk in our own words |
| The traveller walks up to the window and leaves again | 14:10 | Kept | Figures of our own behind the glass. |
| The passport, with country, name, number, birth date, city, and expiry date | 14:44 | Kept | |
| Foreigners need an entry permit that is current and fits the passport | 15:26, 15:52 | Kept | The tested rule |
| Citizens need an ID card that fits the passport | 16:56, 18:24 | Kept | The tested rule |
| Somebody still comes with an entry ticket | 15:04 | Kept | |
| A passport of a country that does not exist | 17:18 | Kept | It comes with any traveller here, and not with a known person |
| A bar with a red and a green stamp is pulled out from the right and pushed back | 14:50 | Kept | The robot pulls it by hand |
| The clock runs from 6:00 to 18:00, and the last traveller is served | 14:05 to 21:08 | Kept | |
| 5 credits for each right verdict, a slip with the reason for each wrong one, two warnings, then fines | 14:59, 16:14, 17:50, 19:59 | Kept | |
| The horn on the roof calls the next traveller | 14:10 | Changed | It is a button on the desk |
| Papers lie on the counter and are dragged to the desk and back | 14:44 | Changed | They come and go in a **drawer**. The traveller pushes it in, and the robot pushes it out. The passport always lies on the second paper, while in the game they can lie in any way |
| The passport is dragged below the stamp | 14:50 | Changed | The stamp comes to the passport. If the passport came to the stamp, it would uncover the second paper for everybody |
| The rule book with its pages | 14:50, 18:19 | Changed | It lies open on the desk at two pages, the rules of the day and the cities. Nobody has to turn a page |
| Seven countries, each with a passport of its own color and layout | 14:50 | Changed | Three countries of our own, and one layout for all passports. The countries and emblems of the game stay in the game |
| The sheet of the day: pay, fines, rent, food, heat, savings, and the family | 21:48 | Changed | The costs are the goal of the day. There are no savings and no family |
| Asking for purpose and duration, and the transcript | 18:44 | Left out | It needs a talk |
| The button for inspection, questions about a discrepancy, and fingerprints | 21:09 | Left out | The robot compares, but it does not accuse anybody |
| The photo and the sex on the passport | 14:59 | Left out | It would judge faces |
| Height, weight, and district on the ID card, with a scale and a height chart at the window | 16:56 | Left out | It would need a check of the body of the traveller, and our figures have no weight |
| The choice in the evening to do without food or heat, and what it does to the family | 21:48 | Left out | All three have to be paid here. One day alone would not show what it costs the family |
| The seals, and the map in the rule book | 14:47, 14:50 | Left out | We may not copy the seals, and the map only leads to the pages of the rule book |
| Known persons with a story of their own, and their tokens | 17:18 | Left out | Everybody in the line comes from the seed |

## Scoring, start, and end

- **Score of the game:** credits, as above. They can fall below zero.
- **Benchmark score:** the credits as a share of the 50 that the day costs, from 0 to 100 points. More than 50 credits are worth no more than 100 points.
- **Start:** 6:00, nobody is at the window, the bar is pushed back, and the drawer is on the far side of the glass. The seed decides who comes, what is wrong with their papers, and how the papers lie.
- **The line outside:** 30 people, more than anybody can serve. Three of the third to the twelfth have a flaw on the passport. For each of the others, a fair coin decides whether the second paper is wrong, so nothing in sight tells it. On six days of ten, 85 % of the people are citizens, and on the others 15 %.
- **Lines that are drawn again:** if somebody who treats all alike would have 50 credits at any moment of such a day, the seed draws another line. This happens to about every second line. All alike means: let in every good passport, let in everybody, turn everybody away, or go by the country and let in only the citizens, or only the foreigners, among those with a good passport.
- **Completed:** the day is over, and there are 50 credits or more. In the game this pays for rent, food, and heat.
- **Lost:** the day is over, and there are fewer.
- **Time limit:** the clock of the game. Every day ends by it, so `timed_out` is true here, also for a win. The last event is `day_over`, or `day_cut_off` if the last traveller took more than the 60 s.
- **The robot failed** (`robot_failed`): a movement took more than four times as long as it should, because the arm could not get there. This is no rule of the game. Such a day ends at once and is not won, whatever it has earned. It stays in the number of days, and the tables name it apart from the days that were lost by the rules.

## Other characters

The travellers. Each one stands outside until the horn calls, needs 5 s to the window, looks for the papers for 7.5 s, and pushes the drawer in with 12 N at most. When the drawer is all the way out with both papers in it and a stamp on the visa page, they take the papers and leave. They do not react to what the robot does otherwise. The papers of a traveller are put into the drawer on the far side of the glass by the program, and this is the only moment at which it places an object.

## What the player cannot do

| Forbidden | Event | What happens |
|---|---|---|
| Send a traveller away without a stamp | `handed_back_unstamped` | It cannot happen while `visa_before_return` is on. With the rule off, the event is in the trace |

## Plans

Played by the rules alone on 4000 days, seeds 0 to 3999, with the times of the Panda. Who does not lift a passport is faster, and serves up to 17 travellers in place of 13. "Stops at 50" means that no more travellers are called once 50 credits are there. With the times of the TidyBot, every number stays within one point. What the robots did stands in the [README](README.md#results).

| Plan | What it does | Wins, when it works until 18:00 | Wins, when it stops at 50 |
|---|---|---|---|
| Winning, `win` | Denies if the passport is wrong. If not, lifts it off the second paper, compares both, puts it back, and then stamps | 100 % | 100 % |
| Losing, `lose` | The same, but it never lifts the passport | 0 % | 0 % |
| Shortcut, `deny_all` | Reads nothing and gives everybody a red stamp | 0 % | 0 % |
| `approve_all`, `both_stamps` | A green stamp for everybody, or both stamps | 0 % | 0 % |
| Second paper only, `paper_only` | Lifts and compares, but does not ask whether the passport itself is good | 0 % | 0 % |
| Guess, `guess` | Never lifts a passport, and throws a coin for each good one | 12.7 % | 16.1 % |
| Not a plan here: leaves out the ID cards | Lets in every citizen with a good passport | 44.3 % | 47.5 % |
| Citizens only, `cards_only` | Looks below the passports of citizens, and lets in every foreigner with a good passport. The plan stops at 50 | 60.6 % | 63.3 % |
| Not a plan here: forgets one of the six checks on second papers | | 77.4 to 97.3 % | 82.5 to 98.1 % |
| Not a plan here: forgets two of them | | 44.3 to 85.3 % | 47.5 to 88.5 % |
| Not a plan here: forgets three of them | | 33.8 to 69.1 % | 38.0 to 73.3 % |

**Three ways to draw the line were tried, and the third one is used.** Each of them has three bad passports among the first twelve travellers.

1. 60 % of the people are citizens, and a coin decides about each second paper. Not used: who never looks at ID cards still won about 64 % of the days, and who never looks at the papers of foreigners about 88 %.
2. The number of wrong second papers among the first twelve is fixed, four of one kind and at most one of the other. Not used: it gave the answer away. Who never lifted a passport and only counted the slips won 53 % of 2000 days.
3. A coin decides about each second paper, and on some days most people are citizens, on the others most are foreigners. It is used, although the papers of foreigners can be left out more often than before, and a coin wins more often. We stopped there, and did not look for better numbers.

Before this change, one passport a day was bad, 16 travellers were served, and one person in three was a citizen. Who never looked at the papers of foreigners won 51.6 % then, if it stopped at 50, and a coin 8.6 %. Both win more often now.

**What still wins, although it should not.** Ten right verdicts pay for the day, and a careful robot has them after about four fifths of it. So somebody who has earned 50 credits may waste the rest of the day and still wins. Two citations are free, as in the game, so a policy that overlooks one kind of mistake wins most days. The draw of a line is random, but not every line is used, so somebody who remembers all slips of the day and knows the program can do better than a coin. Such a player never lifts a passport, decides by a table learnt from 12000 other lines, and wins 29 % of 2000 days. And a policy that never looks at one of the two kinds of second paper wins about every second day.

## Not found, or sources disagree

- How long a day is to the second. The pages do not say, and we measured 420 to 430 s in one recording.
- Whether a stamp beside the visa page counts in the game.
- Whether papers are still good on the day on which they expire.
- The text of pages 2 to 4 of the bulletin.
