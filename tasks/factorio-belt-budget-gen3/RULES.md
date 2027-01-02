# Factorio recipe and benchmark rules

## Rules

The slower physical Kinova Gen3 embodiment applies one declared factor (1.85 physical seconds per source-game second) to the recipe durations, consumable burn-duration accounting and the timeout together; the 210 source-second limit is 388.5 physical seconds. Raw native motor timing and solver rate remain physical, not rescaled. Recipe quantities, exact win/loss/shortcut decision, contact thresholds, scene, seeds and points are unchanged.

| Event and change | Factorio base-game numeric source | Simulation |
|---|---|---|
| A burner receives coal and a stone furnace smelts iron ore into plates | [Coal](https://wiki.factorio.com/Coal) 4 MJ; [Stone furnace](https://wiki.factorio.com/Stone_furnace) 90 kW at speed 1; [Iron plate](https://wiki.factorio.com/Iron_plate) 1 ore → 1 plate in 3.2 s | Same discrete quantities, recipe time and fuel budget. A dock physically accepts each token. Fuel is accounted per active recipe, with no warm-up/heat simulation. |
| Craft an iron gear wheel | [Iron gear wheel](https://wiki.factorio.com/Iron_gear_wheel) 2 plates → 1 gear; 0.5 s base crafting time | Same quantities and base recipe time in a fixed crafting cell. |
| Select the transport-belt recipe in the assembler | [Assembling machine](https://wiki.factorio.com/Assembling_machine_1); manually select the recipe in its UI | The local cell starts unconfigured. The robot depresses a dedicated spring-mounted selector. A sustained actual finger contact and more than 9 mm of measured travel selects the recipe. Hovering, merely closing jaws or placing material near the selector cannot configure it. |
| Craft yellow transport belts | [Transport belt](https://wiki.factorio.com/Transport_belt) 1 plate and 1 gear → 2 belts; 0.5 s base crafting time | Same quantities and base recipe time. Only `belt_needs_plate` ablation changes the direct plate cost to zero; it retains the gear, output count, and time. |
| Geared iron cannot be used as a direct plate in the belt recipe | Direct ingredient and separate intermediate in the two cited recipes | No refilling the rack or reversing the allocated gears in this finite base-game slice. Space Age recycling and alternative recipes are out of scope. |
| Account for belts built | [Production statistics](https://wiki.factorio.com/Production_statistics), item production count | Source-derived output: belts crafted. Derived benchmark score: physically docked valid belts ÷ 4 × 100. Distinguish crafting and delivery. |
| Delivering raw ore cannot fulfill a belt-only quota | Author-defined benchmark shipment, not a game victory rule | Each settled ore placement at a shipment pad is logged; it scores nothing. `typed_delivery` may be switched off only in the positive shortcut control. |
| End the trial at completed quota or if time expires | Author-defined target and 210 simulated s safety ceiling; no corresponding global timer in Factorio | Deliver four belts to win. The scripted failed allocation stops when there is no feasible product remaining in this finite batch; an externally driven episode can keep acting until the ceiling. |

## Kept, changed, left out

- **Kept:** Factorio base-game recipe stoichiometry, irreversible allocation to the wrong intermediate for this finite scenario, base crafting times and output item accounting.
- **Changed:** Replaced inventory/UI actions with embodied Franka Panda arm transfers and contact-detected sockets. Round 46 mm diameter standardized shuttles with visible original distinct coal, rough ore, plate stacks, gears and belt pieces are physical surrogates, not Wube's models. Two always-ready crafting cells run at the nominal recipe times; they are not replicas of Factorio's powered assembling machines. The graph and finite resource allocation are authentic; the 3D layout, load/unload work, quota and ceiling are our experimental design.
- **Left out:** World traversal/mining, crafting new machines, native inserter/conveyor network, power grid, combat, recipes outside this subgraph, quality and recycling. Each unique actual output appears as a material carrier on a physical output tray only when its recipe completes. The fixture uses regular round carriers to avoid gripping geometry artifacts, and is not how the original game models inventory. The robot delivers transport-belt items; the benchmark is not conveyor commissioning.

## Scoring, start, and end

One coal and six ore tokens, zero initial plates/gears/belts, no recovery ore. Controlled physical transport, friction grasp and placement replace inventory clicks; a separate measured selector press replaces clicking the assembler recipe. The anticipated 14 scored sub-goals are 6 plates, 2 gears, 2 belt recipes and 4 shipments. Each shipment consumes a real, uniquely generated belt body. A failed plan may make an extra gear instead of preserving direct plates; neither extra gears nor idle time count as progress. All geometric values are authored metric choices; physics timestep 1/240 s, load debounce four sampled loaded contacts at 60 Hz (about 0.067 s), and acceptance speed below 0.065 m/s.


### Current catalog-scoped 17-line source inventory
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
