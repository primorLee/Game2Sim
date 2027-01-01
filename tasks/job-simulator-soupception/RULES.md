# Soupception in the Gourmet Chef kitchen

A cook makes soup and then cooks a new batch containing the first can. Two independent ordinary batches would miss the achievement. The decision is when to supply the second dose of water.

## Rules

The [Steam achievement list](https://steamcommunity.com/achievements/448280) specifies the nested recipe. The [Steam walkthrough](https://steamcommunity.com/sharedfiles/filedetails/?id=1424715695) and [trophy guide](https://www.playstationtrophies.org/game/job-simulator-na/trophy/156346-soupception.html) describe filling, heating, adding ingredients, refilling and using the can. The guides vary on whether a second ingredient is always necessary. The benchmark consistently requires it.

| Trigger | Effect | Game evidence | Simulation and rationale |
|---|---|---|---|
| Fill a heated pot | Water becomes available | Both guides describe heating water before cooking | One metered dose fills the pot. Pressing again while full stores no additional dose. This capacity is our choice to test planning across two cooks. |
| Press the tap | Dispense once | Robot adaptation of carrying water from the sink | Finger contact with over 6 mm travel for 30 ms. The spring must rise below 2 mm depression before another press. |
| Release two items inside | Start cooking with water present | The trophy guide uses a pair of foods, then the can and another food | A supported base within 82 mm of the centre, within 2 mm of the floor height, free of both fingers for 150 ms. The limits allow for the footprint and exclude items on the rim. |
| Maintain a recipe for 1.2 s | Replace its contents with a can | Guides describe a cooked can | Our interval lets the arm retract. A changed ingredient set restarts the timer. The burner stays hot. |
| Cooking finishes | Empty the water supply | Both guides refill for the next batch | The binary reservoir is our abstraction of the refill step. Disabling `consume_water` retains the dose and changes nothing else. |
| First can removed and reused | Second recipe can earn the achievement | Steam achievement and both guides | The first can must move more than 131 mm horizontally from the pot centre with its base at or above counter level (1 mm tolerance) and be returned as an ingredient. A plate earns a progress mark but is optional for completion. |

## Kept, changed, left out

| Mechanic | Treatment | Reason |
|---|---|---|
| A cooked can becomes an ingredient | Kept | Identity survives transfer, so two fresh meals cannot substitute. |
| Pot filling | Changed | A spring-loaded pot filler replaces a trip to the sink. Fill state and bubbles are drawn from the recipe state. There are no fluid forces. |
| Creation and consumption | Rule event | The five free bodies exist from reset. A cook parks the consumed ingredients on an inaccessible shelf underneath the work area and releases the resulting can at the centre of the pot. Only this recipe event swaps poses. All other transfers use contact. |
| Other appliances, orders and customers | Left out | The burner is already on. No other characters or score systems participate. |

## Scoring, start, and end

The achievement is binary. `source_score` is 1 for a nested recipe and 0 otherwise. Ten separate marks give 10 benchmark points each. They are initial fill, tomato, mushroom and corn deposited separately, first cook, can removal, can on the plate, refill, first can returned, and nested cook. Each mark counts only once. The control retaining water needs no refill and can therefore finish with 90 points.

The kitchen starts dry with three loose foods and an empty plate. Seeds permute the foods and jitter each location and the staging plate by up to 11 mm per axis. Cooking the first can again with another food completes the trial. Returning control without a nested recipe is a failed attempt, including a dry pot. A separate simulator watchdog marks a timeout at 180 seconds. The original game has no such deadline for this achievement.

## What the player cannot do

The task ends on `part_lost` if an active part falls more than 50 mm below the counter. A held first can suspended 45–200 mm above the pot floor at handoff, with another ingredient present for at least 1.2 s, is recorded as `hover_only`. A can above the pot cannot count as a released ingredient. Disabling `containment` for diagnosis accepts this suspended can, distinguishing the detector from an ineffective shortcut.

## Plans

| Plan | When the water is dispensed | Can handling | Prediction |
|---|---|---|---|
| win | One fill per batch | Return the can to the pot | Nested soup |
| lose | Both before batch one | Identical transfers | Second batch dry |
| lose with consumption disabled | Both before batch one | Identical transfers | Nested soup |
| shortcut | One fill per batch | Hold the can above the pot | No second cook |

No original gameplay was recorded in this contribution. The volume cap, timing, geometry, staging mark and tolerances are benchmark choices. The comparison establishes the effect of the proposed water-state model.
