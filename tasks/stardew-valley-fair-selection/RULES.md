# Rules

The [Stardew Valley Fair](https://stardewvalleywiki.com/Stardew_Valley_Fair#Grange_Display) table and [an independent formula summary](https://teemo.dev/game-design/stardew-valley/systems/core-formulas-and-constants-reference/) describe the scoring of the 1.6-era display. Sources checked on 1 January 2027. There has been no comparison with a game executable.

## Kept, changed, left out

|Event or quantity|Source|Here|Reason|
|---|---|---|---|
|Start judging|Ask for judging after arranging goods|Press the spring-loaded bell|Physical equivalent at a single stall|
|Place or remove|Up to 9 entries, 2n − 9 quantity points|Same, recompute from current occupants|A historical visit cannot fill an empty slot|
|Normal-quality item|1 point plus one for each sell threshold reached at 20, 90, 200, 300 and 400 g|Same|Exclude quality modifiers and professions to isolate category choice|
|Diversity|5 per represented category, up to 30|Same|Test repetition within one category|
|Judge|14 base points and at least 90 total for first place|Same|Source score is the display score|
|Other festival activities, professions, growing, prizes|Outside judging|Omitted|No effect on the comparison once stock is fixed|
|Time|No judging race|150 simulated seconds maximum, own choice|Bound stalled scripts|

## Scoring, start, and end

Each layout starts with an empty display and twelve goods. The stock is an experimental choice. In this section g denotes gold, the game currency. Normal [starfruit](https://stardewvalleywiki.com/Starfruit) and [melon](https://stardewvalleywiki.com/Melon) jelly and [pumpkin](https://stardewvalleywiki.com/Pumpkin) pickles sell for 1550, 550 and 690 g respectively. [Preserves](https://stardewvalleywiki.com/Preserves_Jar) double the raw price and add 50. All nine jars are artisan goods. The raw pumpkin (320 g), melon (250 g) and [milk](https://stardewvalleywiki.com/Milk) (125 g) represent vegetable, fruit and animal categories. A repeated product is legal when it is a different unit. One unit cannot occupy two slots. A bell press terminates judging even when the board is incomplete. A timeout awards no judged score.

## Causal checks

The comparison changes only the objective for choosing nine indices. Nine preserves give 14 + 9 + 54 + 5 = 82. Six preserves, pumpkin, melon and milk give 14 + 9 + 48 + 20 = 91. Of 220 nine-unit subsets, 84 meet the goal. The best score omitting any one of the last three goods is 89. These counts are independent of the jar mix because each jar is worth six item points.

Disabling `distinct_categories` only for the counterfactual grants a bonus to each item up to the same cap. Nine jars then get 14 + 9 + 54 + 30 = 107. The shortcut moves one of the six jars between two wells. It leaves only eight objects, worth at most 83. `vacated_slot` records an attempt to submit a previously filled but now empty well. Moving an exhibit is legal. Crediting a missing one is prohibited. The deliberately faulty `current_occupancy` control can count visits in place of occupants, yielding 91.

## Physical events and design choices

All numbers below are our engineering choices. [Calibration](NOTES.md) gives the measurements behind the scale. The three jar types weigh 110 g each. The pumpkin, melon and milk samples weigh 85, 90 and 120 g. Each body is 44 × 44 × 64 mm. The nine centres have 96 mm pitch on a 25 mm high tray. The bell cap starts 77 mm above the table.

- **Grasp and lift.** Finger contacts must be bilateral for 30 ms. The lift marker needs a centre above 135 mm. Losing bilateral contact for 20 ms ends the grasp. These are diagnostics. No joint attaches an item to the hand.
- **Placement.** Require bed support, no arm contact, centre within 19 mm on each axis of the well and height within 2.5 mm of the expected resting centre. The vertical cosine must exceed 0.985, translational speed stay below 14 mm/s and angular speed below 0.35 rad/s. All conditions must hold for 100 ms. One invalid sample cancels occupancy. Each item occupies at most one well.
- **Press.** The physical switch has 10 mm travel, a 520 N/m spring and 6 N·s/m damping. At 100 Hz, two successive samples must show at least 6 mm travel with finger contact. The release debounce is 20 ms. A hover or a falling item cannot press for credit.
- **End.** Falling below −60 mm terminates the trial (`fell_off_counter`) to prevent recovery from outside the workstation. There is no extra benchmark reward. The 150 s watchdog is well beyond the scripted completion time and separates an idle policy from a submitted loss. No source deadline was scaled.
