# Factorio original-round source comparison (nearest documented ordinary production challenge)
The branch models a purpose-designed fixed six-ore production cell, not a demonstrated commercial map. Wube describes a named [Supply challenge](https://factorio.com/game/content#scenarios), a timed level-based factory-output competition; its [official wiki page](https://wiki.factorio.com/Supply_challenge) enumerates distinct level quotas and time bonus. Level 8 is the earliest documented stage including the yellow transport belt objective: 5 minutes, 40 plates, 30 gears, 30 electronic circuits, 10 automation science packs, 20 transport belts. It is a relevant concrete comparator, not the source level that the current PR already reproduces. Source facts were read from documentation; the commercial level was not played or visually inspected. A complete original gameplay recording would still be required for the new review.

Source rule mechanics: Wube's [content page](https://factorio.com/game/content) identifies mining/drills, material logistics including inserters/conveyors, smelting, assembly, machine power, and timed production; [crafting](https://wiki.factorio.com/Crafting) explains source extraction/loading/assembly and [published recipe definitions](https://github.com/wube/factorio-data/blob/master/base/prototypes/recipe.lua) specify the recipes. Also see official wiki [ore](https://wiki.factorio.com/Iron_ore), [plates](https://wiki.factorio.com/Iron_plate), [gear](https://wiki.factorio.com/Iron_gear_wheel), [belt](https://wiki.factorio.com/Transport_belt), [coal](https://wiki.factorio.com/Coal), [furnace](https://wiki.factorio.com/Stone_furnace), [assembling machine](https://wiki.factorio.com/Assembling_machine_1). Below is a 17-item level-target/production inventory, excluding unrelated game features like combat, other modes, trains, research tree, rocket launch and missions not in this round.

| Player-facing element | Current task | Classification |
|---|---|---|
| Enter a production challenge with existing expandable factory and accumulated prior level stock | Starts a frozen compact workcell, no prior factory/inventory | missing |
| Obtain iron ore from mine/drill or stock replenishment | Only six prepared ore pieces, no mine/drill or additional replenishment | missing |
| Supply fuel to furnace from coal stock | Physically place one coal carrier, modeled discrete processing | changed |
| Smelt ore into plates | 1:1 iron ore → plate and source base time retained | kept |
| Fulfill independent delivered iron-plate objective | Plates exist, but only ingredients; no plate-delivery target | missing |
| Craft gear wheels from two plates | True 2:1 recipe and source time | kept |
| Fulfill independent delivered gear-wheel objective | Gears exist, but no gear-delivery target | missing |
| Produce required electronic circuits | Absent | missing |
| Produce required automation science packs | Absent | missing |
| Produce transport belts from iron plate and gear | Recipe and output batch count retained | kept |
| Configure assembling machine with desired recipe | Actual mechanical press selects belt instead of selecting through UI | changed |
| Power assembling machinery | Always-ready crafting station; no electricity supply constraint | missing |
| Move/retrieve and route ingredients between stations | Robot physically carries tokens; no corresponding in-game inventory/inserter routing machinery | changed |
| Place required products into specified challenge chests | Only belt items deposited at four typed physical sockets; no all-product chest quotas | changed |
| Meet all level-8 quotas against 5-minute timer | Belt-only four-item target and custom 210s watchdog, no other conditions | changed |
| Earn level bonus, use/convert residual time | Benchmark scores % four deliveries; original time/level points absent | missing |
| End round when quota satisfied or timer expires, progress to next level | Benchmark terminates at isolated quota/timeout but no level transition and no original complete quota | changed |

Rows: kept 3; changed 6; missing 8. Arithmetic (3 + 0.5×6)/17 = **35.3% on this documented comparator**. This is a more scoped and source-supported proxy, not official source-game-play proof; Q3 fails because essential production/goal branches are absent. Supply challenge is not the current proposal's demonstrated exact game level. Neither this percentage nor the previous 4/7/8 documentation inventory should be represented as verified source-game level equivalence.

## Ten questions (post visual candidate first+second appearance)
1. Not shown: no title-free recognition yet; provide four native frames to a fresh reader.
2. No: the current task is one custom finite work order, not all of a documented original Supply challenge level.
3. No: actual level-eight mandatory output conditions are missing; even this source-backed comparator is below half.
4. No/not shown for full actual round: current robot performs physical source-inspired ore/plate/gear/belt handling but not the original game player's broader factory build and logistics. For the narrower authored workcell, physical manipulation is real and measured.
5. No: score reflects delivered-belt fraction, not actual challenge level/time bonus.
6. Candidate apparent improvement: textured floor, concrete wall cladding, frame/casing, distinct surface materials. Remaining flat structural regions and glass panes mean strict no-large-flat-color condition not established. Mark not shown.
7. No/not shown: existing directional TinyRenderer lighting, no source-matched window illumination and soft-shadow proof; plausible native industrial setting improvement is not a light-physics guarantee.
8. No: source items rendered as standardized 46mm pucks; can recognize rough ore/gear/belt tops but manufactured interfaces and surrogate proportions intentionally differ from original machinery. 
9. No/not shown: furnished industrial room with windows now, but pane backs are styled flat rather than demonstrated exterior vistas.
10. Yes: actual post-motion wrist API JPEGs a2.jpg / b2.jpg show the dark mineral holder directly between the open fingers before grasp for both robots. Native wide scene images were rendered from the same render_rgb path at the same actual state. This is a pregrasp pilot, not an official replay. Independent title-free recognition is still pending.

## Concrete gameplay fix (requires new version and reruns)
The smallest real-level improvement is to integrate a source-matched **timed quota round** instead of adding more visual props. Level 4's 30 plates + 30 gears is simpler (no circuit/science chain) but loses transport-belt goal. Level 8 preserves task subject, but needs independent plate, gear, circuit and science deliveries, actual all-product chest, timed success/loss and actual remaining-time score. Use scaled quotas proportional to source level (e.g. 4 plates,3 gears,3 circuits,1 automation science,2 belts). Source-authentic recipes and realistic physical feed, safe workspace, and all-target termination would remain hidden-rule-safe. Rebalance initial resources and calibrate both robots with same scene, one robot-specific timing factor. For robots that cannot build literal in-game machines, preserve a clearly explained physically assembled/placed enabling control and machine power/input constraints. No gameplay change was implemented or tested here. If the maintainer accepts a narrowly scoped, original short task rather than full game round, seek explicit scope confirmation rather than misrepresenting a source match.

## Corrected controlling scope: Game2Sim catalog, not the hypothetical challenge level
Checked the actual [official catalog row](https://github.com/primorLee/Game2Sim/blob/main/catalog.csv) (local pinned original row 42) and [catalog presentation](https://github.com/primorLee/Game2Sim/blob/main/CATALOG.md). They explicitly define the claimed game part as **From ore to plates, gears, and the first belt** (Factorio, long-horizon planning, wheeled gripper). [Our proposal #45](https://github.com/primorLee/Game2Sim/issues/45) explicitly specifies the finite six-ore / one-coal workcell, four typed belt output, finite resource exhaustion and cutoff. On [#45 maintainer comment](https://github.com/primorLee/Game2Sim/issues/45#issuecomment-8280389902), the maintainer called another proposal #44 the same part of Factorio, requested four pictures, named robot, and draft while reviewing. State remains open: not explicit acceptance. This clarifies the author-intended and organizer-catalog scope but does not waive Game2Sim's new review questions. Supply Challenge L8 above is only an alternative authentic formal mode comparator and must not be substituted for this catalog scope.

### Scoped first-belt workflow from documented freeplay mechanics
Use [official production game description](https://factorio.com/game/content), [basic crafting workflow](https://wiki.factorio.com/Crafting), [official quick-start workflow](https://wiki.factorio.com/Tutorial:Quick_start_guide), [iron ore](https://wiki.factorio.com/Iron_ore), [coal](https://wiki.factorio.com/Coal), [iron plate](https://wiki.factorio.com/Iron_plate), [gear](https://wiki.factorio.com/Iron_gear_wheel), [transport belt](https://wiki.factorio.com/Transport_belt), [assembler](https://wiki.factorio.com/Assembling_machine_1) and [Wube original recipe definitions](https://github.com/wube/factorio-data/blob/master/base/prototypes/recipe.lua). No unrelated campaign, full game economy, or rocket-level mechanics counted. Freeplay has no formal standalone first-belt score or loss; the catalog scopes an identifiable workflow rather than authenticating a specific map. The actual game was not executed; this is a documentation-based inventory.

| Source player-facing workflow element | Existing embodied implementation | Result |
|---|---|---|
| Obtain iron ore by mining/collection | Six ore pieces pre-stocked; no mining | missing |
| Obtain coal for burner operation | One coal pre-stocked; no extraction/replenishment | missing |
| Prepare and place a stone furnace | Furnace preinstalled | missing |
| Load fuel and ore into furnace | Robot grasps/releases carriers into validated sockets | changed |
| Smelt iron ore into plates, one-to-one with time/energy budget | Same recipe quantities and nominal crafting mechanics | kept |
| Collect plates into inventory or transport | Robot physically moves plates from output tray | changed |
| Craft gears from two iron plates | Exact recipe and nominal duration | kept |
| Reserve direct plate alongside intermediate gear | Belt recipe independently requires both, preserving scarcity decision | kept |
| Craft transport belt from plate and gear, yielding two | Exact recipe and batch amount | kept |
| Basic belt recipe immediately available without advanced research | Recipe known at start | kept |
| Choose crafting/assembler recipe | Mechanical selector presses replace UI selection | changed |
| Use hand crafting or supply an assembling machine | Dedicated manual-fed recipe cell, no player inventory handcraft | changed |
| If assembler used, power it | Processing cell always ready; no energy system for assembler | missing |
| Retrieve crafted belt item into player stock | Robot delivers belt to typed sockets rather than inventory | changed |
| Place functioning belt, use it to move materials if then deploy first belt | Produced objects are shipped, no connected functioning belt | missing |
| Obtain additional raw stock when brought below recipe requirements | No replenishment, finite-batch challenge intentionally imposed | missing |
| Inspect observable produced counts/stock | Public ingredient/output and produced/delivered counters | kept |

**Kept 6, changed 5, missing 6; documentation-based scoped count (6+2.5)/17 = 50%.** Captures a complete custom benchmark ore-to-belt manufacturing episode but cannot establish a full original map or original formal win/loss/score; Q2 no/not shown under stricter original-level reading, Q3 not independently demonstrated even though the checklist reaches half, Q5 No (freeplay has no standalone first-belt score), Q4 Yes for the catalog workflow's embodied processing. A functioning belt placement/transport step is the most source-specific improvement for missing last-stage gameplay; only add after coordinated new task edition and both robots replay. Do not count wall decoration or staged decorative conveyor as actual functionality.
