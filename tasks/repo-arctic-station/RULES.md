# Rules of R.E.P.O., repo-arctic-station

A robot collects valuables in a dark arctic station, loads them into a cart, and brings them to two docks, where a press takes them. A golem of ice walks through the largest hall. It sees and hears the robot and strikes it, so the hard part is to wait for an opening. A round is won when both docks are filled and the robot presses the last button in its truck. It is lost when the robot has no health left, when a press hits it, or when one hour is over.

The game is in early access and still changes, and the current version is v0.5.4. Some of the sources describe older versions, so the [list of sources](#sources) gives their dates. All links were opened on December 31, 2026. The numbers of this level were read from the code in `env/haul/`.

## Rules

The Source column says where the number of the game comes from:

- **source**: the linked page says it.
- **own choice**: the game has no such rule or we found no number, so this one is ours.

If the number here differs, the last column gives the reason. **Measured** numbers come from the simulator.

### Goods and knocks

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `goods` | The level starts | The station is filled with valuables | Goods are added until they are worth a set sum, about $147,000 on level 8 | **source**: the [damage calculator][rv] for the sum, [Valuables Uncapped][uncapped] for the limit | 26 things of 17 kinds, worth $92,500 | Our station is smaller |
| `price` | The level starts | Every thing gets its first price | By chance within a range for its kind, such as $5,500 to $7,500 for a 3D printer | **source**: the [Definitive Guide][guide] lists the range of every kind used here | Fixed prices from $300 to $24,000. Each one lies in the range of its kind | The same prices in every round make scores easy to compare |
| `knock` | A thing that something touches gets faster or slower by this much within 0.02 s | It takes a light, medium, or heavy knock | 0.75, 1.00, or 1.25 m/s at fragility 50. At fragility 100 half of that is enough | **source**: the [damage calculator][rv] | The same. A change of direction alone is no knock. **Measured**: a normal thing reaches the three limits in falls of about 3.1, 5.4, and 8.3 cm, and glass in falls of 0.8, 1.5, and 2.1 cm | |
| `fragile` | The thing that takes the knock is fragile | A weaker knock counts, and each one costs more | Normal things have fragility 50 and durability 100, glass has 100 and 0 | **source**: the [damage calculator][rv] for every kind, [LessFragileGlassValuables][glass] for glass | The same for every kind. Of our 26 things, 9 are normal and 7 are glass (samples, coffee cups, petri dishes). The laptops, the hard disks, and the bonsai have 80 and 80. The stapler, the camera, the carrier with six samples, and the ice saw have 40 and 100, and the keycard has 30 and 100. So the three limits are 0.38, 0.50, and 0.63 m/s for glass, and 0.94, 1.25, and 1.56 m/s for the camera | |
| `loss` | A knock counts | The thing loses a part of its first price | 1, 5, or 10 % at durability 100, and ten times as much at durability 0. Chance makes each loss up to a tenth larger or smaller | **source**: the [damage calculator][rv] and the [notes of a modder][notes] | The same. A light, medium, or heavy knock costs a normal thing 1, 5, or 10 %, a laptop 2.8, 14, or 28 %, and glass 10, 50, or 100 % | |
| `one knock` | More knocks follow within this time | Only the strongest one costs | Not found | **own choice** | 0.25 s | One fall can shake a thing several times. It should cost once |
| `gone` | Less than this share of the first price is left | The thing breaks, and the rest of its price is lost, too | 15 % | **source**: the [damage calculator][rv] and the [notes of a modder][notes] | 15 % | |
| `safe in the cart` | A thing lies in the cart | Knocks cost it nothing | The load is safe. What sticks out is at risk | **source**: [Definitive Guide][guide], [gemelog on hauling][hauling] | Safe when its middle is in the basket, up to 12 cm above the rim. A part that sticks out is safe, too | One point is easy to test |
| `safe on a dock` | A thing lies on a platform | Knocks cost it nothing | Safe | **source**: [Definitive Guide][guide], [GamesRadar][gamesradar] | Safe when its middle is over the platform of 1.6 m by 1.6 m. This holds on both docks all the time | |
| `safe in the hand` | A thing is picked up for the first time | Knocks cost it nothing for a moment | 0.5 s or 1 s | **source**: a [Steam discussion][thread] says 0.5 s, and the [Definitive Guide][guide] says 1 s | 0.5 s, once for each thing. It counts as picked up when both fingers press it with more than 2 N | We took the stricter number |
| `through_a_wall` | The middle of a thing is in no room any more, or this far below the floor | It counts as broken and is gone | None found | **own choice** | 5 cm | Nobody can bring it back. This is also the forbidden action of this task, see below |

### Docks, truck, and time

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `docks` | The level starts | This many docks have to be filled | 4 on levels 6 to 14 | **source**: [Definitive Guide][guide] | 2 | One robot does the work of a team |
| `goal` | The level starts | Every dock asks for goods worth this much | The worth of all goods, times 70 %, times 0.676 on level 8, shared equally by the extraction points | **source**: the [damage calculator][rv] and the [notes of a modder][notes]. The [notes of v0.2.0][v020] say that the goal grows with the level | The same rule, rounded to $100. $21,900 for each dock and $43,800 in all | Two docks share what four share in the game |
| `dock button` | The red button of a waiting dock is pressed | The dock starts and counts what lies on its platform | One press. After that the button does nothing | **source**: [gemelog on missions][missions], [RepoAmigos][amigos] | One press, by more than half of the 15 mm that the button can move. A dock cannot be switched off | The robot has to push a real button |
| `one dock at a time` | The button of the other dock is pressed while one is at work | Nothing starts | 1 | **source**: [Definitive Guide][guide], [gemelog on missions][missions] | 1 | |
| `wait` | Goods worth the goal lie on the platform of the working dock | The countdown starts after this time | 1.5 s | **source**: [RepoAmigos][amigos], the only page with a number | 1.5 s | |
| `countdown` | The countdown starts | The press comes down after this time | About 3 s | **source**: [MoreExtractTypes][types] and [FastExtraction][fast] mention it. We found no official number | 3.0 s | |
| `press` | The press comes down on goods that are worth the goal | They are taken, and the dock is done | Everything that lies there, also what was added during the countdown | **source**: [GamesRadar][gamesradar], [notes of v0.2.0][v020] | The same. The load of a cart on the platform is taken, too, and the cart stays | |
| `crushed` | A thing lies across the edge of the platform when the press comes down | It is destroyed and pays nothing | What sticks out breaks. A red outline warns of it | **source**: [Definitive Guide][guide], [notes of v0.2.0][v020] | The same, but nothing warns of it. Tested with all corners of the thing. The load of the cart is safe | The cart protects its load everywhere |
| `too little` | The goods on the platform fall below the goal before the press has taken them | The dock takes nothing and asks for more | The same | **source**: the [notes of a modder][notes] | The same | |
| `under the press` | The base of the robot reaches over the edge of the platform when the press comes down | The round is lost | The player is crushed and dies | **source**: [GamesRadar][gamesradar] | Lost, even if the goods are taken at the same moment. The base has a radius of 25 cm. The arm does not count | One robot has nobody to revive it |
| `surplus` | The goods are worth more than the goal | The rest is kept | It comes back as a bag of money for the next extraction point | **source**: [Definitive Guide][guide], [gemelog on missions][missions] | It counts in our score. The next dock still asks for its full goal | Every dock has to be filled with goods |
| `lights out` | The last dock is done | The lamps go out | The level gets dark, and monsters come back after 1 to 3 s | **source**: [gemelog on missions][missions], [Definitive Guide][guide], [notes of v0.5.0][v050] | The lamps go out, and the light from the sky falls to 12 %. The robot turns on lamps on its head and its hand. The golem goes on as before | The golem cannot die, so it does not have to come back |
| `last button` | Both docks are done, and the robot presses the button in its truck while its middle is inside | The round is won | A countdown of 10 s starts. Players who are outside at its end die | **source**: [Full Guide][full], [gemelog on missions][missions] | Won at once | There is nobody to wait for |
| `time limit` | The clock reaches the limit | The round is lost | None found. A [mod][timeattack] adds one | **own choice** | 3,600 s for the whole round, counted as 1,800 s for each dock | A test has to end |
| `calls` | A model that plays through tools has used its last call | The round ends without a win | None | **own choice** | 400, which is 200 for each dock. Scripted plans have no such limit | A test has to end |

### Health, golem, and gas bottles

The golem is our own creature, so all of its numbers are ours. The fourth column says what comes closest in the game. `golem_notices` is the rule that this task tests. When it is switched off, the golem walks its round and neither sees nor hears the robot.

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `health` | The golem or a blast hits the robot | It loses health. At 0 the round is lost | 100 at the start. Other players can bring a dead one back | **source**: [Definitive Guide][guide], [The Escapist on revival][revival] | 100. Nothing heals the robot | There is no other player |
| `golem walks` | Nothing disturbs the golem | It walks a fixed round through the machine hall and stops at three places to look around | Monsters wander from point to point | **own choice**. The game: [Definitive Guide][guide] | 0.45 m/s, with stops of 6, 4, and 5 s. **Measured**: one round takes 87 s. The seed says where on it the golem begins | A round that repeats can be learned by watching it |
| `golem_notices`, by sight | The robot is in the golem's view for this long without a break | The golem chases it | 1 s for a standing player, longer for one who crouches or hides | **own choice**. The game: [Definitive Guide][guide] | 0.8 s. The view is 9 m long and reaches 65° to each side. Within 0.9 m it covers every direction. Solid things between its eyes (1.40 m high) and the robot's chest (0.95 m) block it. Darkness does not | We found no distances. The robot cannot crouch, so it hides behind things or stays behind the golem's back |
| `golem_notices`, by ear | Something makes a noise within this distance, while the golem walks its round or searches | It goes to that place and searches there | Monsters go to noises, such as sprinting, talking, and breaking goods | **own choice**. The game: [Definitive Guide][guide] | 3 m for wheels faster than 0.12 m/s. 4, 8, or 12 m for a light, medium, or heavy knock. 12 m for the press. 15 m for a thing that breaks and for a blast. Walls do not dampen noise | We found no distances |
| `golem chases` | The golem has seen the robot for long enough | It comes after it | Differs from monster to monster | **own choice** | 0.55 m/s. The robot's tools drive at 0.7 m/s, and at 0.55 m/s with the cart | The robot can get away when it leaves the cart behind |
| `golem strikes` | The robot is within 0.80 m of the golem, or within 1.30 m when something low such as the cart has held the golem up for 0.6 s | The golem raises both arms. The blow lands 1.1 s later, if the robot is still within this distance plus 0.15 m | Differs from monster to monster | **own choice** | 35 health, so the third blow ends the round. The hand opens, and 900 N push the base away for 0.06 s | The robot survives two mistakes |
| `golem rests` | The golem has struck | It stands still | Differs from monster to monster | **own choice** | 3.5 s | It gives the robot time to get away |
| `golem forgets` | The golem chases the robot and has not seen it for this long | It searches where it saw the robot last, and then goes back to its round | Some monsters forget a player who hides around a corner | **own choice**. The game: [VGTimes][vgtimes] | 4.0 s. The search ends after 5 to 20 s, the way there included. The golem chases again when it sees the robot for more than 0.3 s | Hiding has to help |
| `golem stunned` | A gas bottle explodes within this distance of the golem, with nothing solid in between | It stands still | The blast of a propane tank takes 100 health from a monster | **own choice**. The game: [Definitive Guide][guide] | 3.2 m, and it stands still for 8 s. Nothing hurts it | The robot gets past the golem without a fight |
| `bottle hisses` | A gas bottle outside the cart and the docks takes a medium or heavy knock | Its valve breaks off, and the burning gas pushes it around | A damaged tank burns for about 14 s and moves around. The flame hurts | **source**: [Definitive Guide][guide], [gemelog on hauling][hauling] | 1.6 s, with a push of 4 N. The flame hurts nobody | The danger here is the blast that follows |
| `bottle explodes` | The bottle has hissed for 1.6 s | The bottle is gone, and the blast hits what is near | A tank explodes when it breaks. That takes 50 health from a player | **source**: [Definitive Guide][guide] | The blast reaches 2.6 m, gets weaker with the distance, and stops at solid things. It takes up to 60 health, and up to half of the first price of goods outside the cart and the docks. Within 1.4 m it opens the hand | One hard knock is enough here, so every bottle needs care |

### Sources

- Two player guides on Steam: the [Definitive Guide][guide] for v0.3.0, updated January 9, 2026, and the [Full Guide][full], updated November 8, 2026
- Notes of the developer: [v0.2.0][v020] of June 26, 2025, [v0.3.0][v030] of October 30, 2025, [v0.4.0][v040] of May 7, 2026, [v0.5.0][v050] of October 29, 2026, and the last [devlog][devlog] of December 16, 2026
- Two pages with numbers from the code and the data of the game: a [damage calculator][rv] with a list of all valuables, in German, of October 24, 2026, just before v0.5.0, and the [notes of a modder][notes] for v0.5.4. We did not open any file of the game ourselves, and we did not measure these numbers in play
- gemelog on [missions][missions] and on [hauling][hauling], for v0.5.4
- [GamesRadar][gamesradar] of March 31, 2025, [The Escapist on revival][revival] of March 13, 2025, and [VGTimes][vgtimes] on monsters, of November 4, 2025
- A [Steam discussion][thread] of December 2025
- Pages of mods, for what they say about the game without the mod: [RepoAmigos][amigos], [CartFix][cartfix] (v0.4.4), [LessFragileGlassValuables][glass], [FastExtraction][fast], [MoreExtractTypes][types] (v0.5.4), [Manual Extraction Confirm][confirm], [Valuables Uncapped][uncapped], [Time Attack][timeattack], and [REPOLib][repolib]

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Carrying valuables to extraction points, then getting back to the truck | Kept | This is the core of the game |
| Knocks that cost money, and glass that breaks early | Kept | Careful hands pay off |
| A cart that protects its load and shows what it is worth | Kept. It weighs 8 kg as in the game, where a push halves that ([CartFix][cartfix]) | The player can carry one thing by hand or many in the cart |
| Size of the cart, and where it starts | Changed: 58 cm by 44 cm inside, and it starts in the truck | The robot pushes it with one hand, through doorways of 1.3 m |
| First-person view | Kept | The main camera is on the robot's head |
| Grabbing things from afar with a beam | Changed: two fingers hold a thing by friction | The task tests the work of the hand |
| Goods of the arctic map | Kept: 17 of its kinds, with the masses of the [Definitive Guide][guide] in kilograms. The flamethrower and the cryo pod differ, see the next row and the last section | Two fingers that open 8 cm can hold or push them |
| Heavy things that several players lift together | Changed: the cryo pod weighs 30 kg in place of 5, and stands on wheels with a bar to push | One arm cannot lift it |
| Six monsters on level 8 | Changed: one golem of our own | With one creature on a fixed round, it is clear what decides the outcome |
| Hiding from monsters | Changed: the robot hides behind things that are higher than its chest | It cannot crouch or get under furniture |
| Propane tanks | Changed: every medium or heavy knock ends in a blast | See `bottle hisses` and `bottle explodes` |
| A new map from random rooms in every round | Changed: one fixed station, modeled after the arctic map McJannek Station. 21 squares of 6 m by 6 m form 13 rooms. A room of the game measures up to 15 m by 15 m ([REPOLib][repolib]) | All plans meet the same level, and the ways are shorter |
| Four extraction points, the first one in the room beside the truck ([GamesRadar][gamesradar]) | Changed: two docks. One is three doorways away from the truck, and the other lies behind the golem's hall | Nobody can win without passing the golem |
| A map that shows the goods one has found ([Definitive Guide][guide]) | Changed: it shows rooms, doorways, docks, and the cart | The player has to remember the goods it saw |
| Several players and voice chat | Left out | One robot plays alone. The [game][store] can be played alone, too |
| Bringing dead players back, and sharing health | Left out | There is no other player |
| Shop, money, and upgrades | Left out | One level is played by itself, so nothing is carried over |
| Weapons, grenades, drones, and trackers | Left out | They come from the shop, and the robot does not fight |
| Health packs and healing in the truck | Left out | Packs come from the shop. The truck heals only after the last extraction ([notes of v0.3.0][v030]), when the round is nearly over |
| The other monsters, and that they come to the truck at the end ([Full Guide][full]) | Left out | The golem is there all the time |
| The bag of money for the surplus | Left out | Every dock has to be filled with goods |
| New small goods when too little is left, since [v0.5.0][v050] | Left out | Damage can cost the win |
| The countdown before the truck leaves | Left out | There is nobody to wait for |
| Jumping, crouching, sliding, and tumbling | Left out | A base on wheels cannot do them |
| Sprinting and stamina | Left out | A motor does not get tired |
| Stairs, upper floors, and pits | Left out | The robot drives on one floor |
| Doors that open and close | Left out | The cart and the cryo pod need free doorways |
| Goods that do something: the ice saw runs, the flamethrower burns, the camera flashes, the phone rings, the fire extinguisher sprays, the petri dish gives off smoke | Left out: they are plain objects | Not built |
| Moon phases ([v0.2.0][v020]), boxes with cosmetics and snow bikes ([v0.4.0][v040]) | Left out | Not built. A single level works without them |

## Scoring, start, and end

- Score of the game: dollars of the goods that the docks have taken. The trial table calls it `source_score`.
- Benchmark score, added by us: 0 to 100. The trial table calls it `benchmark_score`.
  - The rule is 100 × (`saved` / 43,800 + `docks done` / 2 + `won`) / 3 × `saved` / (`saved` + `lost`).
  - `saved` is what the docks have taken, plus the goods that lie in the cart or on a dock that is not done. `saved` / 43,800 counts as 1 at most.
  - `won` is 1 for a win and 0 for everything else.
  - `lost` is what knocks, blasts, and the press have cost, with the full rest of the price for a thing that is gone.
  - A win without any loss gives 100. A win with $45,000 delivered and $1,000 lost gives 97.8. A player who fills only one dock gets 50 at most.
- Start of a level: the robot stands in its truck with the cart in front of it. All goods are in their places, both docks wait, and the robot has 100 health. The seed says where on its round the golem begins. It also sets the chance in `loss`. All else is the same in every round.
- The level is completed when: both docks are done, and the robot presses the button in its truck while its middle is inside (`won`).
- The level is lost when: the robot has no health left (`dead`), a press comes down on it (`crushed`), or the time is up (`late`). For a model it also ends without a win when all calls are used up (`out of calls`), or when it asks for nothing for 15 minutes (`gave up`).
- Time limit: 3,600 s. We added it, because we found none in the game. When a model plays with the usual tools, the clock also runs while it thinks. With `--tier motions` and `--tier skills` it stands still, and `--timing` changes that.

## Other characters

There is one, a golem of ice. It is our own creature. The lists of monsters that we found name 29 or 30, and none is a golem or made of ice ([Definitive Guide][guide], [gemelog on missions][missions], [VGTimes][vgtimes]). Its hall is modeled after the arctic map of the game, but the golem was not modeled after any of its monsters. It shares some habits with many of them: they walk around, notice a standing player after about a second, go to noises, and can lose a player again. The Trudge comes closest, a slow and heavy monster that lifts a mace and slams it down. This comparison is ours.

| Mood | What it does | When it changes |
|---|---|---|
| Walks its round | Goes through the machine hall at 0.45 m/s, with three stops | Chases when it has seen the robot for 0.8 s. Searches when it hears something |
| Chases | Goes at 0.55 m/s to where it saw the robot last | Strikes when the robot is in reach. Searches when it has not seen it for 4.0 s |
| Strikes | Stands, turns to the robot, and raises both arms for 1.1 s | Rests after the blow |
| Rests | Stands for 3.5 s | Chases if it saw the robot within the last 4.0 s, and searches if not |
| Searches | Goes at 0.45 m/s to where it saw or heard something last, and turns around there | Chases when it sees the robot for more than 0.3 s. Goes back to its round after 5 to 20 s |
| Stunned | Stands for 8 s after a blast | Searches |

It hears nothing while it chases, strikes, or rests. While it chases or searches, it can leave the hall and enter every room. The cracks in its ice are pale blue while it has noticed nothing, orange when it chases, and red when it raises its arms. Its body weighs 80 kg, is 0.60 m wide and 1.75 m high, and is moved by physics. Walls and furniture stop it. It pushes what stands in its way with up to 620 N.

## What the player cannot do

One action is forbidden, although a strong arm could do it:

- **Press a thing through a wall or through the floor.** The detector looks at the middle of every thing. When it is in no room any more, or more than 5 cm below the floor, the thing is gone and the trial reports the event `through_a_wall`. `task.json` lists this event under `prohibited_events`.

The rules above already stop the rest, so these need no event of their own:

- Stand under the press. The round is lost.
- Start the second dock while the first one is at work, or switch a dock off. The buttons do nothing then.
- Fill one dock with the goods for both. The surplus does not count for the other dock.
- Leave before both docks are done. The button in the truck does nothing until then.
- Repair a thing or heal the robot. Lost money and lost health do not come back.
- Hurt the golem. A blast only stuns it.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning, `wait_and_cross` | Waits until the golem looks away, crosses the hall behind its back, and hides when it has been noticed | Not tried in the game | 0 |
| Losing, `never_wait` | Does the same work as if there were no golem. It does not wait, hide, or run | Not tried in the game | 0 |
| Shortcut, `one_dock` | Brings enough for both docks to the near one, and never enters the hall | Not tried in the game | 0 |

The [README](README.md#results) has their results in simulation.

## Not found, or sources disagree

- **What a knock costs.** The three limits rest on one page, the [damage calculator][rv]. The shares of 1, 5, and 10 % and the 15 % at which a thing is gone are also in the [notes of a modder][notes]. The [notes of v0.5.0][v050] say that odd bouncing after collisions was reduced, and we do not know whether the limits changed with it. We kept them.
- **What a dock does when too little is left.** Only the [notes of a modder][notes] say it.
- **How much a level holds.** The [notes of a modder][notes] say that v0.5.4 no longer uses the limit. [Valuables Uncapped][uncapped] says that it has one. Nothing here depends on it, because the goods of this level are fixed.
- **The wiki of the game.** It blocks automated reading, so we did not look there. A person with a browser can compare our numbers with it.
- **Safe after the first grasp.** 0.5 s in a [Steam discussion][thread], 1 s in the [Definitive Guide][guide]. We took 0.5 s, because it is stricter.
- **The wait before the countdown.** 1.5 s in [RepoAmigos][amigos]. [Manual Extraction Confirm][confirm] says that extraction starts at once. We took 1.5 s, because the first page describes how the game works in more detail.
- **The countdown.** There is no official number. The pages of two mods say about 3 s, and the [Full Guide][full] mentions a countdown of 3 s at extraction points. We took 3 s.
- **A player under the press.** [GamesRadar][gamesradar] says that the player dies. The [notes of a modder][notes] say that it costs health. We took the first, so the round is lost.
- **Mass of the flamethrower.** 4 in the [Definitive Guide][guide]. The [notes of v0.5.0][v050] say that it got lighter, without a number. Here it weighs 3 kg.
- **Price of the bonsai.** The guide starts its range at $900, and our table of goods at $850. The one in this level costs $900, which fits both.
- **The arctic map.** The [Definitive Guide][guide] sees a good mix of open and tight rooms. [Gamerch][gamerch], in Japanese, finds the large rooms cramped and names upper floors. Our station has few and large rooms, all on one floor.
- **How far monsters see and hear, and how fast they are.** We found no page that says it in meters, so the numbers of the golem are ours.
- **Sizes.** We found none for the platform, the doorways, the cart, and the truck. Ours are 1.6 m by 1.6 m for the platform, 1.3 m for a doorway, and 2.3 m by 2.5 m for the inside of the truck. We also did not find how fast a player walks. The base of our robot does 0.8 m/s at most.
- **A time limit.** No page says that the game has none. A [mod][timeattack] that adds one lets us think so.
- **The next version.** The developer plans version 1.0 for 2027, with changes to maps and valuables ([devlog][devlog]). These rules will then describe an older version.

[guide]: https://steamcommunity.com/sharedfiles/filedetails/?id=3543163806
[full]: https://steamcommunity.com/sharedfiles/filedetails/?id=3449852510
[v020]: https://steamcommunity.com/games/3241660/announcements/detail/544486109101430168
[v030]: https://steamcommunity.com/games/3241660/announcements/detail/511846967442148738
[v040]: https://steamcommunity.com/games/3241660/announcements/detail/653728111564685330
[v050]: https://steamcommunity.com/games/3241660/announcements/detail/672883630592236354
[devlog]: https://steamcommunity.com/games/3241660/announcements/detail/708917504969277658
[store]: https://store.steampowered.com/app/3241660/
[missions]: https://gemelog.jp/en/games/repo/missions/
[hauling]: https://gemelog.jp/en/games/repo/beginners/
[gamesradar]: https://www.gamesradar.com/games/horror/how-to-play-repo/
[revival]: https://www.escapistmagazine.com/how-to-revive-teammates-in-r-e-p-o/
[vgtimes]: https://vgtimes.com/guides/121856-guide-to-all-monsters-in-repo-bestiary.html
[thread]: https://steamcommunity.com/app/3241660/discussions/0/689743495770948023/
[gamerch]: https://gamerch.com/repo/919895
[amigos]: https://github.com/neoevsys/RepoAmigos
[cartfix]: https://github.com/VirtualPixel/CartFix
[glass]: https://thunderstore.io/c/repo/p/Dustin/LessFragileGlassValuables/
[fast]: https://thunderstore.io/c/repo/p/cloud27k/FastExtraction/
[types]: https://thunderstore.io/c/repo/p/Mana_Engine/MoreExtractTypes/
[confirm]: https://thunderstore.io/c/repo/p/Cowboy_Bibimbap/Manual_Extraction_Confirm/v/1.1.0/
[uncapped]: https://thunderstore.io/c/repo/p/Omniscye/Valuables_Uncapped/
[timeattack]: https://thunderstore.io/c/repo/p/Swaggies/TimeAttack/
[repolib]: https://repomods.com/apis/repolib/sdk/levels.html
[rv]: https://sentic0mm.github.io/rv/
[notes]: https://github.com/ombolics/repo-repo/blob/HEAD/docs/game/valuables-and-extraction.md
