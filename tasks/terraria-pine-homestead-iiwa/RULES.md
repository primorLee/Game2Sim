# Rules

## Kept, changed, left out

[In-game housing query before and after removing the workbench](https://github.com/primorLee/Game2Sim/issues/121)

| Treatment | Element | How it works here |
|---|---|---|
| Kept | Background wall | Four courses cover the back |
| Kept | Chair | A seat is required |
| Kept | Flat surface | The workbench fulfills the table role |
| Kept | Entrance | The room needs a door |
| Kept | Lighting | A functional light is required |
| Changed | Building | A free wheeled arm carries prefabricated courses |
| Changed | Room enclosure | An open-front model has a fixed floor plan |
| Changed | Crafting | A physical bench push unlocks later operations |
| Changed | Resources | Part lifts debit a fixed local stock budget |
| Changed | Inspection | A scripted check validates physical supports and placement |
| Left out | NPC occupancy | The trial ends at inspection |
| Left out | Gathering | Timber is ready at reset |
| Left out | Enemies and time of day | There is a local 490-second timeout |

The housing idea comes from Terraria. A single enclosed room needs a back wall, light, entry, chair and flat surface. A workbench can serve two purposes. This adaptation uses an exposed front so the inside is visible. The part dimensions, wood prices, start budget, physical validation and timing are local benchmark definitions. The door is a miniature insert. There is no tree chopping, character simulation, NPC check, inventory crafting UI, day cycle or enemy.

## Scoring, start, and end

Start with 57 wood and one gel. A part costs wood only on the first confirmed two-pad lift above its rack. The floor costs 10, back wall 8, side courses 8, roof 10, bench 10, chair 4, door 6 and torch 1. These sum to 57. One additional table costs 8. With the wood rule off the same extra-table plan may incur debt. The shortcut immediately requests inspection.

Transport twenty timbers separately over the 1.10 m lane. The other four required items are picked from the local fixtures. Rear and furniture operations require the bench push. Settlement requires support for 120 ms without a finger contact, less than 10 mm horizontal and 4 mm vertical error, low speed and near-upright alignment. A displaced part loses credit. The torch striker needs more than 2.8 mm travel with a finger contact.

Inspection awards 1 for all 24 required installations plus push and ignition. Other outcomes score 0. The benchmark score counts every installed part including the optional table. A failed budget check, missing workbench, failed inspection or 490 s timeout ends the attempt. Seed changes permute furniture. Rule-off controls and shortcut runs use the same starts.

Seeds 0–15 cover sixteen distinct stock layouts. The independent Replay probe `nothing` leaves the gripper and base at their reset targets and lets physics advance to timeout. It cannot trigger inspection or earn credit.
