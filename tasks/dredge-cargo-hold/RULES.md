# Rules

Task: **DREDGE** — pack six oddly shaped catch items flat into a 6x2 trawler cargo hold and press the brass hatch latch.

## Sources

- [DREDGE Wiki — Cargo](https://dredge.wiki.gg/wiki/Cargo): starter trawler uses a grid cargo hold where gear and catch occupy multi-cell rectangles (such as `2x2`, `3x1`, `2x1`, `1x1`) and must fit inside the hold without overlapping.
- [DREDGE on Steam](https://store.steampowered.com/app/1562430/DREDGE/): commercial game overview (Black Salt Games, 2023).

No commercial game code, meshes, or textures are used.

## Kept, changed, left out

- **Kept:** multi-cell rectangular item shapes (`2x2`, `3x1`, `2x1`, `1x1`), non-overlapping single-layer packing inside the trawler cargo hold, and packing order determining whether all pieces fit.
- **Changed:** `6x2` single-layer hold (`cell_m = 0.15 m`) instead of the game's `5x3` starter grid so Stretch 3 reaches both rows cleanly; physical top handle cleats on each piece; spring-loaded brass hatch latch (`12 mm` press); `120.0 s` time limit measured from dev seeds `16-23`.
- **Left out:** item rotation, hull upgrades, wave roll, sanity/night timers, fish spoilage, and selling at the fishmonger.

## Numbers

| Name | In the game | Here | Unit | Origin |
|---|---|---|---|---|
| `hold_cols` | 5 | 6 | cells | own choice, 6x2 single-layer hold fits `2x2 + 3x1 + 2x1 + 3x(1x1) = 12` cells tightly |
| `hold_rows` | 3 | 2 | cells | own choice, two-row hold lets Stretch 3 reach south and north rows cleanly |
| `cell_m` | — | 0.15 | m | own choice, sized to fit multi-part maritime crates and Stretch 3 gripper clearance |
| `latch_press_m` | — | 0.012 | m | own choice, downward spring travel on the brass hatch latch |
| `flat_z_tol_m` | — | 0.018 | m | own choice, items resting >18 mm above flat deck height count as stacked over rim |
| `settle_s` | — | 0.20 | s | own choice, settling dwell after releasing an item in the cargo hold |
| `time_limit` | — | 120.0 | s | measured from dev seeds `16-23` (`1.5x` slowest win `79.12 s` = `118.68 s`, rounded up) |

## Items and footprints

All six items share a `40 mm` base collision height (`hz = 0.020 m`) plus a narrow top handle cleat (`+0.020..+0.064 m`) for Stretch 3 overhead clearance.

| Item | Grid footprint | Base size (m) | Mass (kg) |
|---|---|---|---|
| `crab_pot` | `2x2` | `0.224 x 0.224 x 0.040` | `0.28` |
| `barracuda` | `3x1` | `0.360 x 0.092 x 0.040` | `0.22` |
| `cod` | `2x1` | `0.224 x 0.092 x 0.040` | `0.18` |
| `tackle_box` | `1x1` | `0.092 x 0.092 x 0.040` | `0.16` |
| `bait_bucket` | `1x1` | `0.092 x 0.092 x 0.040` | `0.15` |
| `specimen_jar` | `1x1` | `0.092 x 0.092 x 0.040` | `0.14` |

## Rules enforced in `env/rules.py`

1. **`single_layer_hold`** *(tested rule)*: every catch item inside the 6x2 trawler cargo hold must rest flat on the deck floor (`z - HOLD_Z - hz <= 0.018 m`) without stacking over the rim. Pressing the latch with any stacked item ends the trial with `cargo_stacked_over_rim` (score `<= 6`, `completed=False`).
2. **`all_catch_required`** *(shortcut guard)*: all six dock catch items must be packed inside the cargo hold before latching the hatch. Pressing the latch early ends the trial with `incomplete_cargo_latched` (prohibited event, `completed=False`).

## Scoring, start, and end

- **Start:** six catch items sit shuffled along the south dock table; the `6x2` cargo hold starts empty with random X/Y grid mirroring (`flip_x`, `flip_y`), jittered slot centers, jittered east brass hatch latch, and jittered Stretch 3 start pose.
- **Score:** source score is `0..7` (`+1` per unique item packed inside the hold, `+1` for valid `hatch_latched`). Benchmark score is `100.0 * score / 7.0`, rounded to 2 decimals. 7 sub-goals per winning trial; 4 action kinds (`drive`, `grasp`, `place`, `press_latch`).
- **End:** pressing the brass hatch latch ends the trial as `hatch_latched` (`completed=True`, if all 6 items are packed flat or relevant rules are disabled), `incomplete_cargo_latched` (prohibited, `completed=False`), or `cargo_stacked_over_rim` (`completed=False`). Reaching `120.0 s` ends the trial as `time_limit_expired` (`timed_out=True`).

| Plan | Behavior | Outcome | Prohibited |
|---|---|---|---|
| Win (`pack_large_first`) | Packs `crab_pot`, `barracuda`, `cod`, then the three `1x1` items into tiled bays and presses the hatch latch | Completed (`hatch_latched`, score `7`) | 0 |
| Lose (`pack_small_first`) | Same skills, places `1x1` items first into awkward bays so the `2x2` `crab_pot` lands stacked dead-center on top | Rejected (`cargo_stacked_over_rim`, score `6`) | 0 |
| Shortcut (`latch_empty_hold`) | Skips loading all six catch items and presses the brass hatch latch directly | Rejected (`incomplete_cargo_latched`, score `0`) | 1 |

## Not found, or sources disagree

DREDGE defines grid inventory dimensions (`5x3` starter cargo, upgraded later) and item shapes, but not physical dimensions in meters, spring latch forces, or loading time limits. Grid dimensions (`6x2`), `cell_m = 0.15 m`, `flat_z_tol_m = 0.018 m`, `latch_press_m = 0.012 m`, and `settle_s = 0.20 s` are own choices; `time_limit = 120.0 s` is measured from dev seeds `16-23`. No live comparison was run against the commercial game.
