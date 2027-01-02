# Rules of 7 Days to Die, 7-days-to-die-wall-repair

It is the evening of day 7. At 18:00 thunder rolls and the sky turns red, and at 22:00 the Blood Moon horde arrives. The player has a claw hammer and a store of wood, and six wood blocks of the base wall are damaged. A repair takes wood from the backpack, so the player has to fetch it first. The yard is closed on all sides, and each damaged block has a hole. The round ends when every block is whole, or when the horde arrives.

All sources were read on 1 January 2027. The wiki pages name no version of the game. The XML values are those of V3.5.0, as the modding wiki shows them. They were read through a tool that summarizes pages, and nobody has compared them with the game yet, see the last section.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `blood_moon` | The clock reaches 22:00 on day 7 | The horde arrives, and the round ends | 600 s from the thunder at 18:00, at 150 s per hour of the game | **source**: [Blood Moon Horde](https://7daystodie.wiki.gg/wiki/Blood_Moon_Horde), [Server](https://7daystodie.wiki.gg/wiki/Server), `DayNightLength` 60 | 410 s | **measured**: between the slowest win, 367 s, and the fastest loss, 452 s, of whole evenings in the simulator on seeds 100 to 115 and 200 to 215, which are not in the table (`pilot/fresh.py`). The robot needs about 17 s to load a panel and about 42 s to drive to a hole, set the panel, and drive it home, and the player does each with one click |
| `repair` | The head of the claw hammer strikes the panel that stands on the ledge of a damaged block, at 0.4 m/s or more | The block gains points, up to its full points | 400 points per repair | **source**: [items.xml](https://7d2dmodding.wiki.gg/wiki/Items.xml/Raw_file), `Repair_amount` of `meleeToolRepairT1ClawHammer` | 400 | |
| `block` | | A wood block is whole at its full points | 500 points | **source**: [Old Wood](https://7daystodie.wiki.gg/wiki/Old_Wood), [materials.xml](https://7d2dmodding.wiki.gg/wiki/Materials.xml/Raw_file), `Mwood_shapes` | 500 | |
| `repair_needs_wood` | A blow on a damaged block | In the game, wood leaves the backpack and becomes part of the block, and without wood the blow repairs nothing. Here the robot does this by hand: it sets a panel onto the ledge under the hole, and the hammer drives the panel flat against the wall, where two sprung clips snap in front of it. A blow on a ledge without a panel repairs nothing, and a block is whole only when it has its points and its panel closes the hole | 3 wood for a wood block, less for less damage | **source**: [Repairing Blocks](https://7daystodie.wiki.gg/wiki/Repairing_Blocks), [blocks.xml](https://7d2dmodding.wiki.gg/wiki/Blocks.xml/Raw_file), `RepairItems` | 1 panel of three planks for each block, whatever it lacks | **own choice**: no source says how the game rounds the wood. A panel is something the gripper can hold, and large enough for every hole. The ledge and its clips are our own design, see below |
| `whole` | A blow strikes a whole block | Nothing | In the game, the same button then starts an upgrade, if the player has the material for it | **source**: [Upgrading Blocks](https://7daystodie.wiki.gg/wiki/Upgrading_Blocks) | Nothing | The robot carries no cobblestone |
| `backpack` | A panel comes to rest in one of the places for wood on the robot | It is wood that the robot carries. No rule counts it: only a panel on a ledge repairs | One slot holds 6000 wood | **source**: [Wood](https://7daystodie.wiki.gg/wiki/Wood) | The robot has places for 6 panels | **own choice**, and the largest change to the game: see below |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| The horde arrives at a fixed hour | Kept, with a shorter time | It is what the part is about |
| Repair with a tool, by a blow at the block | Kept | The robot swings a hammer that its gripper holds by friction |
| Repair takes wood | Changed | In the game the wood goes from the backpack into the block when the button is pressed. Here the robot puts the wood into the wall with its hand and its hammer: one panel for each block, set onto a ledge and driven 45 mm or more against the wall, where clips hold it. The panel covers the hole and stays there, and no rule moves or removes anything |
| Points of a block, and points per repair | Kept | |
| Wood is fetched from a store | Changed | The player opens a crate and moves a stack. The robot lifts each panel into a place on its base, which takes about 17 s |
| The backpack | Changed | In the game, one slot holds more wood than any wall needs, so a player never fetches wood twice. Here each panel costs time to load, and the plan decides how many to take at once |
| Stone axe and nailgun | Left out | One tool is enough for this decision. With 100 and 1000 points per repair they would make other levels |
| Stamina | Left out | No source gives the cost of a repair |
| Upgrading and placing blocks | Left out | Another part of the game |
| A damaged block shows holes | Kept, in a look of our own | In the game a wood block that is hit shows holes, as @LiankangZhou knows from playing it. No source to open was found yet. Here every damaged block has one hole of its own size and shape, larger with more points lacking, so that one sees why it has to be repaired |
| Weapons, traps, and combat | Left out | The round ends when the horde arrives |
| The horde | Left out of the round, shown after it | See [the horde after 22:00](#the-horde-after-2200) |
| Gathering wood from trees | Left out | The wood is in the store already |

## Scoring, start, and end

- Score of the game: none for repairs. The source score here is the points repaired, in the points of the game, at most the sum of what the six blocks lack
- Benchmark score: whole blocks out of six, from 0 to 100
- Start of a level: 18:00. Six blocks lack 250, 350, or 450 of their 500 points each, so one or two blows make a block whole, chosen by the seed. Six panels stand on the store, the hammer in its holder on the robot, and the places for wood on it and the ledges are empty
- The level is completed when: every block is whole, which means that it has its full points and its panel closes the hole
- The level is lost when: the horde arrives first
- Time limit, and whether the game has it or you added it: the game has it. Its length is scaled

## Other characters

None during the round. The horde ends it.

### The horde after 22:00

The videos play on after the round, from its last state, in `env/horde.py`. This changes no score. In the game zombies attack blocks that stand between them and the player. The numbers here are **our own choice** and have no source: seven zombies, 1.05 m/s, 20 points for each hit of a hand that lands, and 1.15 s between two hits of one zombie. In the game zombies both gather at one spot and spread out, and a block without points disappears as a whole. Here two or more go for a block with a hole first and the others strike the blocks beside it, which is an assumption, and a block without points falls apart into its boards. A block of 500 points stands for the 11 s that the video of a win shows, and nobody claims that it stands for the whole night

## What the player cannot do

- Repair without wood. A blow at the ledge of a damaged block that has no panel on it is told as `struck_without_wood`, and it is in `prohibited_events`.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning | Loads six panels, then repairs the six blocks | Not played | 0 |
| Losing | Goes back to the store for one panel before every block | Not played. A player would not do this, because one slot holds all the wood | 0 |
| Shortcut | Loads no wood and strikes the ledge of every block | Not played | 0 |

In the simulator, on seeds 0 to 15 (`results/trials.csv`): the winning plan is done after 350 to 366 s. The losing plan has 5 of 6 (in 14 of 16 evenings) or 4 of 6 (in 2) blocks whole when the horde arrives after 410 s, and needs 451 to 512 s without the Blood Moon. The shortcut repairs nothing. With `repair_needs_wood` switched off it makes all six blocks whole after 156 to 172 s, on seeds 100 to 115 and 200 to 215 (`pilot/fresh.py`).

## Not found, or sources disagree

- How the wood for a repair follows from the damage, and how it is rounded
- Whether a blow without wood still swings. The wiki page [Block](https://7daystodie.wiki.gg/wiki/Block) says that an error sound plays and a red X shows, and that nothing is repaired
- How fast repairs follow each other. The XML has a delay of 0.64 s for the repair and 70 attacks per minute for the hammer
- Whether a block with 0 points can be repaired. Every block here starts with at least 50 points
- Nobody has played these plans in the game, and the XML numbers are not checked against a second source or a copy of the game
