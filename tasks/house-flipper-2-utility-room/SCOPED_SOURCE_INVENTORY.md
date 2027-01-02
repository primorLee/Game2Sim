# Source-game part inventory

The upstream [catalog](https://github.com/primorLee/Game2Sim/blob/main/catalog.csv) lists House Flipper 2 with the part **Clean and paint one room**, suggested wheel-based gripper robot, one robot. The benchmark instantiates this exact part using one authored utility room. It is not a claim to reproduce a named campaign level or to complete an entire house, sale/purchase economy, or bookshop commission.

A concrete comparable source room is the kitchen from the House Flipper 2 story job *Adding a cafe to my bookshop*. The [played-through room guide and game screenshots](https://dotesports.com/house-flipper/news/house-flipper-2-adding-a-cafe-to-my-bookshop-guide) identify work in that kitchen and describe its painted-wall workflow. The [official product page](https://houseflipper2.com/) and [developer mechanics introduction](https://www.youtube.com/watch?v=aOQCo2rLpdU) support renovation, interactive cleaning/painting and trash disposal as game mechanics. [Ordinary game-play example](https://www.youtube.com/watch?v=0fH8ChmCYZE) describes cleaning, painting and setting up this book café. The benchmark scopes the cleaning and painting part, not the unrelated room furnishing or whole-property tasks. It does not reuse the commercial game geometry, screenshots or assets.

| Matter in the scoped source room | This benchmark | Result |
|---|---|---|
| An indoor room with counters and utility fixtures | Original utility-room work bay and surrounding fittings | Changed |
| Loose rubbish at floor/counter positions | Three physical rubbish pieces on low reachable supports | Changed |
| Gather the room’s remaining rubbish | Each physical piece must be collected | Kept |
| Put collected rubbish into disposal | Individually carry each piece into a supported physical receptacle rather than bagging several | Changed |
| Visible dirty marks on working surfaces | Visible irregular marks on designated utility wall sections | Kept |
| Wipe the dirty marks with the appropriate cleaning tool | Actually held deformable wiping face removes each designated stain | Kept |
| Separate fine debris/dust vacuuming in the example kitchen | Actual held gripped vacuum lifts all four real dynamic grains by bounded suction and physically disposes them in a cup | Changed |
| The paint needed has an indicated customer color | The visible work order requires one of two actual paint colors | Kept |
| Acquire and prepare the specified paint and roller | Both identifiable paint applicators are already supplied and loaded; no buy/sell/dipping mechanic | Changed |
| Mark the part of the wall that needs finish | Four designated patch footprints with three physical cells each, rather than the example door-surround areas | Changed |
| Interactively apply paint over the required wall section | Held compliant applicator moves across the physical surface, rather than a handheld player roller | Changed |
| Cleaning and painting progress must be completed | All eleven physical scoped subgoals must be satisfied; no earlier success based on a partial star | Changed |
| The requested color determines completion credit | Wrong color does not meet the work-order acceptance guard | Kept |
| Show progress and finish the scoped work | Visible task UI and a physical submission switch; no currency, original stars or entire commission payout | Changed |

Five kept, nine changed, zero missing = (5+9*0.5)/14 = **67.9%** closeness by the review inventory convention for the selected clean-and-paint part. This is a documented scoped feature comparison, not a blind scene-recognition rating or an official human acceptance. The synthetic work order has a complete physical binary outcome: acceptable when all named rubbish disposal, stain, physical dust-vacuum and requested-finishing goals remain satisfied at submit; otherwise rejected. The game can give partial rewards and has additional ordinary kitchen/whole-commission jobs, so its full win/score structure is not identical. The unchanged physical losing test selects the alternative color, and the shortcut does not use a qualified tool.

These source-game observations apply equally to the three distinct native models: Franka Panda, KUKA LBR iiwa 14 R820 and UFACTORY xArm 6. Scoring scene objects, seeds, physical material model and tested decision are common; robot-specific mount, native motion and disclosed uniform model clock factor differ. This full-length augmented variant demonstrates three independent non-grasp/place action kinds: compliant wiping/application, suction-powered dust removal, and physical submit press. It retains all four official conditions per model/seed.
