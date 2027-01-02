# Soupception in the Gourmet Chef kitchen

A cook makes soup and then cooks a new batch containing the first can. Two independent ordinary batches would miss the achievement. The decision is when to supply the second dose of water.

## Rules

The [Steam achievement list](https://steamcommunity.com/achievements/448280) specifies the nested recipe. The [Steam walkthrough](https://steamcommunity.com/sharedfiles/filedetails/?id=1424715695) describes filling, heating, adding ingredients, refilling and using the can. The walkthrough treats a second ingredient as a possible aid. Here the recovered can also works by itself. The standard path includes corn to exercise the longer recipe.

| Trigger | Effect | Game evidence | Simulation and rationale |
|---|---|---|---|
| Select pot mode | Enable filling and cooking | The walkthrough calls for switching the stove to a pot | A 64 mm passive selector needs 55 mm of travel and 30 ms of simultaneous finger contacts. This models the appliance mode, without swapping the vessel mesh. |
| Turn up the burner | Enable cooking | The walkthrough calls for high heat | A 1.24 rad control needs at least 1.04 rad and 30 ms of both fingers on the crank. Leaving a stop deactivates its control. Heating and filling can occur in either order before cooking. |
| Fill a pot | Water becomes available | The walkthrough requires water and heat | One metered dose fills the pot. Tipping a second dose into a full pot stores no additional water. This capacity is our choice to test planning across two cooks. |
| Press the tap | Fill the pitcher | Robot adaptation of the sink tap | Finger contact with over 6 mm travel for 30 ms. The spring must rise below 2 mm depression before another press. |
| Pour the dose | Transfer water to the pot | A container carries water in the walkthrough | Both jaws must stay on the handle for 30 ms with slide travel above 122 mm and pitcher tilt above 1.40 rad. Moving the spring tap alone cannot fill the pot. The rack couples translation to rotation. On release, seven equal parcels leave points along the lower lip with the measured slide and angular velocity. Gravity carries them to the rim plane. At least six must cross the inner disk with 2 mm clearance. A missed dose empties the pitcher without a fill mark. |
| Release the recipe ingredients inside | Start cooking with water present | The walkthrough suggests another ingredient if the can alone does not cook | Two foods for batch one. For batch two, the retrieved can suffices by itself. Each needs a supported base within 82 mm of the centre, within 2 mm of the floor height, free of both fingers for 150 ms. The limits allow for the footprint and exclude items on the rim. |
| Maintain a recipe for 1.2 s | Replace its contents with a can | The recipe yields a can | Our interval lets the arm retract. A changed ingredient set restarts the timer. Turning heat off also resets the timer. |
| Cooking finishes | Empty the water supply | The walkthrough refills for the next batch | The binary reservoir is our abstraction of the refill step. Disabling `consume_water` retains the dose and changes nothing else. |
| First can removed and reused | Second recipe can earn the achievement | Steam achievement and walkthrough | The first can must move more than 131 mm horizontally from the pot centre with its base at or above counter level (1 mm tolerance) and be returned as an ingredient. The optional staging mark requires 15 consecutive 100 Hz samples of released upright base contact on the plate. The centre must leave room for the full base diagonal radius, the base height error must be below 1 mm and the vertical dot product must exceed 0.995. |

## Kept, changed, left out

| In the Gourmet Chef achievement | In this kitchen | Result |
|---|---|---|
| Select the pot on the stove | Slide the selector into pot mode on a fixed appliance | Changed |
| Draw water at the sink | Press the spring tap above the pitcher | Changed |
| Carry the water in a vessel and pour | Carry and tip the pitcher along a constrained path | Changed |
| Turn up the burner | Rotate the burner crank to enable heat | Kept |
| Add ingredients | Release two supported food pieces inside the pot | Kept |
| Heat ingredients in water | Dwell for 1.2 seconds with heat and water | Kept |
| Receive soup in a can | The first recipe yields a red can | Kept |
| Take the soup out of the pot | The arm removes and temporarily stages the can | Kept |
| Fill again before making more soup | A one-dose reservoir must be replenished | Kept |
| Choose from the kitchen inventory | Three rigid toy foods replace the full selection | Changed |
| Reuse the first soup as an ingredient | Return that particular free body | Kept |
| Optionally add another ingredient | Add corn or cook with the recovered can alone | Kept |
| Unlock Soupception | A second can containing the first completes the trial | Kept |

This is a free-play achievement, independent of the restaurant's other orders. The game achievement is binary. The staging bonus and the water capacity are benchmark choices.

The food pieces are rigid play-kitchen replicas. Water levels, streams, rising bubbles and steam are rendered from the measured state. The guided pitcher has a passive slide and pivot. Its water has no simulated mass or free-surface dynamics. Liquid is never grasped. At the recipe event only, `env/physics.py::transform` parks consumed items below the counter and brings out a can. All five bodies already exist at reset. No tool or ingredient is fixed to a jaw.

## Scoring, start, and end

The achievement is binary. `source_score` is 1 for a nested recipe and 0 otherwise. Ten separate marks give 10 benchmark points each. They are initial fill, tomato, mushroom and corn deposited separately, first cook, can removal, can on the plate, refill, first can returned, and nested cook. Each mark counts only once. Both the water-retention control and the optional can-only recipe finish with nine marks, for different reasons. The first has no refill mark and the second omits corn.

The kitchen starts in griddle mode with the heat off and a dry pot with three loose foods and an empty plate. Seeds permute the foods and jitter each location and the staging plate by up to 11 mm per axis. Cooking the first can again, with or without corn, completes the trial. Returning control without a nested recipe is a failed attempt, including a dry pot. A separate simulator watchdog marks a timeout at 180 seconds. The original game has no such deadline for this achievement.

## What the player cannot do

The task ends on `part_lost` if an active part falls more than 50 mm below the counter. A held first can suspended 45–200 mm above the pot floor at handoff, with another ingredient present for at least 1.2 s, is recorded as `hover_only`. A can above the pot cannot count as a released ingredient. Disabling `containment` for diagnosis accepts this suspended can, distinguishing the detector from an ineffective shortcut.

## Plans

| Plan | When the water is dispensed | Can handling | Prediction |
|---|---|---|---|
| win | One fill per batch | Return the can to the pot | Nested soup |
| lose | Both before batch one | Identical transfers | Second batch dry |
| lose with consumption disabled | Both before batch one | Identical transfers | Nested soup |
| shortcut | One fill per batch | Hold the can above the pot | No second cook |
| can_only | One fill per batch | Return only the recovered can | Nested soup without corn |

No original gameplay was recorded in this contribution. The volume cap, timing, geometry, staging mark and tolerances are benchmark choices. The comparison establishes the effect of the proposed water-state model.

## Robot variants

All three folders use the same seeds, physical task layout, rule timers, success thresholds and simulator clock (time factor 1.0). Policy computation pauses that clock. A model can take longer to reach a waypoint. The minimum commanded duration is the larger of the scripted duration and the largest absolute joint displacement times 2.25 s/rad. Gen3 also allows at least 3.8 s per metre of tool travel. The seven-axis arm uses the Menagerie force bounds of 105 Nm on the first four axes and 52 Nm on the remaining three. Continuous joints use a ±4π software window. The joint gains are tuned for position tracking. The controller lengthens large joint moves and Cartesian transfers. The flange carries the Panda parallel hand.
