# Iron workshop rules

## Rules

| Event | Original rule and source | Simulation | Reason |
| --- | --- | --- | --- |
| Feed | [Iron plate](https://wiki.factorio.com/Iron_plate) takes one ore and 3.2 s at base speed | One lifted lump becomes one plate after 768 physics ticks | Keep the recipe. Model a powered furnace with an input cradle. |
| Cut | [Iron gear wheel](https://wiki.factorio.com/Iron_gear_wheel) costs two plates and 0.5 s | A press reserves two plates and issues one gear 120 ticks later | Keep the cost and base duration. |
| Assemble | [Transport belt](https://wiki.factorio.com/Transport_belt) uses one gear and one plate for two belts in 0.5 s | A press spends those parts and issues two rigid sections after 120 ticks | Preserve the competing use of plate stock. |
| Accept input | Own choice | Both pads contact a piece above 100 mm, followed by 36 consecutive released, stable, supported ticks within 16 mm of the intake centre | Exclude brushes and flyovers. |
| Register a switch | Own choice | Finger force above 0.25 N, travel at least 3 mm and one request per stroke | Exclude repeated requests from holding down a key. |
| Accept output | Own choice | Both sections have tray forces above 0.01 N and each velocity component below 0.01 m/s for 36 consecutive ticks | Count delivered pieces rather than a transient crossing. |

## Kept, changed, left out

The ingredient counts, base processing times and two-piece output are retained. Timing runs on a 240 Hz clock. The powered machine starts with no processed inventory. The original interfaces become a cradle and two tactile switches. The bench has four ore pieces so a second gear is affordable. The isolated batch has no replenishment, mining, fuel handling, combat, map or research. Auxiliary machinery and the room have no separate control policy.

## Scoring, start, and end

The visible production count (`source_score`) is the number of belts issued. There is no claim of a native percentage score. Benchmark progress is 100 times (completed smelts + first gear stage + supported pair) / 6. A gear spent on final assembly still counts once belts have been issued. A valid pair ends the trial even if a player used only three inputs. A submission without a pair, a duplicate input or lost stock fails. The 60 s administrative cap catches stalled policies. It is outside the recipe.

`reserve` requests one gear and then the belt. `all_gears` requests two gears before assembly. The `plate_cost` diagnostic removes only the last plate requirement. `miss_assembly` stops 26 mm above the assembly key. Only the separate `press` diagnostic allows a close hover at that key. `assembly_without_press` and `duplicate_feed` are prohibited in normal play. `nothing` only waits. See [paired trials](results/trials.csv) for the outcomes. These scripts were tested in this task only.
