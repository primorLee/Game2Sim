# Evidence index · A chest and an anvil

The table below links the ten review questions to the submitted evidence. [Rule coverage](RULES.md#kept-changed-left-out) and [controls](NOTES.md) document assumptions separately.

**Robots.** Hello Robot Stretch 3 (wheeled), Franka Emika Panda and UFACTORY xArm7 (fixed arms), each with a two-finger gripper. All three ran 80 trials apiece. See the [table](results/trials.csv), including the 16 additional wins. A win has five successful recipes, a loaded pull, three pushes and two presses, in addition to 17 material transfers. Stretch also drives.

**What works.** A mixed Chest works as intended. Choosing it can make the second item impossible. The rule-off and shortcut controls test that the failure is about materials and that moving one bar again cannot stand in for another bar.

**What to improve.** In [the hand view](evidence/wrist.jpg) the target is clear but little of the destination is visible. Use the overview to plan the route. The light-colored arm shells have less visible joint and surface detail than the worktop in [these working views](https://github.com/ZSHYC/Game2Sim/tree/b204aa4688b53101e7a3ddecb6d06a849623a7c1/movies/xarm7-win/grips.jpg). The three-dimensional task compresses an inventory operation into a dedicated physical station.

| Question | Evidence |
|---|---|
| 1. Recognizable? | The identifying details are Fe and Pb, three-piece ore lots and two wood bundles of four. Compare [stock](evidence/stock.jpg) and [finished goods](evidence/finished.jpg). There is no named stage. |
| 2. Complete? | The [complete Stretch run](https://raw.githubusercontent.com/ZSHYC/Game2Sim/b204aa4688b53101e7a3ddecb6d06a849623a7c1/movies/stretch-win/film.mp4) begins with a shut drawer, commits both recipes and ends with both products delivered at 223.95 s. This is one full crafting order in a sandbox. |
| 3. Essential parts? | [Coverage list](RULES.md#kept-changed-left-out) includes both stations, ingredients, alternatives, consumption, collection and rejection. Inventory navigation and mining are outside this activity. |
| 4. Physical work? | [Plan](policies/plans.py#L8), [detector](env/detect.py#L129), [transport evidence](results/traces/win-0-0.jsonl) and [every grasp](https://github.com/ZSHYC/Game2Sim/tree/b204aa4688b53101e7a3ddecb6d06a849623a7c1/movies/stretch-win/grips.jpg). The cap and drawer strokes require finger contact. Only recipe conversion replaces an object. |
| 5. Correct counting? | The [win](https://raw.githubusercontent.com/ZSHYC/Game2Sim/b204aa4688b53101e7a3ddecb6d06a849623a7c1/movies/stretch-win/film.mp4) reaches five crafts at 214.4 s. The [loss](https://raw.githubusercontent.com/ZSHYC/Game2Sim/b204aa4688b53101e7a3ddecb6d06a849623a7c1/movies/stretch-lose/film.mp4) stays at four when the mixed anvil is refused at 214.4 s. [Recipe ledger](env/rules.py#L86). The second meter is a benchmark. There is no native numerical reward for this crafting activity. |
| 6. Materials? | Wood grain, hammered surfaces, rock, copper, stamped bars and fired pottery in [the close view](evidence/stock.jpg). [Provenance](ASSETS.md). |
| 7. Lighting? | The [wide view](evidence/scene.jpg) shows a warm hearth, lanterns and cool exterior light. The hand and materials stay readable in [the win samples](https://github.com/ZSHYC/Game2Sim/tree/b204aa4688b53101e7a3ddecb6d06a849623a7c1/movies/stretch-win/sheet.jpg). Flames are an animated emissive effect. |
| 8. Shapes? | The ore charges have distinct fractured outlines and the [products](evidence/finished.jpg) have fittings and separate profiles. Stock is intentionally grasp-sized. |
| 9. Surroundings? | The [workshop](evidence/scene.jpg) includes a masonry flue, storage, mine walls, tools, lamps and a forest beyond the opening. |
| 10. Same view? | [Camera code](env/pipeline/camera.py#L233), [live comparison](results/cameras.json), [wrist](evidence/wrist.jpg) and [decoded film check](results/screen-win.json). The inspection angle changes. The inset stays tied to the physical wrist. |

**Other faults checked.** Randomization changes which material is in each location. [Starts](results/layouts.csv) cover 160 layouts. A carry uses two-sided contact with no weld. The handles and products are rigid. No soft food, loose rope or cloth is manipulated. The visible counts and the public observations use the same data. The [archive](https://github.com/ZSHYC/Game2Sim/tree/b204aa4688b53101e7a3ddecb6d06a849623a7c1/recordings/stretch) contains state, contacts and controls in addition to the event logs. See [the evidence contract](PIPELINE.md#evidence-contract).

**Scope and limits.** No extra items missing from the coverage list were found for this order. The game rules were checked against the linked recipe tables. No new original-game playthrough, learned controller, independent human review or hardware run is claimed.
