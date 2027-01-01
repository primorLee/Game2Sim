# Rules of Untitled Goose Game, untitled-goose-game-picnic

One Hello Robot Stretch 3 steals five picnic items (`sandwich`, `apple`, `carrot`, `jam`, `thermos`) from a potting bench and places them on a red-and-cream gingham blanket on a raised garden deck outside the fence. A gardener patrols the yard facing the bench and gate, so the robot has to press the spring-loaded hose faucet standpipe outside the south hedge to lure him to the southwest sprinkler before swinging the gate open and carrying each item through the doorway.

## Rules

| Rule | When this happens | This changes | Number in the game | Source | Number here | Why it differs |
|---|---|---|---|---|---|---|
| `items` | Trial starts | Five distinct picnic items sit on the potting bench | 8 items (`sandwich`, `apple`, `pumpkin`, `carrot`, `jam`, `thermos`, `radio`, `basket`) | [To-Do List Wiki](https://untitledgoosegame.fandom.com/wiki/To-Do_List) | 5 items | Drops heavy/bulky props (`pumpkin`, `basket`) and noisy `radio` to isolate hose-lure stealth |
| `gate_opened` | Hinged garden gate swings open from the east lawn | Marks gate open (`+1` of 6 benchmark sub-goals) and authorizes doorway crossings | Garden gate swings shut/open on a latch | [Garden Wiki](https://untitledgoosegame.fandom.com/wiki/Garden) + own choice | 60.0 deg | Angle clearing the doorway for Stretch 3 (swings to `94.7 deg` flat against `hedge_south`) |
| `hose_turned_on` | Spring faucet plunger outside south hedge stays depressed for 0.06 s | Switches gardener FSM to `distracted`, sending him to the SW sprinkler facing away | Turning on hose makes the groundskeeper exit to shut it off | [IGN Walkthrough](https://www.ign.com/wikis/untitled-goose-game/Walkthrough:_Complete_To-Do_List) + own choice | 0.012 m travel, 28.0 s lure (`distract_s`) | Physical spring plunger replaces beak turn; 28 s forces repeated re-luring (`5` lures per win) |
| `gardener_notice` | Gardener has unobstructed sightline to robot inside the yard (`x < 0.34`) for 0.20 s | Ends trial immediately (`gardener_spotted`, `completed=False`) | Groundskeeper shoos goose out and returns stolen items | [Garden Wiki](https://untitledgoosegame.fandom.com/wiki/Garden) + own choice | 2.8 m reach, 58 deg half-FOV, 0.20 s dwell | Single-strike catch keeps `lose` distinct from timeout; toggleable via `rules_off=("gardener_notice",)` |
| `gate_only_delivery` | Item crosses divider `x = 0.40` outside open doorway (`abs(y) > 0.46` or gate shut) | Emits `over_hedge_pass` and taints item; blanket drop emits `delivery_rejected_over_hedge` with zero credit, and 5 resolved items end trial (`picnic_invalid_over_hedge`) | Goose drags items through gate or hedge gap | [To-Do List Wiki](https://untitledgoosegame.fandom.com/wiki/To-Do_List) + own choice | `divider_x = 0.40`, `gate_half_y = 0.46` | Blocks reaching over the `0.36 m` low north hedge from bypassing both gate and gardener; toggleable via `rules_off=("gate_only_delivery",)` |
| `item_delivered` | Released item settles on blanket for 0.20 s (and not tainted when rule is on) | Adds `+1` to `source_score` (and `+1/6` to `benchmark_score`); 5 valid items win | Drop all picnic items on the red blanket | [Garden Wiki](https://untitledgoosegame.fandom.com/wiki/Garden) + own choice | 0.20 s dwell, 0.10 s removal grace | Filters transient pass-throughs and revoked drops |
| `time_limit` | Clock hits limit | Ends trial (`timed_out=True`, `time_limit_expired`) | Untimed | measured (dev seeds `16-23`) | 315.0 s | 1.5x slowest dev win (`207.30 s`), rounded up |

## Kept, changed, left out

| Mechanic of the game | Kept, changed, or left out | Reason |
|---|---|---|
| Patrolling gardener with line-of-sight cone | Kept | Core stealth constraint tested via `mj_ray` occlusion |
| Hose faucet distracting gardener to sprinkler | Kept | Primary non-violent lure mechanism |
| Hinged garden gate separating yard and lawn | Kept | Physical hinged door pushed open by Stretch 3 |
| Stealing picnic items onto red blanket | Kept | Five multi-part rigid items with shuffled order |
| Item count and bench/deck layout | Changed | Five bench items (`BENCH_Z = 0.56 m`), raised picnic deck (`BLANKET_Z = 0.16 m`) for Stretch 3 vertical reach |
| Single-strike catch vs chase/shoo reset | Changed | Ends trial immediately on `gardener_spotted` for clear rule-off contrast |
| Hedge shortcut over low wall | Changed | Allowed physically by MuJoCo, blocked by `gate_only_delivery` to test shortcut detection |
| Keys, hat, tulip, rake/lake, thumb-hammer tasks | Left out | Separate Garden to-do items outside `Have a picnic` |
| Goose honk, crouch, wings, and radio noise | Left out | Replaced by Stretch 3 wheeled gripper actions |

## Scoring, start, and end

- Score of the game (`source_score`): valid picnic items resting on the blanket (`0` to `5`).
- Benchmark score (`benchmark_score`): equal weight on opening the gate and delivering 5 valid items (`round(100 * (gate_opened + len(delivered)) / 6, 2)`).
- Start of a level: Stretch 3 starts on the southeast lawn near `(1.42, -0.62)`; gate is shut (`0 deg`); gardener patrols west of the bench near `x = -1.04` facing `+X`; 5 items sit in shuffled order along the potting bench (`x ≈ 0.18, y ∈ [0.70, 1.44], BENCH_Z = 0.56 m`); 5 blanket drop slots sit in a single front-accessible column along the west edge of the raised deck blanket (`x ≈ 1.40, y ∈ [0.56, 1.40], BLANKET_Z = 0.16 m`).
- The level is completed when: all 5 valid items rest on the picnic blanket (`source_score == 5`).
- The level is lost when: the gardener spots the robot inside the yard (`gardener_spotted`), all 5 items are resolved with any rejected over-hedge drops (`picnic_invalid_over_hedge`), or `time_limit` expires (`time_limit_expired`).
- Time limit: added for this benchmark (`315.0 s`), measured from dev seeds `16-23` before running reported seeds `0-15`.

## Other characters

- **Gardener** (`gardener` body, multi-part boots/overalls/flannel jacket/arms/head/straw hat, `~1.48 m` tall, `62.5 kg` total): patrols `x ≈ -1.04`, `y ∈ [0.15, 1.12]` at `0.29 m/s` facing `+X` across the bench and gate. Vision cone: `2.8 m` reach, `58 deg` half-angle, `mj_ray` occlusion check against solid hedges/walls/shed (`eye_z = 1.24 m`), `0.20 s` dwell. When the faucet is pressed, switches to `distracted` for `28.0 s`, walking toward the southwest sprinkler `(-1.58, -1.12)` at `0.94 m/s` facing `-2.35 rad` (back turned). Returns to patrol when the timer hits `0`.

## What the player cannot do

Physics permits grabbing items from the east lawn straight over the `0.36 m` low north hedge (`x = 0.40, y ∈ [0.46, 1.76]`) without opening the gate or entering the yard. Crossing `x = 0.40` outside the open doorway emits `over_hedge_pass`, listed in `task.json` under `prohibited_events`.

## Plans

| Plan | What it does | Result in the game | Rounds played |
|---|---|---|---|
| Winning (`lure_and_steal`) | Presses faucet, pushes gate open, re-lures gardener whenever `< 14 s` remain (`5` lures total), carries all 5 items through the doorway to the blanket | Intended stealth loop | 0 (not compared against live game) |
| Losing (`ignore_gardener`) | Same skills, skips the hose lure and pushes through the gate while watched | Caught immediately entering the yard | 0 |
| Shortcut (`pass_over_hedge`) | Stays on the east lawn, reaches over the low hedge to grab all 5 items, drops them on the blanket without opening the gate | Rejected by `gate_only_delivery` (`over_hedge_pass` x5) | 0 |

## Not found, or sources disagree

The wikis do not specify exact gardener walk speed, sight-cone radius/angle, or distraction duration in meters/seconds. All spatial dimensions, speeds, `distract_s = 28.0 s`, and `spot_hold_s = 0.20 s` are own choices tuned for Stretch 3 in MuJoCo; `time_limit = 315.0 s` is measured from dev seeds `16-23`. No live comparison was run against the commercial game.
