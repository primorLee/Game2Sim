# Five objects on a study desk

## Rules

[Witch Beam's game page](https://www.unpackinggame.com/) describes putting possessions away without a scored timer and relaxing placement restrictions. A [developer update](https://witchbeam.com.au/2022/02/18/new-update-five-new-languages/) discusses validation. The table identifies the task-specific mapping. No room dimensions or native point values were measured.

| Event | Source mechanic | Rule used here and purpose |
| --- | --- | --- |
| Uncover the carton | Opening a moving box | Require a finger force above 0.15 N and at least 158 mm slide travel. The lid starts closed. A high pass cannot open it. |
| Lift | Pick an item out | Both fingers must touch the same body above 100 mm. This prevents nudging a piece directly onto a marked area. |
| Find space | Valid placement | The horizontal AABB must lie entirely on the mat and in one unique unoccupied outline. The dimensions are benchmark choices in [layout.py](env/layout.py). |
| Release | Put the item down | Require a supporting tabletop force over 0.01 N, no robot contact, speed below 0.025 m/s and angular speed below 0.16 rad/s for 36 ticks at 240 Hz. This excludes flyovers. |
| Disturb an item | The player can correct a placement | A lost predicate revokes credit immediately. Objects can be placed again. |
| Relax fit | Inspired by placement assistance | With `fit` off, stable released items on the mat can count outside their outlines. Grasp and opening remain required. |
| Hover | Diagnostic only | With `release` off, an outline can count when the item is still held. Emit `credit_while_held`. This event is prohibited in normal play. |

## Kept, changed, left out

This keeps unpacking and correctable placement. A fixed 175 × 694 mm mat replaces a room's semantic rules with a geometry problem. A narrow box with a captive lid, thick covers and a vertical grasp are original choices suited to the gripper. No story events, characters, room transitions, game artwork or commercial level layouts are included.

## Scoring, start, and end

The game has no numeric score here. `source_score` reports room completion as 0 or 1. Benchmark progress gives 20 points per currently accepted item. The clock starts after settling. The episode succeeds with five valid objects after opening, or ends incomplete if submitted early. The 80 s administrative cap is a simulator guard, with no speed reward.

`reserve` enumerates footprint assignments before picking. `first_free` takes the nearest available outline, then tries the same placements with `fit` disabled in the control. `hover_last` holds the journal over the final outline. `nothing` waits. See [paired outcomes](results/trials.csv). None of these runs measures play in the commercial game.
