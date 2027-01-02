# Rules of Hardspace: Shipbreaker, hardspace-shipbreaker-salvage-ur5e

In Hardspace: Shipbreaker the player cuts apart a ship in orbit and sends every piece to one of three receptacles: the Furnace for material that is melted, the Processor for material that is shredded and reclaimed, and the Barge for intact components. A piece in the wrong place earns nothing. Some components are dangerous: a fuel tank explodes when fire reaches it. This part is the end of the job on one section: the section is already cut, and its loose parts have to be sorted before the shift ends. What makes it hard is that the fuel tank is made of aluminium like the interior panels that go into the Furnace, and it must go to the Barge instead. A round ends when all parts are in a receptacle, when the tank explodes, or when the shift is over.

The sources below were found by a web search of an AI assistant (Codex, OpenAI), which returned each link with the quote given here. Henry Shen has checked them and the task before submission; nothing was checked by playing the game. Several are player guides and forum answers, not official pages; the column says so.

## Sources

- S1: [Steam Community shipbreaking guide](https://steamcommunity.com/sharedfiles/filedetails/?id=2135714229), player guide: the Furnace takes "glass and aluminium panels which make the interior of the ship"; the Barge takes "furniture, reactor, engines, nacelles (boosters), computers, switches, cargo"
- S2: [Neoseeker, Salvage](https://www.neoseeker.com/hardspace-shipbreaker/Salvage), guide: "Components such as the Ship's hull and big Nanocarbon Panels go into the Processor."
- S3: [Gamepur, how to release fuel from a thruster](https://www.gamepur.com/guides/how-to-release-fuel-from-a-thruster-in-hardspace-shipbreaker), guide: "Bring the fuel tank far away from your work area, and turn it in at the barge."
- S4: [Official Steam update notes](https://store.steampowered.com/news/posts/?appgroupname=Hardspace%3A+Shipbreaker&appids=1161580&enddate=1668679286&feed=steam_community_announcements), official: "before the flames reach the Fuel Tank (which will explode!)"
- S5: [GameGrin preview](https://www.gamegrin.com/previews/hardspace-shipbreaker-preview/), press: "if it goes in the wrong place you're not awarded any credits for it", and "it needs incinerating in the furnace, reclaiming in the processor or saving in the barge"
- S6: [Steam discussion](https://steamcommunity.com/app/1161580/discussions/0/832747107402283728/), player answer: "if it's aluminum and goes in the the processor, both are counted as DESTROYED"
- S7: [Steam discussion](https://steamcommunity.com/app/1161580/discussions/0/2299597907735731853/), player answer: "the full shift is 15 minutes long"
- S8: [GameGrin review](https://www.gamegrin.com/reviews/hardspace-shipbreaker-review/), press: "each goal is basically a certain percentage of the ship salvaged"
- S9: [Steam discussion](https://steamcommunity.com/app/1161580/discussions/0/590688809263412325/), player answer: "Some value is lost from items converted to "Scrap", but the losses from that are marked as "Destroyed.""

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `furnace_takes` | an aluminium interior panel or a glass pane comes to rest in the intake well of the Furnace | the part is salvaged: its value is credited and one point is scored | values shown by the game per piece | source S1, S5 | aluminium panel 150, glass pane 100 credits | own choice: we have no numbers for these pieces |
| `processor_takes` | a steel hull plate or a nanocarbon panel comes to rest in the well of the Processor | the same | as above | source S2, S5 | hull plate 300, nanocarbon panel 400 credits | own choice, as above |
| `barge_takes` | a computer or the fuel tank comes to rest in the well of the Barge | the same | as above | source S1, S3 | computer 500, fuel tank 250 credits | own choice, as above |
| `wrong_receptacle_no_credit` | a part comes to rest in a well where it does not belong | no credit. Its value counts as destroyed, and the event `wrong_receptacle` is told | none | source S5, S6, S9 | all of its value | own simplification: the game treats a wrong piece in the Barge more gently (S6); here every wrong receptacle is the same |
| `volatile_explodes` | the volatile fuel tank comes to rest in the Furnace | it explodes, everything not yet credited counts as destroyed, and the shift ends, lost | none | source S4 says fire makes a fuel tank explode. That the Furnace's fire does so is **own reading** of S4, not a quote | the shift ends at once | own choice: in the game an explosion damages what is near; here it ends the round, so that the decision cannot be made up later |
| `quota` | all six parts are in a receptacle (the section is cleared) | the contract is met, one point, if the credited salvage reaches the quota; otherwise the round is lost (`quota_missed`) | goals are a share of the ship salvaged | source S8 | 75 % of the section's value, 1275 of 1700 credits | own choice of the number |
| `shift_timer` | 900 s of simulated time have passed | the shift is over, the round is lost as a timeout | 15 minutes | source S7 | 900 s | kept, although our section is much smaller than a ship |

The numbers are in `env/rules.py` (`NUMBERS`) and `env/layout.py` (`PARTS`).

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Three receptacles, each for its own kind of material | kept | it is the decision of the task |
| Fuel tank that explodes in fire | kept, as a rule of the Furnace | own reading of S4, see above |
| No credit in the wrong receptacle | kept | S5, S6 |
| Shift of 15 minutes | kept | S7 |
| Zero gravity, the grapple, thrusters | left out | the robot works on the ground; the bay has gravity (own simplification) |
| Cutting the ship apart, cutter, splitsaw, demo charges | left out | the section is already cut into six loose parts |
| Depressurising rooms, reactors, coolant, electricity | left out | not needed for this decision |
| Oxygen, fuel, suit damage, debt, upgrades | left out | the player's own resources, not the salvage |
| Scanner that names the material of a piece | kept, as `hud()["scanner"]` | the player sees the material and value of what is targeted |
| Size of the pieces | changed | small models of 60 to 80 mm that fit the hand of the Panda and the 2F-85 (own choice) |

## Scoring, start, and end

- Score of the game: credits of salvage, the sum of the values of the parts in the right receptacle (0 to 1700). This is `source_score`
- Benchmark score: own points. One for each part in its right receptacle (6) and one for the contract met (1), 7 in all, given as 0 to 100. This is `benchmark_score`, kept apart from the credits
- Start of a level: the robot stands in the middle of the bay, the six parts lie on six places of the work table in an order that the seed mixes, each shifted by up to 1 cm and turned
- The level is completed when: all six parts are in a receptacle and the credits reach the quota (`shift_complete`)
- The level is lost when: the fuel tank explodes in the Furnace (`explosion`), or the section is cleared below the quota (`quota_missed`)
- Time limit, and whether the game has it or you added it: 900 s, the shift of the game (S7). A timeout ends with `shift_over`

## Other characters

None.

## What the player cannot do

- Putting a part into a receptacle where it does not belong. The game allows it and pays nothing (S5). The rules tell `wrong_receptacle`, which `task.json` lists under `prohibited_events`, so that a shortcut that dumps the parts cannot pass as a win. A trial of the losing plan with the tested rule off also contains it once, because there the tank only melts in the Furnace, which is still the wrong receptacle.
- Dropping a part on the floor (`dropped`) is allowed, and the part is then lost for the round.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning | reads the scanner label of each part and lowers it into the well where its material belongs: hull plate and nanocarbon panel into the Processor, aluminium panel and glass pane into the Furnace, computer and fuel tank into the Barge | contract met, 1700 credits | 16 seeds, and 16 new seeds |
| Losing | the same, with one change: it sorts the fuel tank by its metal, aluminium, into the Furnace | the tank explodes, the shift ends with 450 credits | 16 seeds, and 16 with `volatile_explodes` off, where it completes with 1450 credits (85 %) |
| Shortcut | drops every part into the Processor, without sorting | four parts earn nothing, `quota_missed` with 700 credits | 16 seeds. With `wrong_receptacle_no_credit` off it completes, with `wrong_receptacle` in its trace |
| Nothing | stands still | the shift ends after 900 s | 1 seed |

## Not found, or sources disagree

- No source says in so many words that a fuel tank put into the Furnace explodes. S4 says a fuel tank explodes when flames reach it, and we assume the Furnace's fire does that.
- The credit values of the pieces and the quota are our own.
- S6 says a wrong piece in the Barge can stay undestroyed. We treat every wrong receptacle alike.
- Steel to the Furnace, or plastics to the Processor: not found, so the task has no plastic parts and the steel hull plate goes to the Processor (S2).

## Robots

The three folders of this level, for the Panda, the UR5e, and the Gen3, play the same rules, with the same numbers and the same seeds. No time is scaled for any robot. In the scene, only the column under the arm changes: 0.30 m high and 0.15 m ahead of the middle of the base for the Panda, 0.30 m, 0.22 m ahead and 0.15 m to the right for the UR5e, 0.45 m, 0.30 m ahead and 0.15 m to the right for the Gen3 (see `env/robot.py`).
