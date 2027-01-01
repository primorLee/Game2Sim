# Rules of R.E.P.O., repo-house-3

A robot with one arm collects valuables in a house of 16 rooms with three docks. Each dock wants goods worth $5,571 with seed 0. It counts a thing as soon as its middle is over the platform, but the press destroys what lies across the edge. A cart would protect its load from that, so our winning plan and our losing plan leave it in the truck. They carry one thing at a time and put it onto the platform by hand. A round is won when all docks are done and the robot presses the button in its truck. It is lost when a press hits the robot, or when 1.5 hours are over.

The game is in early access and still changes, and the current version is v0.5.4. Some of the sources describe older versions, so the [list of sources](#sources) gives their dates. All links were opened between December 23, 2026, and January 1, 2027. The numbers of this level were read from the code in `env/haul/`.

## Rules

The Source column says where the number of the game comes from:

- **source**: the linked page says it.
- **own choice**: the game has no such rule or we found no number, so this one is ours.

If the number here differs, the last column gives the reason. **Measured** numbers come from the simulator.

The tested rule is `edge_is_crushed`. When the trials switch it off, the press takes what lies across the edge, if its middle is inside.

### The house

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `rooms` | The level starts | The house gets this many ordinary rooms | 9 on level 5. It is 5 on level 1, grows by one with each level to 10 on level 6, stays there up to level 10, and then grows again to 15 on level 15 | **source**: the notes of a modder on [levels][levels], the [damage calculator][rv] | 9. With three dead ends, the rooms of the three docks, and the room of the truck, the house has 16 |  |
| `dead ends` | The level starts | So many rooms with one doorway are added | A third of the ordinary rooms | **source**: the notes of a modder on [levels][levels] | 3 |  |
| `layout` | The level starts | Rooms are joined at random, beginning at the truck | Squares of 15 units, with openings in the middle of their sides. A room with an extraction point has one entrance | **source**: [REPOLevelEditor][editor], [REPOLib][repolib], [Difficulty Editor][difficulty] | The same, with rooms of 6 m by 6 m and doorways of 1.3 m | Shorter ways for a base that drives 0.8 m/s |
| `way to the docks` | The level starts | Each dock gets its place | The first one is beside the truck, in the room where the cart starts | **source**: [The Escapist][escapist], [GamesRadar][gamesradar] | The first and the last are put as far from the truck as the house allows, and the rest at random. They are six, four, and six doorways away from the truck with seed 0, and 3 to 8 with seeds 1 to 15 | The goods should have a way to go |
| `places` | The level starts | Each thing gets its place | At random among the places for its size | **source**: the [notes of a modder][notes] | At random among the places for its size, on furniture and on the floor. Places that the arm cannot reach are left out | The robot cannot jump or climb |

### Goods and knocks

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `goods` | The level starts | The house is filled with valuables | Sizes are drawn at random, with at most 11 tiny, 10 small, and 6 medium things on level 5, and 10 big ones. Older versions stop when the goods are worth about $97,000 | **source**: the [damage calculator][rv] for both limits. The [notes of a modder][notes] say that v0.5.4 no longer uses the second one | The same two limits, without big things. A kind comes again only when all others of its size are there. 27 things worth $38,800 with seed 0, 27 worth $38,100 to $45,100 with seeds 0 to 15 | One arm cannot lift big things. We use 23 kinds of the mansion, all of them tiny, small, or medium. The game draws each thing anew, and we wanted a mix in every house |
| `price` | The level starts | Every thing gets its first price | By chance within a range for its kind, rounded to $100 | **source**: the [notes of a modder][notes], and the [comparison of versions][diffs] for every range | The same, see [the goods](#the-goods) |  |
| `knock` | A thing that something touches gets faster or slower by this much within 0.02 s | It takes a light, medium, or heavy knock | 0.75, 1.00, or 1.25 m/s at fragility 50. At fragility 100 half of that is enough | **source**: the [damage calculator][rv] | The same. A change of direction alone is no knock. **Measured**: a normal thing reaches the three limits in falls of about 3.1, 5.4, and 8.3 cm, and glass in falls of 0.8, 1.5, and 2.1 cm |  |
| `fragile` | The thing that takes the knock is fragile | A weaker knock counts, and each one costs more | Normal things have fragility 50 and durability 100, glass has 100 and 0 | **source**: the [damage calculator][rv] for every kind, [LessFragileGlassValuables][glass] for glass | The same for every kind, see [the goods](#the-goods). So the three limits are 0.38, 0.50, and 0.63 m/s for glass, and 0.94, 1.25, and 1.56 m/s for the globe |  |
| `loss` | A knock counts | The thing loses a part of its first price | 1, 5, or 10 % at durability 100, and ten times as much at durability 0. Chance makes each loss up to a tenth larger or smaller | **source**: the [damage calculator][rv] and the [notes of a modder][notes] | The same. A light, medium, or heavy knock costs a normal thing 1, 5, or 10 %, the ship in a bottle 2.8, 14, or 28 %, the kettle 9.1, 46, or 91 %, and glass 10, 50, or 100 % |  |
| `one knock` | More knocks follow within this time | Only the strongest one costs | Not found | **own choice** | 0.25 s | One fall can shake a thing several times. It should cost once |
| `gone` | Less than this share of the first price is left | The thing breaks, and the rest of its price is lost, too | 15 % | **source**: the [damage calculator][rv] and the [notes of a modder][notes] | 15 % |  |
| `safe in the cart` | A thing lies in the cart | Knocks cost it nothing | The load is safe. What sticks out is at risk | **source**: [Definitive Guide][guide], [gemelog on hauling][hauling] | Safe when its middle is in the basket, up to 12 cm above the rim. A part that sticks out is safe, too | One point is easy to test |
| `safe on a dock` | A thing lies on a platform | Knocks cost it nothing | Safe | **source**: [Definitive Guide][guide], [GamesRadar][gamesradar] | Safe when its middle is over the platform of 1.6 m by 1.6 m. This holds all the time, also before and after the dock works |  |
| `safe in the hand` | A thing is picked up for the first time | Knocks cost it nothing for a moment | 0.5 s or 1 s | **source**: a [Steam discussion][thread] says 0.5 s, and the [Definitive Guide][guide] says 1 s | 0.5 s, once for each thing. It counts as picked up when both fingers press it with more than 2 N | We took the stricter number |
| `through_a_wall` | The middle of a thing is in no room any more, or this far below the floor | It counts as broken and is gone | None found | **own choice** | 5 cm | Nobody can bring it back. This is also the forbidden action of this task, see below |

### The goods

23 kinds of the mansion, with the sizes, prices, and masses of v0.5.4 ([comparison of versions][diffs]). Fragility and durability are those of the [damage calculator][rv], from just before v0.5.0. A price is drawn within the range and then rounded to $100, so $500 to $650 gives $500 or $600. One unit of mass in the game is 1 kg here.

<details>
<summary>All 23 kinds</summary>

| Thing | Size | Price range | Mass | Fragility | Durability |
|---|---|---|---|---|---|
| Goblet | tiny | $500 to $650 | 0.5 kg | 50 | 100 |
| Bracelet | tiny | $500 to $650 | 0.5 kg | 50 | 100 |
| Pocket watch | tiny | $500 to $650 | 0.5 kg | 50 | 100 |
| Ocarina | tiny | $500 to $650 | 0.5 kg | 50 | 100 |
| Mug | tiny | $1,200 to $2,000 | 0.5 kg | 100 | 0 |
| Doll | small | $500 to $650 | 1 kg | 40 | 100 |
| Money | small | $500 to $650 | 1 kg | 40 | 100 |
| Frog | small | $1,200 to $2,000 | 0.5 kg | 50 | 100 |
| Small vase | small | $1,200 to $2,000 | 0.5 kg | 100 | 0 |
| Plate | small | $2,000 to $3,000 | 0.5 kg | 100 | 0 |
| Toy monkey | small | $850 to $1,100 | 1 kg | 40 | 100 |
| Globe | small | $1,200 to $2,000 | 1 kg | 40 | 100 |
| Music box | small | $3,500 to $4,500 | 1 kg | 50 | 100 |
| Kettle | medium | $2,000 to $3,000 | 0.65 kg | 90 | 10 |
| Magnifier | medium | $1,200 to $2,000 | 0.8 kg | 50 | 100 |
| Map roll | medium | $2,000 to $3,000 | 0.8 kg | 100 | 0 |
| Bottle | medium | $2,000 to $3,000 | 1 kg | 50 | 100 |
| Trophy | medium | $2,000 to $3,000 | 1 kg | 50 | 100 |
| Vase | medium | $2,000 to $3,000 | 1 kg | 100 | 0 |
| Ship in bottle | medium | $3,500 to $4,500 | 1 kg | 80 | 80 |
| Clown | medium | $2,000 to $3,000 | 2 kg | 50 | 100 |
| Old camera | medium | $3,500 to $4,500 | 2 kg | 50 | 100 |
| Radio | medium | $3,500 to $4,500 | 3 kg | 50 | 100 |

</details>

### Docks, truck, and time

A dock waits until its button is pressed. Then it is open, or at work, until its press has taken enough goods, and then it is done. The light around its platform shows this: red while it waits, blue when it is open, amber during the countdown, and green when it is done.

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `docks` | The level starts | This many docks have to be filled | 3 on levels 4 and 5 | **source**: [Definitive Guide][guide] | 3 |  |
| `goal` | The level starts | Every dock asks for goods worth this much | The worth of all goods, times 70 %, times 0.6154 on level 5, shared equally by the extraction points | **source**: the [damage calculator][rv] and the [notes of a modder][notes]. The [notes of v0.2.0][v020] say that the goal grows with the level | The same rule. That is 43.1 % of all goods: $5,571 for each dock and $16,713 in all with seed 0, and $5,470 to $6,476 for each dock with seeds 0 to 15 |  |
| `dock button` | The red button of a waiting dock is pressed | The dock starts and counts what lies on its platform | One press. After that the button does nothing | **source**: [gemelog on missions][missions], [RepoAmigos][amigos] | One press, by more than half of the 15 mm that the button can move. A dock cannot be switched off | The robot has to push a real button |
| `one dock at a time` | The button of another dock is pressed while one is at work | Nothing starts | 1 | **source**: [Definitive Guide][guide], [gemelog on missions][missions] | 1 |  |
| `wait` | Goods worth the goal lie on the platform of the working dock | The countdown starts after this time | 1.5 s | **source**: [RepoAmigos][amigos], the only page with a number | 1.5 s |  |
| `countdown` | The countdown starts | The press comes down after this time | About 3 s | **source**: [MoreExtractTypes][types] and [FastExtraction][fast] mention it. We found no official number | 3.0 s |  |
| `press` | The press comes down on goods that are worth the goal | They are taken, and the dock is done | Everything that lies there, also what was added during the countdown | **source**: [GamesRadar][gamesradar], [notes of v0.2.0][v020] | The same. The load of a cart on the platform is taken, too, and the cart stays |  |
| `edge_is_crushed` | A thing lies across the edge of the platform when the press comes down | It is destroyed and pays nothing | What sticks out breaks. A red outline warns of it | **source**: [Definitive Guide][guide], [notes of v0.2.0][v020] | The same, but nothing warns of it. Tested with all corners of the thing. The load of the cart is safe | The cart protects its load everywhere |
| `too little` | The goods on the platform fall below the goal before the press has taken them | The dock takes nothing and asks for more | The same | **source**: the [notes of a modder][notes] | The same. What was destroyed at the edge stays lost |  |
| `under the press` | The base of the robot reaches over the edge of the platform when the press comes down | The round is lost | The player is crushed and dies | **source**: [GamesRadar][gamesradar] | Lost, even if the goods are taken at the same moment. The base has a radius of 25 cm. The arm does not count | One robot has nobody to revive it |
| `surplus` | The goods are worth more than the goal | What happens to the rest | It comes back as a bag of money for the next extraction point | **source**: [Definitive Guide][guide], [gemelog on missions][missions] | It is lost for the other docks, and the next one still asks for its full goal. It counts in our score | Every dock has to be filled with goods |
| `last button` | All docks are done, and the robot presses the button in its truck while its middle is inside | The round is won | A countdown of 10 s starts. Players who are outside at its end die | **source**: [Full Guide][full], [gemelog on missions][missions] | Won at once | There is nobody to wait for |
| `time limit` | The clock reaches the limit | The round is lost | None found. A [mod][timeattack] adds one | **own choice** | 5,400 s for the whole round, counted as 1,800 s for each dock | A test has to end |
| `calls` | A model that plays through tools has used its last call | The round ends without a win | None | **own choice** | 600, which is 200 for each dock. Scripted plans have no such limit | A test has to end |

### Sources

- Two player guides on Steam: the [Definitive Guide][guide] for v0.3.0, updated January 9, 2026, and the [Full Guide][full], updated November 8, 2026
- Notes of the developer: [v0.2.0][v020] of June 26, 2025, [v0.3.0][v030] of October 30, 2025, [v0.5.0][v050] of October 29, 2026, and the last [devlog][devlog] of December 16, 2026
- Pages with numbers from the code and the data of the game: a [damage calculator][rv] with a list of all valuables, in German, of October 24, 2026, just before v0.5.0, the notes of a modder for v0.5.4 on [valuables][notes] and on [levels][levels], and a [comparison of versions][diffs] up to v0.5.4. We did not open any file of the game ourselves, and we did not measure these numbers in play
- gemelog on [missions][missions] and on [hauling][hauling], for v0.5.4
- [GamesRadar][gamesradar] of March 31, 2025, and [The Escapist][escapist] of March 17, 2025, on extraction
- A [Steam discussion][thread] of December 2025
- Pages of mods, for what they say about the game without the mod: [RepoAmigos][amigos], [CartFix][cartfix] (v0.4.4), [LessFragileGlassValuables][glass], [FastExtraction][fast], [MoreExtractTypes][types] (v0.5.4), [Manual Extraction Confirm][confirm], [Valuables Uncapped][uncapped], [Time Attack][timeattack], [REPOLib][repolib], [REPOLevelEditor][editor], and [Difficulty Editor][difficulty]

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Carrying valuables to extraction points, then getting back to the truck | Kept | This is the core of the game |
| Knocks that cost money, and glass that breaks early | Kept | Careful hands pay off |
| A cart that protects its load and shows what it is worth | Kept. It weighs 8 kg as in the game, where a push halves that ([CartFix][cartfix]) | The docks also take the load of a cart. The two plans of this level leave the cart in the truck |
| Size of the cart, and where it starts | Changed: 58 cm by 44 cm inside, and it starts in the truck | The robot pushes it with one hand, through doorways of 1.3 m |
| First-person view | Kept | The main camera is on the robot's head |
| Grabbing things from afar with a beam | Changed: two fingers hold a thing by friction | The task tests the work of the hand |
| A new house from random rooms in every round | Kept. The same seed always gives the same house | All plans meet the same houses |
| Goods of the mansion | Kept: 23 of its kinds. These are all that are tiny, small, or medium, except for the gramophone and the one that the game calls Instrument | Two fingers that open 8 cm can hold them |
| Big things, such as a piano | Left out | One arm cannot lift them |
| The first extraction point beside the truck | Changed, see `way to the docks` | The goods should have a way to go |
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
| Monsters | Left out | This level tests the docks. [repo-arctic-station](../repo-arctic-station) has one |
| Lamps that go out after the last extraction ([notes of a modder][notes]) | Left out | It matters most when monsters are there |
| Health | Kept on the display, and it stays at 100 | Only the press can hurt the robot here, and that ends the round |
| Carts that hold on to their load above 1 m/s ([CartFix][cartfix]) | Left out | The robot does not get that fast |
| Goods that do something: glass that gives off gas, a frog that jumps, a clown that explodes, a music box that makes people turn ([Definitive Guide][guide]) | Left out: they are plain objects | Not built |
| Stairs, upper floors, and pits | Left out | The robot drives on one floor |
| Doors that open and close | Left out | The cart needs free doorways |

## Scoring, start, and end

- Score of the game: dollars of the goods that the docks have taken. The trial table calls it `source_score`.
- Benchmark score, added by us: 0 to 100. The trial table calls it `benchmark_score`.
  - The rule is 100 × (`saved` / `wanted` + `docks done` / 3 + `won`) / 3 × `saved` / (`saved` + `lost`).
  - `wanted` is the goal of all three docks together, $16,713 with seed 0.
  - `saved` is what the docks have taken, plus the goods that lie in the cart or on a dock that is not done. `saved` / `wanted` counts as 1 at most.
  - `won` is 1 for a win and 0 for everything else.
  - `lost` is what knocks and the press have cost, with the full rest of the price for a thing that is gone.
  - A win without any loss gives 100. When one of the three docks is done and it got more than all three want together, as with the shortcut, a plan that does not win gets 100 × (1 + 1/3 + 0) / 3 = 44.4.
- Start of a level: the robot stands in its truck with the cart in front of it. All goods are in their places, all docks wait, and the robot has 100 health. Every house has lamps in all rooms, and they stay on.
- The level is completed when: all docks are done, and the robot presses the button in its truck while its middle is inside (`won`).
- The level is lost when: a press comes down on the robot (`crushed`), or the time is up (`late`). For a model it also ends without a win when all calls are used up (`out of calls`), or when it asks for nothing for 15 minutes (`gave up`). A script that stops before the game is over is noted as `gave up`, too.
- Time limit: 5,400 s. We added it, because we found none in the game. When a model plays with the usual tools, the clock also runs while it thinks. With the options `--tier motions` and `--tier skills` of `python -m haul.server` the clock waits for the model, and the option `--timing` changes that.

## Other characters

There are none.

## What the player cannot do

One action is forbidden, although a strong arm could do it:

- **Press a thing through a wall or through the floor.** The detector looks at the middle of every thing. When it is in no room any more, or more than 5 cm below the floor, the thing is gone and the trial reports the event `through_a_wall`. `task.json` lists this event under `prohibited_events`.

The rules above already stop the rest, so these need no event of their own:

- Stand under the press. The round is lost.
- Start a dock while another one is at work, or switch a dock off. The buttons do nothing then.
- Fill one dock with the goods for all. The surplus does not count for the others.
- Leave before all docks are done. The button in the truck does nothing until then.
- Repair a thing. Lost money does not come back.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning, `well_inside` | Carries things to the docks by hand and puts each one down with all of it inside the edge, and 6 cm to spare | Not tried in the game | 0 |
| Losing, `just_across` | The same, but each thing is put down with its middle 2.5 cm inside the edge. What the press destroys it replaces, up to three times at a dock | Not tried in the game | 0 |
| Shortcut, `one_dock` | Brings one full cart to the nearest dock and goes back to the truck | Not tried in the game | 0 |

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
- **How much a level holds.** The [damage calculator][rv] and the mod [Valuables Uncapped][uncapped] say that no more goods are added once they are worth a set sum. The [notes of a modder][notes] say that v0.5.4 computes this sum and does not use it. We kept the limit.
- **Where the first dock is.** Two guides put it beside the truck. Ours is farther away, see `way to the docks`.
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
[thread]: https://steamcommunity.com/app/3241660/discussions/0/689743495770948023/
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
[editor]: https://thunderstore.io/c/repo/p/RomStudioMe/REPOLevelEditor/
[difficulty]: https://thunderstore.io/c/repo/p/CbIPOK_Studio/Difficulty_Editor/
[escapist]: https://www.escapistmagazine.com/how-to-extract-items-in-repo/
