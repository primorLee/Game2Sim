# Rules of R.E.P.O., repo-magic-academy

A robot with one arm collects valuables in a school of magic and brings them to two docks, where a press takes them. Some of the goods move by themselves: brooms fly from perch to perch, books hop and bite, crystal balls roll, and flasks drift. They all rest now and then, and that is the time to take them. There are pits in the floor and a pool of lava. A round is won when both docks are done and the robot presses the button in its truck.

The level was made after the school of magic of the game, Swiftbroom Academy: a castle with pits and pools of lava in the floors ([bloxodes][bloxodes], [Definitive Guide][guide]). The game is in early access and still changes, and the current version is v0.5.4. Some of the sources describe older versions, so the [list of sources](#sources) gives their dates. All links were opened between December 23, 2026, and January 1, 2027. The numbers of this level were read from the code in `env/haul/`.

## Rules

The Source column says where the number of the game comes from:

- **source**: the linked page says it.
- **own choice**: the game has no such rule or we found no number, so this one is ours.

If the number here differs, the last column gives the reason. **Measured** numbers come from the simulator.

The tested rule is `goods_move`. When the trials switch it off, these goods stand still like all others. A second rule can be switched off, too: without `docks_come_first`, the button in the truck works before both docks are done.

### Goods and knocks

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `goods` | The level starts | The level is filled with valuables | Goods of the school, drawn at random | **source**: the [damage calculator][rv] | 24 things of 17 kinds worth $90,800. Ten of them move: two brooms, three books, two crystal balls, and three flasks. The other 14 are worth $40,400. In the table below, the flying besom is a broom, the Wizard Broom of the game. The biting book is its Chomp Book, and the floating flask its Levitation Potion | The goods that stand still fall $824 short of both goals. So the tested rule matters to everyone |
| `price` | The level starts | Every thing gets its first price | By chance within a range for its kind, such as $5,500 to $7,500 for the crystal ball | **source**: the [damage calculator][rv] | Fixed prices. Each one lies in the range of its kind. Only the master potion, at $4,100, is from the range before v0.5.0, which raised it to $4,500 to $5,000 ([comparison of versions][diffs]) | The same prices in every round make scores easy to compare |
| `knock` | A thing that something touches gets faster or slower by this much within 0.02 s | It takes a light, medium, or heavy knock | 0.75, 1.00, or 1.25 m/s at fragility 50. At fragility 100 half of that is enough | **source**: the [damage calculator][rv] | The same. A change of direction alone is no knock. **Measured**: a normal thing reaches the three limits in falls of about 3.1, 5.4, and 8.3 cm, and glass in falls of 0.8, 1.5, and 2.1 cm |  |
| `fragile` | The thing that takes the knock is fragile | A weaker knock counts, and each one costs more | Normal things have fragility 50 and durability 100, glass has 100 and 0 | **source**: the [damage calculator][rv] for every kind, [LessFragileGlassValuables][glass] for glass | The same: 30 and 100 for the broom, 40 and 100 for the book, the crystal ball, and the star wand, 90 and 10 for the love potion, 80 and 80 for the power crystal, 100 and 0 for the flask, the small potion, the mushroom, and the glowing jar, and 50 and 100 for the others |  |
| `loss` | A knock counts | The thing loses a part of its first price | 1, 5, or 10 % at durability 100, and ten times as much at durability 0. Chance makes each loss up to a tenth larger or smaller | **source**: the [damage calculator][rv] and the [notes of a modder][notes] | The same. A light, medium, or heavy knock costs a normal thing 1, 5, or 10 %, a power crystal 2.8, 14, or 28 %, the love potion 9.1, 46, or 91 %, and glass 10, 50, or 100 % |  |
| `one knock` | More knocks follow within this time | Only the strongest one costs | Not found | **own choice** | 0.25 s | One fall can shake a thing several times. It should cost once |
| `gone` | Less than this share of the first price is left | The thing breaks, and the rest of its price is lost, too | 15 % | **source**: the [damage calculator][rv] and the [notes of a modder][notes] | 15 % |  |
| `safe in the cart` | A thing lies in the cart | Knocks cost it nothing | The load is safe. What sticks out is at risk | **source**: [Definitive Guide][guide], [gemelog on hauling][hauling] | Safe when its middle is in the basket, up to 12 cm above the rim. A part that sticks out is safe, too | One point is easy to test |
| `safe on a dock` | A thing lies on a platform | Knocks cost it nothing | Safe | **source**: [Definitive Guide][guide], [GamesRadar][gamesradar] | Safe when its middle is over the platform of 1.6 m by 1.6 m. This holds all the time, also before and after the dock works |  |
| `safe in the hand` | A thing is picked up for the first time | Knocks cost it nothing for a moment | 0.5 s or 1 s | **source**: a [Steam discussion][thread] says 0.5 s, and the [Definitive Guide][guide] says 1 s | 0.5 s, once for each thing. It counts as picked up when both fingers press it with more than 2 N | We took the stricter number |
| `through_a_wall` | The middle of a thing is in no room any more, or this far below the floor | It counts as broken and is gone | None found | **own choice** | 5 cm | Nobody can bring it back. This is also the forbidden action of this task, see below |

### The goods

<details>
<summary>All 24 things</summary>

| Thing | How many | Size | Price | Mass | Fragility | Durability |
|---|---|---|---|---|---|---|
| Gem box | 1 | small | $1,000 | 1 kg | 50 | 100 |
| Goblin head | 1 | medium | $2,700 | 3 kg | 50 | 100 |
| Flying besom | 2 | medium | $11,200, $10,300 | 2.2 kg | 30 | 100 |
| Star wand | 1 | medium | $4,800 | 0.5 kg | 40 | 100 |
| Cube of knowledge | 1 | medium | $10,800 | 3 kg | 50 | 100 |
| Biting book | 3 | small | $2,200, $2,800, $2,500 | 0.5 kg | 40 | 100 |
| Power crystal | 2 | small | $2,300, $2,800 | 1 kg | 80 | 80 |
| Small potion | 1 | tiny | $1,700 | 0.5 kg | 100 | 0 |
| Floating flask | 3 | small | $2,900, $2,600, $2,300 | 0.65 kg | 100 | 0 |
| Master potion | 1 | medium | $4,100 | 3 kg | 50 | 100 |
| Love potion | 1 | small | $2,600 | 1 kg | 90 | 10 |
| Crystal ball | 2 | small | $7,200, $6,400 | 1.5 kg | 40 | 100 |
| Crown | 1 | tiny | $600 | 0.5 kg | 50 | 100 |
| Poison chalice | 1 | small | $2,400 | 2 kg | 50 | 100 |
| Bird skull | 1 | tiny | $600 | 0.65 kg | 50 | 100 |
| Red mushroom | 1 | small | $2,500 | 0.65 kg | 100 | 0 |
| Glowing jar | 1 | tiny | $1,500 | 0.5 kg | 100 | 0 |

The size is our own class for our models. For some of these goods the game has another one.

</details>

### Health, pits, and goods that move

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `health` | A book hurts the robot | It loses health. At 0 the round is lost | 100 at the start. Other players can bring a dead one back | **source**: [Definitive Guide][guide], [The Escapist on revival][revival] | 100. Nothing heals the robot | There is no other player |
| `pits` | The middle of the robot's base gets over a pit or over the lava | The robot falls, and the round is lost. Goods that fall in are gone | A fall means death. Pits can come on this map even at low levels (bloxodes), or only at the later ones (Definitive Guide). It has pools of lava, too | **source**: [bloxodes][bloxodes], [Definitive Guide][guide] | Three pits beside a bridge 1.5 m wide, one pit of 1.5 m by 3 m in the greenhouse, and a pool of lava of 1.5 m by 4 m | Places and sizes are ours |
| `goods_move`, brooms | Nobody holds the broom | It flies from perch to perch in its room | The Wizard Broom is in a box. A heavy knock breaks the box, and the broom flies up. It stops in the cart and at an extraction point | **own choice**. The game: [Definitive Guide][guide] | It rests 0.80 m above the floor for 20 s, and the broom in the hall of trophies for up to 26 s the first time. Then it flies to the other perch at 0.165 m/s on average. In the hand it tugs with 13 N for 0.6 s every 2.2 s. When it is dropped, it gets up again after 1.5 s | It moves from the start, so that the robot can learn its rhythm |
| `goods_move`, books | Nobody holds the book | It snaps, and every third time it hops | The Chomp Book breaks its lock when it is damaged or held for a while. Then it flies at the nearest player and bites for 5 health | **own choice**. The game: [Definitive Guide][guide] | It rests for 6 s and then snaps twice within 2.5 s. A hand within 12 cm of its open mouth is bitten: 10 health, and the hand opens for 0.8 s. It hops up to 24 cm from its place | The same idea with a rhythm that one can learn |
| `goods_move`, crystal balls | Nobody holds the ball | It rolls on its table | The Crystal Ball changes the view of the player who holds it. We found nothing that makes it roll | **own choice**. The game: [gemelog on hauling][hauling] | It lies still for 14 s and rolls for 5 s at 0.07 m/s, on a circle 13 cm around the middle of its table | One more kind of rhythm |
| `goods_move`, flasks | Nobody holds the flask | It drifts above a stone | A Levitation Potion that breaks lets things float for about 20 s | **own choice**. The game: [Definitive Guide][guide] | It rests for 14 s, 11 cm beside the middle of its stone, and then drifts to another side of it within 5 s. It hangs over the middle only at the start, and it leaves at once. More than 55 cm away from its stone it falls | The same idea with a rhythm that one can learn |
| `calm` | One of these goods is in the cart or on a platform | It lies still | The broom stops there, and so does the frog of the mansion | **source**: [Definitive Guide][guide] | The same for all four kinds |  |
| `own moves` | One of these goods bumps into something by itself | It costs nothing | Not found | **own choice** | Free while the robot is not near. Close to the hand (30 cm), to the middle of the base (50 cm), or to the middle of the cart (65 cm), and for 3 s after it was in the hand, a knock costs as much as with any other thing. The hop of a book is always free | What happens far from the robot is not its fault |

### Docks, truck, and time

A dock waits until its button is pressed. Then it is open, or at work, until its press has taken enough goods, and then it is done. The light around its platform shows this: red while it waits, blue when it is open, amber during the countdown, and green when it is done.

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `docks` | The level starts | This many docks have to be filled | 4 on level 7 | **source**: [Definitive Guide][guide] | 2 | One robot does the work of a team |
| `goal` | The level starts | Every dock asks for goods worth this much | The worth of all goods, times 70 %, times 0.6486 on level 7, shared equally by the extraction points | **source**: the [damage calculator][rv] and the [notes of a modder][notes]. The [notes of v0.2.0][v020] say that the goal grows with the level | The same rule: $20,612 for each dock and $41,224 in all | Two docks share what four share in the game |
| `dock button` | The red button of a waiting dock is pressed | The dock starts and counts what lies on its platform | One press. After that the button does nothing | **source**: [gemelog on missions][missions], [RepoAmigos][amigos] | One press, by more than half of the 15 mm that the button can move. A dock cannot be switched off | The robot has to push a real button |
| `one dock at a time` | The button of another dock is pressed while one is at work | Nothing starts | 1 | **source**: [Definitive Guide][guide], [gemelog on missions][missions] | 1 |  |
| `wait` | Goods worth the goal lie on the platform of the working dock | The countdown starts after this time | 1.5 s | **source**: [RepoAmigos][amigos], the only page with a number | 1.5 s |  |
| `countdown` | The countdown starts | The press comes down after this time | About 3 s | **source**: [MoreExtractTypes][types] and [FastExtraction][fast] mention it. We found no official number | 3.0 s |  |
| `press` | The press comes down on goods that are worth the goal | They are taken, and the dock is done | Everything that lies there, also what was added during the countdown | **source**: [GamesRadar][gamesradar], [notes of v0.2.0][v020] | The same. The load of a cart on the platform is taken, too, and the cart stays |  |
| `crushed` | A thing lies across the edge of the platform when the press comes down | It is destroyed and pays nothing | What sticks out breaks. A red outline warns of it | **source**: [Definitive Guide][guide], [notes of v0.2.0][v020] | The same, but nothing warns of it. Tested with all corners of the thing. The load of the cart is safe | The cart protects its load everywhere |
| `too little` | The goods on the platform fall below the goal before the press has taken them | The dock takes nothing and asks for more | The same | **source**: the [notes of a modder][notes] | The same. What was destroyed at the edge stays lost |  |
| `under the press` | The base of the robot reaches over the edge of the platform when the press comes down | The round is lost | The player is crushed and dies | **source**: [GamesRadar][gamesradar] | Lost, even if the goods are taken at the same moment. The base has a radius of 25 cm. The arm does not count | One robot has nobody to revive it |
| `surplus` | The goods are worth more than the goal | What happens to the rest | It comes back as a bag of money for the next extraction point | **source**: [Definitive Guide][guide], [gemelog on missions][missions] | It is lost for the other docks, and the next one still asks for its full goal. It counts in our score | Every dock has to be filled with goods |
| `lights out` | The last dock is done | The lamps go out | The level gets dark, and monsters come back after 1 to 3 s | **source**: [gemelog on missions][missions], [Definitive Guide][guide], [notes of v0.5.0][v050] | The lamps go out, and the light from the sky falls to 12 %. The robot has no lamps of its own | No monster has to come back here |
| `last button` | Both docks are done, and the robot presses the button in its truck while its middle is inside | The round is won | A countdown of 10 s starts. Players who are outside at its end die | **source**: [Full Guide][full], [gemelog on missions][missions] | Won at once | There is nobody to wait for |
| `time limit` | The clock reaches the limit | The round is lost | None found. A [mod][timeattack] adds one | **own choice** | 3,600 s for the whole round, counted as 1,800 s for each dock | A test has to end |
| `calls` | A model that plays through tools has used its last call | The round ends without a win | None | **own choice** | 400, which is 200 for each dock. Scripted plans have no such limit | A test has to end |

### Sources

- Two player guides on Steam: the [Definitive Guide][guide] for v0.3.0, updated January 9, 2026, and the [Full Guide][full], updated November 8, 2026
- Notes of the developer: [v0.2.0][v020] of June 26, 2025, [v0.3.0][v030] of October 30, 2025, [v0.5.0][v050] of October 29, 2026, and the last [devlog][devlog] of December 16, 2026
- Pages with numbers from the code and the data of the game: a [damage calculator][rv] with a list of all valuables, in German, of October 24, 2026, just before v0.5.0, the notes of a modder for v0.5.4 on [valuables][notes] and on [levels][levels], and a [comparison of versions][diffs] up to v0.5.4. We did not open any file of the game ourselves, and we did not measure these numbers in play
- gemelog on [missions][missions] and on [hauling][hauling], for v0.5.4
- [GamesRadar][gamesradar] of March 31, 2025
- A [Steam discussion][thread] of December 2025
- Pages of mods, for what they say about the game without the mod: [RepoAmigos][amigos], [CartFix][cartfix] (v0.4.4), [LessFragileGlassValuables][glass], [FastExtraction][fast], [MoreExtractTypes][types] (v0.5.4), [Manual Extraction Confirm][confirm], [Valuables Uncapped][uncapped], [Time Attack][timeattack], and [REPOLib][repolib]
- On the maps of the game: [bloxodes][bloxodes] of November 18, 2026, and [gamerch][gamerch], in Japanese, of December 23, 2025. [The Escapist on revival][revival] of March 13, 2025

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Carrying valuables to extraction points, then getting back to the truck | Kept | This is the core of the game |
| Knocks that cost money, and glass that breaks early | Kept | Careful hands pay off |
| A cart that protects its load and shows what it is worth | Kept. It weighs 8 kg as in the game, where a push halves that ([CartFix][cartfix]) | The player can carry one thing by hand or many in the cart |
| Size of the cart, and where it starts | Changed: 58 cm by 44 cm inside, and it starts in the truck | The robot pushes it with one hand, through doorways of 1.3 m |
| First-person view | Kept | The main camera is on the robot's head |
| Grabbing things from afar with a beam | Changed: two fingers hold a thing by friction | The task tests the work of the hand |
| Goods of the school | Kept: 17 of its 38 kinds. Seven are smaller than in the game: the broom, the cube of knowledge, the master potion, the crystal ball, the power crystal, the poison chalice, and the crown. The cube weighs 3 kg in place of 6, and the brooms 2.2 in place of 3.5 | The hand opens only 8 cm. The lighter weights are our own choice |
| Goods that do something when they are held, hit, or broken | Changed: brooms and books move from the start, in a rhythm. So do crystal balls and flasks, and we found nothing like that in the game | The robot can watch them and learn when they rest |
| A new map from random rooms in every round | Changed: one fixed castle of 12 squares, 6 m by 6 m each, modeled after Swiftbroom Academy | All plans meet the same goods in the same rooms |
| Four extraction points on level 7 | Changed: two docks, five and four doorways away from the truck | One robot does the work of a team |
| A map that shows the goods one has found ([Definitive Guide][guide]) | Changed: it shows rooms, doorways, docks, and the cart | The player has to remember the goods it saw |
| Several players and voice chat | Left out | One robot plays alone. The [game][store] can be played alone, too |
| Bringing dead players back, and sharing health | Left out | There is no other player |
| Shop, money, and upgrades | Left out | One level is played by itself, so nothing is carried over |
| Weapons, grenades, drones, and trackers | Left out | They come from the shop, and the robot does not fight |
| The bag of money for the surplus | Left out | Every dock has to be filled with goods |
| New small goods when too little is left, since [v0.5.0][v050] | Left out | Damage can cost the win |
| The countdown before the truck leaves | Left out | There is nobody to wait for |
| Jumping, crouching, sliding, and tumbling | Left out | A base on wheels cannot do them |
| Sprinting and stamina | Left out | A motor does not get tired |
| Monsters | Left out | This level tests the goods. [repo-arctic-station](../repo-arctic-station) has one |
| Health packs and healing in the truck | Left out | Only the books bite, and a careful robot loses no health |
| Cauldrons that launch a player into the air ([Full Guide][full]) | Left out | A base on wheels cannot jump |
| Other goods that do something when they are held or break, such as a power crystal that explodes and a star wand that fires from its tip ([Definitive Guide][guide], [gemelog on hauling][hauling]) | Left out: they are plain objects | Not built |
| Stairs and upper floors | Left out | The robot drives on one floor |
| Doors that open and close | Left out | The cart needs free doorways |

## Scoring, start, and end

- Score of the game: dollars of the goods that the docks have taken. The trial table calls it `source_score`.
- Benchmark score, added by us: 0 to 100. The trial table calls it `benchmark_score`.
  - The rule is 100 × (`saved` / `wanted` + `docks done` / 2 + `won`) / 3 × `saved` / (`saved` + `lost`).
  - `wanted` is the goal of both docks together, $41,224.
  - `saved` is what the docks have taken, plus the goods that lie in the cart or on a dock that is not done. `saved` / `wanted` counts as 1 at most.
  - `won` is 1 for a win and 0 for everything else.
  - `lost` is what knocks, pits, and the press have cost, with the full rest of the price for a thing that is gone.
  - A win without any loss gives 100. When one of the two docks is done and the goods for the other one are saved, a plan that does not win gets 100 × (1 + 1/2 + 0) / 3 = 50. Health does not count, so a robot that was hurt and still wins gets 100, too.
- Start of a level: the robot stands in its truck with the cart in front of it. All goods are in their places, both docks wait, and the robot has 100 health. The seed says how far each of the ten goods that move is in its rhythm.
- The level is completed when: both docks are done, and the robot presses the button in its truck while its middle is inside (`won`).
- The level is lost when: the robot falls into a pit or into the lava (`fell`), it has no health left (`dead`), a press comes down on it (`crushed`), or the time is up (`late`). For a model it also ends without a win when all calls are used up (`out of calls`), or when it asks for nothing for 15 minutes (`gave up`). A script that stops before the game is over is noted as `gave up`, too.
- Time limit: 3,600 s. We added it, because we found none in the game. When a model plays with the usual tools, the clock also runs while it thinks. With the options `--tier motions` and `--tier skills` of `python -m haul.server` the clock waits for the model, and the option `--timing` changes that.

## Other characters

There are none. The goods that move are goods, see `goods_move`.

## What the player cannot do

One action is forbidden, although a strong arm could do it:

- **Press a thing through a wall or through the floor.** The detector looks at the middle of every thing. When it is in no room any more, or more than 5 cm below the floor, the thing is gone and the trial reports the event `through_a_wall`. `task.json` lists this event under `prohibited_events`.

The rules above already stop the rest, so these need no event of their own:

- Stand under the press. The round is lost.
- Drive over a pit. The robot falls, and the round is lost.
- Win with the goods that stand still. They are worth less than both docks want.
- Fill one dock with the goods for both. The surplus does not count for the other.
- Leave before both docks are done. The button in the truck does nothing until then.
- Repair a thing. Lost money does not come back.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning, `wait_until_it_rests` | Brings a wand and both brooms to the west dock, and a book, a flask, two crystal balls, and the cube of knowledge to the north dock. It waits for each thing until it rests | Not tried in the game | 0 |
| Losing, `reach_where_it_was` | The same, but it reaches for each thing where it was when the game began, without waiting or looking | Not tried in the game | 0 |
| Shortcut, `one_dock` | Brings goods for $42,200 to the west dock, which is more than both docks want, and goes back to the truck | Not tried in the game | 0 |

The [README](README.md#results) has their results in simulation.

## Not found, or sources disagree

- **What a knock costs.** The three limits rest on one page, the [damage calculator][rv]. The shares of 1, 5, and 10 % and the 15 % at which a thing is gone are also in the [notes of a modder][notes]. The [notes of v0.5.0][v050] say that odd bouncing after collisions was reduced, and we do not know whether the limits changed with it. We kept them.
- **What a dock does when too little is left.** Only the [notes of a modder][notes] say it.
- **The wiki of the game.** It blocks automated reading, so we did not look there. A person with a browser can compare our numbers with it.
- **Safe after the first grasp.** 0.5 s in a [Steam discussion][thread], 1 s in the [Definitive Guide][guide]. We took 0.5 s, because it is stricter.
- **The wait before the countdown.** 1.5 s in [RepoAmigos][amigos]. [Manual Extraction Confirm][confirm] says that extraction starts at once. We took 1.5 s, because the first page describes how the game works in more detail.
- **The countdown.** There is no official number. The pages of two mods say about 3 s, and the [Full Guide][full] mentions a countdown of 3 s at extraction points. We took 3 s.
- **A cart under the press.** We found no page that says it breaks there, and the [Definitive Guide][guide] tells players to leave it in the middle of the point. Ours stays whole.
- **A player under the press.** [GamesRadar][gamesradar] says that the player dies. The [notes of a modder][notes] say that it costs health. We took the first, so the round is lost.
- **Prices of the crystal ball and the star wand.** The [Definitive Guide][guide] gives $2,000 to $3,000 and $850 to $1,100. The [damage calculator][rv] gives $5,500 to $7,500 and $4,500 to $5,000. We took the second, because the [comparison of versions][diffs] has the same numbers for v0.5.4.
- **Sizes.** We found none for the platform, the doorways, the cart, and the truck. Ours are 1.6 m by 1.6 m for the platform, 1.3 m for a doorway, and 2.3 m by 2.5 m for the inside of the truck. We also did not find how fast a player walks. The base of our robot does 0.8 m/s at most.
- **A time limit.** No page says that the game has none. A [mod][timeattack] that adds one lets us think so.
- **The next version.** The developer plans version 1.0 for 2027, with changes to maps and valuables ([devlog][devlog]). These rules will then describe an older version.

[guide]: https://steamcommunity.com/sharedfiles/filedetails/?id=3543163806
[full]: https://steamcommunity.com/sharedfiles/filedetails/?id=3449852510
[v020]: https://steamcommunity.com/games/3241660/announcements/detail/544486109101430168
[v030]: https://steamcommunity.com/games/3241660/announcements/detail/511846967442148738
[v050]: https://steamcommunity.com/games/3241660/announcements/detail/672883630592236354
[devlog]: https://steamcommunity.com/games/3241660/announcements/detail/708917504969277658
[store]: https://store.steampowered.com/app/3241660/
[missions]: https://gemelog.jp/en/games/repo/missions/
[hauling]: https://gemelog.jp/en/games/repo/beginners/
[gamesradar]: https://www.gamesradar.com/games/horror/how-to-play-repo/
[revival]: https://www.escapistmagazine.com/how-to-revive-teammates-in-r-e-p-o/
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
[levels]: https://github.com/ombolics/repo-repo/blob/HEAD/docs/game/run-and-levels.md
[diffs]: https://1a3.uk/games/repo/diffs/public
[bloxodes]: https://bloxodes.com/wiki/repo/maps
