# Notes

For the next person or assistant who works on this folder.

## The brief

The newest state is in the last section. Older sections describe older versions.

On 1 January 2027 the author chose decision A, because it leaves the most room.

The two decisions that were compared:

- **A, from the first plan:** load all the wood at once, or go back to the store before every block. The game does not pose this choice: one slot holds 6000 wood and a full repair of a wood block lists 3. It is also the same decision as in `stardew-valley-field` of the same author (refill the can when empty, or before every plot).
- **B, suggested:** repair at once with the stone axe in the hand, or fetch the claw hammer first. The game poses this choice: 100 against 400 points per repair. With the measured 1.35 s per blow it pays off only from about 9 fully damaged blocks, see below.

Both were played by the rules alone on 16 layouts, `python -m pilot.compare`. The layout is a guess, and only the blow is measured here. Room is the fastest loss minus the slowest win.

| Decision | Blocks | Win | Lose | Room |
|---|---:|---:|---:|---:|
| A | 6 | 151 to 157 s | 299 to 309 s | 142 s |
| B, wood blocks of 500 points | 6 | 159 to 171 s | 170 to 182 s | -2 s |
| B, wood blocks of 500 points | 12 | 293 to 312 s | 331 to 345 s | 20 s |
| B, blocks of 1500 points that miss 900 to 1500 | 6 | 176 to 187 s | 229 to 259 s | 42 s |

So B does not work on wood blocks. It needs blocks with more points, such as cobblestone, whose 1500 points are from memory and have no source yet. The axe then strikes about 70 times in a round, and only 30 blows in a row are tried.

No proposal for `7-days-to-die` was in the issues or pull requests of primorLee/Game2Sim on 1 January 2027. Round 1 closes on 14 January 2027.

## What the game says

Collected on 1 January 2027. The XML values are for V3.5.0, read from the modding wiki through a tool that summarizes pages, so check each against a second source before it goes into `RULES.md`.

| Rule | Number | Source |
|---|---|---|
| Blood Moon every 7 days, no random shift | `BloodMoonFrequency` 7, `BloodMoonRange` 0 | https://7daystodie.wiki.gg/wiki/Server:_serverconfig.xml (sample files of Alpha 18 and 20) |
| The horde starts at 22:00 and ends at 04:00 | | https://7daystodie.wiki.gg/wiki/Blood_Moon_Horde |
| Thunder and a reddening sky from 18:00 | | the same page |
| A day lasts 60 real minutes, so one hour of the game is 150 s, and 18:00 to 22:00 is 600 s | `DayNightLength` 60 | https://7daystodie.wiki.gg/wiki/Server |
| Stone axe, claw hammer, and nailgun repair with the secondary action | | https://7daystodie.wiki.gg/wiki/Repairing_Blocks |
| Points per repair: stone axe 100, claw hammer 400, nailgun 1000 | `Repair_amount` | https://7d2dmodding.wiki.gg/wiki/Items.xml/Raw_file |
| A wood block has 500 points | `Mwood_shapes` `MaxDamage` 500 | https://7daystodie.wiki.gg/wiki/Old_Wood and the Materials raw file |
| A wood block is repaired with wood, 3 listed | `RepairItems` `resourceWood` 3 | https://7d2dmodding.wiki.gg/wiki/Blocks.xml/Raw_file |
| The material needed grows with the damage | | https://7daystodie.wiki.gg/wiki/Repairing_Blocks |
| A block must be fully repaired before the same button upgrades it | | https://7daystodie.wiki.gg/wiki/Upgrading_Blocks |
| Wood stacks to 6000 | | https://7daystodie.wiki.gg/wiki/Wood |
| The player walks 3.5 and sprints 7 blocks per second | | https://7daystodie.wiki.gg/wiki/Character_Stats |

Not found: how the wood for a repair is rounded, what a swing without wood does (one guide of 1.0 mentions a red X), how fast repairs follow each other (the XML has a delay of 0.64 s and 70 attacks per minute), whether a block at 0 points can be repaired, and that a block is 1 m wide as a quote.

Sources disagree: the building block (the former wood frame) has 50 points in the wiki and 100 in the XML. The backpack has 45 slots in the wiki and 48 in the XML.

## Measurements of the robot

The robot is the one of `stardew-valley-field`: a Franka Panda from MuJoCo Menagerie on a round sliding base, with flat finger tips of 24 by 40 mm, 70 N per finger, and friction 1.0. `env/arm.py` and `env/panda/` are copied from there. MuJoCo 4.2.0, Python 3.11.

From `python -m pilot.strike` in this folder. The hammer weighs 0.53 kg, its handle is 22 mm wide where the fingers hold it, 50 mm behind the middle of the head, between two collars that are 33 mm apart. The fingers close along the direction of the blow, and the blow comes from the first joint of the arm.

| Measure | Value | Compared with |
|---|---|---|
| Blows counted | 30 of 30, each at 0.53 m/s | A touch below 0.4 m/s is no blow |
| Hammer in the hand after 20 blows | moved 2.8 mm, turned 0.7 degrees | The collars leave 4.5 mm of play |
| After a drive with five hard stops | still in the hand. Turned 6.3 degrees right after the drive, and 0.7 degrees after the next blows | |
| Time for one blow | 1.35 s, with the way back | |
| Creep at rest | 0.06 mm/s downward | |
| Speed of the base | 0.6 m/s, 0.6 m/s2, turns at 1.2 rad/s | |

From `python -m pilot.carry`. A bundle is 160 by 50 by 60 mm and weighs 0.4 kg. The base has six places for bundles and a holder for the hammer, `env/robot.py`.

| Measure | Value | Compared with |
|---|---|---|
| Six bundles from a shelf onto the base | 6 of 6 in place, 9.3 to 12.6 s each, at most 2 mm off | A place leaves 9 mm of play |
| A square drive with the load, then stops at 4 m/s2 from 1.2 m/s and turns at 3 rad/s and 8 rad/s2 | all six bundles and the hammer in place, moved 13 mm at most | The base drives at 0.6 m/s and 0.6 m/s2 |
| Hammer out of its holder, two blows, and back, six times | 6 of 6, 12 of 12 blows counted, 5.6 s out and 5.7 s back, at most 1.1 mm off in the holder | |
| The arm touching the robot itself | never | |
| Whole round by the rules, with these times | win 131 to 134 s, lose 243 to 250 s, `moon_seconds` 190 for now | `env/flat.py` |

## Done

- Read the Skill and the guides at commit 0cde5b3 of primorLee/Game2Sim
- Collected the rules of the game with sources
- The hammer blow works in an empty room
- Step 2 of the Skill: loading, carrying, and the holder of the hammer work, each alone
- The author asked on 1 January 2027 to keep other games out of the proposal
- `RULES.md`, `env/rules.py`, `env/flat.py`, and 19 tests of the rules and the plans, which pass
- `task.json`, but for what the trials need

## Open

- The author reads the draft of the proposal and posts it
- Set `moon_seconds` from whole rounds in the simulator, on seeds that are not in the table
- A bundle that a repair uses up has to leave its place on the robot. The rule may take it away, and nothing does yet
- A camera on the robot. The places for the wood leave no room for the mast of `stardew-valley-field`
- `env/layout.py`, `env/world.py`, `env/trial.py`, and `policies/plans.py`. `env/flat.py` holds a first layout and the plans as lists
- Check the XML numbers against a second source, or in the game
- The author has played the game (said so on 1 January 2027), and knows that a damaged wood block shows holes, that a destroyed one disappears as a whole, and that zombies both gather and spread out. A source to open for the holes is missing
- Taking the hammer from a holder on the base, putting a tool back, and loading wood are not tried yet

## The scene, for step 4

The author asked on 1 January 2027 for a layout that follows what a player sees in this part of the game, and for a look as real as the project page shows.

What the game shows, from the wiki and guides read on 1 January 2027:

- For the first horde most guides fortify a building that stands already, such as a rural house, and keep the storage inside: [Settler play-style](https://7daystodie.wiki.gg/wiki/Settler_Play-style), [Kotaku](https://kotaku.com/7-days-to-die-blood-moon-survival-guide-1851632430). A block is one cubic meter: [Block](https://7daystodie.wiki.gg/wiki/Block)
- Rows of wood spikes around the house are the first defense: [Wood Spikes](https://7daystodie.wiki.gg/wiki/Wood_Spikes)
- At 18:00 thunder and a sky that slowly turns red, at 21:00 very red with a storm: [Blood Moon Horde](https://7daystodie.wiki.gg/wiki/Blood_Moon_Horde). Early light is a torch or a campfire: [Torch](https://7daystodie.wiki.gg/wiki/Torch)
- The pine forest has grass, bushes, boulders, large trees, and rural buildings: [Pine Forest](https://7daystodie.wiki.gg/wiki/Pine_Forest)
- Aiming at a damaged block shows its points now and at most: [Block](https://7daystodie.wiki.gg/wiki/Block). The storage is a large crate for 48 stacks: [Storage Crate](https://7daystodie.wiki.gg/wiki/Storage_Crate)
- Not found: how a damaged wood block looks in words, and where players put crates and workbenches

What the project shows and asks for:

- The example task is rendered with RTX in Isaac Sim. Its pictures have scanned walls and floors with relief, worn metal, lamps that can be seen, and many small things lying around
- The maintainers called one pilot "a toy farm" and sent two tasks back for their look. They ask for things that people recognize and a real place around the work, not an empty floor
- `repo-arctic-station` lists 49 textures, 40 models, and 2 skies from Poly Haven and 39 surfaces from ambientCG, all CC0, in one table in `ASSETS.md`, and downloads them by script

So the scene is the yard of a rural house in a pine forest at dusk: a wall of old boards on a timber frame in modules of 1 m, with split and missing boards where it is damaged, a crate with a stack of wood, rows of sharpened stakes outside, and a torch and a fire as the lights. Names that exist on Poly Haven, checked by name only: `weathered_planks`, `old_planks_02`, `oriented_strand_board`, `rusty_corrugated_iron`, `forest_floor`, `pine_tree_01`, `tree_stump_01`, `wooden_crate_01`, `barrel_03`, `old_tyre`, `covered_car`, `wooden_lantern_01`, `sunset_forest`, `rural_evening_road`. No claw hammer was found there, so it is built by code.

## Failed, and why

- **In the first drive of `pilot.carry`, three bundles and the hammer were thrown off.** The fault was in the test: its route went through the shelf. Away from the shelf, nothing moves by more than 13 mm.
- **The arm could not reach the places far to the left.** Its last joint ends at 2.9 rad. The gripper turns half round there, and its fingers close along the same line.

- **The hammer turned in the hand by 2.5 degrees per blow, and blows stopped counting after the seventh.** The grip was 120 mm behind the head, so the weight of the head turned the handle between the pads. With the grip 50 mm behind the head, 2 degrees after 12 blows.
- **The hammer slid 0.46 mm along its handle with every swing, also without a blow.** MuJoCo's soft contact creeps under the load of the swing. Two collars on the handle stop it at 2.8 mm.
- **With the arm told to go 0.02 rad past the rail, no blow was counted.** The arm lags behind its command, and the head did not arrive. It is told to go 0.06 rad past now.

## State on 1 January 2027, evening

- Whole evenings run in the simulator. `moon_seconds` is 235, measured on seeds 100 to 115 and 200 to 215 (`pilot/evening.py`): wins 159 to 172 s, losses 301 to 335 s.
- The trial table is written (`results/trials.csv`, seeds 0 to 15), and the three checks pass. `check_task.py` still names the human hours and the video links in README.md.
- Fresh layouts, seeds 400 to 415 (`pilot/fresh.py`): win 16/16, lose 0/16, lose without the Blood Moon 16/16, shortcut 0/16, shortcut without the wood rule 16/16.
- Every panel after it was home, in the recordings (`pilot/panels.py`): 270 panels, none moved more than 1 mm.
- The look: `env/real.py` and `env/look.py`, scans packed by `pilot/pack_scenery.py` into `env/scenery` (34 MB). With and without the look, 9 of 9 evenings are identical (`pilot/same.py`).
- Films: `downloads/demo-win.mp4` and `downloads/demo-lose.mp4`, seed 100, 58 and 60 s, 720p, 9 MB each. Pictures: `downloads/corner-*.jpg`. git ignores `downloads/`.
- Tools for a model: `env/tools.py`, `env/server.py`. A script won 16 of 16 through them (`pilot/by_tools.py`).
- The proposal is issue 77. Its text is that of this version.

Still open: the numbers of the rules against a copy of the game, and a model that plays.

Failed on the way: the mast of the camera stood inside the reach of the arm (20245 steps of self-contact in the first evening) and went behind the base. A tree of the scans has up to 7 million triangles, so a share of the needles is kept and made larger. The pictures of the glTF trees have no mask, and their needles are real shapes, so nothing had to be cut out. The first pink sky lit everything orange, and a cool light from above gives the colors back.

The proposal was posted on 1 January 2027, with the user's go-ahead, as https://github.com/primorLee/Game2Sim/issues/77. It waits for an answer of the maintainers.

## The repair by hand, 1 January 2027, later

The maintainer asked in another task that what the game does at a key press is done by the robot's hand, and that everything the robot can reach has weight and contact. This task had the same two faults, so both were changed before the proposal is posted again.

- **The wood.** Before, a rule took a bundle from the robot when the hammer struck. Now the robot takes a board from its base, lays it into a steel shoe on the beam of the block, and drives it 50 mm against the beam with the hammer, under two sprung clips (`shoe()` in `env/world.py`). The board stays there. Nothing is moved by a rule any more. The points of the game are kept: a blow on a board in a shoe gives 400 points, and a block is whole with its points and its board home.
- **The yard.** `pilot/solids.py` writes a box, cylinder, or capsule for every drawn thing into `env/solids.py`: 78 shapes. A test compares them with the drawn yard.
- **The drawn repair.** New boards no longer appear in a repaired block. The repair is the board in the shoe.
- The sections above about `pilot.strike`, `pilot.carry`, and `pilot.compare` describe the first version. Those files are gone, and `pilot/shoe.py` plays one block alone.

Numbers now. Evenings without an end, seeds 100 to 115 and 200 to 215 (`python -m pilot.fresh 100-115 free`): win 296 to 310 s, lose 369 to 404 s, so `moon_seconds` is 340. Trials, seeds 0 to 15: win 16/16 after 294 to 309 s, lose 0/16 with four or five blocks whole, lose without the Blood Moon 16/16 after 368 to 427 s, shortcut 0/16. In these 48 evenings with wood, 271 boards were laid and 270 driven home, each 0.36 s after its first blow, and none fell out or came loose. Fresh layouts, seeds 400 to 415: the same picture. Through the tools for a model: 16 of 16, 315 to 329 s.

Failed on the way:
- The handle of the hammer struck the end wall of the shoe, so the head stopped 35 mm short. The end walls now begin north of where the handle swings.
- The hand struck a clip, on every second block. The clips are lower now (6 mm radius, 3 mm into the way of the board), the pads hold a board 8 mm above its middle, and the hammer strikes with the pads at 0.632 m.
- A board lay with one end on the end wall, because it can move 12 mm in its place on the robot. The shoe now has 18 mm of room at each end.
- The hand has no room over the places on the left of the base when the robot stands at the wall. So it takes the board out in the yard, 0.5 m from the wall, and slides in with it.
- The hammer goes back into its holder at every block now, because the hand lays the next board. This costs about 11 s for each block, and the winning plan needs 300 s where it needed 165 s.

The proposal was posted as issue 77. The bot closed it, because one person could have two open proposals. The limit was dropped the same day, the issue was opened again, and its text is that of the present version.

## Panels, a closed yard, the Omron base, and the horde, 1 January 2027, last version

What the author asked for, after seeing the video of a win: the wall must look repaired, the yard must be closed with holes of different size and shape, the robot must be a real one (the Panda arm stays, on a ready-made Omron base), the horde must break in when the evening is lost, and the look must be as real as the project page.

- **The repair.** A panel of three planks on a cleat covers the hole. It stands on a ledge, the hammer drives it against the wall, and two sprung clips snap down in front of its upper edge. Home means 1.5 mm or less from the wall.
- **The robot.** `PandaOmron` of robosuite, with our rack, holder, and mast. It still slides sideways, which a real LD-60 cannot do.
- **The horde.** `env/horde.py` is a second simulation for the videos, from the last state of an evening. No trial uses it.
- **The sky.** Belfast Sunset of Poly Haven, colors replaced. The light on things comes from a grey-blue gradient, and not from this sky, because a red light turns everything orange.

Numbers now. Evenings without an end, seeds 100 to 115 and 200 to 215 (`python -m pilot.fresh 100-115 free`): win 352 to 367 s, lose 452 to 488 s, so `moon_seconds` is 410. Trials, seeds 0 to 15: win 16/16 after 350 to 366 s, lose 0/16, lose without the Blood Moon 16/16 after 451 to 512 s, shortcut 0/16. Through the tools for a model: 16 of 16, 376 to 391 s.

Failed on the way:
- **Panels slid back from the wall, in about one evening of 32.** The clips lay on the top of a panel and held it by friction alone, and a panel 3 to 6 mm from the wall counted as home. The clips now stand 4.5 mm in front of a panel that is home, so their round noses press it against the wall. It counts as home only at 1.5 mm.
- **The hand pushed the panel before the hammer did.** The hand is 31 mm wider than the head of the hammer was, and touched the cleat. The head then landed at 0.40 to 0.52 m/s, close to the limit of 0.4 m/s, and some blows did not count. The robot now stands 13 mm further back along the wall, and the head is 10 mm longer on each side. Blows land at 0.7 to 1.0 m/s. `World.pushed` counts the steps in which the hand touches a panel on a ledge: about 3 in an evening for each blow that grazes one.
- **Pushing harder made it worse**, before these two changes: the hammer slipped in the hand, and then no panel went home.
- **`pack_scenery.py ... sky` deleted the meshes of the scenery** before it wrote the sky. They came back from git, and the script now deletes them only when it packs all.
- **28 evenings at once used up the memory** of a computer with 16 GB, and pictures came out black. Each process takes about 1 GB. Eight to sixteen are fine.
