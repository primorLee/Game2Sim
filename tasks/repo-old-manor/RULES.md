# Rules of R.E.P.O., repo-old-manor

A robot with one arm collects valuables in an old manor with narrow doorways. The best pieces are too heavy to lift. They stand on wheels, and the robot pushes them by a bar onto the platforms of two docks, where a press takes them. A dock counts a piece as soon as its middle is over the platform, but the press destroys what lies across the edge. A round is won when both docks are done and the robot presses the button in its truck.

The level was made after the manor of the game, Headman Manor: small rooms, narrow passages, and big valuables that are hard to get through them ([bloxodes][bloxodes], [gamerch][gamerch]). The game is in early access and still changes, and the current version is v0.5.4. Some of the sources describe older versions, so the [list of sources](#sources) gives their dates. All links were opened between December 23, 2026, and January 1, 2027. The numbers of this level were read from the code in `env/haul/`.

## Rules

The Source column says where the number of the game comes from:

- **source**: the linked page says it.
- **own choice**: the game has no such rule or we found no number, so this one is ours.

If the number here differs, the last column gives the reason. **Measured** numbers come from the simulator.

The tested rule is `edge_is_crushed`. When the trials switch it off, the press takes what lies across the edge, if its middle is inside. A second rule can be switched off, too: without `docks_come_first`, the button in the truck works before both docks are done.

### Goods and knocks

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `goods` | The level starts | The level is filled with valuables | Goods of the mansion, drawn at random. Some are big, such as a piano, a harp, and a coffin | **source**: the [damage calculator][rv] | 22 things worth $154,800: five big ones after the game for $125,000, and 17 small ones of our own for $29,800 | The small ones alone are not enough for one dock. That makes the big ones matter |
| `price` | The level starts | Every thing gets its first price | By chance within a range for its kind, such as $30,000 to $45,000 for the piano | **source**: the [damage calculator][rv] | Fixed prices. Those of the big pieces lie in the range of the game | The same prices in every round make scores easy to compare |
| `knock` | A thing that something touches gets faster or slower by this much within 0.02 s | It takes a light, medium, or heavy knock | 0.75, 1.00, or 1.25 m/s at fragility 50. At fragility 100 half of that is enough | **source**: the [damage calculator][rv] | The same. A change of direction alone is no knock. **Measured**: a normal thing reaches the three limits in falls of about 3.1, 5.4, and 8.3 cm, and glass in falls of 0.8, 1.5, and 2.1 cm |  |
| `fragile` | The thing that takes the knock is fragile | A weaker knock counts, and each one costs more | Normal things have fragility 50 and durability 100, glass has 100 and 0 | **source**: the [damage calculator][rv] for every kind, [LessFragileGlassValuables][glass] for glass | The small things have our own numbers of the same kind. The big ones break more easily than in the game: fragility 70 for the piano and the harp, 60 for the clock and the angel, and 50 for the coffin, where the game has 50 and 40. So a light knock begins at 0.54, 0.63, and 0.75 m/s | On wheels they are never dropped. A bump into a door frame should cost something |
| `loss` | A knock counts | The thing loses a part of its first price | 1, 5, or 10 % at durability 100, and ten times as much at durability 0. Chance makes each loss up to a tenth larger or smaller | **source**: the [damage calculator][rv] and the [notes of a modder][notes] | The same. A light, medium, or heavy knock costs a normal thing 1, 5, or 10 %, and glass 10, 50, or 100 % |  |
| `one knock` | More knocks follow within this time | Only the strongest one costs | Not found | **own choice** | 0.25 s | One fall can shake a thing several times. It should cost once |
| `gone` | Less than this share of the first price is left | The thing breaks, and the rest of its price is lost, too | 15 % | **source**: the [damage calculator][rv] and the [notes of a modder][notes] | 15 % |  |
| `safe in the cart` | A thing lies in the cart | Knocks cost it nothing | The load is safe. What sticks out is at risk | **source**: [Definitive Guide][guide], [gemelog on hauling][hauling] | Safe when its middle is in the basket, up to 12 cm above the rim. A part that sticks out is safe, too | One point is easy to test |
| `safe on a dock` | A thing lies on a platform | Knocks cost it nothing | Safe | **source**: [Definitive Guide][guide], [GamesRadar][gamesradar] | Safe when its middle is over the platform of 1.6 m by 1.6 m. This holds all the time, also before and after the dock works |  |
| `safe in the hand` | A thing is picked up for the first time | Knocks cost it nothing for a moment | 0.5 s or 1 s | **source**: a [Steam discussion][thread] says 0.5 s, and the [Definitive Guide][guide] says 1 s | 0.5 s, once for each thing. It counts as picked up when both fingers press it with more than 2 N | We took the stricter number |
| `through_a_wall` | The middle of a thing is in no room any more, or this far below the floor | It counts as broken and is gone | None found | **own choice** | 5 cm | Nobody can bring it back. This is also the forbidden action of this task, see below |

### The goods

<details>
<summary>All 22 things</summary>

| Thing | How many | Size | Price | Mass | Fragility | Durability |
|---|---|---|---|---|---|---|
| Stuffed raven | 1 | medium | $1,700 | 0.9 kg | 40 | 100 |
| Table bell | 1 | tiny | $550 | 0.5 kg | 40 | 100 |
| Candelabrum | 1 | medium | $2,300 | 1.6 kg | 50 | 100 |
| Decanter | 1 | medium | $1,900 | 1.1 kg | 100 | 0 |
| Chocolate pot | 1 | small | $1,600 | 0.7 kg | 100 | 0 |
| Mantel clock | 1 | medium | $2,800 | 2.2 kg | 50 | 100 |
| Chess queen | 1 | tiny | $900 | 0.4 kg | 50 | 100 |
| Perfume bottle | 1 | tiny | $1,300 | 0.4 kg | 100 | 0 |
| Hand mirror | 1 | tiny | $850 | 0.4 kg | 80 | 80 |
| Jewellery casket | 1 | small | $2,900 | 1 kg | 50 | 100 |
| Violin | 1 | medium | $3,400 | 0.6 kg | 80 | 80 |
| Metronome | 1 | small | $850 | 0.7 kg | 50 | 100 |
| Rose dome | 1 | medium | $2,300 | 0.8 kg | 100 | 0 |
| Porcelain cat | 1 | small | $1,250 | 0.6 kg | 100 | 0 |
| Crystal ball | 1 | small | $2,200 | 1 kg | 100 | 0 |
| Burial urn | 1 | medium | $1,900 | 1.6 kg | 50 | 100 |
| Skull candle | 1 | small | $1,100 | 0.8 kg | 50 | 100 |
| Piano | 1 | big | $38,000 | 40 kg | 70 | 100 |
| Concert harp | 1 | big | $20,500 | 26 kg | 70 | 100 |
| Grandfather clock | 1 | big | $21,500 | 26 kg | 60 | 100 |
| Golden angel | 1 | big | $23,000 | 34 kg | 60 | 100 |
| Standing coffin | 1 | big | $22,000 | 36 kg | 50 | 100 |

The size is our own class for our models. For some of these goods the game has another one.

</details>

### Big pieces and narrow ways

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `big pieces` | The level starts | Some goods are too big for one hand | The piano has a mass of 6, the coffin and the clock 5, and the harp and the golden statue 4. Before v0.5.0 the piano and the coffin had 8. Players lift such things together | **source**: the [comparison of versions][diffs] for v0.5.4, and the [damage calculator][rv] for the time before. [bloxodes][bloxodes]: the map needs teamwork on the turns | 40, 36, 26, 26, and 34 kg. Each one stands on a frame with four castors and has a bar at one end | One arm cannot lift them, and nobody is there to help |
| `pushing` | The hand holds the bar of a big piece | Robot and piece turn and drive together, with a little play at the bar | None | **own choice** | Up to 0.55 m/s. The robot goes around the middle of the piece at a distance of 1 to 1.2 m | The game has no such bars |
| `narrow ways` | The level starts | The ways are hardly wider than the pieces | Small rooms and narrow hallways. We found no widths | **source**: [bloxodes][bloxodes], [gamerch][gamerch] | The 14 doorways are 1.02 m wide. The piano on its frame is 0.60 m wide and 1.40 m long with its bar, and the other pieces are 0.92 to 1.22 m long. In the servants' passage two walls stand in the way, 1.38 m apart | Other levels have doorways of 1.3 m |
| `falls over` | A big piece tips over | It stays there. Nothing can set it up again | None found | **own choice** | No extra cost. The knocks of the fall count | One arm cannot lift it |

### Docks, truck, and time

A dock waits until its button is pressed. Then it is open, or at work, until its press has taken enough goods, and then it is done. The light around its platform shows this: red while it waits, blue when it is open, amber during the countdown, and green when it is done.

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `docks` | The level starts | This many docks have to be filled | 4 on level 6 | **source**: [Definitive Guide][guide] | 2 | One robot does the work of a team |
| `goal` | The level starts | Every dock asks for goods worth this much | The worth of all goods, times 70 %, times 0.6283 on level 6, shared equally by the extraction points | **source**: the [damage calculator][rv] and the [notes of a modder][notes]. The [notes of v0.2.0][v020] say that the goal grows with the level | The same rule: $34,035 for each dock and $68,070 in all. The code has 0.6282, so each goal is $4 lower | Two docks share what four share in the game |
| `dock button` | The red button of a waiting dock is pressed | The dock starts and counts what lies on its platform | One press. After that the button does nothing | **source**: [gemelog on missions][missions], [RepoAmigos][amigos] | One press, by more than half of the 15 mm that the button can move. A dock cannot be switched off | The robot has to push a real button |
| `one dock at a time` | The button of another dock is pressed while one is at work | Nothing starts | 1 | **source**: [Definitive Guide][guide], [gemelog on missions][missions] | 1 |  |
| `wait` | Goods worth the goal lie on the platform of the working dock | The countdown starts after this time | 1.5 s | **source**: [RepoAmigos][amigos], the only page with a number | 1.5 s |  |
| `countdown` | The countdown starts | The press comes down after this time | About 3 s | **source**: [MoreExtractTypes][types] and [FastExtraction][fast] mention it. We found no official number | 3.0 s |  |
| `press` | The press comes down on goods that are worth the goal | They are taken, and the dock is done | Everything that lies there, also what was added during the countdown | **source**: [GamesRadar][gamesradar], [notes of v0.2.0][v020] | The same. The load of a cart on the platform is taken, too, and the cart stays |  |
| `edge_is_crushed` | A thing lies across the edge of the platform when the press comes down | It is destroyed and pays nothing | What sticks out breaks. A red outline warns of it | **source**: [Definitive Guide][guide], [notes of v0.2.0][v020] | The same, but nothing warns of it. It is tested with all corners of the thing, its frame and its bar included. The load of the cart is safe | The cart protects its load everywhere |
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
- On the maps of the game: [bloxodes][bloxodes] of November 18, 2026, and [gamerch][gamerch], in Japanese, of December 23, 2025

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Carrying valuables to extraction points, then getting back to the truck | Kept | This is the core of the game |
| Knocks that cost money, and glass that breaks early | Kept | Careful hands pay off |
| A cart that protects its load and shows what it is worth | Kept. It weighs 8 kg as in the game, where a push halves that ([CartFix][cartfix]) | The plans of this level do not need it. They push the big pieces by a bar of their own |
| Size of the cart, and where it starts | Changed: 58 cm by 44 cm inside, and it starts in the truck | The robot pushes it with one hand, through doorways of 1.02 m |
| First-person view | Kept | The main camera is on the robot's head |
| Grabbing things from afar with a beam | Changed: two fingers hold a thing by friction | The task tests the work of the hand |
| Goods of the mansion | Changed: five big pieces after the game, and 17 small things of our own | Two fingers that open 8 cm can hold the small ones |
| Big things that several players lift together | Changed: they stand on wheels with a bar to push | One arm cannot lift them |
| A new map from random rooms in every round | Changed: one fixed manor of 14 squares, 6 m by 6 m each, modeled after Headman Manor | All plans meet the same narrow ways |
| Four extraction points on level 6 | Changed: two docks, three and five doorways away from the truck | One robot does the work of a team |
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
| Monsters | Left out | This level tests care with big things. [repo-arctic-station](../repo-arctic-station) has one |
| Health | Kept on the display, and it stays at 100 | Only the press can hurt the robot here, and that ends the round |
| Pits, which the game has in its later levels ([Definitive Guide][guide]) | Left out | [repo-magic-academy](../repo-magic-academy) has some |
| Goods that do something: a clock that rings, a harp and a piano that make noise ([Definitive Guide][guide]) | Left out: they are plain objects | There is no monster to hear them |
| Beds and cabinets to hide under, stairs, and upper floors | Left out | The robot drives on one floor |
| Doors that open and close | Left out | The cart needs free doorways |

## Scoring, start, and end

- Score of the game: dollars of the goods that the docks have taken. The trial table calls it `source_score`.
- Benchmark score, added by us: 0 to 100. The trial table calls it `benchmark_score`.
  - The rule is 100 × (`saved` / `wanted` + `docks done` / 2 + `won`) / 3 × `saved` / (`saved` + `lost`).
  - `wanted` is the goal of both docks together, $68,070.
  - `saved` is what the docks have taken, plus the goods that lie in the cart or on a dock that is not done. `saved` / `wanted` counts as 1 at most.
  - `won` is 1 for a win and 0 for everything else.
  - `lost` is what knocks and the press have cost, with the full rest of the price for a thing that is gone.
  - A win without any loss gives 100. All small things on a dock that is not done are worth 100 × (29,800 / 68,070 + 0 + 0) / 3 = 14.6.
- Start of a level: the robot stands in its truck with the cart in front of it. All goods are in their places, both docks wait, and the robot has 100 health. With seed 0 everything stands where we drew it.
- The level is completed when: both docks are done, and the robot presses the button in its truck while its middle is inside (`won`).
- The level is lost when: a press comes down on the robot (`crushed`), or the time is up (`late`). For a model it also ends without a win when all calls are used up (`out of calls`), or when it asks for nothing for 15 minutes (`gave up`). A script that stops before the game is over is noted as `gave up`, too.
- Time limit: 3,600 s. We added it, because we found none in the game. When a model plays with the usual tools, the clock also runs while it thinks. With the options `--tier motions` and `--tier skills` of `python -m haul.server` the clock waits for the model, and the option `--timing` changes that.

## Other characters

There are none.

## What the player cannot do

One action is forbidden, although a strong arm could do it:

- **Press a thing through a wall or through the floor.** The detector looks at the middle of every thing. When it is in no room any more, or more than 5 cm below the floor, the thing is gone and the trial reports the event `through_a_wall`. `task.json` lists this event under `prohibited_events`.

The rules above already stop the rest, so these need no event of their own:

- Stand under the press. The round is lost.
- Start a dock while another one is at work, or switch a dock off. The buttons do nothing then.
- Lift a big piece. It weighs 26 to 40 kg, and the robot has nothing that could hold it but the bar.
- Win with the small things alone. They are worth less than one dock wants.
- Leave before both docks are done. The button in the truck does nothing until then.
- Repair a thing. Lost money does not come back.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning, `all_the_way_in` | Pushes the piano to the yard dock, and the coffin and the clock to the cellar dock, where they stand side by side. All of each piece, with its frame and its bar, is inside the edge before the press comes | Not tried in the game | 0 |
| Losing, `stop_at_the_count` | Pushes with the same care, but stops when the middle of a piece is 5 cm inside the front edge. The press destroys the piano at the yard dock, then the harp and the angel, and then the coffin and the clock | Not tried in the game | 0 |
| Shortcut, `small_things_only` | Carries everything that one hand can carry to the cellar dock and leaves the big pieces alone | Not tried in the game | 0 |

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
- **Sizes.** We found none for the platform, the doorways, the cart, and the truck. Ours are 1.6 m by 1.6 m for the platform, 1.02 m for a doorway, and 2.3 m by 2.5 m for the inside of the truck. We also did not find how fast a player walks. The base of our robot does 0.8 m/s at most.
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
