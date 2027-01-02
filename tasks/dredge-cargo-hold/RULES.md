# Rules

Task: **DREDGE** — pack six oddly shaped catch items flat into a 6x2 trawler cargo hold and press the brass hatch latch.

## Sources

- [DREDGE Wiki — Cargo](https://dredge.wiki.gg/wiki/Cargo): starter trawler uses a grid cargo hold where gear and catch occupy multi-cell rectangles (such as `2x2`, `3x1`, `2x1`, `1x1`) and must fit inside the hold without overlapping.
- [DREDGE on Steam](https://store.steampowered.com/app/1562430/DREDGE/): commercial game overview (Black Salt Games, 2023).

No commercial game code, meshes, or textures are used.

## Kept, changed, left out

| Mechanic | Status | Notes |
|---|---|---|
| Multi-cell rectangular catch shapes (`2x2`, `3x1`, `2x1`, `1x1`) | Kept | Exact relative grid footprints from DREDGE Wiki |
| Non-overlapping single-layer packing inside the hold | Kept | Tested by `single_layer_hold` (`flat_z_tol_m = 0.018 m`) |
| Packing order determines whether all catch fits | Kept | `pack_large_first` fits flat; `pack_small_first` forces stacking |
| Physical hinged trawler hatch opened before packing and closed before latching | Kept | Real-gravity vaulted lid (`hatch_hinge`, `>= 70°` open, `<= 12°` closed) |
| `6x2` single-layer hold (`cell_m = 0.15 m`) instead of `5x3` | Changed | Lets all 3 robots reach south and north rows cleanly |
| Physical top handle cleats (`+0.020..+0.064 m`) and `200.0 s` deadline | Changed | Overhead gripper clearance; `200.0 s` calibrated on dev seeds `16-23` |
| Item rotation, hull upgrades, wave roll, sanity/night timers, fish spoilage | Left out | Outside the single harbor packing puzzle |

Counts: **4 kept, 2 changed, 1 left out**.

## Numbers

| Name | In the game | Here | Unit | Origin |
|---|---|---|---|---|
| `hold_cols` | 5 | 6 | cells | own choice, 6x2 single-layer hold fits `2x2 + 3x1 + 2x1 + 3x(1x1) = 12` cells tightly |
| `hold_rows` | 3 | 2 | cells | own choice, two-row hold lets all 3 robots reach south and north rows cleanly |
| `cell_m` | — | 0.15 | m | own choice, sized to fit multi-part maritime crates and gripper clearance |
| `hatch_open_deg` | — | 70.0 | deg | own choice, hinged cargo hatch angle confirming hold is open for packing |
| `hatch_closed_deg` | — | 12.0 | deg | own choice, hinged cargo hatch must be shut within 12 deg before latching |
| `latch_press_m` | — | 0.012 | m | own choice, downward spring travel on the brass hatch latch |
| `flat_z_tol_m` | — | 0.018 | m | own choice, items resting >18 mm above flat deck height count as stacked over rim |
| `settle_s` | — | 0.20 | s | own choice, settling dwell after releasing an item in the cargo hold |
| `time_limit` | — | 200.0 | s | measured from dev seeds `16-23` (`1.5x` slowest win `130.89 s` = `196.34 s`, rounded up) |

## Items and footprints

All six items share a `40 mm` base collision height (`hz = 0.020 m`) plus a narrow top handle cleat (`+0.020..+0.064 m`) for overhead clearance.

| Item | Grid footprint | Base size (m) | Mass (kg) |
|---|---|---|---|
| `crab_pot` | `2x2` | `0.224 x 0.224 x 0.040` | `0.28` |
| `barracuda` | `3x1` | `0.360 x 0.092 x 0.040` | `0.22` |
| `cod` | `2x1` | `0.224 x 0.092 x 0.040` | `0.18` |
| `tackle_box` | `1x1` | `0.092 x 0.092 x 0.040` | `0.16` |
| `bait_bucket` | `1x1` | `0.092 x 0.092 x 0.040` | `0.15` |
| `specimen_jar` | `1x1` | `0.092 x 0.092 x 0.040` | `0.14` |

## Rules enforced in `env/rules.py`

1. **`single_layer_hold`** *(tested rule)*: every catch item inside the 6x2 trawler cargo hold must rest flat on the deck floor (`z - HOLD_Z - hz <= 0.018 m`) without stacking over the rim. Pressing the latch with any stacked item ends the trial with `cargo_stacked_over_rim` (score `<= 7`, `completed=False`).
2. **`all_catch_required`** *(shortcut guard)*: all six dock catch items must be packed inside the cargo hold before latching the hatch. Pressing the latch early ends the trial with `incomplete_cargo_latched` (prohibited event, `completed=False`).
3. **Hatch closure guard:** pressing the latch with `hatch_hinge > 12°` ends the trial with `hatch_left_open` (`completed=False`).

## Scoring, start, and end

- **Start:** vaulted timber cargo hatch starts closed at `0.0°` over the empty `6x2` hold; six catch items sit shuffled along the south dock table; each seed mirrors X/Y (`flip_x`, `flip_y`) and jitters dock items, slot centers, latch position, and robot start pose.
- **Score:** source score is `0..8` (`+1` `hatch_opened`, `+1` per unique item packed inside the hold, `+1` for valid `hatch_latched`). Benchmark score is `100.0 * score / 8.0`, rounded to 2 decimals. 8 sub-goals per winning trial; 4 non-grasp/place action kinds (`drive`, `open_hatch`, `close_hatch`, `press_latch`).
- **End:** pressing the brass hatch latch ends the trial as `hatch_latched` (`completed=True`, if hatch `<= 12°`, all 6 items packed flat, or relevant rules disabled), `hatch_left_open` (`completed=False`), `incomplete_cargo_latched` (prohibited, `completed=False`), or `cargo_stacked_over_rim` (`completed=False`). Reaching `185.0 s` ends the trial as `time_limit_expired` (`timed_out=True`).

| Plan | Behavior | Outcome | Prohibited |
|---|---|---|---|
| Win (`pack_large_first`) | Opens hinged hatch, packs `crab_pot`, `barracuda`, `cod`, then three `1x1` items flat, closes hatch, presses latch | Completed (`hatch_latched`, score `8`) | 0 |
| Lose (`pack_small_first`) | Same skills, places `1x1` items first so the `2x2` `crab_pot` lands stacked dead-center on top; closes vaulted hatch (`6-8°`), presses latch | Rejected (`cargo_stacked_over_rim`, score `7`) | 0 |
| Shortcut (`latch_empty_hold`) | Skips opening/loading and presses the brass hatch latch directly | Rejected (`incomplete_cargo_latched`, score `0`) | 1 |

## Not found, or sources disagree

DREDGE defines grid inventory dimensions (`5x3` starter cargo, upgraded later) and item shapes, but not physical dimensions in meters, hatch hinge damping, spring latch forces, or loading time limits. Grid dimensions (`6x2`), `cell_m = 0.15 m`, `hatch_open_deg = 70.0°`, `hatch_closed_deg = 12.0°`, `flat_z_tol_m = 0.018 m`, `latch_press_m = 0.012 m`, and `settle_s = 0.20 s` are own choices; `time_limit = 185.0 s` is measured from dev seeds `16-23`. No live comparison was run against the commercial game.
