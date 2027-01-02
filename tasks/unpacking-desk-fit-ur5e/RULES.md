# Unpacking · Universal Robots UR5e

## Rules

Sources: [Unpacking](https://www.unpackinggame.com/) and [Witch Beam placement assistance](https://witchbeam.com.au/2022/02/18/new-update-five-new-languages/). The room and fixture are original. The sources describe the activity, not the exact layout. All geometry, thresholds and scoring conversions below are benchmark choices unless identified as recipe data.

The objects have nominal widths of 38, 56, 35, 50 and 43 mm. The bay widths are 60, 44, 39, 54 and 46 mm. Length also matters. Items are rigid school supplies, including a closed thick folder. The five outlines mark nominal fit, not hard partitions.

| Evidence | Test and purpose |
|---|---|
| Cover | Finger contact while the shutter travels over 75 mm. The panel initially obstructs a top grasp. |
| Handle | Both jaws on the handle near its start (under 13 mm travel) and again past 43 mm. A single poke is insufficient. |
| Button | Finger contact above 0.005 N with travel over 6 mm. Re-arm under 2 mm, so holding is one stroke. |
| Lift | Require the two jaws on the same dynamic object above 103 mm after the interlocks. A tabletop shove is insufficient. |
| Seat | Body centre within 6 mm per horizontal axis and 2 mm of the nominal height, upright cosine above 0.992, translation components below 0.018 m/s and angular components below 0.15 rad/s. Require direct surface support, no other body contact, and eight 50 Hz samples. This excludes flyovers and drops still in motion. |
| Loss | Losing a seat revokes its live credit. An accepted furnace feed cannot be spent twice. |

Depress the carton release, slide the cover away by pushing and pull the captive organizer handle. The red release must be pressed before the shutter opens. A spring button or sliding handle can move without earning credit. Sensors use measured geometry and contact, never the plan name. No attachment constraint carries a prop.

## Kept, changed, left out

One ordinary round reduced to the proposed part. Counts in order: 6, 5, 3.

| Element | Treatment |
|---|---|
| Moving carton | Kept |
| A room with a desk | Kept |
| Personal possessions | Kept |
| Unpacking one by one | Kept |
| Validity matters | Kept |
| No game clock | Kept |
| One desk instead of a house | Changed |
| Rigid thick props | Changed |
| Five footprint classes | Changed |
| Mechanical cover and organizer | Changed |
| Count shown instead of a room highlight | Changed |
| Narrative progression | Left out |
| Other rooms | Left out |
| Free decoration | Left out |

## Scoring, start, and end

Unpack the memo pad, folder, pencil tin, sketchbook and journal. Save the wide outline for the folder. Start with a closed guard, no completed stages, free objects on the table and the tool above the cell. The visible count is the number of valid possessions out of five. Each gives 20 benchmark points. It can decrease. There is no game deadline. Removing fit permits a wrong outline but still requires a released and settled item. Fit compares nominal footprint classes against the bay size, with a separate centre tolerance. It is not a pixel-overlap test. The plan `reserve` competes with `first_free` under the same seed. Only `fit` is removed in the diagnostic. The shortcut hovers with the journal instead of putting it down. Explicit submission without meeting the goal ends incomplete. An administrative limit of 160 s catches stalled trials. Time factor across arms is 1.0. The video speed label changes playback only.
