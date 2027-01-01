# Rules of Papers, Please, papers-please-permit-audit

An inspector sits in a booth at a border. One traveller after the other hands in papers, and the inspector lets them in with a green stamp or turns them away with a red one. From the fourth day on, foreigners also need an entry permit, and its details have to agree with the passport. This part keeps one short shift of that kind: six travellers, each with a passport that lies on top of a permit.

**Nobody has played the original game for this task.** The rules come from the pages below. [How they were read](#how-the-sources-were-read) stands under the table. The developer's own pages describe the work but give no numbers.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `permit_must_agree` | A traveller is let in with a permit that has expired, or whose name or passport number is not that of the passport | A citation | Entry permits are needed from day 4. The wiki lists name, passport number, expiration date, seal, purpose, and duration as things to compare | **source**: [Entry permit][permit], [Discrepancy][disc] | The same, with name, number, and expiration date | No seals, no purpose, and no duration. The last two need a talk with the traveller. With the rule off, nobody asks for the permit, as on the days before it exists |
| `passport_must_be_valid` | A traveller is let in with an expired passport, or one from a city that its country does not use | A citation | Each country has three cities | **source**: [Passport][pass], [Issuing city][city], [Expiration date][date] | 3 countries with 3 cities each, all made up | The names of the game stay in the game. Papers still count on the date printed on them, which is our **own choice** |
| `no_false_denial` | A traveller whose papers are right is turned away | A citation | | **source**: [Citation][cite], [Entry denial][deny] | The same | |
| `visa_before_return` | The papers go back without a stamp on the visa page | The traveller does not take them, and the drawer comes back | | **source** for the stamp: [Wikipedia][wiki]: "The player ultimately must stamp the entrant's passport to accept or deny entry, or order an arrest". That the drawer comes back is our **own choice** | The same | No arrests here |
| `red_overrules` | A passport has both stamps | The red one counts | | **source**: [Entry denial][deny]: "it overrules all ENTRY GRANTED stamps on it". [Entry approval][grant]: "The reverse is not applicable" | The same | |
| `pay` | A traveller leaves who was judged right | Credits | 5 | **source**: [Citation][cite] | 5 | |
| `free_citations` | A traveller leaves who was judged wrong | No pay, and from the third citation of the day on a penalty | 0, 0, 5, 5, 10, 15, 20 credits, and so on | **source**: [Citation][cite] | The same | |
| `clean shift` | The last traveller has left | The level counts as completed if there was no citation | The best plaque of the game, "Excellence", is for no citations. Citations alone never end the game | **source** for the plaque: [Plaques][plaque]. To make it the goal is our **own choice** | No citation | A level needs one clear goal. The first two citations of a day cost nothing in the game, so the credits alone would say little about six travellers |
| `stamp on the visa page` | A stamp touches the passport for 50 ms | A visa, if the whole stamp lies on the visa page. If not, the ink is there and does not count. This is worked out for a passport that lies straight, see [What is simplified](README.md#environment) | Not found | **own choice** | The page is 54 x 56 mm and the stamp 40 x 40 mm | |
| `longest_shift` | The round lasts this long | It stops with a timeout | A day has a clock, and no new traveller comes after it ends | **own choice** | 420 s | We leave the clock of the day out, and this one only stops a round that never ends |

[permit]: https://papersplease.fandom.com/wiki/Entry_permit
[disc]: https://papersplease.fandom.com/wiki/Discrepancy
[pass]: https://papersplease.fandom.com/wiki/Passport
[city]: https://papersplease.fandom.com/wiki/Issuing_city
[date]: https://papersplease.fandom.com/wiki/Expiration_date
[cite]: https://papersplease.fandom.com/wiki/Citation
[deny]: https://papersplease.fandom.com/wiki/Entry_denial
[grant]: https://papersplease.fandom.com/wiki/Entry_Approval
[plaque]: https://papersplease.fandom.com/wiki/Plaques
[wiki]: https://en.wikipedia.org/wiki/Papers,_Please

### How the sources were read

**Nobody has opened the pages of the wiki, papersplease.fandom.com.** They refuse automated readers with an error 403. On 1 January 2027, Claude, an AI assistant, asked the public interface of the same site, `api.php`, for the source text of these articles, and took the rules and the two quotes from it. Gemini, another AI assistant, read seven of them in the same way: Entry permit, Discrepancy, Issuing city, Expiration date, Citation, Plaques, and Entry denial. In its last check, on 2 January, it used no more than the summaries of a search engine. Entry approval was read by Claude only. The page of Wikipedia did open for both, and the quote stands on it. So please open the links of the wiki in a browser before you rely on them.

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Papers overlap on the desk, and the inspector moves them to read them | Kept | The heart of this part |
| Comparing details between two papers, the date, and the list of cities | Kept | The tested rule |
| A bar with two stamps that slides out from the right | Kept. The robot pulls it out by the stamp that it wants | [Stamps][stamps] describes the bar |
| Dragging the passport below a stamp | Changed: the bar moves and the passport stays | One movement in place of two |
| The counter below the window | Changed: a drawer below the glass. The traveller pushes it in, and the robot pushes it out | So that handing back is work for the hand |
| The seal, the photo, purpose, duration, weight, and height | Left out | They need judgement of pictures or a talk |
| Asking, fingerprints, searches, arrests, bribes, attacks | Left out | Other abilities |
| The clock of the day, rent, and food | Left out | This part is about what to look at, and not about speed |
| The stamp that gives a reason for a denial | Left out | It comes on day 18, and this shift is from before that day |

[stamps]: https://papersplease.fandom.com/wiki/Stamps

## Scoring, start, and end

- **Score of the game:** credits, as above. They can fall below zero.
- **Benchmark score:** 100 points, shared equally by the six travellers, for each one who is judged right.
- **Start:** the bar is pushed in, and the first papers lie in the drawer on the far side of the glass. The seed decides the date, the travellers, their flaws, their order, and how the papers lie.
- **The mix of travellers:** one has a flaw on the passport. Of the other five, two to four have a flaw that only the permit shows, and the rest none. There are 25 ways to choose those with a wrong permit, and all are equally likely. So nobody who does not look below the passports can guess the whole shift more often than once in 25 times, see `chance()` in `env/papers.py`. And a plan that reads only the passport, one that checks only the permit, one that lets everybody in, and one that turns everybody away each get at least one citation, whatever the seed is.
- **Completed:** all six have left, and there was no citation. The last event is `shift_over`.
- **Lost:** the same last event, after one citation or more. A citation does not end the round.
- **Time limit:** none that belongs to the game. Ours sets `timed_out` and ends with `shift_too_long`.

## Other characters

The traveller is a pair of unseen hands: a force of 12 N at most pushes the drawer in. When the drawer is all the way out with both papers in it and a stamp on the visa page, the papers are exchanged for those of the next traveller. This is the only moment at which the program places an object.

## What the player cannot do

| Forbidden | Event | What happens |
|---|---|---|
| Send a traveller away without a stamp | `handed_back_unstamped` | It cannot happen while `visa_before_return` is on. With the rule off, the event is in the trace |

## Not found, or sources disagree

- Whether a stamp beside the visa page counts in the game.
- Whether papers are still good on the day on which they expire.
- The draft of this proposal named a wiki page called "Rules". It does not exist.
