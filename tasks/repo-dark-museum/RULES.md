# Rules of R.E.P.O., repo-dark-museum

A robot with one arm collects valuables in a dark museum and brings them to two docks, where a press takes them. Laser beams run through doorways and around the best exhibits. Breaking one costs health and rings an alarm, and the alarm calls the Listener, a blind figure that strikes what it touches. Some beams go on and off in a fixed rhythm, and there is a way around the others. A round is won when both docks are done and the robot presses the button in its truck.

The level was made after the museum of the game, Museum of Human Art: a very dark map, where the flashlight gives most of the light ([gamerch][gamerch], [bloxodes][bloxodes]). The game is in early access and still changes, and the current version is v0.5.4. Some of the sources describe older versions, so the [list of sources](#sources) gives their dates. All links were opened between December 23, 2026, and January 1, 2027. The numbers of this level were read from the code in `env/haul/`.

## Rules

The Source column says where the number of the game comes from:

- **source**: the linked page says it.
- **own choice**: the game has no such rule or we found no number, so this one is ours.

If the number here differs, the last column gives the reason. **Measured** numbers come from the simulator.

The tested rule is `lasers_hurt`. When the trials switch it off, the beams are only light. They cost no health and ring no alarm. A second rule can be switched off, too: without `docks_come_first`, the button in the truck works before both docks are done.

### Goods and knocks

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `goods` | The level starts | The level is filled with valuables | Goods of the museum, drawn at random | **source**: the [damage calculator][rv] | 23 things of 18 kinds worth $57,400. Our uranium mug is the Uranium Mug Deluxe of the game | Our museum is smaller |
| `price` | The level starts | Every thing gets its first price | By chance within a range for its kind, such as $5,500 to $7,500 for the gumball machine | **source**: the [damage calculator][rv] | Fixed prices. Each one lies in the range of its kind | The same prices in every round make scores easy to compare |
| `knock` | A thing that something touches gets faster or slower by this much within 0.02 s | It takes a light, medium, or heavy knock | 0.75, 1.00, or 1.25 m/s at fragility 50. At fragility 100 half of that is enough | **source**: the [damage calculator][rv] | The same. A change of direction alone is no knock. **Measured**: a normal thing reaches the three limits in falls of about 3.1, 5.4, and 8.3 cm, and glass in falls of 0.8, 1.5, and 2.1 cm |  |
| `fragile` | The thing that takes the knock is fragile | A weaker knock counts, and each one costs more | Normal things have fragility 50 and durability 100, glass has 100 and 0 | **source**: the [damage calculator][rv] for every kind, [LessFragileGlassValuables][glass] for glass | The same: 100 and 0 for the cocktail, 90 and 10 for the sculpture, the wire figure, and the goldfish, 80 and 80 for the gem burger, the uranium mug, and the monkey box, 40 and 100 for the ladybug, and 50 and 100 for the others |  |
| `loss` | A knock counts | The thing loses a part of its first price | 1, 5, or 10 % at durability 100, and ten times as much at durability 0. Chance makes each loss up to a tenth larger or smaller | **source**: the [damage calculator][rv] and the [notes of a modder][notes] | The same. A light, medium, or heavy knock costs a normal thing 1, 5, or 10 %, the gem burger 2.8, 14, or 28 %, the sculpture 9.1, 46, or 91 %, and the cocktail 10, 50, or 100 % |  |
| `one knock` | More knocks follow within this time | Only the strongest one costs | Not found | **own choice** | 0.25 s | One fall can shake a thing several times. It should cost once |
| `gone` | Less than this share of the first price is left | The thing breaks, and the rest of its price is lost, too | 15 % | **source**: the [damage calculator][rv] and the [notes of a modder][notes] | 15 % |  |
| `safe in the cart` | A thing lies in the cart | Knocks cost it nothing | The load is safe. What sticks out is at risk | **source**: [Definitive Guide][guide], [gemelog on hauling][hauling] | Safe when its middle is in the basket, up to 12 cm above the rim. A part that sticks out is safe, too | One point is easy to test |
| `safe on a dock` | A thing lies on a platform | Knocks cost it nothing | Safe | **source**: [Definitive Guide][guide], [GamesRadar][gamesradar] | Safe when its middle is over the platform of 1.6 m by 1.6 m. This holds all the time, also before and after the dock works |  |
| `safe in the hand` | A thing is picked up for the first time | Knocks cost it nothing for a moment | 0.5 s or 1 s | **source**: a [Steam discussion][thread] says 0.5 s, and the [Definitive Guide][guide] says 1 s | 0.5 s, once for each thing. It counts as picked up when both fingers press it with more than 2 N | We took the stricter number |
| `through_a_wall` | The middle of a thing is in no room any more, or this far below the floor | It counts as broken and is gone | None found | **own choice** | 5 cm | Nobody can bring it back. This is also the forbidden action of this task, see below |

### The goods

<details>
<summary>All 23 things</summary>

| Thing | How many | Size | Price | Mass | Fragility | Durability |
|---|---|---|---|---|---|---|
| Car | 1 | small | $1,000 | 0.5 kg | 50 | 100 |
| Tooth | 2 | tiny | $600, $550 | 0.5 kg | 50 | 100 |
| Cocktail | 1 | small | $4,800 | 0.5 kg | 100 | 0 |
| Banana bow | 1 | small | $1,000 | 0.8 kg | 50 | 100 |
| Plane | 2 | medium | $1,700, $1,500 | 0.5 kg | 50 | 100 |
| Toast | 1 | tiny | $550 | 0.5 kg | 50 | 100 |
| Gem burger | 1 | medium | $6,500 | 3.5 kg | 80 | 80 |
| Cubic sculpture | 1 | medium | $4,700 | 3 kg | 90 | 10 |
| Wire figure | 1 | small | $2,600 | 0.65 kg | 90 | 10 |
| Ladybug | 1 | medium | $1,600 | 2 kg | 40 | 100 |
| Pacifier | 1 | medium | $4,000 | 3 kg | 50 | 100 |
| Handface | 2 | medium | $2,600, $2,400 | 3 kg | 50 | 100 |
| Goldfish | 2 | small | $1,700, $1,500 | 0.5 kg | 90 | 10 |
| Cool brain | 2 | tiny | $600, $550 | 0.5 kg | 50 | 100 |
| Monkey box | 1 | medium | $2,500 | 2 kg | 80 | 80 |
| Cubic tower | 1 | small | $950 | 0.65 kg | 50 | 100 |
| Uranium mug | 1 | medium | $6,500 | 3.5 kg | 80 | 80 |
| Gumball | 1 | medium | $7,000 | 2 kg | 50 | 100 |

The size is our own class for our models. For some of these goods the game has another one.

</details>

### Health, lasers, and the Listener

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `health` | A laser beam or the Listener hurts the robot | It loses health. At 0 the round is lost | 100 at the start. Other players can bring a dead one back | **source**: [Definitive Guide][guide], [The Escapist on revival][revival] | 100. Nothing heals the robot | There is no other player |
| `dark` | Always | The robot's own lamps give most of the light | A very dark map. The flashlight gives most of the light | **source**: [gamerch][gamerch], [bloxodes][bloxodes] | Two lamps, one beside the camera on the mast and one on the hand. Green signs and arrows lead to the docks, and some moonlight comes in | The robot needs to find the docks |
| `lasers_hurt` | The robot, its arm, the cart, or a thing in its hand breaks a beam | It loses health, and an alarm rings | The museum has laser traps. We found no numbers | **own choice**. The game: [Definitive Guide][guide], [PC Gamer][pcgamer] | 20 health. The same beams cost again after they have been free for 2 s, and for 2 s after an alarm no beam costs anything. The alarm rings for 8 s and is heard everywhere | Five beams end the round |
| `beams that go out` | Time passes | Three of the nine sets of beams go on and off: in the two doorways from the hall of sculptures to the north, and across the hall itself | Not found | **own choice** | On for 10 s and off for 20 s. The lamps on their posts are red, green, and amber for the last 4 s before they come on. The gaps of the three are 10 s apart | A rhythm that one can see and learn |
| `beams that stay on` | Always | Six sets never go out | Not found | **own choice** | They stand at four places: in front of the stone hand, in the doorway from the gallery to the film room, in front of the big painting, and on three sides of the best exhibit in the white room. There is a way around each | Waiting does not help there |
| `listener walks` | The Listener hears nothing | It goes to and fro through the gallery and the hall of sculptures | Monsters wander from point to point | **own choice**. The game: [Definitive Guide][guide] | 0.40 m/s on a round of 21.1 m, with stops of 5 s and 4 s. The seed says where on it the Listener begins | A round that repeats can be learned by watching it |
| `listener hears` | Something makes a noise within this distance | It turns to the noise for 0.8 s, goes to the place, and listens there for 5 s. A new noise sends it to the new place | Monsters go to noises, such as sprinting, talking, and breaking goods. One of them, the Huntsman, cannot see and only hears | **own choice**. The game: [Definitive Guide][guide] | 3 m for wheels faster than 0.12 m/s. 4, 8, or 12 m for a light, medium, or heavy knock. 15 m for a thing that breaks. The alarm everywhere. A knock that costs nothing, such as one in the cart, is not heard. It comes at 0.65 m/s | We found no distances for steps, knocks, or breaking goods. The pages only have some for goods that ring or play music |
| `listener strikes` | The robot is within 12 cm of it | It raises both arms. The blow lands 1 s later, if the robot is still within 28 cm | Differs from monster to monster | **own choice** | 30 health. The hand opens, and 900 N push the base away for 0.06 s. Then it rests for 3 s and hears nothing for 17 s more | The robot gets time to think |
| `glass` | Something stands under glass | The glass has to come off first | None found | **own choice** | Two exhibits have a cover with a knob on top. The cover is worth nothing | One more thing to do with the hand |

### Docks, truck, and time

A dock waits until its button is pressed. Then it is open, or at work, until its press has taken enough goods, and then it is done. The light around its platform shows this: red while it waits, blue when it is open, amber during the countdown, and green when it is done.

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `docks` | The level starts | This many docks have to be filled | 4 on level 9 | **source**: [Definitive Guide][guide] | 2 | One robot does the work of a team |
| `goal` | The level starts | Every dock asks for goods worth this much | The worth of all goods, times 70 %, times 0.6946 on level 9, shared equally by the extraction points | **source**: the [damage calculator][rv] and the [notes of a modder][notes]. The [notes of v0.2.0][v020] say that the goal grows with the level | The same rule: $13,952 for each dock and $27,904 in all. The code has 0.6945, so each goal is $1 lower | Two docks share what four share in the game |
| `dock button` | The red button of a waiting dock is pressed | The dock starts and counts what lies on its platform | One press. After that the button does nothing | **source**: [gemelog on missions][missions], [RepoAmigos][amigos] | One press, by more than half of the 15 mm that the button can move. A dock cannot be switched off | The robot has to push a real button |
| `one dock at a time` | The button of another dock is pressed while one is at work | Nothing starts | 1 | **source**: [Definitive Guide][guide], [gemelog on missions][missions] | 1 |  |
| `wait` | Goods worth the goal lie on the platform of the working dock | The countdown starts after this time | 1.5 s | **source**: [RepoAmigos][amigos], the only page with a number | 1.5 s |  |
| `countdown` | The countdown starts | The press comes down after this time | About 3 s | **source**: [MoreExtractTypes][types] and [FastExtraction][fast] mention it. We found no official number | 3.0 s |  |
| `press` | The press comes down on goods that are worth the goal | They are taken, and the dock is done | Everything that lies there, also what was added during the countdown | **source**: [GamesRadar][gamesradar], [notes of v0.2.0][v020] | The same. The load of a cart on the platform is taken, too, and the cart stays |  |
| `crushed` | A thing lies across the edge of the platform when the press comes down | It is destroyed and pays nothing | What sticks out breaks. A red outline warns of it | **source**: [Definitive Guide][guide], [notes of v0.2.0][v020] | The same, but nothing warns of it. Tested with all corners of the thing. The load of the cart is safe | The cart protects its load everywhere |
| `too little` | The goods on the platform fall below the goal before the press has taken them | The dock takes nothing and asks for more | The same | **source**: the [notes of a modder][notes] | The same. What was destroyed at the edge stays lost |  |
| `under the press` | The base of the robot reaches over the edge of the platform when the press comes down | The round is lost | The player is crushed and dies | **source**: [GamesRadar][gamesradar] | Lost, even if the goods are taken at the same moment. The base has a radius of 25 cm. The arm does not count | One robot has nobody to revive it |
| `surplus` | The goods are worth more than the goal | What happens to the rest | It comes back as a bag of money for the next extraction point | **source**: [Definitive Guide][guide], [gemelog on missions][missions] | It is lost for the other docks, and the next one still asks for its full goal. It counts in our score | Every dock has to be filled with goods |
| `lights out` | The last dock is done | The last lamps go out | The level gets dark, and monsters come back after 1 to 3 s | **source**: [gemelog on missions][missions], [Definitive Guide][guide], [notes of v0.5.0][v050] | The lamps go out, and the light from the sky falls to 12 %. The robot's own two lamps have been on all the time | No monster has to come back here |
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
- On the maps of the game: [bloxodes][bloxodes] of November 18, 2026, and [gamerch][gamerch], in Japanese, of December 23, 2025. [PC Gamer][pcgamer] of June 23, 2025, on the lasers, and [The Escapist on revival][revival] of March 13, 2025

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Carrying valuables to extraction points, then getting back to the truck | Kept | This is the core of the game |
| Knocks that cost money, and glass that breaks early | Kept | Careful hands pay off |
| A cart that protects its load and shows what it is worth | Kept. It weighs 8 kg as in the game, where a push halves that ([CartFix][cartfix]) | The player can carry one thing by hand or many in the cart |
| Size of the cart, and where it starts | Changed: 58 cm by 44 cm inside, and it starts in the truck | The robot pushes it with one hand, through doorways of 1.3 m |
| First-person view | Kept | The main camera is on the robot's head |
| Grabbing things from afar with a beam | Changed: two fingers hold a thing by friction | The task tests the work of the hand |
| Goods of the museum | Kept: 18 of its 39 kinds | All are made to fit two fingers that open 8 cm |
| Lasers in the museum | Kept, with our own numbers and places | We found no numbers |
| Monsters | Changed: one creature of our own, the Listener | With one creature that only hears, it is clear what an alarm does |
| Hiding from monsters | Changed: whoever stands still is not heard | It cannot crouch or get under furniture |
| A new map from random rooms in every round | Changed: one fixed museum of 12 squares, 6 m by 6 m each, modeled after the Museum of Human Art | All plans meet the same beams |
| Four extraction points on level 9 | Changed: two docks, three and five doorways away from the truck | One robot does the work of a team |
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
| The other monsters, and that they come to the truck at the end ([Full Guide][full]) | Left out | The Listener is there all the time |
| Health packs and healing in the truck | Left out | A careful robot loses no health |
| Goods that do something, such as a toy car that drives, a toy plane that flies, a gumball machine that draws every look, a cocktail that loses value when it spills, and a uranium mug that lets out a harmful gas when it breaks ([Definitive Guide][guide]) | Left out: they are plain objects | Not built. [repo-magic-academy](../repo-magic-academy) has goods that move |
| Vents, high ledges, pits, and upper floors | Left out | The robot drives on one floor and cannot climb |
| Doors that open and close | Left out | The cart needs free doorways |

## Scoring, start, and end

- Score of the game: dollars of the goods that the docks have taken. The trial table calls it `source_score`.
- Benchmark score, added by us: 0 to 100. The trial table calls it `benchmark_score`.
  - The rule is 100 × (`saved` / `wanted` + `docks done` / 2 + `won`) / 3 × `saved` / (`saved` + `lost`).
  - `wanted` is the goal of both docks together, $27,904.
  - `saved` is what the docks have taken, plus the goods that lie in the cart or on a dock that is not done. `saved` / `wanted` counts as 1 at most.
  - `won` is 1 for a win and 0 for everything else.
  - `lost` is what knocks and the press have cost, with the full rest of the price for a thing that is gone.
  - A win without any loss gives 100. When one of the two docks is done and the goods for the other one are saved, a plan that does not win gets 100 × (1 + 1/2 + 0) / 3 = 50. Health does not count, so a robot that was hurt and still wins gets 100, too.
- Start of a level: the robot stands in its truck with the cart in front of it. All goods are in their places, both docks wait, and the robot has 100 health. The seed says how far the beams are in their rhythm, and where on its round the Listener is.
- The level is completed when: both docks are done, and the robot presses the button in its truck while its middle is inside (`won`).
- The level is lost when: the robot has no health left (`dead`), a press comes down on it (`crushed`), or the time is up (`late`). For a model it also ends without a win when all calls are used up (`out of calls`), or when it asks for nothing for 15 minutes (`gave up`). A script that stops before the game is over is noted as `gave up`, too.
- Time limit: 3,600 s. We added it, because we found none in the game. When a model plays with the usual tools, the clock also runs while it thinks. With the options `--tier motions` and `--tier skills` of `python -m haul.server` the clock waits for the model, and the option `--timing` changes that.

## Other characters

There is one, the Listener. It is a tall figure in an old gown on a round pedestal, with a big horn in place of a head. It is our own creature. The game has a blind monster with sharp ears, too, the Huntsman, and he shoots at the place where he hears something ([Definitive Guide][guide]).

| Mood | What it does | When it changes |
|---|---|---|
| Walks its round | Goes through the gallery and the hall of sculptures at 0.40 m/s, with two stops | Turns when it hears something |
| Hears | Turns to the noise for 0.8 s | Comes |
| Comes | Goes at 0.65 m/s to where the noise was | Listens when it is there, or when it gets no closer for 2 s |
| Listens | Stands there for 5 s | Goes back to its round |
| Strikes | Turns to the robot and raises both arms for 1 s | Rests after the blow |
| Rests | Stands for 3 s | Goes back to its round, and hears and strikes nothing for 17 s |

## What the player cannot do

One action is forbidden, although a strong arm could do it:

- **Press a thing through a wall or through the floor.** The detector looks at the middle of every thing. When it is in no room any more, or more than 5 cm below the floor, the thing is gone and the trial reports the event `through_a_wall`. `task.json` lists this event under `prohibited_events`.

The rules above already stop the rest, so these need no event of their own:

- Stand under the press. The round is lost.
- Carry the cart through a beam that stays on. Each time costs 20 health, and there is another way.
- Fill one dock with the goods for both. The surplus does not count for the other.
- Leave before both docks are done. The button in the truck does nothing until then.
- Repair a thing. Lost money does not come back.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning, `wait_for_the_gap` | Collects for both docks. In front of beams it waits until they are out and there is enough time left to get through, and it drives around those that stay on. It stands still while the Listener is close | Not tried in the game | 0 |
| Losing, `straight_through` | The same player, and as careful with the Listener, but it knows nothing of beams | Not tried in the game | 0 |
| Shortcut, `one_dock` | Brings five things for $29,500 in one cart to dock 1, which is more than both docks want, and goes back to the truck | Not tried in the game | 0 |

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
- **Cocktail, toy plane, and banana bow.** The [Definitive Guide][guide] gives $3,500 to $4,500 for the cocktail, $900 to $1,100 for the plane, and a mass of 0.5 for the bow. The [damage calculator][rv] gives $4,500 to $5,000, $1,200 to $2,000, and 0.8. We took the second, because the [comparison of versions][diffs] has the same numbers for v0.5.4.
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
[pcgamer]: https://www.pcgamer.com/games/horror/repo-devs-are-planning-something-diabolical-for-the-upcoming-museum-map-get-ready-to-mission-impossible-your-way-past-laser-security-modules
